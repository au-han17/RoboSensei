"""Reset many seeds of a pilot in Isaac Sim 6.1 and see whether every scene comes to rest as it was designed.

    OMNI_KIT_ACCEPT_EULA=YES ~/anaconda3/envs/dojo6/bin/python -m task.RoboDojo.next_gen.pilots.settle <pilot> --seeds 0-49
    ... <pilot> --files <folder>     # other scenes, one JSON file each

RoboDojo rejects a scene in which something moves by 4 cm or turns by 30 degrees in the 1.2 s after the reset, and
names only the environment. This one says which object it was, and lists everything that moved by more than 3 mm or
turned by more than 3 degrees. No cameras, no robot motion. Ten scenes stand side by side. Writes
``rollouts/settle/<pilot>.json``.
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

    seeds, out = kit.EPISODES, Path(kit.args.out)  # numbers of saved scenes, or files
    files = dict(enumerate(seeds)) if seeds[0].endswith(".json") else None
    from env.scene_manager.layout_manager import LayoutManager  # only once ``kit`` has started the simulator

    check = LayoutManager.check_layout_stability

    def poses(manager, own: int) -> dict:
        found = {}
        for record in manager.object_records_by_type["Rigid"].layout_records_by_env[own]:
            values = manager.get_instance_pose(env_idx=own, inst_name=record["inst_name"])
            found[record.get("label") or record["inst_name"]] = [
                np.array([float(v) for v in value]) for value in values
            ]
        return found

    def watched(manager, env, **options):
        scenes = dict(env.current_env_seed_map)  # which saved scene stands in each environment
        before, moved, step = {own: poses(manager, own) for own in scenes}, {own: {} for own in scenes}, env.sim_step

        def look() -> None:
            for own in scenes:
                for label, (position, rotation) in poses(manager, own).items():
                    shift = 1000 * float(np.linalg.norm(position - before[own][label][0]))
                    turn = float(np.degrees(2 * np.arccos(min(1.0, abs(float(rotation @ before[own][label][1]))))))
                    most = moved[own].setdefault(label, [0.0, 0.0])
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
        known = json.loads(out.read_text()) if out.exists() else []
        for own, number in scenes.items():
            far = {label: most for label, most in moved[own].items() if most[0] > SHIFT or most[1] > TURN}
            seed = Path(files[number]).stem if files else int(number)
            known = [entry for entry in known if entry["seed"] != seed]
            known.append({"seed": seed, "rejected": own in rejected, "moved": far})
            print(f"[rollout] settled seed {seed}: {'REJECTED' if own in rejected else 'ok'} {far or ''}", flush=True)
        out.write_text(json.dumps(sorted(known, key=lambda entry: entry["seed"]), indent=1))
        return stable, rejected

    def play(env, index: int) -> None:
        pass

    LayoutManager.check_layout_stability = watched
    kit.run(play, list(files) if files else [int(seed) for seed in seeds], files)


def main() -> int:
    from contrib.isaacsim61.parity.run import ROOT, launch
    from task.RoboDojo.next_gen.pilots.rollout import AT_ONCE, numbers

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pilots", nargs="+")
    parser.add_argument("--seeds", default="0-49")
    parser.add_argument("--files", type=Path, help="a folder with scenes to try instead of the saved ones")
    parser.add_argument("--scenes", type=int, default=10, help="how many stand side by side in one simulator")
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
            arguments = ["--task", pilot, "--episodes", some, "--out", str(out), "--scenes", str(args.scenes)]
            launch(
                "6.1",
                Path(__file__),
                arguments,
                out.with_name(f"{out.stem}{first // AT_ONCE}.txt"),
                1200,
                run_id=f"settle-{pilot}-{os.getpid()}",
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
