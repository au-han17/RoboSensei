"""Where the box and the things for it start in pack, how large they are in each kind of scene, and what can be packed."""

from __future__ import annotations

from collections.abc import Callable
from functools import lru_cache
from itertools import combinations, permutations
import math

import numpy as np

from task.RoboDojo.next_gen.pilots.layouts import (
    FRAMES,
    Item,
    clear,
    draw,
    either_way,
    in_sight,
    lying,
    need,
    rest_scale,
    turn,
)

# The box of the base task, with its flaps in front and behind and low walls on its left and right, 7.8 cm deep for a shoe that
# is 7.6 cm high. Not deeper: the housing of the gripper is 17 cm wide and sits 7.4 cm above the fingertips, so next to a wall it
# has to stay above it. That is why the longer side of the floor runs between the low walls: along it things lie side by side,
# and a hand that lays one down at the end of such a row would run into a flap.
BOX_SCALE = (1.378, 1.1075, 0.82)
BOX_FLOOR = (0.206, 0.226)  # inner floor from flap to flap, and across
BOX_FLOOR_AT = (-0.0056, 0.0)  # its centre in the frame of the box's outline (the flaps are not alike)
BOX_BASE = 0.0028  # thickness of the bottom
BOX_RIM = 0.0804  # height of the two walls without a flap, above the table
GOODS = {  # name: (asset, mass in kg)
    "shoe": ("Rigid/shoe/6", 0.32),
    "toothbrush": ("Rigid/electric_toothbrush/0", 0.10),
    "car": ("Rigid/car/8", 0.45),
    "hammer": ("Rigid/hammer/2", 0.35),
    "power_bank": ("Rigid/power_bank/2", 0.22),
    "tape": ("Rigid/correction_tape/0", 0.12),
}
# Length, width and height of each thing as it lies, in each of the three kinds of scenes (cm). No length is within 1.5 cm of an
# edge of the box, so a glance tells what is too long. What goes in is at most 8.2 cm wide where the fingers hold it, for they open
# 8.8 cm. The handle of the hammer and the small tape are 1.2 cm high or more, because up to 1 cm counts as flat, and what lies on
# them has to show. The shoe is no higher, or it would stand out of the box, and hardly lower than wide, or it would take less room
# on its side.
_SAME = {"shoe": (19.0, 8.1, 7.65), "toothbrush": (18.5, 2.45, 2.5)}
KINDS = {
    1: _SAME
    | {
        "car": (18.8, 8.6, 5.0),
        "hammer": (14.0, 5.4, 3.0),
        "power_bank": (17.0, 8.2, 3.8),
        "tape": (15.5, 7.9, 4.2),
    },
    2: _SAME
    | {
        "car": (18.8, 7.4, 5.0),
        "hammer": (15.5, 5.6, 3.3),
        "power_bank": (24.6, 8.0, 2.6),  # 2 cm longer than the box, and too long for it from corner to corner
        "tape": (18.5, 7.9, 4.5),
    },
    3: _SAME
    | {
        "car": (18.8, 8.6, 5.0),
        "hammer": (28.0, 11.5, 3.7),  # 5.4 cm longer than the box
        "power_bank": (17.0, 8.2, 3.8),
        "tape": (6.6, 2.3, 1.25),
    },
}
THICK_AS_WIDE = {"toothbrush": 0.0250}  # it does not matter on which of its four long sides it lies (m)
VALUES = {"shoe": 100, "toothbrush": 90, "car": 65, "hammer": 30, "power_bank": 50, "tape": 0}  # as instructed
# What a thing loses on the road, on average, beside another one that harms it: by how many of the things in ``among`` lie
# between the two, 0, 1, 2 or more. The shoe soils the toothbrush always, in half of the cases or in 30 percent of them. The
# hammer halves the value of the toy car, or, behind the shoe, does so in 30 percent of the cases.
HARMS = (
    {"loser": "toothbrush", "by": "shoe", "among": tuple(GOODS), "lost": (1.0, 0.5, 0.3)},
    {"loser": "car", "by": "hammer", "among": ("shoe",), "lost": (0.5, 0.15)},
)
# What an asset is made of at its own size, roughly: boxes [x0, x1, y0, y1, z0, z1] around the middle of its underside (m), or
# rods, which are round about their long side.
PARTS = {
    "shoe": [{"box": [-0.0875, 0.0875, -0.035, 0.035, 0.0, 0.074]}],
    "toothbrush": [  # neck and handle
        {"rod": [-0.084, -0.02769, -0.00438, 0.00438, 0.00308, 0.02054]},
        {"rod": [-0.02769, 0.084, -0.01008, 0.01008, 0.0, 0.02054]},
    ],
    "car": [{"box": [-0.08685, 0.08685, -0.03874, 0.03874, 0.0, 0.04718]}],
    "hammer": [  # handle and head
        {"box": [-0.08019, 0.05343, -0.01048, 0.0081, 0.0, 0.01333]},
        {"box": [0.05343, 0.08019, -0.03295, 0.03295, 0.0, 0.02124]},
    ],
    "power_bank": [{"box": [-0.075, 0.075, -0.03424, 0.03424, 0.0, 0.02857]}],
    "tape": [{"box": [-0.072, 0.072, -0.0302, 0.0302, 0.0, 0.0242]}],
}
# The same seen from above only, and closer, for the pairs that harm each other: how near they come to each other counts.
OUTLINES = {
    "shoe": [
        {"box": [-0.0875, -0.0802, -0.021, 0.0117, 0.0, 0.0301]},
        {"box": [-0.0802, -0.0729, -0.0265, 0.0176, 0.0, 0.0322]},
        {"box": [-0.0729, -0.0583, -0.0323, 0.0268, 0.0, 0.0378]},
        {"box": [-0.0583, -0.0365, -0.035, 0.0344, 0.0, 0.048]},
        {"box": [-0.0365, -0.0146, -0.035, 0.035, 0.0, 0.0584]},
        {"box": [-0.0146, 0.0, -0.0311, 0.0344, 0.0, 0.0645]},
        {"box": [0.0, 0.0292, -0.0298, 0.0313, 0.0, 0.074]},
        {"box": [0.0292, 0.0656, -0.0314, 0.0311, 0.0, 0.0656]},
        {"box": [0.0656, 0.0729, -0.0282, 0.0278, 0.0, 0.0661]},
        {"box": [0.0729, 0.0802, -0.0246, 0.0243, 0.0, 0.0587]},
        {"box": [0.0802, 0.0875, -0.0186, 0.0184, 0.0, 0.0321]},
    ],
    "toothbrush": PARTS["toothbrush"],
    "car": [
        {"box": [-0.08685, -0.07234, -0.03291, 0.03272, 0.0, 0.02456]},
        {"box": [-0.07234, 0.0796, -0.03874, 0.03874, 0.0, 0.04718]},
        {"box": [0.0796, 0.08685, -0.03388, 0.03388, 0.0, 0.03524]},
    ],
    "hammer": [
        {"box": [-0.0801, -0.05343, -0.01171, 0.0099, 0.0, 0.0119]},
        {"box": [-0.05343, 0.04676, -0.00952, 0.00686, 0.0, 0.01333]},
        {"box": [0.04676, 0.0601, -0.03295, 0.00743, 0.0, 0.01381]},
        {"box": [0.0601, 0.0801, -0.02924, 0.03295, 0.0, 0.02124]},
    ],
}
# Room for what keeps two things apart (m). Closer to each other than the first there is none, for the handle of the hammer is
# 1.0 cm wide at its thinnest. Closer than the second there is room for one thing, no more: a shoe that points at a toothbrush at
# the wall is 1.1 cm away from it at most.
ROOM = (0.007, 0.030)
# Between hammer and toy car it is the shoe that counts, which is 5.1 cm wide at its narrowest. Closer than this there is no room
# for it: then only its tip reaches between the two, or its middle lies beside both. Where it lies between them they are 4 cm
# apart or more.
ROOM_FOR_THE_SHOE = 0.015


