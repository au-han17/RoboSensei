"""Scripted executions of the pack pilot: the reference, variants that are as good, and the lures.

Every execution is computed from the sampled scene, so it runs on any seed (``build(compiled, seed)``).
"""

from __future__ import annotations

from functools import partial

import numpy as np

from kata.geometry import quat_multiply
from kata.strategies import Case
from task.RoboDojo.next_gen.pilots import common, layouts, packing

PILOT = "pack_objects_into_box_knapsack"
BEST = layouts.BEST_LOAD
FLOOR = layouts.BOX_BASE


class Packing:
    def __init__(self, compiled, seed):
        self.s = common.scenario(compiled, PILOT, seed=seed)
        self.scene = layouts.sample(PILOT, seed)
        self.box = self.scene["box"]

    def put(self, name, spot, *, above=0.0):
        """Lay a thing into the box, at (x, y, degrees) on its floor or ``above`` it."""
        x, y, turned = spot
        common.place(self.s, name, [*packing.spot(self.box, x, y), FLOOR + above], lift=0.16)
        common.turn(self.s, name, self.box.yaw + turned)
        self.s.step(6)

    def drop(self, name, spot, height):
        """Carry a thing over its place in the box and let it go there, ``height`` above the table."""
        x, y, turned = spot
        there = packing.spot(self.box, x, y)
        self.s.carry(common.arm_for(float(self.s.pos[name][0])), name, [*there, height], lift=0.05, release=False)
        common.turn(self.s, name, self.box.yaw + turned)
        self.s.release(name, steps=1)
        self.s.pos[name][2] = FLOOR
        self.s.step(6)

    def aside(self, name):
        """Back to where the thing came from."""
        common.place(self.s, name, self.scene[name].pos, lift=0.16)
        common.turn(self.s, name, self.scene[name].yaw)
        self.s.step(6)

    def pack(self, names, spots=None):
        """Lay things into the box one after the other, side by side in this order unless ``spots`` says where."""
        spots = spots or packing.row(tuple(names))
        for name in names:
            self.put(name, spots[name])
        return spots

    def stand(self, name, axis):
        """Turn a thing by 90 degrees about its own x or y axis: on its side, or on end."""
        half = np.sqrt(0.5)
        self.s.quat[name] = quat_multiply(
            self.s.quat[name], np.array([half, half * (axis == "x"), half * (axis == "y"), 0.0])
        )


def packs(compiled, seed=0, *, names=BEST, wall=-1, found=False):
    """Things side by side in this order, or as the search has found that they fit."""
    p = Packing(compiled, seed)
    p.pack(names, packing.found(names) if found else packing.row(tuple(names), wall))
    return common.finish(p.s)


def shoe_on_its_side(compiled, seed=0):
    """The best load, but the shoe lies on its side: 7.0 cm high instead of 7.4, and so much wider."""
    p = Packing(compiled, seed)
    spots = packing.row(BEST)
    _, width, height = p.scene["shoe"].size
    for name in BEST[1:]:
        x, y, turned = spots[name]
        p.put(name, (x, y + height - width, turned))
    x, y, _ = spots["shoe"]
    # It turns about the middle of its underside, which ends up beside the hammer and as high as half the shoe is wide.
    p.put("shoe", (x, y + height - width / 2, 0), above=width / 2)
    p.stand("shoe", "x")
    p.s.step(6)
    return common.finish(p.s)


def pushes_it_tight(compiled, seed=0):
    """Lays hammer, power bank and toothbrush down with room for the fingers and pushes them together, then adds the shoe."""
    p = Packing(compiled, seed)
    spots = packing.row(BEST)
    loose = {name: (x, y - 0.012 * index, turned) for index, (name, (x, y, turned)) in enumerate(spots.items())}
    for name in BEST[:0:-1]:
        p.put(name, loose[name])
    goals = {name: [*packing.spot(p.box, *spots[name][:2])] for name in BEST[1:]}
    common.slide(p.s, "right", BEST[1], goals[BEST[1]], also={name: goals[name] for name in BEST[2:]})
    p.put("shoe", spots["shoe"])
    return common.finish(p.s)


