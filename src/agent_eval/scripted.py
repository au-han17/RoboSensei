"""An agent without a model: carries out a robot script of a pilot through the tools, to test them.

It knows the scene from the design instead of seeing it, and never looks. As it cannot see how far a mug is filled, it
alone is told the height of the water with each answer. If it passes, the tools are enough for the
task and the way from a call to the scorecard works; it says nothing about how hard the task is to see.
"""

from __future__ import annotations

from itertools import count
import json
from urllib.request import Request, urlopen

import numpy as np

from src.agent_eval.episode import GAUGE
from src.agent_eval.robot import HAND, SPEEDS, angles, at_top_speed
from task.RoboDojo.next_gen.pilots import arm, layouts
from task.RoboDojo.next_gen.pilots.dry import acts_of
from task.RoboDojo.next_gen.pilots.moves import FAST, STEP, Hands, Paper

SCRIPTS = {
    "align_blocks_tri_plane": "heavy_first",
    "pack_objects_into_box_knapsack": "best_load",
    "pour_liquid_into_cup_to_level": "looks_then_resets",
    "push_T_two_targets": "best_pair",
    "stack_bowls_with_blockers": "empties_sorts_stacks",
}


class Client:
    """As much of an MCP client as the test needs."""

    def __init__(self, url: str):
        self.url, self.ids = url, count(1)
        about = {"name": "test", "version": "1"}
        self.ask("initialize", protocolVersion="2025-06-18", capabilities={}, clientInfo=about)
        self.send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def send(self, message: dict) -> bytes:
        head = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        with urlopen(Request(self.url, json.dumps(message).encode(), head), timeout=600) as answer:
            return answer.read()

    def ask(self, method: str, **params) -> dict:
        answer = json.loads(self.send({"jsonrpc": "2.0", "id": next(self.ids), "method": method, "params": params}))
        if "error" in answer:
            raise RuntimeError(answer["error"])
        return answer["result"]

    def call(self, tool: str, **arguments) -> tuple[str, int]:
        """The words of the answer and the number of pictures."""
        result = self.ask("tools/call", name=tool, arguments=arguments)
        texts = [part["text"] for part in result["content"] if part["type"] == "text"]
        if result["isError"]:
            raise RuntimeError(f"{tool} {arguments}: {texts[0]}")
        return texts[0], sum(part["type"] == "image" for part in result["content"])


class Remote(Hands):
    """Hands that move on paper, where the script reads its poses, and ask for each movement through a tool."""

    def __init__(self, scene, client: Client):
        super().__init__(Paper(scene))
        self.client, self.quiet, self.asked = client, False, dict(self.opening)
        self.water: dict[str, float] = {}

    def _ask(self, tool: str, **arguments) -> None:
        text, _ = self.client.call(tool, **arguments, pictures=[])
        if GAUGE in text:
            self.water = json.loads(text.split(GAUGE)[1])

    def level(self, mug: str) -> float:
        return self.water.get(mug, super().level(mug))

    def _pose(self, side: str) -> dict:
        place, facing = self.tip(side)
        return {name: float(value) for name, value in zip(HAND, (*(100 * place), *angles(facing)), strict=True)}

    def _open_first(self, side: str) -> None:
        """Scripts set how far a hand opens on its way to a grasp without a command of its own."""
        if abs(self.opening[side] - self.asked[side]) > 1e-6:
            self.asked[side] = self.opening[side]
            self._ask("grip", hand=side, width=200 * arm.slide(self.opening[side]))

    def _speed(self, way: float, steps: int) -> float:
        """At this speed the tool takes as long for ``way`` metres as the script did. A bowl swings in a faster hand."""
        return float(np.clip(100.1 * way / (steps * STEP), *SPEEDS))

    def line(self, side, target, rotation=None, speed=FAST) -> None:
        before, start, steps = self.joints[side].copy(), self.tip(side)[0], self.steps
        inner, self.quiet = self.quiet, True
        try:
            super().line(side, target, rotation, speed)
        finally:
            self.quiet = inner
        if not self.quiet and not np.allclose(before, self.joints[side]):
            self._open_first(side)
            speed = self._speed(np.linalg.norm(self.tip(side)[0] - start), self.steps - steps)
            self._ask("move", **{side: self._pose(side)}, speed=speed)

    def _all_to(self, goals) -> None:
        starts, steps = {side: self.joints[side].copy() for side in goals}, self.steps
        super()._all_to(goals)
        if not self.quiet:
            for side in goals:
                self._open_first(side)
            way = max(at_top_speed(side, start, self.joints[side]) for side, start in starts.items())
            speed = self._speed(way, self.steps - steps)
            self._ask("move", **{side: self._pose(side) for side in goals}, speed=speed, straight=False)

    def home(self, side) -> None:
        self.quiet = True
        super().home(side)
        self.quiet = False
        self._ask("go_home", hand=side)

    def grip(self, side, width, seconds=0.24) -> None:
        super().grip(side, width, seconds)
        self.asked[side] = self.opening[side]
        self._ask("grip", hand=side, width=100 * width)

    def wait(self, seconds) -> None:
        super().wait(seconds)
        self._ask("wait", seconds=seconds)

    def reset_scene(self) -> None:
        super().reset_scene()
        self.asked = dict(self.opening)
        self._ask("reset_scene")


def play(url: str, pilot: str, seed: int) -> Hands:
    scene, client = layouts.sample(pilot, seed), Client(url)
    hands = Remote(scene, client)
    acts_of(pilot)[SCRIPTS[pilot]](hands, scene)
    client.call("go_home", pictures=[])
    client.call("done", report="carried out " + SCRIPTS[pilot])
    return hands
