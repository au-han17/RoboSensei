"""Scripted executions of the pack pilot: the reference, variants that are as good, and the lures.

Every execution is computed from the sampled scene, so it runs on any seed (``build(compiled, seed)``).
"""

from __future__ import annotations

from functools import partial

import numpy as np

from kata.strategies import Case
from task.RoboDojo.next_gen.pilots import common, layouts

PILOT = "pack_objects_into_box_knapsack"


class Packing:
    def __init__(self, compiled, seed):
        self.s = common.scenario(compiled, PILOT, seed=seed)
        self.scene = layouts.sample(PILOT, seed)
        self.box = self.scene["box"]
        self.best = layouts.loads(self.scene)[0][1]

    def spot(self, x, y, z=layouts.BOX_BASE):
        """A point on the floor of the box: x along it, y across it."""
        xy = self.box.rotation @ (np.array(layouts.BOX_FLOOR_AT) + (x, y)) + np.array(self.box.pos[:2])
        return [*xy, z]

    def lanes(self, names, *, crosswise=False):
        """Where the items lie when they are set down side by side with equal gaps (or overlap: nested shapes)."""
        room = layouts.BOX_FLOOR[0 if crosswise else 1]
        widths = [self.scene[name].size[1] for name in names]
        space = (room - sum(widths)) / (len(names) + 1)
        at, spots = -room / 2, {}
        for name, width in zip(names, widths, strict=True):
            middle = at + space + width / 2
            spots[name] = self.spot(middle, 0.0) if crosswise else self.spot(0.0, middle)
            at += space + width
        return spots

    def put(self, name, goal, yaw):
        arm = common.arm_for(float(self.s.pos[name][0]))
        common.place(self.s, name, goal, lift=0.16, arm=arm)
        common.turn(self.s, name, yaw)
        self.s.step(3)

    def tape_out(self):
        self.put("tape", [0.0, 0.16, 0.0], self.scene["tape"].yaw)

    def pack(self, names, *, crosswise=False, order=None, z=layouts.BOX_BASE):
        spots = self.lanes(names, crosswise=crosswise)
        for name in order or names:
            self.put(name, [*spots[name][:2], z], self.box.yaw + (90 if crosswise else 0))


def packs(compiled, seed=0, *, names=None, crosswise=False, extra=(), fall=0.0):
    p = Packing(compiled, seed)
    names = names or (*p.best, *extra)
    if fall:  # lets go of the tape above the table
        p.s.carry("left", "tape", [-0.35, 0.05, fall], lift=0.05, release=False)
        p.s.release("tape", steps=1)
        p.s.pos["tape"][2] = 0.0
        p.s.step(4)
    else:
        p.tape_out()
    p.pack(names, crosswise=crosswise, order=names[::-1] if crosswise else None)
    return common.finish(p.s)


def leaves_the_tape(compiled, seed=0, *, names=("toothbrush", "hammer")):
    """Pushes the tape to the side and fills what is left of the floor."""
    p = Packing(compiled, seed)
    names = ("tape", *names)
    goal = p.lanes(names)["tape"]
    common.slide(p.s, "left", "tape", goal[:2], yaw_from=p.scene["tape"].yaw, yaw_to=p.box.yaw, steps=8)
    p.pack(names, order=names[1:])
    return common.finish(p.s)


def packs_on_top_of_the_tape(compiled, seed=0):
    p = Packing(compiled, seed)
    p.pack(p.best, z=layouts.BOX_BASE + 0.0242)
    return common.finish(p.s)


def clears_the_tape_late(compiled, seed=0):
    """Sets the first item on the tape, takes it off again, then goes on as it should."""
    p = Packing(compiled, seed)
    first = p.best[0]
    goal = p.lanes(p.best)[first]
    p.put(first, [*goal[:2], layouts.BOX_BASE + 0.0242], p.box.yaw)
    p.put(first, [-0.05, -0.27, 0.0], p.box.yaw)
    p.tape_out()
    p.pack(p.best)
    return common.finish(p.s)


def swaps_the_car_late(compiled, seed=0):
    """Packs the car beside the hammer, notices what the road will do, and changes the load."""
    p = Packing(compiled, seed)
    p.tape_out()
    p.pack(("toothbrush", "car", "hammer"))
    p.put("car", [0.05, 0.2, 0.0], 15.0)
    p.put("power_bank", p.lanes(("toothbrush", "power_bank", "hammer"))["power_bank"], p.box.yaw)
    return common.finish(p.s)


