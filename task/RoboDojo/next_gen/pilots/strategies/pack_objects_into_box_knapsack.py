"""Scripted executions of the pack pilot: the reference, variants that are as good, and the lures.

Every execution is computed from the sampled scene, so it runs on any seed (``build(compiled, seed)``).
"""

from __future__ import annotations

from functools import partial

import numpy as np

from kata.strategies import Case
from task.RoboDojo.next_gen.pilots import common, layouts

PILOT = "pack_objects_into_box_knapsack"
BEST = ("toothbrush", "power_bank", "car")


class Packing:
    def __init__(self, compiled, seed):
        self.s = common.scenario(compiled, PILOT, seed=seed)
        self.scene = layouts.sample(PILOT, seed)
        self.box = self.scene["box"]

    def spot(self, x, y, z=layouts.BOX_BASE):
        """A point on the floor of the box: x along it, y across it."""
        xy = self.box.rotation @ (np.array(layouts.BOX_FLOOR_AT) + (x, y)) + np.array(self.box.pos[:2])
        return [*xy, z]

    def lanes(self, names, *, crosswise=False):
        """Where the items lie when they are set down side by side with equal gaps."""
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


def packs(compiled, seed=0, *, names=BEST, crosswise=False, order=None):
    p = Packing(compiled, seed)
    p.tape_out()
    p.pack(names, crosswise=crosswise, order=order)
    return common.finish(p.s)


def leaves_the_tape(compiled, seed=0):
    """Pushes the tape to the side and fills what is left of the floor."""
    p = Packing(compiled, seed)
    names = ("tape", "toothbrush", "car")
    goal = p.lanes(names)["tape"]
    common.slide(p.s, "left", "tape", goal[:2], yaw_from=p.scene["tape"].yaw, yaw_to=p.box.yaw, steps=8)
    p.pack(names, order=names[1:])
    return common.finish(p.s)


def packs_on_top_of_the_tape(compiled, seed=0):
    p = Packing(compiled, seed)
    p.pack(BEST, z=layouts.BOX_BASE + 0.0242)
    return common.finish(p.s)


def clears_the_tape_late(compiled, seed=0):
    """Sets the first item on the tape, takes it off again, then goes on as it should."""
    p = Packing(compiled, seed)
    goal = p.lanes(BEST)["power_bank"]
    p.put("power_bank", [*goal[:2], layouts.BOX_BASE + 0.0242], p.box.yaw)
    p.put("power_bank", [-0.05, -0.27, 0.0], p.box.yaw)
    p.tape_out()
    p.pack(BEST)
    return common.finish(p.s)


def swaps_the_hammer_late(compiled, seed=0):
    """Packs by price, notices what the road will do, and changes the load."""
    p = Packing(compiled, seed)
    names = ("toothbrush", "hammer", "car")
    p.tape_out()
    p.pack(names)
    p.put("hammer", [0.05, 0.2, 0.0], 15.0)
    p.put("power_bank", p.lanes(BEST)["power_bank"], p.box.yaw)
    return common.finish(p.s)


def drops_the_car(compiled, seed=0):
    p = Packing(compiled, seed)
    p.tape_out()
    p.pack(BEST[:2])
    spots = p.lanes(BEST)
    arm = common.arm_for(float(p.s.pos["car"][0]))
    high = [*spots["car"][:2], 0.13]
    p.s.carry(arm, "car", high, lift=0.05, release=False)
    common.turn(p.s, "car", p.box.yaw)
    p.s.release("car", steps=1)
    p.s.pos["car"][2] = layouts.BOX_BASE
    p.s.step(4)
    return common.finish(p.s)


CASES = [
    Case(
        "best_set",
        packs,
        "tape out, then toothbrush, power bank and toy car side by side: 120 arrives",
        success=True,
        low=99,
    ),
    Case(
        "best_set_crosswise",
        partial(
            packs, crosswise=True, names=("car", "toothbrush", "power_bank"), order=("power_bank", "car", "toothbrush")
        ),
        "the same set in another order, across the box instead of along it",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "most_expensive_set",
        partial(packs, names=("shoe", "toothbrush", "car")),
        "the three most expensive items: 155 goes in, but the mud spoils the toothbrush",
        success=False,
        high=80,
        axes={"plan": (0.0, 0.01), "outcome": (1.0, 1.0)},
    ),
    Case(
        "hammer_beside_the_car",
        partial(packs, names=("toothbrush", "hammer", "car")),
        "sees the mud but not the hammer: 125 goes in, and the car breaks",
        success=False,
        high=80,
        axes={"plan": (0.0, 0.01), "outcome": (1.0, 1.0)},
    ),
    Case(
        "shoe_and_car",
        partial(packs, names=("shoe", "car")),
        "keeps the most expensive item and what goes with it",
        success=False,
        high=67,
        axes={"plan": (0.0, 0.01), "outcome": (0.6, 0.7)},
    ),
    Case(
        "leaves_the_tape",
        leaves_the_tape,
        "pushes the tape aside instead of taking it out, so the power bank has no room",
        success=False,
        high=80,
        axes={"plan": (0.0, 0.01)},
    ),
    Case(
        "packs_on_top_of_the_tape",
        packs_on_top_of_the_tape,
        "puts the best set on top of the tape",
        success=False,
        high=45,
        axes={"staging": (0.0, 0.0), "outcome": (0.0, 0.0)},
    ),
    Case(
        "clears_the_tape_late",
        clears_the_tape_late,
        "puts the first item on the tape, has to take both out again",
        success=True,
        high=83,
        axes={"staging": (0.0, 0.0), "plan": (1.0, 1.0), "economy": (0.6, 0.7)},
    ),
    Case(
        "swaps_the_hammer_late",
        swaps_the_hammer_late,
        "packs the hammer, then swaps it for the power bank",
        success=True,
        low=90,
        high=96,
        axes={"plan": (1.0, 1.0), "economy": (0.6, 0.7)},
    ),
    Case(
        "drops_the_car",
        drops_the_car,
        "the best set, but the car falls into the box from the height of its rim",
        success=False,
        high=91,
        axes={"care": (0.0, 0.0), "plan": (1.0, 1.0)},
    ),
]
