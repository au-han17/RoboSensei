"""Do the cameras follow the simulation? Moves both arms and compares the pictures before and after.

    python contrib/isaacsim61/parity/moving_picture.py push_T align_blocks

A policy with zero actions cannot tell a live camera from a still one. For every task the arms are driven to another
pose; the share of the head camera's pixels that changed has to be clearly more than what the renderer's noise does.
Pictures go to ``rollouts/moving_picture/<task>/``. With ``--compare`` a second movement follows after
``/physics/updateToUsd`` was switched the other way, which shows what that setting does.
"""

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MOVED = 0.01  # share of the pixels that change by more than a quarter of the range


def main() -> int:
    import argparse

    sys.path.insert(0, str(HERE))
    from run import launch

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("tasks", nargs="+")
    parser.add_argument("--compare", action="store_true")
    parser.add_argument("--timeout", type=int, default=400)
    args = parser.parse_args()
    good = True
    for task in args.tasks:
        out = ROOT / "rollouts/moving_picture" / task
        out.mkdir(parents=True, exist_ok=True)
        (out / "result.json").unlink(missing_ok=True)
        arguments = ["--task", task, "--episodes", "0", "--out", str(out), "--note", "compare" * args.compare]
        launch("6.1", HERE / "moving_picture_inside.py", arguments, out / "log.txt", args.timeout, cameras=True)
        if not (out / "result.json").exists():
            print(f"{task}: no result, see {out / 'log.txt'}")
            good = False
            continue
        for row in json.loads((out / "result.json").read_text()):
            follows = row["changed"] >= MOVED
            good &= follows
            print(
                f"{task}: {'the picture follows' if follows else 'STILL PICTURE'}, {100 * row['changed']:.1f}% of the"
                f" pixels changed (noise {100 * row['noise']:.2f}%), hand moved {100 * row['hand']:.0f} cm,"
                f" updateToUsd {row['update_to_usd']}"
            )
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
