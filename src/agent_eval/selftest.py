"""Checks the tools, the server and the log without a simulator, a model or the network.

    PYTHONPATH=. OMP_NUM_THREADS=1 ~/anaconda3/envs/dojo6/bin/python -m src.agent_eval.selftest
    ... -m src.agent_eval.selftest --scripts push_T_two_targets,pack_objects_into_box_knapsack

The robot stands on paper (``moves.Paper``). The last checks carry out a whole reference script through the server and
compare where the hands went with where the script wanted them.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler
from itertools import count
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import numpy as np
from PIL import Image

from src.agent_eval import agents, campaign, run as runner, watch
from src.agent_eval.episode import BACK, GAUGE, LATE, TIME_IS_UP, Clock, attend
from src.agent_eval.floor import Floor
from src.agent_eval.robot import CAMERAS, OVER, SPEEDS, TOOLS, Robot, angles, rotation, tools
from src.agent_eval.run import Job, Jobs, side_by_side, with_limits
from src.agent_eval.scripted import Client, Remote, play
from src.agent_eval.server import Http, Server
from src.agent_eval.story import opened, story
from task.RoboDojo.next_gen.pilots import arm, layouts, sight
from task.RoboDojo.next_gen.pilots.moves import STEP, Hands, Paper
from task.RoboDojo.next_gen.pilots.world import Over


class PaperSenses:
    def __init__(self, hands: Hands, limit: float = 1e9, timed: bool = False):
        self.hands, self.limit, self.timed = hands, limit, timed

    def pictures(self, names):
        return dict.fromkeys(names, b"picture")

    def camera(self, name):
        focal, position, below = sight.CAMERAS[CAMERAS[name]]
        lean = np.radians(90 - below)
        pose = np.eye(4)
        pose[:3, :3] = [[1, 0, 0], [0, np.cos(lean), -np.sin(lean)], [0, np.sin(lean), np.cos(lean)]]
        pose[:3, 3] = position
        return focal, pose

    def view(self, name):
        focal, pose = self.camera(name)
        return [focal, pose.tolist()]

    @contextmanager
    def watching(self):
        self.hands.world.seen = seen = []
        yield seen
        self.hands.world.seen = None

    def tip(self, side):
        return self.hands.tip(side)[0]

    def opening(self, side):
        """The share of the full opening, as the recorder measures it, not the command to the gripper."""
        return 2 * arm.slide(self.hands.opening[side]) / arm.OPENING

    def remarks(self):
        return []

    def clock(self):
        if self.hands.steps * STEP > self.limit:
            raise Over
        return self.hands.steps * STEP, None if self.timed else self.limit

    def allow(self, seconds):
        self.limit = self.hands.steps * STEP + seconds


class Bar(Paper):
    """A table with water that runs more easily than the script expects, as the simulator's may. A hand that closes
    around the bottle has it: nobody tells this world what a tool call takes hold of."""

    def reset_scene(self) -> None:
        super().reset_scene()
        self.water["bottle"] *= 1.3

    def command(self, action) -> None:
        super().command(action)
        for side, (joints, opening) in action.items():
            axis, shut = self.at["bottle"][0][:2] - arm.forward(side, joints)[0][:2], 2 * arm.slide(opening) < 0.07
            if shut and side not in self.carried and np.hypot(*axis) < 0.03:
                self.grasped(side, "bottle")
            elif not shut and side in self.carried:
                self.released(side, "bottle")


class Filmed(Paper):
    """A table with a camera above it. A frame is as bright as it is late: 10 for every second."""

    seen, commands = None, 0

    def command(self, action) -> None:
        if self.seen is not None and self.commands % 4 == 0:
            second = self.commands * STEP
            self.seen.append((second, np.full((480, 640, 3), round(10 * second), np.uint8)))
        self.commands += 1
        super().command(action)


class Table:
    """A served episode on paper."""

    def __init__(
        self,
        most_calls: int = 100000,
        limit: float = 1e9,
        world=None,
        gauge=None,
        resets: int = 0,
        clock: float = 0,
        along=None,
    ):
        self.along = along
        self.hands, self.end, self.gauge = Hands(world or Paper({})), {}, gauge
        self.robot = Robot(self.hands, PaperSenses(self.hands, limit, bool(clock)), resets)
        self.most_calls = most_calls
        self.clock = Clock(clock, lambda: self.hands.steps * STEP) if clock else None
        self.server = Server(tools(resets), OVER)
        self.url = f"http://127.0.0.1:{self.server.port}"
        self.temporary = tempfile.TemporaryDirectory()
        self.folder = Path(self.temporary.name)
        self.desk = self.server.open(0)
        self.thread = threading.Thread(target=self.serve, daemon=True)
        self.thread.start()
        self.client = Client(self.url + "/mcp")

    def serve(self) -> None:
        about = self.most_calls, self.gauge, self.clock, self.along
        self.end = attend(self.desk, self.robot, self.folder, *about)

    def log(self) -> list[dict]:
        return [json.loads(line) for line in (self.folder / "calls.jsonl").read_text().splitlines()]

    def over(self) -> dict:
        self.thread.join(5)
        assert not self.thread.is_alive(), "the episode is still open"
        return self.end


def refused(client: Client, tool: str, **arguments) -> str:
    try:
        client.call(tool, **arguments)
    except RuntimeError as error:
        return str(error)
    raise AssertionError(f"{tool} {arguments} was not refused")


def angles_come_back() -> None:
    rng = np.random.default_rng(0)
    for tilt, yaw, roll in zip(rng.uniform(2, 170, 500), *rng.uniform(-179, 179, (2, 500)), strict=True):
        turned = rotation(tilt, yaw, roll)
        assert np.allclose(rotation(*angles(turned)), turned, atol=1e-6)
    for yaw in (-170, -45, 0, 90):
        assert np.allclose(angles(rotation(0, yaw, 0)), (0, yaw, 0), atol=1e-6)
    assert np.allclose(rotation(90, 0, 0)[:, 0], (0, 1, 0)), "tilted, yaw 0 points away from the robot"
    assert np.allclose(rotation(90, 90, 0)[:, 0], (-1, 0, 0)), "tilted, yaw 90 points to its left"
    assert np.allclose(np.abs(rotation(0, 0, 0)[:, 1]), (1, 0, 0)), "straight down, yaw 0 closes along x"


def moves_go_where_they_say() -> None:
    table = Table()
    text, pictures = table.client.call("move", left={"x": -20, "y": -5, "z": 10, "tilt": 0, "yaw": 30}, speed=25)
    assert pictures == 1 and "left hand: x -20.0, y -5.0, z 10.0 cm; tilt 0, yaw 30, roll 0" in text, text
    text, pictures = table.client.call("move", left={"z": 4}, right={"y": -12, "tilt": 20}, pictures=[])
    assert pictures == 0 and "x -20.0, y -5.0, z 4.0 cm; tilt 0, yaw 30" in text and "y -12.0" in text, text
    for width in (8.8, 4.5, 3, 0.4, 0):
        text, _ = table.client.call("grip", hand="right", width=width)
        assert f"fingers {width:.1f} cm apart" in text, text
    text, pictures = table.client.call("look")
    assert pictures == 3
    table.client.call("go_home")
    assert all(map(table.hands.at_home, arm.BASE))
    assert len(table.log()) == 9 and table.log()[0]["tool"] == "move"


def hands_keep_to_the_speed() -> None:
    """A bowl that was carried on a curved way at 90 cm/s swung out and swept a doll off its mat."""
    for straight in (True, False):
        table = Table()

        def top_speed(tool: str, table=table, **arguments) -> float:
            start, before = table.hands.tip("left")[0], len(table.hands.world.log)
            table.client.call(tool, **arguments)
            way = np.array([start, *(place["left"] for place in table.hands.world.log[before:])])
            return 100 * np.linalg.norm(np.diff(way, axis=0), axis=1).max() / STEP

        for x, y, speed in ((-52, -10, 20), (0, -15, 40), (-45, -10, 10)):
            top = top_speed("move", left={"x": x, "y": y, "z": 12, "tilt": 0}, speed=speed, straight=straight)
            assert top < 1.02 * speed and (speed == 20 or top > 0.9 * speed), (straight, speed, top)
        table.client.call("move", left={"x": 0, "y": -15}, straight=straight)
        assert (top := top_speed("go_home")) < 1.02 * SPEEDS[1], top
        assert table.hands.at_home("left")


def the_script_keeps_its_pace() -> None:
    table = Table()
    hands = Remote({}, table.client)
    hands.holding["left"] = ("bowl", None)
    for pace in (1.0, 0.5):
        hands.careful(pace)
        for move in (hands.line, hands.swing):
            for place in ((-0.45, -0.1, 0.12), (-0.05, -0.15, 0.12)):
                own, served = hands.steps, table.hands.steps
                move("left", place, rotation(0, 0, 0))
                took = [STEP * (hands.steps - own), STEP * (table.hands.steps - served) - 0.2]
                assert took[0] - 0.05 < took[1] and (pace == 1 or took[1] < took[0] + 0.3), (pace, place, took)


def nonsense_moves_nothing() -> None:
    table = Table()
    before = table.hands.steps
    assert "cannot reach" in refused(table.client, "move", left={"x": 60, "y": 40, "z": 5, "tilt": 0})
    assert "whatever the tilt" in refused(table.client, "move", left={"x": 200, "y": 40, "z": 5})
    assert "Give a pose" in refused(table.client, "move")
    assert "does not know" in refused(table.client, "move", lift=3)
    assert "is an object" in refused(table.client, "move", left={"height": 3})
    assert "has to be a number" in refused(table.client, "move", left={"x": "3"})
    assert "has to be a number" in refused(table.client, "wait", seconds=True)
    assert "speed" in refused(table.client, "move", left={"z": 14}, speed=500)
    assert "needs" in refused(table.client, "grip", hand="left")
    assert "left or right" in refused(table.client, "grip", hand="middle", width=2)
    assert "cameras are" in refused(table.client, "look", cameras=["ceiling"])
    assert "no tool" in refused(table.client, "score")
    assert table.hands.steps == before
    assert all(entry["refused"] for entry in table.log())


def pixels_become_points() -> None:
    table = Table()
    for camera, spot in (("head", (0.12, 0.03, 0.04)), ("left_wrist", (-0.25, 0.1, 0.0))):
        u, v = sight.project(CAMERAS[camera], np.array([spot]))[0]
        text, _ = table.client.call("pixel_to_point", camera=camera, u=float(u), v=float(v), z=100 * spot[2])
        assert f"x {100 * spot[0]:.1f}, y {100 * spot[1]:.1f} cm" in text, (camera, text)
    assert "shows nothing" in refused(table.client, "pixel_to_point", camera="left_wrist", u=320, v=0)


def episodes_end() -> None:
    table = Table()
    assert OVER in table.client.call("done", report="finished")[0]
    end = table.over()
    assert 0 <= end.pop("thinking_seconds") < 1, "nobody thought here"
    assert end == {"ended": "done", "report": "finished", "calls": 1, "measured": 0, "refused": 0}
    assert OVER in table.client.call("look")[0]
    table = Table(most_calls=2)
    table.client.call("wait", seconds=1)
    table.client.call("pixel_to_point", camera="head", u=320, v=400)
    assert OVER in table.client.call("wait", seconds=1)[0]
    assert table.over()["ended"] == "too many calls"
    table = Table(limit=1.0)
    assert OVER in table.client.call("wait", seconds=2)[0]
    assert table.over()["ended"] == "the episode ended"
    table = Table()
    urlopen(Request(table.url + "/finish", b"", method="POST")).read()
    assert table.over()["ended"] == "the agent stopped without calling done"


class Slow(Paper):
    """A world that takes long to compute what the robot does in a moment."""

    def command(self, action) -> None:
        super().command(action)
        time.sleep(0.05)


def thinking_and_moving_use_up_the_time() -> None:
    def left(text: str) -> tuple[float, float, float]:
        words = text.splitlines()[-1].split()
        assert text.splitlines()[-1].startswith("time left: ") and "robot time" not in text, text
        return float(words[2]), float(words[9]), float(words[-2])

    table = Table(clock=30, world=Slow({}))
    time.sleep(1.2)  # nobody has asked for the tools yet, so nobody thinks
    table.client.ask("tools/list")
    time.sleep(1.0)
    begin = time.time()
    assert left(table.client.call("wait", seconds=2)[0]) == (27, 1, 2) and time.time() - begin > 2.4
    time.sleep(1.0)
    assert left(refused(table.client, "move")) == (26, 2, 2)
    assert left(table.client.call("pixel_to_point", camera="head", u=320, v=400)[0]) == (26, 2, 2)
    table.client.call("done", report="")
    end = table.over()
    assert end["ended"] == "done" and end["time_limit"] == 30 and 1.9 < end["thinking_seconds"] < 2.6, end

    table = Table(clock=5)  # it runs out during a movement, which stops there
    table.client.call("wait", seconds=4)
    assert OVER in table.client.call("wait", seconds=9)[0] and table.over()["ended"] == LATE

    table = Table(clock=1.5)  # and while the agent thinks, before it has made its next call
    assert "time left: 1 of 2 s" in table.client.call("wait", seconds=0.2)[0]
    time.sleep(2.0)
    assert table.over()["ended"] == LATE and OVER in table.client.call("look")[0]


def arms_may_come_back_when_the_time_is_up() -> None:
    out = {"left": {"x": -20, "y": -5, "z": 10, "tilt": 0, "yaw": 30}}

    def comes_back(table: Table) -> None:
        before = table.hands.steps
        for tool, arguments in (("move", out), ("grip", {"hand": "left", "width": 2}), ("wait", {"seconds": 1})):
            assert TIME_IS_UP in refused(table.client, tool, **arguments)
        assert table.hands.steps == before and not table.robot.home()
        assert OVER in table.client.call("go_home", hand="right")[0] and table.over()["ended"] == LATE
        assert table.robot.home() and 0 < (table.hands.steps - before) * STEP <= BACK

    table = Table(clock=9)
    table.client.call("move", **out)
    assert TIME_IS_UP in table.client.call("wait", seconds=9)[0]  # it runs out during a movement, with a hand still out
    comes_back(table)

    table = Table(clock=9)
    table.client.call("move", **out)
    table.client.call("wait", seconds=max(0.1, table.clock.left() - 0.5))
    time.sleep(1.0)  # it runs out while the agent thinks
    comes_back(table)

    table = Table(clock=9)
    table.client.call("move", **out)
    table.client.call("wait", seconds=9)
    table.client.call("done", report="late")
    assert table.over()["ended"] == LATE and table.end["report"] == "late" and not table.robot.home()


def a_scene_is_reset_once() -> None:
    assert "no tool" in refused(Table().client, "reset_scene")
    table = Table(resets=1)
    assert "reset_scene" in [tool["name"] for tool in table.client.ask("tools/list")["tools"]]
    table.client.call("move", left={"x": -20, "y": -5, "z": 10, "tilt": 0, "yaw": 30})
    text, pictures = table.client.call("reset_scene")
    assert pictures == 1 and "back where it was" in text and all(map(table.hands.at_home, arm.BASE)), text
    assert "no second time" in refused(table.client, "reset_scene")


def a_wait_can_be_watched() -> None:
    table = Table(world=Filmed({}))
    assert table.client.call("wait", seconds=2)[1] == 1, "without every, the picture of the head camera as before"
    text, pictures = table.client.call("wait", seconds=8, every=1)
    assert pictures == 2 and table.client.call("wait", seconds=3, every=1, pictures=["head", "left_wrist"])[1] == 3
    names = table.log()[1]["pictures"]
    assert list(names) == ["head camera, frames 1 to 6", "head camera, frames 7 to 8"], names
    found = []
    for name in names.values():
        page = np.asarray(Image.open(table.folder / name))
        assert page.shape[1] <= watch.WIDE and page.shape[0] <= watch.HIGH, page.shape
        found += [frame[100, 100].mean() for frame in watch.cut(page)]
    assert np.allclose(found, [10 * (2 + k) for k in range(1, 9)], atol=3), found
    before = table.hands.steps
    assert "at most 12" in refused(table.client, "wait", seconds=10, every=0.5)
    assert "every 0.5 to 5" in refused(table.client, "wait", seconds=1, every=0.1)
    assert table.hands.steps == before


class Along:
    """What a variant of a task does during an episode: here it only takes notes."""

    def __init__(self):
        self.thoughts = []

    def thought(self, seconds) -> None:
        self.thoughts.append(seconds)

    def noted(self) -> dict:
        return {"thoughts": len(self.thoughts)}


def only_thinking_counts_as_the_time_of_an_agent() -> None:
    table = Table(world=Slow({}))
    table.client.ask("tools/list")
    time.sleep(0.6)
    begin = time.time()
    table.client.call("wait", seconds=2)
    assert time.time() - begin > 2.4 and 0.5 < table.desk.thinking() < 0.9, (time.time() - begin, table.desk.thinking())
    table.client.call("done", report="")
    table.thread.join(5)
    assert 0.5 < table.end["thinking_seconds"] < 0.9, table.end


def a_silent_moment_ends_nothing() -> None:
    """The loop that watches an agent: a simulator that is too busy to answer is no reason to stop anybody. The end of
    the episode is one, and so is too much thinking."""
    closed, open_, silent = {"open": False, "thought": 5.0}, {"open": True, "thought": 5.0}, {}

    def watched(answers: list[dict], seconds: float, minutes: float = 1.0) -> tuple[dict, float]:
        given = argparse.Namespace(minutes=minutes, calls=9, together=1)
        with tempfile.TemporaryDirectory() as folder:
            job = Job(0, Path(folder), "claude", "model", "high")
            session = runner.Session(given, "push_T_two_targets", [0], Jobs([job], 1), Path(folder))
            told = iter(answers)
            ways = {"start": lambda *_: ["sleep", str(seconds)], "limits": lambda *_: {}, "strangers": lambda _: []}
            ways |= {"status": lambda *_: next(told, answers[-1]), "LAST_WORDS": 0.5}
            with patch.multiple(runner, **ways):
                begin = time.time()
                about = session.let_play(1, "", job, [])
                return about, time.time() - begin

    about, took = watched([open_, silent, silent, open_, closed], 4.5)  # its last word comes in the time it has for it
    assert took > 3.5 and "agent_error" not in about and not about["broke"], (took, about)
    about, took = watched([open_, closed], 30)
    assert took < 6 and not about["broke"], (took, about)  # the episode was over and the program did not end
    about, took = watched([{"open": True, "thought": 61.0}], 30)
    assert took < 4 and "1 minutes of thinking" in about["agent_error"] and not about["broke"], (took, about)
    usual, own = (with_limits(argparse.Namespace(calls=calls, minutes=0), "push_T_two_targets") for calls in (0, 7))
    assert (usual.calls, usual.minutes, own.calls) == (200, 120, 7)
    about, took = watched([{"open": True, "thought": 0.0}], 30, minutes=0.03)  # it never asked for the tools
    assert took < 5 and "agent_error" in about, (took, about)


def the_youngest_simulator_gives_way() -> None:
    """Two simulators of ours run, and two are allowed. Another project starts one: the younger of ours ends, and only
    that one. A moment with three, as when one ends while another starts, does not count."""
    others, given = [], argparse.Namespace(minutes=1, calls=9, together=1)

    def running() -> list[int]:
        return [*others, *(k for k, session in enumerate(sessions) if not session.over.is_set())]

    with tempfile.TemporaryDirectory() as folder:
        sessions = [runner.Session(given, "push_T_two_targets", [0], Jobs([]), Path(folder) / name) for name in "ab"]
        ways = {"WATCH": 0.1, "simulators": running, "room": lambda **_: True}
        with patch.multiple(runner, **ways), patch.dict(os.environ, SIMULATORS_AT_ONCE="2"):
            for session in sessions:
                session.out.mkdir()
                (session.out / "log.txt").touch()
                threading.Thread(target=session.give_way, daemon=True).start()
                threading.Thread(target=lambda s=session: s.hung.wait() and time.sleep(0.3) or s.over.set()).start()
                time.sleep(0.7)
            assert runner.RUNNING == sessions and not any(session.hung.is_set() for session in sessions)
            others.append(-1)
            time.sleep(0.05)
            others.clear()
            time.sleep(0.4)
            assert not any(session.hung.is_set() for session in sessions), "a moment does not count"
            others.append(-1)
            time.sleep(1.2)
            assert [session.hung.is_set() for session in sessions] == [False, True], "the younger one has to go"
            sessions[0].hung.set()
            time.sleep(0.6)
            assert not runner.RUNNING


def something_goes_along_with_an_episode() -> None:
    along = Along()
    table = Table(along=along)
    time.sleep(1.2)  # nobody has asked for the tools yet, so nobody thinks
    table.client.ask("tools/list")
    table.client.call("look")
    time.sleep(1.0)
    table.client.call("wait", seconds=2)
    first, second = along.thoughts
    assert first < 0.9 <= second < 1.6, along.thoughts
    log = table.log()
    assert [entry["thoughts"] for entry in log] == [1, 2] and [entry["robot"] for entry in log] == [0, 2], log
    assert set(log[0]["views"]) == set(CAMERAS) and log[0]["views"]["head"][0] > 0, log[0]


def a_record_and_a_log_fit_together() -> None:
    """Antigravity: a refused call is in the record too, one that its program did not understand never got to the robot,
    and only what the model opens has been looked at. What it reports after the end belongs to its words."""

    def step(number, state="DONE", **about):
        return json.dumps({"event": "step_update", "step_update": {"step_index": number, "state": state, **about}})

    path = agents.AGY_PICTURES + "/1/.system_generated/steps/{}/media_{}.jpg"
    lines = [step(1, tool_name="mcp_robot_look"), step(2, step_type="agent_response", text_delta="I see.")]
    lines += [step(3, "ERROR", tool_name="mcp_robot_move"), step(4, step_type="agent_response", text_delta="Again.")]
    lines += [step(5, "ERROR", tool_name="mcp_robot_grip", tool_info={"parameters": {"hand=left": 0}})]
    lines += [step(6, tool_name="mcp_robot_grip", tool_info={"parameters": {"hand": "left"}})]
    picture = {"parameters": {"Path": path.format(6, 1)}}
    lines += [step(7, tool_name="read_file", tool_info=picture)]
    lines += [step(8, "ERROR", tool_name="mcp_robot_done", tool_info={"parameters": {"report": "Ready."}})]
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        (folder / "agent.jsonl").write_text("\n".join(lines))
        (folder / "result.json").write_text(json.dumps({"agent": "antigravity"}))
        calls = [{"call": number + 1, "tool": tool} for number, tool in enumerate(("look", "move", "grip"))]
        calls[2]["arguments"] = {"hand": "left"}
        (folder / "calls.jsonl").write_text("\n".join(map(json.dumps, calls)))
        told = [entry.get("tool") or entry["text"] for entry in story(folder)]
        assert told == ["look", "I see.", "move", "Again.", "grip", "Ready."], told
        assert opened(folder / "agent.jsonl", "antigravity") == {(3, 1)}


def every_tool_of_an_episode_is_handed_over() -> None:
    names = [tool["name"] for tool in tools(1)]
    for name in ("codex", "antigravity"):  # Claude Code may use whatever the server lists
        if agents.AGENTS[name].program() is not None:
            with tempfile.TemporaryDirectory() as work:
                command = agents.start(name, "http://127.0.0.1:1/mcp", "", "", "", Path(work), names)
                told = " ".join([*command, *(file.read_text() for file in Path(work).iterdir())])
                assert "reset_scene" in told, name


def the_server_speaks_mcp() -> None:
    table = Table()
    listed = table.client.ask("tools/list")["tools"]
    assert [tool["name"] for tool in listed] == [tool["name"] for tool in TOOLS]
    assert table.client.ask("ping") == {}
    assert table.client.send({"jsonrpc": "2.0", "method": "notifications/cancelled"}) == b""
    assert json.loads(urlopen(table.url + "/status").read())["open"] is True
    for head in ({"Origin": "http://example.com"}, {"Host": "example.com"}):
        try:
            urlopen(Request(table.url + "/mcp", b"{}", head))
        except HTTPError as error:
            assert error.code == 403
        else:
            raise AssertionError(f"a request with {head} was let in")


def a_frozen_simulator_ends() -> None:
    """It writes where it hangs and ends, so that its episodes are played again at once. A working one goes on."""
    script = """
