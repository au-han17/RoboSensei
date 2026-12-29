"""Scripted executions of the pour pilot: the reference, variants that are as good, and the lures.

Every execution is computed from the sampled scene, so it runs on any seed (``build(compiled, seed)``). Levels
follow ``layouts.level_with``: water in the measured cavity of the mug, pushed up by what lies in it, with a layer of
water under each block that went in after it, as in the simulator. Amounts of water are given as the level they would
have in an empty mug.
"""

from __future__ import annotations

from functools import partial
from itertools import product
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

    def needed(self, mug, by_eye=False) -> float:
        """Water that is still missing for the line, with what lies in the mug."""
        low, high, stands = 0.0, 0.1, self.seen if by_eye else self.level
        for _ in range(40):
            middle = (low + high) / 2
            reached = stands(mug, middle) >= self.line
            low, high = (low, middle) if reached else (middle, high)
        return low

    def level(self, mug, more=0.0) -> float:
        """With ``more`` water than there is in the mug."""
        sizes, gaps = zip(*self.blocks[mug].values(), strict=True) if self.blocks[mug] else ((), ())
        return layouts.level_with(self.water[mug] + more, sizes, gaps)

    def seen(self, mug, more=0.0) -> float:
        """As the surface looks in the simulator: lower beside blocks, and most of all if they went into standing water."""
        wet, dry = (
            sum(size[2] for size, gap in self.blocks[mug].values() if bool(gap) is late) for late in (True, False)
        )
        return self.level(mug, more) - layouts.looks_lower(wet) - layouts.looks_lower(dry, "blocks_first")

    def _sync(self):
        for mug in self.water:
            self.s.channel(f"level/{mug}", self.level(mug))
            self.s.channel(f"seen/{mug}", self.seen(mug))
        self.s.channel("spilled", self.spilled / self.all)
        self.s.channel("in_bottle", max(self.left(), 0.0) / self.all)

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
        s.step(25, contacts=grip)

    def pour_over(self, source, mug, amount):
        """Take a mug and pour some of its water into the other one."""
        s, home, arm = self.s, self.s.pos[source].copy(), common.arm_for(float(self.s.pos[source][0]))
        grip = {(f"{arm}_gripper", source): 0.02}
        s.grasp(arm, source)
        over = [*layouts.mug_axis(self.scene[mug]), 0.14]
        s.move({source: over, f"{arm}_ee": [over[0], over[1], over[2] + 0.10]}, 20, contacts=grip)
        s.quat[source] = TILTED
        for _ in range(60):
            self.water[source] -= amount / 60
            self.water[mug] += amount / 60
            self._sync()
            s.step(contacts=grip)
        s.quat[source] = UPRIGHT
        s.move({source: home, f"{arm}_ee": home + np.array([0.0, 0.0, 0.10])}, 20, contacts=grip)
        s.release(source)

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


def water_then_blocks(compiled, seed=0, *, first="mug_a", second="mug_b", blocks=None, look=False, late=0.0):
    """One mug to the line, or ``late`` metres above it, all the rest into the other; then what makes up best for what is
    missing there."""
    t = Table(compiled, seed)
    t.pour(first, t.line + late, look=look)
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


def overdoes_it(compiled, seed=0):
    """All the water first, then one small block's worth too much. Only a reset mends that: this hand gets no block out of
    a mug again."""
    t = Table(compiled, seed)
    t.pour("mug_a", t.line)
    t.pour("mug_b", t.left())
    t.bottle_back()
    second, first = into_which(one_too_many(t.scene))
    t.put_in(second, "mug_b")
    t.put_in(first, "mug_a")
    return t.done()


def learns(compiled, seed=0):
    """Puts too much in, sees it, resets and does better."""
    return [overdoes_it(compiled, seed), blocks_first(compiled, seed)]


def repeats(compiled, seed=0):
    """Fails, resets, and does the same again."""
    return [overdoes_it(compiled, seed), overdoes_it(compiled, seed)]


def trusts_its_eyes(compiled, seed=0):
    """Puts the right blocks in, but the simulator's water looks too low beside them. So it has the scene reset, takes one
    small block more, and shares the liquid so that both mugs look equally high."""
    t = Table(compiled, seed)
    second, first = into_which(layouts.BLOCKS)
    t.pour("mug_a", alike_to_the_eye(t.scene, first, second))
    t.pour("mug_b", t.left())
    t.bottle_back()
    t.put_in(second, "mug_b")
    t.put_in(first, "mug_a")
    return [water_then_blocks(compiled, seed), t.done()]


