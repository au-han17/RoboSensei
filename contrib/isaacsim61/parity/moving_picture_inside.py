"""The part of ``moving_picture.py`` that runs inside the simulator."""

import json
from pathlib import Path

import numpy as np
from PIL import Image

from task.RoboDojo.next_gen.pilots import kit  # starts the simulator

OUT, SWITCH = Path(kit.args.out), "/physics/updateToUsd"


def picture(env, name: str) -> np.ndarray:
    env.obs_manager.render_for_capture()
    seen = env.obs_manager.get_obs(env_idx_list=[0])[0]
    image = np.ascontiguousarray(seen["vision"]["cam_head"]["color"])
    Image.fromarray(image).save(OUT / f"{name}.png")
    return image.astype(int)


def changed(a: np.ndarray, b: np.ndarray) -> float:
    return float((np.abs(a - b).max(axis=2) > 64).mean())


def joints(env, side: str) -> np.ndarray:
    return np.array(env.obs_manager.get_obs(env_idx_list=[0])[0]["state"][f"{side}_arm_joint_state"], dtype=float)


def episode(env, index: int) -> None:
    import carb.settings

    env.run_reward()  # without its conditions the task counts as solved after the first action
    settings, rows = carb.settings.get_settings(), []
    start = {side: joints(env, side) for side in ("left", "right")}
    for turn, reach in enumerate((0.6, -0.6) if kit.args.note else (0.6,)):
        if turn:
            settings.set_bool(SWITCH, not settings.get(SWITCH))
        before = picture(env, f"{turn}_before")
        noise = changed(before, picture(env, f"{turn}_again"))
        begin = {side: joints(env, side) for side in start}
        for step in range(40):
            message = {}
            for side in start:
                goal = start[side].copy()
                goal[0] += reach * (1 if side == "left" else -1)
                share = (step + 1) / 40
                message[f"{side}_arm_joint_state"] = (begin[side] + share * (goal - begin[side])).tolist()
                message[f"{side}_ee_joint_state"] = [1.0]
            env.take_action(message)
        after = picture(env, f"{turn}_after")
        moved = max(abs(joints(env, side) - begin[side]).max() for side in start)
        rows.append(
            {"changed": changed(before, after), "noise": noise, "hand": float(0.4 * moved)}
            | {"update_to_usd": settings.get(SWITCH)}
        )
    (OUT / "result.json").write_text(json.dumps(rows, indent=1))


kit.run(episode, [0])
