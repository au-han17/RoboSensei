"""Score the scripted executions of the pilot tasks and check what the evaluator says about them.

    python -m task.RoboDojo.next_gen.pilots.run                 # all pilots, a table per pilot
    python -m task.RoboDojo.next_gen.pilots.run --json out.json  # also write every number that the drawings use

Exit status 1 when an execution does not score as its case expects.
"""

from __future__ import annotations

import argparse
import importlib
import json
import math
from pathlib import Path
import sys

import numpy as np

from kata.compiler import compile_spec, load_inventory
from kata.scorecard import AXIS_LETTER, SCOPE_ORDER
from kata.spec import load_spec
from kata.strategies import run_cases
from kata.synthetic import idle_trace
from kata.trace import Trace
from task.RoboDojo.next_gen.pilots import scenes

HERE = Path(__file__).resolve().parent
CURVE_POINTS = 120
FRAME_EVERY = 5  # steps between the scene snapshots kept for the drawings
PATH_POINTS = 16


def compile_pilot(pilot_id: str):
    return compile_spec(load_spec(HERE / "specs" / f"{pilot_id}.yml"), inventory=load_inventory())


def cases_of(pilot_id: str):
    return importlib.import_module(f"task.RoboDojo.next_gen.pilots.strategies.{pilot_id}").CASES


def applies(pilot_id: str, case_name: str, seed: int) -> bool:
    """Whether an execution makes sense in the scene of ``seed`` (see ``common.only_where``)."""
    case = next((case for case in cases_of(pilot_id) if case.name == case_name), None)
    there = getattr(case.build, "applies", None) if case else None
    return there is None or there(seed)


def _curve(values: np.ndarray, dt: float) -> dict:
    index = np.unique(np.linspace(0, len(values) - 1, min(CURVE_POINTS, len(values))).round().astype(int))
    return {"t": [round(float(i * dt), 2) for i in index], "score": [round(100.0 * float(values[i]), 1) for i in index]}


def _paths(trace) -> dict:
    """Where every object went over the episode, as a short polyline in the table plane."""
    paths = {}
    for name, positions in trace.pos.items():
        if name.endswith("_ee"):
            continue
        xy = np.asarray(positions)[:, :2]
        travelled = float(np.sum(np.linalg.norm(np.diff(xy, axis=0), axis=1)))
        if travelled < 0.015:
            continue
        index = np.unique(np.linspace(0, len(xy) - 1, PATH_POINTS).round().astype(int))
        paths[name] = [[round(float(xy[i, 0]), 4), round(float(xy[i, 1]), 4)] for i in index]
    return paths


def _frames(trace, run, events: dict) -> list[dict]:
    """The scene at the start, at every event and at the end: what the step-by-step drawings show."""
    last = trace.steps - 1
    marks = {f"t={step * run.dt:.2f}": step for step in range(0, last, FRAME_EVERY)}
    marks.update({"start": 0, **{key: step for key, step in events.items() if step is not None}, "end": last})
    frames = []
    for key, step in sorted(marks.items(), key=lambda item: (item[1], item[0])):
        state = {}
        for name, positions in trace.pos.items():
            w, x, y, z = (float(v) for v in trace.quat[name][step])
            yaw = math.degrees(math.atan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z)))
            state[name] = [*(round(float(v), 4) for v in positions[step]), round(yaw, 1)]
        frames.append(
            {
                "key": key,
                "t": round(step * run.dt, 2),
                "state": state,
                "held": sorted(name for name, held in trace.held.items() if int(held[step]) > 0),
                "channels": {name: round(float(values[step]), 4) for name, values in trace.channels.items()},
                "scope": round(100.0 * float(run.score[step]), 1),
                "axes": {axis: round(float(run.axis_series[axis][step]), 3) for axis in SCOPE_ORDER},
            }
        )
    return frames