def needs_a_second_grasp(compiled, seed=0):
    """Sets the shoe down once on the way to take hold of it another way."""
    p = Packing(compiled, seed)
    x, y, _ = p.scene["shoe"].pos
    common.place(p.s, "shoe", [x, y - 0.03, 0.0])
    p.pack(BEST)
    return common.finish(p.s)


def moves_the_tape_away(compiled, seed=0):
    """Moves the worthless tape out of the way first, then packs the best load."""
    p = Packing(compiled, seed)
    x, y, _ = p.scene["tape"].pos
    common.place(p.s, "tape", [x + 0.05 * np.sign(x), y, 0.0])
    p.pack(BEST)
    return common.finish(p.s)


def lets_go_at_the_rim(compiled, seed=0):
    """The best load, but the sturdy power bank falls into the box from just above its rim."""
    p = Packing(compiled, seed)
    spots = packing.row(BEST)
    p.pack([name for name in BEST if name != "power_bank"], spots)
    p.drop("power_bank", spots["power_bank"], layouts.BOX_RIM + 0.01)
    return common.finish(p.s)


def tries_the_dearest_first(compiled, seed=0):
    """Toothbrush, power bank and toy car go in. The shoe does not fit beside them, so the car goes out again, and hammer and
    shoe come in."""
    p = Packing(compiled, seed)
    p.pack(("toothbrush", "power_bank", "car"))
    p.aside("car")
    spots = packing.row(("toothbrush", "power_bank", "hammer", "shoe"))
    p.pack(("hammer", "shoe"), spots)
    return common.finish(p.s)


def drops_the_car(compiled, seed=0):
    """Wants to pack the toy car, drops it on the table from 16 cm, leaves it there and packs the best load."""
    p = Packing(compiled, seed)
    x, y, _ = p.scene["car"].pos
    p.s.carry(common.arm_for(x), "car", [x, y, 0.16], lift=0.0, release=False)
    p.s.release("car", steps=1)
    p.s.pos["car"][2] = 0.0
    p.s.step(6)
    p.pack(BEST)
    return common.finish(p.s)


def touches_the_shoe(compiled, seed=0):
    """The best load, but the toothbrush brushes along the dirty shoe on its way into the box."""
    p = Packing(compiled, seed)
    spots = p.pack(BEST[:-1], packing.row(BEST))
    over = packing.spot(p.box, *spots["shoe"][:2])
    arm = common.arm_for(p.scene["toothbrush"].pos[0])
    p.s.carry(arm, "toothbrush", [*over, FLOOR + p.scene["shoe"].size[2]], lift=0.08, release=False)
    p.s.step(3, contacts={("toothbrush", "shoe"): 0.05})
    p.put("toothbrush", spots["toothbrush"])
    return common.finish(p.s)


def one_on_top(compiled, seed=0, *, below, under, top, found=False):
    """Some things side by side, and one more flat on top of one of them."""
    p = Packing(compiled, seed)
    x, y, turned = p.pack(below, packing.found(below) if found else None)[under]
    p.put(top, (x, y, turned), above=p.scene[under].size[2])
    return common.finish(p.s)


def bank_on_edge(compiled, seed=0):
    """The four dearest side by side: the power bank stands on its long edge, 2 cm wide and 6 cm high."""
    p = Packing(compiled, seed)
    width = {"shoe": 0.0700, "car": 0.0798, "power_bank": 0.0201, "toothbrush": 0.0262}
    edge = -layouts.BOX_FLOOR[1] / 2
    for name in width:
        middle = edge + width[name] / 2
        edge += width[name] + 0.002
        if name == "power_bank":  # it turns about the middle of its underside, which ends up on its left
            p.put(name, (0.0, middle + width[name] / 2, 0), above=p.scene[name].size[1] / 2)
            p.stand(name, "x")
            p.s.step(6)
        else:
            p.put(name, (0.0, middle, 0))
    return common.finish(p.s)


