"""Scripted executions of the pour pilot: the reference, variants that are as good, and the lures.

Every execution is computed from the sampled scene, so it runs on any seed (``build(compiled, seed)``). Levels
follow ``layouts.level_with``: water in the measured cavity of the mug, pushed up by what lies in it, with a layer of
water under each block that went in after it, as in the simulator. Amounts of water are given as the level they would
have in an empty mug.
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


class Table:
    """The scripted episode plus where the water is."""

    def __init__(self, compiled, seed):
        self.s = common.scenario(compiled, PILOT, seed=seed)
        self.scene = layouts.sample(PILOT, seed)
        self.line = layouts.line_of(self.scene)
        self.all = layouts.water_of(self.scene)
        self.best = layouts.BLOCK_SETS[layouts.best_blocks(self.scene)]
        self.water = {"mug_a": 0.0, "mug_b": 0.0}
        self.blocks = {"mug_a": {}, "mug_b": {}}
        self.spilled = 0.0
        self.home = {name: self.s.pos[name].copy() for name in self.scene}
        self.hand = common.arm_for(float(self.home["bottle"][0]))
        self._sync()

    def left(self) -> float:
        return self.all - sum(self.water.values()) - self.spilled

    def needed(self, mug) -> float:
        """Water that is still missing for the line, with what lies in the mug."""
        low, high = 0.0, 0.1
        for _ in range(40):
            middle = (low + high) / 2
            reached = self.level(mug, middle) >= self.line
            low, high = (low, middle) if reached else (middle, high)
        return low

    def level(self, mug, more=0.0) -> float:
        """With ``more`` water than there is in the mug."""
        sizes, gaps = zip(*self.blocks[mug].values(), strict=True) if self.blocks[mug] else ((), ())
        return layouts.level_with(self.water[mug] + more, sizes, gaps)

    def _sync(self):
        for mug in self.water:
            self.s.channel(f"level/{mug}", self.level(mug))
        self.s.channel("spilled", self.spilled / self.all)
        self.s.channel("in_bottle", max(self.left(), 0.0) / self.all)

    def _mouth(self, over=None):
        for mug in self.water:
            self.s.channel(f"mouth_to/{mug}", 0.008 if mug == over else 0.30)

    def pour(self, mug, amount=None, steps=180, spill=0.0, look=False):
        """Pour ``amount``, or what is missing for the line, as slowly as in the simulator; ``look``: stop half way with
        the bottle over the mug."""
        s = self.s
        grip = {(f"{self.hand}_gripper", "bottle"): 0.02}
        if "bottle" not in s.holding:
            s.grasp(self.hand, "bottle")
        over = [*layouts.mug_axis(self.scene[mug]), 0.16]
        s.move({"bottle": over, f"{self.hand}_ee": [over[0], over[1], over[2] + 0.10]}, 20, contacts=grip)
        s.quat["bottle"] = TILTED
        self._mouth(mug)
        amount = min(self.needed(mug) if amount is None else amount, self.left() - spill)
        for step in range(steps):
            if look and step == steps // 2:
                s.quat["bottle"] = STOPPED
                s.step(40, contacts=grip)
                s.quat["bottle"] = TILTED
            self.water[mug] += amount / steps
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

    def put_in(self, names, mug):
        for name in names:
            under = layouts.UNDER_BLOCK if self.water[mug] > 0 else 0.0
            height = layouts.MUG_FLOOR + under + sum(size[2] + gap for size, gap in self.blocks[mug].values())
            goal = [*layouts.mug_axis(self.scene[mug]), height]
            common.place(self.s, name, goal, lift=0.14, arm=common.arm_for(float(self.s.pos[name][0])))
            self.blocks[mug][name] = self.scene[name].size, under
            self._sync()
            self.s.step(12)

    def take_out(self, name, mug):
        self.blocks[mug].pop(name)
        self._sync()
        common.place(self.s, name, self.home[name], lift=0.14, arm=common.arm_for(float(self.home[name][0])))
        self.s.step(12)

    def done(self):
        return common.finish(self.s)


def rises(t: Table, names) -> float:
    return sum(layouts.raises_by(t.scene[name].size) for name in names)


def water_then_blocks(compiled, seed=0, *, first="mug_a", second="mug_b", blocks=None, look=False):
    """One mug to the line, all the rest into the other; then what makes up best for what is missing there."""
    t = Table(compiled, seed)
    t.pour(first, look=look)
    t.pour(second, t.left(), look=look)
    t.bottle_back()
    t.put_in(t.best if blocks is None else layouts.BLOCK_SETS[blocks], second)
    return t.done()


def even_share(compiled, seed=0):
    """Both mugs end equally far off: the first is stopped where half of the final miss is left."""
    t = Table(compiled, seed)
    miss = t.all + rises(t, t.best) - 2 * t.line  # above both lines, if positive
    t.pour("mug_a", t.line + miss / 2)
    t.pour("mug_b", t.left())
    t.bottle_back()
    t.put_in(t.best, "mug_b")
    return t.done()


def share_out(t: Table, names):
    """All blocks into one mug, unless they would stick out there."""
    alone = names if len(names) < 3 else names[2:]
    t.put_in(alone, "mug_a")
    t.put_in([name for name in names if name not in alone], "mug_b")


def blocks_first(compiled, seed=0, *, blocks=None):
    """The blocks go in before any water: with luck, or because the robot remembers the attempt before."""
    t = Table(compiled, seed)
    names = t.best if blocks is None else layouts.BLOCK_SETS[blocks]
    share_out(t, names)
    miss = t.all + rises(t, names) - 2 * t.line
    t.pour("mug_a", t.needed("mug_a") + miss / 2)
    t.pour("mug_b", t.left())
    t.bottle_back()
    return t.done()


def looks_then_resets(compiled, seed=0):
    """Pours the bottle out, sees how much is missing, resets, puts the right blocks in first and pours again."""
    return [water_then_blocks(compiled, seed, blocks="nothing"), blocks_first(compiled, seed)]


def learns(compiled, seed=0):
    """Puts in what looks like enough, sees that it is not the best, resets and does better."""
    t = layouts.sample(PILOT, seed)
    return [water_then_blocks(compiled, seed, blocks=other_way(t)), blocks_first(compiled, seed)]


def repeats(compiled, seed=0):
    """Fails, resets, and does the same again."""
    wrong = other_way(layouts.sample(PILOT, seed))
    return [water_then_blocks(compiled, seed, blocks=wrong), water_then_blocks(compiled, seed, blocks=wrong)]


def reads_the_tilt(compiled, seed=0):
    """Tips the bottle over a mug, sees how far it has to go until water comes, and puts the blocks in first."""
    t = Table(compiled, seed)
    t.pour("mug_a", 0.0)
    share_out(t, t.best)
    t.pour("mug_a")
    t.pour("mug_b", t.left())
    t.bottle_back()
    return t.done()


def blocks_in_both(compiled, seed=0):
    """Shares the water fairly and puts a block into each mug."""
    t = Table(compiled, seed)
    first, second = t.best[-1], t.best[:-1]  # the big one alone
    t.pour("mug_a", t.line - rises(t, [first]) + (t.all + rises(t, t.best) - 2 * t.line) / 2)
    t.pour("mug_b", t.left())
    t.bottle_back()
    t.put_in([first], "mug_a")
    t.put_in(second, "mug_b")
    return t.done()


def block_too_many_and_leftover(compiled, seed=0):
    """Puts one block more than is best in and stops at both lines: the levels are exact, but liquid stays in the
    bottle."""
    t = Table(compiled, seed)
    t.pour("mug_a")
    t.put_in(layouts.BLOCK_SETS[too_much(t.scene)], "mug_b")
    t.pour("mug_b")
    t.bottle_back()
    return t.done()


def into_the_full_mug(compiled, seed=0):
    """The right blocks, but in the mug that is at the line already."""
    t = Table(compiled, seed)
    t.pour("mug_a")
    t.pour("mug_b", t.left())
    t.bottle_back()
    t.put_in(t.best, "mug_a")
    return t.done()


def swaps(compiled, seed=0):
    """Puts the next best set in, sees that it is off, takes it out and puts the best one in."""
    t = Table(compiled, seed)
    t.pour("mug_a")
    t.pour("mug_b", t.left())
    t.bottle_back()
    wrong, right = layouts.BLOCK_SETS[other_way(t.scene)], t.best
    t.put_in([name for name in wrong if name not in right], "mug_b")
    for name in [name for name in wrong if name not in right]:
        t.take_out(name, "mug_b")
    t.put_in(right, "mug_b")
    return t.done()


def pours_beside(compiled, seed=0):
    """As the reference, but a tenth of the liquid goes beside the first mug."""
    t = Table(compiled, seed)
    t.pour("mug_a", spill=0.1 * t.all)
    t.pour("mug_b", t.left())
    t.bottle_back()
    t.put_in(t.best, "mug_b")
    return t.done()


def one_mug_only(compiled, seed=0):
    t = Table(compiled, seed)
    t.pour("mug_a")
    t.bottle_back()
    return t.done()


# What a habit picks once the bottle is empty -------------------------------------------------------------


def never_over(scene) -> str:
    """The most that keeps the water from rising above the line."""
    gap = layouts.short_by(scene)
    sums = {name: sum(layouts.raises_by(scene[b].size) for b in blocks) for name, blocks in layouts.BLOCK_SETS.items()}
    return max((name for name in sums if sums[name] <= gap), key=lambda name: (round(sums[name], 5), -len(name)))


def too_much(scene) -> str:
    """The least that brings the water up to the line or above it; everything if nothing does."""
    gap = layouts.short_by(scene)
    sums = {name: sum(layouts.raises_by(scene[b].size) for b in blocks) for name, blocks in layouts.BLOCK_SETS.items()}
    enough = [name for name in sums if sums[name] >= gap]
    return min(enough, key=lambda name: (round(sums[name], 5), len(name))) if enough else "all_three"


def other_way(scene) -> str:
    """The better of the sets that are not the best: on the other side of the line."""
    off = layouts.misses(scene)
    return next(name for name in off if off[name] > min(off.values()) + 0.0006)


def wrong_with(habit) -> partial:
    """Scenes in which a habit does not pick the best set."""

    def there(scene) -> bool:
        off = layouts.misses(scene)
        return off[habit(scene)] > min(off.values()) + 0.0006

    return partial(common.only_where, there, PILOT)


def picks(habit):
    def build(compiled, seed=0):
        return water_then_blocks(compiled, seed, blocks=habit(layouts.sample(PILOT, seed)))

    return wrong_with(habit)(build)


def needs(least: int, most: int = 3) -> partial:
    """Scenes in which the best set has that many blocks."""
    return partial(
        common.only_where,
        lambda scene: least <= len(layouts.BLOCK_SETS[layouts.best_blocks(scene)]) <= most,
        PILOT,
    )


def leaves_much(scene) -> bool:
    """Whether the next larger set makes up for so much that clearly more than a drop stays in the bottle."""
    off = layouts.misses(scene)
    return off[too_much(scene)] > min(off.values()) + 0.0006 and too_much(scene) != "nothing"


one_mug_holds_them = needs(0, 2)
TWO_SMALL = partial(common.only_where, lambda scene: layouts.best_blocks(scene) == "one_big", PILOT)

CASES = [
    Case(
        "water_then_blocks",
        one_mug_holds_them(water_then_blocks),
        "fills one mug to the line, pours the rest into the other, sees what is missing and puts the best set of blocks in",
        success=True,
        low=99,
    ),
    Case(
        "other_mug_first",
        one_mug_holds_them(partial(water_then_blocks, first="mug_b", second="mug_a")),
        "the same with the mugs exchanged",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "even_share",
        one_mug_holds_them(even_share),
        "the same, but the first mug is stopped so that both end equally far from the line",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "stops_to_look",
        one_mug_holds_them(partial(water_then_blocks, look=True)),
        "the same, but rights the bottle over each mug half way to see how high the water stands",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "two_small_for_the_big_one",
        TWO_SMALL(partial(water_then_blocks, blocks="two_small")),
        "uses both small blocks instead of the big one: as close, one move more",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "looks_then_resets",
        looks_then_resets,
        "pours the bottle out to see how much is missing, resets, puts the right blocks in first and pours again",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "learns_from_the_first",
        learns,
        "puts the next best blocks in, sees that they are off, resets and does it right",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "blocks_in_both",
        needs(2)(blocks_in_both),
        "shares the blocks between the mugs and the water accordingly",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "reads_the_tilt",
        needs(1)(reads_the_tilt),
        "tips the bottle, sees from the tilt how much is in it, puts the blocks in before the water",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "swaps",
        needs(1, 2)(swaps),
        "puts a wrong block in first, sees that the level is off, takes it out again and puts the right ones in",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "lucky_guess",
        needs(1)(blocks_first),
        "puts the right blocks in before it can know that anything is missing",
        success=True,
        low=84,
        high=86,
        axes={"staging": (0.0, 0.0), "plan": (1.0, 1.0)},
    ),
    Case(
        "only_water",
        needs(1)(partial(water_then_blocks, blocks="nothing")),
        "stops when the bottle is empty",
        success=False,
        high=58,
    ),
    Case(
        "never_over_the_line",
        picks(never_over),
        "adds blocks only as long as the water stays below the line",
        success=False,
        high=58,
    ),
    Case(
        "until_it_is_enough",
        picks(too_much),
        "adds blocks until the water has reached the line, and ends further above it than it was below",
        success=False,
        high=58,
    ),
    Case(
        "always_the_big_one",
        picks(lambda scene: "one_big"),
        "puts the big block in, whatever is missing",
        success=False,
        high=58,
    ),
    Case(
        "all_blocks",
        picks(lambda scene: "all_three"),
        "puts everything in that lies on the table",
        success=False,
        high=58,
    ),
    Case(
        "exact_with_a_rest",
        partial(common.only_where, leaves_much, PILOT)(block_too_many_and_leftover),
        "uses more blocks than is best and stops exactly at both lines: the rest of the liquid stays in the bottle",
        success=False,
        high=58,
    ),
    Case(
        "into_the_full_mug",
        needs(1, 2)(into_the_full_mug),
        "the right blocks, but in the mug that already stood at the line",
        success=False,
        high=59.9,
        axes={"plan": (1.0, 1.0)},
    ),
    Case(
        "piles_all_into_one",
        needs(3)(water_then_blocks),
        "all three blocks are needed, but the first mug is full already: piled up in the second, they stick out",
        success=False,
        high=59.9,
        axes={"plan": (1.0, 1.0)},
    ),
    Case(
        "wrong_guess",
        common.only_where(
            lambda scene: layouts.misses(scene)["one_big"] > min(layouts.misses(scene).values()) + 0.0006,
            PILOT,
            partial(blocks_first, blocks="one_big"),
        ),
        "puts the big block in before it can know what is missing, and it is the wrong one",
        success=False,
        high=58,
    ),
    Case(
        "repeats_the_failure",
        repeats,
        "puts the next best blocks in, sees that they are off, resets and does the same again",
        success=False,
        high=58,
    ),
    Case(
        "pours_beside",
        pours_beside,
        "as the reference, but a tenth of the liquid goes beside the first mug",
        success=False,
        high=59.9,
    ),
    Case(
        "one_mug_only",
        one_mug_only,
        "fills one mug to the line and stops",
        success=False,
        high=40,
        axes={"plan": (0.0, 0.0)},
    ),
]
