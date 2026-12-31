"""Render what the three cameras show at the start of an episode, without playing it.

    OMNI_KIT_ACCEPT_EULA=YES ~/anaconda3/envs/dojo6/bin/python -m task.RoboDojo.next_gen.pilots.look <pilot> --seeds 0,1

Writes ``rollouts/look/<pilot>/seed<k>_<camera>.png`` and ``seed<k>.png`` with the three side by side.
"""

import argparse
import os
from pathlib import Path
import sys


def inside() -> None:
    import numpy as np
    from PIL import Image

    from task.RoboDojo.next_gen.pilots import kit

    out = Path(kit.args.out)

    def play(env, index: int) -> None:
        for own, seed in env.current_env_seed_map.items():
            env.locate(own)
            env.obs_manager.render_for_capture()
            views = env.obs_manager.get_obs(env_idx_list=[own])[own]["vision"]
            images = {name: Image.fromarray(np.ascontiguousarray(data["color"])) for name, data in views.items()}
            strip = Image.new("RGB", (sum(i.width for i in images.values()), 480))
            for i, name in enumerate(sorted(images)):
                images[name].save(out / f"seed{seed}_{name}.png")
                strip.paste(images[name], (i * images[name].width, 0))
            strip.save(out / f"seed{seed}.png")
            water = f", water {env.where_the_water_is(own)}" if hasattr(env, "where_the_water_is") else ""
            print(f"[rollout] looked at seed {seed}{water}", flush=True)

    kit.run(play, [int(seed) for seed in kit.EPISODES])


def main() -> int:
    from contrib.isaacsim61.parity.run import ROOT, launch
    from task.RoboDojo.next_gen.pilots.rollout import numbers

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pilots", nargs="+")
    parser.add_argument("--seeds", default="0,1")
    parser.add_argument("--scenes", type=int, default=5, help="how many stand side by side in one simulator")
    args = parser.parse_args()
    if os.environ.get("OMNI_KIT_ACCEPT_EULA") != "YES":
        sys.exit("Isaac Sim needs OMNI_KIT_ACCEPT_EULA=YES, which accepts NVIDIA's licence.")
    missing, seeds = 0, [str(seed) for seed in numbers(args.seeds)]
    for pilot in args.pilots:
        out = ROOT / "rollouts/look" / pilot
        out.mkdir(parents=True, exist_ok=True)
        for seed in seeds:
            (out / f"seed{seed}.png").unlink(missing_ok=True)
        arguments = ["--task", pilot, "--episodes", ",".join(seeds), "--out", str(out)]
        arguments += ["--scenes", str(min(args.scenes, len(seeds)))]
        run_id = f"look-{pilot}-{os.getpid()}"
        launch("6.1", Path(__file__), arguments, out / "log.txt", 900, cameras=True, run_id=run_id)
        found = [seed for seed in seeds if (out / f"seed{seed}.png").exists()]
        missing += len(seeds) - len(found)
        print(f"{pilot}: start images of seeds {', '.join(found) or 'none'} in {out}", flush=True)
    return int(missing > 0)


if __name__ == "__main__":
    if "--episodes" in sys.argv:
        inside()
    else:
        sys.exit(main())
