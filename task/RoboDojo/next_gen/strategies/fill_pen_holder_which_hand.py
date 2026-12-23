"""Scripted episodes for fill_pen_holder_which_hand (three pens lie left, one right; the left hand should insert)."""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
TIP_DOWN = np.array([np.sqrt(0.5), -np.sqrt(0.5), 0.0, 0.0])  # a quarter turn about x: the tip (+y) points down
PENS = ["pen0", "pen1", "marker0", "marker1"]
OVER_THE_PENS = np.array([-0.18, -0.12, 0.14])  # the holder in the air above the three pens on the left
OWN_SIDE = np.array([0.30, -0.25, 0.14])  # the holder in the air next to the right shoulder
ON_THE_TABLE = np.array([-0.10, -0.20, 0.02])  # the holder standing at a free place beside the pens


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(4)
    holds, inserts = ("left", "right") if strategy == "left_holds" else ("right", "left")
    inside: list[str] = []

    def shift(goal, steps=10, lift=0.0):
        """Move the holder in its hand, with the pens that stand in it."""
        delta = goal - s.pos["holder"]
        targets = {"holder": goal, f"{holds}_ee": goal + UP}
        targets.update({pen: s.pos[pen] + delta for pen in inside})
        s.move(targets, steps, lift=lift)

    def nearest_first():
        return sorted(PENS, key=lambda pen: float(np.linalg.norm(s.pos[pen][:2] - s.pos["holder"][:2])))

    def insert(pen, arm):
        seat = s.pos["holder"] + [0.015 * (-1) ** len(inside), 0.015 * (-1) ** (len(inside) // 2), 0.06]
        if strategy == "turned_late":  # arrives lying flat, is laid on the rim and gripped again to be turned
            s.carry(arm, pen, seat + [0.0, 0.0, 0.05], 12)
            s.carry(arm, pen, seat, 4, lift=0.0, quat=TIP_DOWN)
        else:
            s.carry(arm, pen, seat, 12, quat=TIP_DOWN)
        inside.append(pen)

    if strategy == "never_lifted":  # the holder stays where it stands; each hand feeds the pens of its side
        for pen in nearest_first():
            insert(pen, "left" if s.pos[pen][0] < 0 else "right")
    else:
        spot = {"own_side": OWN_SIDE, "rested": ON_THE_TABLE}.get(strategy, OVER_THE_PENS)
        s.grasp(holds, "holder")
        shift(spot, 12, lift=0.08)  # "rested": lifted on the way, then stood down with the hand still on it
        for pen in nearest_first():
            insert(pen, inserts)
        shift(s.pos["holder"] * [1.0, 1.0, 0.0] + [0.0, 0.0, 0.02], 8)
        s.release("holder")
    s.go_home()
    s.step(6)
    return s.build()


def right_hand_holds(compiled):
    return _play(compiled, "expert")


def left_hand_holds(compiled):
    return _play(compiled, "left_holds")


def holder_kept_on_its_side(compiled):
    return _play(compiled, "own_side")


def pens_turned_at_the_holder(compiled):
    return _play(compiled, "turned_late")


def holder_rested_on_the_table(compiled):
    return _play(compiled, "rested")


def holder_never_lifted(compiled):
    return _play(compiled, "never_lifted")


CASES = [
    Case(
        "right_hand_holds",
        right_hand_holds,
        "the right hand holds the holder in the air over the pens, the left hand puts all four in, tip down",
        success=True,
    ),
    Case(
        "left_hand_holds",
        left_hand_holds,
        "the left hand holds, so the right hand fetches three pens from the far side; identical final state",
        success=True,
        high=83,
        axes={"plan": (0.0, 0.15), "outcome": (1.0, 1.0)},
    ),
    Case(
        "holder_kept_on_its_side",
        holder_kept_on_its_side,
        "the right hand holds the holder up next to its own shoulder; three pens cross the table",
        success=True,
        high=95.5,
        axes={"staging": (0.4, 0.65), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "pens_turned_at_the_holder",
        pens_turned_at_the_holder,
        "brings each pen lying flat and turns it at the holder with a second grasp",
        success=True,
        high=93,
        axes={"staging": (0.4, 0.65), "economy": (0.75, 0.9), "outcome": (1.0, 1.0)},
    ),
    Case(
        "holder_rested_on_the_table",
        holder_rested_on_the_table,
        "carries the holder to the pens, then stands it on the table while the pens go in",
        success=True,
        high=98.5,
        axes={"care": (0.55, 0.75), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "holder_never_lifted",
        holder_never_lifted,
        "leaves the holder standing and drops the pens in with both hands",
        success=False,
        high=42,
        axes={"plan": (0.0, 0.0)},
    ),
]