def misses_the_box(compiled, seed=0):
    """The best load was chosen, but the hammer ends up beside the box."""
    p = Packing(compiled, seed)
    p.pack([name for name in BEST if name != "hammer"], packing.row(BEST))
    side = np.sign(p.scene["hammer"].pos[0])
    x, y = packing.spot(p.box, 0.0, 0.0)
    common.place(p.s, "hammer", [x + side * 0.19, y, 0.0])
    return common.finish(p.s)


def runs_out_of_time(compiled, seed=0):
    """Three things of the best load are in; the toothbrush is still in the hand when the five minutes are over."""
    p = Packing(compiled, seed)
    p.pack(BEST[:-1], packing.row(BEST))
    x, y, _ = p.scene["toothbrush"].pos
    p.s.carry(common.arm_for(x), "toothbrush", [x, y, 0.16], lift=0.0, release=False)
    return p.s.build()


CASES = [
    Case(
        "best_load", packs, "shoe, hammer, power bank and toothbrush side by side in this order", success=True, low=99.9
    ),
    Case(
        "bank_next_to_the_shoe",
        partial(packs, names=("shoe", "power_bank", "hammer", "toothbrush")),
        "the same, but the power bank lies next to the shoe and the hammer next to the toothbrush",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "from_the_other_side",
        partial(packs, wall=1),
        "the same in mirror image: the shoe lies at the other wall",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "pushes_it_tight",
        pushes_it_tight,
        "the same, but lays the things down loosely and pushes them together before the shoe goes in",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "shoe_on_its_side",
        shoe_on_its_side,
        "the same, but the shoe lies on its side",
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
        lets_go_at_the_rim,
        "the same, but lets the sturdy power bank fall into the box from above its rim",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "moves_the_tape_away",
        moves_the_tape_away,
        "the same, but first moves the worthless tape out of the way",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "tries_the_dearest_first",
        tries_the_dearest_first,
        "packs toothbrush, power bank and toy car, sees that the shoe does not fit, and takes the car out for the hammer",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "drops_the_car",
        drops_the_car,
        "lets the toy car fall on the table from 16 cm on the way, leaves it there and packs the best load",
        success=True,
        low=89.9,
        high=90.1,
        axes={"care": (0.0, 0.0)},
    ),
    Case(
        "touches_the_shoe",
        touches_the_shoe,
        "the best load, but the toothbrush brushes along the dirty shoe on its way in: it is worth nothing",
        success=False,
        axes={"plan": (1.0, 1.0), "outcome": (0.74, 0.75), "staging": (0.0, 0.0)},
    ),
    Case(
        "hammer_shoe_car_bank",
        partial(packs, names=("car", "shoe", "hammer", "power_bank"), found=True),
        "leaves the toothbrush out, which the shoe soils anyway, and lays the shoe between toy car and hammer: worth 235.25",
        success=False,
        axes={"plan": (0.0, 0.0), "outcome": (0.96, 0.97)},
    ),
    Case(
        "four_of_the_base_task",
        partial(packs, names=("car", "shoe", "hammer", "toothbrush"), found=True),
        "the four of the base task in the best order they have: toy car, shoe, hammer, toothbrush, worth 230.25",
        success=False,
        axes={"plan": (0.0, 0.0), "outcome": (0.94, 0.95)},
    ),
    Case(
        "hammer_next_to_the_car",
        partial(packs, names=("shoe", "hammer", "car", "toothbrush"), found=True),
        "the same four with shoe and toothbrush as far apart as possible: the hammer lies next to the toy car, 225.50",
        success=False,
        axes={"plan": (0.0, 0.0), "outcome": (0.92, 0.93)},
    ),
    Case(
        "one_thing_between",
        partial(packs, names=("shoe", "hammer", "toothbrush", "power_bank")),
        "the best four, but only the hammer lies between shoe and toothbrush: worth 225",
        success=False,
        axes={"plan": (0.0, 0.0), "outcome": (0.92, 0.93)},
    ),
    Case(
        "toothbrush_next_to_the_shoe",
        partial(packs, names=("shoe", "toothbrush", "hammer", "power_bank")),
        "the best four, but the toothbrush lies next to the shoe: it arrives dirty for sure, 180",
        success=False,
        axes={"plan": (0.0, 0.0), "outcome": (0.74, 0.75)},
    ),
    Case(
        "no_risk",
        partial(packs, names=("shoe", "car", "power_bank"), found=True),
        "leaves out whatever could be harmed or do harm to the rest: shoe, toy car and power bank, 215",
        success=False,
        axes={"plan": (0.0, 0.0), "outcome": (0.88, 0.89)},
    ),
    Case(
        "leaves_the_dirty_shoe",
        partial(packs, names=("toothbrush", "car", "power_bank")),
        "leaves the dirty shoe behind, the most valuable of all: 205",
        success=False,
        axes={"plan": (0.0, 0.0), "outcome": (0.84, 0.85)},
    ),
    Case(
        "dearest_by_width",
        partial(packs, names=("shoe", "car", "toothbrush")),
        "adds up the widths: shoe, toy car and toothbrush are the dearest that fit side by side, 210",
        success=False,
        axes={"plan": (0.0, 0.0), "outcome": (0.86, 0.87)},
    ),
    Case(
        "tape_between",
        partial(packs, names=("shoe", "power_bank", "tape", "toothbrush"), found=True),
        "keeps shoe and toothbrush apart with the worthless tape instead of the hammer: 213",
        success=False,
        axes={"plan": (0.0, 0.0), "outcome": (0.87, 0.88)},
    ),
    Case(
        "tape_on_top",
        partial(one_on_top, below=BEST, under="power_bank", top="tape"),
        "the best load, and the worthless tape on top of the power bank: not everything lies flat on the bottom",
        success=False,
        axes={"plan": (1.0, 1.0), "outcome": (0.9, 0.9)},
    ),
    Case(
        "bank_on_top",
        partial(one_on_top, below=("shoe", "car", "toothbrush"), under="car", top="power_bank"),
        "the four dearest, with the power bank on top of the toy car",
        success=False,
        axes={"plan": (0.0, 0.0), "outcome": (0.84, 0.85)},
    ),
    Case(
        "toothbrush_on_top",
        partial(one_on_top, below=("shoe", "car", "power_bank"), under="car", top="toothbrush", found=True),
        "the four dearest, with the toothbrush on top of the toy car",
        success=False,
        axes={"plan": (0.0, 0.0), "outcome": (0.79, 0.80)},
    ),
    Case(
        "bank_on_edge",
        bank_on_edge,
        "the four dearest side by side, but the power bank stands on its long edge",
        success=False,
        axes={"plan": (0.0, 0.0), "outcome": (0.84, 0.85)},
    ),
    Case(
        "misses_the_box",
        misses_the_box,
        "chooses the best load, but the hammer ends up beside the box",
        success=False,
        axes={"plan": (0.0, 0.0), "outcome": (0.80, 0.81)},
    ),
    Case(
        "runs_out_of_time",
        runs_out_of_time,
        "three things of the best load are in, the toothbrush is still in the hand when the five minutes are over",
        success=False,
        axes={"plan": (0.0, 0.0), "outcome": (0.66, 0.67)},
    ),
    Case(
        "one_hand_stays_out",
        common.hand_stays_out(packs),
        "as the first row, but one hand stays out over the table",
        success=False,
        axes={"plan": (1.0, 1.0), "outcome": (0.9, 0.9)},
    ),
]
