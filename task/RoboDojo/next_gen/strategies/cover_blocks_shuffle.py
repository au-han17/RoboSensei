"""Scripted episodes for cover_blocks_shuffle (red is block1, green block0, blue block2: reveal b1, b0, b2).

The outer cups change places by sliding around the middle one, one before it and one behind it, and
change hands half-way so that the arms never cross.
"""

import numpy as np

from env.process_eval.geometry import quat_yaw, yaw_to_quat
from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
BEHIND = np.array([0.0, 0.17, 0.0])  # from a block back to the row where the cups started
LEFT, RIGHT = (-0.15, -0.05, 0.02), (0.15, -0.05, 0.02)  # where block0 and block2 start
FRONT, BACK = (0.0, -0.14, 0.02), (0.0, 0.04, 0.02)  # hand-over spots 9 cm before and behind the middle cup
AROUND = [("left", "cup0", "block0", FRONT), ("right", "cup2", "block2", BACK)]
ACROSS = [("left", "cup2", "block2", LEFT), ("right", "cup0", "block0", RIGHT)]
SHORT = [("left", "cup2", "block2", (-0.122, -0.05, 0.02)), ("right", "cup0", "block0", (0.122, -0.05, 0.02))]
WIDE = [  # the same exchange along the edge of the workspace
    [("left", "cup0", "block0", (-0.30, -0.24, 0.02)), ("right", "cup2", "block2", (0.30, 0.20, 0.02))],
    [("left", "cup0", "block0", (0.0, -0.24, 0.02)), ("right", "cup2", "block2", (0.0, 0.20, 0.02))],
    [("left", "cup2", "block2", (-0.30, 0.20, 0.02)), ("right", "cup0", "block0", (0.30, -0.24, 0.02))],
    ACROSS,
]
COLOUR_ORDER = ["cup1", "cup0", "cup2"]  # the cups over the red, the green and the blue block after the swap
SEEN_ORDER = ["cup1", "cup2", "cup0"]  # middle, left, right: where those colours were before the swap


def _cover(s, arm, cup, block, offset=0.0):
    """Bring the cup over the block and lower it straight down, ``offset`` metres off the block's centre."""
    seat = s.pos[block] + [offset, 0.0, 0.0]
    s.grasp(arm, cup)
    hold = {(f"{arm}_gripper", cup): 0.02}
    s.move({cup: seat + UP, f"{arm}_ee": seat + 2 * UP}, 10, lift=0.03, contacts=hold)
    s.move(
        {cup: seat, f"{arm}_ee": seat + UP}, 5, contacts=hold
    )  # five steps: no frame exactly at the 5 cm cover height
    s.release(cup)


def _slide(s, jobs, offset=0.0, spin=0.0, steps=12):
    """Each arm slides one cup along the table; the block under it goes along (and turns by ``spin``)."""
    for arm, cup, _, _ in jobs:
        s.reach(arm, s.pos[cup], 5)
        s.holding[cup] = arm
    hold = {(f"{arm}_gripper", cup): 0.02 for arm, cup, _, _ in jobs}
    begin = {block: s.pos[block].copy() for _, _, block, _ in jobs}
    for index in range(1, steps + 1):
        for arm, cup, block, goal in jobs:
            s.pos[block] = begin[block] + (np.array(goal) - begin[block]) * index / steps
            s.pos[cup] = s.pos[block] + [offset, 0.0, 0.0]
            s.pos[f"{arm}_ee"] = s.pos[cup] + UP
            s.quat[block] = yaw_to_quat(float(quat_yaw(s.quat[block])) + spin / steps)
        s.step(contacts=hold)
    for _, cup, _, _ in jobs:
        s.release(cup, 1)