import sys, threading, time
from src.agent_eval.floor import Floor, watchdog
floor, alive = Floor(lambda commands: None), watchdog(sys.argv[1], 1.5)
def player():
    for _ in range(4):
        floor.ask(lambda: time.sleep(0.6))
    print("still there", flush=True)
    floor.ask(threading.Event().wait)
threading.Thread(target=player, daemon=True).start()
floor.serve(alive=alive)
"""
    with tempfile.TemporaryDirectory() as folder:
        where = Path(folder) / "frozen.txt"
        ended = subprocess.run([sys.executable, "-c", script, str(where)], capture_output=True, text=True, timeout=30)
        assert ended.returncode == 1 and ended.stdout.strip() == "still there", ended
        assert "in serve" in where.read_text() and "in player" in where.read_text(), where.read_text()


def many_may_call_at_once() -> None:
    """Twenty players ask for their scenes in the moment in which the simulator is ready. Nobody may be turned away."""
    with Http(("127.0.0.1", 0), BaseHTTPRequestHandler) as door:  # nobody answers yet
        callers = [socket.create_connection(door.server_address, timeout=2) for _ in range(60)]
        for caller in callers:
            caller.close()


def late_calls_do_not_reach_the_next_episode() -> None:
    table = Table()  # its episode has the number 0
    late, own = Client(table.url + "/mcp/7"), Client(table.url + "/mcp/0")
    assert OVER in late.call("wait", seconds=1)[0]
    urlopen(Request(table.url + "/finish/7", b"", method="POST")).read()
    assert OVER not in own.call("wait", seconds=1)[0]
    assert OVER in own.call("done", report="")[0]
    assert table.over()["calls"] == 2


def several_scenes_move_together() -> None:
    """Three robots in one simulator: nobody waits for an agent that thinks, and those that move do so in one step."""
    steps, inside, asked, seated, back = [], [], [], threading.Barrier(3), threading.Barrier(2)
    floor = Floor(lambda commands: (steps.append(sorted(commands)), inside.append(threading.current_thread().name)))

    class Shared(Paper):
        def __init__(self, index):
            super().__init__({})
            self.index = index

        def command(self, action):
            super().command(action)
            floor.command(self.index, action)

    def episode(index, seconds, thinks):
        floor.begin(index)
        hands = Hands(Shared(index))
        seated.wait()  # on a busy machine a thread may start long after the others
        with floor.away(index):
            time.sleep(thinks)
        if not thinks:
            back.wait()
        asked.append(floor.ask(lambda: threading.current_thread().name))
        hands.wait(seconds)
        floor.end(index)

    threads = [threading.Thread(target=episode, args=given) for given in ((0, 2, 0.0), (1, 2, 0.0), (2, 1, 1.0))]
    ending = threading.Thread(target=lambda: ([thread.join() for thread in threads], floor.leave()))
    for thread in (*threads, ending):
        thread.start()
    floor.serve()
    assert set(inside) == set(asked) == {threading.current_thread().name}, "only one thread may touch the simulator"
    alone = [step for step in steps if step != [0, 1] and step != [2]]
    assert len(steps) <= 80 and len(alone) < 12, (len(steps), alone[:5])

    failing = Floor(lambda commands: 1 / 0, lambda: 1 / 0)
    outcome = []

    def unlucky():
        failing.begin(0)
        ways = (lambda: failing.ask(lambda: [][1]), lambda: failing.command(0, {}), lambda: failing.picture(0, dict))
        for act in ways:
            try:
                act()
            except (IndexError, ZeroDivisionError) as error:
                outcome.append(type(error).__name__)
        failing.end(0)
        failing.leave()

    threading.Thread(target=unlucky).start()
    failing.serve()
    assert outcome == ["IndexError", "ZeroDivisionError", "ZeroDivisionError"], outcome


def nobody_stands_still_for_a_picture() -> None:
    """A scene that wants a picture rests until the cameras were rendered often enough. Meanwhile the others move, and
    what is rendered for their films counts. If nobody moves, all who wait share what is rendered for them."""
    moved, rendered = [], []

    def step(commands):
        if film := len(moved) % 4 == 0:
            rendered.append("film")
        moved.append(sorted(commands))
        return film

    floor = Floor(step, lambda: rendered.append("picture"), 3)
    seen, seated = {}, threading.Barrier(3)

    def episode(index, commands):
        floor.begin(index)
        seated.wait()
        for _ in range(commands):
            floor.command(index, {})
        seen[index] = floor.picture(index, lambda: (len(moved), len(rendered), threading.current_thread().name))
        floor.command(index, {})
        seen[index] += (floor.picture(index, lambda: len(rendered)),)
        floor.end(index)

    threads = [threading.Thread(target=episode, args=given) for given in ((0, 0), (1, 0), (2, 40))]
    ending = threading.Thread(target=lambda: ([thread.join() for thread in threads], floor.leave()))
    for thread in (*threads, ending):
        thread.start()
    floor.serve()
    for index in (0, 1):
        steps, count, where, _ = seen[index]
        assert steps <= 13 and count <= 6 and where == threading.current_thread().name, seen
    alone = rendered.count("picture")  # 6 for the last two pictures, more if this machine is slow
    assert [2] in moved and alone <= 9, (rendered, moved)
    assert seen[2][1] >= 3 and seen[2][3] == len(rendered), (seen, len(rendered))


def every_episode_finds_its_scene() -> None:
    """The runner's list: whose plan is used up plays nothing more, and nobody plays more at a time than allowed."""
    folder = Path("/nowhere")
    jobs = [Job(seed, folder, agent) for seed in (0, 1) for agent in ("claude", "codex", "codex")]
    seeds = [job.seed for job in jobs]
    assert side_by_side(seeds, 10) == [0, 0, 0, 1, 1, 1] and side_by_side(seeds, 2) == [0, 1]
    queue = Jobs(jobs, together=1, tired={"claude": time.time() + 60})
    first = queue.next(0)
    assert first.agent == "codex" and len(queue.open) == 5
    found = []
    waiting = threading.Thread(target=lambda: found.append(queue.next(1)))
    waiting.start()
    time.sleep(0.3)
    assert not found, "a second episode of the same agent was given out"
    queue.played(first)
    waiting.join(6)
    assert found[0].agent == "codex" and found[0].seed == 1
    queue.played(found[0])
    queue.played(queue.next(0)), queue.played(queue.next(1))
    assert queue.next(0) is None and [job.agent for job in queue.open] == ["claude", "claude"]
    queue = Jobs([Job(0, folder, "codex"), Job(1, folder, "claude")], tired={"claude": time.time() + 1.5})
    assert queue.next(0).agent == "codex" and queue.next(0) is None
    begin = time.time()  # the scene waits for the tired one, because somebody still plays
    queue.turn.wait = lambda seconds, wait=queue.turn.wait: wait(min(seconds, 0.1))
    assert queue.next(1).agent == "claude" and time.time() - begin > 1
    queue = Jobs([Job(0, folder, agent) for agent in ("claude", "codex") * 3], few={"claude": 1})
    assert sorted(queue.next(0).agent for _ in range(4)) == ["claude", "codex", "codex", "codex"]


