"""Render the task catalog and the vocabulary reference from the specs themselves.

The catalog (``docs/next_gen/03_task_catalog.md``) is generated, never written by hand, so it
cannot drift from what the evaluator actually computes::

    python -m kata catalog
    python -m kata vocab
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from kata.compiler import CompiledSpec
from kata.metrics import METRICS
from kata.oracles import ORACLES
from kata.signals import OPS
from kata.spec import AXES, BASE_TASKS, DEFAULT_AXIS_WEIGHTS, DIMENSIONS, OPERATORS, PRELUDE
from kata.trace import EE_ENTITIES

SPEC_LINK = "../../task/RoboDojo/next_gen/specs"
AXIS_TITLES = {
    "outcome": "Outcome",
    "plan": "Plan",
    "staging": "Staging",
    "economy": "Economy",
    "care": "Care",
}
DIMENSION_TITLES = {
    "generalization": "Generalization",
    "memory": "Memory",
    "precision": "Precision",
    "long_horizon": "Long horizon",
    "open": "Open",
    "planning": "Planning (composites)",
}
OPERATOR_NOTES = {
    "lift": "the scene leaves the single table plane (stands, platforms, racks, the floor)",
    "choice": "several ways lead to the goal and an oracle knows the cheapest",
    "staging": "an intermediate configuration is measured at the moment it is used",
    "coupling": "two arms, a tool or a machine have to be coordinated in time",
    "budget": "a scarce quantity (moves, looks, presses, seconds) is counted against a bound",
    "information": "something has to be watched, remembered, read or worked out",
}
MAX_EXPR = 96


# --------------------------------------------------------------------------------------
# formatting helpers


CONTACT_NOTES = {
    "objects": "between objects",
    "fingers": "between gripper fingers and objects",
    "table": "between objects and the table top",
    "anything": "of an object with anything",
}


def _number(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return f"{value:g}"
    return str(value)


def _call_args(args: Any) -> str:
    if isinstance(args, dict):
        return ", ".join(f"{key}={_expr(value)}" for key, value in args.items())
    if isinstance(args, list):
        return ", ".join(f"[{_call_args(item)}]" if isinstance(item, list) else _expr(item) for item in args)
    return _expr(args)


def _expr(expr: Any) -> str:
    """A signal or event expression as compact one-line text."""
    if isinstance(expr, bool | int | float):
        return _number(expr)
    if isinstance(expr, str):
        return expr
    if isinstance(expr, list):
        return "[" + _call_args(expr) + "]"
    if isinstance(expr, dict):
        if set(expr) == {"each"} and isinstance(expr["each"], dict):
            each = expr["each"]
            source = each.get("of", each.get("zip"))
            return f"{each.get('reduce', 'sum')} over {_expr(source)} of {_expr(each.get('do'))}"
        if len(expr) == 1:
            ((name, args),) = expr.items()
            return f"{name}({_call_args(args)})"
        return "{" + ", ".join(f"{key}: {_expr(value)}" for key, value in expr.items()) + "}"
    return str(expr)


def _short(expr: Any, limit: int = MAX_EXPR) -> str:
    text = _expr(expr)
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _code(expr: Any) -> str:
    return "`" + _short(expr).replace("`", "'").replace("|", "\\|") + "`"


def _cell(text: str) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def _anchor(spec_id: str) -> str:
    return spec_id.lower()


def _window(entry: dict[str, Any]) -> str:
    parts = []
    if "from" in entry:
        parts.append(f"from {_code(entry['from'])}")
    if "to" in entry:
        parts.append(f"until {_code(entry['to'])}")
    return (" " + " ".join(parts)) if parts else ""


def _best(entry: dict[str, Any]) -> str:
    best = entry.get("best")
    if isinstance(best, dict) and "decision" in best:
        return f"the optimum of decision `{best['decision']}`"
    if isinstance(best, dict) and "signal" in best:
        return f"{_code(best['signal'])} at {_code(best['at'])}"
    return _code(best)


def describe_metric(entry: dict[str, Any]) -> str:
    """One line saying what a metric measures, derived from its definition."""
    use = entry["use"]
    at = f", sampled at {_code(entry['at'])}" if "at" in entry else ""
    if use == "residual":
        tol = entry.get("tol", 0)
        text = f"{_code(entry['signal'])} should be 0: full credit up to {_number(tol)}, none from {_number(entry['scale'])}{at}"
    elif use == "target":
        text = (
            f"{_code(entry['signal'])} should equal {_code(entry['target'])}: full credit within "
            f"{_number(entry.get('tol', 0))}, none at a distance of {_code(entry['scale'])}{at}"
        )
    elif use == "level":
        text = f"{_code(entry['signal'])}, read as a share between 0 and 1{at}"
    elif use == "regret":
        text = f"quality of decision `{entry['decision']}` against its oracle"
    elif use == "order":
        text = "events in this order: " + " → ".join(_code(event) for event in entry["events"])
    elif use == "precedence":
        text = "; ".join(f"{_code(first)} before {_code(second)}" for first, second in entry["pairs"])
    elif use == "path_ratio":
        text = f"travel of {_code(entry['of'])} against {_best(entry)}{_window(entry)}"
        if "except" in entry:
            text += "; not counted: " + ", ".join(f"{_code(k)} while {_code(v)}" for k, v in entry["except"].items())
    elif use == "time_ratio":
        best = entry.get("best")
        unit = " s" if isinstance(best, int | float) and not isinstance(best, bool) else " (seconds)"
        text = f"duration against {_best(entry)}{unit}{_window(entry)}"
    elif use == "count_ratio":
        counted = entry.get("count", entry.get("signal"))
        text = f"count of {_code(counted)} against the minimum {_best(entry)}{_window(entry)}"
    elif use == "excess":
        counted = entry.get("count", entry.get("signal"))
        text = (
            f"count of {_code(counted)} above {_number(entry.get('best', 0))}: "
            f"no credit left at {_number(entry['allow'])} more{_window(entry)}"
        )
    elif use == "overlap":
        text = (
            f"share of time {_code(entry['a'])} and {_code(entry['b'])} hold together, "
            f"target {_number(entry.get('target', 1.0))}{_window(entry)}"
        )
    elif use == "exposure":
        free = f" beyond the first {_number(entry['free'])} s" if entry.get("free") else ""
        text = f"seconds of {_code(entry['signal'])}{free}: no credit left after {_number(entry['budget'])} s{_window(entry)}"
    elif use == "peak":
        text = (
            f"worst value of {_code(entry['signal'])}: full credit up to {_number(entry['soft'])}, "
            f"none from {_number(entry['hard'])}{_window(entry)}"
        )
    elif use == "integral":
        text = f"accumulated {_code(entry['signal'])}: no credit left at {_number(entry['budget'])}{_window(entry)}"
    else:
        text = use
    if "each" in entry:
        source = entry["each"].get("of", entry["each"].get("zip"))
        text += f" (one metric per member of {_code(source)})"
    if "gate" in entry:
        text += f"; paid once stage `{entry['gate']}` is done" if entry["gate"] not in ("progress", "none") else ""
    return text


PLAN_WITHOUT_ORACLE = {
    "order": "step order",
    "precedence": "precedence",
    "count_ratio": "action count",
    "excess": "retry count",
    "path_ratio": "path length",
    "time_ratio": "duration",
    "residual": "arrangement",
    "target": "arrangement",
    "level": "arrangement",
}


def _plan_element(compiled: CompiledSpec) -> str:
    """Decision oracles of a task, then what its other plan metrics judge (in words)."""
    oracles = [f"`{node.oracle}`" for node in compiled.decisions]
    others = {entry["use"] for entry in compiled.spec.metrics.get("plan", []) if entry["use"] != "regret"}
    words = sorted({PLAN_WITHOUT_ORACLE.get(name, name) for name in others})
    parts = oracles + words
    return ", ".join(parts) if parts else "-"


def _stage_line(compiled: CompiledSpec) -> str:
    """Stages with their dependencies: a linear chain reads a → b, parallel branches are named."""
    lines = []
    previous: str | None = None
    for stage in compiled.spec.stages:
        after = stage.get("after")
        if after is None:
            after = [] if previous is None else [previous]
        need = (
            ""
            if after == ([] if previous is None else [previous])
            else (" (independent)" if not after else f" (after {', '.join(after)})")
        )
        doc = f": {_cell(stage['doc'])}" if stage.get("doc") else ""
        lines.append(f"`{stage['id']}`{need}{doc}")
        previous = stage["id"]
    return lines


# --------------------------------------------------------------------------------------
# one task


def render_task(compiled: CompiledSpec, number: int) -> str:
    spec = compiled.spec
    folder = "upgrade" if spec.kind == "upgrade" else "composite"
    out: list[str] = []
    out.append(f"### {spec.id}")
    out.append("")
    out.append(f"**{number}. {spec.title}**")
    out.append("")
    base = ", ".join(f"`{task}`" for task in spec.base)
    facts = [
        f"{'Base task' if spec.kind == 'upgrade' else 'Built from'}: {base}",
        f"operators: {', '.join(spec.operators)}",
        f"step limit: {spec.step_lim}",
    ]
    if spec.robot != "dual_x5":
        facts.append("robot: two table arms plus the support arm")
    if spec.scene_config != "default":
        facts.append(f"scene: {spec.scene_config}")
    facts.append(f"[spec]({SPEC_LINK}/{folder}/{spec.id}.yml)")
    out.append(" · ".join(facts))
    out.append("")
    out.append(f"*Instruction.* {_cell(spec.instruction)}")
    out.append("")
    label = "What the original checks." if spec.kind == "upgrade" else "What the source tasks check."
    out.append(f"*{label}* {_cell(spec.premise)}")
    out.append("")
    out.append(f"*What is new.* {_cell(spec.upgrade)}")
    out.append("")

    assets = []
    for entry in spec.assets.values():
        count = f" ×{entry.count}" if entry.count else ""
        assets.append(f"`{entry.label}`{count} = {entry.ref} ({entry.role})")
    out.append("*Scene, existing assets only.* " + "; ".join(assets) + ".")
    out.append("")

    out.append("*Stages.* " + " → ".join(_stage_line(compiled)))
    out.append("")

    for name, cfg in spec.decisions.items():
        doc = f" {_cell(cfg['doc'])}" if cfg.get("doc") else ""
        out.append(f"*Decision `{name}`* (oracle `{cfg['oracle']}`).{doc}")
        out.append("")

    out.append("| Axis | Metric | Primitive | What it measures |")
    out.append("| :-- | :-- | :-- | :-- |")
    for axis in AXES:
        for entry in spec.metrics.get(axis, []):
            meaning = describe_metric(entry)
            if entry.get("doc"):
                meaning = f"{_cell(entry['doc'])}. Definition: {meaning}"
            weight = f" (×{_number(entry['weight'])})" if entry.get("weight", 1) != 1 else ""
            out.append(f"| {AXIS_TITLES[axis]} | `{entry['id']}`{weight} | {entry['use']} | {_cell(meaning)} |")
    out.append("")

    if spec.rules:
        out.append(
            "*Process rules* (violation time scales the outcome credit down; beyond the grace time the episode fails):"
        )
        out.append("")
        for rule in spec.rules:
            doc = f" — {_cell(rule['doc'])}" if rule.get("doc") else ""
            budget, grace = rule.get("budget", 1.0), rule.get("grace", 0.0)
            out.append(
                f"- `{rule['id']}`: never {_code(rule['never'])}{doc} "
                f"(budget {_number(budget)} s, grace {_number(grace)} s)"
            )
        out.append("")

    success = spec.success
    parts = [_code(signal) for signal in success.get("all", [])]
    parts += [f"event {_code(event)}" for event in success.get("events", [])]
    for name, bar in success.get("decisions", {}).items():
        if isinstance(bar, dict):
            ((what, level),) = bar.items()
        else:
            what, level = "quality", bar
        parts.append(f"decision `{name}` {what} ≥ {_number(level)}")
    out.append("*Success.* " + " and ".join(parts) + (", and no rule broken." if spec.rules else "."))
    out.append("")

    inputs = []
    for name, cfg in spec.params.items():
        inputs.append(f"parameter `${name}` ({_cell(cfg.get('doc', ''))})")
    for name, cfg in spec.channels.items():
        inputs.append(f"channel `{name}` ({_cell(cfg.get('doc', ''))})")
    for name in sorted(compiled.requirements.marks):
        inputs.append(f"mark `{name}`")
    if inputs:
        out.append("*Supplied by the task each episode.* " + "; ".join(inputs) + ".")
        out.append("")
    reads = [CONTACT_NOTES[kind] for kind in CONTACT_NOTES if kind in compiled.requirements.contact_kinds()]
    if reads:
        out.append("*Contacts read.* " + "; ".join(reads) + ".")
        out.append("")
    if spec.notes:
        out.append(f"*Note.* {_cell(spec.notes)}")
        out.append("")
    return "\n".join(out)


# --------------------------------------------------------------------------------------
# the whole catalog


def _ordered(compiled: list[CompiledSpec]) -> tuple[list[CompiledSpec], list[CompiledSpec]]:
    order = {task: index for index, task in enumerate(BASE_TASKS)}
    upgrades = sorted((c for c in compiled if c.spec.kind == "upgrade"), key=lambda c: order[c.spec.base[0]])
    composites = sorted((c for c in compiled if c.spec.kind == "composite"), key=lambda c: c.spec.id)
    return upgrades, composites


def asset_usage(compiled: list[CompiledSpec]) -> Counter:
    """How many tasks use each asset category (``Kind/category``)."""
    usage: Counter = Counter()
    for item in compiled:
        usage.update({"/".join(entry.ref.split("/")[:2]) for entry in item.spec.assets.values()})
    return usage


def render_catalog(compiled: list[CompiledSpec]) -> str:
    upgrades, composites = _ordered(compiled)
    usage = asset_usage(compiled)
    new_assets = sum(len(item.spec.new_assets) for item in compiled)
    oracle_use = Counter(node.oracle for item in compiled for node in item.decisions)
    out: list[str] = []
    out.append("# Task catalog")
    out.append("")
    out.append(
        "Generated by `python -m kata catalog` from the specs under "
        "`task/RoboDojo/next_gen/specs/`. Do not edit by hand: change a spec and regenerate."
    )
    out.append("")
    out.append(
        f"{len(compiled)} tasks: {len(upgrades)} upgrades, one for each of the {len(BASE_TASKS)} base tasks, and "
        f"{len(composites)} composites that combine elements of {len({t for c in composites for t in c.spec.base})} "
        f"base tasks. They use {len(usage)} existing asset categories and {new_assets} new assets. "
        "Every spec compiles, passes the idle audit (an episode in which the robot does nothing scores 0) "
        "and has been executed on synthetic episodes. None has been run in Isaac Sim: sizes, offsets and "
        "thresholds are drafts taken from asset bounding boxes and the base-task configs."
    )
    out.append("")

    out.append("## How to read an entry")
    out.append("")
    out.append(
        "Each entry gives the instruction, what the source task checks today, what is new, the scene "
        "(asset references into `Assets/`), the stage graph, the decisions an oracle scores, and one table row "
        "per metric. Metrics are grouped by the five SCOPE axes; the default weights are "
        + ", ".join(f"{AXIS_TITLES[axis].lower()} {DEFAULT_AXIS_WEIGHTS[axis]:.2f}" for axis in AXES)
        + ". The framework document (`02_scope_framework.md`) defines the axes and the primitives."
    )
    out.append("")
    out.append("Upgrade operators:")
    out.append("")
    for name in OPERATORS:
        count = sum(name in item.spec.operators for item in compiled)
        out.append(f"- **{name}** ({count} tasks): {OPERATOR_NOTES[name]}")
    out.append("")

    out.append("## Overview")
    out.append("")
    out.append("### Upgrades")
    out.append("")
    out.append("| # | Base task | Upgraded task | Operators | Plan element | Rules |")
    out.append("| --: | :-- | :-- | :-- | :-- | --: |")
    for number, item in enumerate(upgrades, start=1):
        spec = item.spec
        out.append(
            f"| {number} | `{spec.base[0]}` | [{spec.id}](#{_anchor(spec.id)}) | {', '.join(spec.operators)} | "
            f"{_plan_element(item)} | {len(spec.rules)} |"
        )
    out.append("")
    out.append("### Composites")
    out.append("")
    out.append("| # | Task | Built from | Operators | Plan element | Rules |")
    out.append("| --: | :-- | :-- | :-- | :-- | --: |")
    for number, item in enumerate(composites, start=len(upgrades) + 1):
        spec = item.spec
        out.append(
            f"| {number} | [{spec.id}](#{_anchor(spec.id)}) | {', '.join(f'`{task}`' for task in spec.base)} | "
            f"{', '.join(spec.operators)} | {_plan_element(item)} | {len(spec.rules)} |"
        )
    out.append("")
    out.append(
        "Oracles in use: " + ", ".join(f"`{name}` ({count})" for name, count in sorted(oracle_use.items())) + "."
    )
    out.append("")

    out.append("### What the tasks read from the simulator")
    out.append("")
    out.append(
        "What a recorder has to supply, by the number of tasks that read it. The last three rows are what "
        "the current contact monitor does not report (section 9 of the framework document)."
    )
    out.append("")
    out.append("| Input | Tasks |")
    out.append("| :-- | --: |")
    kinds = [item.requirements.contact_kinds() for item in compiled]
    arms = set(EE_ENTITIES)
    rows = [
        ("Object poses", sum(bool(item.requirements.poses - arms) for item in compiled)),
        ("End-effector poses", sum(bool(item.requirements.poses & arms) for item in compiled)),
        ("Which arm holds which object", sum(bool(item.requirements.held) for item in compiled)),
        ("Joint positions (lids, levers, buttons)", sum(bool(item.requirements.joints) for item in compiled)),
        (
            "Task channels (fluid levels, counters, power state)",
            sum(bool(item.requirements.channels) for item in compiled),
        ),
        (
            "Marks set by the task (a demonstration or an opponent's move is over)",
            sum(bool(item.requirements.marks) for item in compiled),
        ),
        ("Keypoints (cloth)", sum(any(f.keypoint for f in item.spec.frames.values()) for item in compiled)),
        (
            "No contacts, or contacts between objects only",
            sum(not (k & {"fingers", "table", "anything"}) for k in kinds),
        ),
        ("Contacts with the gripper fingers", sum("fingers" in k for k in kinds)),
        ("Contacts with the table top", sum("table" in k for k in kinds)),
        ("Contact of an object with anything", sum("anything" in k for k in kinds)),
    ]
    for label, count in rows:
        out.append(f"| {label} | {count} |")
    out.append("")

    number = 0
    for dimension in DIMENSIONS:
        members = [item for item in upgrades if item.spec.dimension == dimension]
        if not members:
            continue
        out.append(f"## Upgrades: {DIMENSION_TITLES[dimension].lower()}")
        out.append("")
        for item in members:
            number += 1
            out.append(render_task(item, number))
    out.append("## Composites: reasoning and planning")
    out.append("")
    for item in composites:
        number += 1
        out.append(render_task(item, number))

    out.append("## Asset reuse")
    out.append("")
    out.append("Asset categories by the number of tasks that use them:")
    out.append("")
    out.append(
        ", ".join(f"{name} ({count})" for name, count in sorted(usage.items(), key=lambda kv: (-kv[1], kv[0]))) + "."
    )
    out.append("")
    return "\n".join(out)


# --------------------------------------------------------------------------------------
# vocabulary


def _signature(name: str) -> str:
    operator = OPS[name]
    params = ", ".join(param for param, _ in operator.params)
    if operator.variadic:
        params = (params + ", " if params else "") + "..."
    options = ", ".join(f"{key}={_number(default)}" for key, (_, default) in operator.options.items())
    return f"{name}({params}{'; ' + options if options else ''})"


def render_vocabulary() -> str:
    out: list[str] = []
    out.append(f"Signal operators ({len(OPS)})")
    out.append("=" * 40)
    for name in OPS:
        out.append(f"  {_signature(name):<52} {OPS[name].doc.splitlines()[0] if OPS[name].doc else ''}")
    out.append("")
    out.append("Built-in signals")
    out.append("=" * 40)
    for name, doc in PRELUDE.items():
        out.append(f"  {name:<52} {doc}")
    out.append("")
    out.append(f"Decision oracles ({len(ORACLES)})")
    out.append("=" * 40)
    for name, definition in ORACLES.items():
        keys = ", ".join(definition.required) + (
            "; optional " + ", ".join(definition.optional) if definition.optional else ""
        )
        out.append(f"  {name:<18} {definition.summary}")
        out.append(f"  {'':<18} keys: {keys}")
    out.append("")
    out.append(f"Metric primitives ({len(METRICS)})")
    out.append("=" * 40)
    for name, definition in METRICS.items():
        keys = ", ".join(definition.required) + (
            "; optional " + ", ".join(definition.optional) if definition.optional else ""
        )
        out.append(f"  {name:<18} {definition.summary}")
        out.append(f"  {'':<18} keys: {keys}")
    return "\n".join(out)
