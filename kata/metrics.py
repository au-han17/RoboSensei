"""Metric primitives: functionals of a trace that score one aspect of the process in [0, 1].

Every primitive returns a *running value*: element ``t`` is what the metric would be worth
if the episode ended at step ``t``.  The final score is the last element; the differences
between consecutive elements are the dense reward the metric pays out.  That one definition
gives both the evaluation scorecard and event-local credit assignment for RL.

Anchoring rules ("no credit without commitment") -- a policy that does nothing scores 0:

* a metric with ``at: <event>`` is 0 until the event fires, then frozen at its value there;
* an *outcome* quality without ``at`` is measured relative to the initial state: it reports
  the share of the initial gap to the goal that has been closed (``baseline: initial``).
  A quality that is already perfect at the start (arms at home, nothing spilled) is a
  maintenance condition and counts in proportion to the stages completed;
* an *economy* metric with ``to: <event>`` is 0 until the interval closes;
* any other economy or care metric is multiplied by the share of completed stages,
  unless the spec sets ``gate`` explicitly, or names critical axes, which are the gate then;
* a *staging* quality must be sampled at an event (``at``).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import numpy as np

from kata.errors import SpecError, TraceError
from kata.geometry import EPS, cumulative_path
from kata.signals import EventFn, Program, RunContext

Series = Callable[[RunContext], np.ndarray]
COMMON_KEYS = {"id", "use", "weight", "gate", "baseline", "doc", "each"}
INSTANT = ("residual", "target", "level")


@dataclass
class MetricNode:
    id: str
    axis: str
    use: str
    weight: float
    doc: str
    series: Series


@dataclass
class RuleNode:
    """A process rule: a condition that must never hold.

    Violations are graded, not fatal: ``budget`` seconds of violation void the outcome
    credit completely, less voids it in proportion.  More than ``grace`` seconds of
    violation also fails the episode.
    """

    id: str
    doc: str
    budget: float
    grace: float
    seconds: Series  # running violation time


def compile_rules(program: Program) -> list[RuleNode]:
    nodes = []
    for index, rule in enumerate(program.spec.rules):
        where = f"rules[{index}]({rule['id']})"
        budget, grace = rule.get("budget", 1.0), rule.get("grace", 0.0)
        for label, value in (("budget", budget), ("grace", grace)):
            if isinstance(value, bool) or not isinstance(value, int | float) or value < 0:
                raise SpecError(f"{label} is a non-negative number of seconds", where=where)
        if budget <= 0 or grace >= budget:
            raise SpecError("budget must be positive and larger than grace", where=where)
        signal = program.signal(rule["never"], f"{where}.never")
        window = _window(program, rule, where, {})

        def seconds(ctx: RunContext, signal=signal, window=window) -> np.ndarray:
            return np.cumsum((signal(ctx) > 0.5) & window(ctx)) * ctx.dt

        nodes.append(RuleNode(rule["id"], str(rule.get("doc", "")), float(budget), float(grace), seconds))
    return nodes


@dataclass(frozen=True)
class MetricDef:
    name: str
    required: tuple[str, ...]
    optional: tuple[str, ...]
    build: Callable[[Program, dict[str, Any], str, dict[str, str]], Series]
    interval: bool
    summary: str


METRICS: dict[str, MetricDef] = {}


def metric(
    name: str, required: tuple[str, ...], optional: tuple[str, ...] = (), *, interval: bool = False, summary: str = ""
):
    def register(fn):
        METRICS[name] = MetricDef(name, required, optional, fn, interval, summary)
        return fn

    return register


def compile_metrics(program: Program, axis: str, entries: list[Any], decision_ids: set[str]) -> list[MetricNode]:
    nodes: list[MetricNode] = []
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        where = f"metrics.{axis}[{index}]"
        if not isinstance(entry, dict) or "id" not in entry or "use" not in entry:
            raise SpecError("a metric needs 'id' and 'use'", where=where)
        where = f"{where}({entry['id']})"
        definition = METRICS.get(entry["use"])
        if definition is None:
            raise SpecError(f"unknown metric primitive {entry['use']!r}; available: {sorted(METRICS)}", where=where)
        allowed = COMMON_KEYS | set(definition.required) | set(definition.optional)
        extra = set(entry) - allowed
        if extra:
            raise SpecError(f"unknown keys {sorted(extra)} for primitive {definition.name}", where=where)
        missing = [key for key in definition.required if key not in entry]
        if missing:
            raise SpecError(f"primitive {definition.name} needs {missing}", where=where)
        if entry["id"] in seen:
            raise SpecError("metric id is used twice on this axis", where=where)
        seen.add(entry["id"])
        if entry["use"] == "regret" and entry["decision"] not in decision_ids:
            raise SpecError(f"unknown decision {entry['decision']!r}", where=where)
        weight = float(entry.get("weight", 1.0))
        if weight <= 0:
            raise SpecError("metric weight must be positive", where=where)
        if axis == "staging" and definition.name in INSTANT and "at" not in entry:
            raise SpecError("a staging metric is sampled at an event: add 'at: <event>'", where=where)

        bindings: list[dict[str, str]] = [{}]
        if "each" in entry:
            if not isinstance(entry["each"], dict) or ("of" in entry["each"]) == ("zip" in entry["each"]):
                raise SpecError("each needs exactly one of 'of' / 'zip'", where=where)
            bindings = program.bindings(entry["each"], f"{where}.each", {})
        for binding in bindings:
            suffix = "" if not binding else "[" + ",".join(binding.values()) + "]"
            series = definition.build(program, entry, where, binding)
            series = _anchor(program, entry, axis, definition, series, where, binding)
            nodes.append(
                MetricNode(
                    id=entry["id"] + suffix,
                    axis=axis,
                    use=definition.name,
                    weight=weight / len(bindings),
                    doc=str(entry.get("doc", "")),
                    series=series,
                )
            )
    return nodes


def _anchor(
    program: Program,
    entry: dict[str, Any],
    axis: str,
    definition: MetricDef,
    series: Series,
    where: str,
    env: dict[str, str],
) -> Series:
    """Apply the interval-completion rule and the gate to a primitive's running value."""
    closes = None
    if definition.interval and axis == "economy" and "to" in entry:
        closes = program.event(entry["to"], f"{where}.to", env)
    default_gate = "progress" if axis in ("economy", "care") and closes is None and "at" not in entry else "none"
    if program.spec.critical and axis not in program.spec.critical:
        default_gate = "none"  # the pass is the gate: these axes count only in a run that passes
    gate = entry.get("gate", default_gate)
    relative = axis == "outcome" and definition.name in INSTANT and "at" not in entry
    baseline = entry.get("baseline", "initial" if relative else "none")
    if baseline not in ("initial", "none"):
        raise SpecError("baseline must be 'initial' or 'none'", where=where)
    gate_event: EventFn | None = None
    if gate not in ("none", "progress"):
        if not isinstance(gate, str):
            raise SpecError("gate must be none, progress, a stage id or an event name", where=where)
        stage_ids = {stage["id"] for stage in program.spec.stages}
        gate_event = program.event(f"{gate}.done" if gate in stage_ids else gate, f"{where}.gate", env)

    def anchored(ctx: RunContext) -> np.ndarray:
        values = np.clip(np.asarray(series(ctx), dtype=float), 0.0, 1.0)
        if baseline == "initial":
            start = float(values[0])
            if start >= 1.0 - 1e-9:
                values = values * ctx.done_fraction()
            else:
                values = np.clip((values - start) / (1.0 - start), 0.0, 1.0)
        if closes is not None:
            when = closes(ctx)
            frozen = np.zeros(ctx.steps)
            if when is not None:
                frozen[when:] = values[when]
            values = frozen
        if gate == "progress":
            values = values * ctx.done_fraction()
        elif gate_event is not None:
            when = gate_event(ctx)
            mask = np.zeros(ctx.steps)
            if when is not None:
                mask[when:] = 1.0
            values = values * mask
        return values

    return anchored