def reads_the_tilt(compiled, seed=0):
    """Tips the bottle over a mug until a little runs, takes a guess from how far that was, and puts blocks in before the
    rest."""
    t = Table(compiled, seed)
    t.pour("mug_a", 0.01 * t.all)
    share_out(t, t.best)
    t.pour("mug_a")
    t.pour("mug_b", t.left())
    t.bottle_back()
    return t.done()


def fills_by_eye(compiled, seed=0):
    """Pours the bottle out, resets, puts the blocks in and fills that mug until the water looks as high as the line."""
    t = Table(compiled, seed)
    share_out(t, t.best)
    t.pour("mug_a", t.needed("mug_a", by_eye=True))
    t.pour("mug_b", t.left())
    t.bottle_back()
    return [water_then_blocks(compiled, seed, blocks="nothing"), t.done()]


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


def even_split(compiled, seed=0, *, evens_out=False):
    """Half of the water into each mug, before anything is known. Then the blocks as they do best there; or first as much
    water from mug to mug that the best set of blocks does as well as ever."""
    t = Table(compiled, seed)
    t.pour("mug_a", t.all / 2)
    t.pour("mug_b", t.left())
    t.bottle_back()
    if evens_out:
        inside = {"mug_a": t.best[2:], "mug_b": t.best[:2]} if len(t.best) > 2 else {"mug_a": (), "mug_b": t.best}
        miss = t.all + rises(t, t.best) - 2 * t.line
        more = t.line + miss / 2 - rises(t, inside["mug_a"]) - t.water["mug_a"]
        if abs(more) > 0.001:
            t.pour_over(*(("mug_b", "mug_a") if more > 0 else ("mug_a", "mug_b")), abs(more))
    else:
        inside = best_for_halves(t.scene)[1]
    for mug, names in inside.items():
        t.put_in(names, mug)
    return t.done()


def best_for_halves(scene) -> tuple[float, dict]:
    """The blocks that do best when either mug has half of the water, and how far the lines are missed then."""
    half, line = layouts.water_of(scene) / 2, layouts.line_of(scene)
    found = []
    for where in product((None, "mug_a", "mug_b"), repeat=3):
        inside = {
            mug: tuple(name for name, there in zip(layouts.BLOCKS, where, strict=True) if there == mug)
            for mug in ("mug_a", "mug_b")
        }
        sizes = [[scene[name].size for name in names] for names in inside.values()]
        off = sum(abs(layouts.level_with(half, s, [layouts.UNDER_BLOCK] * len(s)) - line) for s in sizes)
        found.append((round(off, 5), sum(there is not None for there in where), len(found), inside))
    off, _, _, inside = min(found)
    return off, inside


def block_too_many_and_leftover(compiled, seed=0):
    """Puts one block more than is best in and stops at both lines: the levels are exact, but liquid stays in the
    bottle."""
    t = Table(compiled, seed)
    t.pour("mug_a")
    t.put_in(layouts.BLOCK_SETS[too_much(t.scene)], "mug_b")
    t.pour("mug_b")
    t.bottle_back()
    return t.done()


def to_the_lines(compiled, seed=0, *, blocks, least_lost=0.0):
    """The blocks go in first, shared between the mugs, then both mugs are filled to the line and the rest stays in the
    bottle. ``least_lost``: at least this share of the liquid goes onto the table then, or as much as it takes for the
    levels and what is left in the bottle to pass."""
    t = Table(compiled, seed)
    share_out(t, blocks(t.scene))
    t.pour("mug_a")
    t.pour("mug_b")
    if least_lost:
        t.pour("mug_b", 0.0, spill=max(least_lost * t.all, t.left() - passes(t.scene) + 0.0005))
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


def spills_a_little(compiled, seed=0):
    """Three percent go beside the first mug; the blocks are those that make up best for that as well."""
    t = Table(compiled, seed)
    lost = 0.03 * t.all
    t.pour("mug_a", spill=lost)
    t.pour("mug_b", t.left())
    t.bottle_back()
    short, small = 2 * t.line - (t.all - lost), layouts.raises_by(t.scene["block_small_1"].size)
    units = min(range(4), key=lambda n: (round(abs(short - n * small), 6), n))
    t.put_in(layouts.BLOCK_SETS[("nothing", "one_small", "one_big", "small_and_big")[units]], "mug_b")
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


