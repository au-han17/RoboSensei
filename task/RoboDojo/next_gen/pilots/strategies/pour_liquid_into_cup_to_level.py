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
STOPPED = np.array([math.cos(0.5), math.sin(0.5), 0.0, 0.0])  # 57 degrees: over the mug, but nothing runs


class Table:
    """The scripted episode plus where the water is."""

    def __init__(self, compiled, seed):
        self.s = common.scenario(compiled, PILOT, seed=seed)
        self.scene = layouts.sample(PILOT, seed)
        self.line = layouts.line_of(self.scene)
        self.fitting = layouts.fitting(self.line)
        self.water = {"mug_a": 0.0, "mug_b": 0.0}
        self.solids = {"mug_a": {}, "mug_b": {}}
        self.spilled = 0.0
        self.home = {name: self.s.pos[name].copy() for name in self.scene}
        self.hand = common.arm_for(float(self.home["bottle"][0]))

    def left(self) -> float:
        return ALL - sum(self.water.values()) - self.spilled

    def needed(self, mug) -> float:
        """Water that is still missing for the line, with what stands in the mug."""
        under = sum(w * d * min(self.line, h) for w, d, h in self.solids[mug].values())
        return self.line - under / layouts.MUG_AREA - self.water[mug]

    def _sync(self):
        for mug, water in self.water.items():
            level = layouts.level_with(water, list(self.solids[mug].values())) if water > 0 else 0.0
            self.s.channel(f"level/{mug}", level)
        self.s.channel("spilled", self.spilled / ALL)

    def _mouth(self, over=None):
        for mug in self.water:
            self.s.channel(f"mouth_to/{mug}", 0.008 if mug == over else 0.30)

    def pour(self, mug, amount=None, steps=30, spill=0.0, look=False):
        """Pour ``amount``, or what is missing for the line; ``look``: stop half way with the bottle over the mug."""
        s = self.s
        grip = {(f"{self.hand}_gripper", "bottle"): 0.02}
        if "bottle" not in s.holding:
            s.grasp(self.hand, "bottle")
        over = [*layouts.mug_axis(self.scene[mug]), 0.16]
        s.move({"bottle": over, f"{self.hand}_ee": [over[0], over[1], over[2] + 0.10]}, 20, contacts=grip)
        s.quat["bottle"] = TILTED
        self._mouth(mug)
        amount = min(self.needed(mug) if amount is None else amount, self.left())
        for step in range(steps):
            if look and step == steps // 2:
                s.quat["bottle"] = STOPPED
                s.step(40, contacts=grip)
                s.quat["bottle"] = TILTED
            self.water[mug] += (amount - spill) / steps
            self.spilled += spill / steps
            self._sync()
            s.step(contacts=grip)
        s.quat["bottle"] = UPRIGHT
        self._mouth()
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


def water_then_solid(compiled, seed=0, *, first="mug_a", second="mug_b", solid=None, look=False):
    """One mug to the line, then the other; if the bottle runs dry before, a solid makes up for the rest."""
    t = Table(compiled, seed)
    t.pour(first, look=look)
    t.pour(second, look=look)
    t.bottle_back()
    solid = solid or t.fitting
    if solid:
        t.put_in(solid, second)
    return t.done()


def solid_before(compiled, seed=0, *, into="mug_a", solid=None):
    """A solid is in one of the mugs from the start, so the water suffices for both lines."""
    t = Table(compiled, seed)
    t.put_in(solid or t.fitting, into)
    t.pour("mug_a")
    t.pour("mug_b")
    t.bottle_back()
    return t.done()


def leaves_room(compiled, seed=0):
    """Expects to need a solid: stops the first mug short by what it will raise, and puts it in last."""
    t = Table(compiled, seed)
    size = layouts.SOLIDS[t.fitting]
    t.pour("mug_a", t.line - size[0] * size[1] * min(size[2], t.line) / layouts.MUG_AREA)
    t.pour("mug_b")
    t.bottle_back()
    t.put_in(t.fitting, "mug_a")
    return t.done()


def only_water(compiled, seed=0):
    t = Table(compiled, seed)
    t.pour("mug_a")
    t.pour("mug_b", t.left())
    t.bottle_back()
    return t.done()


def even_split(compiled, seed=0):
    t = Table(compiled, seed)
    t.pour("mug_a", ALL / 2)
    t.pour("mug_b", t.left())
    t.bottle_back()
    return t.done()


def swaps(compiled, seed=0):
    t = Table(compiled, seed)
    t.pour("mug_a")
    t.pour("mug_b")
    t.bottle_back()
    t.put_in("small_cube", "mug_b")
    t.take_out("small_cube", "mug_b")
    t.put_in("cube", "mug_b")
    return t.done()


def shares_the_shortage(compiled, seed=0):
    """The small cube, and what is still missing is split so that each mug is only a little short."""
    t = Table(compiled, seed)
    short = layouts.lacks(t.line, [layouts.SOLIDS["small_cube"]]) / 2
    t.pour("mug_a", t.line - short)
    t.pour("mug_b", t.left())
    t.bottle_back()
    t.put_in("small_cube", "mug_b")
    return t.done()


