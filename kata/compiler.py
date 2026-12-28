"""Compile a process spec into an executable evaluator.

``compile_spec`` type-checks every reference in a spec (assets against the asset library,
labels, regions, signals, events, stages, decisions, metrics) and returns a
:class:`CompiledSpec` that maps a :class:`~kata.trace.Trace` to a SCOPE
scorecard and a dense reward stream.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import numpy as np

from kata.errors import SpecError, TraceError
from kata.inventory import DEFAULT_INVENTORY_PATH, AssetInventory
from kata.metrics import METRICS, MetricNode, RuleNode, compile_metrics, compile_rules
from kata.oracles import DecisionNode, compile_decision
from kata.scorecard import (
    DenseReward,
    Evaluation,
    MetricScore,
    RuleScore,
    Scorecard,
    StageScore,
    dense_reward,
)
from kata.signals import Program, Requirements, RunContext, SignalFn, remembered_param
from kata.spec import AXES, ProcessSpec, load_spec
from kata.trace import Trace, pair_key

_PLACE_TARGETS = ("table", "ground")


def load_inventory(path: str | Path | None = None) -> AssetInventory | None:
    """Load the asset snapshot, or ``None`` when it has not been generated."""
    target = Path(path) if path is not None else DEFAULT_INVENTORY_PATH
    return AssetInventory.load(target) if target.is_file() else None


@dataclass
class CompiledSpec:
    spec: ProcessSpec
    program: Program
    metrics: list[MetricNode]
    decisions: list[DecisionNode]
    rules: list[RuleNode]
    success_signals: list[SignalFn]
    success_events: list[Any]
    weights: dict[str, float]
    warnings: list[str]
    success_decisions: dict[str, tuple[str, float]] = field(default_factory=dict)

    @property
    def id(self) -> str:
        return self.spec.id

    @property
    def requirements(self) -> Requirements:
        return self.program.req

    # -- running ------------------------------------------------------------------------
    def check_trace(self, trace: Trace) -> None:
        """Fail early, and specifically, when a trace cannot be scored against this spec."""
        req = self.program.req
        problems: list[str] = []
        for label in sorted(req.poses | req.frames):
            if label not in trace.pos:
                problems.append(f"pose of {label!r}")
        for label in sorted(req.held):
            if label not in trace.held:
                problems.append(f"grasp record of {label!r}")
        for name in sorted(req.joints):
            if name not in trace.joints:
                problems.append(f"joint {name!r}")
        for name in sorted(req.channels):
            if name not in trace.channels:
                problems.append(f"channel {name!r}")
        for arm in sorted(req.grip):
            if arm not in trace.grip:
                problems.append(f"gripper opening of arm {arm!r}")
        for name in sorted(req.params):
            if name not in trace.params:
                problems.append(f"episode parameter ${name}")
        if trace.monitored is not None:
            monitored = {pair_key(a, b) for a, b in trace.monitored}
            for pair in sorted(req.contacts):
                if pair not in monitored:
                    problems.append(f"contact monitoring of {pair[0]!r} <-> {pair[1]!r}")
        if problems:
            raise TraceError(f"trace cannot be scored against {self.spec.id}: missing " + "; ".join(problems))

    def series(self, trace: Trace, *signals: Any) -> dict[str, np.ndarray]:
        """Whole series of named signals or signal expressions on a trace (for debugging specs and strategies)."""
        ctx = RunContext(self.program, trace)
        out: dict[str, np.ndarray] = {}
        for item in signals:
            key = item if isinstance(item, str) else repr(item)
            out[key] = np.asarray(self.program.signal(item, "series")(ctx), dtype=float)
        return out

    def event_times(self, trace: Trace) -> dict[str, int | None]:
        """Step at which each named event fired (``None``: never), plus stage start/done steps."""
        ctx = RunContext(self.program, trace)
        times: dict[str, int | None] = {name: ctx.event_time(name) for name in self.spec.events}
        for stage_id, (started, done) in ctx.stage_times().items():
            times[f"{stage_id}.start"] = started
            times[f"{stage_id}.done"] = done
        return times

    def run(self, trace: Trace | Sequence[Trace]) -> Evaluation:
        """Score an episode. A sequence holds its attempts, if the robot reset the scene: the last one counts, with
        what the robot can know from the ones before, and their scorecards are kept in ``scorecard.earlier``."""
        if not isinstance(trace, Trace):
            *earlier, final = trace
            known: dict[str, float] = {}
            cards = []
            for attempt in earlier:
                cards.append(self.evaluate(replace(attempt, params={**attempt.params, **known})))
                for name, value in self.remember(attempt).items():
                    known[name] = max(value, known.get(name, 0.0))
            result = self.run(replace(final, params={**final.params, **known}))
            result.scorecard.earlier = cards
            return result
        trace.validate()
        self.check_trace(trace)
        ctx = RunContext(self.program, trace)
        stage_times = ctx.stage_times()
        for node in self.decisions:
            ctx.decisions[node.id] = node.run(ctx)

        metric_series: dict[str, np.ndarray] = {}
        axis_series: dict[str, np.ndarray] = {}
        scores: list[MetricScore] = []
        for axis in AXES:
            nodes = [node for node in self.metrics if node.axis == axis]
            total_weight = sum(node.weight for node in nodes)
            combined = np.zeros(ctx.steps)
            for node in nodes:
                series = np.clip(np.asarray(node.series(ctx), dtype=float), 0.0, 1.0)
                if series.shape != (ctx.steps,) or not np.all(np.isfinite(series)):
                    raise TraceError(f"{self.spec.id}: metric {axis}.{node.id} produced an invalid series")
                metric_series[f"{axis}.{node.id}"] = series
                combined += node.weight * series
                scores.append(
                    MetricScore(node.id, axis, node.use, node.weight / total_weight, float(series[-1]), node.doc)
                )
            # An axis without a metric carries no weight (compile_spec); its series stays at zero.
            axis_series[axis] = combined / total_weight if nodes else combined

        # Process rules: graded violations scale the outcome axis; a broken rule fails the episode.
        last = ctx.steps - 1
        critical = self.spec.critical
        rule_scores: list[RuleScore] = []
        compliance = np.ones(ctx.steps)
        for rule in self.rules:
            violated = np.asarray(rule.seconds(ctx), dtype=float)
            free = rule.grace if critical else 0.0  # what does not break the rule must not cost a critical point
            factor = 1.0 - np.clip((violated - free) / (rule.budget - free), 0.0, 1.0)
            compliance *= factor
            rule_scores.append(
                RuleScore(rule.id, float(factor[last]), float(violated[last]), bool(violated[last] > rule.grace + 1e-9))
            )
        axis_series["outcome"] = axis_series["outcome"] * compliance
        if critical:
            # The critical axes decide: a run passes when they are full, and only then do the others count. So a run
            # that fails stays below the share of the critical axes, and one that passes never does.
            passed = np.all([axis_series[axis] >= 1.0 - 1e-9 for axis in critical], axis=0)
            score = sum(self.weights[axis] * axis_series[axis] * (1.0 if axis in critical else passed) for axis in AXES)
        else:
            passed = None
            score = sum(self.weights[axis] * axis_series[axis] for axis in AXES)

        success = (
            bool(passed[last])
            if critical
            else (
                all(bool(signal(ctx)[last] > 0.5) for signal in self.success_signals)
                and all(event(ctx) is not None for event in self.success_events)
                and all(
                    getattr(ctx.decisions[name][0], what) >= bar - 1e-9
                    for name, (what, bar) in self.success_decisions.items()
                )
                and not any(rule.broken for rule in rule_scores)
            )
        )
        card = Scorecard(
            task=self.spec.id,
            success=bool(success),
            total=100.0 * float(score[last]),
            axes={axis: float(axis_series[axis][last]) for axis in AXES},
            weights=dict(self.weights),
            metrics=scores,
            decisions=[ctx.decisions[node.id][0].to_dict() for node in self.decisions],
            rules=rule_scores,
            stages=[StageScore(node.id, *stage_times[node.id]) for node in self.program.stage_nodes],
            steps=ctx.steps,
            seconds=ctx.steps * ctx.dt,
            critical=critical,
        )
        return Evaluation(
            scorecard=card,
            score=np.asarray(score, dtype=float),
            axis_series=axis_series,
            metric_series=metric_series,
            potential=ctx.potential(),
            done_fraction=ctx.done_fraction(),
            dt=ctx.dt,
        )

    def evaluate(self, trace: Trace | Sequence[Trace]) -> Scorecard:
        return self.run(trace).scorecard

    def remember(self, trace: Trace) -> dict[str, float]:
        """What a robot takes along when it resets the scene after ``trace``: parameters for the next attempt."""
        if not self.spec.remembers:
            return {}
        ctx = RunContext(self.program, trace)
        return {remembered_param(name): float(ctx.signal(name)[-1]) for name in self.spec.remembers}

    def probe(self, trace: Trace, names: Sequence[str], step: int = -1) -> dict[str, float]:
        """Values of named signals at one step (default: the last); handy when tuning a spec."""
        unknown = [name for name in names if not self.program.has_signal(name)]
        if unknown:
            raise SpecError(f"unknown signals {unknown}", where=self.spec.id)
        ctx = RunContext(self.program, trace)
        return {name: float(ctx.signal(name)[step]) for name in names}

    def dense_reward(
        self, trace: Trace, *, gamma: float | None = None, scale: float | None = None, terminal: str = "zero"
    ) -> DenseReward:
        shaping = self.spec.shaping
        return dense_reward(
            self.run(trace),
            gamma=float(shaping.get("gamma", 1.0)) if gamma is None else gamma,
            scale=float(shaping.get("scale", 1.0)) if scale is None else scale,
            terminal=terminal,
        )

    # -- introspection ------------------------------------------------------------------
    def describe(self) -> dict[str, Any]:
        spec = self.spec
        return {
            "id": spec.id,
            "title": spec.title,
            "kind": spec.kind,
            "base": spec.base,
            "dimension": spec.dimension,
            "operators": spec.operators,
            "assets": {label: entry.ref for label, entry in spec.assets.items()},
            "stages": [node.id for node in self.program.stage_nodes],
            "decisions": {node.id: node.oracle for node in self.decisions},
            "rules": [rule.id for rule in self.rules],
            "metrics": {axis: [node.id for node in self.metrics if node.axis == axis] for axis in AXES},
            "weights": self.weights,
            "requires": self.program.req.to_dict(),
            "warnings": self.warnings,
        }


def compile_spec(
    source: str | Path | dict[str, Any] | ProcessSpec, inventory: AssetInventory | None | bool = True
) -> CompiledSpec:
    """Compile a spec.

    ``inventory=True`` (default) validates asset references against the bundled snapshot,
    ``inventory=None``/``False`` skips that check, or pass an :class:`AssetInventory`.
    """
    spec = source if isinstance(source, ProcessSpec) else load_spec(source)
    warnings: list[str] = []
    if inventory is True:
        inventory = load_inventory()
        if inventory is None:
            warnings.append("asset snapshot not found; asset references were not checked")
    elif inventory is False:
        inventory = None
    _check_assets(spec, inventory)
    _check_layout(spec)

    program = Program(spec)
    for name in spec.signals:
        program.named_signal(name)
    for name in spec.events:
        program.named_event(name)
    program.compile_stages()

    decisions = [compile_decision(program, name, cfg) for name, cfg in spec.decisions.items()]
    decision_ids = {node.id for node in decisions}
    metrics: list[MetricNode] = []
    for axis in AXES:
        nodes = compile_metrics(program, axis, spec.metrics[axis], decision_ids)
        if not nodes:
            raise SpecError(f"axis {axis!r} has no metric; every task scores all five SCOPE axes", where=spec.id)
        metrics.extend(nodes)
    rules = compile_rules(program)
    scored = {entry["decision"] for entry in spec.metrics["plan"] if entry.get("use") == "regret"}
    unscored = sorted(decision_ids - scored)
    if unscored:
        raise SpecError(f"decisions {unscored} are never scored by a plan metric", where=spec.id)

    success = spec.success
    success_signals = [program.signal(expr, f"success.all[{i}]") for i, expr in enumerate(success.get("all") or [])]
    success_events = [program.event(expr, f"success.events[{i}]") for i, expr in enumerate(success.get("events") or [])]
    raw_bars = success.get("decisions") or {}
    if not isinstance(raw_bars, dict):
        raise SpecError("success.decisions maps a decision id to the quality it must reach", where=spec.id)
    success_decisions: dict[str, tuple[str, float]] = {}
    for name, bar in raw_bars.items():
        if name not in decision_ids:
            raise SpecError(f"success.decisions names unknown decision {name!r}", where=spec.id)
        what = "quality"
        if isinstance(bar, dict) and len(bar) == 1 and next(iter(bar)) in ("quality", "progress"):
            ((what, bar),) = bar.items()
        if isinstance(bar, bool) or not isinstance(bar, int | float) or not 0.0 < bar <= 1.0:
            raise SpecError(
                f"success.decisions.{name} is a quality in (0, 1], or {{progress: p}} / {{quality: q}}", where=spec.id
            )
        success_decisions[name] = (what, float(bar))

    # A task is measured on the axes it has a metric for: an axis left empty carries no weight,
    # and the others share the score in their stated proportions.
    measured = {axis for axis in AXES if any(node.axis == axis for node in metrics)}
    total = sum(spec.weights[axis] for axis in measured)
    if total <= 0:
        raise SpecError("no axis with both a metric and a weight", where=spec.id)
    weights = {axis: (spec.weights[axis] / total if axis in measured else 0.0) for axis in AXES}
    if spec.new_assets:
        warnings.append(f"{len(spec.new_assets)} new asset(s) requested: " + ", ".join(str(a) for a in spec.new_assets))
    return CompiledSpec(
        spec=spec,
        program=program,
        metrics=metrics,
        decisions=decisions,
        rules=rules,
        success_signals=success_signals,
        success_events=success_events,
        weights=weights,
        warnings=warnings,
        success_decisions=success_decisions,
    )


def _check_assets(spec: ProcessSpec, inventory: AssetInventory | None) -> None:
    if inventory is None:
        return
    tags: dict[str, set[str]] = {}
    for label, entry in spec.assets.items():
        kind, category, indices = inventory.resolve(entry.ref, where=f"{spec.id}.assets.{label}")
        shared = inventory.tags(kind, category, indices)
        for member in entry.members:
            tags[member] = shared
    for name, region in spec.regions.items():
        if region.tag is None or region.attach is None:
            continue
        if region.tag not in tags.get(region.attach, set()):
            raise SpecError(
                f"asset {spec.assets_ref(region.attach)} has no support/functional tag {region.tag!r}; "
                f"available: {sorted(tags.get(region.attach, set()))}",
                where=f"{spec.id}.regions.{name}",
            )
    for name, frame in spec.frames.items():
        wanted = frame.tag if frame.tag is not None else frame.keypoint
        if wanted is not None and wanted not in tags.get(frame.parent, set()):
            raise SpecError(
                f"asset {spec.assets_ref(frame.parent)} has no functional tag or keypoint {wanted!r}; "
                f"available: {sorted(tags.get(frame.parent, set()))}",
                where=f"{spec.id}.frames.{name}",
            )


def _check_layout(spec: ProcessSpec) -> None:
    """Every object must be placed exactly once, on something that exists."""
    placed: dict[str, str] = {}
    for index, entry in enumerate(spec.layout["place"]):
        where = f"{spec.id}.layout.place[{index}]"
        if not isinstance(entry, dict) or "what" not in entry or "on" not in entry:
            raise SpecError("a placement needs 'what' and 'on'", where=where)
        if set(entry) - {"what", "on", "stack", "at", "step", "note"}:
            raise SpecError("a placement accepts what, on, stack, at, step and note", where=where)
        if not isinstance(entry.get("stack", False), bool):
            raise SpecError("stack is true/false (objects are listed bottom to top)", where=where)
        for key in ("at", "step"):
            pair = entry.get(key)
            if pair is not None and not (
                isinstance(pair, list) and len(pair) == 2 and all(isinstance(v, int | float) for v in pair)
            ):
                raise SpecError(f"{key} is a nominal [x, y] in table coordinates", where=where)
        if ("at" in entry or "step" in entry) and entry["on"] != "table":
            raise SpecError("at / step give nominal table coordinates: use them with 'on: table'", where=where)
        if "step" in entry and "at" not in entry:
            raise SpecError("step needs at (the position of the first object)", where=where)
        target = entry["on"]
        for part in spec.groups.get(target, [target]) if isinstance(target, str) else [target]:
            if not (part in _PLACE_TARGETS or part in spec.regions or part in spec.objects):
                raise SpecError(f"cannot place on {target!r}: not a region, an object or table/ground", where=where)
        items = entry["what"] if isinstance(entry["what"], list) else [entry["what"]]
        for item in items:
            members = spec.groups.get(item, [item])
            for member in members:
                if member not in spec.objects:
                    raise SpecError(f"{member!r} is not an object", where=where)
                if member in placed:
                    raise SpecError(f"{member!r} is placed twice", where=where)
                placed[member] = str(target)
    missing = sorted(spec.objects - set(placed))
    if missing:
        raise SpecError(f"objects without a placement: {missing}", where=f"{spec.id}.layout")


def available_primitives() -> dict[str, str]:
    """Metric primitives and their one-line meaning (used by the catalog)."""
    return {name: definition.summary for name, definition in sorted(METRICS.items())}