def worth(names, between: Callable[[str, str], set[str]]) -> float:
    """What a load is worth on arrival, on average. ``between(a, b)`` names the things that lie between two others."""
    total = float(sum(VALUES[name] for name in names))
    for harm in HARMS:
        if harm["loser"] in names and harm["by"] in names:
            count = len(between(harm["loser"], harm["by"]) & {*harm["among"]})
            total -= VALUES[harm["loser"]] * harm["lost"][min(count, len(harm["lost"]) - 1)]
    return total


def arrives(row) -> float:
    """The same for things that lie side by side in this order."""
    row = tuple(row)
    return worth(row, lambda a, b: {*row[min(row.index(a), row.index(b)) + 1 : max(row.index(a), row.index(b))]})


# What does not fit in each kind of scene, the smallest such sets, among those that could be worth more than the second best box.
# Everything else is worth less than that, however it lies. ``packing.py`` searches for a way to lay them flat into the box.
TOO_MUCH = {
    1: (
        ("shoe", "toothbrush", "car", "power_bank"),
        ("shoe", "toothbrush", "car", "hammer", "tape"),
        ("shoe", "car", "hammer", "power_bank"),
    ),
    2: (("power_bank",), ("shoe", "toothbrush", "car", "hammer", "tape")),
    3: (("hammer",), ("shoe", "car", "power_bank")),
}
# These do not fit either, but they are worth no more than the best box. The scoring need not know that, only ``next_best`` does.
NOR_THESE = {
    1: (
        ("shoe", "car", "power_bank"),
        ("shoe", "toothbrush", "car", "tape"),
        ("shoe", "toothbrush", "hammer", "power_bank", "tape"),
    ),
    2: (("shoe", "toothbrush", "car", "tape"),),
    3: (),
}
SIDE_BY_SIDE = (  # the best boxes of the three kinds, each in an order that is worth most and for which the box is wide enough
    ("shoe", "hammer", "power_bank", "toothbrush"),
    ("car", "shoe", "hammer", "toothbrush"),
    ("shoe", "tape", "car", "toothbrush"),
)