def some_scenes_come_first() -> None:
    """An agent whose plan is small plays the same few scenes of every task before its others. Nobody waits for it."""
    jobs = [Job(seed, Path("/nowhere"), agent) for seed in range(4) for agent in ("claude", "codex")]
    queue, found = Jobs(jobs, first={"claude": [0, 1]}), []
    assert [queue.next(seed).agent for seed in (3, 2)] == ["codex", "codex"]
    waiting = threading.Thread(target=lambda: found.append(queue.next(3)))
    waiting.start()
    time.sleep(0.3)
    assert not found, "a later scene was given out while an earlier one is still to be begun"
    assert [queue.next(seed).agent for seed in (0, 1)] == ["claude", "claude"]
    waiting.join(6)
    assert found[0].agent == "claude" and found[0].seed == 3
    given = argparse.Namespace(agents=["claude", "codex"], variants=[""], effort="high", only={"claude": [1, 2]})
    jobs = campaign.Plan(given, ["one"], Path("/nowhere")).jobs("one", "0-3")
    assert [(job.seed, job.agent) for job in jobs] == [
        (0, "codex"),
        *((s, a) for s in (1, 2) for a in given.agents),
        (3, "codex"),
    ]


def the_campaign_leaves_nothing_out() -> None:
    """Two simulators work off a list. One agent's plan is used up at first, and a third of the episodes have to be
    played twice. In the end each has one result, and no task was ever in both simulators."""
    given = argparse.Namespace(agents=["claude", "codex"], variants=["", "other"], rounds=["0-1", "2-4"])
    given.effort, playing, most, tries, lock = "high", set(), [0], {}, threading.Lock()

    def simulator(args, task, jobs, out, tired) -> list:
        with lock:
            assert task not in playing, f"{task} is in two simulators"
            playing.add(task)
            most[0] = max(most[0], len(playing))
        able = [job for job in jobs if tired.get(job.agent, 0) < time.time()]
        assert able, "a simulator for agents whose plan is used up"
        for job in able:
            tries[job.name] = tries.get(job.name, 0) + 1
            if len(tries) % 3 or tries[job.name] > 1:
                job.folder.mkdir(parents=True, exist_ok=True)
                (job.folder / "result.json").write_text(json.dumps(job.more))
        time.sleep(0.05)
        with lock:
            playing.discard(task)
        return []

    with tempfile.TemporaryDirectory() as folder:
        given.after = {"claude": time.time() + 1.0}
        plan = campaign.Plan(given, ["one", "two", "three"], Path(folder), simulator, pause=0.05)
        lanes = [threading.Thread(target=plan.lane) for _ in range(2)]
        for lane in lanes:
            lane.start()
        for lane in lanes:
            lane.join(60)
        found = sorted(str(path.relative_to(folder)) for path in Path(folder).glob("*/*/*/result.json"))
        assert len(found) == 3 * 2 * 2 * 5 and most[0] == 2, (len(found), most)
        other = [path for path in found if json.loads((Path(folder) / path).read_text()) == {"variant": "other"}]
        assert other == [path for path in found if "_high_other/" in path] and len(other) == 30
        given.after, given.leave, given.rounds = {"claude": time.time() + 999}, 10, ["5"]
        campaign.Plan(given, ["one"], Path(folder), simulator, pause=0.05).lane()
        played = [str(path) for path in Path(folder).glob("one/*/seed5_0/*")]
        assert len(played) == 2 and all("codex" in path for path in played), played
    for hours in (-11, -1, 1, 11):  # a time of day means the nearest such moment
        moment = (time.time() + 3600 * hours) // 60 * 60
        assert campaign.clock(time.strftime("%H:%M", time.localtime(moment))) == moment, hours


