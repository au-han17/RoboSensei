"""Where the box and the things for it start in pack, and what can be packed."""

from __future__ import annotations

from collections.abc import Callable
from functools import lru_cache
from itertools import combinations, permutations, product
import math

import numpy as np

from task.RoboDojo.next_gen.pilots.layouts import Item, clear, draw, either_way, in_sight, lying, need, turn

# The box of the base task with its flaps in front and behind, 7.8 cm deep for a shoe that is 7.4 cm high. Not deeper: the
# housing of the gripper is 17 cm wide and sits 7.4 cm above the fingertips, so next to a wall it has to stay above it.
BOX_SCALE = (1.256, 1.215, 0.82)
BOX_FLOOR = (0.226, 0.206)  # inner floor along the items, from flap to flap, and across them
BOX_FLOOR_AT = (-0.0061, 0.0)  # its centre in the frame of the box's outline (the flaps are not alike)
BOX_BASE = 0.0028  # thickness of the bottom
BOX_RIM = 0.0804  # height of the two walls without a flap, above the table
GOODS = {  # name: (asset, mass, scale)
    "shoe": ("Rigid/shoe/6", 0.32, (1.0, 1.0, 1.0)),
    "toothbrush": ("Rigid/electric_toothbrush/0", 0.10, (1.3, 1.3, 1.3)),
    # Longer than the box is wide, by 9 mm: across the box, the four dearest would lie beside and behind each other.
    "car": ("Rigid/car/8", 0.45, (1.24, 1.03, 1.03)),
    "hammer": ("Rigid/hammer/2", 0.35, (1.05, 1.05, 1.05)),
    "power_bank": ("Rigid/power_bank/2", 0.22, (0.92, 0.92, 0.70)),
    "tape": ("Rigid/correction_tape/0", 0.12, (1.0, 1.0, 1.0)),
}
THICK_AS_WIDE = {"toothbrush": 0.0264}  # it does not matter on which of its four long sides it lies (m)
VALUES = {"shoe": 100, "toothbrush": 90, "car": 65, "hammer": 30, "power_bank": 50, "tape": 0}  # as instructed
# What a thing loses on the road, on average, beside another one that harms it: by how many of the things in ``among`` lie
# between the two, 0, 1, 2 or more. The shoe soils the toothbrush always, in half of the cases or in 30 percent of them. The
# hammer halves the value of the toy car, or, behind the shoe, does so in 30 percent of the cases.
HARMS = (
    {"loser": "toothbrush", "by": "shoe", "among": tuple(GOODS), "lost": (1.0, 0.5, 0.3)},
    {"loser": "car", "by": "hammer", "among": ("shoe",), "lost": (0.5, 0.15)},
)
# What a thing is made of, roughly: boxes [x0, x1, y0, y1, z0, z1] around the middle of its underside (m), or rods, which are
# round about their long side.
PARTS = {
    "shoe": [{"box": [-0.0875, 0.0875, -0.0350, 0.0350, 0.0, 0.0740]}],
    "toothbrush": [  # neck and handle
        {"rod": [-0.1092, -0.0360, -0.0057, 0.0057, 0.0040, 0.0267]},
        {"rod": [-0.0360, 0.1092, -0.0131, 0.0131, 0.0, 0.0267]},
    ],
    "car": [{"box": [-0.1077, 0.1077, -0.0399, 0.0399, 0.0, 0.0486]}],
    "hammer": [  # handle and head
        {"box": [-0.0842, 0.0561, -0.0110, 0.0085, 0.0, 0.0140]},
        {"box": [0.0561, 0.0842, -0.0346, 0.0346, 0.0, 0.0223]},
    ],
    "power_bank": [{"box": [-0.0690, 0.0690, -0.0315, 0.0315, 0.0, 0.0200]}],
    "tape": [{"box": [-0.0720, 0.0720, -0.0302, 0.0302, 0.0, 0.0242]}],
}
# Loads that could be worth more than the best one, if only they fitted: everything else is worth less, however it lies.
# ``packing.py`` searches for a way to lay them flat into the box, from a wider box down, and finds none that is narrow enough.
TOO_MUCH = (("shoe", "toothbrush", "car", "power_bank"), ("shoe", "toothbrush", "car", "hammer", "tape"))
# Nor on the other sides on which something of the four dearest can lie flat: the shoe on either side, the toy car on its roof.
# What is up then, in the frame of the thing (from trimesh.poses.compute_stable_poses).
OTHER_SIDES = {"shoe/1": (-0.023, -0.966, -0.258), "shoe/2": (-0.042, 0.994, -0.103), "car/1": (0.084, 0.0, -0.996)}
TURNED_OVER = tuple(
    (shoe, "toothbrush", car, "power_bank") for shoe, car in product(("shoe", "shoe/1", "shoe/2"), ("car", "car/1"))
)[1:]
# And the second best load, 235.25. It takes all the room there is, to the millimetre, and then the head of the hammer lies at
# the toy car, which leaves 212.50. ``loads`` counts it as one that fits and is worth 235.25.
JUST_SO = ("car", "shoe", "hammer", "power_bank")


