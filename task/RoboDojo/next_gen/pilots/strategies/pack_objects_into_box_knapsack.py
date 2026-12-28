"""Scripted executions of the pack pilot: the reference, variants that are as good, and the lures.

Every execution is computed from the sampled scene, so it runs on any seed (``build(compiled, seed)``).
"""

from __future__ import annotations

from functools import partial

import numpy as np

from kata.strategies import Case
from task.RoboDojo.next_gen.pilots import common, layouts

PILOT = "pack_objects_into_box_knapsack"
BEST = layouts.loads()[0][1]
FLOOR = layouts.BOX_BASE


class Packing:
    def __init__(self, compiled, seed):
        self.s = common.scenario(compiled, PILOT, seed=seed)
        self.scene = layouts.sample(PILOT, seed)
        self.box = self.scene["box"]

    def spot(self, x, y, z=FLOOR):
        """A point in the box: x along the items, y across them."""
        xy = self.box.rotation @ (np.array(layouts.BOX_FLOOR_AT) + (x, y)) + np.array(self.box.pos[:2])
        return [*xy, z]

    def lanes(self, names):
        """Where the items lie when they are set down side by side with equal gaps."""
        room = layouts.BOX_FLOOR[1]
        widths = [self.scene[name].size[1] for name in names]
        space = (room - sum(widths)) / (len(names) + 1)
        at, spots = -room / 2, {}
        for name, item_width in zip(names, widths, strict=True):
            spots[name] = self.spot(0.0, at + space + item_width / 2)
            at += space + item_width
        return spots

    def put(self, name, goal, yaw=None):
        common.place(self.s, name, goal, lift=0.16)
        common.turn(self.s, name, self.box.yaw if yaw is None else yaw)
        self.s.step(6)

    def drop(self, name, goal, height, *, hits=None):
        """Carry an item over its place and let it go there, ``height`` above the table."""
        x, y, z = goal
        self.s.carry(common.arm_for(float(self.s.pos[name][0])), name, [x, y, height], lift=0.05, release=False)
        common.turn(self.s, name, self.box.yaw)
        self.s.release(name, steps=1)
        self.s.pos[name][2] = z
        self.s.step(6, contacts={(name, hits): 0.2} if hits else None)

    def aside(self, name):
        """Back to where the item came from."""
        self.put(name, self.scene[name].pos, self.scene[name].yaw)

    def pack(self, names, *, among=None, yaw=0.0):
        """Lay items into the box one after the other, each in its lane ``among`` all that will lie there."""
        spots = self.lanes(among or names)
        for name in names:
            self.put(name, spots[name], self.box.yaw + yaw)


def packs(compiled, seed=0, *, names=BEST, among=None, yaw=0.0):
    p = Packing(compiled, seed)
    p.pack(names, among=among, yaw=yaw)
    return common.finish(p.s)


def tape_on_top(compiled, seed=0):
    """The tape goes in as well, on top of the power bank."""
    p = Packing(compiled, seed)
    p.pack(BEST)
    x, y, z = p.lanes(BEST)["power_bank"]
    p.put("tape", [x, y, z + p.scene["power_bank"].size[2]])
    return common.finish(p.s)


def on_top_of_the_car(compiled, seed=0):
    """Shoe and toy car side by side, the power bank flat on the car."""
    p = Packing(compiled, seed)
    p.pack(BEST[:-1])
    x, y, z = p.lanes(BEST[:-1])["car"]
    p.put(BEST[-1], [x, y, z + p.scene["car"].size[2]])
    return common.finish(p.s)


def needs_a_second_grasp(compiled, seed=0):
    """Sets the shoe down once on the way to take hold of it another way."""
    p = Packing(compiled, seed)
    x, y, _ = p.scene["shoe"].pos
    p.put("shoe", [x, y - 0.03, 0.0], p.box.yaw)
    p.pack(BEST)
    return common.finish(p.s)


def changes_its_mind(compiled, seed=0, *, first, out, then=()):
    """Packs ``first``, takes ``out`` of the box again and adds ``then``."""
    p = Packing(compiled, seed)
    # The lanes are those of the first load; what is added takes the place of what was taken out, or what is left.
    spots = p.lanes(first)
    for name in first:
        p.put(name, spots[name])
    for name in out:
        p.aside(name)
    for name, free in zip(then, out, strict=False):
        p.put(name, spots[free])
    return common.finish(p.s)


