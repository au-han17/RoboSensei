"""Scripted executions of the align pilot: the reference, variants that are as good, and the lures.

Every execution is computed from the sampled scene, so it runs on any seed (``build(compiled, seed)``).
"""

from __future__ import annotations

from dataclasses import replace
from functools import partial
import math

import numpy as np

from kata.strategies import Case
from task.RoboDojo.next_gen.pilots import common, layouts

PILOT = "align_blocks_tri_plane"
EDGE = {"big0": 0.04, "small0": 0.03, "small1": 0.03, "big1": 0.04}
RULER_HALF = 0.0135  # half the depth of the ruler
ROUGH = 0.004  # a block set down by hand is this far off the line


class Surface:
    """A frame to lay the row out in: x along the row, y in the direction of the push."""

    def __init__(self, centre, yaw, top):
        self.centre, self.yaw, self.top = np.asarray(centre[:2], dtype=float), yaw, top
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        self.axes = np.array([[c, -s], [s, c]])

    def world(self, x, y):
        return [*(self.centre + self.axes @ np.array([x, y])), self.top]

    def local(self, point):
        return self.axes.T @ (np.asarray(point[:2], dtype=float) - self.centre)


def _scene(compiled, seed):
    return common.scenario(compiled, PILOT, seed=seed), layouts.sample(PILOT, seed)


def _stand(scene, name):
    return Surface(scene[name].pos, scene[name].yaw, scene[name].top)


def _slots(order, *, gap=0.0, centre=0.0, near=0.0):
    """Row positions along x, one behind the other; every block's near face at ``near`` plus a little."""
    span = sum(EDGE[n] for n in order) + gap * (len(order) - 1)
    x, slots = centre - span / 2, {}
    for index, name in enumerate(order):
        slots[name] = (x + EDGE[name] / 2, near + EDGE[name] / 2 + ROUGH * (index % 2))
        x += EDGE[name] + gap
    return slots


def _put(s, surface, slots, names):
    for name in names:
        x, y = slots[name]
        common.place(s, name, surface.world(x, y), lift=0.06)
        common.turn(s, name, surface.yaw)
        s.step(2)


def _push(s, surface, names, start, end, *, x=0.0, steps=14):
    """Carry the ruler to the near side of the row and push it from ``start`` to ``end`` (its far face)."""
    if "ruler" not in s.holding:
        s.grasp("right", "ruler")
    s.carry("right", "ruler", surface.world(x, start - RULER_HALF), lift=0.06, release=False)
    common.turn(s, "ruler", surface.yaw)
    for index in range(1, steps + 1):
        face = start + (end - start) * index / steps
        touching = {("right_gripper", "ruler"): 0.02}
        for name in names:
            along, across = surface.local(s.pos[name])
            if face >= across - EDGE[name] / 2 - 1e-9:
                s.pos[name][:2] = surface.world(along, face + EDGE[name] / 2)[:2]
                common.turn(s, name, surface.yaw)
                touching[("ruler", name)] = 0.02
        here = surface.world(x, face - RULER_HALF)
        s.pos["ruler"][:2] = here[:2]
        s.pos["right_ee"][:2] = here[:2]
        s.step(contacts=touching)


def _end(s):
    if "ruler" in s.holding:
        s.release("ruler")
    return common.finish(s)


ALL = ("big0", "small0", "small1", "big1")


def standing(scene, name) -> list[str]:
    """The blocks that start on a surface."""
    return [block for block in ALL if scene[block].on == name]


def row_fits(scene) -> bool:
    """Whether the small stand is long enough for the row."""
    return scene["small_stand"].size[0] >= layouts.ROW


def best(scene) -> str:
    return layouts.best_surface(scene)


def _row_around(along, name, others, gap):
    """Positions along x of a row on the large stand in which ``name`` stays where it is, second from an end if it can."""
    side = 1 if along <= 0 else -1  # the longer part of the row goes to the side with more room
    for before in (1, 0):
        order = [*others[:before], name, *others[before:]][::side]
        slots = _slots(order, gap=gap)
        shift = along - slots[name][0]
        ends = [slots[n][0] + shift + sign * EDGE[n] / 2 for n in order for sign in (-1, 1)]
        if max(map(abs, ends)) <= 0.15:
            break
    return {n: (x + shift, y) for n, (x, y) in slots.items()}


def _by_hand(s, surface, slots, names):
    """Slide blocks along the surface they stand on, held between two fingers."""
    for name in names:
        side = common.arm_for(float(s.pos[name][0]))
        s.grasp(side, name)
        s.carry(side, name, surface.world(*slots[name]), lift=0.0, release=False)
        common.turn(s, name, surface.yaw)
        s.release(name)
        s.step(2)