def a_used_up_plan_is_noticed() -> None:
    def told(**about):
        return json.dumps({"type": "rate_limit_event", "rate_limit_info": about})

    def windows(five, seven):
        return {
            "five_hour": {"utilization": five, "resetsAt": 5e9},
            "seven_day": {"utilization": seven, "resetsAt": 6e9},
        }

    def limits(name, text):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "agent.jsonl").write_text(text)
            return agents.limits(name, Path(folder) / "agent.jsonl")

    some = told(unifiedWindows=windows(0.2, 0.3)) + "\n"
    assert limits("claude", some + '{"type": "rate_limit_event", "rate') == {
        "usage": {"five_hour": 0.2, "seven_day": 0.3}
    }
    assert limits("claude", some + told(unifiedWindows=windows(0.95, 0.3)))["until"] == 5e9 + 60
    assert limits("claude", some + told(unifiedWindows=windows(1.0, 0.3), isUsingOverage=True))["cut"]
    assert limits("claude", some + told(unifiedWindows=windows(1.0, 0.3), status="rejected", resetsAt=5e9))["cut"]
    refused = limits("codex", '{"type": "error", "message": "You have hit your usage limit."}')
    for words, seconds in {"Resets in 1h40m21s.": 6021, "Try again in 2 days 3 hours 4 minutes.": 183840}.items():
        refused_until = limits("antigravity", f"error: Individual quota reached. {words}\n")["until"]
        assert abs(refused_until - time.time() - seconds - 60) < 5, words
    picture = "k3PhOzlBMIlt3HoMr" * 20 + "nqUOTAVuVA7HDfka7o2d8U" * 20
    assert limits("codex", json.dumps({"type": "item.completed", "item": {"error": None, "data": picture}})) == {}
    assert refused["cut"] and refused["until"] > time.time() + 600
    assert (
        limits("codex", '{"type": "item.completed", "item": {"text": "The rate limit of the valve is reached."}}') == {}
    )


