"""Score a pilot's scripted executions on many seeds.

    python -m task.RoboDojo.next_gen.pilots.seeds align_blocks_tri_plane --seeds 100

A reference or a lure that behaves as described on one drawing may not do so on another. This runs every
execution of a pilot on every seed and prints the range of its score.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import os
import sys

from kata.scorecard import Scorecard
from kata.strategies import Case
from task.RoboDojo.next_gen.pilots import layouts, run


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


def score(task: tuple[str, int]) -> list[tuple[str, int, float, list[str]]]:
    pilot, seed = task
    compiled = run.compile_pilot(pilot)
    rows = []
    for case in run.cases_of(pilot):
        card = compiled.run(case.build(compiled, seed=seed)).scorecard
        rows.append((case.name, seed, card.total, problems_of(case, card)))
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pilots", nargs="*", default=sorted(layouts.PILOTS))
    parser.add_argument("--seeds", type=int, default=100)
    args = parser.parse_args()
    failures = 0
    for pilot in args.pilots:
        with ProcessPoolExecutor(min(16, os.cpu_count() or 1)) as pool:
            rows = [row for part in pool.map(score, [(pilot, s) for s in range(args.seeds)]) for row in part]
        print(f"{pilot}: {args.seeds} seeds")
        for name in dict.fromkeys(row[0] for row in rows):
            mine = [row for row in rows if row[0] == name]
            wrong = [row for row in mine if row[3]]
            failures += len(wrong)
            totals = [row[2] for row in mine]
            print(f"  {'FAIL' if wrong else 'ok  '} {name:28s} {min(totals):6.1f} to {max(totals):6.1f}")
            for _, seed, _, found in wrong[:3]:
                print(f"         seed {seed}: {'; '.join(found)}")
    return int(failures > 0)


if __name__ == "__main__":
    sys.exit(main())