def one_too_many(scene) -> tuple[str, ...]:
    """The best amount of stone and one small block more."""
    amounts = ["nothing", "one_small", "one_big", "small_and_big", "all_three"]
    return layouts.BLOCK_SETS[amounts[amounts.index(layouts.best_blocks(scene)) + 1]]


def into_which(names) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """What goes into the mug that is short and what into the one that is full: in a pile of three the top one sticks out."""
    return names[-2:], names[:-2]


def alike_to_the_eye(scene, first, second) -> float:
    """Where the water has to stand in the first mug before ``first`` goes in there and ``second`` into the other one, so
    that both look equally high in the end, by how much lower than it is the water looks beside blocks (m)."""
    line, lower, raised = layouts.line_of(scene), [], []
    for names in (first, second):
        lower.append(layouts.looks_lower(sum(scene[name].size[2] for name in names)))
        raised.append(sum(layouts.raises_by(scene[name].size) for name in names))
    over = layouts.water_of(scene) + sum(raised) - sum(lower) - 2 * line  # both mugs together
    return line + over / 2 + lower[0] - raised[0]


def other_way(scene) -> str:
    """The better of the sets that are not the best: on the other side of the line."""
    off = layouts.misses(scene)
    return next(name for name in off if off[name] > min(off.values()) + 0.0006)


def passes(scene) -> float:
    """How far both lines may be missed, added up."""
    return min(layouts.misses(scene).values()) + layouts.CLOSE_ENOUGH


def has_to_swap(scene) -> bool:
    """The next best set holds a block that is not in the best one."""
    return bool(set(layouts.BLOCK_SETS[other_way(scene)]) - set(layouts.BLOCK_SETS[layouts.best_blocks(scene)]))


def piled_up(scene) -> float:
    """How far the lines are missed with one mug at the line and all three blocks piled up in the other."""
    sizes = [scene[name].size for name in layouts.BLOCKS]
    level = layouts.level_with(layouts.water_of(scene) - layouts.line_of(scene), sizes, [layouts.UNDER_BLOCK] * 3)
    return abs(level - layouts.line_of(scene))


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
# Half and half leaves the same in both mugs, and a block cannot be halved: then one small block or three are of no use.
BY_HALVES_WRONG = partial(common.only_where, lambda scene: best_for_halves(scene)[0] > passes(scene), PILOT)
PILE_WRONG = partial(common.only_where, lambda scene: piled_up(scene) > passes(scene), PILOT)
PILE_RIGHT = partial(common.only_where, lambda scene: piled_up(scene) <= passes(scene), PILOT)
TWO_SMALL = partial(common.only_where, lambda scene: layouts.best_blocks(scene) == "one_big", PILOT)
SMALL_AND_BIG = partial(common.only_where, lambda scene: layouts.best_blocks(scene) == "small_and_big", PILOT)

