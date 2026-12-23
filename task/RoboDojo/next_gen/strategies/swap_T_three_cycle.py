"""Scripted episodes for swap_T_three_cycle.

The blocks lie in a row at x = -0.20, 0.00 and 0.20, turned to 0.4, -0.9 and 1.7 rad (the spec randomises
the headings; its nominal layout has none). t0 goes to where t1 lay, t1 to where t2 lay and t2, the
right-most, to where t0 lay, each with the heading of the block it replaces.
"""

import numpy as np

from env.process_eval.geometry import quat_yaw, yaw_to_quat
from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

HEADING = {"t0": 0.4, "t1": -0.9, "t2": 1.7}
REPLACES = {"t0": "t1", "t1": "t2", "t2": "t0"}
GRIP = np.array([0.0, 0.0, 0.10])
BEHIND = np.array([0.0, 0.10, 0.10])  # where a held block waits: behind a place and clear of the table
PARK = np.array([0.10, 0.12, 0.02])


class Table(Scenario):
    """The nominal layout with the three blocks turned."""

    def step(self, count=1, *, contacts=None):
        if not len(self.builder):  # the headings are there before the episode starts
            for name, yaw in HEADING.items():
                self.quat[name] = yaw_to_quat(yaw)
        super().step(count, contacts=contacts)


def _take(s, arm, block, reach=True):
    if reach:
        s.reach(arm, s.pos[block])
    s.holding[block] = arm
    s.step(contacts={(f"{arm}_gripper", block): 0.02})


def _carry(s, jobs, steps=14):
    """Move held blocks, both arms at once if need be. A job is (arm, block, goal, heading, lift)."""
    begin = {block: (s.pos[block].copy(), float(quat_yaw(s.quat[block]))) for _, block, *_ in jobs}
    touching = {(f"{arm}_gripper", block): 0.02 for arm, block, *_ in jobs}
    for index in range(1, steps + 1):
        alpha = index / steps
        for arm, block, goal, heading, lift in jobs:
            start, turn = begin[block]
            swing = (heading - turn + np.pi) % (2 * np.pi) - np.pi
            s.pos[block] = start + alpha * (goal - start) + [0.0, 0.0, lift * np.sin(np.pi * alpha)]
            s.quat[block] = yaw_to_quat(turn + alpha * swing)
            s.pos[f"{arm}_ee"] = s.pos[block] + GRIP
        s.step(contacts=touching)


def _let_go(s, arm, block, place, heading):
    """Open the hand. A block released above the table falls; one released off its place is pushed there."""
    s.holding.pop(block)
    if s.pos[block][2] > place[2] + 1e-6:
        s.pos[block] = np.array([*s.pos[block][:2], place[2]])
        s.step(contacts={(block, "table"): 0.7})
    s.step(2)
    begin, turn = s.pos[block].copy(), float(quat_yaw(s.quat[block]))
    if np.linalg.norm(place - begin) < 1e-6 and abs(heading - turn) < 1e-6:
        return
    for index in range(1, 7):  # the closed gripper pushes it the rest of the way: no second grasp
        s.pos[block] = begin + index / 6 * (place - begin)
        s.quat[block] = yaw_to_quat(turn + index / 6 * (heading - turn))
        s.pos[f"{arm}_ee"] = s.pos[block] + [0.0, 0.0, 0.04]
        s.step(contacts={(f"{arm}_gripper", block): 0.05})
    s.step(2)


