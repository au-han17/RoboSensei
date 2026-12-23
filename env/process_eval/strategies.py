"""Scripted strategies: what a good execution looks like, and specific ways to get a task wrong.

Compiling a spec shows that it is well formed, not that it measures the right thing. Two
further properties need an episode to check them:

* **attainable**: a correct execution reaches (nearly) full marks, so no metric asks for
  something the task does not allow;
* **discriminating**: a named mistake costs points on the axis that is supposed to see it,
  including mistakes that leave the terminal state untouched.

Each file ``task/RoboDojo/next_gen/strategies/<spec id>.py`` therefore scripts a few complete
episodes with :class:`~env.process_eval.synthetic.Scenario` and states what the evaluator must
say about each one::

    CASES = [
        Case("expert", expert, "loads the toaster first, pours while it runs", success=True, low=99),
        Case("pour_first", pour_first, "pours before loading", success=True, high=90, axes={"plan": (0, 0.6)}),
        Case("pull_early", pull_early, "takes the bread out too soon", success=False, breaks=("no_early_pull",)),
    ]

The first case is the reference execution. Every other case has to score below it, except a
case marked ``equal=True``: a different execution that is just as good (another optimal order,
the mirrored choice) and therefore has to reach the same floor as the reference. The episodes
are kinematic scripts, not simulations: they prove what the evaluator computes from a given
process, not that a robot can produce that process.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
import importlib.util
from pathlib import Path
from statistics import median

from env.process_eval.compiler import CompiledSpec
from env.process_eval.errors import SpecError, TraceError
from env.process_eval.inventory import REPO_ROOT
from env.process_eval.scorecard import SCOPE_ORDER, Scorecard
from env.process_eval.spec import AXES
from env.process_eval.trace import Trace

STRATEGY_ROOT = REPO_ROOT / "task" / "RoboDojo" / "next_gen" / "strategies"
REFERENCE_FLOOR = 99.0  # the reference execution of a spec scores at least this
MARGIN = 0.5  # every other case scores at least this far below the reference


@dataclass(frozen=True)
class Case:
    """One scripted episode and what the evaluator is expected to say about it."""

    name: str
    build: Callable[[CompiledSpec], Trace]
    doc: str
    success: bool
    low: float = 0.0
    high: float = 100.0
    breaks: tuple[str, ...] = ()  # the process rules this episode breaks (exactly these)
    axes: Mapping[str, tuple[float, float]] = field(default_factory=dict)  # expected range per axis
    equal: bool = False  # as good as the reference in a different way: full marks, not a mistake


@dataclass
class CaseResult:
    spec: str
    case: Case
    card: Scorecard | None
    problems: list[str]

    @property
    def ok(self) -> bool:
        return not self.problems


def strategy_path(spec_id: str) -> Path:
    return STRATEGY_ROOT / f"{spec_id}.py"


def load_cases(spec_id: str) -> list[Case]:
    """The cases scripted for a spec (``[]`` when it has no strategy file)."""
    path = strategy_path(spec_id)
    if not path.is_file():
        return []
    module_spec = importlib.util.spec_from_file_location(f"next_gen_strategy_{spec_id}", path)
    if module_spec is None or module_spec.loader is None:
        raise SpecError("cannot import the strategy file", where=str(path))
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    cases = getattr(module, "CASES", None)
    if not isinstance(cases, list) or not cases or not all(isinstance(case, Case) for case in cases):
        raise SpecError("a strategy file defines CASES, a non-empty list of Case", where=str(path))
    names = [case.name for case in cases]
    if len(set(names)) != len(names):
        raise SpecError("case names must be unique", where=str(path))
    for case in cases:
        unknown = sorted(set(case.axes) - set(AXES))
        if unknown:
            raise SpecError(f"case {case.name!r} names unknown axes {unknown}", where=str(path))
    return cases


def run_cases(compiled: CompiledSpec, cases: Sequence[Case]) -> list[CaseResult]:
    """Build and score every case, and compare each scorecard with what the case expects."""
    results: list[CaseResult] = []
    reference: float | None = None
    rule_ids = {rule["id"] for rule in compiled.spec.rules}
    for index, case in enumerate(cases):
        problems: list[str] = []
        unknown = sorted(set(case.breaks) - rule_ids)
        if unknown:
            problems.append(f"expects to break rules the spec does not have: {unknown}")
        try:
            card = compiled.evaluate(case.build(compiled))
        except (SpecError, TraceError, KeyError, ValueError, IndexError) as error:
            results.append(CaseResult(compiled.id, case, None, [*problems, f"could not be scored: {error!r}"]))
            continue
        low = max(case.low, REFERENCE_FLOOR) if index == 0 or case.equal else case.low
        if not low - 1e-6 <= card.total <= case.high + 1e-6:
            problems.append(f"SCOPE {card.total:.1f} is outside the expected range [{low:g}, {case.high:g}]")
        if card.success != case.success:
            problems.append(f"success is {card.success}, expected {case.success}")
        broken = sorted(rule.id for rule in card.rules if rule.broken)
        if broken != sorted(case.breaks):
            problems.append(f"rules broken {broken}, expected {sorted(case.breaks)}")
        for axis, (lower, upper) in case.axes.items():
            if not lower - 1e-6 <= card.axes[axis] <= upper + 1e-6:
                problems.append(f"{axis} is {card.axes[axis]:.2f}, expected within [{lower:g}, {upper:g}]")
        if index == 0:
            reference = card.total
            if not case.success:
                problems.append("the first case is the reference execution and has to succeed")
        elif case.equal:
            if not case.success:
                problems.append("a case marked equal is as good as the reference and has to succeed")
        elif reference is not None and card.total > reference - MARGIN:
            problems.append(f"scores {card.total:.1f}, not clearly below the reference execution ({reference:.1f})")
        results.append(CaseResult(compiled.id, case, card, problems))
    return results


def run_all(compiled_specs: Sequence[CompiledSpec]) -> tuple[dict[str, list[CaseResult]], list[str]]:
    """Run the strategy file of every given spec. Returns results per spec and the specs without a file."""
    results: dict[str, list[CaseResult]] = {}
    missing: list[str] = []
    for compiled in compiled_specs:
        try:
            cases = load_cases(compiled.id)
        except Exception as error:  # noqa: BLE001 - a strategy file is arbitrary code; report, do not crash the sweep
            placeholder = Case("(file)", lambda _compiled: None, "", success=False)  # type: ignore[arg-type,return-value]
            results[compiled.id] = [
                CaseResult(compiled.id, placeholder, None, [f"strategy file failed to load: {error!r}"])
            ]
            continue
        if not cases:
            missing.append(compiled.id)
            continue
        results[compiled.id] = run_cases(compiled, cases)
    return results, missing


def problems(results: Mapping[str, Sequence[CaseResult]]) -> list[str]:
    return [
        f"{spec_id} / {result.case.name}: {problem}"
        for spec_id, spec_results in results.items()
        for result in spec_results
        for problem in result.problems
    ]


def _row(result: CaseResult) -> str:
    card = result.card
    if card is None:
        return f"| `{result.case.name}` | {result.case.doc} | - | - | - | - | - | - | - | not scored |"
    profile = " | ".join(f"{card.axes[axis]:.2f}" for axis in SCOPE_ORDER)
    broken = ", ".join(f"`{rule.id}`" for rule in card.rules if rule.broken) or "-"
    verdict = "yes" if card.success else "no"
    return f"| `{result.case.name}` | {result.case.doc} | {verdict} | {card.total:.1f} | {profile} | {broken} |"


def _summary(results: Mapping[str, Sequence[CaseResult]]) -> list[str]:
    """Counts over all episodes, and the mistakes that cost least: where the specs are most lenient."""
    scored = [(spec_id, spec_results) for spec_id, spec_results in results.items() if spec_results]
    references = [spec_results[0] for _, spec_results in scored]
    others = [(spec_id, result, spec_results[0]) for spec_id, spec_results in scored for result in spec_results[1:]]
    equal = [entry for entry in others if entry[1].case.equal]
    flawed = [entry for entry in others if not entry[1].case.equal and entry[1].card is not None]
    reached = sorted((entry for entry in flawed if entry[1].card.success), key=lambda entry: -entry[1].card.total)
    failed = [entry for entry in flawed if not entry[1].card.success]
    lines = [
        f"{len(scored)} tasks, {sum(len(spec_results) for _, spec_results in scored)} scripted episodes:",
        "",
        f"- {len(references)} reference executions, the first row of each table;",
        f"- {len(equal)} executions that differ from the reference and are just as good;",
        f"- {len(reached)} flawed executions that still succeed;",
        f"- {len(failed)} executions that fail.",
        "",
    ]
    if reached:
        totals = sorted(entry[1].card.total for entry in reached)
        worst: dict[str, int] = {}
        for _, result, reference in reached:
            if reference.card is None:
                continue
            drop = {axis: reference.card.axes[axis] - result.card.axes[axis] for axis in SCOPE_ORDER}
            axis = max(drop, key=drop.get)
            worst[axis] = worst.get(axis, 0) + 1
        by_axis = ", ".join(f"{axis} {worst[axis]}" for axis in SCOPE_ORDER if axis in worst)
        lines += [
            "A flawed execution that succeeds passes the same final check as the reference: a pass or fail on the "
            f"final state cannot tell the two apart. Here these executions score between {totals[0]:.1f} and "
            f"{totals[-1]:.1f}, with a median of {median(totals):.1f}. Counted by the axis on which each loses "
            f"most against its reference: {by_axis}.",
            "",
            "The ten that lose least show where the draft specifications are most lenient:",
            "",
            "| Task | Strategy | What the policy does | SCOPE |",
            "| :-- | :-- | :-- | --: |",
        ]
        lines += [
            f"| `{spec_id}` | `{result.case.name}` | {result.case.doc} | {result.card.total:.1f} |"
            for spec_id, result, _ in reached[:10]
        ]
        lines.append("")
    return lines


def render_markdown(results: Mapping[str, Sequence[CaseResult]], titles: Mapping[str, str] | None = None) -> str:
    """The results document: what the episodes are, a summary, then one table per spec."""
    lines: list[str] = [
        "# Scripted strategy results",
        "",
        "Generated by `python -m env.process_eval strategies --out <file>` from the files under "
        "`task/RoboDojo/next_gen/strategies/`. Do not edit by hand: change a strategy and regenerate.",
        "",
        "Each episode is a short kinematic script that moves objects and hands in the trace directly. No physics "
        "is involved and nothing was run in Isaac Sim: the tables show what the evaluator computes from a given "
        "process, not that a robot can produce that process. S, C, O, P and E are the five axes (staging, care, "
        "outcome, plan, economy), each between 0 and 1; SCOPE is their weighted total, 0 to 100.",
        "",
        "## Summary",
        "",
        *_summary(results),
        "## Results by task",
        "",
    ]
    for spec_id, spec_results in results.items():
        title = (titles or {}).get(spec_id)
        lines.append(f"### {spec_id}")
        lines.append("")
        if title:
            lines.append(title)
            lines.append("")
        lines.append("| Strategy | What the policy does | Success | SCOPE | S | C | O | P | E | Rules broken |")
        lines.append("| :-- | :-- | :-: | --: | --: | --: | --: | --: | --: | :-- |")
        lines.extend(_row(result) for result in spec_results)
        lines.append("")
    return "\n".join(lines)


def render_text(results: Mapping[str, Sequence[CaseResult]]) -> str:
    lines: list[str] = []
    for spec_id, spec_results in results.items():
        lines.append(spec_id)
        for result in spec_results:
            card = result.card
            if card is None:
                lines.append(f"  {result.case.name:<26} not scored")
            else:
                profile = " ".join(f"{axis[0].upper()}={card.axes[axis]:.2f}" for axis in SCOPE_ORDER)
                broken = [rule.id for rule in card.rules if rule.broken]
                verdict = "success" if card.success else "failure"
                lines.append(
                    f"  {result.case.name:<26} {card.total:6.1f}  {verdict}  [{profile}]"
                    + (f"  broke {broken}" if broken else "")
                )
            lines.extend(f"      PROBLEM: {problem}" for problem in result.problems)
    return "\n".join(lines)
