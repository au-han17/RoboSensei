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
from task.RoboDojo.next_gen.pilots.moves import SIDES, Hands, Paper, Unreachable
from task.RoboDojo.next_gen.pilots.rollout import numbers
from task.RoboDojo.next_gen.pilots.run import applies


def reference(pilot: str) -> str:
    """Name of the script that does the task as the design means it."""
    return import_module(f"task.RoboDojo.next_gen.pilots.acts.{pilot}").REFERENCE


def acts_of(pilot: str) -> dict:
    return import_module(f"task.RoboDojo.next_gen.pilots.acts.{pilot}").ACTS


def attempt(job) -> tuple[str, int, int, str, dict]:
    pilot, name, seed = job
    scene = layouts.sample(pilot, seed)
    hands, problem = Hands(Paper(scene)), ""
    try:
        acts_of(pilot)[name](hands, scene)
    except Unreachable as error:
        problem = str(error)
    else:
        problem = ", ".join(f"the {side} arm does not come home" for side in SIDES if not hands.at_home(side))
    return name, seed, hands.steps, problem, hands.world.hits


def attempts(job) -> list[tuple]:
    """All scripts that apply to one scene, in one process, so that the scene is drawn once."""
    pilot, names, seed = job
    return [attempt((pilot, name, seed)) for name in names if applies(pilot, name, seed)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pilot")
    parser.add_argument("--acts", default="")
    parser.add_argument("--seeds", default="100", help="how many, or which ones: 0-9,17")
    parser.add_argument("--jobs", type=int, default=12)
    args = parser.parse_args()
    names = args.acts.split(",") if args.acts else list(acts_of(args.pilot))
    seeds = range(int(args.seeds)) if args.seeds.isdigit() else numbers(args.seeds)
    results = []
    with ProcessPoolExecutor(args.jobs) as pool:
        for found in pool.map(attempts, [(args.pilot, names, seed) for seed in seeds]):
            results += found
            for name, seed, _, problem, _ in found:
                if problem:
                    print(f"{name} seed {seed}: {problem}", flush=True)
    for name in names:
        mine = [r for r in results if r[0] == name]
        steps, failed = [r[2] for r in mine if not r[3]], [r for r in mine if r[3]]
        print(f"{name}: {len(steps)} of {len(mine)} seeds reachable", end="")
        print(f", {np.median(steps):.0f} steps (at most {max(steps)})" if steps else "")
        touched = {}
        for _, seed, _, _, hits in mine:
            for (side, thing), (depth, when) in hits.items():
                touched.setdefault((side, thing), []).append((depth, seed, when))
        for (side, thing), cases in sorted(touched.items(), key=lambda pair: -len(pair[1])):
            depth, seed, when = max(cases)
            print(
                f"  {len(cases):3d} x {side} runs into {thing}, "
                f"at most {1000 * depth:.0f} mm (seed {seed}, command {when})"
            )
        for reason, count in Counter(r[3][:60] for r in failed).most_common(5):
            print(f"  {count:3d} x {reason}   seeds {[r[1] for r in failed if r[3][:60] == reason][:12]}")


if __name__ == "__main__":
    main()