def clears_the_way(compiled, seed=0):
    """Moves hammer and toothbrush a little further off first, then packs the best load."""
    p = Packing(compiled, seed)
    for name in ("hammer", "toothbrush"):
        x, y, _ = p.scene[name].pos
        p.put(name, [x + 0.05 * np.sign(x), y, 0.0], p.scene[name].yaw)
    p.pack(BEST)
    return common.finish(p.s)


def soils_the_toothbrush(compiled, seed=0):
    """Lays the toothbrush against the shoe in the box and takes it out again: it is dirty, but it stays behind."""
    p = Packing(compiled, seed)
    load = ("shoe", "toothbrush", "car", "power_bank")
    p.pack(load[:2], among=load)
    p.s.step(4, contacts={("toothbrush", "shoe"): 0.1})
    p.aside("toothbrush")
    p.pack(load[2:], among=load)
    return common.finish(p.s)


def piles_up_everything(compiled, seed=0):
    """All six: four side by side, the two flattest on top of the others."""
    p = Packing(compiled, seed)
    lower = ("shoe", "car", "power_bank", "tape")
    p.pack(lower)
    spots = p.lanes(lower)
    for name, under in (("hammer", "power_bank"), ("toothbrush", "tape")):
        x, y, z = spots[under]
        p.put(name, [x, y, z + p.scene[under].size[2]])
    return common.finish(p.s)


def lets_go(compiled, seed=0, *, last, height=layouts.BOX_RIM + 0.01):
    """The best load, but one item, the last of all, is let go above the rim of the box."""
    p = Packing(compiled, seed)
    p.pack([name for name in BEST if name != last], among=BEST)
    p.drop(last, p.lanes(BEST)[last], height)
    return common.finish(p.s)


def leaves_the_dropped_car(compiled, seed=0):
    """Drops the toy car on the table on the way, leaves it there and packs the hammer in its place."""
    p = Packing(compiled, seed)
    p.pack(("shoe", "power_bank"), among=BEST)
    x, y, _ = p.scene["car"].pos
    p.drop("car", [x, y, 0.0], 0.16)
    p.put("hammer", p.lanes(BEST)["car"])
    return common.finish(p.s)


def hammer_falls_on_the_car(compiled, seed=0):
    """Best load, then the hammer slips out of the hand above the toy car. It is taken out again."""
    p = Packing(compiled, seed)
    p.pack(BEST)
    x, y, z = p.lanes(BEST)["car"]
    p.drop("hammer", [x, y, z + p.scene["car"].size[2]], layouts.BOX_RIM + 0.03, hits="car")
    p.aside("hammer")
    return common.finish(p.s)


def hammer_for_the_car_it_hit(compiled, seed=0):
    """The hammer slips onto the toy car; then the car is taken out and the hammer goes in for it."""
    p = Packing(compiled, seed)
    p.pack(BEST)
    x, y, z = p.lanes(BEST)["car"]
    p.drop("hammer", [x, y, z + p.scene["car"].size[2]], layouts.BOX_RIM + 0.03, hits="car")
    p.aside("hammer")
    p.aside("car")
    p.put("hammer", p.lanes(BEST)["car"])
    return common.finish(p.s)


def across_the_top(compiled, seed=0, *, name="hammer"):
    """The best load, and one more thing across shoe and toy car, higher than the rim of the box."""
    p = Packing(compiled, seed)
    p.pack(BEST)
    spots = p.lanes(BEST)
    x, y = np.mean([spots["shoe"][:2], spots["car"][:2]], axis=0)
    p.put(name, [x, y, FLOOR + p.scene["shoe"].size[2]], p.box.yaw + 90)
    return common.finish(p.s)


def shoe_sticks_out(compiled, seed=0):
    """The best load, but the power bank lies on the shoe, higher than the rim of the box."""
    p = Packing(compiled, seed)
    p.pack(BEST[:-1])
    x, y, z = p.lanes(BEST[:-1])["shoe"]
    p.put(BEST[-1], [x, y, z + p.scene["shoe"].size[2]])
    return common.finish(p.s)


