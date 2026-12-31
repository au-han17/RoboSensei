"""Where the bowls, the mats and the dolls start, and what has to be carried where."""

from __future__ import annotations

from dataclasses import replace
from itertools import combinations
import math

import numpy as np

from task.RoboDojo.next_gen.pilots.layouts import FRAMES, Item, clear, draw, either_way, in_sight, lying, need, turn

BOWL_ASSET = {"bowl_big": "Rigid/bowl/11", "bowl_medium": "Rigid/bowl/2", "bowl_small": "Rigid/bowl/1"}
BOWL_FLOOR = {"bowl_big": 0.0166, "bowl_medium": 0.0065, "bowl_small": 0.0065}  # inner floor above the underside
DOLL_HEIGHT = (0.105, 0.093, 0.0825, 0.073, 0.065)  # tallest first: neighbours differ by 12 to 13 percent
# How high the foot of each doll, tallest first, stands above the underside of the bowl. Measured on the meshes: the wall
# starts to rise 18 mm from the middle, and the feet have radii of 28 to 18 mm. A doll that starts lower is inside the
# wall, and the simulator throws it out; at some headings it tipped over.
DOLL_STANDS = {
    "bowl_big": (0.0178, 0.0172, 0.0168, 0.0167, 0.0167),
    "bowl_medium": (0.0078, 0.0072, 0.0066, 0.0065, 0.0065),
}
DOLL_DROP = 0.0003  # above that at the start; from 1 mm one of 18 dolls fell over, from 0.5 mm none
# Degrees between the headings of the tallest doll and the medium bowl. At 136 it tips over by itself, every time; 2 to
# either side it stands, and so it does at every tenth degree of the circle, in both bowls (``settle.py``).
DOLL_FALLS, DOLL_KEEPS_OFF = 136, 5
ON_MATS = ("doll_row0", "doll_row1", "doll_row2")
IN_BOWLS = {"doll_in_big": "bowl_big", "doll_in_medium": "bowl_medium"}
DOLLS = (*ON_MATS, *IN_BOWLS)
ROW_COMPLETE = 0.2  # share of the scenes in which the two free mats are where the two dolls from the bowls belong
BOWL_MASS = {"bowl_big": 0.25, "bowl_medium": 0.32, "bowl_small": 0.32}  # as in the scenes of stack_bowls
DOLL_MASS = 0.05  # as in sort_nesting_dolls_by_size
MAT_PITCH, MAT_HEIGHT = 0.11, 0.005
# One bowl stands where only the left arm gets to it, one where only the right arm does, and one between them in front
# of the row. A stretched arm with a level hand reaches 0.772 m, the nearest rim of an outer bowl is 0.79 m or more
# from the other arm.
OUTER, MIDDLE = (0.50, -0.02), (0.0, -0.25)
OUT_OF_REACH = 0.79


def row_plans(displaced: int) -> list[tuple[tuple[int, ...], tuple[int, ...]]]:
    """Which three of the five dolls (0 is the tallest) stand on which three mats, still in order of height, with
    ``displaced`` of them on a mat that another doll needs once the row is complete."""
    return [
        (dolls, mats)
        for dolls in combinations(range(5), 3)
        for mats in combinations(range(5), 3)
        if sum(doll != mat for doll, mat in zip(dolls, mats, strict=True)) == displaced
    ]


