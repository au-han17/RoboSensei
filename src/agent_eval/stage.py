"""The part of ``run.py`` that runs inside the simulator. Start it through ``run.py``.

Builds some scenes of a task side by side, settles and judges them as an evaluation does, and lets agents move their
robots through the tools of ``robot.py``. Each scene is played as often as the runner asks for (``POST /play/<scene>``)
and goes back to its start in between. While an agent thinks, its scene stands still and the others go on.
"""

from contextlib import contextmanager
import faulthandler
from importlib import import_module
import io
import json
import os
from pathlib import Path
import queue
import threading
import time
import traceback

from task.RoboDojo.next_gen.pilots import kit  # first: it starts the simulator

# isort: split
import numpy as np
from PIL import Image

from src.agent_eval.episode import Clock, attend
from src.agent_eval.floor import Floor, watchdog
from src.agent_eval.robot import CAMERAS, OVER, Robot, tools
from src.agent_eval.server import Desk, Server
from task.RoboDojo.next_gen.pilots import arm, layouts, variants
from task.RoboDojo.next_gen.pilots.moves import STEP, Hands
from task.RoboDojo.next_gen.pilots.world import Over, Simulator, judge

PILOT, OUT, SETTINGS = kit.args.task, Path(kit.args.out), json.loads(kit.args.note)
SCENES = [int(scene) for scene in kit.EPISODES]  # which saved layout stands in each environment
MUGS = ("mug_a", "mug_b")
FILM = 4  # commands per video frame
FRAMES = 5  # rendered for a picture once the robot rests, so that nothing of the last movement is left in it
MODULE = import_module(f"task.RoboDojo.tasks.{PILOT}")
TASK = variants.dress(getattr(MODULE, PILOT), PILOT)
setattr(MODULE, PILOT, TASK)  # an evaluation looks the class of a task up by its name
RESETS, LIMIT = TASK.resets, TASK.time_limit  # as the instruction of the task says
WATCHED: dict[int, list] = {}  # scenes whose frames somebody waits for, and those taken so far
PARENT = os.getppid()
FROZEN = 180.0  # seconds that one step or question may take; then the simulator hangs, and it ends to begin anew


class Waiting(Desk):
    """An episode whose agent may think for as long as it likes: nobody else waits for it."""

    def __init__(self, closed: str, floor: Floor, index: int, **about):
        super().__init__(closed, **about)
        self.floor, self.index = floor, index

    def next(self, seconds: float):
        with self.floor.away(self.index):
            return super().next(seconds)


class Senses:
    """What the robot perceives by itself: nothing here reads an object."""

    def __init__(self, world: Simulator):
        self.env, self.index, self.recorder, self.world = world.env, world.index, world.recorder, world
        self.ask = world.ask

    def pictures(self, names) -> dict[str, bytes]:
        def take():
            views = self.env.obs_manager.get_obs(env_idx_list=[self.index])[self.index]["vision"]
            return {name: np.array(views[CAMERAS[name]]["color"]) for name in names}

        found = {}
        for name, picture in self.world.floor.picture(self.index, take).items():
            data = io.BytesIO()
            Image.fromarray(picture).save(data, "JPEG", quality=93)
            found[name] = data.getvalue()
        return found

    def camera(self, name) -> tuple[float, np.ndarray]:
        manager = self.env.camera_manager
        number = manager.camera_names[self.index].index(CAMERAS[name])

        def read():
            origin = np.asarray(self.env.scene_manager.env_origins[self.index].cpu(), dtype=float)
            pose = manager.get_camera_extrinsics(number, self.index)
            pose[:3, 3] -= origin + (0.0, 0.0, layouts.TABLE_TOP)  # the pilots count from a point on the table
            return float(manager.get_camera_intrinsics(number)[0, 0]), pose

        return self.ask(read)

    def view(self, name) -> list:
        """The same in numbers for the log: from it follows what was in the picture."""
        focal, pose = self.camera(name)
        return [round(focal, 2), np.round(pose, 5).tolist()]

    @contextmanager
    def watching(self):
        WATCHED[self.index] = seen = []
        try:
            yield seen
        finally:
            del WATCHED[self.index]

    def tip(self, side) -> np.ndarray:
        """Between the fingertips, from the measured pose of the hand and not from the command."""
        return self.ask(lambda: self.recorder.hand(side)[0])

    def opening(self, side) -> float:
        return self.ask(lambda: self.recorder.opening(side))

    def remarks(self) -> list[str]:
        """What the task has to say in every answer, such as that a third arm is waiting; most have nothing."""
        return self.ask(lambda: self.env.remarks_now(self.index))

    def clock(self) -> tuple[float, float | None]:
        return self.env.take_action_cnt[self.index] * STEP, None if LIMIT else self.world.most * STEP

    def allow(self, seconds: float) -> None:
        """The robot may go on moving for this long, and no longer."""
        self.world.most = self.env.take_action_cnt[self.index] + int(seconds / STEP)