# --------------------------------------------------------------------------------------
# helpers


def _at(program: Program, cfg: dict[str, Any], where: str, env: dict[str, str], quality: Series) -> Series:
    """Freeze a per-step quality at an event (0 before it); without ``at`` it runs live."""
    if "at" not in cfg:
        return quality
    event = program.event(cfg["at"], f"{where}.at", env)

    def frozen(ctx: RunContext) -> np.ndarray:
        out = np.zeros(ctx.steps)
        when = event(ctx)
        if when is not None:
            out[when:] = np.asarray(quality(ctx), dtype=float)[when]
        return out

    return frozen


def _window(
    program: Program, cfg: dict[str, Any], where: str, env: dict[str, str]
) -> Callable[[RunContext], np.ndarray]:
    """Boolean mask of the steps inside ``[from, to]`` (defaults: episode start / end)."""
    start = program.event(cfg["from"], f"{where}.from", env) if "from" in cfg else None
    stop = program.event(cfg["to"], f"{where}.to", env) if "to" in cfg else None

    def mask(ctx: RunContext) -> np.ndarray:
        inside = np.ones(ctx.steps, dtype=bool)
        if start is not None:
            begin = start(ctx)
            if begin is None:
                return np.zeros(ctx.steps, dtype=bool)
            inside[:begin] = False
        if stop is not None:
            end = stop(ctx)
            if end is not None:
                inside[end + 1 :] = False
        return inside

    return mask