def scene(rng: np.random.Generator, share: float) -> list[Item]:
    """Mirrored for half of the seeds, so the row falls from left to right or from right to left."""
    side = float(rng.choice([-1.0, 1.0]))
    lean = math.radians(either_way(rng, 4, 9))
    centre = np.array([rng.uniform(-0.02, 0.02), rng.uniform(-0.04, -0.02)])
    along = side * np.array([math.cos(lean), side * math.sin(lean)])

    def mat(index: int) -> Item:
        x, y = centre + (index - 2) * MAT_PITCH * along
        yaw = math.degrees(lean) + either_way(rng, 5, 20)
        need(turn(yaw) >= 3)
        return lying(f"mat{index}", "Geometry/cube_cushion/1", (x, y), yaw)

    mats = [draw(lambda index=index: mat(index)) for index in range(5)]

    def doll(name: str, rank: int, pos, on: str) -> Item:
        asset = f"Rigid/matryoshka_dolls/{rank}"
        scale = (round(DOLL_HEIGHT[rank] / FRAMES[asset]["size"][2], 6),) * 3
        yaw = rng.uniform(0, 360)
        return lying(name, asset, pos, yaw, scale=scale, outline="disc", on=on, mass=DOLL_MASS)

    kind, share = divmod(3 * share, 1.0)
    between = list(BOWL_ASSET)[int(kind)]
    plans = row_plans(0 if share < ROW_COMPLETE else 1)
    standing, places = plans[rng.integers(len(plans))]
    row = [
        doll(name, rank, (*mats[place].pos[:2], MAT_HEIGHT), f"mat{place}")
        for name, rank, place in zip(ON_MATS, standing, places, strict=True)
    ]

    def three() -> list[Item]:
        outer = rng.permutation([name for name in BOWL_ASSET if name != between]).tolist()
        spots = {between: (MIDDLE[0] + rng.uniform(-0.05, 0.05), MIDDLE[1] + rng.uniform(-0.02, 0.02))}
        for name, x in zip(outer, (-OUTER[0], OUTER[0]), strict=True):
            spots[name] = (x + rng.uniform(-0.015, 0.015), OUTER[1] + rng.uniform(-0.03, 0.03))
        found = [
            lying(name, asset, spots[name], rng.uniform(0, 360), outline="disc", mass=BOWL_MASS[name])
            for name, asset in BOWL_ASSET.items()
        ]
        need(all(clear(a, b) >= 0.035 for i, a in enumerate(found) for b in [*found[i + 1 :], *mats]))
        need(all(only_arm(bowl) == (None if bowl.name == between else arm_at(bowl)) for bowl in found))
        need(all(in_sight(bowl) for bowl in found))
        return found

    stack, held = draw(three), []
    loose = rng.permutation([rank for rank in range(5) if rank not in standing]).tolist()
    for (name, bowl), rank in zip(IN_BOWLS.items(), loose, strict=True):
        here = next(b for b in stack if b.name == bowl)
        height = round(DOLL_STANDS[bowl][rank] + DOLL_DROP, 4)

        def standing_doll(name=name, rank=rank, bowl=bowl, here=here, height=height) -> Item:
            item = doll(name, rank, (*here.pos[:2], height), bowl)
            off = abs((item.yaw - here.yaw - DOLL_FALLS + 180) % 360 - 180)
            need((rank, bowl) != (0, "bowl_medium") or off >= DOLL_KEEPS_OFF)
            return item

        held.append(draw(standing_doll))
    items = {item.name: item for item in [*mats, *row, *stack, *held]}
    need(all(one_arm(*ends) <= CARRY for ends in doll_carries(items)))
    beside(items, "bowl_big")
    return list(items.values())


CARRY = 0.62  # as far as a hand reaches that is tilted by 30 degrees


def arm_at(item: Item) -> str:
    return "left" if item.pos[0] < 0 else "right"


def only_arm(bowl: Item) -> str | None:
    """The one arm that can get to a bowl, or None if both can take it. In between nothing is allowed."""
    rim = {}
    for arm, x in (("left", -0.3), ("right", 0.3)):
        rim[arm] = math.hypot(bowl.pos[0] - x, bowl.pos[1] + 0.45) - max(bowl.size[:2]) / 2
    if max(rim.values()) <= CARRY - 0.10:
        return None
    need(max(rim.values()) >= OUT_OF_REACH)
    return min(rim, key=rim.get)


def middle_bowl(items: dict[str, Item]) -> str:
    """The bowl that both arms reach."""
    return next(name for name in BOWL_ASSET if only_arm(items[name]) is None)