def _play(compiled, plan="hold", short=0.0, twist=0.0, drop=0.0, turn=True, wide=0.0):
    """``short``/``twist``: every block is first put down that far before its place and that much turned.
    ``drop``: height from which the blocks are let go. ``turn``: whether the remembered headings are used.
    ``wide``: how far towards the back of the table the left arm swings out on each carry."""
    s = Table(compiled)
    s.step(4)
    place = {block: s.pos[REPLACES[block]].copy() for block in HEADING}
    heading = {block: HEADING[REPLACES[block]] if turn else HEADING[block] for block in HEADING}
    first = {}
    for block in HEADING:
        way = place[block] - s.pos[block]
        first[block] = place[block] - short * way / np.linalg.norm(way) + [0.0, 0.0, drop]

    def put(arm, block, with_job=None):
        if wide:
            out = (s.pos[block] + place[block]) / 2 + [0.0, wide, 0.08]
            _carry(s, [(arm, block, out, heading[block], 0.0)], 8)
        _carry(s, [(arm, block, first[block], heading[block] + twist, 0.08), *([with_job] if with_job else [])])
        _let_go(s, arm, block, place[block], heading[block])

    if plan == "hold":  # the right hand keeps t2 while the left one moves the other two
        s.move({"right_ee": s.pos["t2"] + GRIP, "left_ee": s.pos["t1"] + GRIP}, 6)
        _take(s, "right", "t2", reach=False)
        _carry(s, [("right", "t2", s.pos["t2"] + BEHIND, heading["t2"], 0.0)], 6)
        _take(s, "left", "t1", reach=False)
        put("left", "t1")
        _take(s, "left", "t0")
        put("left", "t0", with_job=("right", "t2", place["t2"] + BEHIND, heading["t2"], 0.0))
        s.move({"left_ee": s.pos["left_ee"] + [0.0, -0.10, 0.05]}, 3)
        _carry(s, [("right", "t2", first["t2"], heading["t2"] + twist, 0.0)], 6)
        _let_go(s, "right", "t2", place["t2"], heading["t2"])
    elif plan == "park":  # t2 is set aside behind the row, both arms keep working
        s.move({"right_ee": s.pos["t2"] + GRIP, "left_ee": s.pos["t1"] + GRIP}, 6)
        _take(s, "right", "t2", reach=False)
        _take(s, "left", "t1", reach=False)
        put("left", "t1", with_job=("right", "t2", PARK, HEADING["t2"], 0.08))
        s.holding.pop("t2")
        _take(s, "left", "t0")
        _take(s, "right", "t2", reach=False)
        put("left", "t0", with_job=("right", "t2", place["t2"], heading["t2"], 0.08))
        s.holding.pop("t2")
        s.step(2)
    else:  # the left arm alone: with one hand a block has to be parked
        _take(s, "left", "t2")
        _carry(s, [("left", "t2", PARK, HEADING["t2"], 0.08)])
        _let_go(s, "left", "t2", PARK, HEADING["t2"])
        for block in ("t1", "t0", "t2"):
            _take(s, "left", block)
            put("left", block)
    s.go_home()
    s.step(6)
    return s.build()


def holds_one_in_hand(compiled):
    return _play(compiled)


def parks_one_on_the_table(compiled):
    return _play(compiled, plan="park")


def one_arm_only(compiled):
    return _play(compiled, plan="one_arm")


def puts_down_then_pushes(compiled):
    return _play(compiled, short=0.06, twist=0.5)


def lets_them_fall(compiled):
    return _play(compiled, drop=0.03)


def swings_wide(compiled):
    return _play(compiled, wide=0.25)


def keeps_their_own_headings(compiled):
    return _play(compiled, turn=False)


CASES = [
    Case(
        "holds_one_in_hand",
        holds_one_in_hand,
        "the right hand keeps one block while the left one moves the other two: three placements, each exact",
        success=True,
    ),
    Case(
        "parks_one_on_the_table",
        parks_one_on_the_table,
        "same final poses with both arms busy, but one block is set aside on the table first: four placements",
        success=True,
        high=93,
        axes={"plan": (0.7, 0.8), "staging": (0.6, 0.72), "economy": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "one_arm_only",
        one_arm_only,
        "same final poses with the left arm alone, which has to park a block",
        success=True,
        high=88,
        axes={"plan": (0.7, 0.8), "economy": (0.6, 0.72), "outcome": (1.0, 1.0)},
    ),
    Case(
        "puts_down_then_pushes",
        puts_down_then_pushes,
        "three placements, each 6 cm short and 0.5 rad off, then pushed into the remembered pose",
        success=True,
        high=96.5,
        axes={"staging": (0.45, 0.65), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "lets_them_fall",
        lets_them_fall,
        "three exact placements, but every block is let go 3 cm above the table",
        success=True,
        high=98.5,
        axes={"care": (0.6, 0.72), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "swings_wide",
        swings_wide,
        "three exact placements, but the left arm takes each block 25 cm out to the back of the table on the way",
        success=True,
        high=99.4,
        axes={"economy": (0.85, 0.95), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "keeps_their_own_headings",
        keeps_their_own_headings,
        "every block reaches its neighbour's place but keeps its own heading",
        success=False,
        high=27,
        axes={"outcome": (0.35, 0.45), "staging": (0.45, 0.55)},
    ),
]
