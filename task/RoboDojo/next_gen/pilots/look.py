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
        env.locate(0)
        env.obs_manager.render_for_capture()
        views = env.obs_manager.get_obs(env_idx_list=[0])[0]["vision"]
        images = {name: Image.fromarray(np.ascontiguousarray(data["color"])) for name, data in views.items()}
        seed, strip = kit.EPISODES[index], Image.new("RGB", (sum(i.width for i in images.values()), 480))
        for i, name in enumerate(sorted(images)):
            images[name].save(out / f"seed{seed}_{name}.png")
            strip.paste(images[name], (i * images[name].width, 0))
        strip.save(out / f"seed{seed}.png")
        water = f", water {env.where_the_water_is(0)}" if hasattr(env, "where_the_water_is") else ""
        print(f"[rollout] looked at seed {seed}{water}", flush=True)

    kit.run(play, [int(seed) for seed in kit.EPISODES])


def main() -> int:
    from contrib.isaacsim61.parity.run import ROOT, launch

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pilots", nargs="+")
    parser.add_argument("--seeds", default="0,1")
    args = parser.parse_args()
    if os.environ.get("OMNI_KIT_ACCEPT_EULA") != "YES":
        sys.exit("Isaac Sim needs OMNI_KIT_ACCEPT_EULA=YES, which accepts NVIDIA's licence.")
    missing = 0
    for pilot in args.pilots:
        out = ROOT / "rollouts/look" / pilot
        out.mkdir(parents=True, exist_ok=True)
        for seed in args.seeds.split(","):
            (out / f"seed{seed}.png").unlink(missing_ok=True)
        arguments = ["--task", pilot, "--episodes", args.seeds, "--out", str(out)]
        launch("6.1", Path(__file__), arguments, out / "log.txt", 400, cameras=True, run_id=f"look-{pilot}")
        found = [seed for seed in args.seeds.split(",") if (out / f"seed{seed}.png").exists()]
        missing += len(args.seeds.split(",")) - len(found)
        print(f"{pilot}: start images of seeds {', '.join(found) or 'none'} in {out}", flush=True)
    return int(missing > 0)


if __name__ == "__main__":
    if "--episodes" in sys.argv:
        inside()
    else:
        sys.exit(main())