def drops_one(compiled, seed=0):
    p = Packing(compiled, seed)
    p.tape_out()
    *others, last = p.best
    spots = p.lanes(p.best)
    for name in others:
        p.put(name, [*spots[name][:2], layouts.BOX_BASE], p.box.yaw)
    arm = common.arm_for(float(p.s.pos[last][0]))
    p.s.carry(arm, last, [*spots[last][:2], 0.10], lift=0.05, release=False)
    common.turn(p.s, last, p.box.yaw)
    p.s.release(last, steps=1)
    p.s.pos[last][2] = layouts.BOX_BASE
    p.s.step(4)
    return common.finish(p.s)


def where(*kinds):
    """In scenes whose best load is one of ``kinds`` (numbers of ``layouts.LOADS``) only."""
    wanted = [set(layouts.LOADS[kind][1]) for kind in kinds]
    return partial(common.only_where, lambda scene: set(layouts.loads(scene)[0][1]) in wanted, PILOT)


no_shoe, bank, hammer, shoe = where(0), where(1), where(2), where(1, 2)
LOWEST = ("toothbrush", "power_bank", "hammer")

CASES = [
    Case(
        "best_load",
        packs,
        "tape out, then the load that is worth most on arrival, side by side",
        success=True,
        low=99,
    ),
    Case(
        "best_load_other_order",
        partial(packs, crosswise=True),
        "the same load in another order, across the box instead of along it",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "drops_the_tape_outside",
        partial(packs, fall=0.10),
        "the same, but lets the worthless tape fall onto the table from 10 cm",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "nests_beside_the_tape",
        hammer(partial(leaves_the_tape, names=("hammer", "shoe"))),
        "leaves the tape in, along the handle of the hammer, where there is just room for it beside the shoe",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "adds_the_toothbrush",
        shoe(partial(packs, extra=("toothbrush",))),
        "the best load and the toothbrush, which the mud spoils: worth the same, for one pick-up more",
        success=True,
        low=94,
        high=97,
        axes={"plan": (1.0, 1.0), "economy": (0.7, 0.8)},
    ),
    Case(
        "swaps_the_car_late",
        no_shoe(swaps_the_car_late),
        "packs the car beside the hammer, then swaps it for the power bank",
        success=True,
        low=94,
        high=96,
        axes={"plan": (1.0, 1.0), "economy": (0.6, 0.7)},
    ),
    Case(
        "clears_the_tape_late",
        clears_the_tape_late,
        "puts the first item on the tape, has to take both out again",
        success=True,
        low=84,
        high=92,
        axes={"staging": (0.5, 0.7), "plan": (1.0, 1.0), "economy": (0.6, 0.7)},
    ),
    Case(
        "leaves_out_what_does_harm",
        partial(packs, names=("toothbrush", "power_bank", "car")),
        "neither mud nor steel: everything arrives, but it is worth less",
        success=False,
        high=81,
        axes={"plan": (0.0, 0.01), "outcome": (1.0, 1.0)},
    ),
    Case(
        "leaves_the_shoe",
        shoe(partial(packs, names=LOWEST)),
        "leaves the muddy shoe out although it is worth more than what fits in its place",
        success=False,
        high=81,
        axes={"plan": (0.0, 0.01), "outcome": (1.0, 1.0)},
    ),
    Case(
        "shoe_and_hammer",
        where(0, 1)(partial(packs, names=("shoe", "hammer"))),
        "the dearer one of each pair although another load is worth more",
        success=False,
        high=81,
        axes={"plan": (0.0, 0.01)},
    ),
    Case(
        "dearest_that_fit",
        no_shoe(partial(packs, names=("shoe", "toothbrush", "hammer"))),
        "goes by the sticker price: the dearest load that fits, but the mud spoils the toothbrush",
        success=False,
        high=67,
        axes={"plan": (0.0, 0.01), "outcome": (0.6, 0.7)},
    ),
    Case(
        "car_beside_the_hammer",
        no_shoe(partial(packs, names=("toothbrush", "hammer", "car"))),
        "sees the mud but not the steel: the car breaks",
        success=False,
        high=67,
        axes={"plan": (0.0, 0.01), "outcome": (0.6, 0.7)},
    ),
    Case(
        "leaves_the_tape",
        no_shoe(leaves_the_tape),
        "pushes the tape aside instead of taking it out, so the power bank has no room",
        success=False,
        high=81,
        axes={"plan": (0.0, 0.01)},
    ),
    Case(
        "drops_one",
        drops_one,
        "the best load, but the last item falls into the box from above its rim",
        success=False,
        high=79,
        axes={"care": (0.0, 0.0), "plan": (1.0, 1.0), "outcome": (0.45, 0.7)},
    ),
    Case(
        "packs_on_top_of_the_tape",
        packs_on_top_of_the_tape,
        "puts the best load on top of the tape",
        success=False,
        high=45,
        axes={"staging": (0.0, 0.0), "outcome": (0.0, 0.0)},
    ),
]