def _counter(program: Program, cfg: dict[str, Any], where: str, env: dict[str, str]) -> Series:
    """Running count inside the window: rising edges of ``signal`` or growth of ``count``."""
    if ("signal" in cfg) == ("count" in cfg):
        raise SpecError(
            "needs exactly one of 'signal' (boolean, counts switch-ons) or 'count' (a counter)", where=where
        )
    window = _window(program, cfg, where, env)
    if "signal" in cfg:
        source = program.signal(cfg["signal"], f"{where}.signal", env)

        def edges(ctx: RunContext) -> np.ndarray:
            truth = source(ctx) > 0.5
            previous = np.concatenate(([False], truth[:-1]))
            return np.cumsum(truth & ~previous & window(ctx)).astype(float)

        return edges
    source = program.signal(cfg["count"], f"{where}.count", env)

    def growth(ctx: RunContext) -> np.ndarray:
        steps = np.diff(source(ctx), prepend=source(ctx)[0])
        return np.cumsum(np.maximum(steps, 0.0) * window(ctx))

    return growth


def _best(program: Program, cfg: dict[str, Any], where: str, env: dict[str, str]) -> Callable[[RunContext], float]:
    """A reference cost: a number, a ``$param``, ``{decision: id}`` (that decision's optimal
    cost) or ``{signal: expr, at: event}`` (a signal sampled when an event fires)."""
    value = cfg["best"]
    if isinstance(value, dict) and set(value) == {"signal", "at"}:
        signal = program.signal(value["signal"], f"{where}.best.signal", env)
        event = program.event(value["at"], f"{where}.best.at", env)

        def sampled(ctx: RunContext) -> float:
            when = event(ctx)
            return 0.0 if when is None else float(signal(ctx)[when])

        return sampled
    if isinstance(value, dict):
        if set(value) != {"decision"} or value["decision"] not in program.spec.decisions:
            raise SpecError(
                "best accepts a number, a $param, {decision: <id>} or {signal: <expr>, at: <event>}", where=where
            )
        decision_id = value["decision"]

        def from_decision(ctx: RunContext) -> float:
            result = ctx.decisions[decision_id][0]
            if result.optimal_cost is None:
                raise TraceError(f"decision {decision_id} exposes no optimal cost")
            return float(result.optimal_cost)

        return from_decision
    return program.number(value, f"{where}.best")


def _slack(cfg: dict[str, Any], where: str) -> float:
    slack = cfg.get("slack", 1.0)
    if isinstance(slack, bool) or not isinstance(slack, int | float) or slack < 1.0:
        raise SpecError("slack must be a number >= 1", where=where)
    return float(slack)


# --------------------------------------------------------------------------------------
# instantaneous qualities (outcome, staging)


