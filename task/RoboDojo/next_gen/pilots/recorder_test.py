"""Test the KATA recorder on RoboDojo's own ``push_T``, where the answer is known.

    OMNI_KIT_ACCEPT_EULA=YES ~/anaconda3/envs/dojo6/bin/python -m task.RoboDojo.next_gen.pilots.recorder_test

The task, its saved scenes and its verdict are unchanged; KATA records beside them. A robot script slides the block
onto the pad, stops 2 cm short of it, or lifts it on the way, and one scene is played three times. The test passes if

* KATA and RoboDojo give the same verdict in every episode,
* the trace holds the poses that the simulator reports itself, within 0.1 mm and 0.1 degrees, and
* the repeated episode scores the same within half a point; the spread is printed.

Results go to ``rollouts/recorder_test/``.
"""

import json
import math
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
EPISODES = ["right:0", "right:0", "right:0", "right:1", "short:0", "short:1", "lifted:0"]
EXPECTED = {"right": True, "short": False, "lifted": False}
SCORE_SPREAD = 0.5


def inside() -> None:
    import numpy as np

    from env.environment.process_task import ProcessTask
    from task.RoboDojo.next_gen.pilots import kit, layouts
    from task.RoboDojo.next_gen.pilots.acts.push_T_two_targets import holds, slide
    from task.RoboDojo.next_gen.pilots.moves import Hands, Unreachable, about_z, rotation_of, yaw_of
    from task.RoboDojo.next_gen.pilots.world import Over, Simulator, conditions
    from task.RoboDojo.tasks import push_T as module

    class Measured(ProcessTask, module.push_T):
        process_spec = HERE / "specs_base/push_T.yml"
        process_origin = (0.0, 0.0)

        def object_rests(self, env_idx):
            return layouts.rests(self.scene_manager.layout_manager.saved_layouts[env_idx])

    Measured.__name__ = "push_T"
    module.push_T = Measured
    out = Path(kit.args.out)

    def raw(env, label):
        """Pose of an object asked from the simulator directly, in the frame of the pilots."""
        manager = env.scene_manager.layout_manager
        name = manager.get_instance_name(label=label, env_idx=0)
        position, quaternion = manager.get_instance_pose(inst_name=name, env_idx=0)
        position, quaternion = (np.asarray(v, dtype=float).reshape(-1) for v in (position, quaternion))
        return position[:3] - (0.0, 0.0, layouts.TABLE_TOP), yaw_of(quaternion[:4])

    def lifts(hands, scene):
        """Carry the block over instead of sliding it."""
        pad = scene["target_t"]
        for side in ("left", "right"):
            for grip in holds(scene["t"]):
                try:
                    twin = hands.rehearse(scene, lambda h, s=side, g=grip: carry(h, s, g, pad))
                except Unreachable:
                    continue
                if math.isfinite(twin):
                    return carry(hands, side, grip, pad)
        raise Unreachable("no hand carries the block")

    def carry(hands, side, grip, pad):
        hands.take(side, "t", grip, above=0.045, over=0.06)
        hands.up(side, 0.08)
        hands.put(side, np.array(pad.pos), pad.yaw, over=0.08)
        hands.home(side)

    def play(env, index):
        name = kit.EPISODES[index]
        act, layout = name.split(":")
        env.locate(0)
        env.run_reward()
        recorder = env.recorders[0]
        scene = {}
        for label, size in (("t", (0.08, 0.06, 0.015)), ("target_t", (0.084, 0.064, 0.0001))):
            position, quaternion = recorder.pose(label)
            asset = {"t": "Rigid/t/0", "target_t": "Geometry/t_cushion/0"}[label]
            scene[label] = layouts.Item(label, asset, size, tuple(position), yaw_of(quaternion), outline="t")
        world = Simulator(env)
        hands, note, gaps = Hands(world), "", []
        pad = scene["target_t"]
        original = Simulator.command

        def command(self, action):
            original(self, action)
            position, yaw = raw(env, "t")
            mine, quaternion = recorder.pose("t")
            # The asset's origin lies half the block's height above its underside, on the same upright line.
            off = (
                1000 * float(np.linalg.norm(position[:2] - mine[:2])) if rotation_of(quaternion)[2, 2] > 0.9999 else 0.0
            )
            gaps.append((off, abs((yaw - yaw_of(quaternion) + 180) % 360 - 180)))

        world.command = command.__get__(world)
        try:
            if act == "lifted":
                lifts(hands, scene)
            else:
                shift = about_z(pad.yaw)[:2, :2] @ (0.02, 0.0) if act == "short" else np.zeros(2)
                slide(hands, scene, "t", [np.array(pad.pos[:2]) + shift], pad.yaw)
            hands.wait(0.4)
        except Over:
            note = "ended by the task"
        except Unreachable as error:
            note = f"stopped: {error}"
        open_conditions = conditions(env)
        final = env.reward_manager.get_reward(final_check=True, env_idx_list=[0])[0]
        trace = recorder.finish()
        card = env.compiled.evaluate(trace)
        trace.save(out / f"{index}_{act}_{layout}.npz")
        end, yaw = raw(env, "t")
        aim, aim_yaw = raw(env, "target_t")
        result = {
            "episode": name,
            "actions": world.actions,
            "note": note,
            "robodojo_success": bool(env.success[0]) and bool(env.end_flag[0]) or final > 1 - 1e-3,
            "robodojo_conditions": open_conditions,
            "kata_success": bool(card.success),
            "total": round(float(card.total), 3),
            "axes": {k: round(float(v), 4) for k, v in card.axes.items()},
            "off_the_pad_mm": round(1000 * float(np.linalg.norm(end[:2] - aim[:2])), 3),
            "off_the_pad_deg": round(abs((yaw - aim_yaw + 180) % 360 - 180), 3),
            "recorder_off_mm": round(max(g[0] for g in gaps), 4) if gaps else None,
            "recorder_off_deg": round(max(g[1] for g in gaps), 4) if gaps else None,
        }
        (out / f"{index}.json").write_text(json.dumps(result, indent=1))
        print("[rollout]", json.dumps(result), flush=True)

    kit.run(play, [int(name.split(":")[1]) for name in kit.EPISODES])


