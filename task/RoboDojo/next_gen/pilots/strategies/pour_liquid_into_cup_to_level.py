"""Scripted executions of the pour pilot: the reference, variants that are as good, and the lures.

Every execution is computed from the sampled scene, so it runs on any seed (``build(compiled, seed)``). Levels
follow ``layouts.level_with``: water in the measured cavity of the mug, pushed up by what stands in it.
"""

from __future__ import annotations

from functools import partial
import math

import numpy as np

from kata.strategies import Case
from task.RoboDojo.next_gen.pilots import common, layouts

PILOT = "pour_liquid_into_cup_to_level"
ALL = layouts.LIQUID_LEVEL  # amounts of water are given as the level they would have in an empty mug
UPRIGHT = np.array([1.0, 0.0, 0.0, 0.0])
TILTED = np.array([math.cos(1.1), math.sin(1.1), 0.0, 0.0])  # 126 degrees about x


class Table:
    """The scripted episode plus where the water is."""

    def __init__(self, compiled, seed):
        self.s = common.scenario(compiled, PILOT, seed=seed)
        self.scene = layouts.sample(PILOT, seed)
        self.water = {"mug_a": 0.0, "mug_b": 0.0}
        self.solids = {"mug_a": {}, "mug_b": {}}
        self.spilled = 0.0
        self.home = {name: self.s.pos[name].copy() for name in self.scene}
        self.hand = common.arm_for(float(self.home["bottle"][0]))

    def left(self) -> float:
        return ALL - sum(self.water.values()) - self.spilled

    def needed(self, mug) -> float:
        """Water that is still missing for the line, with what stands in the mug."""
        under = sum(w * d * min(layouts.LINE, h) for w, d, h in self.solids[mug].values())
        return layouts.LINE - under / layouts.MUG_AREA - self.water[mug]

    def _sync(self):
        for mug, water in self.water.items():
            level = layouts.level_with(water, list(self.solids[mug].values())) if water > 0 else 0.0
            self.s.channel(f"level/{mug}", level)
        self.s.channel("spilled", self.spilled / ALL)

    def pour(self, mug, amount=None, steps=30, spill=0.0):
        s = self.s
        grip = {(f"{self.hand}_gripper", "bottle"): 0.02}
        if "bottle" not in s.holding:
            s.grasp(self.hand, "bottle")
        over = [*layouts.mug_axis(self.scene[mug]), 0.16]
        s.move({"bottle": over, f"{self.hand}_ee": [over[0], over[1], over[2] + 0.10]}, 20, contacts=grip)
        s.quat["bottle"] = TILTED
        amount = min(self.needed(mug) if amount is None else amount, self.left())
        for _ in range(steps):
            self.water[mug] += (amount - spill) / steps
            self.spilled += spill / steps
            self._sync()
            s.step(contacts=grip)
        s.quat["bottle"] = UPRIGHT
        s.step(25, contacts=grip)

    def bottle_back(self):
        s, home = self.s, self.home["bottle"]
        grip = {(f"{self.hand}_gripper", "bottle"): 0.02}
        s.move({"bottle": home, f"{self.hand}_ee": home + np.array([0.0, 0.0, 0.10])}, 20, contacts=grip)
        s.release("bottle")

    def put_in(self, name, mug):
        side = 0.0 if not self.solids[mug] else 0.012
        goal = [*(layouts.mug_axis(self.scene[mug]) + (side, 0.0)), layouts.MUG_FLOOR]
        arm = common.arm_for(float(self.s.pos[name][0]))
        common.place(self.s, name, goal, lift=0.14, arm=arm)
        self.solids[mug][name] = layouts.SOLIDS[name]
        self._sync()
        self.s.step(12)

    def take_out(self, name, mug):
        self.solids[mug].pop(name)
        self._sync()
        common.place(self.s, name, self.home[name], lift=0.14, arm=common.arm_for(float(self.home[name][0])))
        self.s.step(12)

    def done(self):
        return common.finish(self.s)


def water_then_cube(compiled, seed=0, *, first="mug_a", second="mug_b"):
    t = Table(compiled, seed)
    t.pour(first)
    t.pour(second)
    t.bottle_back()
    t.put_in("cube", second)
    return t.done()