def the_sandbox_hides_the_repository() -> None:
    """Whatever the programs of the agents may allow, there is nothing to read where they run."""
    for name in agents.AGENTS:
        if agents.AGENTS[name].program() is None:
            continue
        own = agents.HOME / agents.AGENTS[name].needs
        folders = [str(own / folder) for folder in agents.AGENTS[name].hidden if (own / folder).is_dir()]
        with tempfile.TemporaryDirectory() as work:
            command = agents.start(name, "http://127.0.0.1:1/mcp", "", "", "", Path(work))
            command = command[: command.index("--") + 1]
            found = subprocess.run([*command, "ls", "-A", str(agents.ROOT)], capture_output=True, text=True)
            assert found.returncode != 0 and not found.stdout, f"{name} finds the repository"
            for folder in ["/tmp", *folders]:
                found = subprocess.run([*command, "ls", "-A", folder], capture_output=True, text=True, check=True)
                assert not found.stdout, f"{name} finds {found.stdout.split()[:3]} in {folder}"


def other_tools_are_noticed() -> None:
    def claude(name):
        return {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name}]}}

    def codex(**item):
        return {"type": "item.completed", "item": item}

    def agy(name, error="", **parameters):
        about = {"parameters": parameters, "error": {"message": error}}
        return {
            "event": "step_update",
            "step_update": {"step_index": next(steps), "tool_name": name, "tool_info": about},
        }

    steps = count()

    fair = [
        claude("mcp__robot__look"),
        claude("mcp__robot__reset_scene"),
        codex(type="mcp_tool_call", server="robot", tool="move"),
        agy("mcp_robot_grip"),
    ]
    fair += [agy("update_steps"), agy("run_command", error="permission check failed for command")]
    fair += [codex(type="agent_message", text="done"), agy("read_file", Path=agents.AGY_PICTURES + "/1/media_0.jpg")]
    foul = [claude("Bash"), codex(type="command_execution", command="ls"), codex(type="web_search", query="kata")]
    foul += [agy("search_web"), agy("read_file", Path="/etc/passwd")]
    foul += [codex(type="mcp_tool_call", server="files", tool="look")]
    with tempfile.TemporaryDirectory() as folder:
        record = Path(folder) / "agent.jsonl"
        record.write_text("not json\n" + "\n".join(map(json.dumps, fair)))
        assert agents.strangers(record) == []
        record.write_text("\n".join(map(json.dumps, fair + foul)))
        found = agents.strangers(record)
        assert found == ["Bash", "command_execution", "files:look", "read_file", "search_web", "web_search"], found


