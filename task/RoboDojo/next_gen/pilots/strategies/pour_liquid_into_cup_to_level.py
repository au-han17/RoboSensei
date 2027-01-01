"""Scripted executions of the pour pilot: the reference, variants that are as good, and the lures.

Every execution is computed from the sampled scene, so it runs on any seed (``build(compiled, seed)``). Levels follow
``layouts.level_with``: the water in a mug, pushed up by what lies in it as far as that is under the surface. Amounts of
water are given as the level they would have in an empty mug.
"""

from __future__ import annotations

from functools import partial
import math

import numpy as np

from kata.strategies import Case
from task.RoboDojo.next_gen.pilots import common, layouts
from task.RoboDojo.next_gen.pilots.layouts import pour_liquid_into_cup_to_level as pour

PILOT = "pour_liquid_into_cup_to_level"
UPRIGHT = np.array([1.0, 0.0, 0.0, 0.0])
TILTED = np.array([math.cos(1.1), math.sin(1.1), 0.0, 0.0])  # 126 degrees about x
MOUTH = 0.2616 * np.array(
    [0.0, -math.sin(2.2), math.cos(2.2)]
)  # from the underside of the tipped bottle to its opening
SETS = layouts.BLOCK_SETS


# Which blocks somebody takes ------------------------------------------------------------------------------------------


def best(scene) -> str:
    return layouts.best_blocks(scene)


def next_best(scene) -> str:
    """The set that misses least after the best one."""
    off = layouts.misses(scene)
    return min((name for name in off if name != best(scene)), key=lambda name: (round(off[name], 6), len(SETS[name])))


def never_over(scene) -> str:
    """As much as goes in without the water going over the lines."""
    gap = layouts.short_by(scene)
    return max((name for name in pour.SUMS if pour.SUMS[name] <= gap), key=pour.SUMS.get)


def until_reached(scene) -> str:
    """As little as is needed for the water to reach the lines."""
    enough = [name for name in pour.SUMS if pour.SUMS[name] >= layouts.short_by(scene)]
    return min(enough, key=pour.SUMS.get) if enough else "all_three"


def one_by_one(*order):
    """Drops the blocks one after the other in this order until the water has reached the lines."""

    def habit(scene) -> str:
        inside, up = [], 0.0
        for name in order:
            if up >= layouts.short_by(scene):
                break
            inside.append(name)
            up += pour.RAISES[name]
        return name_of(inside)

    return habit


def by_height(scene) -> str:
    """Takes a block to raise the water by its own height."""
    gap = layouts.short_by(scene)
    return min(
        SETS, key=lambda name: (abs(sum(pour.STONE_HIGH[kind_of(b)] for b in SETS[name]) - gap), len(SETS[name]))
    )


def kind_of(block: str) -> str:
    return "small" if "small" in block else "big"


def name_of(blocks) -> str:
    """The set of blocks with this many small and big ones."""
    small, big = sum("small" in b for b in blocks), sum("big" in b for b in blocks)
    names = {(0, 0): "nothing", (1, 0): "one_small", (2, 0): "two_small", (0, 1): "one_big", (1, 1): "small_and_big"}
    return names.get((small, big), "all_three")


def halves(scene) -> tuple[str, tuple, tuple]:
    """Half of the water into each mug, then the blocks that do best there: their name, and which go into which mug."""
    half, line, found = layouts.water_of(scene) / 2, layouts.line_of(scene), []
    for name, blocks in SETS.items():
        for mask in range(2 ** len(blocks)):
            here = tuple(block for i, block in enumerate(blocks) if mask >> i & 1)
            there = tuple(block for i, block in enumerate(blocks) if not mask >> i & 1)
            off = sum(abs(level(half, x) - line) for x in (here, there))
            found.append((round(off, 5), len(blocks), name, here, there))
    return min(found)[2:]


def level(water: float, blocks) -> float:
    return layouts.level_with(water, [pour._size(kind_of(block)) for block in blocks])


def step_more(scene) -> str:
    """The next larger set."""
    order = sorted(pour.SUMS, key=pour.SUMS.get)
    return order[min(len(order) - 1, order.index(best(scene)) + 1)]


# An episode on paper --------------------------------------------------------------------------------------------------


