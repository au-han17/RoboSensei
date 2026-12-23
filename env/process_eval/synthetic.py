"""Synthetic traces.

Tools that need no simulator:

* :func:`initial_layout` turns ``layout.place`` into starting positions (every object rests
  where the spec puts it).
* :func:`idle_trace` is the episode of a policy that does nothing.  Every spec must score it
  (close to) zero -- the *idle audit*.
* :func:`random_trace` fabricates a random but structurally complete episode; scoring it
  proves that a spec not only type-checks but *executes* end to end.
* :class:`Script` writes a trace by hand, one scripted motion at a time.  The worked example
  (:mod:`env.process_eval.demo`) uses it to compare strategies.
* :class:`Scenario` does the same against a compiled spec: it starts from the spec's own
  layout and supplies every input the spec reads, so a strategy for any task is a few lines
  (see :mod:`env.process_eval.selfcheck`).

None of these replaces a rollout in Isaac Sim: they exercise the evaluator, not the physics.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
import math
from typing import Any

import numpy as np

from env.process_eval.compiler import CompiledSpec
from env.process_eval.errors import SpecError
from env.process_eval.geometry import quat_rotate, yaw_to_quat
from env.process_eval.scorecard import Scorecard
from env.process_eval.spec import MOVABLE_ROLES, ProcessSpec
from env.process_eval.trace import ARM_CODES, EE_ENTITIES, IDENTITY_QUAT, WILDCARD, Trace, TraceBuilder, pair_key

EE_HOME = {"left_ee": (-0.30, -0.35, 0.25), "right_ee": (0.30, -0.35, 0.25), "support_ee": (0.0, 0.45, 0.30)}
WORKSPACE_X = (-0.38, 0.38)
WORKSPACE_Y = (-0.26, 0.20)
REST_HEIGHT = 0.02  # nominal height of an object origin above the surface it rests on
STACK_STEP = 0.035
GROUND_Z = -0.45
IDLE_TOLERANCE = 1.0  # a do-nothing episode may score at most this many SCOPE points
DEFAULT_NOMINAL = (0.0, 0.0, 0.03)  # stand-in for a functional point whose offset the spec does not state


# --------------------------------------------------------------------------------------
# layout


def initial_layout(spec: ProcessSpec) -> dict[str, np.ndarray]:
    """Starting position of every object, consistent with ``layout.place``."""
    wanted: list[tuple[str, str, int, int, bool]] = []  # member, target, index, count, stacked
    nominal: dict[str, np.ndarray] = {}
    for entry in spec.layout["place"]:
        items = entry["what"] if isinstance(entry["what"], list) else [entry["what"]]
        members = [member for item in items for member in spec.groups.get(item, [item])]
        if "at" in entry:  # nominal table coordinates: a row starting at `at`, advancing by `step`
            origin = np.array([*entry["at"], REST_HEIGHT], dtype=float)
            stride = np.array([*entry.get("step", [0.0, 0.0]), 0.0], dtype=float)
            for index, member in enumerate(members):
                nominal[member] = origin + index * stride
            continue
        targets = spec.groups.get(entry["on"], [entry["on"]])
        stacked = bool(entry.get("stack", False))
        per_target: dict[str, list[str]] = {}
        for index, member in enumerate(members):
            per_target.setdefault(targets[index % len(targets)] if len(targets) > 1 else targets[0], []).append(member)
        for target, group in per_target.items():
            wanted.extend((member, target, index, len(group), stacked) for index, member in enumerate(group))

    placed: dict[str, np.ndarray] = dict(nominal)
    on_table = [row for row in wanted if row[1] == "table"]
    cols = max(1, math.ceil(math.sqrt(1.6 * len(on_table))))
    rows = max(1, math.ceil(len(on_table) / cols))
    for index, (member, _, _, _, _) in enumerate(on_table):
        row, col = divmod(index, cols)
        x = WORKSPACE_X[0] + (col + 0.5) * (WORKSPACE_X[1] - WORKSPACE_X[0]) / cols
        y = WORKSPACE_Y[1] - (row + 0.5) * (WORKSPACE_Y[1] - WORKSPACE_Y[0]) / rows
        placed[member] = np.array([x, y, REST_HEIGHT])
    on_ground = [row for row in wanted if row[1] == "ground"]
    for index, (member, _, _, _, _) in enumerate(on_ground):
        side = -1.0 if index % 2 == 0 else 1.0
        placed[member] = np.array([side * (0.62 + 0.2 * (index // 2)), -0.20, GROUND_Z])

    pending = [row for row in wanted if row[1] not in ("table", "ground")]
    while pending:
        remaining = []
        for member, target, index, count, stacked in pending:
            lift = REST_HEIGHT + (STACK_STEP * index if stacked else 0.0)
            spread = 0.0 if stacked or count == 1 else (index / (count - 1) - 0.5) * 1.2
            if target in spec.regions:
                region = spec.regions[target]
                if region.attach is not None and region.attach not in placed:
                    remaining.append((member, target, index, count, stacked))
                    continue
                base = np.zeros(3) if region.attach is None else placed[region.attach]
                axis = 0 if region.half[0] >= region.half[1] else 1
                offset = np.array([region.offset[0], region.offset[1], region.top + lift])
                offset[axis] += spread * region.half[axis]
                placed[member] = base + offset
            elif target in placed:
                placed[member] = placed[target] + np.array([spread * 0.03, 0.0, 0.02 + lift])
            else:
                remaining.append((member, target, index, count, stacked))
        if len(remaining) == len(pending):
            raise SpecError(f"layout cannot be resolved for {[row[0] for row in remaining]}", where=spec.id)
        pending = remaining
    return placed


def _region_anchor(spec: ProcessSpec, name: str, layout: Mapping[str, np.ndarray]) -> np.ndarray:
    region = spec.regions[name]
    base = np.zeros(3) if region.attach is None else layout[region.attach]
    return base + np.array([region.offset[0], region.offset[1], region.top + REST_HEIGHT])


def _static_inputs(compiled: CompiledSpec, trace: Trace, steps: int) -> None:
    """Frames, params and empty contact/hold tables shared by the idle and the random trace."""
    spec, req = compiled.spec, compiled.requirements
    for name in sorted(req.frames):
        frame = spec.frames[name]
        parent = frame.parent
        trace.pos[name] = trace.pos[parent] + quat_rotate(trace.quat[parent], frame.nominal or DEFAULT_NOMINAL)
        trace.quat[name] = trace.quat[parent]
    trace.params = {name: entry["example"] for name, entry in spec.params.items()}
    trace.monitored = set()
    for first, second in sorted(req.contacts):
        if WILDCARD in (first, second):
            body = second if first == WILDCARD else first
            pair = pair_key(body, "table")
        else:
            pair = (first, second)
        trace.monitored.add(pair)
        trace.monitored.add((first, second))
        trace.contacts.setdefault(pair, np.zeros(steps, dtype=bool))
        trace.impulses.setdefault(pair, np.zeros(steps))


def idle_trace(compiled: CompiledSpec, *, steps: int = 60, dt: float = 0.05) -> Trace:
    """The episode of a policy that does nothing: the scene stays as laid out, arms at home."""
    spec, req = compiled.spec, compiled.requirements
    layout = initial_layout(spec)
    trace = Trace(dt=dt)
    identity = np.tile(np.array([1.0, 0.0, 0.0, 0.0]), (steps, 1))
    for name, position in layout.items():
        trace.pos[name] = np.tile(position, (steps, 1))
        trace.quat[name] = identity.copy()
        trace.held[name] = np.zeros(steps, dtype=np.int8)
    for name in spec.ee_entities():
        trace.pos[name] = np.tile(np.array(EE_HOME[name]), (steps, 1))
        trace.quat[name] = identity.copy()
    _static_inputs(compiled, trace, steps)
    for name in sorted(req.joints):
        trace.joints[name] = np.zeros(steps)
    for name in sorted(req.channels):
        trace.channels[name] = np.full(steps, _first(spec.channels[name]["example"]))
    for arm in sorted(req.grip):
        trace.grip[arm] = np.ones(steps)
    trace.validate()
    return trace


def random_trace(compiled: CompiledSpec, *, steps: int = 240, seed: int = 0, dt: float = 0.05) -> Trace:
    """A random episode that supplies every input ``compiled`` requires.

    Fixtures stay put; loose objects are carried between regions, other objects and their
    starting places; contacts, joints, channels and marks are filled with plausible noise.
    """
    rng = np.random.default_rng(seed)
    spec, req = compiled.spec, compiled.requirements
    layout = initial_layout(spec)
    trace = Trace(dt=dt)
    identity = np.tile(np.array([1.0, 0.0, 0.0, 0.0]), (steps, 1))

    anchors = [_region_anchor(spec, name, layout) for name in spec.regions if name != "table"]
    anchors.extend(position + np.array([0.0, 0.0, 0.03]) for position in layout.values())
    for name in sorted(layout):
        if spec.role_of(name) in MOVABLE_ROLES:
            pos, busy = _wander(rng, layout[name], anchors, steps)
            trace.pos[name] = pos
            trace.quat[name] = _headings(rng, steps, tumble=rng.random() < 0.15)
            codes = np.zeros(steps, dtype=np.int8)
            codes[busy] = ARM_CODES["left" if rng.random() < 0.5 else "right"]
            trace.held[name] = codes
        else:
            trace.pos[name] = np.tile(layout[name], (steps, 1))
            trace.quat[name] = identity.copy()
            trace.held[name] = np.zeros(steps, dtype=np.int8)
    for name in spec.ee_entities():
        trace.pos[name], _ = _wander(rng, np.array(EE_HOME[name]), anchors, steps)
        trace.quat[name] = identity.copy()

    _static_inputs(compiled, trace, steps)
    _fold_keypoints(rng, compiled, trace, steps)
    for pair in list(trace.contacts):
        touching = _bursts(rng, steps)
        trace.contacts[pair] = touching
        trace.impulses[pair] = touching * rng.uniform(0.0, 0.6, size=steps)
    for name in sorted(req.joints):
        trace.joints[name] = _ramp(steps, rng.uniform(0.0, 1.0, size=4))
    for name in sorted(req.channels):
        trace.channels[name] = _from_example(spec.channels[name]["example"], steps)
    for arm in sorted(req.grip):
        trace.grip[arm] = _ramp(steps, rng.uniform(0.0, 1.0, size=4))
    for name in sorted(req.marks):
        trace.marks[name] = sorted(int(v) for v in rng.choice(np.arange(5, steps - 5), size=4, replace=False))
    trace.validate()
    return trace


@dataclass
class DryRun:
    """Result of executing a spec on synthetic episodes."""

    task: str
    idle: Scorecard
    random: list[Scorecard]

    @property
    def idle_ok(self) -> bool:
        return self.idle.total <= IDLE_TOLERANCE and not self.idle.success

    def problems(self) -> list[str]:
        found = []
        if self.idle.total > IDLE_TOLERANCE:
            paid = [f"{m.axis}.{m.id}={m.value:.2f}" for m in self.idle.metrics if m.value > 1e-6]
            found.append(f"idle episode scores {self.idle.total:.1f} (limit {IDLE_TOLERANCE}): {', '.join(paid)}")
        if self.idle.success:
            found.append("idle episode counts as a success")
        return found


def dry_run(compiled: CompiledSpec, *, seeds: Sequence[int] = (0, 1, 2), steps: int = 240) -> DryRun:
    """Score the idle episode and a few random ones; also checks the dense-reward identity."""
    idle = compiled.run(idle_trace(compiled))
    cards = []
    for seed in seeds:
        trace = random_trace(compiled, steps=steps, seed=seed)
        evaluation = compiled.run(trace)
        reward = compiled.dense_reward(trace)
        drift = abs(float(reward.score_increment.sum()) - (evaluation.score[-1] - evaluation.score[0]))
        if drift > 1e-9 or not np.all(np.isfinite(reward.reward)):
            raise SpecError("dense reward does not telescope to the final score", where=compiled.id)
        cards.append(evaluation.scorecard)
    return DryRun(task=compiled.id, idle=idle.scorecard, random=cards)


def _wander(rng: np.random.Generator, origin: np.ndarray, anchors: Sequence[np.ndarray], steps: int):
    """Piecewise motion between a few waypoints with rests in between."""
    pos = np.tile(origin, (steps, 1)).astype(float)
    busy = np.zeros(steps, dtype=bool)
    cursor = int(rng.integers(5, max(6, steps // 4)))
    here = origin.astype(float)
    while cursor < steps - 10:
        length = int(rng.integers(8, 30))
        stop = min(steps - 1, cursor + length)
        choice = rng.random()
        if choice < 0.65 and anchors:
            goal = np.array(anchors[int(rng.integers(len(anchors)))], dtype=float) + rng.normal(0.0, 0.006, size=3)
        elif choice < 0.8:
            goal = origin.astype(float)
        else:
            goal = np.array([rng.uniform(*WORKSPACE_X), rng.uniform(*WORKSPACE_Y), REST_HEIGHT])
        alpha = np.linspace(0.0, 1.0, stop - cursor + 1)[:, None]
        segment = here + alpha * (goal - here)
        segment[:, 2] += 0.06 * np.sin(np.pi * alpha[:, 0])
        pos[cursor : stop + 1] = segment
        pos[stop + 1 :] = goal
        busy[cursor:stop] = True
        here = goal
        cursor = stop + int(rng.integers(8, 40))
    return pos, busy


def _fold_keypoints(rng: np.random.Generator, compiled: CompiledSpec, trace: Trace, steps: int) -> None:
    """Keypoints of a deformable object move on their own: fold each one onto a sibling at random."""
    spec = compiled.spec
    soft = [name for name in sorted(compiled.requirements.frames) if spec.frames[name].keypoint is not None]
    for name in soft:
        siblings = [other for other in soft if other != name and spec.frames[other].parent == spec.frames[name].parent]
        if not siblings or rng.random() < 0.25:
            continue
        partner = siblings[int(rng.integers(len(siblings)))]
        begin = int(rng.integers(10, max(11, steps // 2)))
        stop = min(steps - 1, begin + int(rng.integers(10, 40)))
        blend = np.clip((np.arange(steps) - begin) / max(1, stop - begin), 0.0, 1.0)[:, None]
        rest = np.asarray(spec.frames[partner].nominal or DEFAULT_NOMINAL) - np.asarray(
            spec.frames[name].nominal or DEFAULT_NOMINAL
        )
        shift = quat_rotate(trace.quat[spec.frames[name].parent], tuple(rest))
        lift = 0.04 * np.sin(np.pi * blend[:, 0])[:, None] * np.array([0.0, 0.0, 1.0])
        trace.pos[name] = trace.pos[name] + blend * shift + lift


def _headings(rng: np.random.Generator, steps: int, *, tumble: bool) -> np.ndarray:
    quat = yaw_to_quat(_ramp(steps, rng.uniform(-np.pi, np.pi, size=3)))
    if tumble:
        begin = int(rng.integers(steps // 3, 2 * steps // 3))
        quat[begin:] = np.array([np.cos(0.6), np.sin(0.6), 0.0, 0.0])
    return quat


def _ramp(steps: int, levels: np.ndarray) -> np.ndarray:
    return np.interp(np.arange(steps), np.linspace(0, steps - 1, len(levels)), levels)


def _bursts(rng: np.random.Generator, steps: int) -> np.ndarray:
    touching = np.zeros(steps, dtype=bool)
    for _ in range(int(rng.integers(1, 4))):
        begin = int(rng.integers(10, steps - 20))
        touching[begin : begin + int(rng.integers(3, 15))] = True
    return touching


def _first(example: Any) -> float:
    return float(example[0]) if isinstance(example, list) else float(example)


def _from_example(example: Any, steps: int) -> np.ndarray:
    if not isinstance(example, list):
        return np.full(steps, float(example))
    return _ramp(steps, np.asarray(example, dtype=float))


# --------------------------------------------------------------------------------------
# scripted traces


class Script:
    """Write an episode as a sequence of scripted motions.

    Poses are ``(x, y, z)`` plus a heading; everything not mentioned in a step stays where it
    is.  Contacts and grasps are declared explicitly, so a script states exactly what a
    recorder would have observed.
    """

    def __init__(self, dt: float, poses: Mapping[str, Sequence[float]], *, yaw: Mapping[str, float] | None = None):
        self.dt = dt
        self.pos = {name: np.asarray(value, dtype=float).copy() for name, value in poses.items()}
        self.yaw = {name: float((yaw or {}).get(name, 0.0)) for name in poses}
        for name, home in EE_HOME.items():
            if name != "support_ee":
                self.pos.setdefault(name, np.asarray(home, dtype=float).copy())
                self.yaw.setdefault(name, 0.0)
        self.home = {name: self.pos[name].copy() for name in EE_ENTITIES if name in self.pos}
        self.builder = TraceBuilder(dt)
        self.monitored: set[tuple[str, str]] = set()
        self._frame()

    def monitor(self, pairs: Iterable[tuple[str, str]]) -> None:
        self.monitored.update(pair_key(a, b) for a, b in pairs)

    def _frame(
        self, *, contacts: Mapping[tuple[str, str], float] | None = None, held: Mapping[str, str] | None = None
    ) -> None:
        poses = {name: (self.pos[name].copy(), yaw_to_quat(self.yaw[name])) for name in self.pos}
        everything = {name: None for name in self.pos if name not in EE_ENTITIES}
        everything.update(held or {})
        self.builder.add_frame(poses, contacts=dict(contacts or {}), held=everything)

    def wait(self, steps: int, **kwargs: Any) -> None:
        for _ in range(steps):
            self._frame(**kwargs)

    def move(
        self,
        targets: Mapping[str, Sequence[float]],
        steps: int,
        *,
        lift: float = 0.0,
        yaw: Mapping[str, float] | None = None,
        held: Mapping[str, str] | None = None,
        contacts: Mapping[tuple[str, str], float] | None = None,
    ) -> None:
        """Move the named entities in straight lines (with an optional arc of height ``lift``)."""
        begin = {name: self.pos[name].copy() for name in targets}
        begin_yaw = {name: self.yaw[name] for name in (yaw or {})}
        for index in range(1, steps + 1):
            alpha = index / steps
            for name, goal in targets.items():
                self.pos[name] = begin[name] + alpha * (np.asarray(goal, dtype=float) - begin[name])
                self.pos[name][2] += lift * np.sin(np.pi * alpha)
            for name, goal in (yaw or {}).items():
                self.yaw[name] = begin_yaw[name] + alpha * (goal - begin_yaw[name])
            self._frame(contacts=contacts, held=held)

    def carry(
        self, arm: str, item: str, goal: Sequence[float], steps: int, *, lift: float = 0.06, yaw: float | None = None
    ) -> None:
        """Pick ``item`` with ``arm`` and set it down at ``goal`` (reach, carry, release)."""
        ee = f"{arm}_ee"
        above = self.pos[item] + np.array([0.0, 0.0, 0.10])
        self.move({ee: above}, max(4, steps // 3))
        grasp = {item: arm}
        gripper = {(f"{arm}_gripper", item): 0.02}
        goal = np.asarray(goal, dtype=float)
        targets = {item: goal, ee: goal + np.array([0.0, 0.0, 0.10])}
        self.move(targets, steps, lift=lift, held=grasp, contacts=gripper, yaw=None if yaw is None else {item: yaw})
        self.wait(2)

    def go_home(self, steps: int = 12) -> None:
        self.move({name: home for name, home in self.home.items()}, steps)

    def build(self, params: Mapping[str, Any] | None = None) -> Trace:
        trace = self.builder.build(params)
        trace.monitored = set(self.monitored) if self.monitored else None
        return trace


class Scenario:
    """Script an episode against a compiled spec, starting from its nominal layout.

    Unlike :class:`Script` a scenario knows the spec: every object starts where
    ``layout.place`` puts it, functional frames follow their parents, and the joints,
    channels, parameters and contact pairs the spec reads are all present in the trace.
    A strategy is then a handful of ``carry`` / ``move`` / ``joint`` / ``mark`` calls.
    """

    def __init__(
        self,
        compiled: CompiledSpec,
        *,
        dt: float = 0.05,
        params: Mapping[str, Any] | None = None,
        start: Mapping[str, Sequence[float]] | None = None,
        yaw: Mapping[str, float] | None = None,
    ):
        spec, req = compiled.spec, compiled.requirements
        self.compiled = compiled
        self.dt = float(dt)
        self.pos = {name: np.asarray(value, dtype=float).copy() for name, value in initial_layout(spec).items()}
        for name, value in (start or {}).items():  # starting positions that differ from the nominal layout
            if name not in self.pos:
                raise SpecError(f"{name!r} is not an object of this spec", where=compiled.id)
            self.pos[name] = np.asarray(value, dtype=float).copy()
        self.objects = sorted(self.pos)
        # Keypoints of deformable objects move on their own (folding): script them like objects.
        self.soft = sorted(name for name in req.frames if spec.frames[name].keypoint is not None)
        for name in self.soft:
            frame = spec.frames[name]
            self.pos[name] = self.pos[frame.parent] + np.asarray(frame.nominal or DEFAULT_NOMINAL, dtype=float)
        for name in spec.ee_entities():
            self.pos[name] = np.asarray(EE_HOME[name], dtype=float).copy()
        self.quat = {name: np.asarray(IDENTITY_QUAT, dtype=float) for name in self.pos}
        for name, angle in (yaw or {}).items():  # starting headings (rad about z) that are not zero
            if name not in self.pos:
                raise SpecError(f"{name!r} is not an object of this spec", where=compiled.id)
            self.quat[name] = np.asarray(yaw_to_quat(float(angle)), dtype=float)
        self.home = {name: self.pos[name].copy() for name in spec.ee_entities()}
        self.holding: dict[str, str | list[str]] = {}
        self.joints = {name: 0.0 for name in sorted(req.joints)}
        self.channels = {name: _first(spec.channels[name]["example"]) for name in sorted(req.channels)}
        self.grip = {arm: 1.0 for arm in sorted(req.grip)}
        self.params = {name: entry["example"] for name, entry in spec.params.items()}
        self.params.update(params or {})
        self.builder = TraceBuilder(self.dt)
        self.step()

    # -- where things are ---------------------------------------------------------------
    def region(self, name: str, *, above: float = 0.0) -> np.ndarray:
        """Centre of a region's surface right now (optionally raised by ``above``)."""
        region = self.compiled.spec.regions[name]
        local = np.array([region.offset[0], region.offset[1], region.top + above])
        if region.attach is None:
            return local
        return self.pos[region.attach] + quat_rotate(self.quat[region.attach][None, :], tuple(local))[0]

    # -- time ---------------------------------------------------------------------------
    def step(self, count: int = 1, *, contacts: Mapping[tuple[str, str], float] | None = None) -> None:
        """Record ``count`` control steps of the current state."""
        for _ in range(count):
            self.builder.add_frame(
                {name: (self.pos[name].copy(), self.quat[name].copy()) for name in self.pos},
                contacts=dict(contacts or {}),
                held={name: self.holding.get(name) for name in self.objects},
                joints=self.joints,
                channels=self.channels,
                grip=self.grip,
            )

    def mark(self, name: str) -> None:
        """An external event (the demonstration ended, the opponent moved) happens now."""
        self.builder.mark(name)

    # -- motion -------------------------------------------------------------------------
    def move(
        self,
        targets: Mapping[str, Sequence[float]],
        steps: int = 10,
        *,
        lift: float = 0.0,
        contacts: Mapping[tuple[str, str], float] | None = None,
        joints: Mapping[str, float] | None = None,
    ) -> None:
        """Move entities in straight lines over ``steps`` steps, with an arc of height ``lift``.

        ``joints`` are driven to the given values over the same steps, so that one arm can work
        an articulation while the other carries something.
        """
        begin = {name: self.pos[name].copy() for name in targets}
        joint_begin = {name: self.joints[name] for name in joints or {}}
        for index in range(1, steps + 1):
            alpha = index / steps
            for name, goal in targets.items():
                self.pos[name] = begin[name] + alpha * (np.asarray(goal, dtype=float) - begin[name])
                self.pos[name][2] += lift * np.sin(np.pi * alpha)
            for name, value in (joints or {}).items():
                self.joints[name] = joint_begin[name] + alpha * (value - joint_begin[name])
            self.step(contacts=contacts)

    def reach(self, arm: str, target: Sequence[float], steps: int = 6, *, above: float = 0.10) -> None:
        """Bring an end-effector over a point."""
        self.move({f"{arm}_ee": np.asarray(target, dtype=float) + np.array([0.0, 0.0, above])}, steps)

    def grasp(self, arm: str, item: str, steps: int = 6) -> None:
        self.reach(arm, self.pos[item], steps)
        held = self.holding.get(item)
        self.holding[item] = arm if held is None else [*([held] if isinstance(held, str) else held), arm]
        self.step(contacts={(f"{arm}_gripper", item): 0.02})

    def release(self, item: str, steps: int = 2) -> None:
        self.holding.pop(item, None)
        self.step(steps)

    def carry(
        self,
        arm: str,
        item: str,
        goal: Sequence[float],
        steps: int = 12,
        *,
        lift: float = 0.08,
        quat: Sequence[float] | None = None,
        release: bool = True,
    ) -> None:
        """Pick ``item`` with ``arm``, set it down at ``goal`` (optionally re-oriented) and let go."""
        if self.holding.get(item) != arm:
            self.grasp(arm, item)
        goal = np.asarray(goal, dtype=float)
        touching = {(f"{arm}_gripper", item): 0.02}
        if quat is not None:
            self.quat[item] = np.asarray(quat, dtype=float)
        self.move({item: goal, f"{arm}_ee": goal + np.array([0.0, 0.0, 0.10])}, steps, lift=lift, contacts=touching)
        if release:
            self.release(item)

    def go_home(self, steps: int = 10) -> None:
        self.move(dict(self.home), steps)

    # -- articulations and task logic -----------------------------------------------------
    def joint(
        self, name: str, value: float, steps: int = 4, *, contacts: Mapping[tuple[str, str], float] | None = None
    ) -> None:
        """Drive an articulation joint to ``value``."""
        begin = self.joints[name]
        for index in range(1, steps + 1):
            self.joints[name] = begin + (value - begin) * index / steps
            self.step(contacts=contacts)

    def press(self, name: str, steps: int = 3) -> None:
        """Push a spring button down and let it come back up."""
        self.joint(name, 1.0, steps)
        self.joint(name, 0.0, steps)

    def channel(self, name: str, value: float) -> None:
        if name not in self.channels:
            raise SpecError(f"the spec reads no channel {name!r}", where=self.compiled.id)
        self.channels[name] = float(value)

    # -- result -------------------------------------------------------------------------
    def build(self) -> Trace:
        trace = self.builder.build(self.params)
        params = trace.params
        soft = {name: trace.pos[name].copy() for name in self.soft}
        _static_inputs(self.compiled, trace, trace.steps)
        trace.pos.update(soft)
        trace.params = params
        trace.validate()
        return trace