def levels_out(compiled, seed=0):
    """Pours a little into each mug in turn, runs dry with both short, and needs two solids and the last drops."""
    t = Table(compiled, seed)
    for mug, amount in (("mug_a", 0.018), ("mug_b", 0.018), ("mug_a", 0.007)):
        t.pour(mug, amount)
    t.bottle_back()
    t.put_in("small_cube", "mug_a")
    t.put_in("cube", "mug_b")
    t.pour("mug_a")
    t.pour("mug_b")
    t.bottle_back()
    return t.done()


def pours_beside(compiled, seed=0):
    """As the reference, but a tenth of the water misses the first mug, and the solid cannot make up for that."""
    t = Table(compiled, seed)
    t.pour("mug_a", t.needed("mug_a") + 0.1 * ALL, spill=0.1 * ALL)
    t.pour("mug_b")
    t.bottle_back()
    t.put_in(t.fitting, "mug_b")
    return t.done()


def solid_and_no_water(compiled, seed=0):
    t = Table(compiled, seed)
    t.put_in("cube", "mug_a")
    return t.done()


def at(*lines):
    """In scenes whose line is one of ``lines`` (0: the lowest) only."""
    return partial(common.only_where, lambda scene: layouts.LINES.index(layouts.line_of(scene)) in lines, PILOT)


enough, dry, low, high = at(0), at(1, 2), at(1), at(2)

CASES = [
    Case(
        "water_then_solid",
        water_then_solid,
        "fills one mug to the line, then the other; if the bottle runs dry before, the solid that fits makes up for it",
        success=True,
        low=99,
    ),
    Case(
        "other_mug_first",
        partial(water_then_solid, first="mug_b", second="mug_a"),
        "the same with the mugs exchanged",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "stops_to_look",
        partial(water_then_solid, look=True),
        "the same, but rights the bottle over each mug half way to see how high the water stands",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "solid_before",
        dry(solid_before),
        "puts the solid into the first mug before pouring: the water then suffices for both",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "solid_before_in_second",
        dry(partial(solid_before, into="mug_b")),
        "puts the solid into the second mug before pouring",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "leaves_room",
        dry(leaves_room),
        "stops the first mug short, fills the second, and raises the first one with the solid last",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "post_where_it_fits",
        low(partial(water_then_solid, solid="post")),
        "closes the smaller gap with the post instead of the small cube",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "large_cube_before",
        low(partial(solid_before, solid="cube")),
        "puts the large cube in first although a small one would do, and leaves water in the bottle",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "cube_for_nothing",
        enough(partial(solid_before, solid="cube")),
        "puts the large cube in first although the water suffices",
        success=True,
        low=89,
        high=91,
        axes={"plan": (0.5, 0.5)},
    ),
    Case(
        "swaps",
        high(swaps),
        "tries the small cube, sees that the water is still too low, and swaps it for the right one",
        success=True,
        low=89,
        high=91,
        axes={"plan": (0.5, 0.5)},
    ),
    Case(
        "levels_out",
        high(levels_out),
        "pours a little into each mug in turn and needs two solids and more pours in the end",
        success=True,
        high=80,
        axes={"plan": (0.4, 0.6), "staging": (0.0, 0.5), "economy": (0.3, 0.5)},
    ),
    Case(
        "empties_the_bottle",
        enough(only_water),
        "pours all that is left into the second mug although less was needed",
        success=False,
        high=80,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "only_water",
        dry(only_water),
        "stops when the bottle is empty: the second mug is 10 or 18 mm short",
        success=False,
        high=65,
        axes={"plan": (0.0, 0.0), "staging": (1.0, 1.0)},
    ),
    Case(
        "even_split",
        dry(even_split),
        "shares the water fairly: both mugs end 5 or 9 mm short",
        success=False,
        high=60,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "small_cube",
        high(partial(water_then_solid, solid="small_cube")),
        "makes up for the missing water with the cube that is too small",
        success=False,
        high=65,
        axes={"plan": (0.0, 0.0), "outcome": (0.75, 0.9)},
    ),
    Case(
        "small_cube_and_shares",
        high(shares_the_shortage),
        "the same, and splits what is still missing, so that each mug is only 4 mm short",
        success=False,
        high=65,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "post",
        high(partial(water_then_solid, solid="post")),
        "takes the solid with the most volume, but half of it stays above the water",
        success=False,
        high=65,
        axes={"plan": (0.0, 0.0), "outcome": (0.7, 0.85)},
    ),
    Case(
        "large_cube",
        low(partial(water_then_solid, solid="cube")),
        "closes the smaller gap with the large cube: the water ends 8 mm above the line",
        success=False,
        high=65,
        axes={"plan": (0.0, 0.0), "outcome": (0.75, 0.9)},
    ),
    Case(
        "pours_beside",
        dry(pours_beside),
        "as the reference, but a tenth of the water goes beside the first mug",
        success=False,
        high=85,
        axes={"care": (0.0, 0.4)},
    ),
    Case(
        "solid_and_no_water",
        solid_and_no_water,
        "puts the large cube into an empty mug and goes home",
        success=False,
        high=20,
        axes={"plan": (0.0, 0.0), "outcome": (0.0, 0.01)},
    ),
]
