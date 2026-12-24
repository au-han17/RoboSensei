"""Scripted executions of the pour pilot: the reference, variants that are as good, and the lures.

Every execution is computed from the sampled scene, so it runs on any seed (``build(compiled, seed)``). Levels
follow ``layouts.level_with``: water in the measured cavity of the mug, pushed up by what stands in it. Amounts of
water are given as the level they would have in an empty mug.
"""

from __future__ import annotations

from functools import partial
import math

import numpy as np

from kata.strategies import Case
from task.RoboDojo.next_gen.pilots import common, layouts

PILOT = "pour_liquid_into_cup_to_level"
UPRIGHT = np.array([1.0, 0.0, 0.0, 0.0])
TILTED = np.array([math.cos(1.1), math.sin(1.1), 0.0, 0.0])  # 126 degrees about x
STOPPED = np.array([math.cos(0.5), math.sin(0.5), 0.0, 0.0])  # 57 degrees: over the mug, but nothing runs

SPLASH = 0.36  # share of a pour that goes over the rim off a post: 0.11 to 0.56 in nine runs in the simulator


class Table:
    """The scripted episode plus where the water is."""

    def __init__(self, compiled, seed):
        self.s = common.scenario(compiled, PILOT, seed=seed)
        self.scene = layouts.sample(PILOT, seed)
        self.line = layouts.line_of(self.scene)
        self.all = layouts.water_of(self.scene)
        self.fitting = layouts.fitting(self.scene)
        self.water = {"mug_a": 0.0, "mug_b": 0.0}
        self.solids = {"mug_a": {}, "mug_b": {}}
        self.spilled = 0.0
        self.home = {name: self.s.pos[name].copy() for name in self.scene}
        self.hand = common.arm_for(float(self.home["bottle"][0]))

    def stone(self, kind: str) -> str:
        return next(name for name in layouts.SOLIDS if layouts.stone_of(self.scene[name]) == kind)

    def left(self) -> float:
        return self.all - sum(self.water.values()) - self.spilled

    def needed(self, mug) -> float:
        """Water that is still missing for the line, with what stands in the mug."""
        under = sum(layouts.pushed_aside(size, self.line) for size in self.solids[mug].values())
        return self.line - under / layouts.MUG_AREA - self.water[mug]

    def _sync(self):
        for mug, water in self.water.items():
            level = layouts.level_with(water, list(self.solids[mug].values())) if water > 0 else 0.0
            self.s.channel(f"level/{mug}", level)
        self.s.channel("spilled", self.spilled / self.all)

    def _mouth(self, over=None):
        for mug in self.water:
            self.s.channel(f"mouth_to/{mug}", 0.008 if mug == over else 0.30)

    def pour(self, mug, amount=None, steps=180, spill=0.0, look=False):
        """Pour ``amount``, or what is missing for the line, as slowly as in the simulator; ``look``: stop half way with
        the bottle over the mug. Off a solid that stands higher than the rim, a share of the jet splashes over it."""
        s = self.s
        grip = {(f"{self.hand}_gripper", "bottle"): 0.02}
        if "bottle" not in s.holding:
            s.grasp(self.hand, "bottle")
        over = [*layouts.mug_axis(self.scene[mug]), 0.16]
        s.move({"bottle": over, f"{self.hand}_ee": [over[0], over[1], over[2] + 0.10]}, 20, contacts=grip)
        s.quat["bottle"] = TILTED
        self._mouth(mug)
        amount = min(self.needed(mug) if amount is None else amount, self.left())
        if any(size[2] > layouts.MUG_DEPTH for size in self.solids[mug].values()):
            amount = min(amount / (1 - SPLASH), self.left())
            spill = SPLASH * amount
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
        size = self.scene[name].size
        height = layouts.MUG_FLOOR + (0.0 if layouts.goes_in(size) else layouts.MUG_DEPTH)
        goal = [*(layouts.mug_axis(self.scene[mug]) + (side, 0.0)), height]
        arm = common.arm_for(float(self.s.pos[name][0]))
        common.place(self.s, name, goal, lift=0.14, arm=arm)
        if layouts.goes_in(size):
            self.solids[mug][name] = size
        self._sync()
        self.s.step(12)

    def take_out(self, name, mug):
        self.solids[mug].pop(name)
        self._sync()
        common.place(self.s, name, self.home[name], lift=0.14, arm=common.arm_for(float(self.home[name][0])))
        self.s.step(12)

    def tip(self, source, mug):
        """Pour from one mug into the other what is missing there for the line."""
        amount = self.needed(mug)
        arm = common.arm_for(float(self.s.pos[source][0]))
        self.s.grasp(arm, source)
        self.s.quat[source] = np.array([math.cos(0.4), math.sin(0.4), 0.0, 0.0])
        for _ in range(8):
            self.water[source] -= amount / 8
            self.water[mug] += amount / 8
            self._sync()
            self.s.step()
        self.s.quat[source] = UPRIGHT
        self.s.release(source)
        self.s.step(12)

    def done(self):
        return common.finish(self.s)