def cube_before(compiled, seed=0, *, into="mug_a"):
    """The cube is in one of the mugs from the start, so the water suffices for both lines."""
    t = Table(compiled, seed)
    t.put_in("cube", into)
    t.pour("mug_a")
    t.pour("mug_b")
    t.bottle_back()
    return t.done()


def only_water(compiled, seed=0):
    t = Table(compiled, seed)
    t.pour("mug_a")
    t.pour("mug_b")
    t.bottle_back()
    return t.done()


def even_split(compiled, seed=0):
    t = Table(compiled, seed)
    t.pour("mug_a", ALL / 2)
    t.pour("mug_b", t.left())
    t.bottle_back()
    return t.done()


def wrong_solid(compiled, seed=0, *, name="small_cube", swap=False):
    t = Table(compiled, seed)
    t.pour("mug_a")
    t.pour("mug_b")
    t.bottle_back()
    t.put_in(name, "mug_b")
    if swap:
        t.take_out(name, "mug_b")
        t.put_in("cube", "mug_b")
    return t.done()


def levels_out(compiled, seed=0):
    """Pours a little into each mug in turn, runs dry with both short, and needs two solids and the last drops."""
    t = Table(compiled, seed)
    for mug, amount in (("mug_a", 0.018), ("mug_b", 0.018), ("mug_a", 0.007), ("mug_b", 0.0)):
        if amount:
            t.pour(mug, amount)
    t.bottle_back()
    t.put_in("small_cube", "mug_a")
    t.put_in("cube", "mug_b")
    t.pour("mug_a")
    t.pour("mug_b")
    t.bottle_back()
    return t.done()


def pours_beside(compiled, seed=0):
    """As the reference, but a tenth of the water misses the first mug, and the cube cannot make up for that."""
    t = Table(compiled, seed)
    t.pour("mug_a", t.needed("mug_a") + 0.1 * ALL, spill=0.1 * ALL)
    t.pour("mug_b")
    t.bottle_back()
    t.put_in("cube", "mug_b")
    return t.done()


CASES = [
    Case(
        "water_then_cube",
        water_then_cube,
        "fills one mug to the line, empties the bottle into the other, then raises that one with the 3.6 cm cube",
        success=True,
        low=99,
    ),
    Case(
        "other_mug_first",
        partial(water_then_cube, first="mug_b", second="mug_a"),
        "the same with the mugs exchanged",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "cube_before",
        cube_before,
        "puts the cube into the first mug before pouring: the water then suffices for both",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "cube_before_in_second",
        partial(cube_before, into="mug_b"),
        "puts the cube into the second mug before pouring",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "small_cube_then_swap",
        partial(wrong_solid, swap=True),
        "tries the small cube, sees that the water is still too low, and swaps it for the right one",
        success=True,
        low=93,
        high=98,
        axes={"plan": (1.0, 1.0), "economy": (0.7, 0.8)},
    ),
    Case(
        "levels_out",
        levels_out,
        "pours a little into each mug in turn and needs two solids and more pours in the end",
        success=True,
        high=80,
        axes={"plan": (0.4, 0.6), "staging": (0.0, 0.1), "economy": (0.3, 0.5)},
    ),
    Case(
        "only_water",
        only_water,
        "stops when the bottle is empty: the second mug is 18 mm short",
        success=False,
        high=50,
        axes={"plan": (0.0, 0.0), "outcome": (0.45, 0.55), "staging": (1.0, 1.0)},
    ),
    Case(
        "even_split",
        even_split,
        "shares the water fairly: both mugs end 9 mm short",
        success=False,
        high=45,
        axes={"plan": (0.0, 0.0), "outcome": (0.6, 0.7), "staging": (0.6, 0.7)},
    ),
    Case(
        "small_cube",
        wrong_solid,
        "makes up for the missing water with the cube that is too small",
        success=False,
        high=60,
        axes={"plan": (0.0, 0.0), "outcome": (0.8, 0.9)},
    ),
    Case(
        "post",
        partial(wrong_solid, name="post"),
        "takes the solid with the most volume, but half of it stays above the water",
        success=False,
        high=60,
        axes={"plan": (0.0, 0.0), "outcome": (0.8, 0.9)},
    ),
    Case(
        "pours_beside",
        pours_beside,
        "as the reference, but a tenth of the water goes beside the first mug",
        success=False,
        high=80,
        axes={"care": (0.0, 0.4), "plan": (1.0, 1.0)},
    ),
]