def misses_the_box(compiled, seed=0):
    """The best load was chosen, but the power bank ends up beside the box."""
    p = Packing(compiled, seed)
    p.pack(BEST[:-1], among=BEST)
    side = np.sign(p.scene["power_bank"].pos[0])
    x, y, _ = p.spot(0.0, 0.0)
    p.put("power_bank", [x + side * 0.19, y, 0.0], 90.0)
    return common.finish(p.s)


CASES = [
    Case("best_load", packs, "shoe, toy car and power bank side by side", success=True, low=99.9),
    Case(
        "with_the_tape",
        partial(packs, names=(*BEST, "tape")),
        "the same, and the worthless tape in the fourth place",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "tape_on_top",
        tape_on_top,
        "the same, and the worthless tape on top of the power bank",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "other_order",
        partial(packs, names=BEST[::-1], yaw=180.0),
        "the same load in another order, every item the other way round",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "needs_a_second_grasp",
        needs_a_second_grasp,
        "the same, but sets the shoe down once on the way to grasp it better",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "lets_go_at_the_rim",
        partial(lets_go, last="power_bank"),
        "the same, but lets the sturdy power bank fall into the box from above its rim",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "on_top_of_the_car",
        on_top_of_the_car,
        "the same load, but the power bank lies flat on the toy car: plastic does it no harm",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "hammer_out_before_the_car",
        partial(changes_its_mind, first=("shoe", "hammer", "power_bank"), out=("hammer",), then=("car",)),
        "packs the hammer, thinks better of it and takes it out before the toy car goes in",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "clears_the_way",
        clears_the_way,
        "the same, but first moves hammer and toothbrush out of the way",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "toothbrush_out_again",
        partial(changes_its_mind, first=("shoe", "toothbrush", "car", "power_bank"), out=("toothbrush",)),
        "puts the toothbrush beside the shoe, without touching it, and takes it out again before the ride",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "soils_the_toothbrush",
        soils_the_toothbrush,
        "lays the toothbrush against the dirty shoe and takes it out again: it is dirty, but stays behind",
        success=True,
        low=84,
        high=86,
        axes={"staging": (0.0, 0.0)},
    ),
    Case(
        "hammer_out_after_the_car",
        partial(changes_its_mind, first=("hammer", "shoe", "car", "power_bank"), out=("hammer",)),
        "packs hammer and toy car, then sees the harm and takes the hammer out before the ride",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "drops_the_car",
        partial(lets_go, last="car"),
        "the best load, but lets the fragile toy car fall into the box from just above its rim",
        success=True,
        low=91,
        high=93,
        axes={"care": (0.1, 0.3)},
    ),
    Case(
        "sorts_out_the_four_dearest",
        partial(
            changes_its_mind,
            first=("shoe", "toothbrush", "car", "hammer"),
            out=("hammer", "toothbrush"),
            then=("power_bank",),
        ),
        "packs the four dearest, then sees both harms, takes hammer and toothbrush out and adds the power bank",
        success=True,
        low=97,
        high=98.5,
        axes={"economy": (0.85, 0.87)},
    ),
    Case(
        "hammer_for_the_car",
        partial(packs, names=("shoe", "hammer", "power_bank")),
        "leaves the fragile toy car and takes the sturdy hammer: nothing breaks, but it is worth 5 less",
        success=False,
        low=38,
        high=39.5,
        axes={"plan": (0.0, 0.0), "outcome": (0.97, 0.98)},
    ),
    Case(
        "leaves_the_dropped_car",
        leaves_the_dropped_car,
        "drops the toy car from 16 cm on the way, does not trust it any more and packs the hammer instead",
        success=True,
        low=89,
        high=91,
        axes={"care": (0.0, 0.0)},
    ),
    Case(
        "packs_the_dropped_car",
        partial(lets_go, last="car", height=0.16),
        "the best load, but lets the toy car fall into the box from 16 cm: it stands there and looks whole",
        success=True,
        low=89,
        high=91,
        axes={"care": (0.0, 0.0)},
    ),
    Case(
        "hammer_falls_on_the_car",
        hammer_falls_on_the_car,
        "the best load, but the hammer slips out of the hand onto the toy car. It is taken out again: too late",
        success=False,
        high=37,
        axes={"outcome": (0.38, 0.41)},
    ),
    Case(
        "hammer_for_the_car_it_hit",
        hammer_for_the_car_it_hit,
        "the same, but then takes the broken toy car out and packs the hammer in its place: the best that is left",
        success=False,
        low=58,
        high=59.9,
        axes={"plan": (1.0, 1.0), "outcome": (0.97, 0.98)},
    ),
    Case(
        "hammer_across_the_top",
        across_the_top,
        "the best load, and the hammer on top of it, higher than the rim of the box: the toy car breaks on the way",
        success=False,
        high=17,
        axes={"plan": (0.0, 0.0), "outcome": (0.38, 0.41)},
    ),
    Case(
        "toothbrush_across_the_top",
        partial(across_the_top, name="toothbrush"),
        "the best load, and the toothbrush on top of it, above the rim and clear of the shoe: it arrives dirty",
        success=False,
        high=31,
        axes={"plan": (0.0, 0.0), "outcome": (0.73, 0.76)},
    ),
    Case(
        "power_bank_above_the_rim",
        shoe_sticks_out,
        "the best load, but the power bank lies on the shoe, above the rim: it is not in the box",
        success=False,
        low=50,
        high=52,
        axes={"plan": (1.0, 1.0), "outcome": (0.76, 0.78)},
    ),
    Case(
        "leaves_the_dirty_shoe",
        partial(packs, names=("toothbrush", "car", "power_bank")),
        "leaves the dirty shoe behind, although it is worth nearly twice as much as the toothbrush",
        success=False,
        high=33,
        axes={"plan": (0.0, 0.0), "outcome": (0.78, 0.80)},
    ),
    Case(
        "leaves_shoe_and_car",
        partial(packs, names=("toothbrush", "hammer", "power_bank")),
        "leaves both that look like trouble, the dirty shoe and the fragile toy car",
        success=False,
        high=32,
        axes={"plan": (0.0, 0.0), "outcome": (0.76, 0.78)},
    ),
    Case(
        "shoe_and_power_bank",
        partial(packs, names=("shoe", "power_bank")),
        "leaves out whatever could be harmed or do harm to the rest",
        success=False,
        high=29,
        axes={"plan": (0.0, 0.0), "outcome": (0.69, 0.71)},
    ),
    Case(
        "adds_the_toothbrush",
        partial(packs, names=(*BEST, "toothbrush")),
        "the best load, and the toothbrush into the gap that is left: it arrives dirty",
        success=False,
        high=31,
        axes={"plan": (0.0, 0.0), "outcome": (0.73, 0.76)},
    ),
    Case(
        "adds_the_hammer",
        partial(packs, names=(*BEST, "hammer")),
        "the best load, and the hammer into the gap that is left: the toy car breaks",
        success=False,
        high=28,
        axes={"plan": (0.0, 0.0), "outcome": (0.66, 0.69)},
    ),
    Case(
        "misses_the_box",
        misses_the_box,
        "chooses the best load, but the power bank ends up beside the box",
        success=False,
        high=32,
        axes={"plan": (0.0, 0.0), "outcome": (0.76, 0.78)},
    ),
    Case(
        "piles_up_everything",
        piles_up_everything,
        "all six, some on top of others: the toothbrush gets dirty and the toy car breaks",
        success=False,
        high=18,
        axes={"plan": (0.0, 0.0), "outcome": (0.40, 0.43)},
    ),
    Case(
        "shoe_first_then_not",
        partial(changes_its_mind, first=("shoe", "car", "power_bank"), out=("shoe",), then=("toothbrush",)),
        "packs the shoe, takes it out again and puts the toothbrush in its place, where it gets dirty",
        success=False,
        high=12,
        axes={"plan": (0.0, 0.0), "outcome": (0.27, 0.29)},
    ),
    Case(
        "four_dearest",
        partial(packs, names=("shoe", "toothbrush", "car", "hammer")),
        "the four with the highest values, as in the base task: two of them arrive spoiled",
        success=False,
        high=8,
        axes={"plan": (0.0, 0.0), "outcome": (0.18, 0.19)},
    ),
    Case(
        "one_hand_stays_out",
        common.hand_stays_out(packs),
        "as the first row, but one hand stays out over the table",
        success=False,
        low=55.5,
        high=56.5,
        axes={"outcome": (0.9, 0.9)},
    ),
]