@lru_cache
def loads(kind: int) -> list[tuple[float, tuple[str, ...]]]:
    """Every load, in its best order, the one that is worth most first; of two that are worth the same, the smaller. Without
    those of ``TOO_MUCH``. Some others do not fit either, but they are worth no more than the second best one."""
    sets = [names for count in range(1, len(GOODS) + 1) for names in combinations(GOODS, count)]
    fitting = [names for names in sets if not any({*much} <= {*names} for much in TOO_MUCH[kind])]
    best = [max(permutations(names), key=arrives) for names in fitting]
    return sorted(((arrives(row), row) for row in best), key=lambda load: (-load[0], len(load[1])))


def best_of(kind: int) -> tuple[float, tuple[str, ...]]:
    """What the best box of a kind is worth, and one order in which its things fit side by side."""
    worth, load = loads(kind)[0]
    return worth, next(row for row in SIDE_BY_SIDE if {*row} == {*load})


def next_best(kind: int) -> tuple[float, tuple[str, ...]]:
    """What is worth most of all that fits and is worth less than the best box: other things, or the same in another order."""
    best, row = best_of(kind)
    some = [load for load in loads(kind) if not any({*much} <= {*load[1]} for much in NOR_THESE[kind])]
    some += [(arrives(order), order) for order in permutations(row)]
    return max((load for load in some if load[0] < best), key=lambda load: load[0])


def line_meets(start, end, part) -> bool:
    """Whether a straight line from one point to another crosses a box or rod of ``PARTS``, seen from above."""
    ((_, bounds),) = part.items()
    first, last = 0.0, 1.0
    for a, b, low, high in ((start[0], end[0], *bounds[:2]), (start[1], end[1], *bounds[2:4])):
        if abs(b - a) < 1e-9:
            if not low <= a <= high:
                return False
            continue
        enters, leaves = sorted(((low - a) / (b - a), (high - a) / (b - a)))
        first, last = max(first, enters), min(last, leaves)
    return first <= last