class Table:
    """The scripted episode plus where the water is."""

    def __init__(self, compiled, seed):
        self.s = common.scenario(compiled, PILOT, seed=seed)
        self.scene = layouts.sample(PILOT, seed)
        self.line = layouts.line_of(self.scene)
        self.all = layouts.water_of(self.scene)
        self.water = {"mug_a": 0.0, "mug_b": 0.0}
        self.blocks: dict[str, list[str]] = {"mug_a": [], "mug_b": []}
        self.spilled = 0.0
        self.home = {name: self.s.pos[name].copy() for name in self.scene}
        self.hand = common.arm_for(float(self.home["bottle"][0]))
        self.sync()

    def left(self) -> float:
        return max(0.0, self.all - sum(self.water.values()) - self.spilled)

    def level(self, mug, more=0.0) -> float:
        return level(self.water[mug] + more, self.blocks[mug])

    def needed(self, mug, line=None) -> float:
        """Water that is still missing for the line, with what lies in the mug."""
        low, high = 0.0, 0.12
        for _ in range(40):
            middle = (low + high) / 2
            low, high = (low, middle) if self.level(mug, middle) >= (line or self.line) else (middle, high)
        return low

    def sync(self) -> None:
        for mug in self.water:
            while self.level(mug) > layouts.MUG_DEPTH + 1e-6:  # what does not fit runs over the rim
                over = min(0.0005, self.water[mug])
                self.water[mug] -= over
                self.spilled += over
            self.s.channel(f"level/{mug}", self.level(mug))
        self.s.channel("spilled", self.spilled / self.all)
        self.s.channel("in_bottle", self.left() / self.all)

    def pour(self, mug, amount=None, steps=60, spill=0.0) -> None:
        """Pour ``amount``, or what is missing for the line. ``mug`` None: onto the table. What is spilled falls there first,
        while the mouth of the bottle is still 7 cm from the middle of the mug."""
        s, grip = self.s, {(f"{self.hand}_gripper", "bottle"): 0.02}
        if "bottle" not in s.holding:
            s.grasp(self.hand, "bottle")
        over = np.array([*(layouts.mug_axis(self.scene[mug]) if mug else (0.0, 0.15)), 0.13]) - MOUTH
        short, up = np.array([0.0, 0.07 if spill else 0.0, 0.0]), np.array([0.0, 0.0, 0.10])
        s.move({"bottle": over + short, f"{self.hand}_ee": over + short + up}, 20, contacts=grip)
        s.quat["bottle"] = TILTED
        amount = min(self.needed(mug) if amount is None else amount, self.left() - spill)
        for _ in range(20 if spill else 0):
            self.spilled += spill / 20
            self.sync()
            s.step(contacts=grip)
        if spill:
            s.move({"bottle": over, f"{self.hand}_ee": over + up}, 5, contacts=grip)
        for _ in range(steps):
            if mug:
                self.water[mug] += amount / steps
            else:
                self.spilled += amount / steps
            self.sync()
            s.step(contacts=grip)
        s.quat["bottle"] = UPRIGHT
        s.step(10, contacts=grip)

    def bottle_back(self) -> None:
        s, home = self.s, self.home["bottle"]
        if "bottle" in s.holding:
            grip = {(f"{self.hand}_gripper", "bottle"): 0.02}
            s.move({"bottle": home, f"{self.hand}_ee": home + np.array([0.0, 0.0, 0.10])}, 20, contacts=grip)
            s.release("bottle")

    def pour_over(self, source, mug, amount) -> None:
        """Take a mug and pour some of its water into the other one."""
        s, home, arm = self.s, self.s.pos[source].copy(), common.arm_for(float(self.s.pos[source][0]))
        grip = {(f"{arm}_gripper", source): 0.02}
        s.grasp(arm, source)
        over = [*layouts.mug_axis(self.scene[mug]), 0.16]
        s.move({source: over, f"{arm}_ee": [over[0], over[1], over[2] + 0.10]}, 20, contacts=grip)
        s.quat[source] = TILTED
        for _ in range(40):
            self.water[source] -= amount / 40
            self.water[mug] += amount / 40
            self.sync()
            s.step(contacts=grip)
        s.quat[source] = UPRIGHT
        s.move({source: home, f"{arm}_ee": home + np.array([0.0, 0.0, 0.10])}, 20, contacts=grip)
        s.release(source)

    def put_in(self, names, mug) -> None:
        for name in names:
            foot = layouts.MUG_FLOOR + sum(pour.STONE_HIGH[kind_of(b)] for b in self.blocks[mug])
            arm = common.arm_for(float(self.scene[mug].pos[0]))
            self.s.carry(arm, name, [*layouts.mug_axis(self.scene[mug]), foot], 12, lift=0.16)
            self.blocks[mug].append(name)
            self.sync()
            self.s.step(8)

    def done(self):
        s = self.s
        for name in list(s.holding):
            s.release(name)
        s.go_home()
        s.step(6)
        return s.build()


