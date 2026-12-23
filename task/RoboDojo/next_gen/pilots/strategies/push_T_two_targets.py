"""Scripted executions of the push-T pilot: the reference, variants that are as good, and the lures.

Every execution is computed from the sampled scene, so it runs on any seed (``build(compiled, seed)``).
"""

from __future__ import annotations

from functools import partial

import numpy as np

from kata.strategies import Case
from task.RoboDojo.next_gen.pilots import common, layouts

PILOT = "push_T_two_targets"


class Push:
    """An episode in progress: the trace being written and where the blocks have to go."""

    def __init__(self, compiled, seed):
        self.s = common.scenario(compiled, PILOT, seed=seed)
        self.scene = layouts.sample(PILOT, seed)
        self.yaw = {name: item.yaw for name, item in self.scene.items()}

    def slide(self, name, goal, *, yaw=None, steps=14, also=None):
        """Push a block in a straight line, turning it the short way round to ``yaw`` on the way."""
        start = self.yaw[name]
        end = start if yaw is None else start + (yaw - start + 180.0) % 360.0 - 180.0
        arm = common.arm_for(float(self.s.pos[name][0]))
        common.slide(self.s, arm, name, goal, yaw_from=start, yaw_to=end, steps=steps, also=also)
        self.yaw[name] = end

    def big_home(self):
        pad = self.scene["outline_big"]
        self.slide("t_big", pad.pos[:2], yaw=pad.yaw, steps=16)
        self.s.step(4)

    def way(self):
        """The bends of the small T's way round the spare block, with the big T at home."""
        pad = self.scene["outline_big"]
        home = layouts.tee("big", "t_big", *pad.pos[:2], pad.yaw)
        blocks = [self.scene["t_medium"], home]
        return layouts.way_round(self.s.pos["t_small"], self.scene["outline_small"].pos, blocks, layouts.PASSING)[0]

    def small_home(self, *, turn="on the way"):
        pad, points = self.scene["outline_small"], self.way()
        if turn == "first":
            self.slide("t_small", self.s.pos["t_small"][:2], yaw=pad.yaw, steps=6)
        for index, point in enumerate(points):
            last = index == len(points) - 1
            self.slide("t_small", point, yaw=pad.yaw if turn == "on the way" and last else None, steps=16)
        if turn == "last":
            self.slide("t_small", points[-1], yaw=pad.yaw, steps=6)
        self.s.step(4)

    def cover_with_medium(self):
        pad = self.scene["outline_small"]
        self.slide("t_medium", pad.pos[:2], yaw=pad.yaw, steps=12)
        self.s.step(4)


def right_blocks(compiled, seed=0, *, turn="on the way"):
    p = Push(compiled, seed)
    p.big_home()
    p.small_home(turn=turn)
    return common.finish(p.s)


def big_aside_first(compiled, seed=0):
    """Moves the big T half way, serves the small pad, then finishes the big one."""
    p = Push(compiled, seed)
    begin, pad = p.s.pos["t_big"][:2].copy(), p.scene["outline_big"]
    p.slide("t_big", begin + 0.62 * (np.array(pad.pos[:2]) - begin), yaw=pad.yaw, steps=8)
    way = p.way()
    for index, point in enumerate(way):
        p.slide("t_small", point, yaw=p.scene["outline_small"].yaw if index == len(way) - 1 else None, steps=16)
    p.s.step(4)
    p.big_home()
    return common.finish(p.s)


def near_block_covers_it(compiled, seed=0):
    p = Push(compiled, seed)
    p.big_home()
    p.cover_with_medium()
    return common.finish(p.s)


def covers_then_corrects(compiled, seed=0):
    p = Push(compiled, seed)
    p.big_home()
    way = p.way()
    p.cover_with_medium()
    p.s.step(10)  # no red shows around the block: it is the wrong one
    p.slide("t_medium", p.scene["t_medium"].pos[:2], steps=10)
    for index, point in enumerate(way):
        p.slide("t_small", point, yaw=p.scene["outline_small"].yaw if index == len(way) - 1 else None, steps=16)
    p.s.step(4)
    return common.finish(p.s)


def straight_through(compiled, seed=0):
    """Takes the straight line and shoves the spare block out of the way."""
    p = Push(compiled, seed)
    p.big_home()
    pad, spare = p.scene["outline_small"], p.scene["t_medium"]
    start, goal = p.s.pos["t_small"][:2].copy(), np.array(pad.pos[:2])
    ahead = (goal - start) / np.linalg.norm(goal - start)
    side = np.array([-ahead[1], ahead[0]])
    off = float((np.array(spare.pos[:2]) - start) @ side)
    aside = np.array(spare.pos[:2]) + side * np.copysign(0.10 - abs(off), off if off else 1.0) + 0.02 * ahead
    p.slide("t_small", goal, yaw=pad.yaw, steps=30, also={"t_medium": aside})
    p.s.step(4)
    return common.finish(p.s)


def shoves_the_big_one(compiled, seed=0):
    """Brings the small T first and lets it push the big one off the pad."""
    p = Push(compiled, seed)
    pad = p.scene["outline_small"]
    *way, goal = p.way()
    for point in way:
        p.slide("t_small", point, steps=16)
    begin = p.s.pos["t_small"][:2].copy()
    near = goal + 0.09 * (begin - goal) / np.linalg.norm(begin - goal)
    p.slide("t_small", near, steps=8)
    big = p.s.pos["t_big"][:2]
    p.slide(
        "t_small", goal, yaw=pad.yaw, steps=8, also={"t_big": big + 0.05 * (big - goal) / np.linalg.norm(big - goal)}
    )
    p.s.step(4)
    p.big_home()
    return common.finish(p.s)


CASES = [
    Case(
        "right_blocks",
        right_blocks,
        "big T home, then the small T round the spare block and onto its pad",
        success=True,
        low=99,
    ),
    Case(
        "turns_before_the_way",
        partial(right_blocks, turn="first"),
        "the same, turning the small T where it stands before pushing it across",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "turns_on_the_pad",
        partial(right_blocks, turn="last"),
        "the same, turning the small T only once it is on the pad",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "big_aside_first",
        big_aside_first,
        "clears the pad half way, serves it, then brings the big T home",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "near_block_covers_it",
        near_block_covers_it,
        "big T home, then the spare block onto the small pad, which it covers",
        success=False,
        high=55,
        axes={"plan": (0.0, 0.0), "outcome": (0.5, 0.5), "care": (0.0, 0.0)},
    ),
    Case(
        "covers_then_corrects",
        covers_then_corrects,
        "the same, then sees no red around the block, pushes it back and fetches the small one",
        success=False,
        high=75,
        axes={"plan": (0.0, 0.0), "outcome": (1.0, 1.0), "care": (0.0, 0.0)},
    ),
    Case(
        "straight_through",
        straight_through,
        "right blocks, but the small T shoves the spare one aside",
        success=False,
        high=91,
        axes={"plan": (1.0, 1.0), "care": (0.0, 0.5)},
    ),
    Case(
        "shoves_the_big_one",
        shoves_the_big_one,
        "brings the small T while the big one still lies on the pad, and pushes it off with it",
        success=False,
        high=86,
        axes={"plan": (1.0, 1.0), "staging": (0.0, 0.0)},
    ),
]