def good(name: str, kind: int, pos=(0.0, 0.0), yaw: float = 0.0) -> Item:
    """A thing as large as it is in this kind of scene."""
    asset, mass = GOODS[name]
    times = np.array(KINDS[kind][name]) / (100 * np.array(FRAMES[asset]["size"]))
    # These are about the lying thing, the scene file takes the scale along the asset's own axes: they differ by right angles.
    turned = np.array([rest_scale(asset, axis) for axis in np.eye(3)])
    scale = tuple(round(float(v), 4) for v in turned @ times)
    return lying(name, asset, pos, yaw, scale=scale, mass=mass, value=VALUES[name])


def goods(kind: int) -> dict[str, Item]:
    return {name: good(name, kind) for name in GOODS}


def kind_of(items) -> int:
    """Which kind of scene this is: hammer and power bank tell, for the toy car may have the same size in two kinds."""
    told = ("hammer", "power_bank")
    return next(kind for kind in KINDS if all(np.allclose(good(n, kind).scale, items[n].scale) for n in told))


def stretched(item: Item) -> np.ndarray:
    """How many times as long, wide and high as its asset a thing is, as it lies."""
    return np.array(item.size) / np.array(FRAMES[item.asset]["size"])


def _scaled(item: Item, parts: list[dict]) -> list[dict]:
    times = np.repeat(stretched(item), 2)
    return [{form: np.round(times * bounds, 4).tolist()} for part in parts for form, bounds in part.items()]


def parts_of(item: Item) -> list[dict]:
    return _scaled(item, PARTS[item.name])


def outline_of(item: Item) -> list[dict]:
    return _scaled(item, OUTLINES.get(item.name, PARTS[item.name]))


def nearer(box: Item, first: Item, second: Item) -> bool:
    """Whether the first item lies clearly nearer to the box than the second, from edge to edge and between the middles."""
    middles = [math.dist(box.pos[:2], item.pos[:2]) for item in (first, second)]
    return clear(box, first) <= clear(box, second) - 0.02 and middles[0] <= middles[1] - 0.03


def scene(rng: np.random.Generator, share: float) -> list[Item]:
    kind = 1 + int(3 * share)  # a third of the scenes each
    box = lying(
        "box",
        "Rigid/box/0",
        (rng.uniform(-0.02, 0.02), rng.uniform(-0.075, -0.055)),
        90 + either_way(rng, 5, 15),
        scale=BOX_SCALE,
        mass=0.8,
    )
    placed = {"box": box}

    def beside(name: str, side: float) -> Item:
        item = good(name, kind, (side * rng.uniform(0.18, 0.42), rng.uniform(-0.29, 0.04)), rng.uniform(0, 360))
        need(all(clear(item, other) >= 0.025 for other in placed.values()))
        need(turn(item.yaw) >= 5 and all(turn(item.yaw, other.yaw) >= 5 for other in placed.values()))
        need(float(item.corners[:, 1].min()) >= -0.35 and float(np.abs(item.corners[:, 0]).max()) <= 0.48)
        need(in_sight(item))
        need(name != "hammer" or in_sight(item, beyond=0.25))  # its head: only there it shows that it is steel
        return item

    names = [str(name) for name in rng.permutation(list(GOODS))]
    for index, name in enumerate(names):  # three on each side
        side = -1.0 if index % 2 else 1.0
        placed[name] = draw(lambda name=name, side=side: beside(name, side))
    # Whoever takes what lies nearest is wrong: one of the two things that stay out lies clearly nearer to the box than one
    # that goes in.
    best = best_of(kind)[1]
    need(any(nearer(box, placed[out], placed[into]) for out in GOODS if out not in best for into in best))
    from task.RoboDojo.next_gen.pilots.moves import within_grasp

    for name in GOODS:
        need(within_grasp(placed[name], [i for i in placed.values() if i.name != name], narrow=True))
    return [placed[name] for name in ("box", *GOODS)]


def params(items: dict[str, Item]) -> dict:
    kind = kind_of(items)
    return {
        "parts": {name: parts_of(items[name]) for name in GOODS},
        "outlines": {name: outline_of(items[name]) for name in OUTLINES},
        "loads": [[worth, sorted(row, key=list(GOODS).index)] for worth, row in loads(kind)],
        "best": best_of(kind)[0],
    }