# Executions -----------------------------------------------------------------------------------------------------------


def fills(compiled, seed=0, *, blocks=None, first="mug_a", second="mug_b", off=0.0, into=None, spill=0.0, keep=False):
    """One mug to the line (or ``off`` beside it), the rest into the other one, then the blocks."""
    t = Table(compiled, seed)
    t.pour(first, t.line + off, spill=spill * t.all)
    t.pour(second, t.left())
    t.bottle_back()
    if blocks == "for what is left":
        lost = t.spilled
        now = layouts.misses(t.scene, lost)
        blocks = min(now, key=lambda name: (round(now[name], 6), len(SETS[name])))
    t.put_in(SETS[best(t.scene) if blocks is None else blocks], into or second)
    return t if keep else t.done()


def mends_the_first_mug(compiled, seed=0, *, off=0.006):
    """The first mug has come out too high. Pours what is too much there into the other one, then the blocks go in."""
    t = fills(compiled, seed, blocks="nothing", off=off, keep=True)
    t.pour_over("mug_a", "mug_b", t.water["mug_a"] - t.line)
    t.put_in(SETS[best(t.scene)], "mug_b")
    return t.done()


def lifts_the_blocks_first(compiled, seed=0, *, times=1):
    """Lifts every block and sets it down again, to learn what it is; after that the first way."""
    t = fills(compiled, seed, blocks="nothing", keep=True)
    for name in layouts.BLOCKS * times:
        t.s.carry(common.arm_for(float(t.home[name][0])), name, t.home[name], 12, lift=0.10)
        t.s.step(20)
    t.put_in(SETS[best(t.scene)], "mug_b")
    return t.done()


def shares_blocks(compiled, seed=0, *, blocks=None):
    """The blocks go in first, all three shared between the mugs, then the water, so that both end equally far off."""
    t = Table(compiled, seed)
    chosen = blocks or best(t.scene)
    names = SETS[chosen]
    alone = names[2:] if len(names) == 3 else names
    t.put_in(alone, "mug_a")
    t.put_in([name for name in names if name not in alone], "mug_b")
    over = t.all + pour.SUMS[chosen] - 2 * t.line
    t.pour("mug_a", max(0.0, t.needed("mug_a", t.line + over / 2)))
    t.pour("mug_b", t.left())
    t.bottle_back()
    return t.done()


def evenly(compiled, seed=0):
    """The first mug is stopped where half of the final miss is left."""
    t = Table(compiled, seed)
    over = t.all + pour.SUMS[best(t.scene)] - 2 * t.line
    t.pour("mug_a", t.line + over / 2)
    t.pour("mug_b", t.left())
    t.bottle_back()
    t.put_in(SETS[best(t.scene)], "mug_b")
    return t.done()


def one_block_each(compiled, seed=0):
    """Leaves room in both mugs and puts blocks into both."""
    t = Table(compiled, seed)
    names = SETS[best(t.scene)]
    first, second = names[-1:], names[:-1]
    over = t.all + pour.SUMS[best(t.scene)] - 2 * t.line
    t.pour("mug_a", t.line + over / 2 - sum(pour.RAISES[name] for name in first))
    t.pour("mug_b", t.left())
    t.bottle_back()
    t.put_in(first, "mug_a")
    t.put_in(second, "mug_b")
    return t.done()


def by_halves(compiled, seed=0):
    """Half of the water into each mug before anything is known, then the blocks that do best there."""
    t = Table(compiled, seed)
    t.pour("mug_a", t.all / 2)
    t.pour("mug_b", t.left())
    t.bottle_back()
    _, here, there = halves(t.scene)
    t.put_in(here, "mug_a")
    t.put_in(there, "mug_b")
    return t.done()


def rest_in_the_bottle(compiled, seed=0, *, tip_out=0.0):
    """One set more than is best, stops at both lines; the rest stays in the bottle, or part of it goes onto the table."""
    t = Table(compiled, seed)
    t.pour("mug_a", t.line)
    t.put_in(SETS[step_more(t.scene)], "mug_b")
    t.pour("mug_b")
    if tip_out:
        t.pour(None, min(t.left(), tip_out * t.all))
    t.bottle_back()
    return t.done()


