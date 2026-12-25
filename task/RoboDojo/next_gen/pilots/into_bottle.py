"""Can the robot see how much water is in the bottle? Holds the head camera over its open mouth, at the start.

    OMNI_KIT_ACCEPT_EULA=YES ~/anaconda3/envs/dojo6/bin/python -m task.RoboDojo.next_gen.pilots.into_bottle --seeds 0,3

Writes ``rollouts/look/into_bottle/seed<k>_<n>.png``: straight down from 9 and 20 cm above the mouth, and leaning by
25 degrees from 12 cm. A camera at the wrist can be brought to all three places.
"""

import argparse
import os
from pathlib import Path
import sys

VIEWS = ((0.09, 0.0), (0.20, 0.0), (0.12, 25.0))  # distance from the mouth (m), lean (degrees)
PILOT = "pour_liquid_into_cup_to_level"


def inside() -> None:
    from task.RoboDojo.next_gen.pilots import kit  # first: it starts the simulator, which brings its own pxr

    # isort: split
    import numpy as np
    from PIL import Image
    from pxr import Gf, Usd, UsdGeom

    from task.RoboDojo.tasks.pour_liquid_into_cup_to_level import MOUTH

    out = Path(kit.args.out)

    def play(env, index: int) -> None:
        manager = env.scene_manager
        bottle, _ = env.recorders[0].pose("bottle")
        origin = np.asarray(manager.env_origins[0].cpu()) if hasattr(manager, "env_origins") else np.zeros(3)
        mouth = np.asarray(bottle, dtype=float) + (0, 0, MOUTH)
        env.obs_manager.render_for_capture()
        names = [name for name in env.obs_manager.get_obs(env_idx_list=[0])[0]["vision"]]
        camera = next(c for c in env.camera_manager.cameras[0] if "head" in c.prim_path)
        print(f"[rollout] cameras {names}, bottle's mouth at {mouth.round(3)}, origin {origin.round(3)}", flush=True)
        prim = camera.prim
        parent = UsdGeom.Xformable(prim.GetParent()).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
        for number, (distance, lean) in enumerate(VIEWS):
            turn = Gf.Matrix4d().SetRotate(Gf.Rotation(Gf.Vec3d(1, 0, 0), lean))  # a camera looks along its own -z
            away = turn.TransformDir(Gf.Vec3d(0, 0, distance))
            place = turn * Gf.Matrix4d().SetTranslate(Gf.Vec3d(*mouth.tolist()) + away)
            local = (place * parent.GetInverse()).RemoveScaleShear()
            quaternion = local.ExtractRotationQuat()
            camera.set_local_pose(
                np.array(local.ExtractTranslation()),
                np.array([quaternion.GetReal(), *quaternion.GetImaginary()]),
                "usd",
            )
            for _ in range(12):
                env.render()
            env.obs_manager.render_for_capture()
            view = env.obs_manager.get_obs(env_idx_list=[0])[0]["vision"]["cam_head"]["color"]
            Image.fromarray(np.ascontiguousarray(view)).save(out / f"seed{kit.EPISODES[index]}_{number}.png")
        print(
            f"[rollout] looked into the bottle of seed {kit.EPISODES[index]}: {env.where_the_water_is(0)}", flush=True
        )

    kit.run(play, [int(seed) for seed in kit.EPISODES])


def main() -> int:
    from contrib.isaacsim61.parity.run import ROOT, launch

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seeds", default="0,3")
    args = parser.parse_args()
    out = ROOT / "rollouts/look/into_bottle"
    out.mkdir(parents=True, exist_ok=True)
    arguments = ["--task", PILOT, "--episodes", args.seeds, "--out", str(out)]
    launch("6.1", Path(__file__), arguments, out / "log.txt", 600, cameras=True, run_id="look-into-bottle")
    found = sorted(path.name for path in out.glob("*.png"))
    print(f"{len(found)} pictures in {out}: {', '.join(found)}")
    return int(not found)


if __name__ == "__main__":
    if "--episodes" in sys.argv:
        inside()
    elif os.environ.get("OMNI_KIT_ACCEPT_EULA") != "YES":
        sys.exit("Isaac Sim needs OMNI_KIT_ACCEPT_EULA=YES, which accepts NVIDIA's licence.")
    else:
        sys.exit(main())