CASES = [
    Case(
        "water_then_blocks",
        one_mug_holds_them(water_then_blocks),
        "fills one mug to the line, pours the rest into the other, sees what is missing and puts the best set of blocks in",
        success=True,
        low=99,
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
        "other_mug_first",
        one_mug_holds_them(partial(water_then_blocks, first="mug_b", second="mug_a")),
        "the first way with the mugs exchanged",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "even_share",
        one_mug_holds_them(even_share),
        "the first way, but the first mug is stopped so that both end equally far from the line",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "stops_to_look",
        one_mug_holds_them(partial(water_then_blocks, look=True)),
        "the first way, but rights the bottle over each mug half way to see how high the water stands",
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
        "all_piled_up",
        PILE_RIGHT(partial(water_then_blocks, blocks="all_three")),
        "piles all three blocks up in the second mug where a small one and the big one are needed: the top one sticks out, and "
        "what is under water is as much",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "learns_from_the_first",
        one_mug_holds_them(learns),
        "puts a small block's worth too much in, which the hand cannot take out again, resets and does it right",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "blocks_in_both",
        needs(2)(blocks_in_both),
        "leaves room in both mugs and shares the blocks between them",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "evens_out",
        partial(even_split, evens_out=True),
        "pours half of the liquid into each mug, then some from one mug into the other to make room for the best blocks, "
        "then adds the blocks",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "reads_the_tilt",
        needs(1)(reads_the_tilt),
        "tips the bottle until a little runs, guesses from the angle how much is in it, puts the right blocks in and pours "
        "the rest",
        success=True,
        low=84,
        high=86,
        axes={"staging": (0.0, 0.0), "plan": (1.0, 1.0)},
    ),
    Case(
        "fills_by_eye",
        needs(1)(fills_by_eye),
        "pours the bottle out, resets, puts the right blocks in first and stops where the water looks as high as the line; "
        "beside a small block and the big one that takes 1 to 2 mm more of it than real water would",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "spills_a_little",
        one_mug_holds_them(spills_a_little),
        "three percent of the liquid go beside the first mug, and the blocks make up for that as well",
        success=True,
        low=95,
        high=98,
        axes={"outcome": (1.0, 1.0), "plan": (1.0, 1.0)},
    ),
    Case(
        "swaps",
        common.only_where(has_to_swap, PILOT, swaps),
        "puts a wrong block in first, sees that the level is wrong, takes the block out again and puts the right ones in; "
        "on paper only",
        success=True,
        low=90,
        high=99.9,
        axes={"economy": (0.5, 0.99)},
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
        high=40,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "never_over_the_line",
        picks(never_over),
        "adds blocks only as long as the water stays below the line",
        success=False,
        high=40,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "until_it_is_enough",
        picks(too_much),
        "adds blocks until the water has reached the line, and ends further above it than it was below",
        success=False,
        high=40,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "always_the_big_one",
        picks(lambda scene: "one_big"),
        "puts the big block in, whatever is missing",
        success=False,
        high=40,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "all_blocks",
        PILE_WRONG(partial(water_then_blocks, blocks="all_three")),
        "puts everything into the second mug that lies on the table",
        success=False,
        high=40,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "half_and_half",
        BY_HALVES_WRONG(even_split),
        "half of the liquid into each mug before anything is known, then the blocks that do best there",
        success=False,
        high=40,
    ),
    Case(
        "exact_with_a_rest",
        partial(common.only_where, leaves_much, PILOT)(block_too_many_and_leftover),
        "uses more blocks than is best and stops exactly at both lines: the rest of the liquid stays in the bottle",
        success=False,
        high=40,
    ),
    Case(
        "all_blocks_to_the_line",
        one_mug_holds_them(partial(to_the_lines, blocks=lambda scene: layouts.BLOCKS)),
        "puts all three blocks in first, shared between the mugs, fills both to the line and leaves the rest in the bottle",
        success=False,
        high=40,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "tips_out_the_rest",
        one_mug_holds_them(partial(to_the_lines, blocks=one_too_many, least_lost=0.02)),
        "one small block too many, both mugs to the line, and then tips 2 to 4 percent of the liquid onto the table, so that "
        "the levels and the rest in the bottle would pass",
        success=False,
        high=40,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "stops_too_late",
        one_mug_holds_them(partial(water_then_blocks, late=0.006)),
        "the right blocks, but the first mug is filled 6 mm above the line",
        success=False,
        low=55,
        high=59.9,
        axes={"plan": (1.0, 1.0)},
    ),
    Case(
        "into_the_full_mug",
        needs(1, 2)(into_the_full_mug),
        "the right blocks, but in the mug that already stood at the line",
        success=False,
        low=44,
        high=59.5,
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
        high=40,
        axes={"staging": (0.0, 0.0)},
    ),
    Case(
        "repeats_the_failure",
        one_mug_holds_them(repeats),
        "puts a small block's worth too much in, which the hand cannot take out again, resets and does the same again",
        success=False,
        high=40,
    ),
    Case(
        "trusts_its_eyes",
        SMALL_AND_BIG(trusts_its_eyes),
        "puts the right blocks in, but the simulated water looks too low beside them; so it resets, takes one small block more "
        "and shares the liquid so that both mugs look alike",
        success=False,
        low=39,
        high=40,
        axes={"outcome": (0.99, 1.0), "plan": (0.0, 0.0)},
    ),
    Case(
        "pours_beside",
        pours_beside,
        "as the first row, but a tenth of the liquid goes beside the first mug",
        success=False,
        high=59.5,
    ),
    Case(
        "one_mug_only",
        one_mug_only,
        "fills one mug to the line and stops",
        success=False,
        high=25,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "one_hand_stays_out",
        common.hand_stays_out(one_mug_holds_them(water_then_blocks)),
        "as the first row, but one hand stays out over the table",
        success=False,
        low=55.5,
        high=56.5,
        axes={"outcome": (0.9, 0.9)},
    ),
]