def water_then_solid(compiled, seed=0, *, first="mug_a", second="mug_b", stone=None, look=False):
    """One mug to the line, then the other; if the bottle runs dry before, a solid makes up for the rest."""
    t = Table(compiled, seed)
    t.pour(first, look=look)
    t.pour(second, look=look)
    t.bottle_back()
    solid = t.stone(stone) if stone else t.fitting
    if solid:
        t.put_in(solid, second)
    return t.done()


def first_mug_off(compiled, seed=0, *, by=0.0028):
    """As the reference, but the first mug misses the line by a little less than the instruction allows."""
    t = Table(compiled, seed)
    t.pour("mug_a", t.needed("mug_a") + by)
    t.pour("mug_b")
    t.bottle_back()
    t.put_in(t.fitting, "mug_b")
    return t.done()


def shows(scene, by=0.0028) -> bool:
    """Whether the second mug ends outside the 3 mm when the first is ``by`` too full."""
    if (stone := layouts.fitting(scene)) is None:
        return False
    line = layouts.line_of(scene)
    rest = layouts.water_of(scene) - line - by
    return abs(layouts.level_with(rest, [scene[stone].size]) - line) > 0.0033


def reads_the_tilt(compiled, seed=0):
    """Tips the bottle over a mug, sees how far it has to go until water comes, and puts the solid in first."""
    t = Table(compiled, seed)
    t.pour("mug_a", 0.0)
    t.put_in(t.fitting, "mug_a")
    t.pour("mug_a")
    t.pour("mug_b")
    t.bottle_back()
    return t.done()


def solid_before(compiled, seed=0, *, into="mug_a", stone=None):
    """A solid is in one of the mugs from the start, so the water suffices for both lines."""
    t = Table(compiled, seed)
    t.put_in(t.stone(stone) if stone else t.fitting, into)
    t.pour("mug_a")
    t.pour("mug_b")
    t.bottle_back()
    return t.done()


def solid_between(compiled, seed=0, *, stone=None):
    """One mug to the line, then a solid into the other one while it is dry, then the second pour."""
    t = Table(compiled, seed)
    t.pour("mug_a")
    t.put_in(t.stone(stone) if stone else t.fitting, "mug_b")
    t.pour("mug_b")
    t.bottle_back()
    return t.done()


def levels(compiled, seed=0, *, solid_first=True):
    """Both mugs end equally short; one solid, and some water poured from mug to mug, before the solid or after it."""
    t = Table(compiled, seed)
    t.pour("mug_a", t.all / 2)
    t.pour("mug_b", t.left())
    t.bottle_back()
    if solid_first:
        t.put_in(t.fitting, "mug_b")
    t.tip("mug_b", "mug_a")
    if not solid_first:
        t.put_in(t.fitting, "mug_b")
    return t.done()


def raises_by(t: Table, name: str) -> float:
    return layouts.pushed_aside(t.scene[name].size, t.line) / layouts.MUG_AREA


def leaves_room(compiled, seed=0):
    """Expects to need a solid: stops the first mug short by what it will raise, and puts it in last."""
    t = Table(compiled, seed)
    t.pour("mug_a", t.line - raises_by(t, t.fitting))
    t.pour("mug_b")
    t.bottle_back()
    t.put_in(t.fitting, "mug_a")
    return t.done()


def careful_start(compiled, seed=0):
    """Half of the line into each mug, then a solid into one of them, then both to the line."""
    t = Table(compiled, seed)
    t.pour("mug_a", t.line / 2)
    t.pour("mug_b", t.line / 2)
    t.bottle_back()
    t.put_in(t.fitting, "mug_a")
    t.pour("mug_a")
    t.pour("mug_b")
    t.bottle_back()
    return t.done()


