"""Scripted episodes for sort_nesting_dolls_min_moves.

The row starts as 9, 13.1, 5, 11, 7 cm (doll0..doll4, 13 cm apart). Its longest increasing run has
two dolls, so three have to move. Only one of the four minimal plans can end in an evenly spaced
row: doll0 and doll1 stay, the 11 cm doll goes between them (a 6.8 cm gap for a 6.2 cm doll) and
the two small ones to their left, which halves the pitch of the row to 6.5 cm.
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

Y = -0.08
UP = np.array([0.0, 0.0, 0.10])
LIFT = 0.16  # carried dolls pass over the 13 cm doll
# the 5, 7 and 11 cm dolls set around the 9 cm (-0.26) and 13.1 cm (-0.13) dolls, which stay
BEST = {"doll2": -0.39, "doll4": -0.325, "doll3": -0.20}
SLOTS = {"doll2": -0.26, "doll4": -0.13, "doll0": 0.0, "doll1": 0.26}  # the sorted row in the five original places


def _spot(x, y=Y):
    return np.array([x, y, 0.02])


def _pair(s, left, right, steps=14):
    """Both arms carry one doll each at the same time; ``left`` and ``right`` are (doll, goal)."""
    jobs = {"left": left, "right": right}
    s.move({f"{arm}_ee": s.pos[doll] + UP for arm, (doll, _) in jobs.items()}, 6)
    hold = {}
    for arm, (doll, _) in jobs.items():
        s.holding[doll] = arm
        hold[(f"{arm}_gripper", doll)] = 0.02
    s.step(contacts=hold)
    targets = {}
    for arm, (doll, goal) in jobs.items():
        targets.update({doll: goal, f"{arm}_ee": goal + UP})
    s.move(targets, steps, lift=LIFT, contacts=hold)
    for doll, _ in jobs.values():
        s.holding.pop(doll)
    s.step(2)


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(4)
    if strategy == "old_slots":  # two two-handed swaps: four dolls leave the table
        _pair(s, ("doll0", _spot(SLOTS["doll0"])), ("doll2", _spot(SLOTS["doll2"])))
        _pair(s, ("doll1", _spot(SLOTS["doll1"])), ("doll4", _spot(SLOTS["doll4"])))
    elif strategy == "one_arm":
        for doll in ("doll2", "doll3", "doll4"):
            s.carry("left", doll, _spot(BEST[doll]), 14, lift=LIFT)
    else:
        goal = {doll: _spot(x) for doll, x in BEST.items()}
        if strategy == "sloppy":  # the order is right, the row is neither straight nor even
            goal["doll2"] = _spot(-0.52)
            goal["doll3"] = _spot(BEST["doll3"], Y + 0.03)
        elif strategy == "swapped":  # the two small dolls end up the wrong way round
            goal["doll2"], goal["doll4"] = goal["doll4"], goal["doll2"]
        _pair(s, ("doll2", goal["doll2"]), ("doll3", goal["doll3"]))
        s.carry("right", "doll4", goal["doll4"], 14, lift=LIFT)
        if strategy == "sloppy":  # tidies the row after the order is already reached
            s.carry("left", "doll2", _spot(BEST["doll2"]), 8, lift=0.05)
            s.carry("right", "doll3", _spot(BEST["doll3"]), 6, lift=0.05)
    s.go_home()
    s.step(6)
    return s.build()


def three_moves_two_arms(compiled):
    return _play(compiled, "expert")


def rebuilds_in_the_old_slots(compiled):
    return _play(compiled, "old_slots")


def uneven_row_tidied_later(compiled):
    return _play(compiled, "sloppy")


def one_arm_at_a_time(compiled):
    return _play(compiled, "one_arm")


def small_dolls_swapped(compiled):
    return _play(compiled, "swapped")


CASES = [
    Case(
        "three_moves_two_arms",
        three_moves_two_arms,
        "leaves the 9 and 13 cm dolls, moves the other three (two of them at once) into an even row",
        success=True,
    ),
    Case(
        "rebuilds_in_the_old_slots",
        rebuilds_in_the_old_slots,
        "sorts into the five original places with two two-handed swaps: four dolls lifted instead of three",
        success=True,
        high=91,
        axes={"plan": (0.4, 0.6), "economy": (0.8, 0.95), "staging": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "uneven_row_tidied_later",
        uneven_row_tidied_later,
        "same three dolls, set down crooked and unevenly; straightens the row after the order is reached",
        success=True,
        high=97,
        axes={"staging": (0.4, 0.75), "plan": (1.0, 1.0), "economy": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "one_arm_at_a_time",
        one_arm_at_a_time,
        "same three moves and the same final row, all with the left arm",
        success=True,
        high=98,
        axes={"economy": (0.7, 0.8), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "small_dolls_swapped",
        small_dolls_swapped,
        "three moves, but the 7 cm doll ends up left of the 5 cm doll",
        success=False,
        high=27,
    ),
]
