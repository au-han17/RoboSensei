"""Scripted episodes for stack_bowls_tri_plane.

Nominal scene, left to right: the 14 cm bowl on the laptop stand, the 11 cm bowl on the drawer top
(19 cm up) and the 18 cm bowl on the table. The drawer stands between the middle bowl and the large
one, so the middle bowl has to be lifted over it (and over the small bowl) or taken round its front.
Bowls travel the way an arm moves them: straight up, across at a safe height, straight down.
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
SEAT = np.array([0.0, 0.0, 0.015])  # a nested bowl rests 1.5 cm above the one below
OVER_SMALL = 0.31  # clears the rim of the small bowl on the drawer top (0.27)
OVER_DRAWER = 0.25  # clears the drawer top (0.21)
LOW = 0.12  # clears the rim of a bowl that stands on the table
FRONT = np.array([0.0, -0.33])  # table in front of the drawer


def _haul(s, arm, bowl, goal, height, via=(), release=True):
    """Pick ``bowl`` up, carry it at ``height`` (through the ``via`` points) and lower it onto ``goal``."""
    s.grasp(arm, bowl)
    touching = {(f"{arm}_gripper", bowl): 0.02}
    goal = np.asarray(goal, dtype=float)
    route = [s.pos[bowl][:2], *via, goal[:2]]
    for point in [np.array([x, y, height]) for x, y in route] + [goal]:
        steps = max(3, round(np.linalg.norm(point - s.pos[bowl]) / 0.04))
        s.move({bowl: point, f"{arm}_ee": point + UP}, steps, contacts=touching)
    if release:
        s.release(bowl)


def _settle(s, bowl, below, goal):
    """A bowl let go off-centre slides down the wall of the bowl below and knocks against it."""
    s.move({bowl: goal}, 2, contacts={(bowl, below): 0.2})
    s.step(2)


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(4)
    if strategy == "base":  # brings the large bowl to the front of the table and builds there
        _haul(s, "right", "big", [*FRONT, 0.02], LOW)
    base = s.pos["big"].copy()
    aside = np.array([0.025, 0.0, 0.0]) if strategy == "off_centre" else 0.0

    if strategy == "wrong_order":  # small bowl first; the middle one cannot nest in it and perches on its rim
        _haul(s, "right", "small", base + SEAT, OVER_DRAWER)
        _haul(s, "left", "mid", base + SEAT + [0.0, 0.0, 0.05], OVER_DRAWER)
    else:
        if strategy == "base":
            _haul(s, "left", "mid", base + SEAT, LOW)
        elif strategy == "set_down":  # round the front of the drawer, put down there, taken over by the other arm
            _haul(s, "left", "mid", [*FRONT, 0.02], LOW, via=[(-0.2533, -0.33)])
            _haul(s, "right", "mid", base + SEAT, LOW, via=[(0.2533, -0.33)])
        else:
            _haul(s, "left", "mid", base + SEAT + aside, OVER_SMALL)
        if strategy == "off_centre":
            _settle(s, "mid", "big", base + SEAT)
        _haul(s, "right", "small", base + 2 * SEAT + aside, OVER_DRAWER)
        if strategy == "off_centre":
            _settle(s, "small", "mid", base + 2 * SEAT)
    s.go_home()
    s.step(6)
    return s.build()


def over_the_drawer(compiled):
    return _play(compiled, "expert")


def moves_the_base(compiled):
    return _play(compiled, "base")


def let_go_off_centre(compiled):
    return _play(compiled, "off_centre")


def set_down_on_the_way(compiled):
    return _play(compiled, "set_down")


def small_bowl_first(compiled):
    return _play(compiled, "wrong_order")


CASES = [
    Case(
        "over_the_drawer",
        over_the_drawer,
        "large bowl stays; the middle bowl is lifted over the drawer into it, then the small one, both centred",
        success=True,
    ),
    Case(
        "moves_the_base",
        moves_the_base,
        "carries the large bowl to the front of the table first and nests the other two there",
        success=True,
        high=81,
        axes={"plan": (0.0, 0.0), "economy": (0.85, 0.92), "staging": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "let_go_off_centre",
        let_go_off_centre,
        "both bowls are let go 2.5 cm off-centre and slide into place against the bowl below",
        success=True,
        high=96,
        axes={
            "staging": (0.5, 0.7),
            "care": (0.85, 0.95),
            "economy": (1.0, 1.0),
            "plan": (1.0, 1.0),
            "outcome": (1.0, 1.0),
        },
    ),
    Case(
        "set_down_on_the_way",
        set_down_on_the_way,
        "takes the middle bowl round the front of the drawer, puts it down there and picks it up with the other arm",
        success=True,
        high=98,
        axes={"economy": (0.65, 0.76), "plan": (1.0, 1.0), "staging": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "small_bowl_first",
        small_bowl_first,
        "small bowl into the large one, middle bowl perched on top: three bowls in one place, not nested",
        success=False,
        high=30,
        axes={"outcome": (0.0, 0.0)},
    ),
]
