"""Scripted episodes for ruler_rake_and_sort (pieces out of reach are raked in, then sorted)."""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

CUBES = [f"cube{i}" for i in range(3)]
BRICKS = [f"brick{i}" for i in range(3)]
PIECES = CUBES + BRICKS


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(4)
    bins = {"cube": "bin0", "brick": "bin1"} if strategy == "crossed" else {"cube": "bin1", "brick": "bin0"}

    def sort():
        for kind, group in (("cube", CUBES), ("brick", BRICKS)):
            target = s.region(bins[kind])
            arm = "right" if target[0] > 0 else "left"
            for index, piece in enumerate(group):
                s.carry(arm, piece, target + [-0.06 + 0.06 * index, 0.0, 0.02], 9)

    if strategy != "grip_far":
        strokes = [PIECES[0:2], PIECES[2:4], PIECES[4:6]] if strategy == "three_strokes" else [PIECES]
        s.grasp("right", "ruler")
        hold = {("right_gripper", "ruler"): 0.02}
        for stroke in strokes:
            centre = float(np.mean([s.pos[piece][0] for piece in stroke]))
            s.move({"ruler": (centre, 0.36, 0.02), "right_ee": (centre, 0.36, 0.12)}, 8, lift=0.06, contacts=hold)
            push = {**hold, **{("ruler", piece): 0.02 for piece in stroke}}
            targets = {piece: (s.pos[piece][0], 0.06, s.pos[piece][2]) for piece in stroke}
            targets.update({"ruler": (centre, 0.10, 0.02), "right_ee": (centre, 0.10, 0.12)})
            s.move(targets, 10, contacts=push)
            s.step(1, contacts=hold)
        s.carry("right", "ruler", (0.0, 0.16, 0.02), 6)
    sort()
    s.go_home()
    s.step(6)
    return s.build()


def one_stroke(compiled):
    return _play(compiled, "expert")


def three_strokes(compiled):
    return _play(compiled, "three_strokes")


def crossed_baskets(compiled):
    return _play(compiled, "crossed")


def grips_in_the_far_zone(compiled):
    return _play(compiled, "grip_far")


CASES = [
    Case(
        "one_stroke", one_stroke, "rakes all six pieces in with one stroke, sorts into the nearer baskets", success=True
    ),
    Case(
        "three_strokes",
        three_strokes,
        "rakes two pieces at a time; identical final state",
        success=True,
        high=96,
        axes={"economy": (0.5, 0.9), "outcome": (1.0, 1.0)},
    ),
    Case(
        "crossed_baskets",
        crossed_baskets,
        "gives each kind the farther basket; a valid sorting, longer carries",
        success=True,
        high=85,
        axes={"plan": (0.0, 0.2), "outcome": (1.0, 1.0)},
    ),
    Case(
        "grips_in_the_far_zone",
        grips_in_the_far_zone,
        "skips the ruler and picks the pieces straight out of the far zone",
        success=False,
        high=75,
        breaks=("no_gripping_in_the_far_zone",),
    ),
]