def _play(compiled, legs=(AROUND, ACROSS), reveal=COLOUR_ORDER, offset=0.0, spin=0.0, look=False, by_hand=False):
    s = Scenario(compiled)
    s.step(4)
    _cover(s, "left", "cup0", "block0", offset)
    _cover(s, "right", "cup2", "block2", offset)
    _cover(s, "left", "cup1", "block1", offset)
    if look:  # lifts the middle cup to make sure of the colour, and puts it back
        seat = s.pos["cup1"].copy()
        s.carry("left", "cup1", seat + UP, 5, lift=0.0, release=False)  # five steps, as in _cover
        s.step(8, contacts={("left_gripper", "cup1"): 0.02})
        s.carry("left", "cup1", seat, 5, lift=0.0)
    if by_hand:  # takes the outer cups off, carries the two blocks across and covers them again
        s.carry("left", "cup0", s.pos["cup0"] + BEHIND, 10)
        s.carry("right", "cup2", s.pos["cup2"] + BEHIND, 10)
        for jobs in legs:
            for arm, _, block, goal in jobs:
                s.carry(arm, block, goal, 10)
        _cover(s, "left", "cup0", "block2")
        _cover(s, "right", "cup2", "block0")
    else:
        for jobs in legs:
            _slide(s, jobs, offset, spin)
    for cup in reveal:
        s.carry("left" if s.pos[cup][0] < 0.05 else "right", cup, s.pos[cup] + BEHIND, 10)
    s.go_home()
    s.step(6)
    return s.build()


def swap_then_reveal(compiled):
    return _play(compiled)


def off_centre_cups(compiled):
    return _play(compiled, offset=0.02, spin=0.35)


def wide_slides(compiled):
    return _play(compiled, legs=WIDE)


def stops_short(compiled):
    return _play(compiled, legs=(AROUND, SHORT))


def forgets_the_swap(compiled):
    return _play(compiled, reveal=SEEN_ORDER)


def looks_under_a_cup(compiled):
    return _play(compiled, look=True)


def swaps_by_hand(compiled):
    return _play(compiled, reveal=["cup1", "cup2", "cup0"], by_hand=True)


CASES = [
    Case(
        "swap_then_reveal",
        swap_then_reveal,
        "centres the cups, slides the outer two around the middle one, reveals red, green, blue",
        success=True,
    ),
    Case(
        "off_centre_cups",
        off_centre_cups,
        "sets the cups down 2 cm off centre, so the blocks are dragged and turn; same swap, same reveal",
        success=True,
        high=93.5,
        axes={"staging": (0.3, 0.55), "care": (0.85, 0.96), "outcome": (1.0, 1.0), "plan": (1.0, 1.0)},
    ),
    Case(
        "wide_slides",
        wide_slides,
        "slides the cups around the edge of the workspace; identical final state",
        success=True,
        high=98,
        axes={"economy": (0.6, 0.8), "outcome": (1.0, 1.0), "plan": (1.0, 1.0)},
    ),
    Case(
        "stops_short",
        stops_short,
        "ends both slides 2.8 cm short of the exchanged places; the reveal is right",
        success=True,
        high=98.5,
        axes={"outcome": (0.88, 0.95), "plan": (1.0, 1.0)},
    ),
    Case(
        "forgets_the_swap",
        forgets_the_swap,
        "reveals by where the colours were before the swap (middle, left, right)",
        success=False,
        high=89.5,
        axes={"plan": (0.25, 0.4), "outcome": (1.0, 1.0)},
    ),
    Case(
        "looks_under_a_cup",
        looks_under_a_cup,
        "lifts the middle cup for a look before sliding, then does everything right",
        success=False,
        high=77,
        breaks=("no_peeking",),
        axes={"outcome": (0.2, 0.5), "plan": (1.0, 1.0)},
    ),
    Case(
        "swaps_by_hand",
        swaps_by_hand,
        "takes the outer cups off, carries the blocks across and covers them again",
        success=False,
        high=61.5,
        breaks=("no_peeking",),
        axes={"outcome": (0.0, 0.0)},
    ),
]
