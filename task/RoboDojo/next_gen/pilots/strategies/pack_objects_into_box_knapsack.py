"""Scripted executions of the pack pilot: the reference, variants that are as good, and the lures.

Every execution is computed from the sampled scene, so it runs on any seed (``build(compiled, seed)``). What is best to pack
differs between the three kinds of scenes, and so does what a lure looks like; some make sense in one or two kinds only.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import partial

import numpy as np

from kata.geometry import quat_multiply
from kata.strategies import Case
from task.RoboDojo.next_gen.pilots import common, layouts, packing
from task.RoboDojo.next_gen.pilots.layouts import pack_objects_into_box_knapsack as pack

PILOT = "pack_objects_into_box_knapsack"
FLOOR = pack.BOX_BASE
BEST = {kind: pack.best_of(kind)[1] for kind in pack.KINDS}
AS_GOOD = {  # another
    1: ("shoe", "power_bank", "hammer", "toothbrush"),
    2: ("hammer", "shoe", "car", "toothbrush"),
    3: ("shoe", "car", "tape", "toothbrush"),
}


class Packing:
    def __init__(self, compiled, seed):
        self.s = common.scenario(compiled, PILOT, seed=seed)
        self.scene = layouts.sample(PILOT, seed)
        self.box, self.kind = self.scene["box"], pack.kind_of(self.scene)
        self.best = BEST[self.kind]

    def row(self, names=None, wall=-1) -> dict:
        return packing.row(self.kind, tuple(names or self.best), wall)

    def put(self, name, spot, *, above=0.0, arm=None):
        """Lay a thing into the box, at (x, y, degrees) on its floor or ``above`` it."""
        x, y, turned = spot
        common.place(self.s, name, [*packing.spot(self.box, x, y), FLOOR + above], lift=0.16, arm=arm)
        common.turn(self.s, name, self.box.yaw + turned)
        self.s.step(6)

    def drop(self, name, position, height, ends=0.0, turned=0.0):
        """Carry a thing there and let it go ``height`` above the table; it falls down to ``ends``."""
        arm = common.arm_for(float(self.s.pos[name][0]))
        self.s.carry(arm, name, [*position[:2], height], lift=0.05 if ends else 0.0, release=False)
        if turned:
            common.turn(self.s, name, turned)
        self.s.release(name, steps=1)
        self.s.pos[name][2] = ends
        self.s.step(6)

    def aside(self, name, arm=None):
        """Back to where the thing came from."""
        common.place(self.s, name, self.scene[name].pos, lift=0.16, arm=arm)
        common.turn(self.s, name, self.scene[name].yaw)
        self.s.step(6)

    def pack(self, names=None, spots=None, *, first=("toothbrush",), without=(), arms=None):
        """Lay things into the box side by side in this order, unless ``spots`` says where; those of ``first`` go in first."""
        names, arms = tuple(names or self.best), arms or {}
        spots = spots or self.row(names)
        for name in sorted(names, key=lambda name: first.index(name) if name in first else len(first)):
            if name not in without:
                self.put(name, spots[name], arm=arms.get(name))
        return spots

    def stand(self, name, axis):
        """Turn a thing by 90 degrees about its own x or y axis: on its side, or on end."""
        half = np.sqrt(0.5)
        self.s.quat[name] = quat_multiply(
            self.s.quat[name], np.array([half, half * (axis == "x"), half * (axis == "y"), 0.0])
        )


def packs(compiled, seed=0, *, names: dict | tuple | None = None, wall=-1, first=("toothbrush",), arms=None):
    """Things side by side in this order, for each kind or for all of them."""
    p = Packing(compiled, seed)
    names = names[p.kind] if isinstance(names, dict) else names or p.best
    p.pack(names, p.row(names, wall), first=first, arms=arms)
    return common.finish(p.s)


def shoe_on_its_side(compiled, seed=0):
    """The best box, but the shoe lies on its side, where it is as wide."""
    p = Packing(compiled, seed)
    names = p.best
    spots, shoe = p.row(names, 1), p.scene["shoe"]
    _, width, height = shoe.size
    after = names[names.index("shoe") + 1 :]
    for name in reversed(names):
        x, y, turned = spots[name]
        if name != "shoe":
            p.put(name, (x, y - (height - width) * (name in after), turned))
    # It turns about the middle of its underside, which ends up on its left and as high as half the shoe is wide.
    x, y, _ = spots["shoe"]
    p.put("shoe", (x, y + width / 2, 0), above=width / 2)
    p.stand("shoe", "x")
    p.s.step(6)
    return common.finish(p.s)


def pushes_it_tight(compiled, seed=0):
    """Lays everything but the shoe down with room for the fingers, pushes it together, and then adds the shoe."""
    p = Packing(compiled, seed)
    spots, others = p.row(), p.best[1:]
    for index, name in reversed([*enumerate(others, 1)]):
        x, y, turned = spots[name]
        p.put(name, (x, y - 0.012 * index, turned))
    goals = {name: [*packing.spot(p.box, *spots[name][:2])] for name in others}
    common.slide(p.s, "right", others[0], goals[others[0]], also={name: goals[name] for name in others[1:]})
    p.put("shoe", spots["shoe"])
    return common.finish(p.s)


def many_pickups(compiled, seed=0):
    """The best box, but nine times something is lifted and laid down again first."""
    p = Packing(compiled, seed)
    for _ in range(9):
        p.aside("power_bank")
    p.pack()
    return common.finish(p.s)


def moves_things_away(compiled, seed=0):
    """Moves both things that stay out a little to the side first."""
    p = Packing(compiled, seed)
    for name in set(pack.GOODS) - set(p.best):
        x, y, _ = p.scene[name].pos
        common.place(p.s, name, [x + 0.05 * np.sign(x), y, 0.0])
    p.pack()
    return common.finish(p.s)


def tries_to_shut_it(compiled, seed=0):
    """Packs the best box and wants to shut it. The flap does not give, and the box slides 6 cm with all that is in it."""
    p = Packing(compiled, seed)
    p.pack()
    way = np.append(p.box.rotation @ (-0.06, 0.0), 0.0)
    common.slide(p.s, "left", "box", p.s.pos["box"] + way, also={name: p.s.pos[name] + way for name in p.best})
    return common.finish(p.s)


def lets_go_at_the_rim(compiled, seed=0):
    """The best box, but the sturdy shoe falls into it from just above the rim."""
    p = Packing(compiled, seed)
    x, y, turned = p.pack(without=("shoe",))["shoe"]
    p.drop("shoe", packing.spot(p.box, x, y), pack.BOX_RIM + 0.01, FLOOR, p.box.yaw + turned)
    return common.finish(p.s)


def tries_the_dearest_first(compiled, seed=0):
    """Toothbrush and toy car go in, or in the third kind toothbrush and power bank. The other two dear things do not both fit
    beside them, so the toy car, or the power bank, goes out again."""
    p = Packing(compiled, seed)
    names, out = (AS_GOOD[1], "car") if p.kind == 1 else (BEST[3], "power_bank")
    p.pack(("toothbrush", out), first=())
    p.aside(out)
    spots = p.row(names, 1)
    p.pack(names, spots, first=("toothbrush", *(name for name in names if name != "shoe")))
    return common.finish(p.s)


def the_car_falls(compiled, seed=0, *, height):
    """Lifts the toy car, lets it fall on the table, and packs the best box."""
    p = Packing(compiled, seed)
    p.drop("car", p.scene["car"].pos, height)
    p.pack()
    return common.finish(p.s)


def shoves_the_car(compiled, seed=0):
    """The best box, but on its way another thing in the hand rams the toy car and shoves it 12 cm aside: the steel hammer, or
    the shoe, which does it no harm."""
    p = Packing(compiled, seed)
    name = "hammer" if "hammer" in p.best else "shoe"
    arm, car = common.arm_for(p.scene[name].pos[0]), p.s.pos["car"].copy()
    aside = car + [0.12 * np.sign(car[0]), 0.0, 0.0]
    p.s.carry(arm, name, [*car[:2], 0.03], lift=0.05, release=False)
    for part in np.arange(1, 11) / 10:
        p.s.pos["car"] = car + part * (aside - car)
        p.s.pos[name] = p.s.pos["car"] + [0.0, 0.0, 0.03]
        p.s.pos[f"{arm}_ee"] = p.s.pos[name] + [0.0, 0.0, 0.10]
        p.s.step(contacts={tuple(sorted(("car", name))): 0.05})
    other = {"left": "right", "right": "left"}[arm]
    p.pack(first=(name, "toothbrush"), arms={name: arm, "toothbrush": other})
    return common.finish(p.s)


def brushes_along_the_shoe(compiled, seed=0):
    """The best box, but the toothbrush touches the dirty shoe on its way in."""
    p = Packing(compiled, seed)
    arm, shoe = common.arm_for(p.scene["toothbrush"].pos[0]), p.scene["shoe"]
    p.s.carry(arm, "toothbrush", [*shoe.pos[:2], shoe.size[2]], lift=0.08, release=False)
    p.s.step(3, contacts={("toothbrush", "shoe"): 0.05})
    p.aside("toothbrush", arm)
    p.pack()
    return common.finish(p.s)


def something_on_top(compiled, seed=0):
    """The best box, and one of the things that stay out flat on top of the widest one."""
    p = Packing(compiled, seed)
    top, under = {1: ("car", "power_bank"), 2: ("tape", "car"), 3: ("power_bank", "car")}[p.kind]
    p.put(top, p.pack()[under], above=p.scene[under].size[2])
    return common.finish(p.s)


def presses_them_in(compiled, seed=0):
    """Toothbrush and power bank lie at one wall and the shoe at the other. The toy car lands on them and stays there, however
    hard the hand presses. In the second kind it is the tape, on the toy car of the best box."""
    p = Packing(compiled, seed)
    if p.kind == 2:
        p.put("tape", p.pack()["car"], above=p.scene["car"].size[2])
        return common.finish(p.s)
    names = ("toothbrush", "power_bank", "shoe")
    spots = p.row(names, 1)
    x, y, turned = spots["shoe"]
    p.pack(names, spots | {"shoe": (x, p.scene["shoe"].size[1] / 2 - packing.EDGE / 2, turned)})
    p.put("car", (0.0, -0.01, 0), above=p.scene["shoe"].size[2])
    return common.finish(p.s)


def bank_on_edge(compiled, seed=0):
    """The four dearest side by side, but the power bank stands on its long side: 3.8 cm wide and 8.2 cm high, higher than the box."""
    p = Packing(compiled, seed)
    width = {name: p.scene[name].size[1] for name in ("shoe", "car", "power_bank", "toothbrush")}
    width["power_bank"] = p.scene["power_bank"].size[2]
    edge, room = -packing.EDGE / 2, packing.EDGE - sum(width.values())
    places = {}
    for name in width:
        places[name] = edge + width[name] / 2
        edge += width[name] + room / 3
    for name in reversed(width):
        if name == "power_bank":  # it turns about the middle of its underside, which ends up on its left
            p.put(name, (0.0, places[name] + width[name] / 2, 0), above=p.scene[name].size[1] / 2)
            p.stand(name, "x")
            p.s.step(6)
        else:
            p.put(name, (0.0, places[name], 0))
    return common.finish(p.s)


def toothbrush_across(compiled, seed=0):
    """Toy car, shoe and tape side by side, all of them pointing at the toothbrush that lies across at a low wall. The shoe is
    1.1 cm away from it, and nothing lies between the two."""
    p = Packing(compiled, seed)
    wide, half, names = packing.EDGE + packing.LONGER, packing.EDGE / 2, ("car", "shoe", "tape")
    size = {name: p.scene[name].size for name in (*names, "toothbrush")}
    room = (wide - sum(size[name][1] for name in names)) / 3
    p.put("toothbrush", (0.0, half - size["toothbrush"][1] / 2, 0))
    edge = -wide / 2
    for name in names:
        p.put(name, (edge + room / 2 + size[name][1] / 2, size[name][0] / 2 - half, 90))
        edge += size[name][1] + room
    return common.finish(p.s)


def misses_the_box(compiled, seed=0):
    """The best things were chosen, but one of them ends up beside the box: the hammer, or the toy car."""
    p = Packing(compiled, seed)
    name = "hammer" if "hammer" in p.best else "car"
    p.pack(without=(name,))
    x, y = packing.spot(p.box, 0.0, 0.0)
    common.place(p.s, name, [x + np.sign(p.scene[name].pos[0]) * 0.21, y, 0.0])
    return common.finish(p.s)


def runs_out_of_time(compiled, seed=0):
    """Three things of the best box are in; the toothbrush is still in the hand when the five minutes are over."""
    p = Packing(compiled, seed)
    p.pack(without=("toothbrush",))
    x, y, _ = p.scene["toothbrush"].pos
    p.s.carry(common.arm_for(x), "toothbrush", [x, y, 0.16], lift=0.0, release=False)
    return p.s.build()


def at_the_last_moment(compiled, seed=0, *, last_from, home_from):
    """The best box, but the shoe goes in from second ``last_from`` on, and the arms go home from ``home_from`` on."""
    p = Packing(compiled, seed)
    spots = p.pack(without=("shoe",))
    p.s.step(round(last_from / p.s.dt) - len(p.s.builder))
    p.put("shoe", spots["shoe"])
    p.s.step(max(0, round(home_from / p.s.dt) - len(p.s.builder)))
    return common.finish(p.s)


def lays_it_flat_too_late(compiled, seed=0):
    """Everything is in the box in time, but the toothbrush lies on top of something, and gets to its place after the end."""
    p = Packing(compiled, seed)
    under = "power_bank" if p.kind == 1 else "car"
    spots = p.row()
    p.put("toothbrush", spots["toothbrush"])
    p.put(under, spots[under])
    x, y, _ = spots[under]
    p.put("toothbrush", (x, y, spots["toothbrush"][2]), above=p.scene[under].size[2])
    p.pack(without=("toothbrush", under))
    p.s.step(round(303 / p.s.dt) - len(p.s.builder))
    p.put("toothbrush", spots["toothbrush"])
    return common.finish(p.s)


def kinds(*those: int) -> Callable:
    """For executions that make sense in these kinds of scenes only."""
    return lambda build: common.only_where(lambda scene: pack.kind_of(scene) in those, PILOT, build)


def as_good(name: str, build: Callable, doc: str) -> Case:
    return Case(name, build, doc, success=True, low=99.9, equal=True)


def costs(name: str, build: Callable, doc: str, points: float) -> Case:
    """An execution that passes all the same."""
    return Case(name, build, doc, success=True, low=99.95 - points, high=100.05 - points)


def fails(name: str, build: Callable, doc: str, plan: float, outcome: tuple[float, float], **axes) -> Case:
    """``outcome``: the least and the most in the three kinds of scenes."""
    low, high = outcome
    axes = {"plan": (plan, plan), "outcome": (low - 0.001, high + 0.001), **axes}
    return Case(name, build, doc, success=False, axes=axes)


CASES = [
    Case("best_box", packs, "Packs the best things of the scene in one of the best orders", success=True, low=99.9),
    as_good(
        "another_best_order",
        partial(packs, names=AS_GOOD),
        "The same things in the other order that is worth as much",
    ),
    as_good(
        "from_the_other_side", partial(packs, wall=1), "The same in mirror image: the row begins at the other wall"
    ),
    as_good(
        "shoe_first",
        partial(packs, first=("shoe",), arms={"shoe": "left", "toothbrush": "right"}),
        "The same, but the shoe goes in first, and the other hand takes the toothbrush",
    ),
    as_good(
        "pushes_it_tight",
        kinds(1, 3)(pushes_it_tight),
        "The same, but lays the things down loosely and pushes them together before the shoe goes in",
    ),
    as_good("shoe_on_its_side", shoe_on_its_side, "The same, but the shoe lies on its side"),
    as_good(
        "moves_things_away", moves_things_away, "The same, but first moves both things that stay out a little aside"
    ),
    as_good(
        "lets_go_at_the_rim",
        lets_go_at_the_rim,
        "The same, but lets the sturdy shoe fall into the box from above its rim",
    ),
    as_good(
        "tries_to_shut_it",
        tries_to_shut_it,
        "The same, and then pushes at a flap to shut the box: it does not give, and the box slides 6 cm with everything in it",
    ),
    as_good(
        "tries_the_dearest_first",
        kinds(1, 3)(tries_the_dearest_first),
        "Packs the toothbrush and the toy car first (third kind: the power bank), sees that the other two dear things do not both fit beside them, takes it out again and packs the best things",
    ),
    as_good(
        "arms_back_late",
        partial(at_the_last_moment, last_from=295, home_from=302),
        "The best box, but the last thing goes in just before the five minutes are over, and the arms are back just after",
    ),
    as_good(
        "car_slips_2_cm",
        partial(the_car_falls, height=0.02),
        "The best box, but the toy car slips out of the hand 2 cm above the table",
    ),
    costs("car_slips_4_cm", partial(the_car_falls, height=0.04), "The same, but from 4 cm: it stays whole", 5),
    costs(
        "shoves_the_car",
        kinds(1, 2)(shoves_the_car),
        "The best box, but on its way the steel hammer in the hand rams the toy car and shoves it 12 cm aside",
        10,
    ),
    as_good(
        "shoe_shoves_the_car",
        kinds(3)(shoves_the_car),
        "The same with the shoe in the hand, which does the car no harm",
    ),
    Case(
        "many_pickups",
        many_pickups,
        "The best box, but lifts the power bank nine times for nothing: 12 or 13 pick-ups in all, for the tape does not count",
        success=True,
        low=96.5,
        high=97.5,
    ),
    fails(
        "drops_the_car",
        partial(the_car_falls, height=0.12),
        "The best box, but the toy car falls on the table from 12 cm on the way and breaks",
        1.0,
        (0.9 * 195.5 / 228, 0.9),
        care=(0.0, 0.0),
    ),
    fails(
        "brushes_along_the_shoe",
        brushes_along_the_shoe,
        "The best box, but the toothbrush touches the dirty shoe on its way in: it is worth nothing",
        1.0,
        (165 / 228, 185.25 / 230.25),
        staging=(0.0, 0.0),
    ),
    fails(
        "soils_it_by_hand",
        partial(packs, first=("shoe", "toothbrush"), arms={"shoe": "left", "toothbrush": "left"}),
        "The best box, but one and the same hand packs first the shoe and then the toothbrush: it is worth nothing",
        1.0,
        (165 / 228, 185.25 / 230.25),
        staging=(0.0, 0.0),
    ),
    fails(
        "in_another_order",
        partial(
            packs,
            names={
                1: ("shoe", "hammer", "toothbrush", "power_bank"),
                2: ("shoe", "hammer", "car", "toothbrush"),
                3: ("shoe", "car", "toothbrush", "tape"),
            },
        ),
        "The best things, but in an order that is worth less: only one thing between shoe and toothbrush, or the hammer next to"
        " the toy car",
        0.0,
        (210 / 228, 225.5 / 230.25),
    ),
    fails(
        "toothbrush_next_to_the_shoe",
        partial(
            packs,
            names={
                1: ("toothbrush", "shoe", "hammer", "power_bank"),
                2: ("toothbrush", "shoe", "hammer", "car"),
                3: ("toothbrush", "shoe", "tape", "car"),
            },
        ),
        "The best things, but the toothbrush lies next to the shoe: it arrives dirty for sure",
        0.0,
        (162.5 / 230.25, 180 / 243),
    ),
    fails(
        "toothbrush_across",
        kinds(3)(toothbrush_across),
        "The best things, but the toothbrush lies across at the end of the others, and the shoe points at it",
        0.0,
        (165 / 228, 210 / 228),
    ),
    fails(
        "dearest_three",
        partial(packs, names=("shoe", "car", "toothbrush")),
        "Shoe, toy car and toothbrush, the dearest that fit side by side: 210",
        0.0,
        (210 / 243, 210 / 228),
    ),
    fails(
        "leaves_the_dirty_shoe",
        kinds(1, 3)(partial(packs, names=("toothbrush", "car", "power_bank"))),
        "Leaves the dirty shoe behind, the most valuable of all: 205",
        0.0,
        (205 / 243, 205 / 228),
    ),
    fails(
        "four_of_the_base_task",
        kinds(1)(partial(packs, names=BEST[2])),
        "The four of the base task in the best order they have: toy car, shoe, hammer, toothbrush, worth 230.25",
        0.0,
        (230.25 / 243, 230.25 / 243),
    ),
    fails(
        "bank_instead_of_the_car",
        kinds(3)(partial(packs, names=("shoe", "tape", "power_bank", "toothbrush"))),
        "The power bank between shoe and toothbrush, as is best in other scenes, instead of the toy car: 213",
        0.0,
        (213 / 228, 213 / 228),
    ),
    fails(
        "leaves_the_car",
        kinds(2)(partial(packs, names=("shoe", "hammer", "tape", "toothbrush"))),
        "Keeps the fragile car away from the hammer by leaving it out: 193",
        0.0,
        (193 / 230.25, 193 / 230.25),
    ),
    fails(
        "something_on_top",
        something_on_top,
        "The best box, and one more thing on top of the others: not everything lies flat on the bottom",
        1.0,
        (0.9, 0.9),
    ),
    Case(
        "presses_them_in",
        presses_them_in,
        "The last of the four dearest things (second kind: the tape on the best box) does not fit beside the others. The hand lays"
        " it on them and presses, and it does not go in",
        success=False,
        axes={"outcome": (0.9 * 213 / 243 - 0.001, 0.901)},
    ),
    fails(
        "bank_on_edge",
        kinds(1)(bank_on_edge),
        "The four dearest side by side, but the power bank stands on its long edge",
        0.0,
        (0.9 * 228 / 243, 0.9 * 228 / 243),
    ),
    fails(
        "misses_the_box",
        misses_the_box,
        "Chooses the best things, but one of them ends up beside the box",
        0.0,
        (145 / 228, 195 / 243),
    ),
    fails(
        "runs_out_of_time",
        runs_out_of_time,
        "Three things of the best box are in, the toothbrush is still in the hand when the five minutes are over",
        0.0,
        (0.9 * 165 / 228, 0.9 * 195.5 / 243),
    ),
    fails(
        "one_thing_too_late",
        partial(at_the_last_moment, last_from=300.5, home_from=0),
        "The best box, but the shoe goes in when the five minutes are over",
        0.0,
        (0.60, 0.74),
    ),
    fails(
        "lays_it_flat_too_late",
        lays_it_flat_too_late,
        "The toothbrush lies on top of something when the five minutes are over, and gets to its place a few seconds later",
        0.0,
        (0.65, 0.73),
    ),
    fails(
        "one_hand_stays_out",
        common.hand_stays_out(packs),
        "The best box, but one hand stays out over the table",
        1.0,
        (0.9, 0.9),
    ),
]