@metric(
    "residual",
    required=("signal", "scale"),
    optional=("tol", "at"),
    summary="1 at or below tol, falling linearly to 0 at scale. With at: sampled when that event fires.",
)
def _residual(program: Program, cfg: dict[str, Any], where: str, env: dict[str, str]) -> Series:
    signal = program.signal(cfg["signal"], f"{where}.signal", env)
    scale = program.number(cfg["scale"], f"{where}.scale")
    tol = program.number(cfg.get("tol", 0.0), f"{where}.tol")

    def quality(ctx: RunContext) -> np.ndarray:
        low, high = tol(ctx), scale(ctx)
        if high <= low:
            raise TraceError(f"{where}: scale must exceed tol")
        return 1.0 - np.clip((signal(ctx) - low) / (high - low), 0.0, 1.0)

    return _at(program, cfg, where, env, quality)


@metric(
    "target",
    required=("signal", "target", "scale"),
    optional=("tol", "at"),
    summary="Closeness of a signal to a target value: 1 within tol, 0 at a distance of scale.",
)
def _target(program: Program, cfg: dict[str, Any], where: str, env: dict[str, str]) -> Series:
    signal = program.signal(cfg["signal"], f"{where}.signal", env)
    target = program.number(cfg["target"], f"{where}.target")
    scale = program.number(cfg["scale"], f"{where}.scale")
    tol = program.number(cfg.get("tol", 0.0), f"{where}.tol")

    def quality(ctx: RunContext) -> np.ndarray:
        low, high = tol(ctx), scale(ctx)
        if high <= low:
            raise TraceError(f"{where}: scale must exceed tol")
        return 1.0 - np.clip((np.abs(signal(ctx) - target(ctx)) - low) / (high - low), 0.0, 1.0)

    return _at(program, cfg, where, env, quality)


@metric(
    "level",
    required=("signal",),
    optional=("at",),
    summary="A signal that is already a quality in [0, 1] (a fraction, or a boolean).",
)
def _level(program: Program, cfg: dict[str, Any], where: str, env: dict[str, str]) -> Series:
    signal = program.signal(cfg["signal"], f"{where}.signal", env)
    return _at(program, cfg, where, env, lambda ctx: np.clip(signal(ctx), 0.0, 1.0))


# --------------------------------------------------------------------------------------
# plan


@metric(
    "regret", required=("decision",), summary="Quality of a decision scored by its oracle: progress x (1 - regret)."
)
def _regret(program: Program, cfg: dict[str, Any], where: str, env: dict[str, str]) -> Series:
    decision_id = cfg["decision"]
    return lambda ctx: ctx.decisions[decision_id][1]


@metric("order", required=("events",), summary="Share of event pairs that fired in the listed order.")
def _order(program: Program, cfg: dict[str, Any], where: str, env: dict[str, str]) -> Series:
    names = cfg["events"]
    if not isinstance(names, list) or len(names) < 2:
        raise SpecError("order needs a list of at least two events", where=where)
    events = [program.event(item, f"{where}.events[{i}]", env) for i, item in enumerate(names)]
    pairs = [(i, j) for i in range(len(events)) for j in range(i + 1, len(events))]

    def series(ctx: RunContext) -> np.ndarray:
        times = [event(ctx) for event in events]
        out = np.zeros(ctx.steps)
        for i, j in pairs:
            if times[i] is not None and times[j] is not None and times[i] < times[j]:
                out[times[j] :] += 1.0
        return out / len(pairs)

    return series


@metric(
    "precedence",
    required=("pairs",),
    summary="Share of 'a before b' constraints met; a constraint whose b never happens earns nothing.",
)
def _precedence(program: Program, cfg: dict[str, Any], where: str, env: dict[str, str]) -> Series:
    raw = cfg["pairs"]
    if not isinstance(raw, list) or not raw or any(not isinstance(pair, list) or len(pair) != 2 for pair in raw):
        raise SpecError("pairs is a list of [before, after] event pairs", where=where)
    pairs = [
        (program.event(a, f"{where}.pairs[{i}][0]", env), program.event(b, f"{where}.pairs[{i}][1]", env))
        for i, (a, b) in enumerate(raw)
    ]

    def series(ctx: RunContext) -> np.ndarray:
        out = np.zeros(ctx.steps)
        for before, after in pairs:
            first, second = before(ctx), after(ctx)
            if first is not None and second is not None and first < second:
                out[second:] += 1.0
        return out / len(pairs)

    return series