def beside(items: dict[str, Item], name: str, room: float = 0.035) -> tuple[float, float]:
    """Where a bowl can be put down for both arms: next to the one in the middle, on the side with more room."""
    middle = items[middle_bowl(items)]
    apart = (max(middle.size[:2]) + max(items[name].size[:2])) / 2 + room
    x, y = middle.pos[0] - math.copysign(apart, middle.pos[0]), min(middle.pos[1], -0.26)
    there = replace(items[name], pos=(x, y, 0.0))
    need(all(clear(there, item) >= room - 1e-3 for item in items.values() if item.name.startswith("mat")))
    return x, y


def one_arm(*places: Item) -> float:
    """How far the better placed arm has to reach to get to all of these places."""
    return min(max(math.hypot(at.pos[0] - x, at.pos[1] + 0.45) for at in places) for x in (-0.3, 0.3))


def doll_carries(items: dict[str, Item]) -> list[tuple[Item, Item]]:
    """From where to where the dolls go that have to be moved."""
    own = own_mats(items)
    return [(items[items[name].on], items[f"mat{own[name]}"]) for name in (*IN_BOWLS, *to_shift(items))]


def own_mats(items: dict[str, Item]) -> dict[str, int]:
    """The mat of every doll in the complete row. The fewest dolls move if it runs the way the row runs now."""
    ranks = {name: rank for rank, name in enumerate(sorted(DOLLS, key=lambda name: -items[name].size[2]))}
    ways = [ranks, {name: 4 - rank for name, rank in ranks.items()}]
    return max(ways, key=lambda way: sum(items[name].on == f"mat{way[name]}" for name in ON_MATS))


def to_shift(items: dict[str, Item]) -> list[str]:
    """The dolls of the row that have to make way for others."""
    return [name for name, mat in own_mats(items).items() if name in ON_MATS and items[name].on != f"mat{mat}"]


def turned_row(items: dict[str, Item]) -> list[tuple[str, int | None]]:
    """The fewest moves that sort the row the other way round: which doll goes to which mat, or (None) is put aside."""
    goal = {name: 4 - mat for name, mat in own_mats(items).items()}
    at = {name: int(items[name].on[3:]) if name in ON_MATS else None for name in goal}
    moves = []
    while wrong := [name for name in goal if at[name] != goal[name]]:
        free = [name for name in wrong if goal[name] not in at.values()]
        name = free[0] if free else next(name for name in wrong if at[name] is not None)
        at[name] = goal[name] if free else None
        moves.append((name, at[name]))
    return moves


# A scene whose first draw did not stand still in the simulator (``settle.py``): both dolls in the bowls tumbled, every time.
REDRAWN = {20}


def params(items: dict[str, Item]) -> dict:
    return {
        "own_mats": {name: [f"slot{mat}"] for name, mat in own_mats(items).items()},
        "turned_mats": {name: [f"slot{4 - mat}"] for name, mat in own_mats(items).items()},
        "heights": [round(items[name].size[2], 4) for name in DOLLS],
        # Two for the dolls and two for the bowls. With the medium bowl in the middle, for example, the small one goes into
        # it and both go into the big one. With the small one there it takes one more to stack them by size: the medium one
        # has to change hands on its way to the big one.
        "fewest_grasps": 4 + len(to_shift(items)) + (middle_bowl(items) == "bowl_small"),
    }


TITLE = "Bowls"
# What a reader of the blind round is told that the things are. Names that say nothing by themselves are dealt out anew for
# every scene: a fixed order could give an order away.
NEUTRAL = {
    **{f"mat{i}": f"mat {i + 1} (thin, fixed to the table)" for i in range(5)},
    "doll_row0": "doll a",
    "doll_row1": "doll b",
    "doll_row2": "doll c",
    "doll_in_big": "doll d",
    "doll_in_medium": "doll e",
    "bowl_big": "bowl p",
    "bowl_medium": "bowl q",
    "bowl_small": "bowl r",
}
ALIKE = [
    ("doll_row0", "doll_row1", "doll_row2", "doll_in_big", "doll_in_medium"),
    ("bowl_big", "bowl_medium", "bowl_small"),
]