def spoken(some) -> str:
    """Things by the names that the instruction uses."""
    *others, last = [name.replace("_", " ").replace("car", "toy car") for name in some]
    return f"{', '.join(others)} and {last}" if others else last


def answer(items: dict[str, Item]) -> str:
    """What is right in a scene, for the evaluation log: the best box, what rules out a dearer one, and the next best."""
    kind = kind_of(items)
    best, row = best_of(kind)
    right = [order for order in permutations(row) if arrives(order) == best and order[-1] == "toothbrush"]
    less, other = next_best(kind)
    long = next((names[0] for names in TOO_MUCH[kind] if len(names) == 1), None)
    no_more = (
        f"The {spoken([long])} is too long for the box" if long else "The four dearest things do not fit into it flat"
    )
    return (
        f"Right, side by side from wall to wall: {', or '.join(map(spoken, right))}, worth {best:g} on average. {no_more}."
        f" Next best: {spoken(other if other[0] != 'toothbrush' else other[::-1])}, {less:g}."
    )


def in_words(compiled, trace) -> list[str]:
    """What the scoring saw in an episode, for people: what lies in the box and in which order, what that is worth on average
    and what the best box is, and what was lost by dirt and by knocks."""
    names = {name: spoken([name]) for name in GOODS}
    wanted = [f"{name}_{state}" for name in names for state in ("in", "flat")]
    wanted += ["keep_apart", "shoe_shields_car", "touched_the_shoe", "dirty_left", "dirty_right", "dirty_hand"]
    wanted += ["car_fall", "worth_on_arrival", "arms_home", "pickups", "$best"]
    shoved = {"pushed": {"of": "car", "by": "hammer", "hand_too": True}}
    heights = {name: {"sticks_up": [name, "box_in", "$parts"]} for name in names}
    places = {name: [{axis: f"{name}_middle"} for axis in "xy"] for name in names}
    now = {name: {"in": [f"{name}_middle", "box_in"]} for name in names}
    crossed = {n: {"between": [n, "shoe_middle", "toothbrush_middle", "$parts"]} for n in names}
    spanned = {n: {"spanned": [n, "shoe", "toothbrush", "$parts"]} for n in names if n not in ("shoe", "toothbrush")}
    apart = {name: {"or": [crossed[name], spanned[name]]} for name in spanned}
    asked = (*heights.values(), *sum(places.values(), []), *now.values(), *apart.values())
    series = compiled.series(trace, *wanted, shoved, *asked)
    last = {signal: float(values[-1]) for signal, values in series.items()}

    def when(signal: str, over: float = 0.0) -> str:
        return f"at {float(np.argmax(series[signal] > over) * trace.dt):.0f} s"

    def listed(some) -> str:
        some = [names[name] for name in some]
        return " and ".join([", ".join(some[:-1]), some[-1]] if some[1:] else some) or "nothing"

    inside = [name for name in names if last[f"{name}_in"]]
    at = np.array([[last[repr(axis)] for axis in places[name]] for name in inside]).reshape(-1, 2)
    across = int(len(inside) > 1 and np.ptp(at[:, 1]) > np.ptp(at[:, 0]))  # side by side from front to back
    inside = [inside[k] for k in np.argsort(at[:, across])]
    way = f" from {('left to right', 'front to back')[across]}" if inside[1:] else ""
    said = [f"In the box{way}: {listed(inside)}."]
    worth, best = last["worth_on_arrival"], last["$best"]
    said.append(
        f"On average {round(worth, 2):g} arrives, as much as the best box of this scene brings."
        if worth > best - 0.01
        else f"On average {round(worth, 2):g} arrives. The best box of this scene brings {best:g}, less does not pass."
    )
    late = [name for name in names if last[repr(now[name])] and not last[f"{name}_in"]]
    if late:
        said.append(f"Not in the box or still in a hand when the five minutes were over: {listed(late)}.")
    for name in inside:
        if not last[f"{name}_flat"]:
            high = 100 * last[repr(heights[name])]
            how = f"sticks up {high:.1f} cm" if high >= 1 else "lay flat only after the five minutes"
            said.append(
                f"What goes in has to lie flat on the bottom: the {names[name]} {how}. It counts for nothing, and the run does not pass."
            )
    if "toothbrush" in inside:
        if last["touched_the_shoe"]:
            also = f", and a hand that had held the shoe took it {when('dirty_hand')}" if last["dirty_hand"] else ""
            said.append(f"Dirt costs 90: the toothbrush touched the shoe {when('touched_the_shoe')}{also}.")
        elif last["dirty_hand"]:
            side = next((s for s in ("left", "right") if last[f"dirty_{s}"]), "")
            hand = "a" if last["dirty_left"] and last["dirty_right"] else f"the {side}"
            said.append(f"Dirt costs 90: {hand} hand that had held the shoe took the toothbrush {when('dirty_hand')}.")
        elif "shoe" in inside:
            kept, keeps = int(min(last["keep_apart"], 2)), [n for n in inside if n in apart and last[repr(apart[n])]]
            between = (
                f"{listed(keeps)} lie" if keeps[1:] else f"only the {listed(keeps)} lies" if keeps else "nothing lies"
            )
            if kept < min(len(keeps), 2):
                between = f"there is room for {('nothing', 'only one thing')[kept]}"
            said.append(f"Dirt costs {(90, 45, 27)[kept]} on average: {between} between shoe and toothbrush.")
            row = inside[slice(*sorted((inside.index("shoe"), inside.index("toothbrush"))))][1:]
            if beside := [name for name in row if name not in keeps]:
                verb = "do not count: they lie" if beside[1:] else "does not count: it lies"
                said[-1] += f" The {listed(beside)} {verb} too far to one side."
    elif last["touched_the_shoe"]:
        also = f" A hand that had held the shoe took it {when('dirty_hand')}." if last["dirty_hand"] else ""
        said.append(
            f"The toothbrush, which is not in the box, touched the shoe {when('touched_the_shoe')} and got dirty.{also}"
        )
    elif last["dirty_hand"]:
        said.append(
            f"The toothbrush, which is not in the box, got dirty {when('dirty_hand')}: a hand that had held the shoe took it."
        )
    broken, fell = last["car_fall"] >= 0.05, 0.99 * last["car_fall"]  # the time of its longest fall, not of its first
    if broken:
        said.append(
            f"The toy car fell {100 * last['car_fall']:.1f} cm {when('car_fall', fell)} and broke. That does not pass."
        )
    elif last["car_fall"] > 0.03:
        said.append(f"The toy car fell {100 * last['car_fall']:.1f} cm {when('car_fall', fell)} and stayed whole.")
    if {"car", "hammer"} <= {*inside} and not broken:
        cost, lies = ("9.75", "lies") if last["shoe_shields_car"] else ("32.5", "does not lie")
        said.append(f"Knocks cost {cost} on average: the shoe {lies} between hammer and toy car.")
    if last[repr(shoved)] > 0.03:
        said.append(f"The hammer shoved the toy car by {100 * last[repr(shoved)]:.0f} cm.")
    pushed = math.dist(trace.pos["box"][0, :2], trace.pos["box"][-1, :2])
    if pushed > 0.03:
        said.append(
            f"The box was pushed {100 * pushed:.0f} cm along the table, by a flap or a wall. That costs nothing."
        )
    if last["pickups"] > 10:
        said.append(f"{last['pickups']:.0f} times something was picked up, ten times are free.")
    if not last["arms_home"]:
        said.append("The arms did not both come back in time. That does not pass.")
    return said


TITLE = "Pack"
# What a reader of the blind round is told that the things are. The sizes stand beside it.
NEUTRAL = {
    "box": "open cardboard box (inner floor {across:.1f} cm from left to right and {along:.1f} cm from front to back, walls 7.8 cm high; in front and behind a flap that leans outward)",
    "tape": "correction tape",
    "hammer": "hammer (the head takes up a sixth of its length; the handle is less than a third as wide as the head and nearly two thirds as high)",
    "power_bank": "power bank",
    "car": "toy car",
    "shoe": "shoe",
    "toothbrush": "electric toothbrush (handle 12.3 cm long and 2.2 cm thick, neck and head 6.2 cm long and 1 cm thick)",
}
ALIKE = []
