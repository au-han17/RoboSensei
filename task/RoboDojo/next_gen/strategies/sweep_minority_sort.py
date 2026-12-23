"""Scripted episodes for sweep_minority_sort (two cubes of one colour among six of another)."""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

FEW = ["few0", "few1"]
MANY = [f"many{i}" for i in range(6)]


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(4)
    by_hand, swept = (MANY, FEW) if strategy == "pick_many" else (FEW, MANY)

    def pick():
        tray = s.region("tray_in")
        for index, cube in enumerate(by_hand):
            s.carry("left", cube, tray + [-0.08 + 0.03 * index, 0.0, 0.02], 8)

    def sweep():
        s.carry("left", "pan", (-0.02, -0.20, 0.02), 10)
        s.grasp("right", "brush")
        pan = s.region("pan_in")
        half = (len(swept) + 1) // 2
        hold = {("right_gripper", "brush"): 0.02}
        for stroke in (swept[:half], swept[half:]):
            if not stroke:
                continue
            start = np.mean([s.pos[cube] for cube in stroke], axis=0) + [0.0, 0.06, 0.0]
            s.move({"brush": start, "right_ee": start + [0.0, 0.0, 0.1]}, 6, contacts=hold)
            push = {**hold, **{("brush", cube): 0.02 for cube in stroke}}
            targets = {cube: pan + [-0.04 + 0.04 * i, 0.03 * (-1) ** i, 0.01] for i, cube in enumerate(stroke)}
            targets.update({"brush": pan + [0.0, 0.09, 0.02], "right_ee": pan + [0.0, 0.09, 0.12]})
            s.move(targets, 10, contacts=push)
            s.step(1, contacts=hold)
        s.carry("right", "brush", (0.30, 0.05, 0.02), 8)

    if strategy == "sweep_first":
        sweep()
        pick()
    else:
        pick()
        sweep()
    s.go_home()
    s.step(6)
    return s.build()


def pick_the_few(compiled):
    return _play(compiled, "pick_few")


def pick_the_many(compiled):
    return _play(compiled, "pick_many")


def sweep_first(compiled):
    return _play(compiled, "sweep_first")


CASES = [
    Case("pick_the_few", pick_the_few, "picks out the two odd cubes by hand, sweeps the six others", success=True),
    Case(
        "pick_the_many",
        pick_the_many,
        "picks the six by hand and sweeps the two; the colours end up separated all the same",
        success=True,
        high=85,
        axes={"plan": (0.0, 0.5), "outcome": (1.0, 1.0)},
    ),
    Case(
        "sweep_first",
        sweep_first,
        "sweeps the mixed pile first, then picks the odd cubes out of the pan",
        success=True,
        high=92,
        axes={"staging": (0.0, 0.6), "outcome": (1.0, 1.0)},
    ),
]
