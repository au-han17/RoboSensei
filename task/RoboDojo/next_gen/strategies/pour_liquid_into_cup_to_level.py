"""Scripted episodes for pour_liquid_into_cup_to_level.

Nominal scene: bottle, mug and goblet stand in a row behind the two coasters. The mug is as far from
one coaster as from the other, the goblet is next to the right one, so the mug belongs on the left
coaster. A tilted bottle (1.2 rad) pours one percent of a cup per step into the cup under its spout.
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
UPRIGHT = np.array([1.0, 0.0, 0.0, 0.0])
TILTED = np.array([np.cos(0.6), np.sin(0.6), 0.0, 0.0])  # 1.2 rad about x: the liquid runs
HALF_TILTED = np.array([np.cos(0.45), np.sin(0.45), 0.0, 0.0])  # 0.9 rad: tilted, not yet running
OVER_CUP = np.array([0.0, 0.11 * np.sin(1.2), 0.12])  # bottle position that puts the tilted spout over a cup
FLOW = 0.01  # cup fill per step
NEAR = {"mug": "seat0", "goblet": "seat1"}
FAR = {"mug": "seat1", "goblet": "seat0"}
ARM = {"mug": "left", "goblet": "right"}
HOLD = {("left_gripper", "bottle"): 0.02}


class Bar(Scenario):
    """A scenario in which the bottle fills the cup it is pouring into."""

    def __init__(self, compiled):
        self.into = None
        super().__init__(compiled)

    def step(self, count=1, *, contacts=None):
        for _ in range(count):
            if self.into is not None:
                self.channels[f"fill/{self.into}"] += FLOW
            super().step(1, contacts=contacts)


def _play(compiled, strategy):
    s = Bar(compiled)
    s.step(4)
    rest = s.pos["bottle"].copy()
    levels = {"mug": s.params["mug_level"], "goblet": s.params["goblet_level"]}

    def seat(seats):
        for cup, name in seats.items():
            s.carry(ARM[cup], cup, s.region(name) + [0.0, 0.0, 0.02], 40)

    def run_until(cup, level):
        s.quat["bottle"] = TILTED
        s.into = cup
        while s.channels[f"fill/{cup}"] < level - 1e-9:
            s.step(contacts=HOLD)
        s.into = None
        s.quat["bottle"] = UPRIGHT
        s.step(4, contacts=HOLD)

    def pour(cup, level, early=False):
        spot = s.pos[cup] + OVER_CUP
        if early:  # the bottle goes over while it is still 8 cm short of the cup
            back = (s.pos["bottle"] - spot) * [1.0, 1.0, 0.0]
            short = spot + 0.08 * back / np.linalg.norm(back)
            s.move({"bottle": short, "left_ee": short + UP}, 24, contacts=HOLD)
            s.quat["bottle"] = HALF_TILTED
            s.step(1, contacts=HOLD)
            s.move({"bottle": spot, "left_ee": spot + UP}, 6, contacts=HOLD)
        else:
            s.move({"bottle": spot, "left_ee": spot + UP}, 30, contacts=HOLD)
        run_until(cup, level)

    def bottle_back():
        s.move({"bottle": rest, "left_ee": rest + UP}, 30, contacts=HOLD)
        s.release("bottle")

    if strategy == "pour_first":
        s.grasp("left", "bottle")
        for cup, level in levels.items():
            pour(cup, level)
        bottle_back()
        seat(NEAR)
    else:
        seat(FAR if strategy == "far" else NEAR)
        s.grasp("left", "bottle")
        if strategy == "top_up":
            pour("mug", 0.40)
            run_until("mug", levels["mug"])
        else:
            pour("mug", 0.75 if strategy == "overfill" else levels["mug"], early=strategy == "early_tilt")
        if strategy == "small_pours":
            pour("goblet", 0.28)
            run_until("goblet", 0.32)
            run_until("goblet", levels["goblet"])
        else:
            pour("goblet", levels["goblet"])
        bottle_back()
    s.go_home()
    s.step(6)
    return s.build()


def seat_then_pour_to_the_mark(compiled):
    return _play(compiled, "expert")


def cups_on_the_far_coasters(compiled):
    return _play(compiled, "far")


def pours_before_seating(compiled):
    return _play(compiled, "pour_first")


def tilts_before_the_cup(compiled):
    return _play(compiled, "early_tilt")


def tops_up_the_mug(compiled):
    return _play(compiled, "top_up")


def goblet_in_small_pours(compiled):
    return _play(compiled, "small_pours")


def overfills_the_mug(compiled):
    return _play(compiled, "overfill")


CASES = [
    Case(
        "seat_then_pour_to_the_mark",
        seat_then_pour_to_the_mark,
        "seats each cup on its near coaster, then one pour per cup, each stopped on its level",
        success=True,
    ),
    Case(
        "cups_on_the_far_coasters",
        cups_on_the_far_coasters,
        "carries the goblet across to the left coaster and the mug to the right one, then pours as well as before",
        success=True,
        high=93,
        axes={"plan": (0.45, 0.55), "outcome": (1.0, 1.0)},
    ),
    Case(
        "pours_before_seating",
        pours_before_seating,
        "fills both cups where they stand and carries them full to the coasters; identical final state",
        success=True,
        high=91,
        axes={"plan": (0.45, 0.55), "care": (0.7, 0.8), "outcome": (1.0, 1.0)},
    ),
    Case(
        "tilts_before_the_cup",
        tilts_before_the_cup,
        "the bottle is already tilted 8 cm before its spout is over the mug; identical final state",
        success=True,
        high=97,
        axes={"staging": (0.55, 0.7), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "tops_up_the_mug",
        tops_up_the_mug,
        "stops the first pour at 0.40 and tops the mug up with a second one; identical final state",
        success=True,
        high=96,
        axes={"staging": (0.6, 0.75), "economy": (0.78, 0.88), "outcome": (1.0, 1.0)},
    ),
    Case(
        "goblet_in_small_pours",
        goblet_in_small_pours,
        "the mug in one pour, the goblet stopped at 0.28 and 0.32 before it reaches 0.35; identical final state",
        success=True,
        high=99,
        axes={"economy": (0.7, 0.8), "staging": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "overfills_the_mug",
        overfills_the_mug,
        "lets the mug run to 0.75 instead of 0.60; the goblet is right",
        success=False,
        high=68,
    ),
]