def script_through_the_tools(pilot: str) -> None:
    table = Table(world=Paper(layouts.sample(pilot, 0)), resets=int(pilot.startswith("pour")))
    script = play(table.url + "/mcp", pilot, 0)
    end = table.over()
    assert end["ended"] == "done" and not end["refused"], end
    assert all(map(table.hands.at_home, arm.BASE))
    direct, served = (np.array([[p["left"], p["right"]] for p in h.world.log]) for h in (script, table.hands))
    for side in range(2):
        for place in direct[::25, side]:  # where the script has a hand once a second
            gap = np.linalg.norm(served[:, side] - place, axis=1).min()
            assert gap < 0.02, f"the hand never came within {100 * gap:.1f} cm of {place.round(3)}"


def water_through_the_tools(script: str) -> None:
    """In the simulator the first mug ran over as long as the script knew no more than its own estimate."""
    pilot, told = "pour_liquid_into_cup_to_level", script == "told"
    scene = layouts.sample(pilot, 0)
    world = Bar(scene)
    miss = min(layouts.misses(scene).values())
    gauge = (lambda: {mug: world.level(mug) for mug in ("mug_a", "mug_b")}) if told else None
    table = Table(world=world, gauge=gauge, resets=1)
    play(table.url + "/mcp", pilot, 0)
    assert table.over()["ended"] == "done"
    assert all((GAUGE in entry["answer"]) == told for entry in table.log() if entry["tool"] != "done")
    off = 1000 * (world.level("mug_a") - layouts.line_of(scene))
    assert abs(off) < 500 * miss + 1.5 if told else off > 2, f"the first mug is {off:.1f} mm off its line"


