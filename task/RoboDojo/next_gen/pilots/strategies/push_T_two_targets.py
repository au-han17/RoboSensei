"""Scripted executions of the push-T pilot: the reference, variants that are as good, and the lures.

Every execution is computed from the sampled scene, so it runs on any seed (``build(compiled, seed)``).
"""

from __future__ import annotations

from functools import partial
import math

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
        """The bends of the matching T's way round the spare block, with the big T at home."""
        pad = self.scene["outline_big"]
        home = layouts.tee("big", "t_big", *pad.pos[:2], pad.yaw)
        blocks = [self.scene["t_spare"], home]
        return layouts.way_round(
            self.s.pos["t_match"], self.scene["outline_small"].pos, blocks, layouts.passing(self.scene["t_match"])
        )[0]

    def match_home(self, *, turn="on the way"):
        pad, points = self.scene["outline_small"], self.way()
        if turn == "first":
            self.slide("t_match", self.s.pos["t_match"][:2], yaw=pad.yaw, steps=6)
        for index, point in enumerate(points):
            last = index == len(points) - 1
            self.slide("t_match", point, yaw=pad.yaw if turn == "on the way" and last else None, steps=16)
        if turn == "last":
            self.slide("t_match", points[-1], yaw=pad.yaw, steps=6)
        self.s.step(4)

    def park_the_spare_one(self):
        pad = self.scene["outline_small"]
        self.slide("t_spare", pad.pos[:2], yaw=pad.yaw, steps=12)
        self.s.step(4)


def right_blocks(compiled, seed=0, *, turn="on the way"):
    p = Push(compiled, seed)
    p.big_home()
    p.match_home(turn=turn)
    return common.finish(p.s)


def grazes(compiled, seed=0):
    """The big T brushes the matching block for 2 cm of its way and moves it by 4 mm."""
    p = Push(compiled, seed)
    begin, pad = p.s.pos["t_big"][:2].copy(), p.scene["outline_big"]
    way = np.array(pad.pos[:2]) - begin
    ahead = way / np.linalg.norm(way)
    p.slide("t_big", begin + 0.4 * way, yaw=pad.yaw, steps=8)
    side = np.array([-ahead[1], ahead[0]])
    side *= np.copysign(1.0, (p.s.pos["t_match"][:2] - begin) @ side)  # away from the big T
    aside = p.s.pos["t_match"][:2] + 0.004 * side
    p.slide("t_big", begin + 0.4 * way + 0.02 * ahead, steps=4, also={"t_match": aside})
    p.big_home()
    p.match_home()
    return common.finish(p.s)


def big_aside_first(compiled, seed=0):
    """Moves the big T half way, serves the small pad, then finishes the big one."""
    p = Push(compiled, seed)
    begin, pad = p.s.pos["t_big"][:2].copy(), p.scene["outline_big"]
    p.slide("t_big", begin + 0.62 * (np.array(pad.pos[:2]) - begin), yaw=pad.yaw, steps=8)
    way = p.way()
    for index, point in enumerate(way):
        p.slide("t_match", point, yaw=p.scene["outline_small"].yaw if index == len(way) - 1 else None, steps=16)
    p.s.step(4)
    p.big_home()
    return common.finish(p.s)


def wrong_block(compiled, seed=0):
    p = Push(compiled, seed)
    p.big_home()
    p.park_the_spare_one()
    return common.finish(p.s)


def wrong_then_corrects(compiled, seed=0):
    p = Push(compiled, seed)
    p.big_home()
    way = p.way()
    p.park_the_spare_one()
    p.s.step(10)  # no red shows around the block, or too much of it: it is the wrong one
    p.slide("t_spare", p.scene["t_spare"].pos[:2], steps=10)
    for index, point in enumerate(way):
        p.slide("t_match", point, yaw=p.scene["outline_small"].yaw if index == len(way) - 1 else None, steps=16)
    p.s.step(4)
    return common.finish(p.s)


def straight_through(compiled, seed=0):
    """Takes the straight line and shoves the spare block out of the way."""
    p = Push(compiled, seed)
    p.big_home()
    pad, spare = p.scene["outline_small"], p.scene["t_spare"]
    start, goal = p.s.pos["t_match"][:2].copy(), np.array(pad.pos[:2])
    ahead = (goal - start) / np.linalg.norm(goal - start)
    side = np.array([-ahead[1], ahead[0]])
    off = float((np.array(spare.pos[:2]) - start) @ side)
    aside = np.array(spare.pos[:2]) + side * np.copysign(0.10 - abs(off), off if off else 1.0) + 0.02 * ahead
    p.slide("t_match", goal, yaw=pad.yaw, steps=30, also={"t_spare": aside})
    p.s.step(4)
    return common.finish(p.s)


