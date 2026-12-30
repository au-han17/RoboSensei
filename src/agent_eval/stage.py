"""The part of ``run.py`` that runs inside the simulator. Start it through ``run.py``.

Builds, settles and judges the scene as an evaluation does, and lets an agent move the robot through the tools of
``robot.py``. While the agent thinks, the simulated world stands still.
"""

from importlib import import_module
import io
import json
from pathlib import Path
import time

from task.RoboDojo.next_gen.pilots import kit  # first: it starts the simulator

# isort: split
import numpy as np
from PIL import Image

from src.agent_eval.episode import Clock, attend
from src.agent_eval.robot import CAMERAS, OVER, Robot, tools
from src.agent_eval.server import Server
from task.RoboDojo.next_gen.pilots import arm, layouts
from task.RoboDojo.next_gen.pilots.moves import STEP, Hands
from task.RoboDojo.next_gen.pilots.world import Over, Simulator, judge

PILOT, OUT, SETTINGS = kit.args.task, Path(kit.args.out), json.loads(kit.args.note)
EPISODES = [(int(seed), folder) for seed, folder in (episode.split(":") for episode in kit.EPISODES)]
MUGS = ("mug_a", "mug_b")
FILM = 3  # commands per video frame, as in the recorded rollouts
FRAMES = 4  # rendered before a picture is taken, so that nothing of the last movement is left in it
TASK = getattr(import_module(f"task.RoboDojo.tasks.{PILOT}"), PILOT)
RESETS, LIMIT = TASK.resets, TASK.time_limit  # as the instruction of the task says
SERVER = Server(tools(RESETS), OVER, SETTINGS["port"])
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

    def clock(self) -> tuple[float, float | None]:
        return self.env.take_action_cnt[0] * STEP, None if LIMIT else self.env.step_lim * STEP

    def allow(self, seconds: float) -> None:
        """The robot may go on moving for this long, and no longer."""
        self.env.step_lim = self.env.take_action_cnt[0] + int(seconds / STEP)


def play(env, index: int) -> None:
    seed, name = EPISODES[index]
    folder, begin = OUT / name, time.time()
    folder.mkdir(parents=True, exist_ok=True)
    env.locate(0)
    env.run_reward()
    if hasattr(env, "get_score"):
        env.get_score()
    env.step_lim = round(LIMIT / STEP) if LIMIT else round(env.compiled.spec.step_lim * SETTINGS["time_factor"])
    allowed = env.step_lim * STEP
    world = Simulator(env, FILM)
    hands = Hands(world)
    try:
        hands.wait(STEP)  # the recorder starts with the first command
        SERVER.open(index, folder=name, instruction=env.gen_instruction(0)[0], seconds=allowed, limit=bool(LIMIT))
        gauge = (
            (lambda: {mug: env.level(0, mug) for mug in MUGS}) if SETTINGS["script"] and hasattr(env, "level") else None
        )
        senses = Senses(env)
        clock = Clock(LIMIT, lambda: senses.clock()[0], SETTINGS["by_hand"]) if LIMIT else None
        end = attend(SERVER, Robot(hands, senses, RESETS), folder, SETTINGS["most_calls"], gauge, clock)
        try:  # as a script does: an episode that has passed ends once both hands have been at rest
            hands.wait(4.0 if all(map(hands.at_home, arm.BASE)) else STEP)
        except Over:
            pass
    finally:
        SERVER.close()
    result = {"pilot": PILOT, "seed": seed, **end, "robot_seconds": round(world.actions * STEP, 1)}
    result |= {"robot_seconds_allowed": round(allowed, 1), **judge(env, world, folder)[0]}
    if not LIMIT and env.take_action_cnt[0] >= env.step_lim:
        result["ended"] = "out of robot time"
    for message in env.save_video(0, str(folder / "video.mp4"), "all") or []:
        print(message, flush=True)
    env._abort_video_writers()
    result["seconds"] = round(time.time() - begin, 1)
    (folder / "stage.json").write_text(json.dumps(result, indent=1))
    print(f"[rollout] {name}: {result['total']} {result['kata_success']} {result['ended']}", flush=True)


kit.run(play, [seed for seed, _ in EPISODES])