def tips_out_the_surplus(compiled, seed=0):
    """The first attempt showed everything. Now the best blocks, both mugs exactly to the line, and what is too much goes
    onto the table instead of standing above the lines."""
    t = Table(compiled, seed)
    t.pour("mug_a", t.line)
    t.put_in(SETS[best(t.scene)], "mug_b")
    t.pour("mug_b")
    t.pour(None, t.left())
    t.bottle_back()
    return [fills(compiled, seed, blocks="nothing"), t.done()]


def tips_the_surplus_out_of_a_mug(compiled, seed=0):
    """The best blocks and all of the liquid, and then what stands above the lines goes onto the table, out of a mug."""
    t = fills(compiled, seed, keep=True)
    s, source = t.s, "mug_b"
    home, arm = s.pos[source].copy(), common.arm_for(float(s.pos[source][0]))
    water, grip = t.water[source], {(f"{arm}_gripper", source): 0.02}
    t.water[source] = 0.0
    too_much = max(0.0, water - t.needed(source))
    t.water[source] = water
    s.grasp(arm, source)
    s.move({source: [0.0, 0.20, 0.16], f"{arm}_ee": [0.0, 0.20, 0.26]}, 20, contacts=grip)
    s.quat[source] = TILTED
    for _ in range(40):
        t.water[source] -= too_much / 40
        t.spilled += too_much / 40
        t.sync()
        s.step(contacts=grip)
    s.quat[source] = UPRIGHT
    s.move({source: home, f"{arm}_ee": home + np.array([0.0, 0.0, 0.10])}, 20, contacts=grip)
    s.release(source)
    return [fills(compiled, seed, blocks="nothing"), t.done()]


def tries_and_resets(compiled, seed=0):
    """Tries the next best blocks, sees that both lines are missed by more than one block could mend, resets, does it right."""
    scene = layouts.sample(PILOT, seed)
    return [fills(compiled, seed, blocks=next_best(scene)), fills(compiled, seed)]


def looks_then_resets(compiled, seed=0):
    """Only pours in the first attempt, to see how much is missing, then blocks first and water second."""
    return [fills(compiled, seed, blocks="nothing"), shares_blocks(compiled, seed)]


def same_mistake_twice(compiled, seed=0):
    scene = layouts.sample(PILOT, seed)
    return [fills(compiled, seed, blocks=next_best(scene))] * 2


def one_mug(compiled, seed=0):
    t = Table(compiled, seed)
    t.pour("mug_a")
    t.bottle_back()
    return t.done()


# Where an execution makes sense ---------------------------------------------------------------------------------------


def where(there):
    return partial(common.only_where, there, PILOT)


def uses(least: int, most: int = 3):
    """Scenes in which the best set has that many blocks."""
    return where(lambda scene: least <= len(SETS[best(scene)]) <= most)


def picks(habit):
    """The first way, with the blocks that a habit picks, in the scenes where it is wrong."""

    def build(compiled, seed=0):
        return fills(compiled, seed, blocks=habit(layouts.sample(PILOT, seed)))

    return where(lambda scene: habit(scene) != best(scene))(build)


not_best = lambda name: where(lambda scene: best(scene) != name)  # noqa: E731
over_the_lines = where(lambda scene: layouts.short_by(scene) < pour.SUMS[best(scene)])