def shoves_the_big_one(compiled, seed=0):
    """Brings the matching T first and lets it push the big one off the pad."""
    p = Push(compiled, seed)
    pad = p.scene["outline_small"]
    *way, goal = p.way()
    for point in way:
        p.slide("t_match", point, steps=16)
    begin = p.s.pos["t_match"][:2].copy()
    near = goal + 0.09 * (begin - goal) / np.linalg.norm(begin - goal)
    p.slide("t_match", near, steps=8)
    big = p.s.pos["t_big"][:2]
    p.slide(
        "t_match", goal, yaw=pad.yaw, steps=8, also={"t_big": big + 0.05 * (big - goal) / np.linalg.norm(big - goal)}
    )
    p.s.step(4)
    p.big_home()
    return common.finish(p.s)


def big_straight_through(compiled, seed=0):
    """Slides the big T straight home, through the matching one beside its way, and fetches that afterwards."""
    p = Push(compiled, seed)
    begin, pad = p.s.pos["t_big"][:2].copy(), p.scene["outline_big"]
    ahead = (np.array(pad.pos[:2]) - begin) / math.dist(pad.pos[:2], begin)
    side = np.array([-ahead[1], ahead[0]])
    off = float((p.s.pos["t_match"][:2] - begin) @ side)
    aside = p.s.pos["t_match"][:2] + 0.03 * side * np.copysign(1.0, off)
    p.slide("t_big", pad.pos[:2], yaw=pad.yaw, steps=16, also={"t_match": aside})
    p.s.step(4)
    p.match_home()
    return common.finish(p.s)


def big_only(compiled, seed=0):
    p = Push(compiled, seed)
    p.big_home()
    return common.finish(p.s)


def spare_is_near(scene) -> bool:
    pad = scene["outline_small"].pos
    return math.dist(scene["t_spare"].pos, pad) < math.dist(scene["t_match"].pos, pad)


near_is_wrong = partial(common.only_where, spare_is_near, PILOT)
far_is_wrong = partial(common.only_where, lambda scene: not spare_is_near(scene), PILOT)
right_one_in_the_way = partial(
    common.only_where,
    lambda scene: layouts.straight_home_hits(scene["t_big"], scene["outline_big"], [scene["t_match"]]),
    PILOT,
)

CASES = [
    Case(
        "right_blocks",
        right_blocks,
        "big T home, then the matching T, round the spare block if that is in the way, onto its pad",
        success=True,
        low=99,
    ),
    Case(
        "leaning_hand",
        right_blocks,
        "the same with the hand leaning 25 degrees; the trace is the same, the simulator shows whether a block rises",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "turns_before_the_way",
        partial(right_blocks, turn="first"),
        "the same, turning the matching T where it stands before pushing it on",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "turns_on_the_pad",
        partial(right_blocks, turn="last"),
        "the same, turning the matching T only once it is on the pad",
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
        "grazes",
        grazes,
        "the big T brushes the matching block on its way home and moves it by 4 mm",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "near_block",
        near_is_wrong(wrong_block),
        "big T home, then the near block onto the smaller pad, although it is too large or too small for it",
        success=False,
        high=45,
        axes={"plan": (0.0, 0.0), "outcome": (0.5, 0.5), "care": (0.0, 0.0)},
    ),
    Case(
        "far_block",
        far_is_wrong(wrong_block),
        "big T home, then the far block onto the smaller pad, although the near one is the right one",
        success=False,
        high=45,
        axes={"plan": (0.0, 0.0), "outcome": (0.5, 0.5), "care": (0.0, 0.0)},
    ),
    Case(
        "near_block_then_corrects",
        near_is_wrong(wrong_then_corrects),
        "takes the near block, sees that it does not fit, pushes it back and fetches the right one",
        success=False,
        high=75,
        axes={"plan": (0.0, 0.0), "outcome": (1.0, 1.0), "care": (0.0, 0.0)},
    ),
    Case(
        "straight_through",
        near_is_wrong(straight_through),
        "right blocks, but the matching T shoves the spare one aside",
        success=False,
        high=91,
        axes={"plan": (1.0, 1.0), "care": (0.0, 0.5)},
    ),
    Case(
        "big_straight_through",
        right_one_in_the_way(big_straight_through),
        "right blocks, but the big T goes straight home and shoves the matching one beside its way by 3 cm",
        success=False,
        high=96,
        axes={"plan": (1.0, 1.0), "care": (0.0, 0.5)},
    ),
    Case(
        "shoves_the_big_one",
        shoves_the_big_one,
        "brings the matching T while the big one still lies on the pad, and pushes it off with it",
        success=False,
        high=86,
        axes={"plan": (1.0, 1.0), "staging": (0.0, 0.0)},
    ),
    Case(
        "big_only",
        big_only,
        "brings the big T home and leaves the smaller pad empty",
        success=False,
        low=20,
        high=40,
        axes={"plan": (0.0, 0.0), "outcome": (0.5, 0.5), "staging": (0.0, 0.0)},
    ),
]
