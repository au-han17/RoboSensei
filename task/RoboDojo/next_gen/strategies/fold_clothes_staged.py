"""Scripted episodes for fold_clothes_staged (left sleeve, right sleeve, hem, then into the basket).

A sleeve crosses to the opposite side of the chest, so the two sleeve folds are made one after the
other, each with its own hand; the hem is one two-handed fold. The hem swings up about its fold line
(14 cm from the edge), which is why it is high in the air until just before it lands.
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
KEYPOINTS = ("ls", "rs", "lsh", "rsh", "lh", "rh", "lc", "rc")
LEFT = {("left_gripper", "top"): 0.02}
RIGHT = {("right_gripper", "top"): 0.02}
BOTH = {**LEFT, **RIGHT}
BUNDLE_CENTRE = np.array([0.0, 0.09, 0.0])  # of the folded top, seen from the garment origin


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(4)

    def sleeve(arm, key, onto, short=0.0):
        hold = LEFT if arm == "left" else RIGHT
        side = -1.0 if arm == "left" else 1.0
        s.reach(arm, s.pos[key], 8)
        s.step(1, contacts=hold)
        goal = s.pos[onto] + [side * short, 0.0, 0.004]
        s.move({key: goal, f"{arm}_ee": goal + UP}, 16, lift=0.10, contacts=hold)
        s.step(2)

    def hem(arms):
        for pair in arms:  # ("left", "right") folds both corners at once, ("left",) one corner
            hold = BOTH if len(pair) == 2 else (LEFT if pair[0] == "left" else RIGHT)
            corners = {"left": ("lh", "lsh"), "right": ("rh", "rsh")}
            s.move({f"{arm}_ee": s.pos[corners[arm][0]] + UP for arm in pair}, 8)
            s.step(1, contacts=hold)
            targets = {}
            for arm in pair:
                corner, shoulder = corners[arm]
                targets[corner] = s.pos[shoulder] + [0.0, 0.0, 0.008]
                targets[f"{arm}_ee"] = targets[corner] + UP
            s.move(targets, 16, lift=0.14, contacts=hold)
            s.step(2)

    def into_basket(keys=KEYPOINTS):
        floor = s.region("basket_in") + [0.0, 0.0, 0.01]
        shift = floor - (s.pos["top"] + BUNDLE_CENTRE)
        s.move({"left_ee": s.pos["lsh"] + UP, "right_ee": s.pos["rsh"] + UP}, 8)
        s.step(1, contacts=BOTH)
        targets = {key: s.pos[key] + shift for key in ("top", *keys)}
        targets["left_ee"] = s.pos["lsh"] + shift + UP
        targets["right_ee"] = s.pos["rsh"] + shift + UP
        s.move(targets, 20, lift=0.10, contacts=BOTH)
        s.step(2)

    if strategy == "expert":
        sleeve("left", "ls", "rc")
        sleeve("right", "rs", "lc")
        hem([("left", "right")])
        into_basket()
    elif strategy == "crooked":
        sleeve("left", "ls", "rc", short=0.05)
        sleeve("right", "rs", "lc")
        sleeve("left", "ls", "rc")  # the rescue
        hem([("left", "right")])
        into_basket()
    elif strategy == "hem_first":
        hem([("left", "right")])
        sleeve("left", "ls", "rc")
        sleeve("right", "rs", "lc")
        into_basket()
    elif strategy == "in_basket":
        into_basket()
        sleeve("left", "ls", "rc")
        sleeve("right", "rs", "lc")
        hem([("left", "right")])
    elif strategy == "one_corner":
        sleeve("left", "ls", "rc")
        sleeve("right", "rs", "lc")
        hem([("left",), ("right",)])
        into_basket()
    else:  # the hem is never folded: the bundle is too long for the basket and hangs over its rim
        sleeve("left", "ls", "rc")
        sleeve("right", "rs", "lc")
        into_basket()
    s.go_home()
    s.step(6)
    return s.build()


def three_folds_then_basket(compiled):
    return _play(compiled, "expert")


def crooked_sleeve_rescued(compiled):
    return _play(compiled, "crooked")


def hem_before_sleeves(compiled):
    return _play(compiled, "hem_first")


def folds_in_the_basket(compiled):
    return _play(compiled, "in_basket")


def hem_one_corner_at_a_time(compiled):
    return _play(compiled, "one_corner")


def hem_skipped(compiled):
    return _play(compiled, "no_hem")


CASES = [
    Case(
        "three_folds_then_basket",
        three_folds_then_basket,
        "left sleeve, right sleeve, hem with both hands, then carries the bundle into the basket",
        success=True,
    ),
    Case(
        "crooked_sleeve_rescued",
        crooked_sleeve_rescued,
        "lays the left sleeve 5 cm short and straightens it after both sleeves are in; identical final state",
        success=True,
        high=94,
        axes={"staging": (0.6, 0.85), "economy": (0.55, 0.85), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "hem_before_sleeves",
        hem_before_sleeves,
        "folds the hem up first and the sleeves over it; identical final state",
        success=True,
        high=89,
        axes={"plan": (0.55, 0.75), "outcome": (1.0, 1.0)},
    ),
    Case(
        "folds_in_the_basket",
        folds_in_the_basket,
        "drops the spread top over the basket and folds it in there; identical final state",
        success=True,
        high=90,
        axes={"plan": (0.2, 0.45), "outcome": (1.0, 1.0)},
    ),
    Case(
        "hem_one_corner_at_a_time",
        hem_one_corner_at_a_time,
        "folds the hem one corner after the other, one hand each; identical final state",
        success=True,
        high=94,
        axes={"economy": (0.3, 0.5), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "hem_skipped",
        hem_skipped,
        "folds only the sleeves and puts the long bundle across the basket",
        success=False,
        high=37,
    ),
]