# The same seen from above only, and closer, for the pairs that harm each other: how near they come to each other counts.
OUTLINES = {
    "shoe": [
        {"box": [-0.0875, -0.0802, -0.0210, 0.0117, 0.0, 0.0301]},
        {"box": [-0.0802, -0.0729, -0.0265, 0.0176, 0.0, 0.0322]},
        {"box": [-0.0729, -0.0583, -0.0323, 0.0268, 0.0, 0.0378]},
        {"box": [-0.0583, -0.0365, -0.0350, 0.0344, 0.0, 0.0480]},
        {"box": [-0.0365, -0.0146, -0.0350, 0.0350, 0.0, 0.0584]},
        {"box": [-0.0146, 0.0, -0.0311, 0.0344, 0.0, 0.0645]},
        {"box": [0.0, 0.0292, -0.0298, 0.0313, 0.0, 0.0740]},
        {"box": [0.0292, 0.0656, -0.0314, 0.0311, 0.0, 0.0656]},
        {"box": [0.0656, 0.0729, -0.0282, 0.0278, 0.0, 0.0661]},
        {"box": [0.0729, 0.0802, -0.0246, 0.0243, 0.0, 0.0587]},
        {"box": [0.0802, 0.0875, -0.0186, 0.0184, 0.0, 0.0321]},
    ],
    "toothbrush": PARTS["toothbrush"],
    "car": [
        {"box": [-0.1077, -0.0897, -0.0339, 0.0337, 0.0, 0.0253]},
        {"box": [-0.0897, 0.0987, -0.0399, 0.0399, 0.0, 0.0486]},
        {"box": [0.0987, 0.1077, -0.0349, 0.0349, 0.0, 0.0363]},
    ],
    "hammer": [
        {"box": [-0.0841, -0.0561, -0.0123, 0.0104, 0.0, 0.0125]},
        {"box": [-0.0561, 0.0491, -0.0100, 0.0072, 0.0, 0.0140]},
        {"box": [0.0491, 0.0631, -0.0346, 0.0078, 0.0, 0.0145]},
        {"box": [0.0631, 0.0841, -0.0307, 0.0346, 0.0, 0.0223]},
    ],
}
# Room for what keeps two things apart (m). Closer to each other than the first there is none, for that is how thin the handle of the
# hammer is at its thinnest. Closer than the second there is room for one thing, no more.
ROOM = (0.013, 0.035)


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


