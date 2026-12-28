"""Play the robot scripts of a pilot in Isaac Sim 6.1 and score them with KATA.

    OMNI_KIT_ACCEPT_EULA=YES ~/anaconda3/envs/dojo6/bin/python -m task.RoboDojo.next_gen.pilots.rollout align_blocks_tri_plane --seeds 0-2
    OMNI_KIT_ACCEPT_EULA=YES ~/anaconda3/envs/dojo6/bin/python -m task.RoboDojo.next_gen.pilots.rollout push_T_two_targets --blind

One simulator after another plays up to 20 of them. ``rollouts/<pilot>/<script>/seed<k>/`` gets the three camera
videos and start images, the KATA trace, the scorecard and ``result.json`` with the original final-state result,
the seed and the commit. ``--blind`` skips the cameras, which is much faster and enough to work on the motion.
A rollout that exists is skipped unless ``--redo`` is given. Kit can exit normally after an exception, so what
counts as done is the result file.
"""

import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import time

from contrib.isaacsim61.parity.run import ROOT, launch
from task.RoboDojo.next_gen.pilots.run import applies

HERE = Path(__file__).resolve().parent
AT_ONCE = 20  # the evaluation client ends after 25 episodes


def numbers(text: str) -> list[int]:
    found = []
    for part in text.split(","):
        low, _, high = part.partition("-")
        found += range(int(low), int(high or low) + 1)
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pilot")
    parser.add_argument("--acts", default="all", help="comma-separated names from acts/<pilot>.py")
    parser.add_argument("--seeds", default="0-2")
    parser.add_argument("--count", type=int, help="only the first so many of the seeds whose scene the script fits")
    parser.add_argument(
        "--episodes", help="exactly these, instead of --acts and --seeds: best_pair:0,best_pair:6,askew:6"
    )
    parser.add_argument("--out", default=str(ROOT / "rollouts"))
    parser.add_argument("--timeout", type=int, default=3600, help="seconds for each start of the simulator")
    parser.add_argument("--blind", action="store_true", help="no cameras; goes to <out>/blind")
    parser.add_argument("--redo", action="store_true")
    args = parser.parse_args()
    if os.environ.get("OMNI_KIT_ACCEPT_EULA") != "YES":
        sys.exit("Isaac Sim needs OMNI_KIT_ACCEPT_EULA=YES, which accepts NVIDIA's licence.")
    from importlib import import_module

    known = list(import_module(f"task.RoboDojo.next_gen.pilots.acts.{args.pilot}").ACTS)
    chosen = [episode.split(":") for episode in args.episodes.split(",")] if args.episodes else []
    acts = [act for act, _ in chosen] or (known if args.acts == "all" else args.acts.split(","))
    if unknown := set(acts) - set(known):
        sys.exit(f"Unknown scripts: {sorted(unknown)}; there are {known}")
    base = Path(args.out).resolve() / ("blind" if args.blind else "") / args.pilot
    episodes = []
    wanted = [(act, [int(seed)]) for act, seed in chosen] or [(act, numbers(args.seeds)) for act in acts]
    for act, seeds in wanted:
        fitting = [seed for seed in seeds if applies(args.pilot, act, seed)]
        if len(fitting) < (args.count or 1):
            print(f"{act} fits the scenes of {len(fitting)} seeds only: {fitting}")
        for seed in fitting[: args.count]:
            folder = base / act / f"seed{seed}"
            if (folder / "result.json").exists() and not args.redo:
                continue
            if folder.exists():
                shutil.rmtree(folder)
            episodes.append(f"{act}:{seed}")
    if not episodes:
        print("nothing to do")
        return 0
    base.mkdir(parents=True, exist_ok=True)
    begin = time.time()
    for first in range(0, len(episodes), AT_ONCE):
        launch(
            "6.1",
            HERE / "simulate.py",
            ["--task", args.pilot, "--episodes", ",".join(episodes[first : first + AT_ONCE]), "--out", str(base)],
            base / f"log{first // AT_ONCE or ''}.txt",
            args.timeout,
            cameras=not args.blind,
            run_id=f"rollout-{args.pilot}",
        )
    missing = 0
    for episode in episodes:
        act, seed = episode.split(":")
        path = base / act / f"seed{seed}" / "result.json"
        if not path.exists():
            missing += 1
            print(f"MISSING {act} seed {seed}")
            continue
        r = json.loads(path.read_text())
        axes = " ".join(f"{name[0].upper()}{100 * value:.0f}" for name, value in r["axes"].items())
        verdict = f"{'pass' if r['kata_success'] else 'fail'} {r['total']:5.1f} [{axes}]"
        print(
            f"{act:26s} seed {seed}: KATA {verdict}, original {r['original_score']:5.1f}, {r['actions']} actions {r['note']}"
        )
    print(
        f"{len(episodes) - missing} of {len(episodes)} episodes in {time.time() - begin:.0f} s, log in {base / 'log.txt'}"
    )
    return int(missing > 0)


if __name__ == "__main__":
    sys.exit(main())