def shares(compiled, seed=0, *, stones=()):
    """Stops the first mug short, by half of what will be missing in the end, and may fill up both with solids."""
    t = Table(compiled, seed)
    sizes = [layouts.STONES[stone] for stone in stones] if len(stones) == 1 else []
    t.pour("mug_a", t.line - layouts.lacks(t.scene, sizes) / 2)
    t.pour("mug_b", t.left())
    t.bottle_back()
    for stone, mug in zip(stones, ("mug_b", "mug_a"), strict=False):
        t.put_in(t.stone(stone), mug)
    return t.done()


def only_water(compiled, seed=0):
    t = Table(compiled, seed)
    t.pour("mug_a")
    t.pour("mug_b", t.left())
    t.bottle_back()
    return t.done()


def swaps(compiled, seed=0):
    t = Table(compiled, seed)
    t.pour("mug_a")
    t.pour("mug_b")
    t.bottle_back()
    t.put_in(t.stone("small_cube"), "mug_b")
    t.take_out(t.stone("small_cube"), "mug_b")
    t.put_in(t.stone("cube"), "mug_b")
    return t.done()


def pours_beside(compiled, seed=0):
    """As the reference, but a tenth of the water misses the first mug, and the solid cannot make up for that."""
    t = Table(compiled, seed)
    t.pour("mug_a", t.needed("mug_a") + 0.1 * t.all, spill=0.1 * t.all)
    t.pour("mug_b")
    t.bottle_back()
    t.put_in(t.fitting, "mug_b")
    return t.done()


def solid_and_no_water(compiled, seed=0):
    t = Table(compiled, seed)
    t.put_in(t.fitting, "mug_a")
    return t.done()


def where(kinds, stones=()):
    """In scenes where nothing is needed (0), a little is missing (1) or much (2), and which hold these stones."""

    def there(scene) -> bool:
        missing = layouts.lacks(scene)
        kind = 0 if missing <= 0 else 1 if missing < 0.014 else 2
        return kind in kinds and set(stones) <= {layouts.stone_of(scene[name]) for name in layouts.SOLIDS}

    return partial(common.only_where, there, PILOT)


def with_fitting(*stones):
    """In scenes where one of these stones is the one that fits."""

    def there(scene) -> bool:
        return layouts.stone_of(scene[name]) in stones if (name := layouts.fitting(scene)) else False

    return partial(common.only_where, there, PILOT)


