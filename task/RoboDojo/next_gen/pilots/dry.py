"""Run the robot scripts of the pilots on paper: can every pose be reached, and within the step limit?

    OMP_NUM_THREADS=1 python -m task.RoboDojo.next_gen.pilots.dry align_blocks_tri_plane --seeds 100

Seeds are spread over processes. Nothing here says that a grasp holds or a push works; that needs the simulator.
"""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from importlib import import_module

import numpy as np

from task.RoboDojo.next_gen.pilots import layouts
from task.RoboDojo.next_gen.pilots.moves import Hands, Paper, Unreachable


def acts_of(pilot: str) -> dict:
    return import_module(f"task.RoboDojo.next_gen.pilots.acts.{pilot}").ACTS


def attempt(job) -> tuple[str, int, int, str]:
    pilot, name, seed = job
    scene = layouts.sample(pilot, seed)
    hands = Hands(Paper(scene))
    try:
        acts_of(pilot)[name](hands, scene)
    except Unreachable as problem:
        return name, seed, hands.steps, str(problem)
    return name, seed, hands.steps, ""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pilot")
    parser.add_argument("--acts", default="")
    parser.add_argument("--seeds", type=int, default=100)
    parser.add_argument("--jobs", type=int, default=12)
    args = parser.parse_args()
    names = args.acts.split(",") if args.acts else list(acts_of(args.pilot))
    jobs = [(args.pilot, name, seed) for name in names for seed in range(args.seeds)]
    with ProcessPoolExecutor(args.jobs) as pool:
        results = list(pool.map(attempt, jobs, chunksize=2))
    for name in names:
        mine = [r for r in results if r[0] == name]
        steps, failed = [r[2] for r in mine if not r[3]], [r for r in mine if r[3]]
        print(f"{name}: {len(steps)} of {len(mine)} seeds reachable", end="")
        print(f", {np.median(steps):.0f} steps (at most {max(steps)})" if steps else "")
        for reason, count in Counter(r[3][:60] for r in failed).most_common(5):
            print(f"  {count:3d} x {reason}   e.g. seed {next(r[1] for r in failed if r[3][:60] == reason)}")


if __name__ == "__main__":
    main()
