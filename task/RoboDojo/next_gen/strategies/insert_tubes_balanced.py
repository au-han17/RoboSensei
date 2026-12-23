"""Scripted episodes for insert_tubes_balanced (tubes stand in holes 0, 1 and 7; three more have to balance them).

Hole k sits in column k % 5 and row k // 5. With columns counted -2..2 from the centre, the three new tubes have
to add up to +3 columns and take one hole of the back row and two of the front row: holes {2, 8, 9} or {4, 6, 9}.
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
HALF = 0.0702  # half the length of a tube
BALANCED = {"tube0": 8, "tube1": 9, "tube2": 2}
BACK_ROW = {"tube0": 3, "tube1": 4, "tube2": 2}  # completes the back row: centred sideways, 1.3 cm off front to back


def _standing(lean=0.0):
    """Tube turned from lying (identity) to upright, ``lean`` short of vertical."""
    angle = np.pi / 2 - lean
    return np.array([np.cos(angle / 2), np.sin(angle / 2), 0.0, 0.0])


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(4)

    def arm_for(tube):
        return "left" if s.pos[tube][0] < 0.1 else "right"

    def centre(hole, height, lean=0.0):
        """Centre of a tube whose lower end is ``height`` above the bottom of the hole."""
        foot = s.region(f"hole{hole}") + [0.0, 0.0, 0.02 - HALF + height]
        return foot + HALF * np.array([0.0, np.sin(lean), np.cos(lean)])

    def lower(tube, hole, lean=0.0, scrape=0.03):
        """Held above the hole: the lower end goes 2 cm in as it is held, then the tube is seated upright."""
        arm = arm_for(tube)
        hold = {(f"{arm}_gripper", tube): 0.02}
        touch = {**hold, (tube, "rack"): scrape}
        spot = centre(hole, 0.03, lean)
        s.move({tube: spot, f"{arm}_ee": spot + UP}, 6, contacts=hold)
        steps = 3 if lean == 0.0 else 10  # a leaning tube is levered upright against the rim
        for index in range(1, steps + 1):
            angle = lean * (1 - index / steps)
            spot = centre(hole, 0.03 * (1 - index / steps), angle)
            s.quat[tube] = _standing(angle)
            s.move({tube: spot, f"{arm}_ee": spot + UP}, 1, contacts=touch)
        s.release(tube)

    def insert(tube, hole, lean=0.0, scrape=0.03):
        # Lifted clear of the standing tubes and turned upright in the air.
        s.carry(arm_for(tube), tube, centre(hole, 0.18, lean), 12, lift=0.03, quat=_standing(lean), release=False)
        lower(tube, hole, lean, scrape)

    def move_over(tube, old, new):
        arm = arm_for(tube)
        s.grasp(arm, tube)
        hold = {(f"{arm}_gripper", tube): 0.02}
        for spot in (centre(old, 0.18), centre(new, 0.18)):
            s.move({tube: spot, f"{arm}_ee": spot + UP}, 6, contacts=hold)
        lower(tube, new)

    if strategy == "clip":
        # tube0 comes in low and swings into the tube standing in hole 7, which is left leaning in its hole.
        arm = arm_for("tube0")
        s.carry(arm, "tube0", centre(8, 0.06), 12, lift=0.03, quat=_standing(), release=False)
        knock = {(f"{arm}_gripper", "tube0"): 0.02, ("tube0", "preset2"): 0.5}
        s.move({"preset2": s.pos["preset2"] + [-0.012, 0.0, 0.0]}, 2, contacts=knock)
        lower("tube0", 8)
        insert("tube1", 9)
        insert("tube2", 2)
    elif strategy == "leaning":
        for tube, hole in BALANCED.items():
            insert(tube, hole, lean=0.35, scrape=0.4)
    elif strategy in ("repair", "unbalanced"):
        for tube, hole in BACK_ROW.items():
            insert(tube, hole)
        if strategy == "repair":
            s.go_home(8)
            s.step(20)  # looks at the rack: the load sits towards the back
            move_over("tube0", 3, 8)
            move_over("tube1", 4, 9)
    else:
        for tube, hole in BALANCED.items():
            insert(tube, hole)
    s.go_home()
    s.step(6)
    return s.build()


def balanced_at_first_try(compiled):
    return _play(compiled, "balanced")


def leaning_entries(compiled):
    return _play(compiled, "leaning")


def clips_a_standing_tube(compiled):
    return _play(compiled, "clip")


def back_row_then_repair(compiled):
    return _play(compiled, "repair")


def leaves_it_unbalanced(compiled):
    return _play(compiled, "unbalanced")


CASES = [
    Case(
        "balanced_at_first_try",
        balanced_at_first_try,
        "puts the tubes into holes 2, 8 and 9, each one upright and once",
        success=True,
    ),
    Case(
        "leaning_entries",
        leaning_entries,
        "same holes, but every tube goes in leaning 20 degrees and is levered upright against the rim",
        success=True,
        high=92,
        axes={"staging": (0.25, 0.5), "care": (0.8, 0.95), "outcome": (1.0, 1.0), "plan": (1.0, 1.0)},
    ),
    Case(
        "clips_a_standing_tube",
        clips_a_standing_tube,
        "right holes and upright entries, but the first tube knocks a standing one 1.2 cm aside",
        success=True,
        high=99,
        axes={"care": (0.55, 0.8), "outcome": (1.0, 1.0), "staging": (1.0, 1.0)},
    ),
    Case(
        "back_row_then_repair",
        back_row_then_repair,
        "fills the back row first, then moves two tubes to the front row; ends balanced",
        success=True,
        high=88,
        axes={"plan": (0.45, 0.7), "economy": (0.4, 0.65), "outcome": (1.0, 1.0), "staging": (1.0, 1.0)},
    ),
    Case(
        "leaves_it_unbalanced",
        leaves_it_unbalanced,
        "fills the back row and stops: all tubes are in, the load sits 1.3 cm behind the centre",
        success=False,
        high=71,
        axes={"outcome": (0.7, 0.9), "plan": (0.45, 0.7)},
    ),
]