# --------------------------------------------------------------------------------------
# economy


@metric(
    "path_ratio",
    required=("of", "best"),
    optional=("from", "to", "slack", "horizontal", "except"),
    interval=True,
    summary="Shortest admissible travel divided by the travel actually used (SPL-style), in [0, 1]. "
    "'slack' (>= 1) is how far above the lower bound still earns full marks; 'horizontal: true' "
    "measures travel in the table plane only (for lower bounds that ignore lifting); 'except' maps "
    "entities to signals: the travel of one does not count as long as its signal holds.",
)
def _path_ratio(program: Program, cfg: dict[str, Any], where: str, env: dict[str, str]) -> Series:
    group = program.group(cfg["of"], f"{where}.of", env)
    best = _best(program, cfg, where, env)
    slack = _slack(cfg, where)
    window = _window(program, cfg, where, env)
    horizontal = cfg.get("horizontal", False)
    if not isinstance(horizontal, bool):
        raise SpecError("horizontal is true/false", where=where)
    dims = 2 if horizontal else 3
    spared = cfg.get("except", {})
    if not isinstance(spared, dict) or set(spared) - set(group):
        raise SpecError("except maps entities of the group to signals", where=where)
    spared = {name: program.signal(signal, f"{where}.except.{name}", env) for name, signal in spared.items()}

    def series(ctx: RunContext) -> np.ndarray:
        inside = window(ctx)
        travelled = np.zeros(ctx.steps)
        for name in group:
            steps = np.diff(cumulative_path(ctx.pos(name)[:, :dims]), prepend=0.0)
            counts = spared[name](ctx) <= 0.5 if name in spared else 1.0
            travelled += np.cumsum(steps * inside) * counts
        return np.minimum(1.0, slack * best(ctx) / np.maximum(travelled, EPS))

    return series


@metric(
    "time_ratio",
    required=("best",),
    optional=("from", "to", "slack"),
    interval=True,
    summary="Reference duration (s) divided by the duration actually used, in [0, 1].",
)
def _time_ratio(program: Program, cfg: dict[str, Any], where: str, env: dict[str, str]) -> Series:
    best = _best(program, cfg, where, env)
    slack = _slack(cfg, where)
    window = _window(program, cfg, where, env)

    def series(ctx: RunContext) -> np.ndarray:
        elapsed = np.cumsum(window(ctx)) * ctx.dt
        return np.minimum(1.0, slack * best(ctx) / np.maximum(elapsed, ctx.dt))

    return series


@metric(
    "count_ratio",
    required=("best",),
    optional=("signal", "count", "from", "to", "slack", "free"),
    interval=True,
    summary="Fewest possible actions divided by the actions actually used (moves, strokes, presses); "
    "'free' is how many more than the fewest still earn full marks.",
)
def _count_ratio(program: Program, cfg: dict[str, Any], where: str, env: dict[str, str]) -> Series:
    counter = _counter(program, cfg, where, env)
    best = _best(program, cfg, where, env)
    slack, free = _slack(cfg, where), cfg.get("free", 0)
    if isinstance(free, bool) or not isinstance(free, int) or free < 0:
        raise SpecError("free must be a whole number >= 0", where=where)

    def series(ctx: RunContext) -> np.ndarray:
        floor = max(slack * best(ctx) + free, EPS)
        return floor / np.maximum(counter(ctx), floor)

    return series


@metric(
    "excess",
    required=("allow",),
    optional=("signal", "count", "best", "from", "to"),
    interval=True,
    summary="1 while a count stays at its minimum 'best', falling to 0 once it exceeds it by 'allow' "
    "(regrasps, retries, drops, collisions).",
)
def _excess(program: Program, cfg: dict[str, Any], where: str, env: dict[str, str]) -> Series:
    counter = _counter(program, cfg, where, env)
    best = program.number(cfg.get("best", 0), f"{where}.best")
    allow = program.number(cfg["allow"], f"{where}.allow")

    def series(ctx: RunContext) -> np.ndarray:
        return 1.0 - np.clip((counter(ctx) - best(ctx)) / max(allow(ctx), EPS), 0.0, 1.0)

    return series


