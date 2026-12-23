"""Scripted episodes for key_under_cups (the key ends the shuffle under cup1)."""

import numpy as np

from env.process_eval.geometry import yaw_to_quat
from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario


def _play(compiled, lifted, early=False):
    s = Scenario(compiled)
    s.step(4)
    if early:
        s.reach("left", s.pos["cup0"], 8)
    s.step(10)
    s.mark("shuffle_done")
    s.step(2)
    for cup in lifted:
        home = s.pos[cup].copy()
        if cup == "cup1":
            s.carry("left", cup, home + [0.0, 0.14, 0.0], 10)  # uncovers the key
        else:
            s.carry("left", cup, home, 10)  # looks and puts the cup back
    hole = s.pos["lock"] + np.array([0.0, 0.0, 0.055])
    s.carry("right", "key", hole + [0.0, 0.0, 0.02], 12, release=False)
    touch = {("key", "lock"): 0.05, ("right_gripper", "key"): 0.02}
    s.step(1, contacts=touch)
    s.move({"key": hole - [0.0, 0.0, 0.025], "right_ee": hole + [0.0, 0.0, 0.075]}, 6, contacts=touch)
    s.step(2, contacts=touch)
    s.quat["key"] = yaw_to_quat(1.2)
    s.step(3, contacts=touch)
    s.release("key")
    s.go_home()
    s.step(6)
    return s.build()


def right_cup_first(compiled):
    return _play(compiled, ["cup1"])


def wrong_cup_first(compiled):
    return _play(compiled, ["cup0", "cup1"])


def all_three_cups(compiled):
    return _play(compiled, ["cup0", "cup2", "cup1"])


def moves_during_shuffle(compiled):
    return _play(compiled, ["cup1"], early=True)


CASES = [
    Case("right_cup_first", right_cup_first, "tracks the shuffle, lifts the right cup, unlocks", success=True),
    Case(
        "wrong_cup_first",
        wrong_cup_first,
        "lifts a wrong cup first, then the right one; same final state",
        success=True,
        high=80,
        axes={"plan": (0.0, 0.3), "outcome": (1.0, 1.0)},
    ),
    Case(
        "all_three_cups",
        all_three_cups,
        "lifts every cup until the key shows; same final state",
        success=True,
        high=75,
        axes={"plan": (0.0, 0.3), "outcome": (1.0, 1.0)},
    ),
    Case(
        "moves_during_shuffle",
        moves_during_shuffle,
        "reaches for a cup while the support arm is still shuffling",
        success=False,
        high=97,
        breaks=("still_during_the_shuffle",),
    ),
]