class Scene(threading.Thread):
    """Plays one episode after the other in one environment."""

    def __init__(self, env, index: int, floor: Floor, server: Server):
        super().__init__(daemon=True)
        self.env, self.index, self.floor, self.server = env, index, floor, server
        self.orders: queue.Queue[dict | None] = queue.Queue()
        self.used = False

    def run(self) -> None:
        while (order := self.orders.get()) is not None:
            folder = Path(order["folder"])
            folder.mkdir(parents=True, exist_ok=True)
            self.floor.begin(self.index)
            try:
                result = self.play(order, folder)
            except Exception as error:
                traceback.print_exc()
                result = {"ended": f"fault: {type(error).__name__}: {error}", "calls": 0}
            finally:
                self.floor.end(self.index)
            unfinished = folder / "stage.tmp"
            unfinished.write_text(json.dumps(result, indent=1))
            unfinished.rename(folder / "stage.json")
            about = f"{result.get('total')} {result.get('kata_success')} {result['ended']}"
            print(f"\n[rollout] {folder.parent.name}/{folder.name}: {about}", flush=True)

    def play(self, order: dict, folder: Path) -> dict:
        env, own, ask, begin = self.env, self.index, self.floor.ask, time.time()
        if self.used:
            ask(lambda: env.restart(own))
        self.used = True
        world = Simulator(env, FILM, own, self.floor)
        world.most = round((LIMIT or env.compiled.spec.step_lim * STEP * SETTINGS["time_factor"]) / STEP)
        allowed, hands, desk = world.most * STEP, Hands(world), None
        variant = order.get("variant") or ""
        along = ask(lambda: env.companion(own, variant, ask))
        try:
            hands.wait(STEP)  # the recorder starts with the first command
            if along:
                along.start(world.recorder, lambda: world.actions * STEP)
                world.along = along
            about = {"instruction": env.gen_instruction(own)[0], "seconds": allowed, "limit": bool(LIMIT)}
            about["tools"] = [tool["name"] for tool in self.server.tools]
            desk = self.server.open(order["episode"], Waiting, floor=self.floor, index=own, **about)
            script = order["agent"] == "script" and hasattr(env, "level")
            gauge = (lambda: {mug: world.level(mug) for mug in MUGS}) if script else None
            senses = Senses(world)
            clock = Clock(LIMIT, lambda: senses.clock()[0], order["agent"] == "none") if LIMIT else None
            end = attend(desk, Robot(hands, senses, RESETS), folder, order["calls"], gauge, clock, along)
            try:  # as a script does: an episode that has passed ends once both hands have been at rest
                hands.wait(4.0 if all(map(hands.at_home, arm.BASE)) else STEP)
            except Over:
                pass
        finally:
            if desk is not None:
                desk.close()
        result = {"pilot": PILOT, "seed": SCENES[own], **end, "robot_seconds": round(world.actions * STEP, 1)}
        result |= {"robot_seconds_allowed": round(allowed, 1), **ask(lambda: judge(env, world, folder))[0]}
        result |= {"variant": variant, "instruction": about["instruction"]}
        if along:
            result |= along.report([*env.attempts[own], env.recorders[own].finish()])
        if not LIMIT and env.take_action_cnt[own] >= world.most:
            result["ended"] = "out of robot time"

        def films() -> None:
            env.save_video(own, str(folder / "video.mp4"), "all")
            env._abort_video_writers([own])

        ask(films)
        return result | {"seconds": round(time.time() - begin, 1)}


def step_of(env):
    """Moves the robots of some scenes by one command each, and films them. Says whether it did."""
    moved = 0

    def step(commands: dict[int, dict]) -> bool:
        nonlocal moved
        scenes, film = sorted(commands), moved % FILM == 0
        if film:
            views = env.get_obs_batch(env_idx_list=scenes, copied=False)
            for scene in WATCHED.keys() & commands.keys():
                picture = np.array(views[scenes.index(scene)]["vision"]["cam_head"]["color"])
                WATCHED[scene].append((env.take_action_cnt[scene] * STEP, picture))
        env.take_action_batch([commands[scene] for scene in scenes], env_idx_list=scenes)
        moved += 1
        return film

    return step


def play(env, _) -> None:
    for index in range(env.num_envs):
        env.locate(index)
    env.run_reward()
    if hasattr(env, "get_score"):
        env.get_score()
    env.step_lim = 10**9  # every episode has a limit of its own
    server = Server(tools(RESETS), OVER, SETTINGS["port"])
    floor = Floor(step_of(env), env.obs_manager.render_for_capture, FRAMES)
    scenes = [Scene(env, index, floor, server) for index in range(env.num_envs)]
    for scene in scenes:
        scene.start()

    def hand_out() -> None:
        while "leave" not in (order := server.orders.get())[1]:
            scenes[order[0]].orders.put(order[1])
        for scene in scenes:
            scene.orders.put(None)
        for scene in scenes:
            scene.join()
        floor.leave()

    def watch() -> None:
        if os.getppid() != PARENT:  # the runner is gone, and nobody will ask for anything any more
            os._exit(1)

    threading.Thread(target=hand_out, daemon=True).start()
    (OUT / "server.json").write_text(json.dumps({"port": server.port, "scenes": SCENES}))
    floor.serve(watch, watchdog(OUT / "frozen.txt", FROZEN))
    faulthandler.cancel_dump_traceback_later()


kit.run(play, SCENES)