@metric(
    "overlap",
    required=("a", "b"),
    optional=("target", "from", "to"),
    interval=True,
    summary="Bimanual concurrency: time both booleans hold / time either holds, relative to a target share.",
)
def _overlap(program: Program, cfg: dict[str, Any], where: str, env: dict[str, str]) -> Series:
    first = program.signal(cfg["a"], f"{where}.a", env)
    second = program.signal(cfg["b"], f"{where}.b", env)
    target = program.number(cfg.get("target", 1.0), f"{where}.target")
    window = _window(program, cfg, where, env)

    def series(ctx: RunContext) -> np.ndarray:
        inside = window(ctx)
        a, b = first(ctx) > 0.5, second(ctx) > 0.5
        both = np.cumsum(a & b & inside)
        either = np.cumsum((a | b) & inside)
        return np.clip(both / np.maximum(either, 1) / max(target(ctx), EPS), 0.0, 1.0)

    return series


# --------------------------------------------------------------------------------------
# care


@metric(
    "exposure",
    required=("signal", "budget"),
    optional=("from", "to", "free"),
    interval=True,
    summary="Graded violation time: 1 with no violation, 0 once the boolean has held for 'budget' seconds. "
    "The first 'free' seconds cost nothing (time that cannot be avoided, such as the first reach).",
)
def _exposure(program: Program, cfg: dict[str, Any], where: str, env: dict[str, str]) -> Series:
    signal = program.signal(cfg["signal"], f"{where}.signal", env)
    budget = program.number(cfg["budget"], f"{where}.budget")
    free = program.number(cfg.get("free", 0.0), f"{where}.free")
    window = _window(program, cfg, where, env)

    def series(ctx: RunContext) -> np.ndarray:
        violated = np.cumsum((signal(ctx) > 0.5) & window(ctx)) * ctx.dt
        return 1.0 - np.clip((violated - free(ctx)) / max(budget(ctx), EPS), 0.0, 1.0)

    return series


@metric(
    "peak",
    required=("signal", "soft", "hard"),
    optional=("from", "to"),
    interval=True,
    summary="Worst value so far: 1 at or below 'soft', 0 at or above 'hard' (impulses, tilt, displacement).",
)
def _peak(program: Program, cfg: dict[str, Any], where: str, env: dict[str, str]) -> Series:
    signal = program.signal(cfg["signal"], f"{where}.signal", env)
    soft = program.number(cfg["soft"], f"{where}.soft")
    hard = program.number(cfg["hard"], f"{where}.hard")
    window = _window(program, cfg, where, env)

    def series(ctx: RunContext) -> np.ndarray:
        low, high = soft(ctx), hard(ctx)
        if high <= low:
            raise TraceError(f"{where}: hard must exceed soft")
        worst = np.maximum.accumulate(np.where(window(ctx), signal(ctx), -np.inf))
        worst = np.where(np.isfinite(worst), worst, low)
        return 1.0 - np.clip((worst - low) / (high - low), 0.0, 1.0)

    return series


@metric(
    "integral",
    required=("signal", "budget"),
    optional=("from", "to"),
    interval=True,
    summary="Accumulated cost: 1 at zero, 0 once the time-integral of the signal reaches 'budget'.",
)
def _integral(program: Program, cfg: dict[str, Any], where: str, env: dict[str, str]) -> Series:
    signal = program.signal(cfg["signal"], f"{where}.signal", env)
    budget = program.number(cfg["budget"], f"{where}.budget")
    window = _window(program, cfg, where, env)

    def series(ctx: RunContext) -> np.ndarray:
        spent = np.cumsum(np.maximum(signal(ctx), 0.0) * window(ctx)) * ctx.dt
        return 1.0 - np.clip(spent / max(budget(ctx), EPS), 0.0, 1.0)

    return series