CHECKS = [angles_come_back, moves_go_where_they_say, hands_keep_to_the_speed, the_script_keeps_its_pace]
CHECKS += [nonsense_moves_nothing, pixels_become_points, episodes_end, thinking_and_moving_use_up_the_time]
CHECKS += [arms_may_come_back_when_the_time_is_up, a_scene_is_reset_once]
CHECKS += [
    the_server_speaks_mcp,
    many_may_call_at_once,
    a_frozen_simulator_ends,
    late_calls_do_not_reach_the_next_episode,
]
CHECKS += [several_scenes_move_together, nobody_stands_still_for_a_picture, every_episode_finds_its_scene]
CHECKS += [a_used_up_plan_is_noticed]
CHECKS += [the_campaign_leaves_nothing_out, some_scenes_come_first]
CHECKS += [the_sandbox_hides_the_repository, other_tools_are_noticed, every_tool_of_an_episode_is_handed_over]
CHECKS += [only_thinking_counts_as_the_time_of_an_agent, a_silent_moment_ends_nothing]
CHECKS += [the_youngest_simulator_gives_way]
CHECKS += [a_wait_can_be_watched, something_goes_along_with_an_episode, a_record_and_a_log_fit_together]


def attempt(job) -> tuple[str, str]:
    check, arguments = job
    name = " ".join([check.__name__, *arguments])
    try:
        check(*arguments)
    except Exception as error:
        return name, f"{type(error).__name__}: {error}"
    return name, ""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scripts", default="align_blocks_tri_plane,push_T_two_targets", help="pilots, or all")
    args = parser.parse_args()
    pilots = list(layouts.PILOTS) if args.scripts == "all" else args.scripts.split(",")
    jobs = [(check, ()) for check in CHECKS] + [(script_through_the_tools, (pilot,)) for pilot in pilots]
    if "pour_liquid_into_cup_to_level" in pilots:
        jobs += [(water_through_the_tools, (script,)) for script in ("told", "untold")]
    failed = 0
    with ProcessPoolExecutor(6) as pool:
        for name, problem in pool.map(attempt, jobs):
            failed += bool(problem)
            print(f"{'FAIL' if problem else 'ok  '} {name} {problem}", flush=True)
    print(f"{len(jobs) - failed} of {len(jobs)} checks passed")
    return int(failed > 0)


if __name__ == "__main__":
    sys.exit(main())