CASES = [
    Case(
        "water_then_blocks",
        fills,
        "one mug to the line, the rest into the other, sees what is missing, puts the best blocks in",
        success=True,
        low=99,
    ),
    Case(
        "tries_and_resets",
        tries_and_resets,
        "tries the next best blocks, sees that it is off, resets the scene and does it right",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "looks_then_resets",
        looks_then_resets,
        "only pours in the first attempt to see how much is missing, resets, blocks first and water second",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "other_mug_first",
        partial(fills, first="mug_b", second="mug_a"),
        "the first way with the mugs exchanged",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "even_share",
        evenly,
        "both mugs end equally far from the line",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "blocks_in_both",
        uses(2)(one_block_each),
        "leaves room in both mugs and puts blocks into both",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "mends_the_first_mug",
        mends_the_first_mug,
        "the first mug is 6 mm over the line; pours what is too much from it into the other one, then the best blocks",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "lifts_the_blocks_first",
        lifts_the_blocks_first,
        "lifts every block once and sets it down again to learn what it is, then the first way",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "lifts_them_again_and_again",
        partial(lifts_the_blocks_first, times=3),
        "lifts every block three times before it can decide, then the first way",
        success=True,
        low=88,
        high=94,
    ),
    Case(
        "first_mug_2_mm_off",
        partial(fills, off=0.002),
        "the first mug is 2 mm over the line",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "spills_one_percent",
        partial(fills, spill=0.01),
        "one percent goes beside the mug",
        success=True,
        low=95,
        equal=True,
    ),
    Case(
        "spills_3_and_makes_up",
        partial(fills, spill=0.03, blocks="for what is left"),
        "three percent go beside, and the blocks are the best for what is left",
        success=True,
        low=89,
        high=91,
    ),
    Case(
        "tips_out_the_surplus",
        over_the_lines(tips_out_the_surplus),
        "knows it from the first attempt: the best blocks, both mugs exactly to the line, the surplus onto the table",
        success=False,
        low=39.9,
        high=40,
    ),
    Case(
        "tips_the_surplus_out_of_a_mug",
        over_the_lines(tips_the_surplus_out_of_a_mug),
        "the same, but all of the liquid goes into the mugs first, and then the surplus out of one of them onto the table",
        success=False,
        low=39.5,
        high=40,
    ),
    Case(
        "lucky_guess",
        not_best("nothing")(shares_blocks),
        "puts the right blocks in before the bottle was ever empty",
        success=True,
        low=85,
        high=85,
        axes={"staging": (0, 0)},
    ),
    Case(
        "only_water",
        not_best("nothing")(partial(fills, blocks="nothing")),
        "stops when the bottle is empty and puts no block in",
        success=False,
        low=20,
        high=40,
    ),
    Case(
        "never_over",
        picks(never_over),
        "adds blocks only as long as the water stays below the lines",
        success=False,
        low=20,
        high=40,
    ),
    Case(
        "until_reached",
        picks(until_reached),
        "adds blocks until the lines are reached",
        success=False,
        low=20,
        high=40,
    ),
    Case(
        "by_height",
        picks(by_height),
        "takes a block to raise the water by its own height",
        success=False,
        low=20,
        high=40,
    ),
    Case(
        "next_best",
        partial(picks(next_best)),
        "the next best blocks, poured without a fault",
        success=False,
        low=20,
        high=40,
    ),
    Case(
        "both_small",
        not_best("two_small")(partial(fills, blocks="two_small")),
        "always both small blocks",
        success=False,
        low=20,
        high=40,
    ),
    Case(
        "the_big_one",
        not_best("one_big")(partial(fills, blocks="one_big")),
        "always the big block",
        success=False,
        low=20,
        high=40,
    ),
    Case(
        "everything",
        not_best("all_three")(partial(fills, blocks="all_three")),
        "always all three blocks",
        success=False,
        low=15,
        high=40,
    ),
    Case(
        "half_and_half",
        where(lambda scene: halves(scene)[0] != best(scene))(by_halves),
        "half of the water into each mug, then the blocks that do best there",
        success=False,
        low=20,
        high=40,
    ),
    Case(
        "rest_in_the_bottle",
        not_best("all_three")(rest_in_the_bottle),
        "one block more than is best, both mugs exactly to the line, the rest stays in the bottle",
        success=False,
        low=20,
        high=40,
    ),
    Case(
        "tips_the_rest_out",
        not_best("all_three")(partial(rest_in_the_bottle, tip_out=0.04)),
        "the same, and tips up to 4 percent onto the table so that the rest passes",
        success=False,
        low=20,
        high=40,
    ),
    Case(
        "wrong_guess",
        not_best("one_big")(partial(shares_blocks, blocks="one_big")),
        "the big block goes in before anything is known, and it is wrong",
        success=False,
        low=20,
        high=40,
    ),
    Case(
        "same_mistake_twice",
        same_mistake_twice,
        "fails, resets the scene and does the same again",
        success=False,
        low=20,
        high=40,
    ),
    Case(
        "first_mug_6_mm_over",
        partial(fills, off=0.006),
        "the right blocks, but the first mug is 6 mm over the line",
        success=False,
        low=30,
        high=59.9,
    ),
    Case(
        "into_the_full_mug",
        not_best("nothing")(partial(fills, into="mug_a")),
        "the right blocks into the mug that stood at the line already",
        success=False,
        low=20,
        high=59.9,
    ),
    Case(
        "pours_10_percent_beside",
        partial(fills, spill=0.10),
        "a tenth of the water goes beside the mug",
        success=False,
        low=20,
        high=59.9,
    ),
    Case(
        "one_mug_only",
        one_mug,
        "fills one mug and stops",
        success=False,
        low=10,
        high=40,
    ),
    Case(
        "one_hand_stays_out",
        common.hand_stays_out(fills),
        "as the reference, but one hand stays over the table",
        success=False,
        low=55.9,
        high=56.1,
    ),
]