def score_pilot(pilot_id: str) -> dict:
    compiled = compile_pilot(pilot_id)
    cases = cases_of(pilot_id)
    checked = run_cases(compiled, cases)
    out = {"id": pilot_id, "title": compiled.spec.title, "weights": {}, "cases": [], "problems": []}
    idle = compiled.evaluate(idle_trace(compiled))
    if idle.total > 1.0 or idle.success:
        out["problems"].append(f"a do-nothing episode scores {idle.total:.1f} (success {idle.success})")
    for case, result in zip(cases, checked, strict=True):
        out["problems"].extend(f"{case.name}: {problem}" for problem in result.problems)
        if result.card is None:
            continue
        trace = case.build(compiled)
        run = compiled.run(trace)
        card = run.scorecard
        trace = trace if isinstance(trace, Trace) else trace[-1]  # after a reset the last attempt counts
        out["weights"] = {axis: round(card.weights[axis], 3) for axis in SCOPE_ORDER}
        base = compiled.probe(trace, ["base_score"])["base_score"]
        events = compiled.event_times(trace)
        out["cases"].append(
            {
                "name": case.name,
                "doc": case.doc,
                "success": card.success,
                "scope": round(card.total, 1),
                "base_score": round(100.0 * base),
                "axes": {axis: round(card.axes[axis], 3) for axis in SCOPE_ORDER},
                "metrics": {m.axis: {"id": m.id, "value": round(m.value, 3), "doc": m.doc} for m in card.metrics},
                "decisions": card.decisions,
                "rules": [{"id": r.id, "broken": r.broken, "seconds": round(r.violated_s, 2)} for r in card.rules],
                "events": {k: (None if v is None else round(v * run.dt, 2)) for k, v in events.items()},
                "seconds": round(card.seconds, 1),
                "curve": _curve(run.score, run.dt),
                "frames": _frames(trace, run, events),
                "paths": _paths(trace),
            }
        )
    return out


def render(result: dict) -> str:
    lines = [f"{result['id']}: {result['title']}"]
    header = f"  {'execution':28s} {'base':>5s} {'new':>5s} {'SCOPE':>6s}  " + "  ".join(
        f"{AXIS_LETTER[a]:>5s}" for a in SCOPE_ORDER
    )
    lines += [header, "  " + "-" * (len(header) - 2)]
    for case in result["cases"]:
        axes = "  ".join(f"{case['axes'][a]:5.2f}" for a in SCOPE_ORDER)
        verdict = "pass" if case["success"] else "fail"
        lines.append(f"  {case['name']:28s} {case['base_score']:5d} {verdict:>5s} {case['scope']:6.1f}  {axes}")
    lines += [f"  PROBLEM {problem}" for problem in result["problems"]]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pilots", nargs="*", help="pilot ids (default: all)")
    parser.add_argument("--json", type=Path, help="write the results here")
    parser.add_argument("--detail", action="store_true", help="print decisions and measurements per execution")
    args = parser.parse_args(argv)
    ids = args.pilots or list(scenes.PILOTS)
    results = [score_pilot(pilot_id) for pilot_id in ids]
    for result in results:
        sys.stdout.write(render(result) + "\n\n")
        if args.detail:
            for case in result["cases"]:
                sys.stdout.write(f"  {case['name']}\n")
                for axis, metric in case["metrics"].items():
                    sys.stdout.write(f"    {axis:8s} {metric['id']:28s} {metric['value']:.3f}\n")
                for decision in case["decisions"]:
                    sys.stdout.write(f"    decision {json.dumps(decision, default=str)[:400]}\n")
                sys.stdout.write(f"    events {case['events']}\n")
    if args.json:
        args.json.write_text(json.dumps({"pilots": results}, indent=1, default=str) + "\n", encoding="utf-8")
    problems = sum(len(result["problems"]) for result in results)
    sys.stdout.write(
        f"{'OK' if not problems else 'FAILED'}: {len(results)} pilot(s), {sum(len(r['cases']) for r in results)} execution(s), {problems} problem(s)\n"
    )
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
