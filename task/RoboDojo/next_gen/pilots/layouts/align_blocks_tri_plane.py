"""Where the blocks, the two black tables and the ruler of align start, and what a straight row costs on each surface.

The large table is the best place for the row in every scene, the small one is a little too short for it, and the bare
table costs more. ``KINDS`` says what starts where. A scene is drawn again until the large table is cheaper than the bare
one by every cost a sensible person could have in mind, see ``costs``.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import lru_cache, partial
from itertools import combinations, permutations
import json
import math
from pathlib import Path

import numpy as np

from kata.geometry import ellipse_distance
from task.RoboDojo.next_gen.pilots import sight
from task.RoboDojo.next_gen.pilots.layouts import (
    STAGE,
    Item,
    clear,
    draw,
    either_way,
    in_sight,
    lying,
    need,
    out_of_line,
    turn,
)

NAMES = ("big0", "small0", "small1", "fourth")  # the fourth block is a big or a small one
BIG = {"asset": "Rigid/block/7", "size": (0.04, 0.04, 0.04), "mass": 0.30}
SMALL = {"asset": "Rigid/block/20", "size": (0.03, 0.03, 0.03), "mass": 0.12}  # so a big one weighs 2.5 times as much
SORT = {"B": BIG, "S": SMALL}
RULER = (0.55, 0.027, 0.020)
LIMIT = 0.004  # widest gap under a ruler that still counts as straight
FALL = 0.015  # a block that falls further than this without a hand costs points

# The tables are our own, see ``own_objects``: a thin black top on four legs. The small one is a narrow tray with a thin raised
# edge, higher at both ends, inside which a block has to stand to stand flat. Its flat part is longer than the row, but its
# ends taper, so the outer corners of a row lie on the raised edge: it would have to be 8 mm longer. Three blocks in a row
# stand flat.
LARGE_TABLE = "Geometry/oval_table/0"
SMALL_TABLE = {2: "Geometry/oval_table/1", 1: "Geometry/oval_table/2"}  # for scenes with two big blocks, and with one
PLATES = {  # length, depth and height of the flat part of each top
    "Geometry/oval_table/0": (0.260, 0.185, 0.078),
    "Geometry/oval_table/1": (0.141, 0.072, 0.050),
    "Geometry/oval_table/2": (0.131, 0.070, 0.050),
}
WOOD = "material_0121"  # of the table top: the usual mahogany without planks, whose seams would serve as a ruler
LARGE_AT, SMALL_AT = ((0.130, -0.100), (0.015, 0.015)), ((-0.190, -0.115), (0.015, 0.020))  # middle, and how far off
TABLES_APART = 0.10
LOOSE = ((-0.24, 0.24), (-0.32, 0.09))  # where blocks lie on the bare table
BASES = np.array([[-0.30, -0.45], [0.30, -0.45]])  # of the two arms
CALLS = 500  # of an agent's tools: the script needs about 125, and 209 if it tries the small table first (about 300 on paper)
HAND_SPARE = 0.005  # room between a row that is set down by hand and the rim of the large table

# What stands where at the start: small table, large table, bare table (B big, s small), and whether a loose block lies
# beside the large table. Every scene takes the next one, so ten in a row hold them all. The first three tempt most: the
# small table needs the least weight, or holds most of the blocks. Two big blocks in half of the kinds, one in the other.
KINDS = (
    ("B", "ss", "s", False),
    ("Bs", "B", "s", True),
    ("ss", "B", "s", True),
    ("Bs", "Bs", "", False),
    ("ss", "Bs", "", False),
    ("B", "Bs", "s", False),
    ("B", "ss", "s", False),
    ("s", "Bs", "B", False),
    ("B", "sss", "", False),
    ("", "BB", "ss", False),
)


def heavy(scene: dict[str, Item]) -> list[str]:
    return [name for name in NAMES if scene[name].size[0] > 0.035]


def light(scene: dict[str, Item]) -> list[str]:
    return [name for name in NAMES if name not in heavy(scene)]


def plate(stand: Item) -> tuple[float, float, float]:
    """Length, depth and height of the flat part of a black table's top; the small one's raised edge lies around it."""
    return PLATES[stand.asset]


def weights(scene: dict[str, Item]) -> np.ndarray:
    """In small blocks."""
    return np.array([scene[name].mass for name in NAMES]) / SMALL["mass"]


def weight_to_move(scene: dict[str, Item]) -> dict[str, float]:
    """Kilograms that are not yet on each surface."""
    return {
        surface: round(sum(scene[name].mass for name in NAMES if scene[name].on != surface), 3)
        for surface in ("table", "large_stand", "small_stand")
    }


def blocks_to_move(scene: dict[str, Item]) -> dict[str, int]:
    """How many blocks are not yet on each surface."""
    return {
        surface: sum(scene[name].on != surface for name in NAMES) for surface in ("table", "large_stand", "small_stand")
    }


def best_surface(scene: dict[str, Item]) -> str:
    """Of the two surfaces that are long enough, the one that needs the least: here always the large table."""
    return min(("large_stand", "table"), key=weight_to_move(scene).__getitem__)


# The scene ----------------------------------------------------------------------------------------------------


def _number(share: float) -> int:
    """Which scene this is: ``sample`` tells only its ``share``, and the kinds follow each other in a fixed order."""
    seeds = np.arange(100_000)
    return int(np.argmin(np.abs((0.35 + seeds * (math.sqrt(5) - 1) / 2) % 1 - share)))


def _names(*places: str) -> list[list[str]]:
    """Which blocks stand on each surface. The fourth one is the second big one, or the third small one."""
    pools = {"B": ["big0", "fourth"], "s": ["small0", "small1", "fourth"]}
    return [[pools[sort].pop(0) for sort in on] for on in places]


def _block(rng, name: str, sort: str, spot, height: float, on: str) -> Item:
    yaw = float(rng.uniform(0, 360))
    return Item(name, pos=(*map(float, spot), height), yaw=yaw, on=on, **SORT[sort.upper()])


def _on_top(rng, stand: Item, sorts: str, names: list[str], inset: float, apart: float, askew: float) -> list[Item]:
    """Blocks anywhere on a table top, ``inset`` from its edge and ``apart`` from each other, so that fingers get at two sides
    of each; none parallel to another one or to the table. The line through two of them is ``askew`` degrees or more off
    the long axis of the top, along which a row has the most room."""
    length, depth, height = plate(stand)
    half, found = np.array([length, depth]) / 2, []

    def one(name: str, sort: str) -> Item:
        radius, angle = math.sqrt(rng.uniform()), rng.uniform(0, 2 * math.pi)
        reach = half - inset - SORT[sort.upper()]["size"][0] / 2
        local = reach * radius * (math.cos(angle), math.sin(angle))
        block = _block(rng, name, sort, stand.rotation @ local + np.array(stand.pos[:2]), height, stand.name)
        need(turn(block.yaw) >= 5)
        corners = (block.corners - np.array(stand.pos[:2])) @ stand.rotation
        need(((corners / (half - inset)) ** 2).sum(1).max() <= 1 and -ellipse_distance(corners, half).max() >= inset)
        need(all(turn(block.yaw, other.yaw) >= 12 and clear(block, other) >= apart for other in found))
        need(all(_across(block, other, stand) >= askew for other in found))
        return block

    for name, sort in zip(names, sorts):
        found.append(draw(partial(one, name, sort), 60))
    return found


def _across(first: Item, second: Item, stand: Item) -> float:
    """Degrees between the line through two blocks and the long axis of the table they stand on."""
    x, y = np.array(second.pos[:2]) - np.array(first.pos[:2])
    return abs((math.degrees(math.atan2(y, x)) - stand.yaw + 90) % 180 - 90)


def _loose(rng, placed: dict[str, Item], sorts: str, names: list[str], beside: bool) -> list[Item]:
    """Blocks on the bare table, within reach. ``beside``: within 8 cm of the large table, on the side away from the small
    one; elsewhere the bare table would take shorter ways than the large one."""
    large, small, found = placed["large_stand"], placed["small_stand"], []

    def one(name: str, sort: str) -> Item:
        block = _block(rng, name, sort, (rng.uniform(*LOOSE[0]), rng.uniform(*LOOSE[1])), 0.0, "table")
        if beside:
            away = np.sign(large.pos[0] - small.pos[0]) * (block.pos[0] - large.pos[0])
            need(away > 0 and clear(block, large) <= 0.08)
        need(turn(block.yaw) >= 5 and all(clear(block, other) >= 0.030 for other in placed.values()))
        need(all(clear(block, other) >= 0.040 and turn(block.yaw, other.yaw) >= 12 for other in found))
        need(np.linalg.norm(np.array(block.pos[:2]) - BASES, axis=1).min() <= 0.56)
        return block

    for name, sort in zip(names, sorts):
        found.append(draw(partial(one, name, sort), 200))
    return found


def seen_past(scene: dict[str, Item], name: str) -> float:
    """Share of the top of a block that no black table and no other block hides from the head camera."""
    block, eye = scene[name], np.array(sight.CAMERAS["cam_head"][1])
    grid = np.array([(x, y) for x in (-0.45, -0.15, 0.15, 0.45) for y in (-0.45, -0.15, 0.15, 0.45)]) * block.size[0]
    top = np.column_stack([grid @ block.rotation.T + np.array(block.pos[:2]), np.full(len(grid), block.top)])
    hidden = np.zeros(len(top), dtype=bool)
    for stand in (scene["large_stand"], scene["small_stand"]):
        for height in (stand.size[2], stand.size[2] - 0.010):
            if height > block.top:
                share = (height - eye[2]) / (top[:, 2] - eye[2])
                there = ((eye + share[:, None] * (top - eye))[:, :2] - np.array(stand.pos[:2])) @ stand.rotation
                hidden |= ((there / (np.array(stand.size[:2]) / 2)) ** 2).sum(1) <= 1
    for other in (scene[n] for n in NAMES if n != name):
        for share in np.linspace(0.80, 0.995, 40):
            point = eye + share * (top - eye)
            there = np.abs((point[:, :2] - np.array(other.pos[:2])) @ other.rotation)
            hidden |= (there.max(1) <= other.size[0] / 2) & (point[:, 2] <= other.top) & (point[:, 2] >= other.pos[2])
    return 1.0 - float(hidden.mean())


def takeable(scene: dict[str, Item], name: str) -> bool:
    """Whether a hand can take a block and lift it without touching anything else. The small table counts as solid up to
    its raised edge, as high as that is there, which is stricter than it is."""
    from task.RoboDojo.next_gen.pilots.moves import within_grasp

    return within_grasp(scene[name], [item for other, item in scene.items() if other != name])


def scene(rng: np.random.Generator, share: float) -> list[Item]:
    *sorts, beside = KINDS[_number(share) % len(KINDS)]
    big, names, side = "".join(sorts).count("B"), _names(*sorts), rng.choice([-1, 1])

    def tables() -> dict[str, Item]:
        found = {}
        for name, asset, ((x, y), (dx, dy)) in (
            ("large_stand", LARGE_TABLE, LARGE_AT),
            ("small_stand", SMALL_TABLE[big], SMALL_AT),
        ):
            spot = x + rng.uniform(-dx, dx), y + rng.uniform(-dy, dy)
            found[name] = lying(name, asset, spot, either_way(rng, 5, 20), outline="ellipse")
        large, small = found.values()
        need(turn(large.yaw, small.yaw) >= 8 and clear(large, small) >= TABLES_APART)
        return found

    placed = draw(tables)

    def ruler() -> Item:
        """Along the depth of the table, across every row that is quick to make, on either side."""
        spot = side * 0.400 + rng.uniform(-0.01, 0.01), -0.085 + rng.uniform(-0.015, 0.015), 0.0
        item = Item("ruler", "Rigid/triangular_prism/0", RULER, spot, 90 + either_way(rng, 3, 8), mass=0.06)
        need(all(clear(item, table) >= 0.090 for table in placed.values()))  # room for the hand beside it
        return item

    placed["ruler"] = draw(ruler)
    large, small = placed["large_stand"], placed["small_stand"]
    on_small = draw(lambda: _on_top(rng, small, sorts[0], names[0], 0.004, 0.013, 0), 400)
    on_large = draw(lambda: _on_top(rng, large, sorts[1], names[1], 0.010, 0.020, 10), 100)
    loose = draw(lambda: _loose(rng, placed, sorts[2], names[2], beside), 20)
    blocks = {block.name: block for block in (*on_small, *on_large, *loose)}
    need(all(out_of_line(*three) >= 0.012 for three in combinations(blocks.values(), 3)))
    found = {**placed, **{name: blocks[name] for name in NAMES}}
    need(all(in_sight(item) for item in found.values()) and all(seen_past(found, name) >= 0.99 for name in NAMES))
    need(not against(found) and all(takeable(found, name) for name in NAMES))
    if rng.random() < 0.5:  # neither arm is favoured
        for item in found.values():
            item.pos, item.yaw = (-item.pos[0], *item.pos[1:]), (180.0 - item.yaw) % 360
        # Neither a hand nor the search for the shortest ways is quite the same the other way round.
        need(not against(found) and all(takeable(found, name) for name in NAMES))
    return list(found.values())


def params(items: dict[str, Item]) -> dict:
    fourth, there, weight = items["fourth"], blocks_to_move(items), weight_to_move(items)
    return {
        "fourth_edge": fourth.size[0],
        "fourth_weight": fourth.mass,
        "two_big": float(len(heavy(items)) == 2),
        "small_top": list(plate(items["small_stand"])[:2]),  # inside its raised edge
        "large_weight": weight["large_stand"],
        "table_weight": weight["table"],
        "least_weight": weight[best_surface(items)],
        "together_at_start": 4 - min(there.values()),
    }


def more_of_the_layout(items: dict[str, Item]) -> dict:
    """The table top of this task has no straight lines on it."""
    return {"Table": STAGE["Table"] | {"default": WOOD}}


# What a row costs -----------------------------------------------------------------------------------------------


@lru_cache
def _orders(edges: tuple[float, ...], gaps: tuple[float, ...] = (0.0,)) -> tuple[np.ndarray, np.ndarray]:
    """Where the middles of the four blocks lie along a row, from its end, and how long it is: every order, with these gaps."""
    size, middles, lengths = np.array(edges), [], []
    for order in map(list, permutations(range(4))):
        for free in gaps:
            ends, spots = np.cumsum(size[order] + free) - free, np.empty(4)
            spots[order] = ends - size[order] / 2
            middles.append(spots)
            lengths.append(ends[-1])
    return np.array(middles), np.array(lengths)


def _edges(scene: dict[str, Item]) -> tuple[float, ...]:
    return tuple(scene[name].size[0] for name in NAMES)


@lru_cache
def _rows_on_large(length: float) -> np.ndarray:
    """Rows (middle, heading) in the frame of the large table whose corners all lie on its top."""
    spots = np.arange(-0.05, 0.051, 0.0125)
    tries = np.array([(x, y, t) for t in range(0, 180, 15) for x in spots for y in spots])
    return tries[_on_large(tries, length)]


def _on_large(rows: np.ndarray, length: float) -> np.ndarray:
    corners = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * (length / 2, BIG["size"][1] / 2)
    c, s = np.cos(np.radians(rows[:, 2]))[:, None], np.sin(np.radians(rows[:, 2]))[:, None]
    x, y = c * corners[:, 0] - s * corners[:, 1] + rows[:, :1], s * corners[:, 0] + c * corners[:, 1] + rows[:, 1:2]
    half = np.array(PLATES[LARGE_TABLE][:2]) / 2
    return ((x / half[0]) ** 2 + (y / half[1]) ** 2).max(1) <= 1


@lru_cache
def _rows_on_table() -> np.ndarray:
    xs, ys = np.arange(-0.30, 0.31, 0.03), np.arange(-0.33, 0.10, 0.03)
    return np.array([(x, y, t) for x in xs for y in ys for t in range(0, 180, 15)])


def _free(rows: np.ndarray, length: float, depth: float, fixed: list[Item], room: float) -> np.ndarray:
    """Which rectangles on the bare table (x, y, heading) have ``room`` to everything in ``fixed``; their outline is looked at
    every centimetre."""
    xs = np.linspace(-length / 2, length / 2, round(100 * length) + 1)
    ys = np.linspace(-depth / 2, depth / 2, 5)
    rim = np.array(
        [(x, y) for x in xs for y in (-depth / 2, depth / 2)] + [(x, y) for x in (-length / 2, length / 2) for y in ys]
    )
    c, s = np.cos(np.radians(rows[:, 2]))[:, None], np.sin(np.radians(rows[:, 2]))[:, None]
    points = np.stack(
        [rows[:, :1] + c * rim[:, 0] - s * rim[:, 1], rows[:, 1:2] + s * rim[:, 0] + c * rim[:, 1]], axis=-1
    )
    fine = np.ones(len(rows), dtype=bool)
    for thing in fixed:
        local, half = (points - np.array(thing.pos[:2])) @ thing.rotation, np.array(thing.size[:2]) / 2
        if thing.outline == "ellipse":
            off = ellipse_distance(local.reshape(-1, 2), half).reshape(len(rows), -1).min(1)
        else:
            beyond = np.abs(local) - half
            off = (np.linalg.norm(np.maximum(beyond, 0), axis=2) + np.minimum(beyond.max(2), 0)).min(1)
        fine &= off >= room
    return fine


def _pushable(rows: np.ndarray, tables: list[Item]) -> np.ndarray:
    """Which rows on the bare table have room for the ruler beside them, on either side and moved along by up to 15 cm: the
    whole ruler, 1.5 cm before it touches and 1 cm further than it, 1 cm clear of the black tables."""
    c, s = np.cos(np.radians(rows[:, 2])), np.sin(np.radians(rows[:, 2]))
    fine = np.zeros(len(rows), dtype=bool)
    for side in (-1, 1):
        for along in (0.0, -0.05, 0.05, -0.10, 0.10, -0.15, 0.15):
            todo = np.flatnonzero(~fine)
            if not len(todo):
                return fine
            off = side * (BIG["size"][1] / 2 + RULER[1] / 2 + 0.0025)
            middle = rows[todo, :2] + np.stack([c * along - s * off, s * along + c * off], 1)[todo]
            tries = np.column_stack([middle, rows[todo, 2]])
            fine[todo] = _free(tries, RULER[0], RULER[1] + 0.025, tables, 0.010)
    return fine


@lru_cache(maxsize=16)
def _nudges(step: int) -> np.ndarray:
    return np.random.default_rng(step).normal(0, 1, (160, 3))


def ways_to(scene: dict[str, Item], surface: str, ruler: bool = False) -> tuple[float, float]:
    """The shortest ways of the four blocks to a row on a surface, seen from above: metres, and metres times weight (in small
    blocks). Every order in the row is tried, and the two sums may have different rows. With ``ruler`` its way to the row
    counts as well, a row may lie where it was, and on the bare table there has to be room to push it."""
    places, weight = np.array([scene[name].pos[:2] for name in NAMES]), weights(scene)
    middles, lengths = _orders(_edges(scene))
    length, tables = float(lengths[0]), [scene["large_stand"], scene["small_stand"]]
    along_row, brought = middles - lengths[:, None] / 2, scene["ruler"]

    def fits(rows: np.ndarray) -> np.ndarray:
        if surface != "table":
            stand = scene[surface]
            local = np.column_stack([(rows[:, :2] - np.array(stand.pos[:2])) @ stand.rotation, rows[:, 2] - stand.yaw])
            return _on_large(local, length)
        fine = _free(rows, length, BIG["size"][1], tables if ruler else [*tables, brought], 0.05)
        if ruler and fine.any():
            fine[fine] = _pushable(rows[fine], tables)
        return fine

    def cost(rows: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        along = np.stack([np.cos(np.radians(rows[:, 2])), np.sin(np.radians(rows[:, 2]))], 1)
        slots = rows[:, None, None, :2] + along_row[None, :, :, None] * along[:, None, None, :]
        off = np.linalg.norm(slots - places, axis=3)
        fetched = np.linalg.norm(rows[:, :2] - np.array(brought.pos[:2]), axis=1) if ruler else 0.0
        return off.sum(2).min(1) + fetched, (off * weight).sum(2).min(1) + fetched * brought.mass / SMALL["mass"]

    if surface == "table":
        rows = _rows_on_table()
    else:
        tries, stand = _rows_on_large(round(length, 3)), scene[surface]
        rows = np.column_stack([tries[:, :2] @ stand.rotation.T + np.array(stand.pos[:2]), tries[:, 2] + stand.yaw])
    least = []
    for which, total in enumerate(cost(rows)):  # the best row of a grid, then small steps from there
        rank, best, value = np.argsort(total), None, math.inf
        for start in range(0, len(rank), 48):
            part = rank[start : start + 48]
            if (fine := fits(rows[part])).any():
                best = rows[part[fine][0]]
                break
        if best is not None:
            value = float(cost(best[None])[which][0])
            for step, size in enumerate((1.0, 0.5, 0.25, 0.12)):
                near = best + _nudges(step) * np.array([0.015, 0.015, 8.0]) * size
                worth = cost(near)[which]
                better = np.flatnonzero(worth < value)
                if len(better) and (fine := fits(near[better])).any():
                    first = better[fine][np.argmin(worth[better[fine]])]
                    best, value = near[first], float(worth[first])
        least.append(value)
    return least[0], least[1]


def _height(scene: dict[str, Item], surface: str) -> float:
    return 0.0 if surface == "table" else plate(scene[surface])[2]


def _climbs(scene: dict[str, Item], surface: str, over: float, all_four: bool) -> tuple[float, float]:
    """What the lifts add to the ways, up and down: blocks travel ``over`` the higher of their two surfaces. One that is on the
    surface already is only pushed there, or taken up as well to be set down in line (``all_four``)."""
    ups = []
    for name in NAMES:
        a, b = _height(scene, scene[name].on), _height(scene, surface)
        ups.append(2 * (max(a, b) + over) - a - b if all_four or scene[name].on != surface else 0.0)
    return float(sum(ups)), float(np.dot(ups, weights(scene)))


def lifting(scene: dict[str, Item], surface: str, over: float = 0.03) -> float:
    """Weight times way up alone, in small blocks times metres. It is none of the ``costs``: the bare table lies lower, so by
    this it is better than the large one in seven of ten kinds of scenes."""
    ups = [
        max(_height(scene, scene[name].on), _height(scene, surface)) + over - _height(scene, scene[name].on)
        for name in NAMES
    ]
    away = [scene[name].on != surface for name in NAMES]
    return float(np.dot(np.array(ups) * away, weights(scene)))


def _rows_beside(scene: dict[str, Item], name: str, spare: float) -> np.ndarray:
    """Places of the four blocks in every row that can be built beside one of them, which stays where it is: in line with
    either pair of its sides, ``spare`` from the rim of the large table, or on the bare one within reach of a hand and 1.5 cm
    clear of what lies there."""
    block, index = scene[name], NAMES.index(name)
    (middles, lengths), found, start = _orders(_edges(scene), (0.0, 0.005, 0.010)), [], np.array(block.pos[:2])
    for turned in (block.yaw, block.yaw + 90):
        along = np.array([math.cos(math.radians(turned)), math.sin(math.radians(turned))])
        spots = start + (middles - middles[:, [index]])[..., None] * along
        centres = start + (lengths / 2 - middles[:, index])[:, None] * along
        if block.on == "table":
            fits = np.linalg.norm(spots[:, :, None] - BASES, axis=3).min(2).max(1) <= 0.60
            fixed = [scene[other] for other in ("large_stand", "small_stand", "ruler")]
            for length in np.unique(lengths):
                rows = np.flatnonzero(fits & (lengths == length))
                if len(rows):
                    places = np.column_stack([centres[rows], np.full(len(rows), turned)])
                    fits[rows] = _free(places, round(float(length), 4), BIG["size"][1], fixed, 0.015)
        else:
            stand, across = scene[block.on], np.array([-along[1], along[0]])
            corners = [
                centres + end * lengths[:, None] / 2 * along + side * BIG["size"][1] / 2 * across
                for end in (-1, 1)
                for side in (-1, 1)
            ]
            local = (np.stack(corners, 1) - np.array(stand.pos[:2])) @ stand.rotation
            fits = ((local / (np.array(plate(stand)[:2]) / 2 - spare)) ** 2).sum(2).max(1) <= 1
        found.append(spots[fits])
    return np.concatenate(found)


def _by_hand(scene: dict[str, Item], surface: str, ways, spare: float) -> tuple[int, float, float, float]:
    """What a row costs that is set down without the ruler: blocks picked up, weight picked up, way, weight times way. A block
    that stands askew has to be picked up as well, but one can stay, if a row beside it has room."""
    places, weight = np.array([scene[name].pos[:2] for name in NAMES]), weights(scene)
    picked, lifted, (way, work) = 4, float(weight.sum()), ways
    for index, name in enumerate(NAMES):
        spots = _rows_beside(scene, name, spare) if scene[name].on == surface else ()
        if len(spots):
            off = np.linalg.norm(spots - places, axis=2)
            mine = float(off.sum(1).min()), float((off * weight).sum(1).min())
            way, work = (min(way, mine[0]), min(work, mine[1])) if picked == 3 else mine
            picked, lifted = 3, min(lifted, float(weight.sum() - weight[index]))
    return picked, lifted, way, work


def costs(scene: dict[str, Item], surface: str) -> dict[str, float]:
    """Every cost of a row on a surface that a sensible person could have in mind, for a row pushed straight with the ruler or
    set down by hand. Weights in small blocks, ways in metres."""
    weight, away = weights(scene), np.array([scene[name].on != surface for name in NAMES])
    way, work = ways_to(scene, surface)
    trip, trip_work = ways_to(scene, surface, ruler=True)
    up, up_work = _climbs(scene, surface, 0.03, all_four=False)
    all_up, all_up_work = _climbs(scene, surface, 0.05, all_four=True)
    picked, lifted, hand_way, hand_work = _by_hand(
        scene, surface, (way, work), HAND_SPARE if surface == "large_stand" else 0.0
    )
    return {
        "weight": float(weight[away].sum()),
        "blocks": float(away.sum()),
        "way": way,
        "weight x way": work,
        "way with its lifts": way + up,
        "weight x way with its lifts": work + up_work,
        "way with lifts of all four": way + all_up,
        "weight x way with lifts of all four": work + all_up_work,
        "way with the ruler": trip,
        "weight x way with the ruler": trip_work,
        "by hand: grasps": float(picked),
        "by hand: weight picked up": lifted,
        "by hand: way": min(hand_way, way),
        "by hand: weight x way": min(hand_work, work),
    }


COUNTS = ("blocks", "by hand: grasps", "by hand: weight picked up")  # here a tie is enough


def against(scene: dict[str, Item]) -> list[str]:
    """The costs by which the bare table is as good as the large one or better: it has to need more weight, ways that are 2 cm
    longer and 5% more weight times way, and no less of the rest."""
    mine, other = costs(scene, "large_stand"), costs(scene, "table")
    found = []
    for name, cost in mine.items():
        if name in COUNTS:
            worse = other[name] < cost - 1e-9
        elif name == "weight":
            worse = other[name] <= cost
        elif "x way" in name:  # also with lifts, or with the ruler
            worse = other[name] < 1.05 * cost
        else:
            worse = other[name] < cost + 0.02
        if worse:
            found.append(name)
    return found


# The black tables ---------------------------------------------------------------------------------------------

BLACK = (0.008, 0.008, 0.009)  # RoboDojo's lights are strong: 0.07 looked grey
THICK = 0.006  # of the top
LEG_AT, LEG = (
    (0.51, 0.64),
    (0.0045, 0.0035),
)  # where a leg meets the top and where it stands, as shares of both half axes; radii
RIM = (0.005, 0.020)  # height of the raised edge along the sides, and at the ends, like the handles of a tray
RISES = (0.72, 0.90)  # where it goes from one to the other, as shares of half the length
OUTLINES = {  # length and depth from above, height of the top, whether it has a raised edge
    0: (0.260, 0.185, 0.078, False),
    1: (0.150, 0.078, 0.050, True),
    2: (0.140, 0.076, 0.050, True),
}
RIDGE_PIECES = 48  # of the raised edge for the simulator, each of them convex


def _loft(rings) -> tuple[np.ndarray, list[tuple]]:
    """Points and faces of a body between outlines of as many corners each, from the lowest to the highest."""
    n, last = len(rings[0]), len(rings) - 1
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n * last, n * (last + 1)))]
    for j in range(last):
        faces += [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for k in range(n)]
    return np.concatenate(rings), faces


def _level(outline: np.ndarray, z: float) -> np.ndarray:
    return np.column_stack([outline, np.full(len(outline), z)])


def rim(share):
    """Height of the raised edge at this share of half the length from the middle. A block that lies on it at one end of a row
    leans by 25 degrees as a rule, and where its neighbour holds it level it is 2 cm too high: either can be seen."""
    t = np.clip((np.abs(share) - RISES[0]) / (RISES[1] - RISES[0]), 0.0, 1.0)
    return RIM[0] + (RIM[1] - RIM[0]) * t * t * (3 - 2 * t)


def _ridge(index: int, count: int) -> np.ndarray:
    """Foot on the inside, crest and foot on the outside of the raised edge at so many angles."""
    (*outside, top, _), inside = OUTLINES[index], PLATES[f"Geometry/oval_table/{index}"][:2]
    angles = 2 * np.pi * np.arange(count) / count
    around, rings = np.stack([np.cos(angles), np.sin(angles)], axis=1) / 2, []
    for share, high in ((0.0, 0.0), (0.5, rim(np.cos(angles))), (1.0, 0.0)):
        half = (1 - share) * np.array(inside) + share * np.array(outside)
        rings.append(np.column_stack([around * half, np.broadcast_to(top + high, count)]))
    return np.stack(rings, axis=1)


def _oval_table(own, index: int):
    from pxr import Sdf, UsdShade

    length, depth, top, edged = OUTLINES[index]
    shape = own.Shape("Geometry", "oval_table", index)
    black = shape.look("black", BLACK, roughness=0.45)
    sheen = UsdShade.Shader.Get(shape.stage, "/object/Looks/black/shader").CreateInput("ior", Sdf.ValueTypeNames.Float)
    sheen.Set(1.25)  # a third of the usual one, with which the tops shone grey under these lights
    outline: Callable = lambda less: own.ring(length - 2 * less, depth - 2 * less, own.SMOOTH)  # noqa: E731
    rounded = (
        (0.0015, 0.0),
        (0.0, 0.0015),
        (0.0, THICK - 0.0008),
        (0.0008, THICK),
    )  # to the eye; level to the simulator
    shape.mesh("top_seen", *_loft([_level(outline(o), top - THICK + z) for o, z in rounded]), look=black)
    shape.prism("top_felt", own.ring(length, depth, own.HULL), THICK, (0, 0, top - THICK))
    for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        spots = [np.array([sx * share * length / 2, sy * share * depth / 2]) for share in LEG_AT[::-1]]
        for part, sides, look in (("seen", 24, black), ("felt", 8, None)):
            rings = [
                _level(own.ring(2 * r, 2 * r, sides) + spot, z)
                for r, spot, z in zip(LEG[::-1], spots, (0.0, top - THICK + 0.001))
            ]
            shape.mesh(f"leg{k}_{part}", *_loft(rings), look=look, solid=look is None)
    if edged:
        n, part = own.SMOOTH, _ridge(index, own.SMOOTH)
        faces = [
            (3 * k + a, 3 * k + b, 3 * ((k + 1) % n) + b, 3 * ((k + 1) % n) + a)
            for k in range(n)
            for a, b in ((0, 1), (1, 2), (2, 0))
        ]
        shape.mesh("ridge_seen", part.reshape(-1, 3), faces, look=black)
        part = _ridge(index, RIDGE_PIECES)
        for k in range(RIDGE_PIECES):
            points = np.concatenate([part[k], part[(k + 1) % RIDGE_PIECES]])
            shape.mesh(
                f"ridge{k:02d}_felt",
                points,
                [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (0, 3, 5, 2)],
                solid=True,
            )
    return shape


def _slices(index: int, count: int = 30) -> list[list[float]]:
    """The small table for whoever plans the way of a hand: slices along it, each as deep as it is there and as high as the
    raised edge is there, see ``touch``."""
    length, depth, top, _ = OUTLINES[index]
    ends = np.linspace(-1, 1, count + 1)
    rows = []
    for a, b in zip(ends[:-1], ends[1:]):
        near, far = sorted((abs(a), abs(b)))
        half = depth / 2 * math.sqrt(1 - near**2)
        rows.append([a * length / 2, b * length / 2, -half, half, 0.0, top + float(rim(far))])
    return [[round(float(v), 5) for v in row] for row in rows]


def own_objects() -> list[Path]:
    """The three black tables, in pieces that are convex each for the simulator."""
    from task.RoboDojo.next_gen.pilots import shapes_of_our_own as own

    found = []
    for index, (*_, edged) in OUTLINES.items():
        found.append(_oval_table(own, index).save())
        if edged:
            about = found[-1] / "metadata.json"
            about.write_text(json.dumps(json.loads(about.read_text()) | {"long": _slices(index)}, indent=1) + "\n")
    return found


def answer(items: dict[str, Item]) -> str:
    """What is right in a scene, for the evaluation log."""
    weight = {name: load / SMALL["mass"] for name, load in weight_to_move(items).items()}
    least, more = weight["large_stand"], weight["table"]
    return (
        f"Right: the row on the large black table, set straight with the ruler. It takes {least:.3g} times the weight of a small "
        f"block. Next best: the bare table, {more:.3g} times; a faultless row there gets {65 + 15 * least / more + 1e-6:.0f} points. "
        "On the small black table three blocks of a row stand flat, but not the fourth."
    )


def in_words(compiled, trace) -> list[str]:
    """What the scoring saw in an episode, for people: where the blocks ended and how straight their row is, what the ruler
    had to do, what the surface of the row took and what that cost, how much weight was carried, and which blocks fell."""
    places = ("the bare table top", "the large table", "the small table")  # as the signal "there" counts them
    counts = compiled.spec.signals["there"]["max"]
    leans = [{"tilt": {"of": name, "unsigned": True}} for name in NAMES]
    on_small = {"each": {"of": "blocks", "as": "it", "do": {"on": ["it", "small_top"]}, "reduce": "sum"}}
    wanted = ["crooked", "was_let_go", "gap_when_let_go", "pushed", "a_little_over", "weight_moved"]
    wanted += ["heavy_off", "heavy_in_line", "small_ones_over"]
    wanted += ["arms_home", "$least_weight", "$large_weight", "$table_weight", "$two_big", on_small, *counts, *leans]
    wanted += [*(f"{name}_fell" for name in NAMES), *({"held": name} for name in NAMES)]
    wanted += [*({"z": name} for name in NAMES), *({"on": [name, "small_top"]} for name in NAMES)]
    wanted += [{axis: name} for name in NAMES for axis in ("x", "y", "yaw")]
    series = compiled.series(trace, *wanted)
    last = {name: float(values[-1]) for name, values in series.items()}
    seen = lambda signal: last[repr(signal)]  # noqa: E731
    small = SMALL["mass"]
    kinds = dict(zip(NAMES, ("big", "small", "small", "big" if last["$two_big"] else "small"), strict=True))
    number = ("none", "one", "two", "three", "four")
    height = {name: seen({"z": name}) for name in NAMES}
    on_tray = {name: seen({"on": [name, "small_top"]}) > 0.5 for name in NAMES}

    stand = [round(seen(count)) for count in counts]
    most, gap = max(stand), 1000 * last["crooked"]
    where, straight = stand.index(most), last["crooked"] <= LIMIT
    if most == 4:
        said = [
            f"All four blocks stand on {places[where]}. The widest gap under a ruler laid along them is {gap:.1f} mm; "
            f"{1000 * LIMIT:.0f} mm are allowed{'' if straight else ', so the run fails'}."
        ]
        spots = np.array([[seen({axis: name}) for axis in "xy"] for name in NAMES])
        (along, across), spots = np.linalg.svd(spots - spots.mean(axis=0))[2], spots - spots.mean(axis=0)
        off = 1000 * float(np.ptp(spots @ across))
        row = math.degrees(math.atan2(along[1], along[0]))
        askew = [abs((math.degrees(seen({"yaw": name})) - row + 45) % 90 - 45) for name in NAMES]
        turned = sorted((angle for angle in askew if angle > 8), reverse=True)
        if not straight and off <= 1000 * LIMIT and turned:
            said.append(
                f"Their middles lie on one line to within {off:.1f} mm, but {number[len(turned)]} of them {'is' if len(turned) == 1 else 'are'} "
                f"turned against it by {' and '.join(f'{angle:.0f}' for angle in turned)} degrees, so the ruler meets corners instead of sides."
            )
    else:
        verb = "stands" if most == 1 else "stand"
        said = [
            f"At the end {number[most]} of the four blocks {verb} flat on one surface, {places[where]}: all four have to."
        ]
        angles = {name: math.degrees(seen(lean)) for name, lean in zip(NAMES, leans, strict=True)}
        held = sum(seen({"held": name}) > 0.5 for name in NAMES)
        leaning = [name for name, angle in angles.items() if angle > 3 and seen({"held": name}) < 0.5]
        texts = [f"a {kinds[name]} one leans by {angles[name]:.0f} degrees" for name in leaning]
        texts += [f"{number[held]} {'is' if held == 1 else 'are'} in a hand"] if held else []
        rest = [name for name in NAMES if name not in leaning and seen({"held": name}) < 0.5]
        propped = sum(0.004 <= height[name] - PLATES[SMALL_TABLE[1]][2] < 0.026 for name in rest if on_tray[name])
        for count, what in (
            (sum(stand) - most, "on another surface"),
            (propped, "on the raised edge of the small table"),
            (4 - sum(stand) - len(leaning) - held - propped, "on another block"),
        ):
            texts += [f"{number[count]} {'stands' if count == 1 else 'stand'} {what}"] if count > 0 else []
        said += [f"{', '.join(texts).capitalize()}."] if texts else []
    if last["was_let_go"] and last["pushed"]:
        before = 1000 * last["gap_when_let_go"]
        said.append(f"It was {before:.1f} mm when the last block was let go, before the ruler touched the row.")
    if most == 4 and straight and last["arms_home"] < 0.5:
        said.append("An arm is still out over the table: that alone fails the run.")

    card = compiled.run(trace).scorecard
    if card.success and last["pushed"] and last["a_little_over"] < 0.95:
        share = f"{100 * last['a_little_over']:.0f}% of the points for that"
        if last["heavy_in_line"] < last["small_ones_over"]:
            said.append(
                f"When the ruler came, one big block stood {100 * last['heavy_off']:.1f} cm nearer to it than the other: {share}."
            )
        else:
            said.append(
                f"When the ruler came, the small blocks did not stand a little over the line of the big ones: {share}."
            )
        begins = int(np.argmax(series["pushed"] > 0.5))
        free = np.all([series[repr({"held": name})][:begins] < 0.5 for name in NAMES], axis=0)
        ready = begins - int(np.argmax(~free[::-1])) if free.any() and not free.all() else 0
        moved_on = {
            name: math.dist(*(np.asarray(trace.pos[name])[step][:2] for step in (ready, begins))) for name in NAMES
        }
        shoved = max(moved_on, key=moved_on.get)
        if moved_on[shoved] > 0.005:
            said.append(
                f"Before that a {kinds[shoved]} block had been shoved by {1000 * moved_on[shoved]:.0f} mm, after the last block was let go."
            )
    least, moved = last["$least_weight"], last["weight_moved"]
    here = (last["$table_weight"], last["$large_weight"], math.inf)[where]
    if most == 4 and here > least + 1e-6 and card.success:
        plan, economy = (100 * card.weights[name] for name in ("plan", "economy"))
        lost = economy * (min(1.0, here / moved) - card.axes["economy"])
        said.append(
            f"From this start the row on {places[where]} takes at least as much weight as {here / small:.3g} small blocks, on "
            f"{places[1 - where]} {least / small:.3g}. That cost the {plan:.0f} points of Plan and {lost:.1f} of Economy. The run "
            f"got {card.total:.1f}. It would be {card.total + plan * least / here:.1f} if Plan were paid in proportion to these "
            f"weights, and {card.total + plan + lost:.1f} if the place did not count."
        )
    carried = "No weight" if moved < 0.001 else f"As much weight as {moved / small:.3g} small blocks"
    enough = "the least" if abs(moved - least) < 0.001 else f"{least / small:.3g} is the least"
    said.append(f"{carried} was carried to another surface, {enough} that a row takes here.")
    there = series[repr(on_small)]
    if there.max() > there[0] + 0.5:
        said.append(
            f"Up to {number[round(float(there.max()))]} blocks were on the small table on the way, which is too short for the row."
        )
    falls = {name: 100 * last[f"{name}_fell"] for name in NAMES if last[f"{name}_fell"] > FALL}
    if falls:
        texts = ", ".join(f"a {kinds[name]} block {way:.1f} cm" for name, way in falls.items())
        said.append(f"Fell without a hand: {texts}. More than {100 * FALL:.1f} cm costs points.")
    return said


TITLE = "Align"
# What a reader of the blind round is told that the things are. Names that say nothing by themselves are dealt out anew for
# every scene: a fixed order could give an order away.
NEUTRAL = {
    "large_stand": "table 1 (small and black, on four legs, an ellipse seen from above, fixed to the big table; the size is that of its flat top, and its height)",
    "small_stand": "table 2 (small and black, on four legs, an ellipse seen from above, fixed to the big table; the size is that of its outline. Its flat top lies 5.0 cm above the big table, inside a thin raised edge that is 3 mm wide and 5 mm high along the sides, 4.5 mm wide and 2 cm high at both ends)",
    "big0": "block 1",
    "small0": "block 2",
    "small1": "block 3",
    "fourth": "block 4",
    "ruler": "ruler (a long bar with a triangular cross-section)",
}
ALIKE = [("big0", "small0", "small1", "fourth")]
