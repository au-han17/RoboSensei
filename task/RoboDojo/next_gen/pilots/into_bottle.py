"""Can the robot see how much water is in the bottle? Holds the head camera over its open mouth, at the start.

    OMNI_KIT_ACCEPT_EULA=YES ~/anaconda3/envs/dojo6/bin/python -m task.RoboDojo.next_gen.pilots.into_bottle --seeds 0,3

Writes ``rollouts/look/into_bottle/seed<k>_<n>.png``: straight down from 9 and 20 cm above the mouth, and leaning by
25 degrees from 12 cm. A camera at the wrist can be brought to all three places. ``seed<k>_mug.png`` is the check that
water would be seen: half of it is put into a mug and looked at from above.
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

    from task.RoboDojo.next_gen.pilots import layouts
    from task.RoboDojo.next_gen.pilots.liquid import PARTICLE
    from task.RoboDojo.next_gen.pilots.moves import rotation_of
    from task.RoboDojo.tasks.pour_liquid_into_cup_to_level import MOUTH

    out = Path(kit.args.out)

    def settle(env, steps: int) -> None:
        for _ in range(steps):
            env.sim_step(render=False)

    def play(env, index: int) -> None:
        seed = kit.EPISODES[index]
        settle(env, 250)
        env.locate(0)
        full = env.where_the_water_is(0)
        bottle, _ = env.recorders[0].pose("bottle")
        camera = next(c for c in env.camera_manager.cameras[0] if "head" in c.prim_path)
        parent = UsdGeom.Xformable(camera.prim.GetParent()).ComputeLocalToWorldTransform(Usd.TimeCode.Default())

        def picture(name, target, distance, lean) -> None:
            turn = Gf.Matrix4d().SetRotate(Gf.Rotation(Gf.Vec3d(1, 0, 0), lean))  # a camera looks along its own -z
            away = turn.TransformDir(Gf.Vec3d(0, 0, distance))
            place = turn * Gf.Matrix4d().SetTranslate(Gf.Vec3d(*np.asarray(target, dtype=float).tolist()) + away)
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
            Image.fromarray(np.ascontiguousarray(view)).save(out / f"seed{seed}_{name}.png")

        table = np.array([0.0, 0.0, layouts.TABLE_TOP])  # poses are measured from it
        for number, (distance, lean) in enumerate(VIEWS):
            picture(number, bottle + table + (0, 0, MOUTH), distance, lean)
        after = env.where_the_water_is(0)
        fluid = next(iter(env.scene_manager._fluid_objects[0].values()))
        points = np.asarray(fluid.get_particle_positions()[0], dtype=float)
        frame = np.asarray(fluid.point_instancer.ComputeLocalToWorldTransform(0), dtype=float)
        mug, quaternion = env.recorders[0].pose("mug_a")
        pitch, half = PARTICLE ** (1 / 3), len(points) // 2
        radius = layouts.MUG_RADIUS - PARTICLE ** (1 / 3)
        grid = np.arange(-radius, radius, pitch)
        rows = [(x, y) for x in grid for y in grid if np.hypot(x, y) < radius]
        local = [(x, y, 0.003 + k * pitch) for k in range(60) for x, y in rows][:half]
        world = (np.array(local) + (*layouts.MUG_AXIS, layouts.MUG_FLOOR)) @ rotation_of(quaternion).T + mug + table
        inverse = np.linalg.inv(frame)
        points[: len(world)] = world @ inverse[:3, :3] + inverse[3, :3]
        fluid.set_particle_positions(points.astype(np.float32))
        settle(env, 500)
        picture("mug", mug + table + (0, 0, 0.09), 0.12, 0.0)
        found = {"before": full, "after": after, "with_a_mug_filled": env.where_the_water_is(0)}
        print(f"[rollout] water of seed {seed}: {found}", flush=True)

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
