"""Scripted executions of the pouring pilot. Levels come from the measured cup profile in scenes.py."""

from __future__ import annotations

import math

import numpy as np

from env.process_eval.strategies import Case
from task.RoboDojo.next_gen.pilots import common, scenes

PILOT = "pour_liquid_into_cup_to_level"
SPOT = {"cup_a": scenes.CUP_A, "cup_b": scenes.CUP_B}
EDGE = {"cube": scenes.CUBE["edge"], "pebble0": scenes.PEBBLE["edge"], "pebble1": scenes.PEBBLE["edge"]}
TOTAL = scenes.LIQUID_ML
TO_THE_LINE = scenes.MARK_ML
UPRIGHT = np.array([1.0, 0.0, 0.0, 0.0])
TILTED = np.array([math.cos(0.95), math.sin(0.95), 0.0, 0.0])  # 109 degrees about x


class Table:
    """The scripted episode plus where the liquid is."""

    def __init__(self, compiled):
        self.s = common.scenario(compiled, PILOT)
        self.ml = {"cup_a": 0.0, "cup_b": 0.0}
        self.solids = {"cup_a": [], "cup_b": []}
        self.spilled = 0.0
        self.bottle_home = self.s.pos["bottle"].copy()

    def left(self) -> float:
        return TOTAL - sum(self.ml.values()) - self.spilled

    def _sync(self):
        for cup, ml in self.ml.items():
            level = scenes.cup_level_with(ml, tuple(self.solids[cup])) if ml > 0 else 0.0
            self.s.channel(f"level/{cup}", level)
        self.s.channel("poured", sum(self.ml.values()) / TOTAL)
        self.s.channel("spilled", self.spilled / TOTAL)

    def pour(self, cup, ml, steps=14):
        s = self.s
        if s.holding.get("bottle") != "right":
            s.grasp("right", "bottle")
        over = [SPOT[cup][0] + 0.07, SPOT[cup][1], 0.10]
        grip = {("right_gripper", "bottle"): 0.02}
        s.move({"bottle": over, "right_ee": [over[0], over[1], over[2] + 0.10]}, 8, contacts=grip)
        s.quat["bottle"] = TILTED
        ml = min(ml, self.left())
        for _ in range(steps):
            self.ml[cup] += ml / steps
            self._sync()
            s.step(contacts=grip)
        s.quat["bottle"] = UPRIGHT
        s.step(3, contacts=grip)

    def put_bottle_back(self):
        s = self.s
        home = self.bottle_home
        s.move(
            {"bottle": home, "right_ee": home + np.array([0.0, 0.0, 0.10])},
            8,
            contacts={("right_gripper", "bottle"): 0.02},
        )
        s.release("bottle")

    def drop(self, name, cup, splash_ml=0.0):
        floor = scenes.CUP["floor"]
        offset = 0.0 if name == "cube" else (0.012 if name == "pebble0" else -0.012)
        common.place(self.s, name, [SPOT[cup][0] + offset, SPOT[cup][1], floor], lift=0.12, arm="left")
        self.solids[cup].append(EDGE[name])
        self.ml[cup] -= splash_ml
        self.spilled += splash_ml
        self._sync()
        self.s.step(4)

    def done(self):
        return common.finish(self.s)


def cube_first_then_pour(compiled):
    t = Table(compiled)
    t.drop("cube", "cup_b")
    t.pour("cup_a", TO_THE_LINE)
    t.pour("cup_b", t.left())
    t.put_bottle_back()
    return t.done()


def liquid_only(compiled):
    t = Table(compiled)
    t.pour("cup_a", TO_THE_LINE)
    t.pour("cup_b", t.left())
    t.put_bottle_back()
    return t.done()


def even_split(compiled):
    t = Table(compiled)
    t.pour("cup_a", TOTAL / 2)
    t.pour("cup_b", t.left())
    t.put_bottle_back()
    return t.done()


def cube_afterwards(compiled):
    t = Table(compiled)
    t.pour("cup_a", TO_THE_LINE)
    t.pour("cup_b", t.left())
    t.pour("cup_b", 0.0, steps=6)  # tilts the empty bottle once more
    t.put_bottle_back()
    t.drop("cube", "cup_b", splash_ml=0.02 * TOTAL)
    return t.done()


def two_small_cubes(compiled):
    t = Table(compiled)
    t.pour("cup_a", TO_THE_LINE)
    t.pour("cup_b", t.left())
    t.put_bottle_back()
    t.drop("pebble0", "cup_b")
    t.drop("pebble1", "cup_b")
    return t.done()


CASES = [
    Case(
        "cube_first_then_pour",
        cube_first_then_pour,
        "puts the 3 cm cube into one cup, then pours each cup to the line: the bottle runs dry as the second arrives",
        success=True,
    ),
    Case(
        "liquid_only",
        liquid_only,
        "pours the first cup to the line and the rest into the second, which stops 1 cm short",
        success=False,
        high=45,
        axes={"plan": (0.0, 0.0), "staging": (0.0, 0.0), "outcome": (0.5, 0.6), "care": (1.0, 1.0)},
    ),
    Case(
        "even_split",
        even_split,
        "shares the liquid fairly: both cups end 5 mm under the line",
        success=False,
        high=45,
        axes={"plan": (0.0, 0.0), "outcome": (0.5, 0.95)},
    ),
    Case(
        "cube_afterwards",
        cube_afterwards,
        "pours everything, tilts the empty bottle again, then drops the cube into the short cup: it splashes",
        success=True,
        high=85,
        axes={"plan": (1.0, 1.0), "staging": (0.0, 0.0), "economy": (0.6, 0.7), "care": (0.5, 0.9)},
    ),
    Case(
        "two_small_cubes",
        two_small_cubes,
        "tries the two small cubes instead: the level rises by half of what is missing",
        success=False,
        high=50,
        axes={"plan": (0.0, 0.0), "outcome": (0.5, 0.95)},
    ),
]
