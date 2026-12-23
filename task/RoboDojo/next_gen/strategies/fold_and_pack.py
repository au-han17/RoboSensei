"""Scripted episodes for fold_and_pack (fold the top, pack it on top of the shoes)."""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

BOTH = {("left_gripper", "top"): 0.02, ("right_gripper", "top"): 0.02}
KEYPOINTS = ("ls", "rs", "lsh", "rsh", "lh", "rh", "lc", "rc")


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(4)

    def fold():
        s.move(
            {"ls": s.pos["rc"] + [0.0, 0.0, 0.004], "rs": s.pos["lc"] + [0.0, 0.0, 0.004]}, 10, lift=0.05, contacts=BOTH
        )
        s.step(2)
        s.move(
            {"lh": s.pos["lsh"] + [0.0, 0.0, 0.008], "rh": s.pos["rsh"] + [0.0, 0.0, 0.008]},
            10,
            lift=0.05,
            contacts=BOTH,
        )
        s.step(2)

    def shoes(level):
        floor = s.region("box_in")
        for index, shoe in enumerate(("shoe0", "shoe1")):
            s.carry("right", shoe, floor + [0.0, -0.06 + 0.12 * index, level], 10)

    def top_in(level):
        floor = s.region("box_in")
        centre = np.mean([s.pos[key][:2] for key in ("lsh", "rsh", "lc", "rc")], axis=0)
        targets = {}
        for key in KEYPOINTS:
            dx, dy = s.pos[key][:2] - centre
            targets[key] = floor + [-dy * 0.6, dx, level]  # a quarter turn: the long side along the box
        s.move(targets, 14, lift=0.10, contacts=BOTH)
        s.step(2)

    if strategy == "expert":
        fold()
        shoes(0.02)
        top_in(0.06)
    elif strategy == "unfolded":
        shoes(0.02)
        top_in(0.06)
    else:
        fold()
        top_in(0.02)
        shoes(0.06)
    s.go_home()
    s.step(6)
    return s.build()


def fold_then_shoes_then_top(compiled):
    return _play(compiled, "expert")


def unfolded(compiled):
    return _play(compiled, "unfolded")


def top_under_the_shoes(compiled):
    return _play(compiled, "top_first")


CASES = [
    Case(
        "fold_then_shoes_then_top",
        fold_then_shoes_then_top,
        "folds the top, packs the shoes, lays the bundle on them",
        success=True,
    ),
    Case("unfolded", unfolded, "stuffs the unfolded top into the box on the shoes", success=False, high=60),
    Case(
        "top_under_the_shoes",
        top_under_the_shoes,
        "packs the folded top first and puts the shoes on it",
        success=False,
        high=50,
        breaks=("nothing_hard_on_the_top",),
    ),
]