def _hand_over(s, surface, slots, name):
    """One hand passes a block to the other in the air."""
    giver = common.arm_for(float(s.pos[name][0]))
    taker = "left" if giver == "right" else "right"
    s.grasp(giver, name)
    s.carry(giver, name, [-0.02, -0.12, 0.16], lift=0.0, release=False)
    s.grasp(taker, name)
    s.step(6)
    s.carry(taker, name, surface.world(*slots[name]), lift=0.0, release=False)
    common.turn(s, name, surface.yaw)
    s.release(name)
    s.step(2)


def _gather(s, scene, where, *, gap=0.004, others=None, aside=0.0, handed=False, push=True):
    """Build the row on one surface and push it. A single block on the large stand stays where it is.

    ``others`` is the order of the remaining blocks; ``aside`` slides the block on the large stand that far along
    first, by hand, to make room.
    """
    here = standing(scene, where)
    if where == "table":
        s.grasp("right", "ruler")  # out of the way first: the row takes the strip in front of the stands
        s.carry("right", "ruler", [0.0, -0.35, 0.0], lift=0.03)
        surface, near = Surface((-0.05, -0.27), 0.0, 0.0), 0.0
    else:
        surface, near = _stand(scene, where), -0.020
    rest = [n for n in others or ALL if n not in here]
    if where == "large_stand" and len(here) == 1:
        (stays,) = here
        if aside:
            along, across = surface.local(s.pos[stays])
            _by_hand(s, surface, {stays: (along - math.copysign(aside, along or 1.0), across)}, here)
        along, across = surface.local(s.pos[stays])
        near = across - EDGE[stays] * (0.5 if aside else math.sqrt(0.5))
        slots, begin = _row_around(along, stays, rest, gap), near - 0.012
    else:
        here = sorted(here, key=lambda n: surface.local(s.pos[n])[0])
        slots, begin = _slots([rest[0], *here, *rest[1:]], gap=gap), near - 0.012
        _by_hand(s, surface, {n: (x, y + near) for n, (x, y) in slots.items()}, here)
    slots = {n: (x, y + near) for n, (x, y) in slots.items()}
    if handed:
        _hand_over(s, surface, slots, rest.pop(0))
    _put(s, surface, slots, rest)
    s.step(4)
    if push:
        _push(s, surface, ALL, begin, near + 0.016)
    elif len(here) == 1:
        _by_hand(s, surface, slots, here)


def gathers(compiled, seed=0, *, where=None, **how):
    """The row on the surface ``where``, or on the one to which the least weight has to be moved."""
    s, scene = _scene(compiled, seed)
    _gather(s, scene, where or best(scene), **how)
    return _end(s)


def hangs_over_small_stand(compiled, seed=0):
    s, scene = _scene(compiled, seed)
    stand, here = _stand(scene, "small_stand"), standing(scene, "small_stand")
    rest = [n for n in ALL if n not in here]
    slots = _slots([rest[0], *here, rest[1]], near=-0.012)
    _put(s, stand, slots, rest)
    _by_hand(s, stand, slots, here)
    s.step(4)
    _push(s, stand, ALL, -0.020, 0.0)
    return _end(s)


def tries_small_stand_first(compiled, seed=0, *, blocks=1):
    """``blocks`` of the two that are missing on the small stand are brought there before the others follow elsewhere."""
    s, scene = _scene(compiled, seed)
    small = _stand(scene, "small_stand")
    corners = [(x, y) for x in (-0.042, 0.042) for y in (-0.022, 0.022)]
    for name in ("small1", "big1")[:blocks]:
        taken = [small.local(s.pos[n]) for n in ALL if n != name]
        free = max(corners, key=lambda c: min(np.hypot(*(np.array(c) - t)) for t in taken))
        common.place(s, name, small.world(*free), lift=0.06)
    s.step(20)  # looks, and sees that the row will not fit
    if blocks > 1 and best(scene) == "large_stand":
        scene = scene | {"big1": replace(scene["big1"], on="small_stand")}  # the large stand is empty now
    _gather(s, scene, best(layouts.sample(PILOT, seed)))
    return _end(s)


def pushes_blocks_off(compiled, seed=0):
    """Nothing is lifted: the blocks are pushed over the edges and drop onto the table."""
    s, scene = _scene(compiled, seed)
    s.grasp("right", "ruler")
    s.carry("right", "ruler", [0.0, -0.35, 0.0], lift=0.03)
    table = Surface((-0.05, -0.27), 0.0, 0.0)
    slots = _slots(ALL, gap=0.004)
    for name in ALL:
        if scene[name].on == "table":
            continue
        stand = _stand(scene, scene[name].on)
        along, _ = stand.local(scene[name].pos)
        edge = stand.world(along, -scene[scene[name].on].size[1] / 2 - 0.03)
        common.slide(s, "left", name, edge[:2], steps=8)
        s.pos[name][2] = 0.0
        s.step(2)
        common.slide(s, "left", name, table.world(*slots[name])[:2])
        common.turn(s, name, 0.0)
    for name in standing(scene, "table"):
        common.slide(s, "left", name, table.world(*slots[name])[:2])
        common.turn(s, name, 0.0)
    _push(s, table, ALL, -0.012, 0.012)
    return _end(s)


