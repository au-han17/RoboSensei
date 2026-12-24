"""Reset many seeds of a pilot in Isaac Sim 6.1 and see whether every scene comes to rest as it was designed.

    OMNI_KIT_ACCEPT_EULA=YES ~/anaconda3/envs/dojo6/bin/python -m task.RoboDojo.next_gen.pilots.settle <pilot> --seeds 0-49
    ... <pilot> --files <folder>     # other scenes, one JSON file each

RoboDojo rejects a scene in which something moves by 4 cm or turns by 30 degrees in the 1.2 s after the reset, and
names only the environment. This one says which object it was, and lists everything that moved by more than 3 mm or
turned by more than 3 degrees. No cameras, no robot motion. Writes ``rollouts/settle/<pilot>.json``.
"""

import argparse
import json
import os
from pathlib import Path
import sys

SHIFT, TURN = 3.0, 3.0  # mm and degrees worth a line


def inside() -> None:
    import numpy as np

    from task.RoboDojo.next_gen.pilots import kit

    seeds, out, seen = kit.EPISODES, Path(kit.args.out), []  # numbers of saved scenes, or files
    files = dict(enumerate(seeds)) if seeds[0].endswith(".json") else None
    from env.scene_manager.layout_manager import LayoutManager  # only once ``kit`` has started the simulator

    check = LayoutManager.check_layout_stability

    def poses(manager) -> dict:
        found = {}
        for record in manager.object_records_by_type["Rigid"].layout_records_by_env[0]:
            values = manager.get_instance_pose(env_idx=0, inst_name=record["inst_name"])
            found[record.get("label") or record["inst_name"]] = [
                np.array([float(v) for v in value]) for value in values
            ]
        return found

    def watched(manager, env, **options):
        before, moved, step = poses(manager), {}, env.sim_step

        def look() -> None:
            for label, (position, rotation) in poses(manager).items():
                shift = 1000 * float(np.linalg.norm(position - before[label][0]))
                turn = float(np.degrees(2 * np.arccos(min(1.0, abs(float(rotation @ before[label][1]))))))
                most = moved.setdefault(label, [0.0, 0.0])
                most[:] = max(most[0], round(shift, 1)), max(most[1], round(turn, 1))

        def step_and_look(*arguments, **how):
            done = step(*arguments, **how)
            look()
            return done

        env.sim_step = step_and_look
        try:
            stable, rejected = check(manager, env, **options)
        finally:
            del env.sim_step
        moved = {label: most for label, most in moved.items() if most[0] > SHIFT or most[1] > TURN}
        seed = Path(seeds[len(seen)]).stem if files else int(seeds[len(seen)])
        seen.append({"seed": seed, "rejected": bool(rejected), "moved": moved})
        print(f"[rollout] settled seed {seed}: {'REJECTED' if rejected else 'ok'} {moved or ''}", flush=True)
        known = json.loads(out.read_text()) if out.exists() else []
        known = [entry for entry in known if entry["seed"] != seed] + [seen[-1]]
        out.write_text(json.dumps(sorted(known, key=lambda entry: entry["seed"]), indent=1))
        return stable, rejected

    def play(env, index: int) -> None:
        assert index == len(seen) - 1, "one check for each reset"

    LayoutManager.check_layout_stability = watched
    kit.run(play, list(files) if files else [int(seed) for seed in seeds], files)


def main() -> int:
    from contrib.isaacsim61.parity.run import ROOT, launch
    from task.RoboDojo.next_gen.pilots.rollout import AT_ONCE, numbers

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pilots", nargs="+")
    parser.add_argument("--seeds", default="0-49")
    parser.add_argument("--files", type=Path, help="a folder with scenes to try instead of the saved ones")
    args = parser.parse_args()
    if os.environ.get("OMNI_KIT_ACCEPT_EULA") != "YES":
        sys.exit("Isaac Sim needs OMNI_KIT_ACCEPT_EULA=YES, which accepts NVIDIA's licence.")
    seeds, bad = sorted(map(str, args.files.resolve().glob("*.json"))) if args.files else numbers(args.seeds), 0
    folder = ROOT / "rollouts/settle"
    folder.mkdir(parents=True, exist_ok=True)
    for pilot in args.pilots:
        out = folder / f"{pilot}{'_' + args.files.name if args.files else ''}.json"
        out.unlink(missing_ok=True)
        for first in range(0, len(seeds), AT_ONCE):
            some = ",".join(map(str, seeds[first : first + AT_ONCE]))
            arguments = ["--task", pilot, "--episodes", some, "--out", str(out)]
            launch(
                "6.1",
                Path(__file__),
                arguments,
                out.with_name(f"{out.stem}{first // AT_ONCE}.txt"),
                1200,
                run_id="settle",
            )
        found = json.loads(out.read_text()) if out.exists() else []
        rejected = [entry["seed"] for entry in found if entry["rejected"]]
        bad += len(rejected) + len(seeds) - len(found)
        print(f"{pilot}: {len(found)} of {len(seeds)} scenes settled, rejected: {rejected or 'none'}")
        for entry in found:
            if entry["moved"]:
                print(
                    f"  seed {entry['seed']}{' REJECTED' if entry['rejected'] else ''}: {entry['moved']}  (mm, degrees)"
                )
    return int(bad > 0)


if __name__ == "__main__":
    if "--episodes" in sys.argv:
        inside()
    else:
        sys.exit(main())
