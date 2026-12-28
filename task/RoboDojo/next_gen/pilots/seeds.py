"""Score a pilot's scripted executions on many seeds.

    python -m task.RoboDojo.next_gen.pilots.seeds align_blocks_tri_plane --seeds 100
    python -m task.RoboDojo.next_gen.pilots.seeds align_blocks_tri_plane --table   # as in the design documents

A reference or a lure that behaves as described on one drawing may not do so on another. This runs every
execution of a pilot on every seed and prints the range of its score, and what each measurement adds to it (the
mean over the seeds).
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import os
import sys

import numpy as np

from kata.scorecard import Scorecard
from kata.strategies import Case
from task.RoboDojo.next_gen.pilots import layouts, run

AXES = ("staging", "care", "outcome", "plan", "economy")


def problems_of(case: Case, card: Scorecard) -> list[str]:
    found = []
    if card.success != case.success:
        found.append(f"success is {card.success}")
    if not case.low - 0.05 <= card.total <= case.high + 0.05:
        found.append(f"scores {card.total:.1f}, expected {case.low:g} to {case.high:g}")
    for axis, (low, high) in case.axes.items():
        if not low - 1e-3 <= card.axes[axis] <= high + 1e-3:
            found.append(f"{axis} is {card.axes[axis]:.2f}, expected {low:g} to {high:g}")
    return found


def tidy(value: float, places: int) -> str:
    return f"{value:.{places}f}".removesuffix(".0")


def table(pilot: str, rows: list) -> list[str]:
    """What every execution gets, for ``design.md``: points of each measurement (mean) and the score (range)."""
    lines = [
        "| Execution | Pass | S | C | O | P | E | Score |",
        "| :-- | :-- | --: | --: | --: | --: | --: | --: |",
    ]
    for case in run.cases_of(pilot):
        mine = [row for row in rows if row[0] == case.name]
        if not mine:
            continue
        places = 0 if case.success else 1  # 39.7 is a failure and must not read as 40
        ends = [tidy(end([row[2] for row in mine]), places) for end in (min, max)]
        spread = " to ".join(dict.fromkeys(ends))
        points = " | ".join(tidy(np.mean([row[4][axis] for row in mine]), 1) for axis in AXES)
        doc = case.doc[0].lower() + case.doc[1:]
        lines.append(f"| {doc} (`{case.name}`) | {'yes' if case.success else 'no'} | {points} | {spread} |")
    return lines


def score(task: tuple[str, int]) -> list[tuple[str, int, float, list[str], dict[str, float]]]:
    pilot, seed = task
    compiled = run.compile_pilot(pilot)
    rows = []
    for case in run.cases_of(pilot):
        if not run.applies(pilot, case.name, seed):
            continue
        card = compiled.run(case.build(compiled, seed=seed)).scorecard
        points = {axis: 100 * card.weights[axis] * card.axes[axis] for axis in AXES}
        rows.append((case.name, seed, card.total, problems_of(case, card), points))
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pilots", nargs="*", default=sorted(layouts.PILOTS))
    parser.add_argument("--seeds", type=int, default=100)
    parser.add_argument("--table", action="store_true", help="print a Markdown table instead of the checks")
    args = parser.parse_args()
    failures = 0
    for pilot in args.pilots:
        with ProcessPoolExecutor(min(16, os.cpu_count() or 1)) as pool:
            rows = [row for part in pool.map(score, [(pilot, s) for s in range(args.seeds)]) for row in part]
        if args.table:
            failures += sum(bool(row[3]) for row in rows)
            print("\n".join([f"<!-- {pilot}, seeds 0 to {args.seeds - 1} -->", *table(pilot, rows), ""]))
            continue
        print(f"{pilot}: {args.seeds} seeds")
        for name in dict.fromkeys(row[0] for row in rows):
            mine = [row for row in rows if row[0] == name]
            wrong = [row for row in mine if row[3]]
            failures += len(wrong)
            totals = [row[2] for row in mine]
            parts = " ".join(f"{axis[0].upper()} {np.mean([row[4][axis] for row in mine]):4.1f}" for axis in AXES)
            spread = f"{min(totals):6.1f} to {max(totals):6.1f}"
            print(f"  {'FAIL' if wrong else 'ok  '} {name:30s} {spread}  = {parts}  ({len(mine)})")
            for _, seed, _, found, _ in wrong[:3]:
                print(f"         seed {seed}: {'; '.join(found)}")
    return int(failures > 0)


if __name__ == "__main__":
    sys.exit(main())
