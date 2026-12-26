"""The part of ``run.py`` that runs inside the simulator. Start it through ``run.py``.

Builds, settles and judges the scene as an evaluation does, and lets an agent move the robot through the tools of
``robot.py``. While the agent thinks, the simulated world stands still.
"""

import io
import json
from pathlib import Path
import time

from task.RoboDojo.next_gen.pilots import kit  # first: it starts the simulator

# isort: split
import numpy as np
from PIL import Image

from src.agent_eval.episode import attend
from src.agent_eval.robot import CAMERAS, OVER, TOOLS, Robot
from src.agent_eval.server import Server
from task.RoboDojo.next_gen.pilots import arm, layouts
from task.RoboDojo.next_gen.pilots.moves import STEP, Hands
from task.RoboDojo.next_gen.pilots.world import Over, Simulator, conditions

PILOT, OUT, SETTINGS = kit.args.task, Path(kit.args.out), json.loads(kit.args.note)
EPISODES = [(int(seed), folder) for seed, folder in (episode.split(":") for episode in kit.EPISODES)]
MUGS = ("mug_a", "mug_b")
FILM = 3  # commands per video frame, as in the recorded rollouts
FRAMES = 4  # rendered before a picture is taken, so that nothing of the last movement is left in it
SERVER = Server(TOOLS, OVER, SETTINGS["port"])
(OUT / "server.json").write_text(json.dumps({"port": SERVER.port}))


class Senses:
    """What the robot perceives by itself: nothing here reads an object."""

    def __init__(self, env):
        self.env, self.recorder = env, env.recorders[0]

    def pictures(self, names) -> dict[str, bytes]:
        for _ in range(FRAMES):
            self.env.render()
        self.env.obs_manager.render_for_capture()
        views, found = self.env.obs_manager.get_obs(env_idx_list=[0])[0]["vision"], {}
        for name in names:
            data = io.BytesIO()
            Image.fromarray(np.ascontiguousarray(views[CAMERAS[name]]["color"])).save(data, "JPEG", quality=93)
            found[name] = data.getvalue()
        return found

    def camera(self, name) -> tuple[float, np.ndarray]:
        manager = self.env.camera_manager
        number = manager.camera_names[0].index(CAMERAS[name])
        pose = manager.get_camera_extrinsics(number, 0)
        pose[2, 3] -= layouts.TABLE_TOP  # to the frame of the pilots, whose origin lies on the table
        return float(manager.get_camera_intrinsics(number)[0, 0]), pose

    def tip(self, side) -> np.ndarray:
        """Between the fingertips, from the measured pose of the hand and not from the command."""
        return self.recorder.hand(side)[0]

    def opening(self, side) -> float:
        return self.recorder.opening(side)

    def clock(self) -> tuple[float, float]:
        return self.env.take_action_cnt[0] * STEP, self.env.step_lim * STEP


def judge(env, world: Simulator, folder: Path) -> dict:
    """The verdict of KATA and of the original check on what has happened, and the files behind it."""
    parts = conditions(env)
    final = env.reward_manager.get_reward(final_check=True, env_idx_list=[0])[0]
    success = bool(env.success[0]) and bool(env.end_flag[0]) or final > 1 - 1e-3
    original = 100.0 if success else 0.0
    if hasattr(env, "get_score"):  # the base tasks without one have no partial score
        original = env.reward_manager.get_score(reward_lst=[1.0 if success else float(final)])[0]
    trace = env.recorders[0].finish()
    card = env.compiled.evaluate(trace)
    trace.save(folder / "trace.npz")
    (folder / "scorecard.json").write_text(json.dumps(card.to_dict(), indent=1))
    return {
        "actions": world.actions,
        "kata_success": bool(card.success),
        "total": round(float(card.total), 2),
        "axes": {name: round(float(value), 4) for name, value in card.axes.items()},
        "original_success": success,
        "original_score": round(float(original), 2),
        "original_conditions_open": parts,
    }


def play(env, index: int) -> None:
    seed, name = EPISODES[index]
    folder, begin = OUT / name, time.time()
    folder.mkdir(parents=True, exist_ok=True)
    env.locate(0)
    env.run_reward()
    if hasattr(env, "get_score"):
        env.get_score()
    env.step_lim = round(env.compiled.spec.step_lim * SETTINGS["time_factor"])
    world = Simulator(env, FILM)
    hands = Hands(world)
    try:
        hands.wait(STEP)  # the recorder starts with the first command
        SERVER.open(index, folder=name, instruction=env.gen_instruction(0)[0], seconds=env.step_lim * STEP)
        gauge = (
            (lambda: {mug: env.level(0, mug) for mug in MUGS}) if SETTINGS["script"] and hasattr(env, "level") else None
        )
        end = attend(SERVER, Robot(hands, Senses(env)), folder, SETTINGS["most_calls"], gauge)
        try:  # as a script does: an episode that has passed ends once both hands have been at rest
            hands.wait(4.0 if all(map(hands.at_home, arm.BASE)) else STEP)
        except Over:
            pass
    finally:
        SERVER.close()
    result = {"pilot": PILOT, "seed": seed, **end, "robot_seconds": round(world.actions * STEP, 1)}
    result |= {"robot_seconds_allowed": round(env.step_lim * STEP, 1), **judge(env, world, folder)}
    if env.take_action_cnt[0] >= env.step_lim:
        result["ended"] = "out of robot time"
    for message in env.save_video(0, str(folder / "video.mp4"), "all") or []:
        print(message, flush=True)
    env._abort_video_writers()
    result["seconds"] = round(time.time() - begin, 1)
    (folder / "stage.json").write_text(json.dumps(result, indent=1))
    print(f"[rollout] {name}: {result['total']} {result['kata_success']} {result['ended']}", flush=True)


kit.run(play, [seed for seed, _ in EPISODES])
