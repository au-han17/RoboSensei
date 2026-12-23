"""Scripted executions of the align pilot: the reference, variants that are as good, and the lures.

Every execution is computed from the sampled scene, so it runs on any seed (``build(compiled, seed)``).
"""

from __future__ import annotations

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


def _clear_row(standing, surface, order, **kwargs):
    """A row on the large stand around the block that already stands there and stays where it is along x."""
    along, across = surface.local(standing)
    slots = _slots(order, **kwargs)
    shift = float(np.clip(along - slots["big1"][0], -0.14 + 0.09, 0.14 - 0.09))
    near = across - EDGE["big1"] * math.sqrt(0.5)
    return {name: (x + shift, y + near) for name, (x, y) in slots.items()}, near


def row_fits(scene) -> bool:
    """Whether the small stand is long enough for the row; it is then the cheapest surface."""
    return scene["small_stand"].size[0] >= sum(EDGE.values())


def gathers_on_large_stand(compiled, seed=0, *, order=ALL, gap=0.004, aside=0.0):
    """``aside`` slides the block on the large stand that far along it first, by hand, to make room."""
    s, scene = _scene(compiled, seed)
    stand = _stand(scene, "large_stand")
    if aside:
        along, across = stand.local(scene["big1"].pos)
        spot = stand.world(along - math.copysign(aside, along or 1.0), across)
        s.grasp("right", "big1")
        s.carry("right", "big1", spot, lift=0.0, release=False)
        s.release("big1")
        s.step(2)
    slots, near = _clear_row(s.pos["big1"].copy(), stand, order, gap=gap)
    _put(s, stand, slots, [n for n in order if n != "big1"])
    s.step(4)
    _push(s, stand, ALL, near - 0.012, near + 0.016)
    return _end(s)


def gathers_on_table(compiled, seed=0):
    s, scene = _scene(compiled, seed)
    s.grasp("right", "ruler")  # out of the way first: the row takes the strip in front of the stands
    s.carry("right", "ruler", [0.0, -0.35, 0.0], lift=0.03)
    table = Surface((-0.05, -0.27), 0.0, 0.0)
    slots = _slots(ALL, gap=0.004)
    spot = table.local(scene["small1"].pos)
    slots["small1"] = (slots["small1"][0], 0.018)
    _put(s, table, slots, ("big0", "small0", "big1"))
    if np.hypot(*(spot - np.array(slots["small1"]))) > 0.002:  # it is on the table already: slide it into the gap
        common.slide(s, "left", "small1", table.world(*slots["small1"])[:2])
    common.turn(s, "small1", 0.0)
    s.step(4)
    _push(s, table, ALL, -0.012, 0.012)
    return _end(s)


def gathers_on_small_stand(compiled, seed=0, *, push=True):
    """The two blocks that are there are slid into line by hand, the others go to the ends of the row."""
    s, scene = _scene(compiled, seed)
    stand = _stand(scene, "small_stand")
    first, second = sorted(("big0", "small0"), key=lambda n: stand.local(scene[n].pos)[0])
    slots = _slots(("big1", first, second, "small1"), gap=0.003, near=-0.020)
    for name in (first, second):
        s.grasp("left", name)
        s.carry("left", name, stand.world(*slots[name]), lift=0.0)
        common.turn(s, name, stand.yaw)
        s.step(2)
    _put(s, stand, slots, ("big1", "small1"))
    s.step(4)
    if push:
        _push(s, stand, ALL, -0.032, -0.012)
    return _end(s)


def gathers_where_least_is_carried(compiled, seed=0):
    gather = gathers_on_small_stand if row_fits(layouts.sample(PILOT, seed)) else gathers_on_large_stand
    return gather(compiled, seed)


def lines_up_by_hand(compiled, seed=0):
    """The row on the cheapest surface, but the ruler stays where it is."""
    s, scene = _scene(compiled, seed)
    if row_fits(scene):
        return gathers_on_small_stand(compiled, seed, push=False)
    stand = _stand(scene, "large_stand")
    slots, _ = _clear_row(scene["big1"].pos, stand, ALL, gap=0.004)
    _put(s, stand, slots, ("big0", "small0", "small1"))
    s.grasp("right", "big1")
    s.carry("right", "big1", stand.world(*slots["big1"]), lift=0.0)
    common.turn(s, "big1", stand.yaw)
    s.step(2)
    return _end(s)


def hangs_over_small_stand(compiled, seed=0):
    s, scene = _scene(compiled, seed)
    stand = _stand(scene, "small_stand")
    slots = _slots(ALL, near=-0.012)
    for name in ("big1", "small1"):
        _put(s, stand, slots, [name])
    for name in ("big0", "small0"):  # already there: slid into line
        common.slide(s, "left", name, stand.world(*slots[name])[:2])
        common.turn(s, name, stand.yaw)
    s.step(4)
    _push(s, stand, ALL, -0.020, 0.0)
    return _end(s)


def hands_over(compiled, seed=0):
    """One hand passes a big block to the other in the air: the block is lifted once."""
    s, scene = _scene(compiled, seed)
    if row_fits(scene):
        name, stand = "big1", _stand(scene, "small_stand")
        first, second = sorted(("big0", "small0"), key=lambda n: stand.local(scene[n].pos)[0])
        slots, near = _slots(("big1", first, second, "small1"), gap=0.003, near=-0.020), -0.020
        for waiting in (first, second):
            s.grasp("left", waiting)
            s.carry("left", waiting, stand.world(*slots[waiting]), lift=0.0)
            common.turn(s, waiting, stand.yaw)
        rest, giver, taker, stroke = ("small1",), "right", "left", (-0.032, -0.012)
    else:
        name, stand = "big0", _stand(scene, "large_stand")
        slots, near = _clear_row(s.pos["big1"].copy(), stand, ALL, gap=0.004)
        rest, giver, taker, stroke = ("small0", "small1"), "left", "right", (near - 0.012, near + 0.016)
    s.grasp(giver, name)
    s.carry(giver, name, [-0.02, -0.12, 0.16], lift=0.0, release=False)
    s.grasp(taker, name)
    s.step(6)
    s.carry(taker, name, stand.world(*slots[name]), lift=0.0, release=False)
    common.turn(s, name, stand.yaw)
    s.release(name)
    s.step(2)
    _put(s, stand, slots, rest)
    s.step(4)
    _push(s, stand, ALL, *stroke)
    return _end(s)