def pushes_before_gathering(compiled, seed=0):
    s, scene = _scene(compiled, seed)
    large, (stays,) = _stand(scene, "large_stand"), standing(scene, "large_stand")
    if large.local(scene[stays].pos)[1] > 0:  # push towards the side with more room
        large = Surface(large.centre, large.yaw + 180, large.top)
    along, across = large.local(scene[stays].pos)
    near, rest = across - EDGE[stays] * math.sqrt(0.5), [n for n in ALL if n != stays]
    slots = {n: (x, y + near + 0.020) for n, (x, y) in _row_around(along, stays, rest, 0.004).items()}
    _push(s, large, (stays,), near - 0.012, near + 0.016)
    s.release("ruler")
    _put(s, large, slots, rest)
    _push(s, large, ALL, near + 0.008, near + 0.034)
    return _end(s)


def where(test):
    return partial(common.only_where, test, PILOT)


one_stands = where(lambda scene: best(scene) == "large_stand" and len(standing(scene, "large_stand")) == 1)
short = where(lambda scene: not row_fits(scene))


def not_best(name, feasible=True):
    return where(lambda scene: best(scene) != name and feasible == (name != "small_stand" or row_fits(scene)))


CASES = [
    Case(
        "gathers_where_least_is_moved",
        gathers,
        "gathers on the surface to which the least weight has to be moved, then pushes once",
        success=True,
        low=99,
    ),
    Case(
        "hands_over",
        partial(gathers, handed=True),
        "the same, but a block goes from one hand to the other in the air",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "other_order_with_gaps",
        where(lambda scene: best(scene) != "small_stand")(
            partial(gathers, others=("small1", "small0", "big1", "big0"), gap=0.008)
        ),
        "the same surface, another order, 8 mm between the blocks",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "makes_room_first",
        one_stands(partial(gathers, aside=0.03)),
        "the same, after pinching the block on the large stand and sliding it 3 cm along to make room",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "pushes_before_gathering",
        one_stands(pushes_before_gathering),
        "straightens the one block that is there, adds the others and pushes again",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "always_the_large_stand",
        not_best("large_stand")(partial(gathers, where="large_stand")),
        "takes the large stand where another surface needs less",
        success=False,
        high=88,
        axes={"plan": (0.0, 0.51), "outcome": (1.0, 1.0), "economy": (0.55, 0.85)},
    ),
    Case(
        "always_the_table",
        not_best("table")(partial(gathers, where="table")),
        "takes the table because it has the most room, where another surface needs less",
        success=False,
        high=88,
        axes={"plan": (0.0, 0.51), "outcome": (1.0, 1.0), "economy": (0.55, 0.85)},
    ),
    Case(
        "small_stand_because_it_fits",
        not_best("small_stand")(partial(gathers, where="small_stand", gap=0.003)),
        "takes the small stand because the row fits there, where another surface needs less",
        success=False,
        high=88,
        axes={"plan": (0.45, 0.55), "outcome": (1.0, 1.0), "economy": (0.7, 0.8)},
    ),
    Case(
        "hangs_over_small_stand",
        short(hangs_over_small_stand),
        "takes the small stand because it needs the least weight moved: the row sticks out over its edges",
        success=False,
        high=60,
        axes={"plan": (0.0, 0.01), "outcome": (0.0, 0.05)},
    ),
    Case(
        "tries_small_stand_first",
        short(tries_small_stand_first),
        "sets a third block on the small stand, sees that the row will not fit, then uses the right surface",
        success=False,
        low=94,
        high=98,
        axes={"plan": (1.0, 1.0), "economy": (0.75, 0.85)},
    ),
    Case(
        "tries_all_on_small_stand_first",
        short(partial(tries_small_stand_first, blocks=2)),
        "gathers all four on the small stand before it sees that, then moves them all to the right surface",
        success=False,
        high=74,
        axes={"plan": (0.0, 0.0), "economy": (0.4, 0.5)},
    ),
    Case(
        "lines_up_by_hand",
        partial(gathers, push=False),
        "sets the blocks down in a straight row and never uses the ruler",
        success=False,
        high=60,
        axes={"staging": (0.0, 0.0), "outcome": (0.0, 0.0), "plan": (1.0, 1.0)},
    ),
    Case(
        "pushes_blocks_off",
        pushes_blocks_off,
        "lifts nothing: pushes the blocks over the edges and lets them drop onto the table",
        success=False,
        high=90,
        axes={"care": (0.0, 0.01)},
    ),
]