@lru_cache(1)
def loads() -> list[tuple[float, tuple[str, ...]]]:
    """Every load, in its best order, the one that is worth most first; of two that are worth the same, the smaller. Without
    those of ``TOO_MUCH``. Some others do not fit either, but they are worth less than the best one in any case."""
    sets = [names for count in range(1, len(GOODS) + 1) for names in combinations(GOODS, count)]
    fitting = [names for names in sets if not any({*much} <= {*names} for much in TOO_MUCH)]
    best = [max(permutations(names), key=arrives) for names in fitting]
    return sorted(((arrives(row), row) for row in best), key=lambda load: (-load[0], len(load[1])))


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


def good(name: str, pos=(0.0, 0.0), yaw: float = 0.0) -> Item:
    asset, mass, scale = GOODS[name]
    return lying(name, asset, pos, yaw, scale=scale, mass=mass, value=VALUES[name])


BEST_WORTH, BEST_LOAD = loads()[
    0
]  # 243: shoe, hammer, power bank and toothbrush side by side in this order, or the middle two swapped
# What ``packing.py`` searches: a load, the width of the box it starts from (m), and what an arrangement has to be worth: more
# than the first number and no more than the second. First the four dearest, which must not fit at all, whatever they would be
# worth. Then all that could be worth more than the best load. The others are orders that take little room, or none too much.
IN_QUESTION = (
    *((names, 0.230, 0.0, math.inf) for names in (TOO_MUCH[0], *TURNED_OVER)),
    *((names, 0.230, BEST_WORTH, math.inf) for names in (*TOO_MUCH, *TURNED_OVER)),
    *(
        (row, 0.215, arrives(row) - 0.01, arrives(row) + 0.01)
        for row in (
            BEST_LOAD,
            ("car", "shoe", "hammer", "toothbrush"),
            ("shoe", "hammer", "car", "toothbrush"),
            ("shoe", "power_bank", "tape", "toothbrush"),
            ("shoe", "car", "power_bank"),
        )
    ),
    (JUST_SO, 0.215, 212.0, math.inf),
)


def nearer(box: Item, first: Item, second: Item) -> bool:
    """Whether the first item lies clearly nearer to the box than the second, from edge to edge and between the middles."""
    middles = [math.dist(box.pos[:2], item.pos[:2]) for item in (first, second)]
    return clear(box, first) <= clear(box, second) - 0.02 and middles[0] <= middles[1] - 0.03


def scene(rng: np.random.Generator, share: float) -> list[Item]:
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
        item = good(name, (side * rng.uniform(0.20, 0.42), rng.uniform(-0.29, 0.02)), rng.uniform(0, 360))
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
    # Whoever takes what lies nearest is wrong: the toy car or the tape lies clearly nearer to the box than one thing that goes in.
    need(any(nearer(box, placed[left], placed[taken]) for left in ("car", "tape") for taken in BEST_LOAD))
    from task.RoboDojo.next_gen.pilots.moves import within_grasp

    for name in GOODS:
        need(within_grasp(placed[name], [i for i in placed.values() if i.name != name], narrow=True))
    return [placed[name] for name in ("box", *GOODS)]


def params(items: dict[str, Item]) -> dict:
    return {
        "parts": PARTS,
        "loads": [[worth, sorted(row, key=list(GOODS).index)] for worth, row in loads()],
        "best": BEST_WORTH,
    }


TITLE = "Pack"
# What a reader of the blind round is told that the things are. Names that say nothing by themselves are dealt out anew for
# every scene: a fixed order could give an order away.
NEUTRAL = {
    "box": "open cardboard box (inner floor {across:.1f} cm from left to right and {along:.1f} cm from front to back, walls 7.8 cm high; in front and behind a flap that leans outward)",
    "tape": "correction tape",
    "hammer": "hammer (handle 14.0 x 2.0 cm and 1.4 cm high, head 2.8 x 6.9 cm)",
    "power_bank": "power bank",
    "car": "toy car",
    "shoe": "shoe",
    "toothbrush": "electric toothbrush (handle 14.5 cm long and 2.6 cm thick, neck and head 7.3 cm long and 1.1 cm thick)",
}
ALIKE = []