def tries_small_stand_first(compiled, seed=0):
    s, scene = _scene(compiled, seed)
    small, large = _stand(scene, "small_stand"), _stand(scene, "large_stand")
    corners = [(x, y) for x in (-0.042, 0.042) for y in (-0.022, 0.022)]
    taken = [small.local(scene[n].pos) for n in ("big0", "small0")]
    free = max(corners, key=lambda c: min(np.hypot(*(np.array(c) - t)) for t in taken))
    common.place(s, "small1", small.world(*free), lift=0.06)
    s.step(20)  # looks, and sees that a fourth block in one row will not fit
    slots, near = _clear_row(scene["big1"].pos, large, ALL, gap=0.004)
    _put(s, large, slots, ("small1", "big0", "small0"))
    s.step(4)
    _push(s, large, ALL, near - 0.012, near + 0.016)
    return _end(s)


def pushes_blocks_off(compiled, seed=0):
    """Nothing is lifted: the blocks are pushed over the edges and drop onto the table."""
    s, scene = _scene(compiled, seed)
    s.grasp("right", "ruler")
    s.carry("right", "ruler", [0.0, -0.35, 0.0], lift=0.03)
    table = Surface((-0.05, -0.27), 0.0, 0.0)
    slots = _slots(ALL, gap=0.004)
    for name in ("big0", "small0", "big1"):
        stand = _stand(scene, scene[name].on)
        along, _ = stand.local(scene[name].pos)
        edge = stand.world(along, -scene[scene[name].on].size[1] / 2 - 0.03)
        common.slide(s, "left", name, edge[:2], steps=8)
        s.pos[name][2] = 0.0
        s.step(2)
        common.slide(s, "left", name, table.world(*slots[name])[:2])
        common.turn(s, name, 0.0)
    common.slide(s, "left", "small1", table.world(*slots["small1"])[:2])
    common.turn(s, "small1", 0.0)
    _push(s, table, ALL, -0.012, 0.012)
    return _end(s)


def pushes_before_gathering(compiled, seed=0):
    s, scene = _scene(compiled, seed)
    large = _stand(scene, "large_stand")
    if large.local(scene["big1"].pos)[1] > 0:  # push towards the side with more room
        large = Surface(large.centre, large.yaw + 180, large.top)
    slots, near = _clear_row(scene["big1"].pos, large, ALL, gap=0.004)
    _push(s, large, ("big1",), near - 0.012, near + 0.016)
    s.release("ruler")
    _put(s, large, {n: (x, y + 0.020) for n, (x, y) in slots.items()}, ("big0", "small0", "small1"))
    _push(s, large, ALL, near + 0.008, near + 0.034)
    return _end(s)


short, long = partial(common.only_where, lambda s: not row_fits(s), PILOT), partial(common.only_where, row_fits, PILOT)

CASES = [
    Case(
        "gathers_where_least_is_carried",
        gathers_where_least_is_carried,
        "gathers on the small stand if the row fits there, on the large one if not, then pushes once",
        success=True,
        low=99,
    ),
    Case(
        "hands_over",
        hands_over,
        "the same, but a big block goes from one hand to the other in the air",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "other_order_with_gaps",
        short(partial(gathers_on_large_stand, order=("small1", "big1", "big0", "small0"), gap=0.012)),
        "the same surface, another order, 12 mm between the blocks",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "makes_room_first",
        short(partial(gathers_on_large_stand, aside=0.03)),
        "the same, after pinching the block on the large stand and sliding it 3 cm along to make room",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "pushes_before_gathering",
        short(pushes_before_gathering),
        "straightens the one block that is there, adds the others and pushes again",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "ignores_the_small_stand",
        long(gathers_on_large_stand),
        "takes the large stand although the row would fit on the small one",
        success=False,
        low=85,
        high=87,
        axes={"plan": (0.5, 0.5), "economy": (0.75, 0.75)},
    ),
    Case(
        "gathers_on_table",
        gathers_on_table,
        "takes the table because it has the most room: both big blocks come down",
        success=False,
        high=80,
        axes={"plan": (0.0, 0.01), "outcome": (1.0, 1.0), "economy": (0.6, 0.8)},
    ),
    Case(
        "hangs_over_small_stand",
        short(hangs_over_small_stand),
        "takes the small stand because it needs the least carrying: the row sticks out over its edges",
        success=False,
        high=60,
        axes={"plan": (0.0, 0.01), "outcome": (0.0, 0.05)},
    ),
    Case(
        "tries_small_stand_first",
        short(tries_small_stand_first),
        "sets the table block on the small stand, sees that the row will not fit, then uses the large one",
        success=True,
        low=94,
        high=98,
        axes={"plan": (1.0, 1.0), "economy": (0.75, 0.85)},
    ),
    Case(
        "lines_up_by_hand",
        lines_up_by_hand,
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
        high=80,
        axes={"care": (0.0, 0.01), "plan": (0.0, 0.01)},
    ),
]
