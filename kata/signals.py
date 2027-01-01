"""Signal and event expressions: the vocabulary process specs are written in.

A *signal* is a scalar time series derived from privileged state (one value per control
step).  An *event* is a single step index (or "never").  Specs build both from a small set
of operators; this module type-checks those expressions at compile time and evaluates them
on a :class:`~kata.trace.Trace`.

Expression forms
----------------
* a number                      -> constant signal
* ``$name``                     -> episode parameter (scalar)
* ``name``                      -> a signal defined under ``signals:``
* ``{op: args}``                -> an operator; ``args`` is a scalar, a list of positional
                                   arguments, or a mapping of named arguments
* ``{each: {of: group, as: it, do: expr, reduce: sum}}`` -> map an expression over a group

Booleans are signals with values 0.0 / 1.0.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from itertools import combinations, product
from typing import Any

import numpy as np

from kata import geometry as geo, solvers
from kata.errors import SpecError, TraceError
from kata.spec import ProcessSpec, Region
from kata.trace import ARM_CODES, EE_ENTITIES, GRIPPER_BODIES, STATIC_BODIES, WILDCARD, Trace, pair_key

# Argument kinds
SIG = "signal"
ENT = "entity"
GROUP = "group"
REGION = "region"
REGIONS = "regions"
BODY = "body"
NAME = "name"
CHANNEL = "channel"
EVENT = "event"
NUM = "number"
LIST = "list"
TEXT = "text"
FLAG = "flag"
YAWREF = "yaw reference"
ARM = "arm"

HANDS = GRIPPER_BODIES[:2]  # the two hands of the robot in the contacts of a trace

SignalFn = Callable[["RunContext"], np.ndarray]
EventFn = Callable[["RunContext"], "int | None"]
EVENT_KEYS = ("first", "rise", "fall", "mark", "all", "any")
# Every event is recognisable at the step it happens, so that the score of a step never depends on later steps.
NOT_CAUSAL = (
    "the last time something happens is only known once the episode is over. "
    "Use first, rise / fall / mark with a count, a stage's start or done, or end"
)
REDUCERS = ("sum", "mean", "max", "min", "all", "any", "count")


@dataclass
class Requirements:
    """Everything a recorder must put into a trace for a compiled spec to be scorable."""

    poses: set[str] = field(default_factory=set)
    frames: set[str] = field(default_factory=set)
    contacts: set[tuple[str, str]] = field(default_factory=set)
    held: set[str] = field(default_factory=set)
    joints: set[str] = field(default_factory=set)
    channels: set[str] = field(default_factory=set)
    grip: set[str] = field(default_factory=set)
    marks: set[str] = field(default_factory=set)
    params: set[str] = field(default_factory=set)

    def contact_kinds(self) -> set[str]:
        """Which kinds of contact are read: ``objects``, ``fingers``, ``table`` (or ground), ``anything``."""
        kinds: set[str] = set()
        for a, b in self.contacts:
            if WILDCARD in (a, b):
                kinds.add("anything")
            elif a in STATIC_BODIES or b in STATIC_BODIES:
                kinds.add("table")
            elif a in GRIPPER_BODIES or b in GRIPPER_BODIES:
                kinds.add("fingers")
            else:
                kinds.add("objects")
        return kinds

    def to_dict(self) -> dict[str, list]:
        return {
            "poses": sorted(self.poses),
            "frames": sorted(self.frames),
            "contacts": [list(pair) for pair in sorted(self.contacts)],
            "held": sorted(self.held),
            "joints": sorted(self.joints),
            "channels": sorted(self.channels),
            "grip": sorted(self.grip),
            "marks": sorted(self.marks),
            "params": sorted(self.params),
        }


@dataclass(frozen=True)
class Op:
    name: str
    params: tuple[tuple[str, str], ...]
    options: dict[str, tuple[str, Any]]
    variadic: bool
    fn: Callable[..., np.ndarray]
    doc: str


OPS: dict[str, Op] = {}


def op(
    name: str,
    params: tuple[tuple[str, str], ...] = (),
    options: dict[str, tuple[str, Any]] | None = None,
    *,
    variadic: bool = False,
):
    def register(fn: Callable[..., np.ndarray]) -> Callable[..., np.ndarray]:
        OPS[name] = Op(name, params, options or {}, variadic, fn, (fn.__doc__ or "").strip())
        return fn

    return register


@dataclass
class StageNode:
    id: str
    after: tuple[str, ...]
    done: SignalFn
    progress: SignalFn | None
    weight: float
    doc: str


# --------------------------------------------------------------------------------------
# runtime


class RunContext:
    """Evaluates compiled expressions on one trace, memoising shared sub-results."""

    def __init__(self, program: Program, trace: Trace):
        self.program = program
        self.spec = program.spec
        self.trace = trace
        self.steps = trace.steps
        self.dt = float(trace.dt)
        self._cache: dict[Any, Any] = {}
        # Filled by CompiledSpec.run: decision id -> (DecisionResult, running quality series).
        self.decisions: dict[str, Any] = {}
        self._stage_times: dict[str, tuple[int | None, int | None]] | None = None
        self._stage_partial: dict[str, tuple[int | None, int | None]] | None = None

    # -- parameters ---------------------------------------------------------------------
    def param(self, name: str) -> Any:
        if name not in self.trace.params:
            raise TraceError(f"trace is missing episode parameter ${name}")
        return self.trace.params[name]

    def edge(self, name: str) -> float:
        """How long the edges of a cube are; they can differ from scene to scene."""
        edge = self.spec.cubes[name]
        return float(self.param(edge[1:]) if isinstance(edge, str) else edge)

    def const(self, value: float) -> np.ndarray:
        return np.full(self.steps, float(value))

    # -- poses --------------------------------------------------------------------------
    def pos(self, name: str) -> np.ndarray:
        key = ("pos", name)
        if key not in self._cache:
            self._cache[key] = self._pos(name)
        return self._cache[key]

    def _pos(self, name: str) -> np.ndarray:
        spec = self.spec
        if name in spec.frames:
            frame = spec.frames[name]
            if frame.offset is not None:
                return self.pos(frame.parent) + geo.quat_rotate(self.quat(frame.parent), frame.offset)
        if name in spec.cubes and name in self.trace.quat:
            return self._stood(name)[0]
        if name in self.trace.pos:
            return np.asarray(self.trace.pos[name], dtype=float)
        if name in spec.points:
            point = spec.points[name]
            xyz = self.pos(point["initial"])[0] if isinstance(point, dict) else np.asarray(point, dtype=float)
            return np.broadcast_to(xyz, (self.steps, 3)).copy()
        if name in spec.regions:
            return self.region_pose(name)[0]
        raise TraceError(f"trace has no pose for {name!r}")

    def _stood(self, name: str) -> tuple[np.ndarray, np.ndarray]:
        key = ("stood", name)
        if key not in self._cache:
            self._cache[key] = geo.stand_cube(self.trace.pos[name], self.trace.quat[name], self.edge(name))
        return self._cache[key]

    def quat(self, name: str) -> np.ndarray:
        key = ("quat", name)
        if key not in self._cache:
            self._cache[key] = self._quat(name)
        return self._cache[key]

    def _quat(self, name: str) -> np.ndarray:
        spec = self.spec
        if name in spec.cubes and name in self.trace.quat:
            return self._stood(name)[1]
        if name in self.trace.quat:
            return np.asarray(self.trace.quat[name], dtype=float)
        if name in spec.frames:
            return self.quat(spec.frames[name].parent)
        if name in spec.regions:
            return geo.yaw_to_quat(self.region_pose(name)[1])
        if isinstance(spec.points.get(name), dict):  # a remembered starting pose keeps its heading
            start = self.quat(spec.points[name]["initial"])[0]
            return np.broadcast_to(start, (self.steps, 4)).copy()
        if name in spec.points or name in self.trace.pos:
            identity = np.zeros((self.steps, 4))
            identity[:, 0] = 1.0
            return identity
        raise TraceError(f"trace has no orientation for {name!r}")

    # -- regions ------------------------------------------------------------------------
    def region(self, name: str) -> Region:
        """The region as it is in this episode: its size may come from an episode parameter."""
        region = self.spec.regions[name]
        if region.size_param is None:
            return region
        key = ("region size", name)
        if key not in self._cache:
            size = np.asarray(self.param(region.size_param), dtype=float)
            if size.shape != (2,) or not (size > 0).all():
                raise TraceError(f"${region.size_param} has to be [sx, sy] in metres, got {size.tolist()}")
            self._cache[key] = replace(region, half=(float(size[0]) / 2, float(size[1]) / 2))
        return self._cache[key]

    def region_pose(self, name: str) -> tuple[np.ndarray, np.ndarray]:
        """Centre of the region surface ``[T, 3]`` and its heading ``[T]``."""
        key = ("region", name)
        if key not in self._cache:
            region = self.region(name)
            local = (region.offset[0], region.offset[1], region.top)
            if region.attach is None:
                centre = np.broadcast_to(np.asarray(local, dtype=float), (self.steps, 3)).copy()
                yaw = np.full(self.steps, region.yaw)
            else:
                parent_quat = self.quat(region.attach)
                centre = self.pos(region.attach) + geo.quat_rotate(parent_quat, local)
                yaw = geo.quat_yaw(parent_quat) + region.yaw
            self._cache[key] = (centre, yaw)
        return self._cache[key]

    def region_local(self, entity: str, region_name: str) -> tuple[np.ndarray, np.ndarray]:
        """Entity position in the region frame: (xy ``[T, 2]``, height above surface ``[T]``).

        A region that rides on an entity tips with it: what lies in a cup is still in the cup when the
        cup is tilted, and "above the surface" is measured along the surface normal.
        """
        centre, yaw = self.region_pose(region_name)
        rel = self.pos(entity) - centre
        region = self.region(region_name)
        if region.attach is not None:
            rel = geo.quat_unrotate(self.quat(region.attach), rel)
            yaw = np.full(self.steps, region.yaw)
        cos, sin = np.cos(yaw), np.sin(yaw)
        local = np.stack([cos * rel[:, 0] + sin * rel[:, 1], -sin * rel[:, 0] + cos * rel[:, 1]], axis=1)
        return local, rel[:, 2]

    def footprint_distance(self, entity: str, region_name: str) -> np.ndarray:
        """Horizontal distance from the entity to the region footprint (0 when above it)."""
        region = self.region(region_name)
        local, _ = self.region_local(entity, region_name)
        if region.shape == "disc":
            return np.maximum(np.hypot(local[:, 0], local[:, 1]) - region.half[0], 0.0)
        if region.shape == "ellipse":
            return np.maximum(geo.ellipse_distance(local, region.half), 0.0)
        return geo.point_rect_distance(local, region.half)

    def exit_distance(self, entity: str, region_name: str) -> np.ndarray:
        """Horizontal distance an entity inside a footprint must travel to leave it (0 outside)."""
        region = self.region(region_name)
        local, _ = self.region_local(entity, region_name)
        if region.shape == "disc":
            return np.maximum(region.half[0] - np.hypot(local[:, 0], local[:, 1]), 0.0)
        if region.shape == "ellipse":
            return np.maximum(-geo.ellipse_distance(local, region.half), 0.0)
        margin = np.minimum(region.half[0] - np.abs(local[:, 0]), region.half[1] - np.abs(local[:, 1]))
        return np.maximum(margin, 0.0)

    def inside(self, entity: str, region_name: str) -> np.ndarray:
        key = ("inside", entity, region_name)
        if key not in self._cache:
            region = self.region(region_name)
            _, height = self.region_local(entity, region_name)
            footprint = self.footprint_distance(entity, region_name) <= 0.0
            self._cache[key] = footprint & (height >= region.band[0]) & (height <= region.band[1])
        return self._cache[key]

    def support_index(self, entity: str, candidates: tuple[str, ...] | None = None) -> np.ndarray:
        """Index of the highest support region the entity rests on (-1 = none), per step."""
        names = tuple(candidates) if candidates is not None else tuple(self.spec.support_regions())
        key = ("support", entity, names)
        if key not in self._cache:
            best = np.full(self.steps, -1, dtype=int)
            best_top = np.full(self.steps, -np.inf)
            for index, name in enumerate(names):
                if self.spec.regions[name].attach == entity:
                    continue  # nothing rests on itself
                top = self.region_pose(name)[0][:, 2]
                better = self.inside(entity, name) & (top > best_top)
                best[better] = index
                best_top[better] = top[better]
            if entity in self.trace.held:
                best[np.asarray(self.trace.held[entity]) > 0] = -1
            self._cache[key] = best
        return self._cache[key]

    def resting_on(self, entity: str, region_name: str) -> np.ndarray:
        """Entity rests on a *support* region (highest support under it, not held)."""
        names = tuple(self.spec.support_regions())
        if region_name not in names:
            held = self.trace.held.get(entity)
            inside = self.inside(entity, region_name)
            return inside if held is None else inside & (np.asarray(held) == 0)
        return self.support_index(entity) == names.index(region_name)

    # -- contacts and holds -------------------------------------------------------------
    def _pairs(self, a: list[str], b: list[str]) -> list[tuple[str, str]]:
        pairs: set[tuple[str, str]] = set()
        for first in a:
            for second in b:
                if first == second:
                    continue
                if WILDCARD in (first, second):
                    body = second if first == WILDCARD else first
                    pairs.update(key for key in self.trace.contacts if body in key)
                else:
                    pairs.add(pair_key(first, second))
        return sorted(pairs)

    def touching(self, a: list[str], b: list[str]) -> np.ndarray:
        out = np.zeros(self.steps, dtype=bool)
        for pair in self._pairs(a, b):
            series = self.trace.contacts.get(pair)
            if series is not None:
                out |= np.asarray(series, dtype=bool)
        return out

    def impulse(self, a: list[str], b: list[str]) -> np.ndarray:
        out = np.zeros(self.steps)
        for pair in self._pairs(a, b):
            series = self.trace.impulses.get(pair)
            if series is not None:
                out += np.asarray(series, dtype=float)
        return out

    def held_code(self, entity: str) -> np.ndarray:
        if entity not in self.trace.held:
            raise TraceError(f"trace has no grasp record for {entity!r}")
        return np.asarray(self.trace.held[entity])

    # -- named signals, events, stages --------------------------------------------------
    def signal(self, name: str) -> np.ndarray:
        key = ("signal", name)
        if key not in self._cache:
            self._cache[key] = self.program.named_signal(name)(self)
        return self._cache[key]

    def event_time(self, name: str) -> int | None:
        key = ("event", name)
        if key not in self._cache:
            self._cache[key] = self.program.named_event(name)(self)
        return self._cache[key]

    def stage_times(self) -> dict[str, tuple[int | None, int | None]]:
        """Activation and completion step of every stage (``None`` = never)."""
        if self._stage_times is None:
            if self._stage_partial is not None:
                raise SpecError("a stage condition depends on a stage that is not complete yet", where=self.spec.id)
            times: dict[str, tuple[int | None, int | None]] = {}
            self._stage_partial = times
            for node in self.program.stage_nodes:
                starts = [times[parent][1] for parent in node.after]
                if any(start is None for start in starts):
                    times[node.id] = (None, None)
                    continue
                start = max(starts, default=0)
                hits = np.flatnonzero(np.asarray(node.done(self))[start:] > 0.5)
                times[node.id] = (start, int(hits[0]) + start if hits.size else None)
            self._stage_times = times
            self._stage_partial = None
        return self._stage_times

    def stage_time(self, stage_id: str, which: str) -> int | None:
        if self._stage_times is None and self._stage_partial is not None:
            if stage_id not in self._stage_partial:
                raise SpecError(
                    f"stage event {stage_id}.{which} is used before that stage is resolved; "
                    "a stage may only depend on stages listed before it",
                    where=self.spec.id,
                )
            times = self._stage_partial
        else:
            times = self.stage_times()
        start, done = times[stage_id]
        return start if which == "start" else done

    def done_fraction(self) -> np.ndarray:
        """Share of stage weight completed by each step (monotone, in [0, 1])."""
        key = ("done_fraction",)
        if key not in self._cache:
            steps = np.arange(self.steps)
            total = sum(node.weight for node in self.program.stage_nodes)
            out = np.zeros(self.steps)
            for node in self.program.stage_nodes:
                done = self.stage_times()[node.id][1]
                if done is not None:
                    out += node.weight * (steps >= done)
            self._cache[key] = out / total
        return self._cache[key]

    def potential(self) -> np.ndarray:
        """Stage potential: completed stage weight plus progress inside active stages."""
        key = ("potential",)
        if key not in self._cache:
            steps = np.arange(self.steps)
            total = sum(node.weight for node in self.program.stage_nodes)
            out = np.zeros(self.steps)
            for node in self.program.stage_nodes:
                start, done = self.stage_times()[node.id]
                if start is None:
                    continue
                if done is not None:
                    out += node.weight * (steps >= done)
                if node.progress is not None:
                    active = (steps >= start) & ((steps < done) if done is not None else True)
                    out += node.weight * active * np.clip(node.progress(self), 0.0, 1.0)
            self._cache[key] = out / total
        return self._cache[key]


# --------------------------------------------------------------------------------------
# compile time


class Program:
    """Compiles the expressions of one spec and records what a trace must provide."""

    def __init__(self, spec: ProcessSpec):
        self.spec = spec
        self.req = Requirements()
        self.req.params.update(region.size_param for region in spec.regions.values() if region.size_param)
        self.req.params.update(edge[1:] for edge in spec.cubes.values() if isinstance(edge, str))
        self.stage_nodes: list[StageNode] = []
        self._signals: dict[str, SignalFn] = {}
        self._events: dict[str, EventFn] = {}
        self._compiling: list[str] = []
        self._entities = spec.entity_names()
        self._stage_ids = {stage["id"] for stage in spec.stages}
        self._prelude = spec.prelude_signals()

    # -- name resolution ----------------------------------------------------------------
    @staticmethod
    def substitute(name: Any, env: dict[str, str]) -> Any:
        if not isinstance(name, str):
            return name
        if name in env:
            return env[name]
        if "{" in name:
            for key, value in env.items():
                name = name.replace("{" + key + "}", value)
        return name

    def entity(self, value: Any, where: str, env: dict[str, str]) -> str:
        name = self.substitute(value, env)
        if not isinstance(name, str) or name not in self._entities:
            raise SpecError(f"{value!r} is not an object, end-effector, point, frame or region", where=where)
        self._require_pose(name)
        return name

    def _require_pose(self, name: str) -> None:
        spec = self.spec
        if name in spec.objects or name in EE_ENTITIES:
            self.req.poses.add(name)
        elif name in spec.frames:
            frame = spec.frames[name]
            self.req.poses.add(frame.parent)
            if frame.offset is None:
                self.req.frames.add(name)
        elif name in spec.regions:
            attach = spec.regions[name].attach
            if attach is not None:
                self.req.poses.add(attach)
        elif name in spec.points:
            point = spec.points[name]
            if isinstance(point, dict):
                self.req.poses.add(point["initial"])

    def names(self, value: Any, where: str, env: dict[str, str]) -> list[str]:
        """Flatten a group reference (a group name, a single name, or a list of either)."""
        items = value if isinstance(value, list) else [value]
        flat: list[str] = []
        for item in items:
            name = self.substitute(item, env)
            if not isinstance(name, str):
                raise SpecError(f"expected a name, got {item!r}", where=where)
            flat.extend(self.spec.groups.get(name, [name]))
        if not flat:
            raise SpecError("empty group", where=where)
        return flat

    def group(self, value: Any, where: str, env: dict[str, str]) -> list[str]:
        return [self.entity(name, where, env) for name in self.names(value, where, env)]

    def region(self, value: Any, where: str, env: dict[str, str]) -> str:
        name = self.substitute(value, env)
        if not isinstance(name, str) or name not in self.spec.regions:
            raise SpecError(f"{value!r} is not a region", where=where)
        self._require_pose(name)
        return name

    def region_list(self, value: Any, where: str, env: dict[str, str]) -> list[str]:
        return [self.region(name, where, env) for name in self.names(value, where, env)]

    def bodies(self, value: Any, where: str, env: dict[str, str]) -> list[str]:
        valid = self.spec.contact_bodies()
        flat: list[str] = []
        for name in self.names(value, where, env):
            if name == "grippers":
                flat.extend(g for g in GRIPPER_BODIES if g in valid)
            elif name in valid:
                flat.append(name)
            else:
                raise SpecError(f"{name!r} is not a contact body", where=where)
        return flat

    def arm(self, value: Any, where: str) -> str:
        arms = [arm for arm in ARM_CODES if arm != "support" or self.spec.has_support_arm]
        if value not in arms:
            raise SpecError(f"arm must be one of {arms}, got {value!r}", where=where)
        return value

    def number(self, value: Any, where: str) -> Callable[[RunContext], float]:
        if isinstance(value, bool):
            raise SpecError("expected a number, got a boolean", where=where)
        if isinstance(value, int | float):
            constant = float(value)
            return lambda ctx: constant
        if isinstance(value, str) and value.startswith("$"):
            name = self._param(value, where)

            def read(ctx: RunContext) -> float:
                raw = ctx.param(name)
                if isinstance(raw, bool) or not isinstance(raw, int | float):
                    raise TraceError(f"episode parameter ${name} must be a number, got {raw!r}")
                return float(raw)

            return read
        raise SpecError(f"expected a number or $param, got {value!r}", where=where)

    def values(self, value: Any, where: str) -> Callable[[RunContext], Any]:
        """A literal (list / mapping / scalar) or a ``$param`` resolved per episode."""
        if isinstance(value, str) and value.startswith("$"):
            name = self._param(value, where)
            return lambda ctx: ctx.param(name)
        if isinstance(value, list) and any(isinstance(item, str) and item.startswith("$") for item in value):
            readers = [self.values(item, where) for item in value]
            return lambda ctx: [reader(ctx) for reader in readers]
        return lambda ctx: value

    def _param(self, value: str, where: str) -> str:
        name = value[1:]
        if name not in self.spec.params:
            raise SpecError(f"episode parameter {value} is not declared under params", where=where)
        self.req.params.add(name)
        return name

    # -- signals ------------------------------------------------------------------------
    def named_signal(self, name: str) -> SignalFn:
        if name not in self._signals:
            token = f"signal:{name}"
            if token in self._compiling:
                cycle = " -> ".join([*self._compiling, token])
                raise SpecError(f"circular definition: {cycle}", where=self.spec.id)
            self._compiling.append(token)
            try:
                source = self.spec.signals[name] if name in self.spec.signals else self._prelude[name]
                self._signals[name] = self.signal(source, f"signals.{name}", {})
            finally:
                self._compiling.pop()
        return self._signals[name]

    def has_signal(self, name: Any) -> bool:
        return isinstance(name, str) and (name in self.spec.signals or name in self._prelude)

    def signal(self, expr: Any, where: str, env: dict[str, str] | None = None) -> SignalFn:
        env = env or {}
        if isinstance(expr, bool):
            constant = float(expr)
            return lambda ctx: ctx.const(constant)
        if isinstance(expr, int | float):
            constant = float(expr)
            return lambda ctx: ctx.const(constant)
        if isinstance(expr, str):
            if expr.startswith("$"):
                read = self.number(expr, where)
                return lambda ctx: ctx.const(read(ctx))
            if self.has_signal(expr):
                self.named_signal(expr)
                return lambda ctx: ctx.signal(expr)
            raise SpecError(f"unknown signal {expr!r}", where=where)
        if not isinstance(expr, dict) or len(expr) != 1:
            raise SpecError(f"a signal is a number, a name or a single-operator mapping, got {expr!r}", where=where)
        ((op_name, raw),) = expr.items()
        here = f"{where}.{op_name}"
        if op_name == "each":
            return self._each(raw, here, env)
        operator = OPS.get(op_name)
        if operator is None:
            raise SpecError(f"unknown operator {op_name!r}", where=where)
        if operator.variadic:
            if not isinstance(raw, list) or not raw:
                raise SpecError("expects a non-empty list of signals", where=here)
            parts = [self.signal(item, f"{here}[{i}]", env) for i, item in enumerate(raw)]
            return lambda ctx: operator.fn(ctx, [part(ctx) for part in parts])
        bound = _bind(operator, raw, here)
        getters: dict[str, Callable[[RunContext], Any]] = {}
        static: dict[str, Any] = {}
        for param, kind in operator.params:
            getters[param], static[param] = self._argument(kind, bound[param], f"{here}.{param}", env)
        for option, (kind, default) in operator.options.items():
            value = bound.get(option, default)
            if value is None:
                getters[option], static[option] = (lambda ctx: None), None
            else:
                getters[option], static[option] = self._argument(kind, value, f"{here}.{option}", env)
        self._note(op_name, static, here)
        return lambda ctx: np.asarray(operator.fn(ctx, **{k: g(ctx) for k, g in getters.items()}), dtype=float)

    def _note(self, op_name: str, static: dict[str, Any], where: str) -> None:
        """Record trace requirements and check literal options of an operator use."""
        if op_name in ("contact", "impulse"):
            for first in static["a"]:
                for second in static["b"]:
                    if first != second:
                        self.req.contacts.add(pair_key(first, second))
        elif op_name in ("n_in", "weighted_in"):
            if not static.get("carried"):
                self.req.held.update(member for member in static["of"] if member in self.spec.objects)
        elif op_name == "kind_in":
            self.req.held.update(member for member in static["of"] if member in self.spec.objects)
        elif op_name == "pushed":
            # Not pushed by a body that it merely brushes in a hand's push, unless hands do not matter.
            others = [*static["by"], *(() if static["hand_too"] else HANDS)]
            self.req.contacts.update(pair_key(static["of"], body) for body in others if body != static["of"])
            self.req.held.add(static["of"])
        elif op_name in ("held", "held_by", "n_held", "reads_true", "n_allowed", "fallen"):
            members = static["of"] if isinstance(static["of"], list) else [static["of"]]
            for member in members:
                if member not in self.spec.objects:
                    raise SpecError(f"only objects can be held, {member!r} is not one", where=where)
                self.req.held.add(member)
        elif op_name == "grip":
            self.req.grip.add(static["arm"])
        elif op_name == "remembered" and static["signal"] not in self.spec.remembers:
            raise SpecError(f"{static['signal']!r} is not listed under remembers", where=where)
        if op_name in ("tilt", "order_error") and static.get("axis") not in ("x", "y", "z"):
            raise SpecError(f"axis must be x, y or z, got {static.get('axis')!r}", where=where)

    def _argument(
        self, kind: str, value: Any, where: str, env: dict[str, str]
    ) -> tuple[Callable[[RunContext], Any], Any]:
        """Compile one operator argument; returns (runtime getter, compile-time value or None)."""
        if kind == SIG:
            return self.signal(value, where, env), None
        if kind == NUM:
            return self.number(value, where), None
        if kind == EVENT:
            return self.event(value, where, env), None
        if kind == LIST:
            return self.values(value, where), None
        if kind == ENT:
            resolved: Any = self.entity(value, where, env)
        elif kind == GROUP:
            resolved = self.group(value, where, env)
        elif kind == REGION:
            resolved = self.region(value, where, env)
        elif kind == REGIONS:
            resolved = self.region_list(value, where, env)
        elif kind == BODY:
            resolved = self.bodies(value, where, env)
        elif kind == ARM:
            resolved = self.arm(value, where)
        elif kind == NAME:
            resolved = self.substitute(value, env)
            if not isinstance(resolved, str):
                raise SpecError(f"expected a joint name, got {value!r}", where=where)
            self.req.joints.add(resolved)
        elif kind == CHANNEL:
            resolved = self.substitute(value, env)
            if resolved not in self.spec.channels:
                raise SpecError(f"channel {resolved!r} is not declared under channels", where=where)
            self.req.channels.add(resolved)
        elif kind == YAWREF:
            if isinstance(value, int | float) and not isinstance(value, bool):
                resolved = float(value)
            else:
                resolved = self.entity(value, where, env)
        elif kind == TEXT:
            if not isinstance(value, str):
                raise SpecError(f"expected text, got {value!r}", where=where)
            resolved = value
        elif kind == FLAG:
            if not isinstance(value, bool):
                raise SpecError(f"expected true/false, got {value!r}", where=where)
            resolved = value
        else:  # pragma: no cover - programming error
            raise SpecError(f"unsupported argument kind {kind}", where=where)
        return (lambda ctx: resolved), resolved

    def _each(self, raw: Any, where: str, env: dict[str, str]) -> SignalFn:
        if not isinstance(raw, dict) or "do" not in raw or ("of" in raw) == ("zip" in raw):
            raise SpecError("each needs 'do' and exactly one of 'of' / 'zip'", where=where)
        extra = set(raw) - {"of", "zip", "as", "do", "reduce"}
        if extra:
            raise SpecError(f"unknown keys {sorted(extra)}", where=where)
        reduce = raw.get("reduce", "sum")
        if reduce not in REDUCERS:
            raise SpecError(f"reduce must be one of {REDUCERS}", where=where)
        bindings = self.bindings(raw, where, env)
        parts = [self.signal(raw["do"], f"{where}.do", {**env, **binding}) for binding in bindings]

        def run(ctx: RunContext) -> np.ndarray:
            stack = np.stack([part(ctx) for part in parts], axis=0)
            if reduce == "sum":
                return stack.sum(axis=0)
            if reduce == "mean":
                return stack.mean(axis=0)
            if reduce == "max":
                return stack.max(axis=0)
            if reduce == "min":
                return stack.min(axis=0)
            truth = stack > 0.5
            if reduce == "all":
                return truth.all(axis=0).astype(float)
            if reduce == "any":
                return truth.any(axis=0).astype(float)
            return truth.sum(axis=0).astype(float)

        return run

    def bindings(self, raw: dict[str, Any], where: str, env: dict[str, str]) -> list[dict[str, str]]:
        """Placeholder bindings of an ``each`` clause (shared by signals and metrics)."""
        if "of" in raw:
            placeholder = raw.get("as", "it")
            if not isinstance(placeholder, str):
                raise SpecError("'as' must be a single placeholder name when iterating 'of'", where=where)
            return [{placeholder: member} for member in self.names(raw["of"], where, env)]
        columns = raw["zip"]
        placeholders = raw.get("as")
        if not isinstance(columns, list) or not isinstance(placeholders, list) or len(columns) != len(placeholders):
            raise SpecError("zip needs matching lists: zip: [groupA, groupB], as: [a, b]", where=where)
        expanded = [self.names(column, where, env) for column in columns]
        if len({len(column) for column in expanded}) != 1:
            raise SpecError("zipped groups must have the same length", where=where)
        return [dict(zip(placeholders, row, strict=True)) for row in zip(*expanded, strict=True)]

    # -- events -------------------------------------------------------------------------
    def named_event(self, name: str) -> EventFn:
        if name not in self._events:
            token = f"event:{name}"
            if token in self._compiling:
                cycle = " -> ".join([*self._compiling, token])
                raise SpecError(f"circular definition: {cycle}", where=self.spec.id)
            self._compiling.append(token)
            try:
                self._events[name] = self.event(self.spec.events[name], f"events.{name}", {})
            finally:
                self._compiling.pop()
        return self._events[name]

    def event(self, expr: Any, where: str, env: dict[str, str] | None = None) -> EventFn:
        env = env or {}
        if isinstance(expr, str):
            name = self.substitute(expr, env)
            if name == "start":
                return lambda ctx: 0
            if name == "end":
                return lambda ctx: ctx.steps - 1
            if name in self.spec.events:
                self.named_event(name)
                return lambda ctx: ctx.event_time(name)
            stage_id, _, which = name.rpartition(".")
            if which in ("start", "done") and stage_id in self._stage_ids:
                return lambda ctx: ctx.stage_time(stage_id, which)
            raise SpecError(f"unknown event {expr!r}", where=where)
        if not isinstance(expr, dict):
            raise SpecError(f"an event is a name or a mapping, got {expr!r}", where=where)
        if "last" in expr:
            raise SpecError(f"'last' is not an event: {NOT_CAUSAL}", where=where)
        heads = [key for key in expr if key in EVENT_KEYS]
        extra = set(expr) - set(EVENT_KEYS) - {"after", "hold"}
        if len(heads) != 1 or extra:
            raise SpecError(
                f"an event mapping needs exactly one of {EVENT_KEYS} (plus optional after / hold)", where=where
            )
        head = heads[0]
        raw = expr[head]
        after = self.event(expr["after"], f"{where}.after", env) if "after" in expr else None
        hold = expr.get("hold", 1)
        if not isinstance(hold, int) or hold < 1:
            raise SpecError("hold must be a positive integer number of steps", where=where)

        def start_of(ctx: RunContext) -> int | None:
            return 0 if after is None else after(ctx)

        if head in ("all", "any"):
            if not isinstance(raw, list) or not raw:
                raise SpecError(f"{head} expects a list of events", where=where)
            members = [self.event(item, f"{where}.{head}[{i}]", env) for i, item in enumerate(raw)]

            def combine(ctx: RunContext) -> int | None:
                times = [member(ctx) for member in members]
                if head == "all":
                    return None if any(t is None for t in times) else max(times)
                fired = [t for t in times if t is not None]
                return min(fired) if fired else None

            return combine

        if head == "mark":
            mark_name, ordinal = (raw, 1) if isinstance(raw, str) else tuple(raw)
            mark_name = self.substitute(mark_name, env)
            if not isinstance(mark_name, str) or not isinstance(ordinal, int) or isinstance(ordinal, bool):
                raise SpecError("mark expects a name or [name, n]", where=where)
            if ordinal < 1:
                raise SpecError(f"a mark is counted from 1: {NOT_CAUSAL}", where=where)
            self.req.marks.add(mark_name)

            def marked(ctx: RunContext) -> int | None:
                start = start_of(ctx)
                if start is None:
                    return None
                hits = [index for index in sorted(ctx.trace.marks.get(mark_name, [])) if index >= start]
                return _nth(hits, ordinal)

            return marked

        if head in ("rise", "fall"):
            if isinstance(raw, list) and len(raw) == 2 and isinstance(raw[1], int) and not isinstance(raw[1], bool):
                source, ordinal = raw
            else:
                source, ordinal = raw, 1
            if ordinal < 1:
                raise SpecError(f"an edge is counted from 1: {NOT_CAUSAL}", where=where)
            signal = self.signal(source, f"{where}.{head}", env)

            def edge(ctx: RunContext) -> int | None:
                start = start_of(ctx)
                if start is None:
                    return None
                hits = _edges(signal(ctx) > 0.5, rising=head == "rise")
                return _nth([int(i) for i in hits if i >= start], ordinal)

            return edge

        signal = self.signal(raw, f"{where}.{head}", env)

        def level(ctx: RunContext) -> int | None:
            start = start_of(ctx)
            if start is None:
                return None
            truth = signal(ctx) > 0.5
            if hold > 1:
                run = np.convolve(truth.astype(int), np.ones(hold, dtype=int), mode="full")[: len(truth)]
                truth = run >= hold
            hits = np.flatnonzero(truth[start:]) + start
            if not hits.size:
                return None
            return int(hits[0])

        return level

    # -- stages -------------------------------------------------------------------------
    def compile_stages(self) -> None:
        previous: str | None = None
        for index, stage in enumerate(self.spec.stages):
            where = f"stages[{index}]({stage['id']})"
            after = stage.get("after")
            if after is None:
                after = [] if previous is None else [previous]
            weight = float(stage.get("weight", 1.0))
            if weight <= 0:
                raise SpecError("stage weight must be positive", where=where)
            self.stage_nodes.append(
                StageNode(
                    id=stage["id"],
                    after=tuple(after),
                    done=self.signal(stage["done"], f"{where}.done"),
                    progress=None if "progress" not in stage else self.signal(stage["progress"], f"{where}.progress"),
                    weight=weight,
                    doc=str(stage.get("doc", "")),
                )
            )
            previous = stage["id"]


def _bind(operator: Op, raw: Any, where: str) -> dict[str, Any]:
    names = [name for name, _ in operator.params]
    known = set(names) | set(operator.options)
    if isinstance(raw, dict) and raw and set(raw) <= known and (not names or names[0] in raw):
        bound = dict(raw)
    elif len(names) == 1:
        bound = {names[0]: raw}
    elif isinstance(raw, list) and len(raw) == len(names):
        bound = dict(zip(names, raw, strict=True))
    else:
        raise SpecError(
            f"expects arguments {names} (as a list, or a mapping with options {sorted(operator.options)})", where=where
        )
    missing = [name for name in names if name not in bound]
    if missing:
        raise SpecError(f"missing arguments {missing}", where=where)
    return bound


def _edges(truth: np.ndarray, *, rising: bool) -> np.ndarray:
    truth = np.asarray(truth, dtype=bool)
    previous = np.concatenate(([False] if rising else [truth[0]], truth[:-1]))
    return np.flatnonzero(truth & ~previous) if rising else np.flatnonzero(~truth & previous)


def _nth(hits: list[int], ordinal: int) -> int | None:
    return hits[ordinal - 1] if 1 <= ordinal <= len(hits) else None


def _b(values: np.ndarray) -> np.ndarray:
    return np.asarray(values) > 0.5


def _f(truth: np.ndarray) -> np.ndarray:
    return np.asarray(truth, dtype=float)


def _points(ctx: RunContext, group: list[str], dims: int = 2) -> np.ndarray:
    return np.stack([ctx.pos(name)[:, :dims] for name in group], axis=1)


# --------------------------------------------------------------------------------------
# operators: pose


@op("x", (("of", ENT),))
def _x(ctx, of):
    """x coordinate (to the robot's right)."""
    return ctx.pos(of)[:, 0]


@op("y", (("of", ENT),))
def _y(ctx, of):
    """y coordinate (away from the robot)."""
    return ctx.pos(of)[:, 1]


@op("z", (("of", ENT),))
def _z(ctx, of):
    """Height above the table top."""
    return ctx.pos(of)[:, 2]


@op("dist", (("a", ENT), ("b", ENT)))
def _dist(ctx, a, b):
    """3-D distance between two entities."""
    return np.linalg.norm(ctx.pos(a) - ctx.pos(b), axis=1)


@op("dist_xy", (("a", ENT), ("b", ENT)))
def _dist_xy(ctx, a, b):
    """Horizontal distance between two entities."""
    return np.linalg.norm(ctx.pos(a)[:, :2] - ctx.pos(b)[:, :2], axis=1)


@op("dz", (("a", ENT), ("b", ENT)))
def _dz(ctx, a, b):
    """Height of ``a`` above ``b``."""
    return ctx.pos(a)[:, 2] - ctx.pos(b)[:, 2]


@op("tilt", (("of", ENT),), {"axis": (TEXT, "z"), "unsigned": (FLAG, False)})
def _tilt(ctx, of, axis, unsigned):
    """Angle (rad) between a body axis and world up; ``unsigned`` ignores which end is up."""
    angle = geo.axis_tilt(ctx.quat(of), axis)
    return np.minimum(angle, np.pi - angle) if unsigned else angle


@op("yaw_err", (("of", ENT), ("to", YAWREF)), {"symmetry": (NUM, 1)})
def _yaw_err(ctx, of, to, symmetry):
    """Absolute heading error (rad) to another entity or a fixed heading, modulo a symmetry order."""
    target = to if isinstance(to, float) else geo.quat_yaw(ctx.quat(to))
    period = 2.0 * np.pi / max(1.0, float(symmetry))
    return np.abs(geo.wrap_angle(geo.quat_yaw(ctx.quat(of)) - target, period))


@op("yaw", (("of", ENT),))
def _yaw(ctx, of):
    """Heading about the vertical axis (rad, in (-pi, pi])."""
    return geo.quat_yaw(ctx.quat(of))


@op("turned", (("of", ENT),))
def _turned(ctx, of):
    """Cumulative rotation about the vertical axis so far (rad, unsigned)."""
    yaw = geo.quat_yaw(ctx.quat(of))
    return np.cumsum(np.abs(geo.wrap_angle(np.diff(yaw, prepend=yaw[0]), 2.0 * np.pi)))


@op("displacement", (("of", ENT),))
def _displacement(ctx, of):
    """Distance from where the entity started."""
    pos = ctx.pos(of)
    return np.linalg.norm(pos - pos[0], axis=1)


@op("reached_out", (("of", ENT),))
def _reached_out(ctx, of):
    """How far a hand is out over the table, against where it started (m): forward, down, or in towards the middle of
    the table, which is x = 0. Down counts three times, since the hands start low: one that is still where it put
    something down is not back, even right below its place. Higher up, further out to its own side and further back, which
    is towards -y, count as retracted. Two centimetres further back make up for three further in or lower down: a hand
    that was drawn straight back from the middle of the table is between the arms, one that was laid down beside its base
    is out of the way."""
    start = ctx.pos(of)[0]
    aside, ahead, above = (ctx.pos(of) - start).T
    inward = np.abs(aside) if abs(start[0]) < 1e-6 else -np.sign(start[0]) * aside
    back = 1.5 * np.maximum(-ahead, 0.0)
    inward, lower = np.maximum(inward - back, 0.0), np.maximum(-above - back, 0.0)
    return np.sqrt(inward**2 + np.maximum(ahead, 0.0) ** 2 + (3.0 * lower) ** 2)


@op("displacement_xy", (("of", ENT),))
def _displacement_xy(ctx, of):
    """Horizontal distance from where the entity started."""
    pos = ctx.pos(of)[:, :2]
    return np.linalg.norm(pos - pos[0], axis=1)


@op("path", (("of", ENT),))
def _path(ctx, of):
    """Cumulative path length travelled so far."""
    return geo.cumulative_path(ctx.pos(of))


@op("speed", (("of", ENT),))
def _speed(ctx, of):
    """Linear speed (m/s)."""
    step = np.diff(geo.cumulative_path(ctx.pos(of)), prepend=0.0)
    return step / ctx.dt


@op("fallen", (("of", ENT),), {"since_held": (FLAG, False)})
def _fallen(ctx, of, since_held):
    """The longest fall so far while no hand held the entity (m): dropped, knocked off or pushed over an edge. A fall is over
    when the entity rises by 2 mm or stays at one height for 0.2 s, so that what rocks or is nudged about does not add up.
    ``since_held``: the longest one since a hand last held it."""
    height, held = ctx.pos(of)[:, 2], ctx.held_code(of) > 0
    rest = max(1, round(0.2 / ctx.dt))
    found, longest = np.zeros(len(height)), 0.0
    top = low = height[0]
    still = 0
    for step, (now, in_hand) in enumerate(zip(height, held, strict=True)):
        if in_hand:
            top = low = now
            still, longest = 0, 0.0 if since_held else longest
        elif now < low - 1e-4:
            low, still = now, 0
        else:
            still += 1
            if now > min(top, low + 0.002) or still >= rest:
                top = low = now
                still = 0
        longest = max(longest, top - low)
        found[step] = longest
    return found


@op("pushed", (("of", ENT), ("by", BODY)), {"hand_too": (FLAG, False)})
def _pushed(ctx, of, by, hand_too):
    """Horizontal distance the entity has moved while touching ``by`` and no hand, neither held nor pushed by one (m).
    ``hand_too``: also while a hand touches it without holding it, as one may that rams it with what it holds."""
    step = np.linalg.norm(np.diff(ctx.pos(of)[:, :2], axis=0, prepend=ctx.pos(of)[:1, :2]), axis=1)
    alone = ctx.held_code(of) == 0
    if not hand_too:
        alone &= ~ctx.touching([of], list(HANDS))
    return np.cumsum(np.where(ctx.touching([of], by) & alone, step, 0.0))


@op("way_while", (("of", ENT), ("when", SIG)))
def _way_while(ctx, of, when):
    """Horizontal distance the entity has gone so far while a condition held (m)."""
    step = np.linalg.norm(np.diff(ctx.pos(of)[:, :2], axis=0, prepend=ctx.pos(of)[:1, :2]), axis=1)
    return np.cumsum(np.where(_b(when), step, 0.0))


@op("lifted", (("of", ENT), ("h", NUM)))
def _lifted(ctx, of, h):
    """Entity is more than ``h`` above its starting height."""
    z = ctx.pos(of)[:, 2]
    return _f(z - z[0] > h)


# --------------------------------------------------------------------------------------
# operators: groups


@op("line_residual", (("of", GROUP),))
def _line_residual(ctx, of):
    """Largest distance of the group to its best-fit line (horizontal plane)."""
    return geo.line_residual(_points(ctx, of))


@op("row_error", (("of", GROUP),))
def _row_error(ctx, of):
    """How far a row of cubes is from straight: the gap a ruler laid along it leaves at most (m). Flush on either side
    and centred are equally good, and a cube turned against the row counts with its corner."""
    if missing := [name for name in of if name not in ctx.spec.cubes]:
        raise TraceError(f"row_error needs things declared as cubes under assets, {missing} are not")
    yaw = np.stack([geo.quat_yaw(ctx.quat(name)) for name in of], axis=1)
    return geo.row_error(_points(ctx, of), yaw, [ctx.edge(name) for name in of])


@op("beyond", (("of", ENT), ("line", GROUP)))
def _beyond(ctx, of, line):
    """Distance of an entity from the line through two others, seen from above (m): positive on the left of the way
    from the first to the second, negative on the right."""
    if len(line) != 2:
        raise TraceError(f"beyond needs a line through two things, got {line}")
    start, end = (ctx.pos(name)[:, :2] for name in line)
    return geo.beyond_line(ctx.pos(of)[:, :2], start, end)


@op("anchor_offset", (("of", GROUP),))
def _anchor_offset(ctx, of):
    """Distance of the remaining members to the line through the two farthest-apart members."""
    return geo.anchor_offset(_points(ctx, of))


@op("spread", (("of", GROUP),))
def _spread(ctx, of):
    """Largest pairwise horizontal distance in the group."""
    return geo.spread(_points(ctx, of))


@op("rms_radius", (("of", GROUP),))
def _rms_radius(ctx, of):
    """RMS horizontal distance of the group to its centroid (compactness)."""
    return geo.rms_radius(_points(ctx, of))


@op("gap_cv", (("of", GROUP),))
def _gap_cv(ctx, of):
    """Irregularity of the spacing along the group's row (0 = evenly spaced)."""
    return geo.gap_cv(_points(ctx, of))


@op("centroid_dist", (("of", GROUP), ("to", ENT)))
def _centroid_dist(ctx, of, to):
    """Horizontal distance from the group centroid to an entity."""
    centroid = _points(ctx, of).mean(axis=1)
    return np.linalg.norm(centroid - ctx.pos(to)[:, :2], axis=1)


@op("order_error", (("of", GROUP),), {"axis": (TEXT, "x"), "keys": (LIST, None), "descending": (FLAG, False)})
def _order_error(ctx, of, axis, keys, descending):
    """Share of member pairs whose order along an axis disagrees with their keys (0 = sorted)."""
    if keys is None or len(keys) != len(of):
        raise TraceError(f"order_error needs one key per member ({len(of)}), got {keys!r}")
    column = {"x": 0, "y": 1, "z": 2}[axis]
    coords = np.stack([ctx.pos(name)[:, column] for name in of], axis=1)
    return geo.kendall_distance(coords, [float(k) for k in keys], descending=bool(descending))


@op("max_displacement", (("of", GROUP),))
def _max_displacement(ctx, of):
    """Largest displacement from the start among the group."""
    return np.max([_displacement(ctx, name) for name in of], axis=0)


@op("sum_displacement", (("of", GROUP),))
def _sum_displacement(ctx, of):
    """Total displacement from the start over the group."""
    return np.sum([_displacement(ctx, name) for name in of], axis=0)


@op("sum_path", (("of", GROUP),))
def _sum_path(ctx, of):
    """Total path length travelled by the group so far."""
    return np.sum([geo.cumulative_path(ctx.pos(name)) for name in of], axis=0)


@op("n_moved", (("of", GROUP),), {"eps": (NUM, 0.03)})
def _n_moved(ctx, of, eps):
    """How many members have ever been displaced by more than ``eps``."""
    moved = [np.maximum.accumulate(_displacement(ctx, name)) > eps for name in of]
    return np.sum(moved, axis=0).astype(float)


# --------------------------------------------------------------------------------------
# operators: regions


@op("on", (("a", ENT), ("region", REGION)))
def _on(ctx, a, region):
    """Entity rests on a support region (the highest support beneath it, and not held)."""
    return _f(ctx.resting_on(a, region))


@op("overhang", (("a", ENT), ("region", REGION), ("side", NUM)))
def _overhang(ctx, a, region, side):
    """How far a square footprint of the given side sticks out over the region's edges (m), 0 if it does not."""
    spec = ctx.region(region)
    if spec.shape != "box":
        raise TraceError(f"overhang needs a rectangular region, {region!r} is not one")
    local, _ = ctx.region_local(a, region)
    _, frame = ctx.region_pose(region)
    turn = geo.quat_yaw(ctx.quat(a)) - frame
    half = float(side) / 2.0 * (np.abs(np.cos(turn)) + np.abs(np.sin(turn)))
    return np.maximum(np.abs(local) + half[:, None] - np.asarray(spec.half), 0.0).max(axis=1)


def _shared_area(ctx, block, outline, shapes) -> np.ndarray:
    key = ("shared area", block, outline)
    if key not in ctx._cache:
        corners = [
            geo.rect_corners(shapes[name], ctx.pos(name), geo.quat_yaw(ctx.quat(name))) for name in (block, outline)
        ]
        pairs = [(i, j) for i in range(corners[0].shape[1]) for j in range(corners[1].shape[1])]
        ctx._cache[key] = sum(geo.convex_overlap(corners[0][:, i], corners[1][:, j]) for i, j in pairs)
    return ctx._cache[key]


def _flat_area(shapes, name) -> float:
    return float(sum((x1 - x0) * (y1 - y0) for x0, x1, y0, y1 in shapes[name]))


@op("covers", (("block", ENT), ("outline", ENT), ("shapes", LIST)))
def _covers(ctx, block, outline, shapes):
    """How much of the smaller of two flat shapes lies under or on the other, 0 to 1. ``shapes`` gives for each name
    the rectangles ``[x0, x1, y0, y1]`` it is made of, in its own frame (m)."""
    return _shared_area(ctx, block, outline, shapes) / min(_flat_area(shapes, block), _flat_area(shapes, outline))


@op("middles_apart", (("block", ENT), ("outline", ENT), ("shapes", LIST)))
def _middles_apart(ctx, block, outline, shapes):
    """Horizontal distance (m) between the balance points of two flat shapes, made up as for ``covers``. It says that a
    block has arrived on an outline whichever way it points."""

    def balance_point(name) -> np.ndarray:
        parts = np.array(shapes[name], dtype=float)
        area = (parts[:, 1] - parts[:, 0]) * (parts[:, 3] - parts[:, 2])
        x, y = (np.average((parts[:, k] + parts[:, k + 1]) / 2, weights=area) for k in (0, 2))
        yaw = geo.quat_yaw(ctx.quat(name))
        turned = np.stack([np.cos(yaw) * x - np.sin(yaw) * y, np.sin(yaw) * x + np.cos(yaw) * y], axis=1)
        return ctx.pos(name)[:, :2] + turned

    return np.linalg.norm(balance_point(block) - balance_point(outline), axis=1)


def _best_lay(ctx, block, outline, shapes) -> tuple[float, tuple]:
    key = ("best lay", block, outline)
    if key not in ctx._cache:
        ctx._cache[key] = geo.best_lay(shapes[block], shapes[outline])
    return ctx._cache[key]


@op("off_best_place", (("block", ENT), ("outline", ENT), ("shapes", LIST)))
def _off_best_place(ctx, block, outline, shapes):
    """Horizontal distance (m) of a flat block from the place on an outline where it covers most of it with the edges in
    line (see ``geometry.best_lay``). Made up as for ``covers``."""
    _, (x, y, _) = _best_lay(ctx, block, outline, shapes)
    yaw = geo.quat_yaw(ctx.quat(outline))
    place = np.stack([np.cos(yaw) * x - np.sin(yaw) * y, np.sin(yaw) * x + np.cos(yaw) * y], axis=1)
    return np.linalg.norm(ctx.pos(block)[:, :2] - ctx.pos(outline)[:, :2] - place, axis=1)


@op("well_laid", (("block", ENT), ("outline", ENT), ("shapes", LIST)), {"height": (NUM, 0.005)})
def _well_laid(ctx, block, outline, shapes, height):
    """The area that a flat block covers of an outline, as a share of the most that it could cover there with the edges in
    line, 0 to 1. A block more than ``height`` (m) above where it lay at the start, in a hand or on another block, covers
    nothing. Made up as for ``covers``."""
    most, _ = _best_lay(ctx, block, outline, shapes)
    z = ctx.pos(block)[:, 2]
    return np.where(z - z[0] > height, 0.0, _shared_area(ctx, block, outline, shapes) / most)


@op(
    "laid_on",
    (("block", ENT), ("outlines", GROUP), ("shapes", LIST)),
    {"share": (NUM, 0.667), "askew": (NUM, 0.524), "rest": (NUM, 0.5)},
)
def _laid_on(ctx, block, outlines, shapes, share, askew, rest):
    """On which outline a flat block has been laid: 1 for the first, 2 for the second and so on, 0 for none. It is laid
    where it is ``well_laid`` by ``share``, points at most ``askew`` (rad) away from the best heading there or from that of
    the outline, and has rested like that for ``rest`` seconds: a block that is only pushed across an outline, in however
    many short pushes, is not laid on it."""
    back = max(int(round(rest / ctx.dt)), 1)
    spot, yaw = ctx.pos(block), np.unwrap(geo.quat_yaw(ctx.quat(block)))
    still, named = np.arange(ctx.steps) >= back, np.zeros(ctx.steps)
    for n in range(1, min(back, ctx.steps - 1) + 1):
        away, turned = np.linalg.norm(spot[n:] - spot[:-n], axis=1), np.abs(yaw[n:] - yaw[:-n])
        still[n:] &= (away < 0.002) & (turned < 0.035)
    for number, outline in enumerate(outlines, 1):
        _, (_, _, quarter) = _best_lay(ctx, block, outline, shapes)
        off = yaw - geo.quat_yaw(ctx.quat(outline))
        ways = [np.abs((off - q * np.pi / 2 + np.pi) % (2 * np.pi) - np.pi) <= askew for q in {0, quarter}]
        named[still & np.any(ways, axis=0) & (_well_laid(ctx, block, outline, shapes, 0.005) >= share)] = number
    return named


@op("lies_on", (("block", ENT), ("outlines", GROUP), ("shapes", LIST)), {"share": (NUM, 0.333)})
def _lies_on(ctx, block, outlines, shapes, share):
    """On which outline a flat block lies, however badly: the one of which it covers most, 1 for the first, 2 for the second
    and so on. 0 for none: it covers less than ``share`` of the most that it could cover there (see ``well_laid``)."""
    laps = np.stack([_shared_area(ctx, block, outline, shapes) for outline in outlines])
    shares = np.stack([_well_laid(ctx, block, outline, shapes, 0.005) for outline in outlines])
    most = laps.argmax(axis=0)
    return np.where(shares[most, np.arange(ctx.steps)] >= share, most + 1.0, 0.0)


@op("laid_anew", (("value", SIG),))
def _laid_anew(ctx, value):
    """How often so far ``laid_on`` has come to name another outline than the one it had named last."""
    laid = np.flatnonzero(value > 0)
    moved = np.zeros(ctx.steps)
    moved[laid[1:][np.diff(value[laid]) != 0]] = 1
    return np.cumsum(moved)


@op("unmatched", (("blocks", GROUP), ("outlines", GROUP), ("shapes", LIST)))
def _unmatched(ctx, blocks, outlines, shapes):
    """Area (m2) in which flat outlines and the flat blocks laid on them do not match: what of the outlines stays
    uncovered plus what of the blocks on them lies outside. A block counts for one outline or for none, dealt out so that
    the least stays unmatched: one that lies elsewhere, or sticks out more than it covers, adds nothing. Several blocks may
    share an outline, side by side: where two of them lie on each other, only one of them covers it."""
    gain = [
        [2.0 * _shared_area(ctx, block, outline, shapes) - _flat_area(shapes, block) for outline in outlines]
        for block in blocks
    ]
    on_each_other = {
        (a, b): 2.0 * _shared_area(ctx, blocks[a], blocks[b], shapes) for a, b in combinations(range(len(blocks)), 2)
    }
    best = np.zeros(ctx.steps)
    for dealt in product((None, *range(len(outlines))), repeat=len(blocks)):
        total = sum(gain[block][outline] for block, outline in enumerate(dealt) if outline is not None)
        total = total - sum(lap for (a, b), lap in on_each_other.items() if dealt[a] == dealt[b] is not None)
        best = np.maximum(best, total)
    return sum(_flat_area(shapes, outline) for outline in outlines) - best


def _boxes(parts, name) -> list[tuple[np.ndarray, np.ndarray, bool]]:
    """Middle, half lengths and whether it is round about its x axis, for each part of a thing in its own frame."""
    found = []
    for part in parts[name]:
        ((kind, bounds),) = part.items()
        if kind not in ("box", "rod") or len(bounds) != 6:
            raise TraceError(f"a part of {name!r} is {{box: [x0, x1, y0, y1, z0, z1]}} or {{rod: ...}}, got {part!r}")
        low, high = np.array(bounds[::2], dtype=float), np.array(bounds[1::2], dtype=float)
        found.append(((low + high) / 2, (high - low) / 2, kind == "rod"))
    return found


@op("sticks_up", (("of", ENT), ("region", REGION), ("parts", LIST)))
def _sticks_up(ctx, of, region, parts):
    """How much higher (m) a thing reaches above a region's surface than when it lies flat on it, either way up: 0 if it
    does, more if it leans, stands on edge or lies on something else. On a side on which it is lower than as usual, such as
    a shoe, it is compared with its height on that side. ``parts`` gives for each name the parts it is made of,
    ``{box: [x0, x1, y0, y1, z0, z1]}`` in its own frame (m), or ``{rod: ...}`` for one that is round about its x axis."""
    centre, _ = ctx.region_pose(region)
    attach = ctx.region(region).attach
    up = np.array([0.0, 0.0, 1.0]) if attach is None else geo.quat_rotate(ctx.quat(attach), (0.0, 0.0, 1.0))
    axes, boxes = geo.body_axes(ctx.quat(of)), _boxes(parts, of)
    lean = np.einsum("tkd,td->tk", axes, np.broadcast_to(up, (ctx.steps, 3)))  # how far each axis points up
    from_centre = ((ctx.pos(of) - centre) * up).sum(axis=1)
    tops = []
    for middle, half, round_ in boxes:
        reach = np.abs(lean) * half
        across = np.hypot(reach[:, 1], reach[:, 2]) if round_ else reach[:, 1] + reach[:, 2]
        tops.append(from_centre + lean @ middle + reach[:, 0] + across)
    size = np.max([m + h for m, h, _ in boxes], axis=0) - np.min([m - h for m, h, _ in boxes], axis=0)
    usual = max(middle[2] + half[2] for middle, half, _ in boxes)
    return np.max(tops, axis=0) - np.minimum(usual, size[np.abs(lean).argmax(axis=1)])


def _lying(ctx, of, parts) -> list[tuple]:
    """Middle, axes and half lengths of every part of a thing, where it lies. A rod may have rolled: it is as wide as ever."""
    axes = geo.body_axes(ctx.quat(of))
    level = np.cross((0.0, 0.0, 1.0), axes[:, 0])
    length = np.linalg.norm(level, axis=1, keepdims=True)
    level = np.where(length > 1e-6, level / np.maximum(length, 1e-6), axes[:, 1])
    unrolled = np.stack([axes[:, 0], level, np.cross(axes[:, 0], level)], axis=1)
    return [
        (ctx.pos(of) + geo.quat_rotate(ctx.quat(of), at), unrolled if round_ else axes, half)
        for at, half, round_ in _boxes(parts, of)
    ]


@op("apart", (("a", ENT), ("b", ENT), ("parts", LIST)))
def _apart(ctx, a, b, parts):
    """How far apart two things are where they are nearest, seen from above (m). ``parts`` as for ``sticks_up``."""
    pairs = product(_lying(ctx, a, parts), _lying(ctx, b, parts))
    return np.min([geo.boxes_apart(one, other) for one, other in pairs], axis=0)


@op("between", (("of", ENT), ("a", ENT), ("b", ENT), ("parts", LIST)))
def _between(ctx, of, a, b, parts):
    """The straight line from one point to another runs right through a thing, seen from above: in at one side and out at
    the other, so that neither point lies in it. ``parts`` as for ``sticks_up``."""
    crossed, holds = np.zeros(ctx.steps, dtype=bool), np.zeros(ctx.steps, dtype=bool)
    for at, axes, half in _lying(ctx, of, parts):
        crossed |= geo.line_crosses_box(ctx.pos(a), ctx.pos(b), at, axes, half)
        for point in (ctx.pos(a), ctx.pos(b)):
            holds |= geo.line_crosses_box(point, point, at, axes, half)
    return _f(crossed & ~holds)


@op("spanned", (("of", ENT), ("a", ENT), ("b", ENT), ("parts", LIST)))
def _spanned(ctx, of, a, b, parts):
    """The middle of a thing lies in the space between two others, seen from above: between the sides that the two turn to
    each other. What lies beside one of them, at the end of the other, does not. ``parts`` as for ``sticks_up``."""
    sides = np.concatenate([_side_towards(ctx, a, b, parts), _side_towards(ctx, b, a, parts)], axis=1)
    way = sides - ctx.pos(of)[:, None, :2]
    angles = np.sort(np.arctan2(way[..., 1], way[..., 0]), axis=1)
    gaps = np.diff(np.concatenate([angles, angles[:, :1] + 2 * np.pi], axis=1), axis=1)
    return _f(gaps.max(axis=1) < np.pi)  # an end of a side in every direction: no half of the round is free


def _side_towards(ctx, one, other, parts) -> np.ndarray:
    """The two ends of the side that a thing turns to another, seen from above, ``[T, 2, 2]``: of the four sides of the
    rectangle around it the one beyond which the other lies furthest. It is drawn halfway to the middle of the thing, for a
    shoe is narrower at its toe than there, and something small may lie beside it."""
    axes = geo.body_axes(ctx.quat(one))[:, :2, :2]
    along = np.where(np.linalg.norm(axes[:, :1], axis=2, keepdims=True) > 0.5, axes[:, :1], axes[:, 1:])[:, 0]
    along = along / np.linalg.norm(along, axis=1, keepdims=True)
    frame = np.stack([along, np.stack([-along[:, 1], along[:, 0]], axis=1)], axis=2)
    mine, theirs = (_seen_from_above(ctx, name, parts) @ frame for name in (one, other))
    low, high = mine.min(axis=1), mine.max(axis=1)
    beyond = np.concatenate([theirs.min(axis=1) - high, low - theirs.max(axis=1)], axis=1)
    side, every = beyond.argmax(axis=1), np.arange(len(low))
    ends = np.stack([low, high], axis=1)
    inside = np.where(side < 2, 0.75, 0.25)[:, None]
    ends[every, :, side % 2] = (inside * high + (1 - inside) * low)[every, side % 2][:, None]
    return ends @ frame.transpose(0, 2, 1)


def _seen_from_above(ctx, of, parts) -> np.ndarray:
    """The corners of all parts of a thing where it lies, ``[T, corners, 2]``."""
    signs = np.array(list(product((-1.0, 1.0), repeat=3)))
    return np.concatenate(
        [
            at[:, None, :2] + np.einsum("ck,tkd->tcd", signs * half, axes[:, :, :2])
            for at, axes, half in _lying(ctx, of, parts)
        ],
        axis=1,
    )


@op("in", (("a", ENT), ("region", REGION)))
def _in(ctx, a, region):
    """Entity is inside a region's footprint and height band."""
    return _f(ctx.inside(a, region))


@op("n_on", (("of", GROUP), ("region", REGION)))
def _n_on(ctx, of, region):
    """How many members rest on a support region."""
    return np.sum([ctx.resting_on(name, region) for name in of], axis=0).astype(float)


def _placed(ctx, member, region, carried):
    """Inside the region and in no hand: what is carried across a basket, or still held in it, has not been put there."""
    inside = ctx.inside(member, region)
    if carried or member not in ctx.spec.objects:
        return inside
    return inside & (ctx.held_code(member) == 0)


@op("n_in", (("of", GROUP), ("region", REGION)), {"carried": (FLAG, False)})
def _n_in(ctx, of, region, carried):
    """How many members have been put inside a region: one in a hand does not count unless ``carried``."""
    return np.sum([_placed(ctx, name, region, carried) for name in of], axis=0).astype(float)


@op("weighted_in", (("of", GROUP), ("region", REGION)), {"weights": (LIST, None), "carried": (FLAG, False)})
def _weighted_in(ctx, of, region, weights, carried):
    """Sum of per-member weights over the members put inside a region (pile height, load, value)."""
    if not isinstance(weights, list) or len(weights) != len(of):
        raise TraceError(f"weighted_in needs one weight per member ({len(of)}), got {weights!r}")
    total = np.zeros(ctx.steps)
    for member, weight in zip(of, weights, strict=True):
        total += float(weight) * _placed(ctx, member, region, carried)
    return total


@op("n_allowed", (("of", GROUP), ("slots", REGIONS)), {"allowed": (LIST, None)})
def _n_allowed(ctx, of, slots, allowed):
    """How many members rest, released, in a slot they may use (``allowed``: member -> admissible slots)."""
    if not isinstance(allowed, dict):
        raise TraceError(f"n_allowed needs 'allowed' as a mapping member -> slots, got {allowed!r}")
    total = np.zeros(ctx.steps)
    for member in of:
        admissible = allowed.get(member, slots)
        unknown = set(admissible) - set(slots)
        if unknown:
            raise TraceError(f"n_allowed: 'allowed' names unknown slots {sorted(unknown)} for {member!r}")
        seated = np.zeros(ctx.steps, dtype=bool)
        for slot in admissible:
            seated |= ctx.inside(member, slot)
        total += seated & (ctx.held_code(member) == 0)
    return total


@op("n_common", (("of", GROUP),), {"among": (REGIONS, None)})
def _n_common(ctx, of, among):
    """Largest number of members resting on one and the same support."""
    names = tuple(among) if among is not None else tuple(ctx.spec.support_regions())
    index = np.stack([ctx.support_index(name, names) for name in of], axis=1)
    counts = [(index == i).sum(axis=1) for i in range(len(names))]
    return np.max(counts, axis=0).astype(float)


@op("kind_in", (("of", GROUP), ("region", REGION)), {"kinds": (LIST, None)})
def _kind_in(ctx, of, region, kinds):
    """What all members put inside a region have in common, given a number above 0 for each member (``kinds``): 0 while the
    region is empty, -1 while two members in it differ. One in a hand does not count."""
    if not isinstance(kinds, list) or len(kinds) != len(of) or min(kinds, default=0) <= 0:
        raise TraceError(f"kind_in needs one number above 0 per member ({len(of)}), got {kinds!r}")
    low, high = np.full(ctx.steps, np.inf), np.zeros(ctx.steps)
    for member, kind in zip(of, kinds, strict=True):
        there = _placed(ctx, member, region, False)
        low, high = np.where(there, np.minimum(low, kind), low), np.where(there, np.maximum(high, kind), high)
    return np.where(high == 0, 0.0, np.where(low == high, high, -1.0))


@op("reads_true", (("of", GROUP), ("pads", REGIONS)), {"tokens": (LIST, None)})
def _reads_true(ctx, of, pads, tokens):
    """Every pad holds a released tile and the tiles' tokens, read pad by pad, form a true equation."""
    if not isinstance(tokens, list) or len(tokens) != len(of):
        raise TraceError(f"reads_true needs one token per tile ({len(of)}), got {tokens!r}")
    seated = np.full((ctx.steps, len(pads)), -1, dtype=int)
    for col, pad in enumerate(pads):
        nearest = np.full(ctx.steps, np.inf)
        for row, tile in enumerate(of):
            gap = np.linalg.norm(ctx.pos(tile)[:, :2] - ctx.pos(pad)[:, :2], axis=1)
            better = ctx.inside(tile, pad) & (ctx.held_code(tile) == 0) & (gap < nearest)
            seated[better, col] = row
            nearest[better] = gap[better]
    verdict: dict[tuple[int, ...], float] = {}
    out = np.zeros(ctx.steps)
    for step in range(ctx.steps):
        key = tuple(int(v) for v in seated[step])
        if key not in verdict:
            verdict[key] = float(-1 not in key and solvers.equation_holds([str(tokens[i]) for i in key]))
        out[step] = verdict[key]
    return out


@op("region_dist", (("a", ENT), ("region", REGION)))
def _region_dist(ctx, a, region):
    """Horizontal distance from an entity to a region's footprint (0 above it)."""
    return ctx.footprint_distance(a, region)


# --------------------------------------------------------------------------------------
# operators: contact, grasp, articulation, external


@op("contact", (("a", BODY), ("b", BODY)))
def _contact(ctx, a, b):
    """Any body of ``a`` touches any body of ``b`` this step."""
    return _f(ctx.touching(a, b))


@op("impulse", (("a", BODY), ("b", BODY)))
def _impulse(ctx, a, b):
    """Contact impulse (N*s) exchanged between the two body sets this step."""
    return ctx.impulse(a, b)


@op("held", (("of", ENT),))
def _held(ctx, of):
    """Entity is grasped by any arm."""
    return _f(ctx.held_code(of) > 0)


@op("held_by", (("of", ENT), ("arm", ARM)))
def _held_by(ctx, of, arm):
    """Entity is grasped by the named arm (also true while the other arm holds it too)."""
    return _f((ctx.held_code(of) & ARM_CODES[arm]) > 0)


@op("n_held", (("of", GROUP),))
def _n_held(ctx, of):
    """How many members are grasped."""
    return np.sum([ctx.held_code(name) > 0 for name in of], axis=0).astype(float)


@op("joint", (("name", NAME),))
def _joint(ctx, name):
    """Position of an articulation joint (normalised 0..1 where the recorder says so)."""
    if name not in ctx.trace.joints:
        raise TraceError(f"trace has no joint {name!r}")
    return np.asarray(ctx.trace.joints[name], dtype=float)


@op("ext", (("name", CHANNEL),))
def _ext(ctx, name):
    """A privileged channel the task supplies (fluid fractions, counters, turn flags, ...)."""
    if name not in ctx.trace.channels:
        raise TraceError(f"trace has no channel {name!r}")
    return np.asarray(ctx.trace.channels[name], dtype=float)


@op("grip", (("arm", ARM),))
def _grip(ctx, arm):
    """Gripper opening of an arm (0 closed .. 1 open)."""
    if arm not in ctx.trace.grip:
        raise TraceError(f"trace has no gripper opening for arm {arm!r}")
    return np.asarray(ctx.trace.grip[arm], dtype=float)


# --------------------------------------------------------------------------------------
# operators: arithmetic and logic


@op("sum", variadic=True)
def _sum(ctx, parts):
    """Sum of signals."""
    return np.sum(parts, axis=0)


@op("mul", variadic=True)
def _mul(ctx, parts):
    """Product of signals."""
    return np.prod(parts, axis=0)


@op("min", variadic=True)
def _min(ctx, parts):
    """Element-wise minimum."""
    return np.min(parts, axis=0)


@op("max", variadic=True)
def _max(ctx, parts):
    """Element-wise maximum."""
    return np.max(parts, axis=0)


@op("mean", variadic=True)
def _mean(ctx, parts):
    """Element-wise mean."""
    return np.mean(parts, axis=0)


@op("and", variadic=True)
def _and(ctx, parts):
    """All of the booleans hold."""
    return _f(np.all([_b(p) for p in parts], axis=0))


@op("or", variadic=True)
def _or(ctx, parts):
    """Any of the booleans holds."""
    return _f(np.any([_b(p) for p in parts], axis=0))


@op("count", variadic=True)
def _count(ctx, parts):
    """How many of the booleans hold."""
    return np.sum([_b(p) for p in parts], axis=0).astype(float)


@op("longest_rise", variadic=True)
def _longest_rise(ctx, parts):
    """Length of the longest row of signals, taken in the order they are given but not necessarily side by side, in which
    each is higher than the one before. Signals that are not above 0 are left out."""
    rows = []
    for part in parts:
        longest = np.zeros(ctx.steps)
        for before, length in zip(parts, rows):
            longest = np.maximum(longest, np.where(before < part, length, 0.0))
        rows.append(np.where(part > 0, 1.0 + longest, 0.0))
    return np.max(rows, axis=0)


@op("sub", (("a", SIG), ("b", SIG)))
def _sub(ctx, a, b):
    """a - b."""
    return a - b


@op("div", (("a", SIG), ("b", SIG)))
def _div(ctx, a, b):
    """a / b (0 where b is 0)."""
    return np.divide(a, b, out=np.zeros_like(a, dtype=float), where=np.abs(b) > geo.EPS)


@op("lt", (("a", SIG), ("b", SIG)))
def _lt(ctx, a, b):
    """a < b."""
    return _f(a < b)


@op("le", (("a", SIG), ("b", SIG)))
def _le(ctx, a, b):
    """a <= b."""
    return _f(a <= b)


@op("gt", (("a", SIG), ("b", SIG)))
def _gt(ctx, a, b):
    """a > b."""
    return _f(a > b)


@op("ge", (("a", SIG), ("b", SIG)))
def _ge(ctx, a, b):
    """a >= b."""
    return _f(a >= b)


@op("neg", (("value", SIG),))
def _neg(ctx, value):
    """-value."""
    return -value


@op("abs", (("value", SIG),))
def _abs(ctx, value):
    """|value|."""
    return np.abs(value)


@op("sign", (("value", SIG),))
def _sign(ctx, value):
    """1 where the value is positive, -1 where it is negative, 0 where it is 0."""
    return np.sign(value)


@op("not", (("value", SIG),))
def _not(ctx, value):
    """Boolean negation."""
    return _f(~_b(value))


@op("clip", (("value", SIG), ("lo", NUM), ("hi", NUM)))
def _clip(ctx, value, lo, hi):
    """Clamp into [lo, hi]."""
    return np.clip(value, lo, hi)


@op("near", (("value", SIG), ("target", NUM), ("tol", NUM)))
def _near(ctx, value, target, tol):
    """|value - target| <= tol."""
    return _f(np.abs(value - target) <= tol)


@op("closeness", (("value", SIG), ("scale", NUM)), {"tol": (NUM, 0.0)})
def _closeness(ctx, value, scale, tol):
    """Map a residual to [0, 1]: 1 at or below ``tol``, 0 at or beyond ``scale``."""
    return 1.0 - np.clip((value - tol) / max(scale - tol, geo.EPS), 0.0, 1.0)


@op("ramp", (("value", SIG), ("lo", NUM), ("hi", NUM)))
def _ramp(ctx, value, lo, hi):
    """Linear ramp: 0 at ``lo``, 1 at ``hi`` (``lo`` may exceed ``hi``)."""
    return np.clip((value - lo) / (hi - lo if abs(hi - lo) > geo.EPS else geo.EPS), 0.0, 1.0)


@op("frac", (("value", SIG), ("total", NUM)))
def _frac(ctx, value, total):
    """value / total, clamped to [0, 1]."""
    return np.clip(value / max(total, geo.EPS), 0.0, 1.0)


# --------------------------------------------------------------------------------------
# operators: temporal


@op("latch", (("value", SIG),))
def _latch(ctx, value):
    """True from the first step the boolean holds."""
    return _f(np.maximum.accumulate(_b(value)))


def remembered_param(name: str) -> str:
    """The episode parameter that carries a signal of an earlier attempt over a reset of the scene."""
    return f"remembered/{name}"


@op("remembered", (("signal", TEXT),))
def _remembered(ctx, signal):
    """What a signal listed under ``remembers`` read when the robot reset the scene; 0 in a first attempt."""
    return ctx.const(float(ctx.trace.params.get(remembered_param(signal), 0.0)))


@op("hold", (("value", SIG), ("gate", SIG)))
def _hold(ctx, value, gate):
    """Track and hold: follows the value while the gate is on, keeps its last such value otherwise."""
    index = np.maximum.accumulate(np.where(_b(gate), np.arange(ctx.steps), -1))
    return np.where(index >= 0, np.asarray(value, dtype=float)[np.maximum(index, 0)], 0.0)


@op("cummax", (("value", SIG),))
def _cummax(ctx, value):
    """Running maximum."""
    return np.maximum.accumulate(value)


@op("cummin", (("value", SIG),))
def _cummin(ctx, value):
    """Running minimum."""
    return np.minimum.accumulate(value)


@op("rises", (("value", SIG),), {"gap": (NUM, 0.0)})
def _rises(ctx, value, gap):
    """Number of times the boolean has switched on so far; with ``gap``, only after that many seconds off."""
    truth = _b(value)
    previous = np.concatenate(([False], truth[:-1]))
    onsets = truth & ~previous
    if gap > 0.0:  # a contact that flickers is one contact: an onset counts after a quiet time
        last_on = np.maximum.accumulate(np.where(previous, np.arange(ctx.steps) - 1, -1))  # last step it was on
        quiet = (np.arange(ctx.steps) - 1 - last_on) * ctx.dt
        onsets &= (last_on < 0) | (quiet >= gap - 1e-9)
    return np.cumsum(onsets).astype(float)


@op("falls", (("value", SIG),))
def _falls(ctx, value):
    """Number of times the boolean has switched off so far."""
    truth = _b(value)
    previous = np.concatenate(([truth[0]], truth[:-1]))
    return np.cumsum(~truth & previous).astype(float)


@op("interval_cv", (("value", SIG),))
def _interval_cv(ctx, value):
    """Irregularity of the time between successive switch-ons (0 = perfectly even rhythm)."""
    truth = _b(value)
    previous = np.concatenate(([False], truth[:-1]))
    onsets = np.flatnonzero(truth & ~previous)
    out = np.zeros(ctx.steps)
    for count in range(3, len(onsets) + 1):
        gaps = np.diff(onsets[:count]).astype(float)
        out[onsets[count - 1] :] = float(np.std(gaps) / max(np.mean(gaps), geo.EPS))
    return out


@op("duration", (("value", SIG),))
def _duration(ctx, value):
    """Seconds the boolean has held so far."""
    return np.cumsum(_b(value)) * ctx.dt


@op("delta", (("value", SIG),))
def _delta(ctx, value):
    """Change since the previous step."""
    return np.diff(value, prepend=value[0])


@op("initial", (("value", SIG),))
def _initial(ctx, value):
    """The value at the first step, held constant."""
    return np.full(ctx.steps, float(value[0]))


@op("after", (("value", SIG), ("event", EVENT)))
def _after(ctx, value, event):
    """The signal from the event onwards (0 before it, 0 everywhere if it never fires)."""
    out = np.zeros(ctx.steps)
    if event is not None:
        out[event:] = value[event:]
    return out


@op("before", (("value", SIG), ("event", EVENT)))
def _before(ctx, value, event):
    """The signal up to the event (0 afterwards; the whole signal if it never fires)."""
    out = np.array(value, dtype=float, copy=True)
    if event is not None:
        out[event:] = 0.0
    return out


@op("at", (("value", SIG), ("event", EVENT)))
def _at(ctx, value, event):
    """The value at the event, held from then on (0 until it fires)."""
    out = np.zeros(ctx.steps)
    if event is not None:
        out[event:] = float(value[event])
    return out


@op("fired", (("event", EVENT),))
def _fired(ctx, event):
    """True from the step the event fires."""
    out = np.zeros(ctx.steps)
    if event is not None:
        out[event:] = 1.0
    return out


def static_bodies() -> tuple[str, ...]:
    """Contact bodies that exist in every scene."""
    return (*STATIC_BODIES, *GRIPPER_BODIES)