def main() -> int:
    from contrib.isaacsim61.parity.run import ROOT, launch

    out = ROOT / "rollouts/recorder_test"
    out.mkdir(parents=True, exist_ok=True)
    for old in [*out.glob("*.json"), *out.glob("*.npz")]:
        old.unlink()
    if os.environ.get("OMNI_KIT_ACCEPT_EULA") != "YES":
        sys.exit("Isaac Sim needs OMNI_KIT_ACCEPT_EULA=YES, which accepts NVIDIA's licence.")
    arguments = ["--task", "push_T", "--episodes", ",".join(EPISODES), "--out", str(out)]
    launch("6.1", HERE / "recorder_test.py", arguments, out / "log.txt", 900, run_id="recorder")
    wrong, repeated = [], {}
    for index, name in enumerate(EPISODES):
        path = out / f"{index}.json"
        if not path.exists():
            wrong.append(f"{index} {name}: no result")
            continue
        r = json.loads(path.read_text())
        print(
            f"{name:9s} RoboDojo {r['robodojo_success']!s:5s} KATA {r['kata_success']!s:5s} {r['total']:7.3f}, "
            f"{r['off_the_pad_mm']} mm and {r['off_the_pad_deg']} degrees off the pad, recorder within "
            f"{r['recorder_off_mm']} mm and {r['recorder_off_deg']} degrees {r['note']}"
        )
        expected = EXPECTED[name.split(":")[0]]
        if not r["robodojo_success"] == r["kata_success"] == expected:
            wrong.append(f"{index} {name}: verdicts differ or are not {expected}")
        if r["recorder_off_mm"] is None or r["recorder_off_mm"] > 0.1 or r["recorder_off_deg"] > 0.1:
            wrong.append(f"{index} {name}: recorded poses are off")
        repeated.setdefault(name, []).append(r["total"])
    for name, totals in repeated.items():
        if len(totals) > 1:
            print(f"{name} played {len(totals)} times: scores spread over {max(totals) - min(totals):.3f}")
            if max(totals) - min(totals) > SCORE_SPREAD:
                wrong.append(f"{name}: the score depends on the run")
    print("\n".join(wrong) or "all as expected")
    return int(bool(wrong))


if __name__ == "__main__":
    if "--episodes" in sys.argv:
        inside()
    else:
        sys.exit(main())