enough, dry = where({0}), where({1, 2})
low, tall = with_fitting("small_cube", "cube"), with_fitting("post")  # lower or higher than the rim of a mug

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
        "solid_between",
        low(solid_between),
        "fills one mug, sees that the rest will not do, puts the solid into the dry one and pours again",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "pours_onto_the_post",
        tall(solid_between),
        "the same with the post, the right solid but higher than the rim: a third of the second pour splashes off it",
        success=False,
        high=60,
        axes={"staging": (1.0, 1.0), "plan": (0.0, 0.0), "care": (0.0, 0.0)},
    ),
    Case(
        "large_cube_between",
        where({1}, ["cube"])(partial(solid_between, stone="cube")),
        "the same with the 3.7 cm cube although a smaller solid would do, and leaves water in the bottle",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "solid_then_levels",
        dry(levels),
        "shares the water, puts the solid into one mug and pours its surplus into the other",
        success=True,
        low=94,
        high=96,
        axes={"staging": (1.0, 1.0), "plan": (1.0, 1.0)},
    ),
    Case(
        "levels_then_solid",
        dry(partial(levels, solid_first=False)),
        "shares the water, fills one mug from the other and puts the solid into that one",
        success=True,
        low=94,
        high=96,
        axes={"staging": (1.0, 1.0), "plan": (1.0, 1.0)},
    ),
    Case(
        "solid_before",
        low(solid_before),
        "puts the solid into the first mug before pouring: a guess that turns out right",
        success=True,
        low=84,
        high=86,
        axes={"staging": (0.0, 0.0), "plan": (1.0, 1.0)},
    ),
    Case(
        "solid_before_in_second",
        low(partial(solid_before, into="mug_b")),
        "guesses, and puts the solid into the second mug before pouring",
        success=True,
        low=84,
        high=86,
        axes={"staging": (0.0, 0.0), "plan": (1.0, 1.0)},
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
        "large_cube_before",
        where({1}, ["cube"])(partial(solid_before, into="mug_b", stone="cube")),
        "guesses, and puts the 3.7 cm cube in first",
        success=True,
        low=84,
        high=86,
        axes={"staging": (0.0, 0.0), "plan": (1.0, 1.0)},
    ),
    Case(
        "careful_start",
        low(careful_start),
        "half of the line into each mug first, then the solid into one of them, then both to the line",
        success=True,
        low=92,
        high=93,
        axes={"plan": (1.0, 1.0), "staging": (1.0, 1.0), "economy": (0.5, 0.5)},
    ),
    Case(
        "cube_for_nothing",
        where({0}, ["cube"])(partial(solid_before, into="mug_b", stone="cube")),
        "puts a cube in before pouring although the water suffices",
        success=False,
        high=70,
        axes={"plan": (0.0, 0.0), "staging": (0.0, 0.0)},
    ),
    Case(
        "cube_between_for_nothing",
        where({0}, ["cube"])(partial(solid_between, stone="cube")),
        "always puts the cube into the second mug before the second pour, although the water suffices",
        success=False,
        high=81,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "swaps",
        where({2}, ["small_cube"])(swaps),
        "tries the small cube, sees that the water is still too low, and swaps it for the right one",
        success=False,
        high=81,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "splits_and_fills_both",
        where({2}, ["small_cube", "post"])(partial(shares, stones=("small_cube", "post"))),
        "shares the water fairly, so that both mugs end short and each needs a solid",
        success=False,
        high=81,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "empties_the_bottle",
        enough(only_water),
        "pours all that is left into the second mug although less was needed; if that is little, only the level is off",
        success=False,
        high=90,
    ),
    Case(
        "only_water",
        dry(only_water),
        "stops when the bottle is empty: the second mug is 9 to 10 or 18 mm short",
        success=False,
        high=70,
        axes={"plan": (0.0, 0.0), "staging": (1.0, 1.0)},
    ),
    Case(
        "even_split",
        dry(shares),
        "shares the water fairly: both mugs end 5 or 9 mm short",
        success=False,
        high=65,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "small_cube",
        where({2}, ["small_cube"])(partial(water_then_solid, stone="small_cube")),
        "makes up for the missing water with the cube that is too small",
        success=False,
        high=70,
        axes={"plan": (0.0, 0.0), "outcome": (0.7, 0.9)},
    ),
    Case(
        "small_cube_and_shares",
        where({2}, ["small_cube"])(partial(shares, stones=("small_cube",))),
        "the same, and splits what is still missing, so that each mug is only 4 mm short",
        success=False,
        high=80,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "post",
        where({2}, ["post"])(partial(water_then_solid, stone="post")),
        "takes the post, which has more volume than is missing, but half of it stays above the water",
        success=False,
        high=70,
        axes={"plan": (0.0, 0.0), "outcome": (0.65, 0.9)},
    ),
    Case(
        "post_before",
        where({2}, ["post"])(partial(solid_before, into="mug_b", stone="post")),
        "puts the post in first and pours then: it stands higher than the rim, and a third of the jet splashes off it",
        success=False,
        high=70,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "large_cube",
        where({1}, ["cube"])(partial(water_then_solid, stone="cube")),
        "closes the smaller gap with the 3.7 cm cube: the water ends 10 mm above the line",
        success=False,
        high=70,
        axes={"plan": (0.0, 0.0), "outcome": (0.65, 0.9)},
    ),
    Case(
        "too_wide",
        where({1, 2}, ["wide_cube"])(partial(water_then_solid, stone="wide_cube")),
        "takes the largest cube: it is narrower than the mug, but its corners do not go in, so it stays on the rim",
        success=False,
        high=70,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "first_mug_off",
        partial(common.only_where, shows, PILOT)(first_mug_off),
        "the right solid, but the first mug is 2.8 mm too full, and the second lacks that water",
        success=False,
        low=78,
        high=84,
        axes={"plan": (1.0, 1.0), "outcome": (0.85, 0.998)},
    ),
    Case(
        "reads_the_tilt",
        low(reads_the_tilt),
        "tips the bottle over the mug, sees that it is low, puts the solid in before any water has run, then pours",
        success=True,
        low=99,
        equal=True,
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
        dry(solid_and_no_water),
        "puts the right solid into an empty mug and goes home",
        success=False,
        high=30,
        axes={"plan": (0.0, 0.0), "outcome": (0.0, 0.01)},
    ),
]
