"""Plan oracles: decisions that are hard to find and easy to verify.

Each upgraded task hides at least one *decision* in the scene -- which surface to gather
on, which order to visit, which slot each object gets, which move sequence solves the
puzzle.  The robot has to find a good option; the evaluator can enumerate the options and
score the one the robot actually took.

Every oracle returns a :class:`DecisionResult` with

* ``regret``   -- (observed cost - optimal cost) / (reference cost - optimal cost), in [0, 1]
* ``progress`` -- how much of the decision was actually carried out, in [0, 1]
* ``quality``  -- ``progress * (1 - regret)``: no credit without commitment

Multi-step decisions use a *cost-to-go correction*: the observed cost is what was spent so
far plus the optimal cost of finishing from the current state, so the score is meaningful
at any point of an episode, not only at the end.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from itertools import permutations
import math
from typing import Any

import numpy as np

from kata import solvers
from kata.errors import SpecError, TraceError
from kata.geometry import common_prefix, levenshtein, lis_length
from kata.signals import EventFn, Program, RunContext
from kata.trace import ARM_CODES

CHECK_PERIOD = 0.0  # seconds between two evaluations of a decision that unfolds over time (0: every step)


@dataclass
class DecisionResult:
    id: str
    oracle: str
    quality: float
    regret: float
    progress: float
    optimal_cost: float | None = None
    observed_cost: float | None = None
    reference_cost: float | None = None
    choice: Any = None
    optimal_choice: Any = None
    committed_at: int | None = None
    detail: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "oracle": self.oracle,
            "quality": round(self.quality, 4),
            "regret": round(self.regret, 4),
            "progress": round(self.progress, 4),
            "optimal_cost": _round(self.optimal_cost),
            "observed_cost": _round(self.observed_cost),
            "reference_cost": _round(self.reference_cost),
            "choice": self.choice,
            "optimal_choice": self.optimal_choice,
            "committed_at": self.committed_at,
            "detail": self.detail,
        }


def _round(value: float | None) -> float | None:
    return None if value is None or not math.isfinite(value) else round(float(value), 4)


Evaluate = Callable[[RunContext, "int | None"], DecisionResult]


@dataclass
class DecisionNode:
    """A compiled decision.

    ``lump`` decisions (a single commitment such as "which surface") are scored once, at
    their commit event.  Other decisions are scored on the state reached so far, again and
    again as the plan unfolds, so their quality is paid out when it is earned.  The schedule
    of those evaluations does not depend on how long the episode turns out to be: the value
    at step ``t`` is a function of the episode up to ``t`` only.
    """

    id: str
    oracle: str
    doc: str
    evaluate: Evaluate
    commit: EventFn | None
    lump: bool

    def run(self, ctx: RunContext) -> tuple[DecisionResult, np.ndarray]:
        series = np.zeros(ctx.steps)
        last = ctx.steps - 1
        if self.lump:
            when = self.commit(ctx) if self.commit is not None else None
            result = self.evaluate(ctx, when)
            if when is not None:
                series[when:] = result.quality
                result.committed_at = when
            return result, series
        end = last
        if self.commit is not None:
            when = self.commit(ctx)
            if when is not None:
                end = when
        stride = max(1, int(round(CHECK_PERIOD / ctx.dt)))
        marks = sorted(set(range(0, end + 1, stride)) | {end})
        result = None
        for position, mark in enumerate(marks):
            result = self.evaluate(ctx, mark)
            stop = marks[position + 1] if position + 1 < len(marks) else ctx.steps
            series[mark:stop] = result.quality
        assert result is not None
        result.committed_at = end
        return result, series


@dataclass(frozen=True)
class OracleDef:
    name: str
    required: tuple[str, ...]
    optional: tuple[str, ...]
    build: Callable[[Program, str, dict[str, Any], str], DecisionNode]
    summary: str


ORACLES: dict[str, OracleDef] = {}


def oracle(name: str, required: tuple[str, ...], optional: tuple[str, ...] = (), summary: str = ""):
    def register(fn):
        ORACLES[name] = OracleDef(name, required, optional, fn, summary)
        return fn

    return register


def compile_decision(program: Program, name: str, cfg: Any) -> DecisionNode:
    where = f"decisions.{name}"
    if not isinstance(cfg, dict) or "oracle" not in cfg:
        raise SpecError("a decision needs 'oracle: <type>'", where=where)
    definition = ORACLES.get(cfg["oracle"])
    if definition is None:
        raise SpecError(f"unknown oracle {cfg['oracle']!r}; available: {sorted(ORACLES)}", where=where)
    allowed = set(definition.required) | set(definition.optional) | {"oracle", "doc", "at"}
    extra = set(cfg) - allowed
    if extra:
        raise SpecError(f"unknown keys {sorted(extra)} for oracle {definition.name}", where=where)
    missing = [key for key in definition.required if key not in cfg]
    if missing:
        raise SpecError(f"oracle {definition.name} needs {missing}", where=where)
    node = definition.build(program, name, cfg, where)
    node.doc = str(cfg.get("doc", ""))
    return node


# --------------------------------------------------------------------------------------
# shared helpers


def _commit(program: Program, cfg: dict[str, Any], where: str) -> EventFn | None:
    return program.event(cfg["at"], f"{where}.at") if "at" in cfg else None


def _reference(cfg: dict[str, Any], where: str, default: str, allowed: tuple[str, ...] = ("worst", "random")) -> str:
    reference = cfg.get("reference", default)
    if reference not in allowed:
        raise SpecError("reference must be " + " or ".join(map(repr, allowed)), where=where)
    return reference


def _free(ctx: RunContext, item: str, step: int) -> bool:
    """In no hand at this step. An oracle that asks this declares the item in ``program.req.held``."""
    held = ctx.trace.held.get(item)
    return held is None or int(held[step]) == 0


def _objects(program: Program, value: Any, where: str) -> list[str]:
    members = program.group(value, where, {})
    for member in members:
        if member not in program.spec.objects:
            raise SpecError(f"{member!r} is not an object", where=where)
    return members


def _slots(program: Program, value: Any, where: str) -> tuple[list[str], bool]:
    """Resolve a slot list; returns (names, are_regions)."""
    names = program.names(value, where, {})
    if all(name in program.spec.regions for name in names):
        return [program.region(name, where, {}) for name in names], True
    return [program.entity(name, where, {}) for name in names], False


def _first_move(ctx: RunContext, item: str, eps: float, upto: int) -> int | None:
    pos = ctx.pos(item)[: upto + 1]
    hits = np.flatnonzero(np.linalg.norm(pos - pos[0], axis=1) > eps)
    return int(hits[0]) if hits.size else None


def _visit_order(ctx: RunContext, items: list[str], eps: float, upto: int) -> list[int]:
    times = [(_first_move(ctx, item, eps, upto), index) for index, item in enumerate(items)]
    return [index for when, index in sorted(t for t in times if t[0] is not None)]


def _undecided(name: str, kind: str, **extra: Any) -> DecisionResult:
    return DecisionResult(id=name, oracle=kind, quality=0.0, regret=1.0, progress=0.0, **extra)


def _labels(values: Any, expected: int | None, what: str) -> list:
    if not isinstance(values, list) or (expected is not None and len(values) != expected):
        raise TraceError(f"{what} must be a list" + (f" of {expected} entries" if expected is not None else ""))
    return values


# --------------------------------------------------------------------------------------
# single commitments


@oracle(
    "support_choice",
    required=("objects", "candidates"),
    optional=("need", "feasible", "cost", "lift_cost", "reference", "hold", "weights", "clearance"),
    summary="Which surface should all the objects be gathered on? Cost = total travel to reach it, or with "
    "'cost: lifted' the weight of what has to be lifted to get there, however far; "
    "a surface is feasible only if it can hold them. 'weights' (one per object, e.g. its mass) "
    "turns travel into transport work; 'clearance' (one per object, half its size) is how far past "
    "an edge its centre has to go to stand on a surface or to come clear of one. "
    "'reference: next_best' gives nothing for any surface but the best.",
)
def _support_choice(program: Program, name: str, cfg: dict[str, Any], where: str) -> DecisionNode:
    objects = _objects(program, cfg["objects"], f"{where}.objects")
    candidates = program.region_list(cfg["candidates"], f"{where}.candidates", {})
    for candidate in candidates:
        if program.spec.regions[candidate].kind != "support":
            raise SpecError(f"candidate {candidate!r} is not a support region", where=where)
    need = cfg.get("need")
    if need is not None and (not isinstance(need, dict) or set(need) - {"span", "depth"}):
        raise SpecError("need accepts span and depth (metres)", where=where)
    feasible_list = program.values(cfg["feasible"], f"{where}.feasible") if "feasible" in cfg else None
    lift_cost = float(cfg.get("lift_cost", 1.0))
    cost_kind = cfg.get("cost", "travel")
    if cost_kind not in ("travel", "lifted"):
        raise SpecError(f"cost is travel or lifted, got {cost_kind!r}", where=where)
    reference = _reference(cfg, where, "worst", ("worst", "random", "next_best"))
    hold = int(cfg.get("hold", 5))
    weights_get = program.values(cfg["weights"], f"{where}.weights") if "weights" in cfg else None
    clearance_get = program.values(cfg["clearance"], f"{where}.clearance") if "clearance" in cfg else None
    commit = _commit(program, cfg, where)

    def gathered_at(ctx: RunContext) -> int | None:
        together = np.zeros(ctx.steps, dtype=bool)
        for candidate in candidates:
            together |= np.all([ctx.resting_on(obj, candidate) for obj in objects], axis=0)
        run = np.convolve(together.astype(int), np.ones(hold, dtype=int), mode="full")[: ctx.steps]
        hits = np.flatnonzero(run >= hold)
        return int(hits[0]) if hits.size else None

    def evaluate(ctx: RunContext, when: int | None) -> DecisionResult:
        supports = ctx.spec.support_regions()
        allowed = None if feasible_list is None else set(_labels(feasible_list(ctx), None, "feasible"))
        weights = (
            [1.0] * len(objects)
            if weights_get is None
            else [float(v) for v in _labels(weights_get(ctx), len(objects), f"decision {name}: weights")]
        )
        clearances = (
            [0.0] * len(objects)
            if clearance_get is None
            else [float(v) for v in _labels(clearance_get(ctx), len(objects), f"decision {name}: clearance")]
        )
        costs: dict[str, float] = {}
        feasible: dict[str, bool] = {}
        for candidate in candidates:
            region = ctx.region(candidate)
            fits = True
            if need is not None:
                fits = max(region.size) >= float(need.get("span", 0.0)) and min(region.size) >= float(
                    need.get("depth", 0.0)
                )
            if allowed is not None:
                fits = fits and candidate in allowed
            top = float(ctx.region_pose(candidate)[0][0, 2])
            total = 0.0
            for obj, weight, clearance in zip(objects, weights, clearances, strict=True):
                if ctx.resting_on(obj, candidate)[0]:
                    continue
                if cost_kind == "lifted":
                    total += weight
                    continue
                current = int(ctx.support_index(obj)[0])
                current_top = (
                    float(ctx.region_pose(supports[current])[0][0, 2]) if current >= 0 else float(ctx.pos(obj)[0, 2])
                )
                reach = float(ctx.footprint_distance(obj, candidate)[0])
                if reach <= 0.0 and current >= 0 and current_top > top:
                    # The candidate lies underneath the fixture the object sits on: the object
                    # first has to clear that fixture's footprint before it can come down.
                    reach = float(ctx.exit_distance(obj, supports[current])[0])
                total += weight * (reach + clearance + lift_cost * abs(top - current_top))
            costs[candidate] = total
            feasible[candidate] = fits
        options = [costs[c] for c in candidates if feasible[c]]
        if not options:
            raise TraceError(f"decision {name}: no candidate surface can hold the objects")
        optimal = min(options)
        if reference == "next_best":  # surfaces that cost the same are equally good
            ref = min((cost for cost in options if cost > optimal + 1e-9), default=optimal)
        else:
            ref = max(options) if reference == "worst" else sum(options) / len(options)
        best = min((c for c in candidates if feasible[c]), key=lambda c: costs[c])
        detail = {"costs": {c: round(v, 4) for c, v in costs.items()}, "feasible": feasible}
        chosen = None
        if when is not None:
            for candidate in candidates:
                if all(ctx.resting_on(obj, candidate)[when] for obj in objects):
                    chosen = candidate
                    break
        if chosen is None or not feasible[chosen]:
            return _undecided(
                name,
                "support_choice",
                optimal_cost=optimal,
                reference_cost=ref,
                choice=chosen,
                optimal_choice=best,
                detail=detail,
            )
        regret = solvers.norm_regret(costs[chosen], optimal, ref)
        return DecisionResult(
            id=name,
            oracle="support_choice",
            quality=1.0 - regret,
            regret=regret,
            progress=1.0,
            optimal_cost=optimal,
            observed_cost=costs[chosen],
            reference_cost=ref,
            choice=chosen,
            optimal_choice=best,
            detail=detail,
        )

    return DecisionNode(name, "support_choice", "", evaluate, commit or gathered_at, lump=True)


@oracle(
    "option_table",
    required=("options", "chosen"),
    optional=("reference",),
    summary="Pick one of a few named options. A cost is a number, a $param, or a signal read off the "
    "scene at the start (e.g. a travel distance); an option with no cost is infeasible.",
)
def _option_table(program: Program, name: str, cfg: dict[str, Any], where: str) -> DecisionNode:
    options = cfg["options"]
    chosen = cfg["chosen"]
    if not isinstance(options, dict) or not isinstance(chosen, dict) or set(options) != set(chosen) or len(options) < 2:
        raise SpecError("options and chosen must be mappings over the same (two or more) option names", where=where)
    readers: dict[str, Callable[[RunContext], Any] | None] = {}
    for key, value in options.items():
        here = f"{where}.options.{key}"
        if value is None:
            readers[key] = None  # infeasible by construction
        elif isinstance(value, dict) or program.has_signal(value):
            cost_signal = program.signal(value, here)  # a cost read off the scene as it starts
            readers[key] = lambda ctx, cost_signal=cost_signal: float(cost_signal(ctx)[0])
        else:
            readers[key] = program.values(value, here)

    def cost_of(ctx: RunContext, key: str) -> float:
        value = None if readers[key] is None else readers[key](ctx)
        if value is None:
            return math.inf
        if isinstance(value, bool) or not isinstance(value, int | float):
            raise TraceError(f"decision {name}: cost of option {key!r} must be a number or null, got {value!r}")
        return float(value)

    indicators = {key: program.signal(value, f"{where}.chosen.{key}") for key, value in chosen.items()}
    reference = _reference(cfg, where, "worst")
    commit = _commit(program, cfg, where)

    def first_choice(ctx: RunContext) -> int | None:
        any_true = np.any([indicator(ctx) > 0.5 for indicator in indicators.values()], axis=0)
        hits = np.flatnonzero(any_true)
        return int(hits[0]) if hits.size else None

    def evaluate(ctx: RunContext, when: int | None) -> DecisionResult:
        costs = {key: cost_of(ctx, key) for key in readers}
        finite = [value for value in costs.values() if math.isfinite(value)]
        if not finite:
            raise TraceError(f"decision {name}: every option is infeasible")
        optimal = min(finite)
        ref = max(finite) if reference == "worst" else sum(finite) / len(finite)
        best = min(costs, key=costs.get)
        detail = {"costs": {key: _round(value) for key, value in costs.items()}}
        pick = None
        if when is not None:
            active = []
            for key, indicator in indicators.items():
                truth = indicator(ctx)[: when + 1] > 0.5
                if truth[-1]:
                    active.append((int(np.flatnonzero(truth)[0]), key))
            if active:
                pick = min(active)[1]
        if pick is None or not math.isfinite(costs[pick]):
            return _undecided(
                name,
                "option_table",
                optimal_cost=optimal,
                reference_cost=ref,
                choice=pick,
                optimal_choice=best,
                detail=detail,
            )
        regret = solvers.norm_regret(costs[pick], optimal, ref)
        return DecisionResult(
            id=name,
            oracle="option_table",
            quality=1.0 - regret,
            regret=regret,
            progress=1.0,
            optimal_cost=optimal,
            observed_cost=costs[pick],
            reference_cost=ref,
            choice=pick,
            optimal_choice=best,
            detail=detail,
        )

    return DecisionNode(name, "option_table", "", evaluate, commit or first_choice, lump=True)


@oracle(
    "least_miss",
    required=("options", "chosen", "zero_at"),
    optional=("tie",),
    summary="No option reaches the goal: which one misses it by the least? Each option states the least it can miss by. "
    "Full marks for the smallest miss and all within 'tie' of it, none for one that misses by 'zero_at' more. "
    "Read off the state at every step, so a choice that is corrected counts as corrected. If more than one option holds "
    "at a step, the best of them counts: a spare thing that lies there too does no harm.",
)
def _least_miss(program: Program, name: str, cfg: dict[str, Any], where: str) -> DecisionNode:
    options, chosen = cfg["options"], cfg["chosen"]
    if not isinstance(options, dict) or not isinstance(chosen, dict) or set(options) != set(chosen) or len(options) < 2:
        raise SpecError("options and chosen must be mappings over the same (two or more) option names", where=where)
    readers = {key: program.number(value, f"{where}.options.{key}") for key, value in options.items()}
    indicators = {key: program.signal(value, f"{where}.chosen.{key}") for key, value in chosen.items()}
    zero_at = program.number(cfg["zero_at"], f"{where}.zero_at")
    tie = program.number(cfg.get("tie", 0.0), f"{where}.tie")

    def evaluate(ctx: RunContext, when: int | None) -> DecisionResult:
        step = ctx.steps - 1 if when is None else when
        miss = {key: reader(ctx) for key, reader in readers.items()}
        best = min(miss.values())
        span = zero_at(ctx)
        if span <= tie(ctx):
            raise TraceError(f"decision {name}: zero_at has to exceed tie")
        known = {
            "optimal_cost": best,
            "reference_cost": best + span,
            "optimal_choice": min(miss, key=miss.get),
            "detail": {"miss": {key: _round(value) for key, value in miss.items()}},
        }
        there = [key for key, indicator in indicators.items() if indicator(ctx)[step] > 0.5]
        if not there:
            return _undecided(name, "least_miss", **known)
        pick = min(there, key=miss.get)
        more = miss[pick] - best
        regret = 0.0 if more <= tie(ctx) + 1e-12 else min(1.0, more / span)
        return DecisionResult(
            id=name,
            oracle="least_miss",
            quality=1.0 - regret,
            regret=regret,
            progress=1.0,
            observed_cost=miss[pick],
            choice=pick,
            **known,
        )

    return DecisionNode(name, "least_miss", "", evaluate, None, lump=False)


# --------------------------------------------------------------------------------------
# assignments and orders


@oracle(
    "assignment",
    required=("items", "slots"),
    optional=("allowed", "metric", "radius", "reference", "capacity"),
    summary="Which object goes to which slot? Cost = total travel; 'allowed' restricts which slots "
    "an object may take, 'capacity' lets a slot hold several. Solved exactly over all assignments.",
)
def _assignment(program: Program, name: str, cfg: dict[str, Any], where: str) -> DecisionNode:
    items = _objects(program, cfg["items"], f"{where}.items")
    program.req.held.update(items)
    slots, slots_are_regions = _slots(program, cfg["slots"], f"{where}.slots")
    capacity = cfg.get("capacity", 1)
    try:
        caps = [int(c) for c in capacity] if isinstance(capacity, list) else [int(capacity)] * len(slots)
    except (TypeError, ValueError) as exc:
        raise SpecError("capacity is one positive integer or one per slot", where=where) from exc
    if len(caps) != len(slots) or min(caps) < 1:
        raise SpecError("capacity is one positive integer or one per slot", where=where)
    if len(items) > sum(caps):
        raise SpecError("the slots cannot hold all items (raise 'capacity' or add slots)", where=where)
    seat_slot = [col for col, cap in enumerate(caps) for _ in range(cap)]  # one column per place in a slot
    first_seat = [seat_slot.index(col) for col in range(len(slots))]
    allowed_get = program.values(cfg["allowed"], f"{where}.allowed") if "allowed" in cfg else None
    metric = cfg.get("metric", "dist_xy")
    if metric not in ("dist", "dist_xy"):
        raise SpecError("metric must be dist or dist_xy", where=where)
    dims = 3 if metric == "dist" else 2
    radius = float(cfg.get("radius", 0.05))
    reference = _reference(cfg, where, "random")
    commit = _commit(program, cfg, where)

    def evaluate(ctx: RunContext, when: int | None) -> DecisionResult:
        step = ctx.steps - 1 if when is None else when
        cost = np.array(
            [[np.linalg.norm(ctx.pos(item)[0, :dims] - ctx.pos(slot)[0, :dims]) for slot in slots] for item in items]
        )
        mask = np.ones_like(cost, dtype=bool)
        if allowed_get is not None:
            allowed = allowed_get(ctx)
            if not isinstance(allowed, dict):
                raise TraceError(f"decision {name}: 'allowed' must map each item to its admissible slots")
            for row, item in enumerate(items):
                admissible = set(allowed.get(item, slots))
                unknown = admissible - set(slots)
                if unknown:
                    raise TraceError(f"decision {name}: 'allowed' names unknown slots {sorted(unknown)}")
                mask[row] = [slot in admissible for slot in slots]
        masked = np.where(mask, cost, np.inf)[:, seat_slot]
        optimal, best = solvers.best_assignment(masked)
        if not math.isfinite(optimal):
            raise TraceError(f"decision {name}: no feasible assignment exists")
        if reference == "worst":
            ref, _ = solvers.best_assignment(masked, maximize=True)
        else:
            ref = float(sum(cost[row][mask[row]].mean() for row in range(len(items))))

        placed: dict[int, int] = {}
        for row, item in enumerate(items):
            if not _free(ctx, item, step):
                continue
            here = ctx.pos(item)[step, :2]
            gaps = [float(np.linalg.norm(here - ctx.pos(slot)[step, :2])) for slot in slots]
            if slots_are_regions:
                inside = [col for col, slot in enumerate(slots) if ctx.inside(item, slot)[step]]
            else:
                inside = [col for col in range(len(slots)) if gaps[col] <= radius]
            if inside:
                placed[row] = min(inside, key=lambda col: gaps[col])
        good: dict[int, int] = {}  # item -> seat; an item in a forbidden or overfull slot has to move again
        used = [0] * len(slots)
        for row, col in placed.items():
            if mask[row][col] and used[col] < caps[col]:
                good[row] = first_seat[col] + used[col]
                used[col] += 1
        observed = float(sum(cost[row][col] for row, col in placed.items()))
        observed += float(sum(cost[row][mask[row]].mean() for row in placed if row not in good))
        open_rows = [row for row in range(len(items)) if row not in good]
        open_cols = [seat for seat in range(len(seat_slot)) if seat not in good.values()]
        if open_rows:
            rest, _ = solvers.best_assignment(masked[np.ix_(open_rows, open_cols)])
            observed = observed + rest if math.isfinite(rest) else math.inf
        regret = solvers.norm_regret(observed, optimal, ref)
        progress = len(good) / len(items)
        return DecisionResult(
            id=name,
            oracle="assignment",
            quality=progress * (1.0 - regret),
            regret=regret,
            progress=progress,
            optimal_cost=optimal,
            observed_cost=observed,
            reference_cost=ref,
            choice={items[row]: slots[col] for row, col in placed.items()},
            optimal_choice={items[row]: slots[seat_slot[seat]] for row, seat in enumerate(best)},
        )

    return DecisionNode(name, "assignment", "", evaluate, commit, lump=False)


@oracle(
    "visit_order",
    required=("items",),
    optional=("start", "eps", "reference"),
    summary="In which order should the objects be handled? Cost = length of the tour through their "
    "starting positions (Held-Karp optimum).",
)
def _visit_order_oracle(program: Program, name: str, cfg: dict[str, Any], where: str) -> DecisionNode:
    items = _objects(program, cfg["items"], f"{where}.items")
    start = program.entity(cfg["start"], f"{where}.start", {}) if "start" in cfg else None
    eps = float(cfg.get("eps", 0.03))
    reference = _reference(cfg, where, "random")
    commit = _commit(program, cfg, where)

    def evaluate(ctx: RunContext, when: int | None) -> DecisionResult:
        step = ctx.steps - 1 if when is None else when
        points = np.array([ctx.pos(item)[0, :2] for item in items])
        dist = np.linalg.norm(points[:, None, :] - points[None, :, :], axis=2)
        begin = np.zeros(len(items)) if start is None else np.linalg.norm(points - ctx.pos(start)[0, :2], axis=1)
        optimal, best = solvers.best_path(begin, dist)
        order = _visit_order(ctx, items, eps, step)
        rest = [index for index in range(len(items)) if index not in order]
        observed = solvers.path_cost(order, begin, dist)
        if rest:
            onward = dist[order[-1]][rest] if order else begin[rest]
            tail, _ = solvers.best_path(onward, dist[np.ix_(rest, rest)])
            observed += tail
        ref = solvers.random_path_cost(begin, dist) if reference == "random" else _worst_path(begin, dist)
        regret = solvers.norm_regret(observed, optimal, ref)
        progress = len(order) / len(items)
        return DecisionResult(
            id=name,
            oracle="visit_order",
            quality=progress * (1.0 - regret),
            regret=regret,
            progress=progress,
            optimal_cost=optimal,
            observed_cost=observed,
            reference_cost=ref,
            choice=[items[i] for i in order],
            optimal_choice=[items[i] for i in best],
        )

    return DecisionNode(name, "visit_order", "", evaluate, commit, lump=False)


def _worst_path(begin: np.ndarray, dist: np.ndarray) -> float:
    if len(begin) > solvers.MAX_PERMUTED:
        return solvers.random_path_cost(begin, dist)
    _, worst, _ = solvers.permutation_extremes(len(begin), lambda order: solvers.path_cost(order, begin, dist))
    return worst


@oracle(
    "sequence",
    required=("target",),
    optional=("stream", "events", "measure"),
    summary="Reproduce a required symbol sequence (a remembered order, a melody, an instruction). "
    "Regret = normalised edit distance between what was done and what was asked, or with measure: prefix "
    "the share of the longer of the two that does not agree from the first symbol on.",
)
def _sequence(program: Program, name: str, cfg: dict[str, Any], where: str) -> DecisionNode:
    if ("stream" in cfg) == ("events" in cfg):
        raise SpecError("sequence needs exactly one of stream / events", where=where)
    measure = cfg.get("measure", "edit")
    if measure not in ("edit", "prefix"):
        raise SpecError("measure must be edit or prefix", where=where)
    target_get = program.values(cfg["target"], f"{where}.target")
    commit = _commit(program, cfg, where)
    if "stream" in cfg:
        stream = cfg["stream"]
        if not isinstance(stream, dict) or not stream:
            raise SpecError("stream maps each symbol to a boolean signal", where=where)
        sources = [(str(symbol), program.signal(expr, f"{where}.stream.{symbol}")) for symbol, expr in stream.items()]
        events = None
    else:
        if not isinstance(cfg["events"], list) or not cfg["events"]:
            raise SpecError("events must be a non-empty list of event names", where=where)
        events = [(str(item), program.event(item, f"{where}.events[{i}]")) for i, item in enumerate(cfg["events"])]
        sources = None

    def evaluate(ctx: RunContext, when: int | None) -> DecisionResult:
        step = ctx.steps - 1 if when is None else when
        emitted: list[tuple[int, int, str]] = []
        if sources is not None:
            for rank, (symbol, signal) in enumerate(sources):
                truth = signal(ctx)[: step + 1] > 0.5
                previous = np.concatenate(([False], truth[:-1]))
                emitted.extend((int(index), rank, symbol) for index in np.flatnonzero(truth & ~previous))
        else:
            for rank, (symbol, event) in enumerate(events):
                fired = event(ctx)
                if fired is not None and fired <= step:
                    emitted.append((fired, rank, symbol))
        observed = [symbol for _, _, symbol in sorted(emitted)]
        target = [str(symbol) for symbol in _labels(target_get(ctx), None, f"decision {name}: target")]
        if not target:
            raise TraceError(f"decision {name}: empty target sequence")
        if measure == "prefix":
            quality = common_prefix(observed, target) / max(len(observed), len(target))
        else:
            quality = 1.0 - levenshtein(observed, target) / max(len(observed), len(target))
        return DecisionResult(
            id=name,
            oracle="sequence",
            quality=quality,
            regret=1.0 - quality,
            progress=min(len(observed), len(target)) / len(target),
            optimal_cost=0.0,
            observed_cost=float(levenshtein(observed, target)),
            reference_cost=float(len(target)),
            choice=observed,
            optimal_choice=target,
        )

    return DecisionNode(name, "sequence", "", evaluate, commit, lump=False)


# --------------------------------------------------------------------------------------
# move planning


@oracle(
    "stack_plan",
    required=("items", "pegs", "goal"),
    optional=("sizes", "rule", "capacity", "buffer", "slack", "dwell"),
    summary="Reach a goal arrangement of stacks/slots in the fewest single-object moves "
    "(Tower of Hanoi, blocks world, swap-with-buffer). Optimum by breadth-first search.",
)
def _stack_plan(program: Program, name: str, cfg: dict[str, Any], where: str) -> DecisionNode:
    items = _objects(program, cfg["items"], f"{where}.items")
    pegs = program.region_list(cfg["pegs"], f"{where}.pegs", {})
    rule = cfg.get("rule", "any")
    if rule not in ("any", "smaller_on_larger"):
        raise SpecError("rule must be any or smaller_on_larger", where=where)
    if rule == "smaller_on_larger" and "sizes" not in cfg:
        raise SpecError("rule smaller_on_larger needs sizes", where=where)
    sizes_get = program.values(cfg["sizes"], f"{where}.sizes") if "sizes" in cfg else None
    goal_get = program.values(cfg["goal"], f"{where}.goal")
    capacity = cfg.get("capacity", len(items))
    capacities = tuple(int(c) for c in capacity) if isinstance(capacity, list) else (int(capacity),) * len(pegs)
    if len(capacities) != len(pegs) or min(capacities) < 1:
        raise SpecError("capacity is one positive integer or one per peg", where=where)
    buffer = bool(cfg.get("buffer", True))
    slack = float(cfg.get("slack", 2.0))
    dwell = int(cfg.get("dwell", 3))
    if slack <= 1.0 or dwell < 1:
        raise SpecError("slack must exceed 1 and dwell must be at least 1", where=where)
    commit = _commit(program, cfg, where)
    program.req.held.update(items)
    index_of = {item: index for index, item in enumerate(items)}
    peg_of = {peg: index for index, peg in enumerate(pegs)}

    def goal_test(goal: Any) -> Callable[[solvers.State], bool]:
        if not isinstance(goal, dict) or len(set(goal) & {"stacks", "sets", "tower"}) != 1:
            raise TraceError(f"decision {name}: goal needs exactly one of stacks / sets / tower")
        try:
            if "tower" in goal:
                tower = tuple(index_of[item] for item in goal["tower"])
                on = goal.get("on", "any")
                allowed = range(len(pegs)) if on == "any" else [peg_of[on]]
                return lambda state: any(state[0][peg] == tower for peg in allowed)
            if "stacks" in goal:
                stacks = {peg_of[peg]: tuple(index_of[i] for i in content) for peg, content in goal["stacks"].items()}
                return lambda state: all(state[0][peg] == content for peg, content in stacks.items())
            sets = {peg_of[peg]: frozenset(index_of[i] for i in content) for peg, content in goal["sets"].items()}
            return lambda state: all(frozenset(state[0][peg]) == content for peg, content in sets.items())
        except KeyError as exc:
            raise TraceError(f"decision {name}: goal names unknown item or peg {exc}") from exc

    def location(ctx: RunContext) -> np.ndarray:
        """Per item and step: peg index, -1 on the table, -2 in the gripper."""
        loc = np.full((len(items), ctx.steps), -1, dtype=int)
        for row, item in enumerate(items):
            best = np.full(ctx.steps, np.inf)
            for col, peg in enumerate(pegs):
                gap = np.linalg.norm(ctx.pos(item)[:, :2] - ctx.pos(peg)[:, :2], axis=1)
                better = ctx.inside(item, peg) & (gap < best)
                loc[row][better] = col
                best[better] = gap[better]
            loc[row][ctx.held_code(item) > 0] = -2
        return loc

    def state_at(ctx: RunContext, loc: np.ndarray, step: int) -> solvers.State:
        stacks: list[tuple[int, ...]] = []
        for col in range(len(pegs)):
            members = [row for row in range(len(items)) if loc[row][step] == col]
            members.sort(key=lambda row: ctx.pos(items[row])[step, 2])
            stacks.append(tuple(members))
        table = frozenset(row for row in range(len(items)) if loc[row][step] < 0)
        return tuple(stacks), table

    def moves_made(loc: np.ndarray, step: int) -> int:
        total = 0
        for row in range(len(items)):
            visited: list[int] = []
            run_value, run_length = None, 0
            for value in loc[row][: step + 1]:
                if value == run_value:
                    run_length += 1
                else:
                    run_value, run_length = value, 1
                if value != -2 and run_length == dwell and (not visited or visited[-1] != value):
                    visited.append(int(value))
            total += max(0, len(visited) - 1)
        return total

    def evaluate(ctx: RunContext, when: int | None) -> DecisionResult:
        step = ctx.steps - 1 if when is None else when
        cache = ctx._cache.setdefault(("stack_plan", name), {})
        if "loc" not in cache:
            cache["loc"] = location(ctx)
            cache["goal"] = goal_test(goal_get(ctx))
            cache["sizes"] = None
            if rule == "smaller_on_larger":
                cache["sizes"] = tuple(float(v) for v in _labels(sizes_get(ctx), len(items), f"decision {name}: sizes"))
            cache["distance"] = {}
        loc, distances = cache["loc"], cache["distance"]

        def distance(state: solvers.State) -> int | None:
            if state not in distances:
                distances[state] = solvers.stack_distance(
                    state, cache["goal"], capacity=capacities, sizes=cache["sizes"], buffer=buffer
                )
            return distances[state]

        initial = distance(state_at(ctx, loc, 0))
        if initial is None:
            raise TraceError(f"decision {name}: the goal arrangement is unreachable from the initial state")
        remaining = distance(state_at(ctx, loc, step))
        made = moves_made(loc, step)
        reference = slack * initial if initial > 0 else float(len(items))
        observed = None if remaining is None else float(made + remaining)
        regret = solvers.norm_regret(observed, float(initial), reference)
        if initial > 0:
            progress = 0.0 if remaining is None else max(0.0, 1.0 - remaining / initial)
        else:
            progress = 1.0 if remaining == 0 else 0.0
        return DecisionResult(
            id=name,
            oracle="stack_plan",
            quality=progress * (1.0 - regret),
            regret=regret,
            progress=progress,
            optimal_cost=float(initial),
            observed_cost=observed,
            reference_cost=reference,
            choice={"moves_made": made, "moves_left": remaining},
            optimal_choice={"moves": initial},
        )

    return DecisionNode(name, "stack_plan", "", evaluate, commit, lump=False)


@oracle(
    "min_moved_set",
    required=("movable", "required"),
    optional=("eps",),
    summary="Only the objects that have to move should move (blockers, misplaced items). "
    "Regret = unnecessary moves / avoidable moves.",
)
def _min_moved_set(program: Program, name: str, cfg: dict[str, Any], where: str) -> DecisionNode:
    movable = _objects(program, cfg["movable"], f"{where}.movable")
    required_get = program.values(cfg["required"], f"{where}.required")
    eps = float(cfg.get("eps", 0.03))
    commit = _commit(program, cfg, where)

    def evaluate(ctx: RunContext, when: int | None) -> DecisionResult:
        step = ctx.steps - 1 if when is None else when
        required = set(_labels(required_get(ctx), None, f"decision {name}: required"))
        unknown = required - set(movable)
        if unknown:
            raise TraceError(f"decision {name}: required names objects outside 'movable': {sorted(unknown)}")
        moved = {item for item in movable if _first_move(ctx, item, eps, step) is not None}
        needless = moved - required
        regret = len(needless) / max(1, len(movable) - len(required))
        progress = len(moved & required) / len(required) if required else 1.0
        return DecisionResult(
            id=name,
            oracle="min_moved_set",
            quality=progress * (1.0 - regret),
            regret=regret,
            progress=progress,
            optimal_cost=float(len(required)),
            observed_cost=float(len(moved)),
            reference_cost=float(len(movable)),
            choice=sorted(moved),
            optimal_choice=sorted(required),
        )

    return DecisionNode(name, "min_moved_set", "", evaluate, commit, lump=False)


@oracle(
    "lis_sort",
    required=("items", "keys"),
    optional=("axis", "descending", "eps"),
    summary="Sort a row by moving as few objects as possible: the optimum is n minus the longest "
    "already-sorted subsequence.",
)
def _lis_sort(program: Program, name: str, cfg: dict[str, Any], where: str) -> DecisionNode:
    items = _objects(program, cfg["items"], f"{where}.items")
    keys_get = program.values(cfg["keys"], f"{where}.keys")
    axis = cfg.get("axis", "x")
    if axis not in ("x", "y"):
        raise SpecError("axis must be x or y", where=where)
    column = 0 if axis == "x" else 1
    sign = -1.0 if cfg.get("descending", False) else 1.0
    eps = float(cfg.get("eps", 0.03))
    commit = _commit(program, cfg, where)

    def evaluate(ctx: RunContext, when: int | None) -> DecisionResult:
        step = ctx.steps - 1 if when is None else when
        keys = [sign * float(k) for k in _labels(keys_get(ctx), len(items), f"decision {name}: keys")]

        def unsorted_at(index: int) -> int:
            order = np.argsort([ctx.pos(item)[index, column] for item in items], kind="stable")
            return len(items) - lis_length([keys[i] for i in order])

        initial = unsorted_at(0)
        remaining = unsorted_at(step)
        moved = sum(_first_move(ctx, item, eps, step) is not None for item in items)
        observed = float(moved + remaining)
        reference = float(len(items)) if len(items) > initial else float(initial + 1)
        regret = solvers.norm_regret(observed, float(initial), reference)
        if initial > 0:
            progress = max(0.0, 1.0 - remaining / initial)
        else:
            progress = 1.0 if remaining == 0 else 0.0
        return DecisionResult(
            id=name,
            oracle="lis_sort",
            quality=progress * (1.0 - regret),
            regret=regret,
            progress=progress,
            optimal_cost=float(initial),
            observed_cost=observed,
            reference_cost=reference,
            choice={"moved": int(moved), "still_unsorted": int(remaining)},
            optimal_choice={"moves": int(initial)},
        )

    return DecisionNode(name, "lis_sort", "", evaluate, commit, lump=False)


@oracle(
    "minimax",
    required=("cells", "mine", "theirs"),
    optional=("first", "dwell"),
    summary="Play tic-tac-toe well: each robot move is charged the game value it gives away "
    "relative to the minimax-optimal move.",
)
def _minimax(program: Program, name: str, cfg: dict[str, Any], where: str) -> DecisionNode:
    cells = program.region_list(cfg["cells"], f"{where}.cells", {})
    if len(cells) != 9:
        raise SpecError("minimax needs the nine board cells in row-major order", where=where)
    mine = _objects(program, cfg["mine"], f"{where}.mine")
    theirs = _objects(program, cfg["theirs"], f"{where}.theirs")
    program.req.held.update([*mine, *theirs])
    first = cfg.get("first", "me")
    if first not in ("me", "them"):
        raise SpecError("first must be me or them", where=where)
    dwell = int(cfg.get("dwell", 3))
    commit = _commit(program, cfg, where)

    def occupancy(ctx: RunContext) -> np.ndarray:
        board = np.zeros((ctx.steps, 9), dtype=int)
        for player, pieces in ((2, theirs), (1, mine)):
            for piece in pieces:
                held = ctx.trace.held.get(piece)
                free = np.ones(ctx.steps, dtype=bool) if held is None else np.asarray(held) == 0
                for index, cell in enumerate(cells):
                    board[ctx.inside(piece, cell) & free, index] = player
        return board

    def evaluate(ctx: RunContext, when: int | None) -> DecisionResult:
        step = ctx.steps - 1 if when is None else when
        cache = ctx._cache.setdefault(("minimax", name), {})
        if "board" not in cache:
            cache["board"] = occupancy(ctx)
        frames = cache["board"]
        state = [int(v) for v in frames[0]]
        initial_empty = state.count(0)
        runs = [0] * 9
        mover = 1 if first == "me" else 2
        losses: list[float] = []
        moves: list[tuple[int, int]] = []
        for index in range(1, step + 1):
            for cell in range(9):
                seen = int(frames[index][cell])
                runs[cell] = runs[cell] + 1 if seen and not state[cell] else 0
                if runs[cell] < dwell:
                    continue
                before = tuple(state)
                state[cell] = seen
                runs[cell] = 0
                moves.append((seen, cell))
                if seen == 1:
                    if mover != 1 or solvers.ttt_winner(before):
                        losses.append(1.0)
                    else:
                        gave_up = solvers.ttt_value(before, 1) - solvers.ttt_value(tuple(state), 2)
                        losses.append(gave_up / 2.0)
                mover = 3 - seen
        if not losses:
            return _undecided(name, "minimax", choice=[], detail={"board": state})
        regret = float(np.mean(losses))
        finished = bool(solvers.ttt_winner(tuple(state))) or 0 not in state
        expected = math.ceil(initial_empty / 2) if first == "me" else initial_empty // 2
        progress = 1.0 if finished else min(1.0, len(losses) / max(1, expected))
        winner = solvers.ttt_winner(tuple(state))
        return DecisionResult(
            id=name,
            oracle="minimax",
            quality=progress * (1.0 - regret),
            regret=regret,
            progress=progress,
            optimal_cost=0.0,
            observed_cost=float(sum(losses)),
            reference_cost=float(len(losses)),
            choice=[cell for player, cell in moves if player == 1],
            detail={"board": state, "winner": {0: "none", 1: "robot", 2: "opponent"}[winner], "finished": finished},
        )

    return DecisionNode(name, "minimax", "", evaluate, commit, lump=False)


@oracle(
    "site_choice",
    required=("mover", "candidates", "items"),
    optional=("reference", "hold", "eps"),
    summary="Where should a movable fixture (dustpan, basket, tray) be put so that the work that "
    "follows is shortest? Cost of a site = total distance from the items to it.",
)
def _site_choice(program: Program, name: str, cfg: dict[str, Any], where: str) -> DecisionNode:
    (mover,) = _objects(program, [cfg["mover"]], f"{where}.mover")
    program.req.held.add(mover)
    candidates = program.region_list(cfg["candidates"], f"{where}.candidates", {})
    items = program.group(cfg["items"], f"{where}.items", {})
    reference = _reference(cfg, where, "worst")
    hold = int(cfg.get("hold", 5))
    eps = float(cfg.get("eps", 0.03))
    commit = _commit(program, cfg, where)
    if len(candidates) < 2:
        raise SpecError("site_choice needs at least two candidate sites", where=where)

    def settled(ctx: RunContext, candidate: str) -> np.ndarray:
        moved = np.linalg.norm(ctx.pos(mover) - ctx.pos(mover)[0], axis=1) > eps
        free = np.ones(ctx.steps, dtype=bool) if mover not in ctx.trace.held else np.asarray(ctx.trace.held[mover]) == 0
        return ctx.inside(mover, candidate) & moved & free

    def placed_at(ctx: RunContext) -> int | None:
        anywhere = np.any([settled(ctx, candidate) for candidate in candidates], axis=0)
        run = np.convolve(anywhere.astype(int), np.ones(hold, dtype=int), mode="full")[: ctx.steps]
        hits = np.flatnonzero(run >= hold)
        return int(hits[0]) if hits.size else None

    def evaluate(ctx: RunContext, when: int | None) -> DecisionResult:
        costs = {
            candidate: float(
                sum(np.linalg.norm(ctx.pos(item)[0, :2] - ctx.region_pose(candidate)[0][0, :2]) for item in items)
            )
            for candidate in candidates
        }
        optimal = min(costs.values())
        ref = max(costs.values()) if reference == "worst" else sum(costs.values()) / len(costs)
        best = min(costs, key=costs.get)
        detail = {"costs": {key: round(value, 4) for key, value in costs.items()}}
        chosen = None
        if when is not None:
            chosen = next((candidate for candidate in candidates if settled(ctx, candidate)[when]), None)
        if chosen is None:
            return _undecided(
                name, "site_choice", optimal_cost=optimal, reference_cost=ref, optimal_choice=best, detail=detail
            )
        regret = solvers.norm_regret(costs[chosen], optimal, ref)
        return DecisionResult(
            id=name,
            oracle="site_choice",
            quality=1.0 - regret,
            regret=regret,
            progress=1.0,
            optimal_cost=optimal,
            observed_cost=costs[chosen],
            reference_cost=ref,
            choice=chosen,
            optimal_choice=best,
            detail=detail,
        )

    return DecisionNode(name, "site_choice", "", evaluate, commit or placed_at, lump=True)


@oracle(
    "group_assignment",
    required=("groups", "slots"),
    optional=("reference",),
    summary="Which container does each category go to? Every category must end up in one container "
    "of its own; cost = total transport distance. Solved exactly over all assignments.",
)
def _group_assignment(program: Program, name: str, cfg: dict[str, Any], where: str) -> DecisionNode:
    raw = cfg["groups"]
    if not isinstance(raw, dict) or len(raw) < 2:
        raise SpecError("groups maps at least two category names to their objects", where=where)
    groups = {key: _objects(program, value, f"{where}.groups.{key}") for key, value in raw.items()}
    program.req.held.update(member for members in groups.values() for member in members)
    names = list(groups)
    slots = program.region_list(cfg["slots"], f"{where}.slots", {})
    if len(names) > len(slots):
        raise SpecError("there must be at least as many slots as categories", where=where)
    reference = _reference(cfg, where, "random")
    commit = _commit(program, cfg, where)
    total_objects = sum(len(members) for members in groups.values())

    def evaluate(ctx: RunContext, when: int | None) -> DecisionResult:
        step = ctx.steps - 1 if when is None else when
        centres = [ctx.region_pose(slot)[0][0, :2] for slot in slots]
        cost = np.array(
            [
                [
                    sum(float(np.linalg.norm(ctx.pos(obj)[0, :2] - centre)) for obj in groups[group])
                    for centre in centres
                ]
                for group in names
            ]
        )
        optimal, best = solvers.best_assignment(cost)
        ref = (
            solvers.best_assignment(cost, maximize=True)[0] if reference == "worst" else float(cost.mean(axis=1).sum())
        )

        counts = np.zeros((len(names), len(slots)), dtype=int)
        for row, group in enumerate(names):
            for obj in groups[group]:
                if not _free(ctx, obj, step):
                    continue
                for col, slot in enumerate(slots):
                    if ctx.inside(obj, slot)[step]:
                        counts[row][col] += 1
                        break
        claimed: dict[int, int] = {}
        for row in sorted(range(len(names)), key=lambda r: -counts[r].max()):
            if counts[row].max() == 0:
                continue
            col = int(np.argmax(counts[row]))
            if col not in claimed.values():
                claimed[row] = col
        observed = float(sum(cost[row][col] for row, col in claimed.items()))
        open_rows = [row for row in range(len(names)) if row not in claimed]
        open_cols = [col for col in range(len(slots)) if col not in claimed.values()]
        if open_rows:
            observed += solvers.best_assignment(cost[np.ix_(open_rows, open_cols)])[0]
        regret = solvers.norm_regret(observed, optimal, ref)
        progress = sum(int(counts[row][col]) for row, col in claimed.items()) / total_objects
        return DecisionResult(
            id=name,
            oracle="group_assignment",
            quality=progress * (1.0 - regret),
            regret=regret,
            progress=progress,
            optimal_cost=optimal,
            observed_cost=observed,
            reference_cost=ref,
            choice={names[row]: slots[col] for row, col in claimed.items()},
            optimal_choice={names[row]: slots[col] for row, col in enumerate(best)},
        )

    return DecisionNode(name, "group_assignment", "", evaluate, commit, lump=False)


@oracle(
    "knapsack",
    required=("items", "container", "sizes", "values", "capacity"),
    optional=("conflicts", "reference", "fits"),
    summary="Not everything fits: which objects should go into the container? Optimum = most valuable "
    "set within capacity (exhaustive search); an overfull container earns nothing, unless the signal 'fits' "
    "says that everything lies in it as it should (shapes may interlock). 'conflicts' lists "
    "[a, b, loser] triples: packed together, the loser is worth nothing. "
    "'reference' is the value that earns nothing (default 0): what a plan that misses the point still gets.",
)
def _knapsack(program: Program, name: str, cfg: dict[str, Any], where: str) -> DecisionNode:
    items = _objects(program, cfg["items"], f"{where}.items")
    program.req.held.update(items)
    container = program.region(cfg["container"], f"{where}.container", {})
    sizes_get = program.values(cfg["sizes"], f"{where}.sizes")
    values_get = program.values(cfg["values"], f"{where}.values")
    capacity = program.number(cfg["capacity"], f"{where}.capacity")
    reference = program.number(cfg.get("reference", 0.0), f"{where}.reference")
    fits = program.signal(cfg["fits"], f"{where}.fits") if "fits" in cfg else None
    conflicts: list[tuple[int, int, int]] = []
    for entry in cfg.get("conflicts") or []:
        if not isinstance(entry, list) or len(entry) != 3 or any(member not in items for member in entry):
            raise SpecError("a conflict is [a, b, loser] with three of the items", where=f"{where}.conflicts")
        if entry[2] not in entry[:2]:
            raise SpecError("the loser of a conflict is one of its two items", where=f"{where}.conflicts")
        conflicts.append((items.index(entry[0]), items.index(entry[1]), items.index(entry[2])))
    commit = _commit(program, cfg, where)

    def evaluate(ctx: RunContext, when: int | None) -> DecisionResult:
        step = ctx.steps - 1 if when is None else when
        sizes = [float(v) for v in _labels(sizes_get(ctx), len(items), f"decision {name}: sizes")]
        values = [float(v) for v in _labels(values_get(ctx), len(items), f"decision {name}: values")]
        room = capacity(ctx)
        optimal, best = solvers.best_knapsack(sizes, values, room, conflicts)
        if optimal <= 0:
            raise TraceError(f"decision {name}: nothing of value fits into the container")
        packed = [
            index for index, item in enumerate(items) if ctx.inside(item, container)[step] and _free(ctx, item, step)
        ]
        used = sum(sizes[i] for i in packed)
        roomy = used <= room + 1e-9 or (fits is not None and fits(ctx)[step] > 0.5)
        gained = solvers.surviving_value(packed, values, conflicts) if roomy else 0.0
        spoiled = [items[loser] for a, b, loser in conflicts if a in packed and b in packed]
        floor = reference(ctx)
        if floor >= optimal:
            raise TraceError(f"decision {name}: the reference {floor:g} is no less than the best value {optimal:g}")
        regret = float(min(1.0, max(0.0, (optimal - gained) / (optimal - floor))))
        return DecisionResult(
            id=name,
            oracle="knapsack",
            quality=1.0 - regret,
            regret=regret,
            progress=float(bool(packed)),
            optimal_cost=-optimal,
            observed_cost=-gained,
            reference_cost=-floor,
            choice=[items[i] for i in packed],
            optimal_choice=[items[i] for i in best],
            detail={"used": round(used, 4), "capacity": round(room, 4), "spoiled": spoiled},
        )

    return DecisionNode(name, "knapsack", "", evaluate, commit, lump=False)


@oracle(
    "arranged_load",
    required=("load", "loads", "worth", "counts"),
    summary="Not everything fits, and what a load is worth depends on how it is arranged: which things, and in which order? "
    "'loads' lists every load that fits as [most it can be worth, [names]], 'load' gives for each thing the signal that it is "
    "in, and 'worth' is what the load is worth as it is arranged. Full marks for the best load, none for one that is worth no "
    "more than the second best can be. A load that is not in the list does not fit, so not all of it lies where it should: of "
    "that, only what the signal 'counts' says is worth something.",
)
def _arranged_load(program: Program, name: str, cfg: dict[str, Any], where: str) -> DecisionNode:
    if not isinstance(cfg["load"], dict) or not cfg["load"]:
        raise SpecError("load must be a mapping from things to signals", where=f"{where}.load")
    things = {key: program.signal(value, f"{where}.load.{key}") for key, value in cfg["load"].items()}
    loads_get = program.values(cfg["loads"], f"{where}.loads")
    worth, counts = (program.signal(cfg[key], f"{where}.{key}") for key in ("worth", "counts"))

    def evaluate(ctx: RunContext, when: int | None) -> DecisionResult:
        step = ctx.steps - 1 if when is None else when
        fitting = {
            frozenset(names): float(value) for value, names in _labels(loads_get(ctx), None, f"decision {name}: loads")
        }
        ranked = sorted({round(value, 6) for value in fitting.values()}, reverse=True)
        if len(ranked) < 2 or any(set(names) - set(things) for names in fitting):
            raise TraceError(
                f"decision {name}: loads needs two or more that differ in worth, made up of {sorted(things)}"
            )
        best, second = ranked[:2]
        packed = [key for key, there in things.items() if there(ctx)[step] > 0.5]
        fits = not packed or frozenset(packed) in fitting
        gained = float((worth if fits else counts)(ctx)[step])
        regret = float(min(1.0, max(0.0, (best - gained) / (best - second))))
        return DecisionResult(
            id=name,
            oracle="arranged_load",
            quality=1.0 - regret,
            regret=regret,
            progress=float(bool(packed)),
            optimal_cost=-best,
            observed_cost=-gained,
            reference_cost=-second,
            choice=packed,
            optimal_choice=sorted(
                min((n for n, v in fitting.items() if v > best - 1e-6), key=len), key=list(things).index
            ),
            detail={"fits": fits},
        )

    return DecisionNode(name, "arranged_load", "", evaluate, None, lump=False)


@oracle(
    "partition",
    required=("items", "bins", "sizes"),
    optional=("reference",),
    summary="Split the objects into two piles of equal total size (two towers of equal height). "
    "Balanced partition, solved exhaustively; cost = imbalance left after the best way to finish. "
    "Reference: the mean imbalance over all splits ('random') or everything in one pile ('worst').",
)
def _partition(program: Program, name: str, cfg: dict[str, Any], where: str) -> DecisionNode:
    items = _objects(program, cfg["items"], f"{where}.items")
    program.req.held.update(items)
    bins = program.region_list(cfg["bins"], f"{where}.bins", {})
    if len(bins) != 2:
        raise SpecError("partition needs exactly two bins", where=where)
    sizes_get = program.values(cfg["sizes"], f"{where}.sizes")
    reference_kind = _reference(cfg, where, "random")
    commit = _commit(program, cfg, where)

    def evaluate(ctx: RunContext, when: int | None) -> DecisionResult:
        step = ctx.steps - 1 if when is None else when
        sizes = [float(v) for v in _labels(sizes_get(ctx), len(items), f"decision {name}: sizes")]
        sides: list[list[int]] = [[], []]
        for index, item in enumerate(items):
            if not _free(ctx, item, step):
                continue
            for side, region in enumerate(bins):
                if ctx.inside(item, region)[step]:
                    sides[side].append(index)
                    break
        optimal = solvers.best_partition(sizes)
        observed = solvers.best_partition(sizes, sides[0], sides[1])
        reference = solvers.mean_partition(tuple(sizes)) if reference_kind == "random" else float(sum(sizes))
        regret = solvers.norm_regret(observed, optimal, reference)
        progress = (len(sides[0]) + len(sides[1])) / len(items)
        return DecisionResult(
            id=name,
            oracle="partition",
            quality=progress * (1.0 - regret),
            regret=regret,
            progress=progress,
            optimal_cost=optimal,
            observed_cost=observed,
            reference_cost=reference,
            choice={bins[0]: [items[i] for i in sides[0]], bins[1]: [items[i] for i in sides[1]]},
        )

    return DecisionNode(name, "partition", "", evaluate, commit, lump=False)


@oracle(
    "equation",
    required=("tiles", "tokens", "pads"),
    summary="Fill the blanks of an equation with loose tiles. Any filling that makes the equation true "
    "is valid (verified by arithmetic) and keeps at least half the credit; among the valid ones the "
    "cheapest to carry out is optimal. A state that can no longer become true has regret 1.",
)
def _equation(program: Program, name: str, cfg: dict[str, Any], where: str) -> DecisionNode:
    tiles = _objects(program, cfg["tiles"], f"{where}.tiles")
    program.req.held.update(tiles)
    tokens_get = program.values(cfg["tokens"], f"{where}.tokens")
    pads = program.region_list(cfg["pads"], f"{where}.pads", {})
    commit = _commit(program, cfg, where)

    def occupancy(ctx: RunContext, step: int) -> list[int | None]:
        board: list[int | None] = []
        for pad in pads:
            here = [
                (float(np.linalg.norm(ctx.pos(tile)[step, :2] - ctx.pos(pad)[step, :2])), index)
                for index, tile in enumerate(tiles)
                if ctx.inside(tile, pad)[step] and _free(ctx, tile, step)
            ]
            board.append(min(here)[1] if here else None)
        return board

    def evaluate(ctx: RunContext, when: int | None) -> DecisionResult:
        step = ctx.steps - 1 if when is None else when
        tokens = [str(t) for t in _labels(tokens_get(ctx), len(tiles), f"decision {name}: tokens")]
        cache = ctx._cache.setdefault(("equation", name), {})
        if not cache:
            initial = occupancy(ctx, 0)
            blanks = [pad for pad, tile in enumerate(initial) if tile is None]
            loose = [index for index in range(len(tiles)) if index not in initial]
            if not blanks or len(blanks) > 4 or len(loose) > 9:
                raise TraceError(f"decision {name}: needs 1-4 blank pads and at most 9 loose tiles")
            span = np.array(
                [[np.linalg.norm(ctx.pos(tiles[t])[0, :2] - ctx.pos(pads[p])[0, :2]) for p in blanks] for t in loose]
            )
            fillings = []
            for chosen in permutations(range(len(loose)), len(blanks)):
                board = list(initial)
                for slot, pick in zip(blanks, chosen, strict=True):
                    board[slot] = loose[pick]
                cost = float(sum(span[pick][col] for col, pick in enumerate(chosen)))
                fillings.append((tuple(board), cost, solvers.equation_holds([tokens[t] for t in board])))
            if not any(valid for _, _, valid in fillings):
                raise TraceError(f"decision {name}: no filling of the blanks makes the equation true")
            cache.update(initial=initial, blanks=blanks, fillings=fillings)
        initial, blanks, fillings = cache["initial"], cache["blanks"], cache["fillings"]
        optimal = min(cost for _, cost, valid in fillings if valid)
        reference = max(cost for _, cost, _ in fillings)
        now = occupancy(ctx, step)
        intact = all(now[pad] == tile for pad, tile in enumerate(initial) if tile is not None)
        placed = {pad: now[pad] for pad in blanks if now[pad] is not None}
        open_ways = [
            cost for board, cost, valid in fillings if valid and all(board[pad] == tile for pad, tile in placed.items())
        ]
        observed = min(open_ways) if open_ways and intact else None
        regret = 1.0 if observed is None else 0.5 * solvers.norm_regret(observed, optimal, reference)
        progress = len(placed) / len(blanks)
        best = min((entry for entry in fillings if entry[2]), key=lambda entry: entry[1])[0]
        return DecisionResult(
            id=name,
            oracle="equation",
            quality=progress * (1.0 - regret),
            regret=regret,
            progress=progress,
            optimal_cost=optimal,
            observed_cost=observed,
            reference_cost=reference,
            choice="".join("_" if tile is None else tokens[tile] for tile in now),
            optimal_choice="".join(tokens[tile] for tile in best),
            detail={"valid_fillings": sum(1 for entry in fillings if entry[2]), "fixed_tiles_intact": intact},
        )

    return DecisionNode(name, "equation", "", evaluate, commit, lump=False)


# --------------------------------------------------------------------------------------
# scheduling


@oracle(
    "flow_shop",
    required=("jobs", "relay", "sink"),
    optional=("speed", "handling", "direct_within", "eps", "reference", "finisher"),
    summary="Two-arm relay: the far arm shuttles objects to a hand-over spot, the near arm finishes "
    "them. Which order minimises the makespan? (Two-machine flow shop, solved exactly.) The order read "
    "from the episode is the one in which the finishing arm takes the objects (``finisher``: left or right).",
)
def _flow_shop(program: Program, name: str, cfg: dict[str, Any], where: str) -> DecisionNode:
    jobs = _objects(program, cfg["jobs"], f"{where}.jobs")
    relay = program.entity(cfg["relay"], f"{where}.relay", {})
    sink = program.entity(cfg["sink"], f"{where}.sink", {})
    speed = float(cfg.get("speed", 0.25))
    handling = float(cfg.get("handling", 1.0))
    direct_within = cfg.get("direct_within")
    eps = float(cfg.get("eps", 0.03))
    reference = _reference(cfg, where, "worst")
    commit = _commit(program, cfg, where)
    finisher = cfg.get("finisher")
    if finisher is not None:
        if finisher not in ("left", "right"):
            raise SpecError(
                f"finisher is the arm that finishes every job, left or right, got {finisher!r}", where=where
            )
        program.req.held.update(jobs)
    if len(jobs) > solvers.MAX_PERMUTED:
        raise SpecError(f"flow_shop supports at most {solvers.MAX_PERMUTED} jobs", where=where)

    def evaluate(ctx: RunContext, when: int | None) -> DecisionResult:
        step = ctx.steps - 1 if when is None else when
        relay_xy, sink_xy = ctx.pos(relay)[0, :2], ctx.pos(sink)[0, :2]
        second_leg = 2.0 * float(np.linalg.norm(relay_xy - sink_xy)) / speed + handling
        first, second = [], []
        for job in jobs:
            start = ctx.pos(job)[0, :2]
            direct = direct_within is not None and float(np.linalg.norm(start - sink_xy)) <= float(direct_within)
            first.append(0.0 if direct else 2.0 * float(np.linalg.norm(start - relay_xy)) / speed + handling)
            second.append(second_leg)

        def makespan(order: tuple[int, ...]) -> float:
            return solvers.flow_shop_makespan(order, first, second)

        def taken(job: str) -> int | None:
            """When the finishing arm takes the job. The first arm fetches ahead, so the order in which the
            objects first move says nothing about the order in which they are finished."""
            if finisher is not None:
                hits = np.flatnonzero(ctx.held_code(job)[: step + 1].astype(int) & ARM_CODES[finisher])
            else:  # on its way to the sink: nearer to it than its start and than the hand-over spot
                gap = np.linalg.norm(ctx.pos(job)[: step + 1, :2] - sink_xy, axis=1)
                hits = np.flatnonzero(gap < min(gap[0], float(np.linalg.norm(relay_xy - sink_xy))) - eps)
            return int(hits[0]) if hits.size else None

        optimal, worst, mean = solvers.permutation_extremes(len(jobs), makespan)
        times = [(taken(job), index) for index, job in enumerate(jobs)]
        order = tuple(index for when, index in sorted(t for t in times if t[0] is not None))
        observed, _, _ = solvers.permutation_extremes(len(jobs), makespan, prefix=order)
        ref = worst if reference == "worst" else mean
        regret = solvers.norm_regret(observed, optimal, ref)
        progress = len(order) / len(jobs)
        return DecisionResult(
            id=name,
            oracle="flow_shop",
            quality=progress * (1.0 - regret),
            regret=regret,
            progress=progress,
            optimal_cost=optimal,
            observed_cost=observed,
            reference_cost=ref,
            choice=[jobs[i] for i in order],
        )

    return DecisionNode(name, "flow_shop", "", evaluate, commit, lump=False)


@oracle(
    "schedule",
    required=("jobs",),
    summary="Order jobs with precedence constraints and durations across two arms. Cost = makespan of "
    "the order actually used; reference = doing everything one after another. An order that finishes a job "
    "before one of its declared predecessors is not a schedule: full regret.",
)
def _schedule(program: Program, name: str, cfg: dict[str, Any], where: str) -> DecisionNode:
    jobs = cfg["jobs"]
    if not isinstance(jobs, dict) or len(jobs) < 2:
        raise SpecError("jobs maps at least two job names to {done, duration, after, arm}", where=where)
    if len(jobs) > solvers.MAX_PERMUTED:
        raise SpecError(f"schedule supports at most {solvers.MAX_PERMUTED} jobs", where=where)
    names = list(jobs)
    done, durations, parents, arms = [], [], [], []
    for job, entry in jobs.items():
        here = f"{where}.jobs.{job}"
        if not isinstance(entry, dict) or "done" not in entry or "duration" not in entry:
            raise SpecError("a job needs 'done' (event) and 'duration' (seconds)", where=here)
        extra = set(entry) - {"done", "duration", "after", "arm"}
        if extra:
            raise SpecError(f"unknown job keys {sorted(extra)}", where=here)
        after = entry.get("after", [])
        if not isinstance(after, list) or any(parent not in jobs or parent == job for parent in after):
            raise SpecError("'after' must list other jobs", where=here)
        arm = entry.get("arm", "any")
        if arm not in ("any", "left", "right", "both", "none"):
            raise SpecError("arm must be any, left, right, both or none", where=here)
        done.append(program.event(entry["done"], f"{here}.done"))
        durations.append(program.number(entry["duration"], f"{here}.duration"))
        parents.append([names.index(parent) for parent in after])
        arms.append(arm)
    if not math.isfinite(solvers.list_schedule_makespan(range(len(names)), [1.0] * len(names), parents, arms)):
        raise SpecError("job precedence is cyclic", where=where)
    commit = _commit(program, cfg, where)

    def evaluate(ctx: RunContext, when: int | None) -> DecisionResult:
        step = ctx.steps - 1 if when is None else when
        lengths = [reader(ctx) for reader in durations]

        def makespan(order: tuple[int, ...]) -> float:
            return solvers.list_schedule_makespan(order, lengths, parents, arms)

        cache = ctx._cache.setdefault(("schedule", name), {})
        if "optimal" not in cache:
            cache["optimal"] = solvers.permutation_extremes(len(names), makespan)[0]
        optimal = cache["optimal"]
        fired = sorted((when_done, index) for index, event in enumerate(done) if (when_done := event(ctx)) is not None)
        order = tuple(index for when_done, index in fired if when_done <= step)
        observed, _, _ = solvers.permutation_extremes(len(names), makespan, prefix=order)
        serial = float(sum(lengths))
        finished = {index: when_done for when_done, index in fired if when_done <= step}
        # A job finished before one of its declared predecessors: the order is not a schedule at all.
        broken = [names[i] for i in order if any(finished.get(parent, math.inf) > finished[i] for parent in parents[i])]
        regret = 1.0 if broken else solvers.norm_regret(observed, optimal, serial)
        progress = len(order) / len(names)
        return DecisionResult(
            id=name,
            oracle="schedule",
            quality=progress * (1.0 - regret),
            regret=regret,
            progress=progress,
            optimal_cost=optimal,
            observed_cost=observed,
            reference_cost=serial,
            choice=[names[i] for i in order],
            detail={"out_of_order": broken},
        )

    return DecisionNode(name, "schedule", "", evaluate, commit, lump=False)


@oracle(
    "interval_pick",
    required=("arrivals", "values", "window", "service", "picked"),
    optional=("arms",),
    summary="Objects pass on a belt, each reachable for a short window and worth a known value. "
    "Which ones should be picked? Optimum by exhaustive scheduling.",
)
def _interval_pick(program: Program, name: str, cfg: dict[str, Any], where: str) -> DecisionNode:
    arrivals_get = program.values(cfg["arrivals"], f"{where}.arrivals")
    values_get = program.values(cfg["values"], f"{where}.values")
    window = program.number(cfg["window"], f"{where}.window")
    per_item = isinstance(cfg["service"], list) or (isinstance(cfg["service"], str) and cfg["service"].startswith("$"))
    service = program.values(cfg["service"], f"{where}.service") if per_item else program.number(cfg["service"], where)
    arms = int(cfg.get("arms", 1))
    if arms not in (1, 2):
        raise SpecError("arms must be 1 or 2", where=where)
    picked = cfg["picked"]
    if not isinstance(picked, dict) or "do" not in picked or ("of" in picked) == ("zip" in picked):
        raise SpecError("picked is an each-clause: {of: <group>, as: it, do: <boolean signal>}", where=where)
    bindings = program.bindings(picked, f"{where}.picked", {})
    indicators = [program.signal(picked["do"], f"{where}.picked.do", binding) for binding in bindings]
    commit = _commit(program, cfg, where)

    def evaluate(ctx: RunContext, when: int | None) -> DecisionResult:
        step = ctx.steps - 1 if when is None else when
        count = len(indicators)
        arrivals = [float(v) for v in _labels(arrivals_get(ctx), count, f"decision {name}: arrivals")]
        values = [float(v) for v in _labels(values_get(ctx), count, f"decision {name}: values")]
        busy = service(ctx)
        if isinstance(busy, list):
            busy = [float(v) for v in _labels(busy, count, f"decision {name}: service")]
        elif isinstance(busy, bool) or not isinstance(busy, int | float):
            raise TraceError(f"decision {name}: service must be a number or one number per item")
        optimal = solvers.best_pick_value(arrivals, values, window=window(ctx), service=busy, arms=arms)
        taken = [bool(np.any(indicator(ctx)[: step + 1] > 0.5)) for indicator in indicators]
        gained = float(sum(value for value, was_taken in zip(values, taken, strict=True) if was_taken))
        if optimal > 0:
            regret = float(min(1.0, max(0.0, (optimal - gained) / optimal)))
        else:
            regret = 0.0 if gained >= 0 and any(taken) else 1.0
        return DecisionResult(
            id=name,
            oracle="interval_pick",
            quality=1.0 - regret,
            regret=regret,
            progress=float(any(taken)),
            optimal_cost=-optimal,
            observed_cost=-gained,
            reference_cost=0.0,
            choice=[index for index, was_taken in enumerate(taken) if was_taken],
        )

    return DecisionNode(name, "interval_pick", "", evaluate, commit, lump=False)


# --------------------------------------------------------------------------------------
# counting and fingering


@oracle(
    "coin_change",
    required=("values", "counts", "target"),
    summary="Reach a target total with the fewest presses/coins of given denominations "
    "(dynamic programme); overshooting is infeasible.",
)
def _coin_change(program: Program, name: str, cfg: dict[str, Any], where: str) -> DecisionNode:
    counts = cfg["counts"]
    if not isinstance(counts, list) or not counts:
        raise SpecError("counts lists one running counter signal per denomination", where=where)
    values_get = program.values(cfg["values"], f"{where}.values")
    counters = [program.signal(expr, f"{where}.counts[{i}]") for i, expr in enumerate(counts)]
    target_get = program.number(cfg["target"], f"{where}.target")
    commit = _commit(program, cfg, where)

    def evaluate(ctx: RunContext, when: int | None) -> DecisionResult:
        step = ctx.steps - 1 if when is None else when
        values = _labels(values_get(ctx), len(counters), f"decision {name}: values")
        if any(isinstance(v, bool) or not isinstance(v, int) or v < 1 for v in values):
            raise TraceError(f"decision {name}: values must be positive integers, got {values!r}")
        target = int(round(target_get(ctx)))
        optimal = solvers.coin_change_min(values, target)
        if optimal is None or target <= 0:
            raise TraceError(f"decision {name}: target {target} cannot be reached with values {values}")
        pressed = [int(round(float(counter(ctx)[step]))) for counter in counters]
        total = sum(value * count for value, count in zip(values, pressed, strict=True))
        rest = solvers.coin_change_min(values, target - total)
        observed = None if rest is None else float(sum(pressed) + rest)
        reference = float(math.ceil(target / min(values)))
        regret = solvers.norm_regret(observed, float(optimal), max(reference, optimal + 1.0))
        progress = 0.0 if total > target else total / target
        return DecisionResult(
            id=name,
            oracle="coin_change",
            quality=progress * (1.0 - regret),
            regret=regret,
            progress=progress,
            optimal_cost=float(optimal),
            observed_cost=observed,
            reference_cost=reference,
            choice={"counts": pressed, "total": total},
            optimal_choice={"presses": optimal, "target": target},
        )

    return DecisionNode(name, "coin_change", "", evaluate, commit, lump=False)


@oracle(
    "two_hand_path",
    required=("sequence", "targets", "strikes"),
    summary="Which hand plays which note? Cost = hand travel between notes for the chosen sticking "
    "(the approach to a hand's first note is free); optimum by dynamic programming, reference = "
    "playing everything with one hand.",
)
def _two_hand_path(program: Program, name: str, cfg: dict[str, Any], where: str) -> DecisionNode:
    sequence_get = program.values(cfg["sequence"], f"{where}.sequence")
    targets = [program.entity(target, f"{where}.targets", {}) for target in program.names(cfg["targets"], where, {})]
    strikes = cfg["strikes"]
    if not isinstance(strikes, list) or len(strikes) != 2:
        raise SpecError("strikes lists two boolean signals: [left hand strikes, right hand strikes]", where=where)
    strike_signals = [program.signal(expr, f"{where}.strikes[{i}]") for i, expr in enumerate(strikes)]
    commit = _commit(program, cfg, where)

    def evaluate(ctx: RunContext, when: int | None) -> DecisionResult:
        step = ctx.steps - 1 if when is None else when
        sequence = [int(v) for v in _labels(sequence_get(ctx), None, f"decision {name}: sequence")]
        if not sequence or min(sequence) < 0 or max(sequence) >= len(targets):
            raise TraceError(f"decision {name}: sequence must index the {len(targets)} targets")
        positions = np.array([ctx.pos(target)[0, :2] for target in targets])
        played: list[tuple[int, int]] = []
        for hand, signal in enumerate(strike_signals):
            truth = signal(ctx)[: step + 1] > 0.5
            previous = np.concatenate(([False], truth[:-1]))
            played.extend((int(index), hand) for index in np.flatnonzero(truth & ~previous))
        sticking = [hand for _, hand in sorted(played)][: len(sequence)]
        optimal = solvers.two_hand_best(positions, sequence)
        spent, reached = solvers.two_hand_cost(positions, sequence, sticking)
        observed = spent + solvers.two_hand_best(positions, sequence[len(sticking) :], reached)
        one_handed = solvers.two_hand_cost(positions, sequence, [0] * len(sequence))[0]
        regret = solvers.norm_regret(observed, optimal, one_handed)
        progress = len(sticking) / len(sequence)
        return DecisionResult(
            id=name,
            oracle="two_hand_path",
            quality=progress * (1.0 - regret),
            regret=regret,
            progress=progress,
            optimal_cost=optimal,
            observed_cost=observed,
            reference_cost=one_handed,
            choice=["LR"[hand] for hand in sticking],
        )

    return DecisionNode(name, "two_hand_path", "", evaluate, commit, lump=False)
