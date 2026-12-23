"""Scripted episodes for classify_objects_nearest_bins (watches left, pens centre, cars right; three baskets behind)."""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
NEAREST = {"watch": "bin0", "pen": "bin1", "car": "bin2"}
CROSSED = {"watch": "bin2", "pen": "bin1", "car": "bin0"}
ROUNDS = [("watch0", "car0"), ("watch1", "car1"), ("pen0", "pen1")]  # what the left and the right hand take


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(4)
    bins = CROSSED if strategy == "crossed" else NEAREST
    lift = 0.20 if strategy == "crossed" else 0.08  # carried clear of the baskets in between
    drop = np.array([0.0, 0.0, 0.20 if strategy == "dropped" else 0.0])

    def spot(item, basket):
        return s.region(basket) + [-0.05 if item.endswith("0") else 0.05, 0.0, 0.02]

    goals = {item: spot(item, bins[item[:-1]]) for pair in ROUNDS for item in pair}
    stray = s.region("bin0") + [0.0, 0.05, 0.02]  # a free place in the watches' basket
    if strategy == "left_behind":
        goals["pen0"] = stray
    if strategy == "parked":
        s.carry("left", "pen0", stray, 12)
    for left, right in ROUNDS:
        if strategy == "one_arm":
            s.carry("left", left, goals[left], 12)
            s.carry("right", right, goals[right], 12)
            continue
        s.grasp("left", left)
        s.grasp("right", right)
        hold = {("left_gripper", left): 0.02, ("right_gripper", right): 0.02}
        a, b = goals[left] + drop, goals[right] + drop
        s.move({left: a, "left_ee": a + UP, right: b, "right_ee": b + UP}, 12, lift=lift, contacts=hold)
        s.release(left, 1)
        s.release(right, 1)
        s.pos[left], s.pos[right] = goals[left], goals[right]  # anything let go in the air falls in
        s.step(2)
    s.go_home()
    s.step(6)
    return s.build()


def nearest_baskets(compiled):
    return _play(compiled, "expert")


def crossed_baskets(compiled):
    return _play(compiled, "crossed")


def one_arm_at_a_time(compiled):
    return _play(compiled, "one_arm")


def dropped_from_above(compiled):
    return _play(compiled, "dropped")


def pen_parked_with_the_watches(compiled):
    return _play(compiled, "parked")


def pen_left_with_the_watches(compiled):
    return _play(compiled, "left_behind")


CASES = [
    Case(
        "nearest_baskets",
        nearest_baskets,
        "gives each category the basket behind it, both arms carrying at once",
        success=True,
    ),
    Case(
        "crossed_baskets",
        crossed_baskets,
        "watches into the far right basket, cars into the far left one; a valid sorting, longest carries",
        success=True,
        high=83,
        axes={"plan": (0.0, 0.15), "outcome": (1.0, 1.0)},
    ),
    Case(
        "one_arm_at_a_time",
        one_arm_at_a_time,
        "same baskets, but one arm waits while the other carries",
        success=True,
        high=98.5,
        axes={"economy": (0.7, 0.8), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "dropped_from_above",
        dropped_from_above,
        "lets every object go 20 cm above its basket; identical final state",
        success=True,
        high=88,
        axes={"staging": (0.0, 0.15), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "pen_parked_with_the_watches",
        pen_parked_with_the_watches,
        "parks a pen in the watches' basket while watches and cars are sorted, then moves it to its own",
        success=True,
        high=98.5,
        axes={"care": (0.55, 0.85), "economy": (0.85, 0.97), "outcome": (1.0, 1.0)},
    ),
    Case(
        "pen_left_with_the_watches",
        pen_left_with_the_watches,
        "one pen ends in the watches' basket",
        success=False,
        high=57,
    ),
]
