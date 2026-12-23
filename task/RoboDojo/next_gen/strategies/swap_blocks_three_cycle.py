"""Scripted episodes for swap_blocks_three_cycle.

Mats 0-3 lie in a row, the cubes start on mats 0, 1 and 2 and mat 3 is free. Every cube has to end one mat
to the right, cube2 on mat 0. The button stands in front of the row.

An episode is written as a list of steps: ``(cube, where)`` is a move, ``PRESS`` a press of the button.
``where`` is a mat, ``(mat, offset)`` for a place off its centre, or ``"table"``.
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

TABLE = np.array([0.18, 0.10, 0.02])  # a free patch of table behind the last mat
BESIDE = np.array([-0.022, 0.0, 0.0])  # next to a cube that is still on the mat
OFF_CENTRE = np.array([0.03, 0.0, 0.0])
PRESS = "press"
GOAL = {"cube0": 1, "cube1": 2, "cube2": 0}

ROTATE = [("cube2", 3), ("cube1", 2), ("cube0", 1), ("cube2", 0)]  # park the last cube, shift two, bring it round
TWO_SWAPS = [("cube0", 3), ("cube1", 0), ("cube0", 1), ("cube1", 3), ("cube2", 0), ("cube1", 2)]
SLOPPY = [(cube, (mat, OFF_CENTRE)) for cube, mat in ROTATE]
VIA_TABLE = [("cube2", "table"), *ROTATE[1:]]
SHARED = [("cube0", (1, BESIDE)), ("cube1", (2, BESIDE)), ("cube2", 0)]  # each cube next to the one it replaces


def _confirmed(moves):
    return [step for move in moves for step in (move, PRESS)]


def _play(compiled, script, tidy=False):
    """``tidy``: after everything else each cube is pushed to the middle of its mat."""
    s = Scenario(compiled)
    s.step(4)
    free = "left"  # the arm that is not carrying works the button
    for step in script:
        if step == PRESS:
            s.reach(free, s.pos["button"], 4)
            s.joint("button_press", 1.0, 3, contacts={(f"{free}_gripper", "button"): 0.1})
            s.joint("button_press", 0.0, 3)
            continue
        cube, where = step
        mat, offset = where if isinstance(where, tuple) else (where, 0.0)
        arm = "left" if s.pos[cube][0] < 0 else "right"
        s.carry(arm, cube, TABLE if mat == "table" else s.region(f"spot{mat}", above=0.02) + offset, 12, lift=0.10)
        free = "right" if arm == "left" else "left"
    if tidy:
        for cube, mat in GOAL.items():
            arm, centre = ("left" if s.pos[cube][0] < 0 else "right"), s.region(f"spot{mat}", above=0.02)
            s.reach(arm, s.pos[cube], 4, above=0.04)
            s.move({cube: centre, f"{arm}_ee": centre + [0.0, 0.0, 0.04]}, 4, contacts={(f"{arm}_gripper", cube): 0.05})
    s.go_home()
    s.step(6)
    return s.build()


def parks_then_rotates(compiled):
    return _play(compiled, _confirmed(ROTATE))


def two_swaps(compiled):
    return _play(compiled, _confirmed(TWO_SWAPS))


def off_centre_then_tidied(compiled):
    return _play(compiled, _confirmed(SLOPPY), tidy=True)


def shares_a_mat(compiled):
    return _play(compiled, _confirmed(SHARED))


def parks_on_the_table(compiled):
    return _play(compiled, _confirmed(VIA_TABLE))


def presses_first(compiled):
    return _play(compiled, [PRESS] * 4 + ROTATE)


def confirms_at_the_end(compiled):
    return _play(compiled, ROTATE + [PRESS] * 4)


def one_confirmation_late(compiled):
    first, second, third, fourth = ROTATE
    return _play(compiled, [first, PRESS, second, third, PRESS, PRESS, fourth, PRESS])


def forgets_the_last_press(compiled):
    return _play(compiled, _confirmed(ROTATE)[:-1])


CASES = [
    Case(
        "parks_then_rotates",
        parks_then_rotates,
        "four moves through the spare mat, the button pressed after each",
        success=True,
    ),
    Case(
        "two_swaps",
        two_swaps,
        "the same result as two exchanges of two blocks: six moves, each confirmed",
        success=True,
        high=88,
        axes={"plan": (0.45, 0.55), "economy": (0.6, 0.72), "outcome": (1.0, 1.0)},
    ),
    Case(
        "off_centre_then_tidied",
        off_centre_then_tidied,
        "four moves, each block put down 3 cm off the middle of its mat and pushed there after the last press",
        success=True,
        high=92.5,
        axes={"staging": (0.25, 0.4), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "shares_a_mat",
        shares_a_mat,
        "three moves: each block is put next to the one it replaces, two blocks on one mat in between",
        success=False,
        high=56.5,
        breaks=("one_block_per_mat",),
        axes={"outcome": (0.0, 0.0), "plan": (1.0, 1.0)},
    ),
    Case(
        "parks_on_the_table",
        parks_on_the_table,
        "four confirmed moves, but the first block is parked on the bare table instead of the spare mat",
        success=False,
        high=63,
        breaks=("blocks_rest_on_mats",),
        axes={"outcome": (0.0, 0.0), "plan": (1.0, 1.0)},
    ),
    Case(
        "presses_first",
        presses_first,
        "four presses before the first move, none afterwards",
        success=False,
        high=51.5,
        breaks=("press_after_every_move",),
        axes={"outcome": (0.0, 0.0), "plan": (1.0, 1.0)},
    ),
    Case(
        "confirms_at_the_end",
        confirms_at_the_end,
        "four moves without a press, then four presses",
        success=False,
        high=63,
        breaks=("press_after_every_move",),
        axes={"outcome": (0.0, 0.0), "plan": (1.0, 1.0)},
    ),
    Case(
        "one_confirmation_late",
        one_confirmation_late,
        "the press after the second move is forgotten and made up after the third",
        success=False,
        high=96,
        breaks=("press_after_every_move",),
        axes={"outcome": (0.75, 0.9), "plan": (1.0, 1.0)},
    ),
    Case(
        "forgets_the_last_press",
        forgets_the_last_press,
        "four moves but only three presses: the last move stays unconfirmed",
        success=False,
        high=80,
        axes={"outcome": (0.65, 0.78), "plan": (1.0, 1.0)},
    ),
]
