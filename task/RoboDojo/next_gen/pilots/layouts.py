"""The start scene of a pilot for any seed, and the layout file Isaac Sim loads it from.

    python -m task.RoboDojo.next_gen.pilots.layouts align_blocks_tri_plane --seeds 0-9

``scenes.py`` holds the drafts shown in the deck. This module replaces it pilot by pilot: positions are drawn
from the ranges in ``docs/pilots/<pilot>/design.md`` and rejected until every clearance holds, so whatever is
claimed about a scene can be checked over all seeds instead of on one drawing (``claims.py``).

Lengths are metres in the frame of RoboDojo's saved scenes: x to the right, y away from the robot, z up from the
table top. The arms stand at y = -0.45; the centre of the table is at y = -0.05, not at the origin.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass, field, replace
from functools import lru_cache, partial
from itertools import combinations, islice, permutations, product
import json
import math
from pathlib import Path
import zlib

import numpy as np

from kata import geometry as geo
from kata.geometry import ellipse_distance

ROOT = Path(__file__).resolve().parents[4]
OUTPUT = ROOT / "task/RoboDojo/layouts/arx_x5"
TABLE_TOP = 0.765
FRAMES = json.loads(Path(__file__).with_name("asset_frames.json").read_text(encoding="utf-8"))


def rest_scale(asset: str, scale) -> np.ndarray:
    """Scale along the axes of the resting asset, for a scale along its own axes (they differ by right angles)."""
    w, x, y, z = FRAMES[asset]["rotation"]
    turn = [
        [1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
        [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
        [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)],
    ]
    return np.abs(np.array(turn)).round(3) @ np.array(scale, dtype=float)


@dataclass
class Item:
    """One object. ``pos`` is the centre of its footprint at the height of its underside."""

    name: str
    asset: str  # Kind/category/index
    size: tuple[float, float, float]
    pos: tuple[float, float, float]
    yaw: float = 0.0  # degrees
    mass: float | None = None
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0)
    on: str = "table"
    visual: dict = field(default_factory=dict)
    outline: str = "box"  # "box", "disc", "ellipse", or "t" for a T whose bar is at the -x end
    value: int | None = None  # what the instruction says it is worth

    @property
    def rotation(self) -> np.ndarray:
        c, s = math.cos(math.radians(self.yaw)), math.sin(math.radians(self.yaw))
        return np.array([[c, -s], [s, c]])

    @property
    def corners(self) -> np.ndarray:
        half = np.array(self.size[:2]) / 2
        return np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * half @ self.rotation.T + np.array(self.pos[:2])

    @property
    def parts(self) -> list[np.ndarray]:
        """Convex polygons that make up the footprint."""
        if self.outline == "box":
            return [self.corners]
        if self.outline == "disc":
            angles = np.radians(np.arange(0, 360, 20))
            radius = max(self.size[:2]) / 2
            return [np.array(self.pos[:2]) + radius * np.stack([np.cos(angles), np.sin(angles)], axis=1)]
        if self.outline == "ellipse":  # with the 32 sides of the mat it is made from
            angles = np.radians(np.arange(32) * 11.25)
            rim = np.array(self.size[:2]) / 2 * np.stack([np.cos(angles), np.sin(angles)], axis=1)
            return [np.array(self.pos[:2]) + rim @ self.rotation.T]
        return [
            np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]]) @ self.rotation.T + np.array(self.pos[:2])
            for x0, x1, y0, y1 in rectangles(self)
        ]

    @property
    def top(self) -> float:
        return self.pos[2] + self.size[2]


# Plane geometry -------------------------------------------------------------------------------------------


def _segment_distance(p, a, b) -> float:
    t = np.clip(np.dot(p - a, b - a) / max(np.dot(b - a, b - a), 1e-12), 0.0, 1.0)
    return float(np.linalg.norm(p - a - t * (b - a)))


def overlap(first: np.ndarray, second: np.ndarray) -> bool:
    """Whether two convex polygons intersect (separating axes)."""
    for polygon in (first, second):
        edges = np.roll(polygon, -1, axis=0) - polygon
        for normal in np.stack([-edges[:, 1], edges[:, 0]], axis=1):
            a, b = first @ normal, second @ normal
            if a.max() < b.min() or b.max() < a.min():
                return False
    return True


def gap(first: np.ndarray, second: np.ndarray) -> float:
    """Free distance between two convex polygons, 0 if they touch or overlap."""
    if overlap(first, second):
        return 0.0
    least = math.inf
    for points, polygon in ((first, second), (second, first)):
        edges = np.roll(polygon, -1, axis=0) - polygon
        away = points[:, None] - polygon[None]
        share = np.clip((away * edges).sum(-1) / np.maximum((edges * edges).sum(-1), 1e-12), 0.0, 1.0)
        off = away - share[..., None] * edges
        least = min(least, float((off * off).sum(-1).min()))
    return math.sqrt(least)


def clear(first: Item, second: Item) -> float:
    """Free distance between two footprints of any outline."""
    return min(gap(a, b) for a in first.parts for b in second.parts)


def inset(item: Item, surface: Item) -> float:
    """How far the footprint of ``item`` stays inside the edges of ``surface`` (negative if it sticks out)."""
    local = (item.corners - np.array(surface.pos[:2])) @ surface.rotation
    if surface.outline == "ellipse":
        return -float(ellipse_distance(local, np.array(surface.size[:2]) / 2).max())
    return float((np.array(surface.size[:2]) / 2 - np.abs(local)).min())


def heading(first: float, second: float = 0.0) -> float:
    """Angle in degrees between two headings, 0 to 180."""
    return abs((first - second + 180.0) % 360.0 - 180.0)


def turn(first: float, second: float = 0.0) -> float:
    """Angle in degrees between the sides of two rectangles, 0 to 45."""
    angle = abs(first - second) % 90.0
    return min(angle, 90.0 - angle)


def lying(name: str, asset: str, pos, yaw: float = 0.0, *, scale=(1.0, 1.0, 1.0), **extra) -> Item:
    """An item with the measured size of its asset, resting the way ``asset_frames.json`` says."""
    size = tuple(float(v) for v in np.array(FRAMES[asset]["size"]) * rest_scale(asset, scale))
    return Item(name, asset, size, (*pos[:2], pos[2] if len(pos) > 2 else 0.0), yaw % 360, scale=scale, **extra)


class Retry(Exception):
    """This draw violates a clearance; draw again."""


def need(condition: bool) -> None:
    if not condition:
        raise Retry


def draw(make: Callable, tries: int = 400):
    """Draw one part of a scene until it satisfies its clearances."""
    for _ in range(tries):
        try:
            return make()
        except Retry:
            continue
    raise Retry


def either_way(rng, low: float, high: float) -> float:
    return float(rng.uniform(low, high) * rng.choice([-1.0, 1.0]))


# align_blocks_tri_plane -----------------------------------------------------------------------------------

# Both stands are ellipses, so that no edge can serve as a ruler: the round mat of RoboDojo (8 cm across, 5 mm thick)
# scaled to about the area of the laptop stand and of the smaller one that were there before. They are rounder than
# those were long: along the flat side of an ellipse 35 cm long and 14 deep, a row would still be nearly straight.
STAND_ASSET = "Geometry/cube_cushion/1"
STAND_COLOR = [0.07, 0.075, 0.085]
LARGE_STAND = (0.260, 0.185, 0.078)
SMALL_STAND = ((0.195, 0.205), 0.110, 0.050)  # length, depth, height: lower, so no row runs over both stands
STAND_GAP = 0.10
BIG = {"asset": "Rigid/block/7", "size": (0.04, 0.04, 0.04), "mass": 0.30}
SMALL = {"asset": "Rigid/block/20", "size": (0.03, 0.03, 0.03), "mass": 0.15}
BLOCK = {"big0": BIG, "big1": BIG, "small0": SMALL, "small1": SMALL}
ROW = 0.14  # length of the four blocks shoulder to shoulder
HAND_SPARE = 0.005  # room between a row that is set down by hand and the rim of the best stand
RULER = (0.55, 0.027, 0.020)
# What starts where: on one stand, on the other one, on the table. The first stand is the surface that needs the least. In
# half of the scenes both stands hold two blocks: two have to come either way, and only their weight tells. In the other
# half two blocks have to come instead of three, and less weight.
ALIGN_KINDS = (
    (("big0", "big1"), ("small0", "small1"), None),
    (("big0", "big1"), ("small0",), "small1"),
    (("big0", "big1"), ("small0", "small1"), None),
    (("big0", "small0"), ("big1",), "small1"),
)


def ellipse(name: str, size, x: float, y: float, yaw: float) -> Item:
    """A stand: the round mat, stretched."""
    scale = tuple(float(v) for v in np.array(size) / FRAMES[STAND_ASSET]["size"])
    size = tuple(float(v) for v in size)
    return Item(
        name, STAND_ASSET, size, (x, y, 0.0), yaw, scale=scale, visual={"color": STAND_COLOR}, outline="ellipse"
    )


def across_stand(first: Item, second: Item, stand: Item) -> float:
    """Degrees between the line through two blocks and the long axis of their stand, along which a row has the most
    room."""
    x, y = np.array(second.pos[:2]) - np.array(first.pos[:2])
    return abs((math.degrees(math.atan2(y, x)) - stand.yaw + 90) % 180 - 90)


def weight_to_move(scene: dict[str, Item]) -> dict[str, float]:
    """Kilograms that are not yet on each surface."""
    return {
        surface: round(sum(scene[name].mass for name in BLOCK if scene[name].on != surface), 3)
        for surface in ("table", "large_stand", "small_stand")
    }


def blocks_to_move(scene: dict[str, Item]) -> dict[str, int]:
    """How many blocks are not yet on each surface."""
    return {
        surface: sum(scene[name].on != surface for name in BLOCK) for surface in ("table", "large_stand", "small_stand")
    }


def best_surface(scene: dict[str, Item]) -> str:
    """The surface that needs the least: fewest blocks, least weight and, see ``align``, the shortest ways."""
    return min(weight := weight_to_move(scene), key=weight.__getitem__)


def rows_on(scene: dict[str, Item], surface: str):
    """Places (middle, heading) for a row on a surface: anywhere on a stand, or on the table within reach of both
    arms, where fingers and a ruler have 5 cm around it."""
    if surface == "table":
        return _table_rows()
    stand, (corners, tries) = scene[surface], _stand_rows()
    fits = ellipse_distance(corners.reshape(-1, 2), np.array(stand.size[:2]) / 2).reshape(-1, 4).max(axis=1) <= 0
    rotation, middle = stand.rotation, np.array(stand.pos[:2])
    return np.array([(*(rotation @ tries[i][:2] + middle), tries[i][2] + stand.yaw) for i in np.flatnonzero(fits)])


@lru_cache
def _stand_rows() -> tuple[np.ndarray, np.ndarray]:
    """Rows to try on a stand, in its own frame: their corners, and middle and heading."""
    corners, tries = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * (ROW / 2, BIG["size"][1] / 2), []
    spots = np.stack(np.meshgrid(*[np.arange(-0.05, 0.051, 0.025)] * 2), axis=-1).reshape(-1, 2)
    for turned in range(0, 180, 15):
        c, s = math.cos(math.radians(turned)), math.sin(math.radians(turned))
        tries += [(corners @ np.array([[c, s], [-s, c]]) + spot, (*spot, turned)) for spot in spots]
    return np.array([where for where, _ in tries]), np.array([row for _, row in tries])


@lru_cache
def _table_rows() -> np.ndarray:
    spots = np.stack(np.meshgrid(np.arange(-0.30, 0.31, 0.03), np.arange(-0.33, 0.10, 0.03)), axis=-1).reshape(-1, 2)
    return np.array([(x, y, turned) for x, y in spots for turned in range(0, 180, 30)])


@lru_cache(maxsize=16)
def _room_beside(pos: tuple, yaw: float, size: tuple, outline: str) -> list[bool | None]:
    """For every row on the table, whether a thing that stands there leaves it 5 cm; None where only a closer look tells."""
    rows, parts = _table_rows(), Item("", "", size, pos, yaw, outline=outline).parts
    away = np.min([_distance_to(rows[:, :2], polygon) for polygon in parts], axis=0)
    # A row reaches 2 cm from its middle in every direction, and nowhere further than half its diagonal.
    return [
        False if d < 0.05 + 0.02 - 1e-6 else True if d > 0.05 + math.hypot(ROW, 0.04) / 2 + 1e-6 else None for d in away
    ]


def _distance_to(points: np.ndarray, polygon: np.ndarray) -> np.ndarray:
    """Distance of points to a convex polygon, 0 inside."""
    edges = np.roll(polygon, -1, axis=0) - polygon
    away = points[:, None] - polygon[None]
    side = edges[:, 0] * away[..., 1] - edges[:, 1] * away[..., 0]
    share = np.clip((away * edges).sum(-1) / (edges * edges).sum(-1), 0.0, 1.0)
    off = np.linalg.norm(away - share[..., None] * edges, axis=2).min(axis=1)
    return np.where((side >= 0).all(axis=1) | (side <= 0).all(axis=1), 0.0, off)


def _free_on_table(scene: dict[str, Item], index: int, names: tuple[str, ...]) -> bool:
    """Whether row ``index`` of those on the table has 5 cm of room around it."""
    x, y, turned = _table_rows()[index]
    for thing in (scene[name] for name in names):
        known = _room_beside(
            tuple(map(float, thing.pos)), float(thing.yaw), tuple(map(float, thing.size)), thing.outline
        )
        if known[index] is None:
            known[index] = clear(Item("row", "", (ROW, 0.04, 0.03), (x, y, 0.0), turned), thing) >= 0.05
        if not known[index]:
            return False
    return True


def ways_to(scene: dict[str, Item], surface: str, ruler: bool = False) -> tuple[float, float]:
    """The shortest ways of the four blocks to a row on a surface, seen from above: metres, and metres times weight (a
    small block counts as 1). Every order in the row is tried, and the two sums may have different rows. With ``ruler`` its
    way to the middle of the row counts as well, and a row may lie where it was."""
    edges, places = np.array([BLOCK[name]["size"][0] for name in BLOCK]), np.array([scene[n].pos[:2] for n in BLOCK])
    weights = np.array([BLOCK[name]["mass"] for name in BLOCK]) / SMALL["mass"]
    orders = []
    for order in permutations(range(4)):
        ends = np.cumsum(edges[list(order)])
        spots = np.empty(4)
        spots[list(order)] = ends - edges[list(order)] / 2 - ROW / 2
        orders.append(spots)
    rows = rows_on(scene, surface)
    along = np.stack([np.cos(np.radians(rows[:, 2])), np.sin(np.radians(rows[:, 2]))], axis=1)
    slots = rows[:, None, None, :2] + np.array(orders)[None, :, :, None] * along[:, None, None, :]
    distance = np.linalg.norm(slots - places, axis=3)
    fetched = np.linalg.norm(rows[:, :2] - scene["ruler"].pos[:2], axis=1) if ruler else np.zeros(len(rows))
    way = distance.sum(axis=2).min(axis=1) + fetched
    work = (distance * weights).sum(axis=2).min(axis=1) + fetched * scene["ruler"].mass / SMALL["mass"]
    fixed = ("large_stand", "small_stand") if ruler else ("large_stand", "small_stand", "ruler")
    least = []
    for total in (way, work):
        for index in np.argsort(total):
            if surface != "table" or _free_on_table(scene, index, fixed):
                least.append(float(total[index]))
                break
    return least[0], least[1]


@lru_cache
def _orders() -> tuple[np.ndarray, np.ndarray]:
    """Where the middles of the four blocks lie along a row, from its end, and how long it is: every order, with nothing,
    5 mm or 1 cm between neighbours."""
    edges, middles, lengths = np.array([BLOCK[name]["size"][0] for name in BLOCK]), [], []
    for order in map(list, permutations(range(4))):
        for free in (0.0, 0.005, 0.010):
            ends = np.cumsum(edges[order] + free) - free
            spots = np.empty(4)
            spots[order] = ends - edges[order] / 2
            middles.append(spots)
            lengths.append(ends[-1])
    return np.array(middles), np.array(lengths)


def rows_beside(scene: dict[str, Item], name: str, spare: float = 0.0) -> np.ndarray:
    """Places of the four blocks in every row that can be built beside one of them, which stays where it is: in line with
    either pair of its sides, on the surface it stands on, ``spare`` from the rim of a stand, or on the table within reach of
    a hand and 1.5 cm clear of what lies there."""
    block, (middles, lengths) = scene[name], _orders()
    mine, found = list(BLOCK).index(name), []
    start = np.array(block.pos[:2])
    for turned in (block.yaw, block.yaw + 90):
        along = np.array([math.cos(math.radians(turned)), math.sin(math.radians(turned))])
        spots = start + (middles - middles[:, [mine]])[..., None] * along
        centres = start + (lengths / 2 - middles[:, mine])[:, None] * along
        if block.on == "table":
            fixed = [scene[other] for other in ("large_stand", "small_stand", "ruler")]
            near = np.linalg.norm(spots[:, :, None] - np.array([[-0.30, -0.45], [0.30, -0.45]]), axis=3).min(axis=2)
            fits, known = near.max(axis=1) <= 0.60, {}
            for index in np.flatnonzero(fits):
                key = (round(float(lengths[index]), 4), round(float(middles[index, mine]), 4))
                if key not in known:
                    row = Item("row", "", (key[0], 0.04, 0.03), (*centres[index], 0.0), turned)
                    known[key] = all(clear(row, other) >= 0.015 for other in fixed)
                fits[index] = known[key]
        else:
            stand, across = scene[block.on], np.array([-along[1], along[0]])
            corners = [
                centres + end * lengths[:, None] / 2 * along + side * BIG["size"][1] / 2 * across
                for end in (-1, 1)
                for side in (-1, 1)
            ]
            local = (np.stack(corners, axis=1) - np.array(stand.pos[:2])) @ stand.rotation
            fits = ((local / (np.array(stand.size[:2]) / 2 - spare)) ** 2).sum(axis=2).max(axis=1) <= 1
        found.append(spots[fits])
    return np.concatenate(found)


def by_hand(scene: dict[str, Item], surface: str, spare: float = 0.0) -> tuple[int, float, float, float]:
    """What a row costs that is set down block by block, without the ruler: blocks picked up, kilograms lifted, metres
    carried, and metres times weight (a small block counts as 1). Each is the least that any row needs. One block of the
    surface can stay if a row beside it has room; without one all four have to be picked up."""
    places, mass = np.array([scene[n].pos[:2] for n in BLOCK]), np.array([BLOCK[n]["mass"] for n in BLOCK])
    way, work = ways_to(scene, surface)
    picked, lifted = 4, float(mass.sum())
    for index, name in enumerate(BLOCK):
        spots = rows_beside(scene, name, spare) if scene[name].on == surface else ()
        if len(spots):
            ways = np.linalg.norm(spots - places, axis=2)
            anchored = float(ways.sum(axis=1).min()), float((ways * mass / SMALL["mass"]).sum(axis=1).min())
            way, work = (min(way, anchored[0]), min(work, anchored[1])) if picked == 3 else anchored
            picked, lifted = 3, min(lifted, float(mass.sum() - mass[index]))
    return picked, round(lifted, 3), way, work


def nothing_beats(scene: dict[str, Item], surface: str) -> bool:
    """Whether a surface wins by every cost a sensible person could have in mind, for a row that is pushed straight with the
    ruler, whether or not its way counts, and for one that is set down by hand: weight, distance and work (weight times
    distance), while none needs fewer blocks moved or picked up."""
    weight, count = weight_to_move(scene), blocks_to_move(scene)
    others = [name for name in weight if name != surface]
    if any(weight[name] <= weight[surface] or count[name] < count[surface] for name in others):
        return False
    way, work = ways_to(scene, surface)
    there = {name: ways_to(scene, name) for name in others}
    if any(there[name][0] < way + 0.02 or there[name][1] < 1.05 * work for name in others):
        return False
    way, work = ways_to(scene, surface, ruler=True)
    for name in others:
        rival = ways_to(scene, name, ruler=True)
        if rival[0] < way + 0.02 or rival[1] < 1.05 * work:
            return False
    picked, lifted, way, work = by_hand(scene, surface, HAND_SPARE)
    for name in others:
        rival = by_hand(scene, name)
        if rival[0] < picked or rival[1] < lifted:
            return False
        if min(rival[2], there[name][0]) < way + 0.02 or min(rival[3], there[name][1]) < 1.05 * work:
            return False
    return True


def align(rng: np.random.Generator, share: float) -> list[Item]:
    kinds = 2 * len(ALIGN_KINDS)
    index = min(int(share * kinds), kinds - 1)
    rest = share * kinds - index
    there, elsewhere, loose = ALIGN_KINDS[index // 2]
    starts = dict(zip(("large_stand", "small_stand"), (there, elsewhere) if index % 2 else (elsewhere, there)))

    def stands() -> dict[str, Item]:
        length, depth, height = SMALL_STAND
        large = ellipse(
            "large_stand",
            LARGE_STAND,
            0.130 + rng.uniform(-0.015, 0.015),
            -0.10 + rng.uniform(-0.015, 0.015),
            either_way(rng, 5, 20),
        )
        small = ellipse(
            "small_stand",
            (round(float(rng.uniform(*length)), 4), depth, height),
            -0.205 + rng.uniform(-0.015, 0.015),
            -0.115 + rng.uniform(-0.02, 0.02),
            either_way(rng, 5, 20),
        )
        need(turn(large.yaw, small.yaw) >= 8 and clear(large, small) >= STAND_GAP)
        return {"large_stand": large, "small_stand": small}

    placed = draw(stands)

    def ruler() -> Item:
        """Lies along the depth of the table, across every row that is quick to make, beside one of the stands: the best
        one where both hold two blocks, or its way would speak for the other one, else either."""
        beside_large = bool(index % 2) == (loose is None or rest < 0.5)
        x = 0.400 if beside_large else -0.400
        spot = (x + rng.uniform(-0.01, 0.01), -0.085 + rng.uniform(-0.015, 0.015), 0.0)
        item = Item("ruler", "Rigid/triangular_prism/0", RULER, spot, 90 + either_way(rng, 3, 8), mass=0.06)
        need(all(clear(item, stand) >= 0.090 for stand in placed.values()))  # room for the hand beside it
        return item

    placed["ruler"] = draw(ruler)

    def standing(surface: Item, names: tuple[str, ...]) -> list[Item]:
        """One or two blocks anywhere on a stand, with room for fingers between them, neither parallel to each other or to
        the table nor lined up with the stand. On the best stand the first one, a big one, can stay where it is when a row is set down by
        hand; otherwise that would take four grasps there and three on the table."""
        found: list[Item] = []

        def one(name: str) -> Item:
            radius = np.sqrt(rng.uniform(0, 1))
            angle = rng.uniform(0, 2 * math.pi)
            # Its middle is at least 1 cm and half its edge from the rim, so further out no draw could hold.
            half = (np.array(surface.size[:2]) / 2 - 0.010 - BLOCK[name]["size"][0] / 2) * radius
            x, y = surface.rotation @ (half * (math.cos(angle), math.sin(angle))) + np.array(surface.pos[:2])
            block = Item(name, pos=(x, y, surface.top), yaw=float(rng.uniform(0, 360)), on=surface.name, **BLOCK[name])
            need(turn(block.yaw) >= 5)
            local = (
                block.corners - np.array(surface.pos[:2])
            ) @ surface.rotation  # a quick look first: most draws end here
            need(((local / (np.array(surface.size[:2]) / 2 - 0.010)) ** 2).sum(axis=1).max() <= 1)
            need(all(turn(block.yaw, other.yaw) >= 12 and across_stand(block, other, surface) >= 10 for other in found))
            need(inset(block, surface) >= 0.010 and all(clear(block, other) >= 0.020 for other in found))
            if names is there and not found:
                need(len(rows_beside({name: block, surface.name: surface}, name, HAND_SPARE)) > 0)
            return block

        for name in names:
            found.append(draw(partial(one, name), 100))
        return found

    def lying_on_table(raised: list[Item]) -> Item:
        """Behind the gap between the stands or in front of it, far enough off the way from one to the other that a row
        beside this block takes longer ways than one on the best stand."""
        spot = (rng.uniform(-0.12, 0.02), rng.uniform(*((0.00, 0.08) if behind else (-0.32, -0.22))), 0.0)
        from task.RoboDojo.next_gen.pilots.moves import within_grasp

        block = Item(loose, pos=spot, yaw=float(rng.uniform(0, 360)), **BLOCK[loose])
        need(turn(block.yaw) >= 5 and min(clear(block, other) for other in placed.values()) >= 0.030)
        need(within_grasp(block, placed.values()))
        need(all(out_of_line(block, *two) >= 0.012 for two in combinations(raised, 2)))
        return block

    def blocks() -> list[Item]:
        found = [
            block for name, names in starts.items() for block in draw(partial(standing, placed[name], names), 4000)
        ]
        # No three blocks happen to be in line already.
        need(all(out_of_line(*three) >= 0.012 for three in combinations(found, 3)))
        return found

    raised, behind = draw(blocks, 20), rng.random() < 0.5
    items = [*placed.values(), *raised, *([draw(partial(lying_on_table, raised))] if loose else [])]
    scene = {item.name: item for item in items}
    need(nothing_beats(scene, best_surface(scene)))
    if rng.random() < 0.5:  # neither arm is favoured
        for item in items:
            item.pos = (-item.pos[0], *item.pos[1:])
            item.yaw = (180.0 - item.yaw) % 360
    return items


# push_T_two_targets ---------------------------------------------------------------------------------------

T_SCALE = {"small": 1.0, "medium": 1.3, "big": 1.6}
TEES = ("t_big", "t_medium", "t_small")
RED, SLATE = [0.75, 0.05, 0.05], [0.10, 0.17, 0.33]
# The rectangles [x0, x1, y0, y1] that make up a block and a red shape of scale 1, bar and stem, measured on the meshes.
T_BLOCK = ((-0.04, -0.02, -0.03, 0.03), (-0.02, 0.04, -0.01, 0.01))
T_RED = ((-0.042, -0.022, -0.034, 0.034), (-0.022, 0.042, -0.01, 0.01))
# The kinds of scene: share of the scenes, scale of the big red shape along its stem and across it, the same for the
# small one, block that starts across the small one, best pair (for the big shape, for the small one), and what is asked of
# them besides. The blocks are scaled evenly, the red shapes are not: some are long and slim, some short and wide. So no
# block fits any of them, and no single measure of them tells which two blocks leave the least unmatched area:
# - "alike": the red shapes are about equally big, and their proportions decide which of them gets the big block. The other
#   one is short and wide or long and slim. In half of these scenes the big block belongs on the smaller shape.
# - "greedy": the big block fits the smaller shape better than any block fits any shape, but then nothing is left that
#   fits the bigger one, where it belongs. The smaller one also looks more like a block, and in half of these scenes it is
#   the longer one.
_BIG, _MEDIUM = ((1.54, 1.80), (1.50, 1.80)), ((1.48, 1.72), (1.42, 1.70))  # shapes on which the big block looks right
_WIDE, _FLAT = ((1.22, 1.36), (1.94, 2.20)), ((1.22, 1.34), (1.68, 2.12))  # on which the medium one does nearly as well
_LONG, _SLIM = ((2.04, 2.36), (1.20, 1.29)), ((1.78, 2.30), (1.23, 1.31))  # and here, too
_GREEDY = ((1.56, 1.84), (1.62, 1.96)), ((1.32, 1.62), (1.30, 1.68))
_GREEDY_WIDE = ((1.48, 1.72), (1.86, 2.32)), ((1.55, 2.02), (1.24, 1.32))
PUSH_KINDS = (
    (0.10, _WIDE, _MEDIUM, "medium", ("medium", "big"), "alike"),
    (0.08, _WIDE, _MEDIUM, "big", ("medium", "big"), "alike"),
    (0.06, _LONG, _MEDIUM, "medium", ("medium", "big"), "alike"),
    (0.06, _LONG, _MEDIUM, "big", ("medium", "big"), "alike"),
    (0.08, _BIG, _FLAT, "big", ("big", "medium"), "alike"),
    (0.08, _BIG, _FLAT, "medium", ("big", "medium"), "alike"),
    (0.06, _BIG, _SLIM, "big", ("big", "medium"), "alike"),
    (0.06, _BIG, _SLIM, "medium", ("big", "medium"), "alike"),
    (0.07, *_GREEDY, "big", ("big", "medium"), "greedy"),
    (0.07, *_GREEDY, "medium", ("big", "medium"), "greedy"),
    (0.07, *_GREEDY_WIDE, "big", ("big", "medium"), "greedy"),
    (0.07, *_GREEDY_WIDE, "medium", ("big", "medium"), "greedy"),
    (0.07, ((1.50, 1.95), (1.42, 1.72)), ((0.78, 0.96), (0.76, 0.94)), "medium", ("big", "small"), None),
    (0.07, ((1.04, 1.32), (0.94, 1.22)), ((0.74, 0.96), (0.66, 0.90)), "medium", ("medium", "small"), None),
)
NEXT_PAIR = 0.0015  # m2 that any other pair leaves more than the best one, at least


def tee(kind: str, name: str, x: float, y: float, yaw: float) -> Item:
    s = T_SCALE[kind]
    return Item(
        name,
        "Rigid/t/0",
        (0.08 * s, 0.06 * s, 0.015),
        (x, y, 0.0),
        yaw % 360,
        mass=round(0.35 * s * s, 3),
        scale=(s, s, 1.0),
        visual={"color": SLATE},
        outline="t",
    )


def pad(scale: tuple[float, float], name: str, x: float, y: float, yaw: float) -> Item:
    """A red shape, scaled along its stem and across it."""
    return Item(
        name,
        "Geometry/t_cushion/0",
        (0.084 * scale[0], 0.068 * scale[1], 0.0001),
        (x, y, 0.0),
        yaw % 360,
        scale=(*scale, 1.0),
        visual={"color": RED},
        outline="t",
    )


def rectangles(item: Item) -> list[list[float]]:
    """Bar and stem of a T block or of a red T shape, in its own frame."""
    shape = T_RED if item.asset == "Geometry/t_cushion/0" else T_BLOCK
    sx, sy = item.scale[:2]
    return [[round(x0 * sx, 6), round(x1 * sx, 6), round(y0 * sy, 6), round(y1 * sy, 6)] for x0, x1, y0, y1 in shape]


def flat_area(rects) -> float:
    return sum((x1 - x0) * (y1 - y0) for x0, x1, y0, y1 in rects)


@lru_cache(maxsize=4096)
def best_fit(kind: str, scale: tuple[float, float]) -> tuple[float, float]:
    """A block of that size laid on a red shape of that scale as well as it goes: the area that stays unmatched (m2),
    and how far the block's middle is from the red shape's then, along its stem. Both point the same way: no other
    heading matches better (``claims.py`` tries them)."""
    block = [[v * T_SCALE[kind] for v in rect] for rect in T_BLOCK]
    red = [[x0 * scale[0], x1 * scale[0], y0 * scale[1], y1 * scale[1]] for x0, x1, y0, y1 in T_RED]
    shift, shared = geo.best_shift(block, red)
    return flat_area(block) + flat_area(red) - 2 * shared, shift


def quarter_turns(rects) -> list[np.ndarray]:
    """Upright rectangles, turned into each of the four directions in which they stay upright."""
    turned = [np.asarray(rects, dtype=float)]
    for _ in range(3):
        x0, x1, y0, y1 = turned[-1].T
        turned.append(np.stack([-y1, -y0, x0, x1], axis=1))
    return turned


def shared_area(block, rects, xs, ys) -> np.ndarray:
    """How much of ``rects`` a block covers, for every way to shift it by one of ``xs`` and one of ``ys``."""
    laps = np.zeros((len(xs), len(ys)))
    for (x0, x1, y0, y1), (u0, u1, v0, v1) in product(block, rects):
        along = np.minimum(x1 + xs, u1) - np.maximum(x0 + xs, u0)
        across = np.minimum(y1 + ys, v1) - np.maximum(y0 + ys, v0)
        laps += np.outer(np.maximum(along, 0.0), np.maximum(across, 0.0))
    return laps


def where_edges_meet(block, rects) -> tuple[np.ndarray, np.ndarray]:
    """The shifts, along x and along y, at which an edge of a block comes to lie on one of ``rects``."""
    found = (np.subtract.outer(rects[:, part], block[:, part]) for part in (slice(0, 2), slice(2, 4)))
    return tuple(np.unique(np.round(shifts, 9)) for shifts in found)


@lru_cache(maxsize=4096)
def best_fit_of_two(kinds: tuple[str, str], scale: tuple[float, float]) -> tuple[float, tuple, tuple]:
    """The least area (m2) that stays unmatched on a red shape of that scale if two blocks lie on it side by side, each
    turned like the red or by quarter turns from it, and where they lie then: x, y and quarter turns of either one. In
    the best place edges meet: along either axis one of the blocks leans on the edges of the red, and the other one on
    those or on the first block."""
    red = np.array(rectangles(pad(scale, "", 0, 0, 0)))
    turned = [quarter_turns(rectangles(tee(kind, "", 0, 0, 0))) for kind in kinds]
    most, places = 0.0, ()
    for (turn, first), (other_turn, second) in product(*(list(enumerate(ways)) for ways in turned)):
        spots = []  # along x and along y: every pair of shifts of the two blocks at which edges meet
        edges = (where_edges_meet(*two) for two in ((first, red), (second, red), (second, first)))
        for ones, others, apart_by in zip(*edges, strict=True):
            both = [np.array(list(product(ones, others)))]
            both += [np.stack([np.repeat(ones, len(apart_by)), np.add.outer(ones, apart_by).ravel()], axis=1)]
            both += [np.stack([np.subtract.outer(others, apart_by).ravel(), np.repeat(others, len(apart_by))], axis=1)]
            spots.append(np.unique(np.concatenate(both).round(9), axis=0))
        along, across = spots
        covers = sum(shared_area(way, red, along[:, k], across[:, k]) for k, way in enumerate((first, second)))
        i, j = np.nonzero(covers > most + 1e-9)
        for (x0, x1, y0, y1), (u0, u1, v0, v1) in product(first, second):  # only where they do not lie on each other
            x, y = along[i, 1] - along[i, 0], across[j, 1] - across[j, 0]
            free = np.minimum(x1, u1 + x) - np.maximum(x0, u0 + x) < 1e-7
            free |= np.minimum(y1, v1 + y) - np.maximum(y0, v0 + y) < 1e-7
            i, j = i[free], j[free]
        if len(i):
            k = int(covers[i, j].argmax())
            most, (x, u), (y, v) = float(covers[i[k], j[k]]), along[i[k]].tolist(), across[j[k]].tolist()
            places = (x, y, turn), (u, v, other_turn)
    return flat_area(red) + sum(flat_area(ways[0]) for ways in turned) - 2 * most, *places


def left_at(kind: str, scale: tuple[float, float], poses: np.ndarray) -> np.ndarray:
    """The area (m2) that a block leaves unmatched on a red shape, for every pose (x, y, degrees) of it seen from there."""
    block, red = (rectangles(item) for item in (tee(kind, "", 0, 0, 0), pad(scale, "", 0, 0, 0)))
    place = np.concatenate([poses[:, :2], np.zeros((len(poses), 1))], axis=1)
    there = geo.rect_corners(block, place, np.radians(poses[:, 2]))
    fixed = geo.rect_corners(red, 0 * place, np.zeros(len(poses)))
    shared = sum(geo.convex_overlap(there[:, i], fixed[:, j]) for i in range(len(block)) for j in range(len(red)))
    return flat_area(block) + flat_area(red) - 2 * shared


@lru_cache(maxsize=4096)
def laid_badly(kind: str, scale: tuple[float, float], way: float = 0.003, angle: float = 3.0) -> float:
    """What a block that lies ``way`` (m) and ``angle`` (degrees) beside its best place leaves unmatched more than
    there (m2), in the worst direction."""
    best, shift = best_fit(kind, scale)
    around = np.radians(np.arange(0, 360, 15))
    poses = [(shift + way * math.cos(a), way * math.sin(a), side * angle) for a in around for side in (-1, 1)]
    return float(left_at(kind, scale, np.array(poses)).max()) - best


def likeness(shape: Item) -> float:
    """How much a red shape looks like a block, whatever its size: 0 if it is as much longer than wide, else less."""
    (length, width), (along, across) = shape.size[:2], (0.08, 0.06)
    return -abs(math.log(length / width * across / along))


def as_exact_as_asked(items: dict[str, Item], pair: tuple[str, str]) -> float:
    """What the two blocks may leave unmatched more than the least (m2): as much as if both lay 3 mm and 3 degrees beside
    their best places, in the worst direction. So every scene asks for the same care, whatever the size of its shapes."""
    shapes = (items[name].scale[:2] for name in ("outline_big", "outline_small"))
    return sum(laid_badly(name[2:], scale) for name, scale in zip(pair, shapes, strict=True))


def pairings(items: dict[str, Item]) -> dict[tuple[str, str], float]:
    """Every way to put one block on the big and another on the small red shape, with the least area (m2) that it
    leaves unmatched: red that stays visible plus block that lies outside of the red. The best one comes first."""
    scale = [items[name].scale[:2] for name in ("outline_big", "outline_small")]
    least = {
        pair: sum(best_fit(name[2:], s)[0] for name, s in zip(pair, scale, strict=True))
        for pair in permutations(TEES, 2)
    }
    return dict(sorted(least.items(), key=lambda entry: entry[1]))


def best_pair(items: dict[str, Item]) -> tuple[str, str]:
    """The block for the big red shape and the one for the small red shape."""
    return next(iter(pairings(items)))


def all_three_laid(items: dict[str, Item], with_the_pair: bool) -> tuple[float, dict[str, Item]]:
    """The least area (m2) that all three blocks leave unmatched, one of them on one red shape and two side by side on the
    other, with the best pair among them, one on each shape, or without it, and where the blocks lie then."""

    def lie(name: str, shape: str, x: float, y: float, quarter: int = 0) -> Item:
        x, y = np.array(items[shape].pos[:2]) + items[shape].rotation @ (x, y)
        return tee(name[2:], name, float(x), float(y), items[shape].yaw + 90.0 * quarter)

    ways, shapes = [], ("outline_big", "outline_small")
    for own, shape, other in zip(best_pair(items), shapes, shapes[::-1], strict=True):
        for name in TEES:
            if (name == own) == with_the_pair:
                alone, shift = best_fit(name[2:], items[shape].scale[:2])
                two = [one for one in TEES if one != name]
                beside, *places = best_fit_of_two(tuple(one[2:] for one in two), items[other].scale[:2])
                laid = [lie(one, other, *place) for one, place in zip(two, places, strict=True)]
                ways.append((alone + beside, [lie(name, shape, shift, 0.0), *laid]))
    least, laid = min(ways, key=lambda way: way[0])
    return least, {item.name: item for item in laid}


def fits_of(red: dict[str, Item]) -> dict[tuple[str, str], float]:
    """The least area (m2) that each block leaves unmatched on each of the two red shapes."""
    return {
        (name, shape): best_fit(name[2:], red[shape].scale[:2])[0]
        for name in TEES
        for shape in ("outline_big", "outline_small")
    }


def then_the_rest(red: dict[str, Item], name: str, shape: str) -> tuple[str, str]:
    """That block on that red shape and the best of the others on the other one: (for the big shape, for the small one)."""
    miss, other = fits_of(red), "outline_small" if shape == "outline_big" else "outline_big"
    rest = min((block for block in TEES if block != name), key=lambda block: miss[block, other])
    return (name, rest) if shape == "outline_big" else (rest, name)


def best_single_fit_first(red: dict[str, Item]) -> tuple[str, str]:
    miss = fits_of(red)
    return then_the_rest(red, *min(miss, key=miss.get))


def tempting_pairs(items: dict[str, Item]) -> dict[str, tuple[str, str]]:
    """What simple habits pick, as (block for the big red shape, block for the small one). The last three compare one
    measure of the red shapes only: the two blocks nearest to them in size are taken, and the bigger one goes on the shape
    with more of it."""
    red = ("outline_big", "outline_small")
    miss = fits_of(items)
    area = {name: flat_area(rectangles(items[name])) for name in (*TEES, *red)}
    off = {(name, shape): abs(area[name] - area[shape]) for name in TEES for shape in red}

    def alike() -> tuple[str, str]:
        """Each shape gets the block nearest to it in size; if both want the same, that one and the next nearest, the
        bigger one on the bigger shape."""
        wanted = [min(TEES, key=lambda name: off[name, shape]) for shape in red]
        if wanted[0] == wanted[1]:
            rest = [name for name in TEES if name != wanted[0]]
            wanted[1] = min(rest, key=lambda name: min(off[name, shape] for shape in red))
            wanted.sort(key=lambda name: -area[name])
        return tuple(wanted)

    first, by_size = across_small(items), sorted(TEES, key=lambda name: -items[name].size[0])
    near = [block for block in TEES if block != first]
    same_size = area["outline_small"] >= 0.8 * area["outline_big"]
    length, wide = ({name: items[name].size[axis] for name in red} for axis in (0, 1))
    like_a_block = {name: likeness(items[name]) for name in red}

    def bigger_where(measure: dict[str, float]) -> tuple[str, str]:
        bigger, smaller = (name for name in by_size if name in alike())
        return (bigger, smaller) if measure[red[0]] >= measure[red[1]] else (smaller, bigger)

    stays_out = max(TEES, key=lambda name: min(off[name, shape] for shape in red))
    return {
        "best_single_fit_first": best_single_fit_first(items),
        "biggest_on_biggest": then_the_rest(items, "t_big", "outline_big"),
        "by_order_of_size": (by_size[0], by_size[1]),
        "like_to_like": alike(),
        "swapped_if_alike": ("t_medium", "t_big") if same_size else alike(),
        "without_the_least_alike": tuple(name for name in by_size if name != stays_out),
        "smaller_shape_first": then_the_rest(items, min(TEES, key=lambda name: miss[name, red[1]]), red[1]),
        "leaves_the_one_that_lies_there": then_the_rest(items, first, "outline_small"),
        "nearest_blocks": (min(near, key=lambda name: math.dist(items[name].pos, items["outline_big"].pos)), first),
        "bigger_on_the_longer": bigger_where(length),
        "bigger_on_the_wider": bigger_where(wide),
        "bigger_on_the_likest": bigger_where(like_a_block),
    }


def by_what_sticks_out(items: dict[str, Item]) -> tuple[str, str]:
    """A short way to the best pair, and what the task is after: the big block belongs where less of it sticks out, or
    nowhere if both shapes are far smaller than it. The others go by what is left. It takes a look at how the big block
    lies on either shape, not only at the sizes."""
    red = ("outline_big", "outline_small")
    area = {name: flat_area(rectangles(items[name])) for name in ("t_big", *red)}
    if area["outline_big"] < 0.8 * area["t_big"]:
        return "t_medium", "t_small"
    out = {shape: fits_of(items)["t_big", shape] - area[shape] for shape in red}
    return then_the_rest(items, "t_big", min(out, key=out.get))


def red_left(items: dict[str, Item], pair) -> float:
    """Red area (m2) that stays visible if the two blocks lie on the big and the small red shape as well as it goes."""
    total = 0.0
    for name, shape in zip(pair, ("outline_big", "outline_small"), strict=True):
        block, red = (flat_area(rectangles(items[part])) for part in (name, shape))
        total += (best_fit(name[2:], items[shape].scale[:2])[0] + red - block) / 2
    return total


def net_unmatched(items: dict[str, Item], pair) -> float:
    """What sticks out less what stays red (m2) for two blocks, wherever they lie: the two may cancel out."""
    blocks = sum(flat_area(rectangles(items[name])) for name in pair)
    return blocks - sum(flat_area(rectangles(items[name])) for name in ("outline_big", "outline_small"))


def balance_point(kind: str, yaw: float) -> np.ndarray:
    """From the origin of a block to its balance point (m), for a block that points that way (degrees)."""
    return _balance_point(tee(kind, "", 0.0, 0.0, yaw))


def _balance_point(item: Item) -> np.ndarray:
    parts = np.array(rectangles(item))
    area = (parts[:, 1] - parts[:, 0]) * (parts[:, 3] - parts[:, 2])
    along = float(np.average(parts[:, :2].mean(axis=1), weights=area))
    return np.array(item.pos[:2]) + item.rotation @ (along, 0.0)


def middles_apart(block: Item, shape: Item) -> float:
    """Distance (m) of the balance points of a block and a red shape. A block has arrived on a shape within 5 cm."""
    return math.dist(_balance_point(block), _balance_point(shape))


def home_of(items: dict[str, Item], name: str, red: str) -> Item:
    """The block ``name`` where it matches the red shape best."""
    kind, target = name[2:], items[red]
    x, y = np.array(target.pos[:2]) + target.rotation @ (best_fit(kind, target.scale[:2])[1], 0.0)
    return tee(kind, name, float(x), float(y), target.yaw)


def passing(block: Item) -> float:
    """From the corner of a T to its centre plus 5 mm: turned any way, it goes past."""
    return math.hypot(*block.size[:2]) / 2 + 0.005


def _free(points: np.ndarray, obstacles: list[np.ndarray]) -> np.ndarray:
    """Distance from each point to the nearest rectangle."""
    best = np.full(len(points), np.inf)
    for part in obstacles:
        centre, ux, uy = part.mean(axis=0), part[1] - part[0], part[3] - part[0]
        lx, ly = np.linalg.norm(ux), np.linalg.norm(uy)
        rel = points - centre
        dx = np.maximum(np.abs(rel @ (ux / lx)) - lx / 2, 0.0)
        dy = np.maximum(np.abs(rel @ (uy / ly)) - ly / 2, 0.0)
        best = np.minimum(best, np.hypot(dx, dy))
    return best


def way_round(start, goal, blocks: list[Item], radius: float, limit: float = 1.5) -> tuple[list[np.ndarray], float]:
    """Shortest way for a disc from start to goal past ``blocks``, straight or with one bend, and its length.

    Ways longer than ``limit`` times the straight distance are not looked for.
    """
    s, g = np.asarray(start[:2], dtype=float), np.asarray(goal[:2], dtype=float)
    obstacles = [part for block in blocks for part in block.parts]
    share = np.linspace(0.0, 1.0, 61)[:, None]
    if _free(s + share * (g - s), obstacles).min() >= radius:
        return [g], float(np.linalg.norm(g - s))
    x, y = np.meshgrid(np.arange(-0.38, 0.381, 0.02), np.arange(-0.34, 0.031, 0.01))
    bends = np.stack([x.ravel(), y.ravel()], axis=1)
    bends = bends[within_push(*bends.T)]
    bends = bends[_free(bends, obstacles) >= radius]
    lengths = np.linalg.norm(bends - s, axis=1) + np.linalg.norm(bends - g, axis=1)
    shortest_first = [index for index in np.argsort(lengths) if lengths[index] <= limit * np.linalg.norm(g - s)]
    for some in (shortest_first[at : at + 50] for at in range(0, len(shortest_first), 50)):
        bend = bends[some][:, None]
        ways = np.concatenate([s + share * (bend - s), bend + share * (g - bend)], axis=1)
        free = _free(ways.reshape(-1, 2), obstacles).reshape(len(some), -1).min(axis=1) >= radius
        if free.any():
            index = some[int(free.argmax())]
            return [bends[index], g], float(lengths[index])
    return [], math.inf


SEEN = 0.7  # share of every object that some camera shows while the arms are still at rest


def in_sight(item: Item, beyond: float = -1.0) -> bool:
    from task.RoboDojo.next_gen.pilots import sight

    return max(sight.shown(item, beyond).values()) >= SEEN


def across_small(items: dict[str, Item]) -> str:
    """The block that lies across the small red shape at the start."""
    return min(TEES, key=lambda name: clear(items[name], items["outline_small"]))


def within_push(x, y):
    """Whether an arm still pushes a block whose middle is there, with the hand nearly upright."""
    return np.minimum(np.hypot(x - 0.30, y + 0.45), np.hypot(x + 0.30, y + 0.45)) <= 0.52


def at_hand(x: float, y: float) -> bool:
    """Whether a block can be left there and taken up again. Closer to its own base an arm gets stuck."""
    return bool(abs(x) <= 0.34 and y >= -0.30 and within_push(x, y))


def apart(first: Item, second: Item, margin: float) -> bool:
    """Whether two footprints keep that distance. Far ones are told from their middles alone."""
    reach = (math.hypot(*first.size[:2]) + math.hypot(*second.size[:2])) / 2 + margin
    return math.dist(first.pos[:2], second.pos[:2]) >= reach or clear(first, second) >= margin


def spots_aside(items: dict[str, Item], pair: tuple[str, str]):
    """Where the block across the small red shape can go if neither shape gets it, the nearest place first: off both
    shapes and clear of the other blocks."""
    block = items[across_small(items)]
    homes = [home_of(items, pair[0], "outline_big"), home_of(items, pair[1], "outline_small")]
    for away in np.arange(0.02, 0.16, 0.01):
        for angle in np.radians(np.arange(0, 360, 20)):
            x, y = float(block.pos[0] + away * math.cos(angle)), float(block.pos[1] + away * math.sin(angle))
            there = tee(block.name[2:], block.name, x, y, block.yaw)
            if not at_hand(x, y):
                continue
            if all(apart(there, home, 0.012) for home in homes) and all(apart(there, items[n], 0.015) for n in pair):
                yield there


Way = tuple[str, list[np.ndarray], float]  # a block, the points its middle goes through, its heading at the end


def ways_home(items: dict[str, Item], now: dict[str, Item], pair: tuple[str, str], limit: float) -> list[Way]:
    """How two blocks get from where they are ``now`` onto the big and the small red shape, one after the other."""
    big, small = pair
    goal = {big: home_of(items, big, "outline_big"), small: home_of(items, small, "outline_small")}
    now, plan, first = dict(now), [], across_small(items)
    for name in sorted(goal, key=lambda name: name != first):  # else the big red shape first
        block, home = now[name], goal[name]
        points, length = way_round(block.pos, home.pos, [now[n] for n in TEES if n != name], passing(block), limit)
        need(length <= limit * max(math.dist(block.pos, home.pos), 0.02))
        plan.append((name, points, home.yaw))
        now[name] = home
    return plan


def pushes(items: dict[str, Item], pair: tuple[str, str] | None = None, limit: float = 1.15) -> list[Way]:
    """The pushes that bring a pair of blocks, by default the best one, onto the big and the small red shape. First the
    block across the small shape leaves it, for its own shape or, if neither gets it, just out of the way; then the
    others go home. Raises ``Retry`` if a way gets longer than ``limit`` times the straight one."""
    pair, first = pair or best_pair(items), across_small(items)
    if first in pair:
        return ways_home(items, items, pair, limit)
    for there in islice(spots_aside(items, pair), 24):
        try:
            ways = ways_home(items, items | {first: there}, pair, limit)
        except Retry:
            continue
        return [(first, [np.array(there.pos[:2])], there.yaw), *ways]
    raise Retry


def rest_covered(items: dict[str, Item], pair: tuple[str, str]) -> tuple[float, Item, str]:
    """The third block on red that a pair leaves showing: how much less stays unmatched with it (m2, below 0 if it sticks
    out more than it covers), where it lies then, and beside which block. The pair lies in its best places, and blocks do
    not overlap. The best place is one where edges meet, so only those are tried."""
    third, found = next(name for name in TEES if name not in pair), []
    for name, shape in zip(pair, ("outline_big", "outline_small"), strict=True):
        red, block = np.array(rectangles(items[shape])), np.array(rectangles(items[third]))
        shift = best_fit(name[2:], items[shape].scale[:2])[1]
        lying = np.array(rectangles(items[name])) + (shift, shift, 0.0, 0.0)
        for quarter, way in enumerate(quarter_turns(block)):
            xs, ys = where_edges_meet(way, np.concatenate([red, lying]))
            less = 2 * shared_area(way, red, xs, ys) - flat_area(block)
            less[shared_area(way, lying, xs, ys) > 1e-9] = -1.0
            for i, j in np.argwhere(less >= less.max() - 1e-9):  # of equal places the one furthest from the other block
                off = math.hypot(xs[i] - shift, ys[j])
                found.append((round(float(less[i, j]), 7), off, shape, xs[i], ys[j], quarter, name))
    less, _, shape, x, y, quarter, beside = max(found)
    x, y = np.array(items[shape].pos[:2]) + items[shape].rotation @ (x, y)
    return less, tee(third[2:], third, float(x), float(y), items[shape].yaw + 90.0 * quarter), beside


def way_to_the_rest(items: dict[str, Item], limit: float = 2.5) -> Way:
    """The shortest way of the third block there once the best pair is laid: round the others to a point near its place,
    and from there straight in. Raises ``Retry`` if it would cover hardly any red or does not get there."""
    pair = best_pair(items)
    less, there, beside = rest_covered(items, pair)
    need(less >= 1e-4)
    now = items | {name: tee(name[2:], name, *map(float, points[-1]), yaw) for name, points, yaw in pushes(items)}
    return way_beside(now, there, now[beside], limit)


def way_beside(now: dict[str, Item], there: Item, beside: Item, limit: float = 2.5) -> Way:
    """The shortest way of a block to a place close beside another one: round the blocks to a point near that place, and
    from there straight in. Raises ``Retry`` if there is none."""
    block, others, goal = now[there.name], [now[name] for name in TEES if name != there.name], np.array(there.pos[:2])
    need(within_push(*goal))
    ahead = math.atan2(*np.subtract(there.pos[:2], beside.pos[:2])[::-1])
    gates = [
        (away, away * np.array([math.cos(ahead + math.radians(aside)), math.sin(ahead + math.radians(aside))]))
        for aside, away in product((0, 30, -30, 60, -60, 90, -90), np.arange(0.04, 0.16, 0.01))
    ]
    shortest, way = math.inf, []
    for straight, away, back in sorted(
        (math.dist(block.pos[:2], goal + back) + away, away, tuple(back)) for away, back in gates
    ):
        if straight >= shortest - 1e-9:
            break
        last = (replace(there, pos=(*(goal + share * np.array(back)), 0.0)) for share in np.linspace(0.1, 1.0, 16))
        if at_hand(*(goal + back)) and all(apart(step, other, 0.001) for step in last for other in others):
            points, length = way_round(block.pos, goal + back, others, passing(block), limit)
            if length + away < shortest:
                shortest, way = length + away, [*points, goal]
    need(math.isfinite(shortest))
    return there.name, way, there.yaw


PUSHED = (*TEES, "outline_big", "outline_small")


def other_three(items: dict[str, Item]) -> tuple[float, list[Way]]:
    """All three blocks without the best pair, as well as that goes: the area (m2) that they leave unmatched, and the ways
    there, in the first order in which every block finds one. Raises ``Retry`` if there is no such order."""
    lies = tuple(
        (name, tuple(items[name].scale[:2]), *map(float, items[name].pos[:2]), items[name].yaw) for name in PUSHED
    )
    least, ways = _other_three(lies)
    need(ways)
    return least, ways


@lru_cache(maxsize=512)
def _other_three(lies: tuple) -> tuple[float, list[Way]]:
    items = {
        name: tee(name[2:], name, *pose) if name in TEES else pad(scale, name, *pose) for name, scale, *pose in lies
    }
    least, laid = all_three_laid(items, False)
    for order in permutations(TEES):
        now, ways = dict(items), []
        try:
            for name in order:
                near = min(
                    (laid[other] for other in TEES if other != name), key=lambda b: math.dist(b.pos, laid[name].pos)
                )
                ways.append(way_beside(now, laid[name], near, limit=1.6))
                now[name] = laid[name]
        except Retry:
            continue
        return least, ways
    return least, []


def shortest_push(items: dict[str, Item]) -> float:
    """How far the middles of the blocks travel at least: straight to where they go, plus the arc a block's middle
    describes when it is turned about a hand at its bar (at 3.8 cm times its scale)."""
    total = 0.0
    for name, points, yaw in pushes(items):
        block = items[name]
        total += math.dist(block.pos[:2], points[-1])
        total += 0.038 * block.scale[0] * math.radians(heading(yaw, block.yaw))
    return total


def one_best_pair(red: dict[str, Item], pair: tuple[str, str]) -> bool:
    """Whether that pair is the best one by a clear margin, and by any way to count: also if what is short is set off
    against what is over, and no other pair leaves less red visible."""
    items = red | {f"t_{kind}": tee(kind, f"t_{kind}", 0.0, 0.0, 0.0) for kind in T_SCALE}
    least = pairings(items)
    best, second = list(least)[:2]
    area = {name: flat_area(rectangles(items[name])) for name in red}
    return (
        best == pair
        and least[second] - least[best] >= NEXT_PAIR
        and area["outline_big"] >= 1.04 * area["outline_small"]
        and set(min(least, key=lambda names: abs(net_unmatched(items, names)))) == set(pair)
        and red_left(items, pair) <= min(red_left(items, names) for names in least) + 0.6e-4
        and min(best_fit(kind, shape.scale[:2])[0] for kind in T_SCALE for shape in red.values()) >= 2e-4
        and as_exact_as_asked(red, pair) <= NEXT_PAIR - 1e-4
    )


def push_kind(share: float):
    """The kind of scene that a share of all scenes falls into."""
    total = 0.0
    for kind in PUSH_KINDS:
        total += kind[0]
        if share < total:
            return kind
    return PUSH_KINDS[-1]


def push_t(rng: np.random.Generator, share: float) -> list[Item]:
    _, big_scale, small_scale, first, wanted, asked = push_kind(share)
    others = [str(name) for name in rng.permutation([kind for kind in T_SCALE if kind != first])]

    def around(x: float, y: float, dx: float, dy: float) -> tuple[float, float]:
        return x + rng.uniform(-dx, dx), y + rng.uniform(-dy, dy)

    def pads() -> dict[str, Item]:
        scale = [tuple(round(float(rng.uniform(*limits)), 3) for limits in both) for both in (big_scale, small_scale)]
        # In the middle the small shape lies a little nearer: a block lies across its far side, and has to be in reach.
        middle = around(0.01, -0.110 if small_in_the_middle else -0.085, 0.03, 0.02)
        side = around(0.25, -0.225, 0.03, 0.025)
        big = pad(scale[0], "outline_big", *(side if small_in_the_middle else middle), rng.uniform(0, 360))
        small = pad(scale[1], "outline_small", *(middle if small_in_the_middle else side), rng.uniform(0, 360))
        both = {"outline_big": big, "outline_small": small}
        need(one_best_pair(both, tuple(f"t_{kind}" for kind in wanted)))
        if asked == "greedy":
            need(best_single_fit_first(both) == ("t_medium", "t_big"))
            need(likeness(small) > likeness(big))
        need(asked != "alike" or flat_area(rectangles(small)) >= 0.86 * flat_area(rectangles(big)))
        need(turn(small.yaw) >= 10 and turn(big.yaw) >= 10 and turn(big.yaw, small.yaw) >= 10)
        need(math.dist(small.pos, big.pos) >= 0.24)
        return both

    small_in_the_middle = rng.random() < 0.5
    red = draw(pads, 2000)
    pair = best_pair(red)
    goal = dict(zip(pair, red.values(), strict=True))
    placed = dict(red)

    def block(kind: str, x: float, y: float) -> Item:
        """At a heading clearly different from the one it has to reach and not a multiple of 90 degrees off it."""
        name = f"t_{kind}"
        yaw = goal[name].yaw + either_way(rng, 35, 145) if name in goal else rng.uniform(0, 360)
        item = tee(kind, name, x, y, yaw)
        need(turn(item.yaw) >= 8 and all(turn(item.yaw, other.yaw) >= 8 for other in placed.values()))
        need(clear(item, red["outline_big"]) >= 0.02 and in_sight(item))
        need(all(clear(item, placed[other]) >= 0.025 for other in TEES if other in placed))
        return item

    def across() -> Item:
        """Starts across the far side of the small red shape. Unless it belongs there, it has to leave first."""
        small = red["outline_small"]
        angle = math.radians(rng.uniform(50, 130))
        away = rng.uniform(0.045, 0.110)
        item = block(first, small.pos[0] + away * math.cos(angle), small.pos[1] + away * math.sin(angle))
        need(0.10 <= covered(item, small) <= 0.35 and middles_apart(item, small) >= 0.055)
        bar, one_end, other_end, stem = edges_seen(small, item)
        need(min(bar, stem, max(one_end, other_end)) >= 0.008)
        need(within_push(*item.pos[:2]))
        home = home_of(red, pair[1], "outline_small")
        need(math.dist(item.pos, home.pos) >= 0.04 if item.name == pair[1] else must_give_way(item, home) >= 0.020)
        return item

    def rest() -> list[Item]:
        """One on the far side of the table, beside the hand at rest and not under it, one nearer to the red shapes."""
        far = block(others[0], *around(-0.255, -0.205, 0.03, 0.045))
        near = block(others[1], *around(0.07, -0.235, 0.05, 0.035))
        need(all(clear(item, red["outline_small"]) >= 0.02 for item in (far, near)))
        need(clear(far, near) >= 0.025)
        need(turn(far.yaw, near.yaw) >= 8)
        pushes(placed | {far.name: far, near.name: near})
        return [far, near]

    placed[f"t_{first}"] = draw(across, 500)
    items = [*placed.values(), *draw(rest, 300)]
    if rng.random() < 0.5:  # neither arm is favoured
        for item in items:
            item.pos = (-item.pos[0], *item.pos[1:])
            item.yaw = (180.0 - item.yaw) % 360
    from task.RoboDojo.next_gen.pilots.acts.push_T_two_targets import in_reach

    scene = {item.name: item for item in items}
    need(all(in_reach(scene[name], points, yaw) for name, points, yaw in pushes(scene)))  # and every way is open
    return items


def must_give_way(block: Item, home: Item) -> float:
    """How far a block has to be shoved, at least, before another one can lie at ``home``."""
    least = math.inf
    for angle in np.radians(np.arange(0, 360, 15)):
        low, high = 0.0, 0.14
        while high - low > 0.0005:
            middle = (low + high) / 2
            x, y = block.pos[0] + middle * math.cos(angle), block.pos[1] + middle * math.sin(angle)
            there = tee(block.name[2:], block.name, x, y, block.yaw)
            low, high = (low, middle) if clear(there, home) > 0 else (middle, high)
        least = min(least, low)
    return least


def out_of_line(*blocks: Item) -> float:
    """Largest distance of the blocks from the straight line that fits them best."""
    points = np.array([block.pos[:2] for block in blocks])
    points -= points.mean(axis=0)
    across = np.linalg.svd(points, full_matrices=False)[2][1]
    return float(np.abs(points @ across).max())


def covered(block: Item, surface: Item) -> float:
    """Share of the footprint of ``surface`` that lies under ``block`` (on a 2 mm grid)."""
    inside = total = 0
    for part in surface.parts:
        low, high = part.min(axis=0), part.max(axis=0)
        x, y = np.meshgrid(np.arange(low[0], high[0], 0.002), np.arange(low[1], high[1], 0.002))
        points = np.stack([x.ravel(), y.ravel()], axis=1)
        points = points[_within(points, part)]
        total += len(points)
        inside += int(np.any([_within(points, piece) for piece in block.parts], axis=0).sum())
    return inside / max(total, 1)


def edges_seen(surface: Item, block: Item) -> list[float]:
    """How much (m) of the four outermost edges of a red shape the head camera sees past a block that lies across it: the
    far side of the bar, its two ends and the end of the stem. They tell how long and how wide the shape is."""
    from task.RoboDojo.next_gen.pilots import sight

    camera = np.array(sight.CAMERAS["cam_head"][1])
    (x0, x_bar, y0, y1), (_, u1, v0, v1) = rectangles(surface)
    seen = []
    for a, b in (((x0, y0), (x0, y1)), ((x0, y0), (x_bar, y0)), ((x0, y1), (x_bar, y1)), ((u1, v0), (u1, v1))):
        along = np.linspace(0, 1, 60)[:, None]
        points = (np.array(a) + along * (np.array(b) - a)) @ surface.rotation.T + np.array(surface.pos[:2])
        hidden = np.zeros(len(points), dtype=bool)
        for height in np.linspace(0, block.size[2], 4):  # of the block: it hides what lies behind it
            there = points + (camera[:2] - points) * height / camera[2]
            hidden |= np.any([_within(there, part) for part in block.parts], axis=0)
        seen.append(float((~hidden).mean() * math.dist(a, b)))
    return seen


def _within(points: np.ndarray, polygon: np.ndarray) -> np.ndarray:
    """Which points lie inside a convex polygon given counter-clockwise."""
    edges = np.roll(polygon, -1, axis=0) - polygon
    rel = points[:, None, :] - polygon[None, :, :]
    return np.all(edges[None, :, 0] * rel[:, :, 1] - edges[None, :, 1] * rel[:, :, 0] >= 0, axis=1)


# pack_objects_into_box_knapsack ---------------------------------------------------------------------------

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


def pack(rng: np.random.Generator, share: float) -> list[Item]:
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


# stack_bowls_with_blockers --------------------------------------------------------------------------------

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


def bowls(rng: np.random.Generator, share: float) -> list[Item]:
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


# pour_liquid_into_cup_to_level ----------------------------------------------------------------------------

# The mug of pour_liquid_into_cup, slimmer and a little higher, so that the water of one bottle stands deep in two of them:
# deep water has room for thick blocks, and what a thick block does is far more than a pour or a look is out by.
MUG_SCALE = (0.80, 0.80, 1.10)
MUG_AXIS = 0.80 * np.array([-0.0136, 0.0])  # of the cavity, from the middle of the outline; the handle points to +x
MUG_RADIUS, MUG_FLOOR, MUG_DEPTH = (
    0.80 * 0.0290,
    1.1 * 0.0059,
    1.1 * 0.0688,
)  # of the cavity; its floor over the underside
MUG_AREA = math.pi * MUG_RADIUS**2
# How much one particle raises the water in a mug (m), measured near the line with ``liquid.py``, and the particles in one
# layer of the bottle. More than 34 layers do not fit into it.
PER_PARTICLE, IN_LAYER = 10.26e-6, 317
WATER_PER_LAYER = PER_PARTICLE * IN_LAYER
# Three blocks of one footprint: two small ones and a big one, twice as high. Two of them do not fit beside each other in a
# mug, but a small one and the big one on top of each other still lie under water at the line. Of all three only the
# lowest three quarters do, which is as much as a small one and the big one together.
BLOCK_SIDE, BLOCK_HEIGHT = 0.0280, {"small": 0.0170, "big": 0.0340}
BLOCKS = ("block_small_1", "block_small_2", "block_big")
BLOCK_ASSET = {"small": "Rigid/block/20", "big": "Rigid/block/7"}
BLOCK_DENSITY, STONE = 2400, [0.05, 0.05, 0.048]  # a light material would float
# What can go into the mugs. Two small blocks are as much as the big one.
BLOCK_SETS = {
    "nothing": (),
    "one_small": ("block_small_1",),
    "one_big": ("block_big",),
    "two_small": ("block_small_1", "block_small_2"),
    "small_and_big": ("block_small_1", "block_big"),
    "all_three": BLOCKS,
}
# (up to which share of the scenes, how much the bottle is short of both lines in heights that one small block raises
# the water, layers of water). No set of blocks makes up for that exactly: the best one misses by a sixth of a small
# block, too low or too high, and the next best by five sixths. Beside a small block and the big one on top of each other
# the simulated surface stands about 4 mm lower than real water would, so shortages of 2.17 and 3.17 are left out: there the
# wrong set would look as close as the right one, or closer. With 2.83 the two look about equally far off (see "Where the
# eye can hardly tell" on the design page). The best set ends too low in 56% of the scenes, too high in 44%. In
# the last kind everything is needed, and the blocks have to be shared out between the mugs before the first one is full.
# The line goes up and down with the liquid. Most kinds come with two amounts, so that its height, 55.0 to 57.1 mm, does
# not tell the kind: lines at 55.0 to 55.5 mm and at 56.6 to 57.1 mm belong to the same four kinds, those at 56.0 mm to two.
SHORT_BY = (
    (0.22, 0.17, 34),
    (0.28, 0.83, 32),
    (0.34, 0.83, 33),
    (0.44, 1.17, 31),
    (0.54, 1.17, 32),
    (0.71, 1.83, 30),
    (0.785, 2.83, 27),
    (0.86, 2.83, 28),
    (0.93, 4.17, 24),
    (1.00, 4.17, 25),
)
UNDER_BLOCK = 0.0025  # of water stays under a block that is put into standing water (measured with ``liquid.py``)
# How much lower than the count the surface looks in the simulator (m), by the height of the blocks in the mug: the mean of
# all recordings, for blocks that were put into standing water and for blocks that the water was poured onto. It varies: for
# a small block and the big one in standing water between 2.1 and 6.7 mm.
PILES = (0.0, 0.0170, 0.0340, 0.0510, 0.0680)
LOOKS_LOWER = {"water_first": (0.0, 0.0001, 0.0007, 0.0042, 0.0045), "blocks_first": (0.0, 0.0, 0.0002, 0.0014, 0.0014)}


def mug_axis(mug: Item) -> np.ndarray:
    """The middle of the mug's opening, x and y."""
    return np.array(mug.pos[:2]) + mug.rotation @ MUG_AXIS


def volume(size) -> float:
    return size[0] * size[1] * size[2]


def raises_by(size) -> float:
    """How much higher the water stands in a mug with a block of this size under it (m)."""
    return volume(size) / MUG_AREA


CELLS = 8  # a block is counted in this many parts along each of its edges


def level_around(liquid: float, blocks) -> float:
    """Level in a mug whose water alone would stand ``liquid`` metres high, with blocks in it, each given by its centre,
    its rotation in the frame of the mug's cavity and its size: they push it up as far as they are under the surface."""
    if liquid <= 0.0 or not blocks:
        return max(liquid, 0.0)
    steps = (np.arange(CELLS) + 0.5) / CELLS - 0.5
    parts = np.stack(np.meshgrid(steps, steps, steps), axis=-1).reshape(-1, 3)
    heights = np.concatenate([centre[2] + parts * size @ np.asarray(turned)[2] for centre, turned, size in blocks])
    amounts = np.concatenate([np.full(len(parts), volume(size) / len(parts) / MUG_AREA) for _, _, size in blocks])
    thick = min(size[2] for _, _, size in blocks) / CELLS
    low, high = liquid, liquid + float(amounts.sum())
    for _ in range(40):
        level = (low + high) / 2
        under = float(amounts @ np.clip((level - heights) / thick + 0.5, 0.0, 1.0))
        low, high = (level, high) if level - under < liquid else (low, level)
    return level


def level_with(liquid: float, sizes=(), under=()) -> float:
    """The same with blocks of these sizes that lie flat in the mug, one on the other, with a layer of water ``under``
    each of them that went in after the water."""
    blocks, floor = [], 0.0
    for size, gap in zip(sizes, under or [0.0] * len(sizes), strict=True):
        blocks.append((np.array([0.0, 0.0, floor + gap + size[2] / 2]), np.eye(3), np.asarray(size)))
        floor += gap + size[2]
    return level_around(liquid, blocks)


def looks_lower(height: float, first: str = "water_first") -> float:
    """How much lower than it is the water looks beside blocks that are ``height`` metres high together (m)."""
    return float(np.interp(height, PILES, LOOKS_LOWER[first]))


MUG_ORIGIN = 1.1 * 0.0381  # of the mug's own frame, above its underside
LINE_WIDTH = 0.0015  # of the red line; its middle counts, and to aim at one of its edges costs 0.75 mm
CLOSE_ENOUGH = 0.0050  # how much further off than possible both levels together may end (m), as in the scoring


def line_of(items: dict[str, Item]) -> float:
    """Height of the red line in the mugs of this scene, above their inner floor."""
    return round(items["mug_a"].visual["line"]["height"] * MUG_SCALE[2] + MUG_ORIGIN - MUG_FLOOR, 5)


def water_of(items: dict[str, Item]) -> float:
    """How high the water in the bottle would stand in two empty mugs, both added up."""
    return WATER_PER_LAYER * items["bottle"].visual["layers"]


def short_by(items: dict[str, Item]) -> float:
    """How much water is missing for both lines, as a height in one mug (m)."""
    return 2 * line_of(items) - water_of(items)


def misses(items: dict[str, Item]) -> dict[str, float]:
    """For everything that can go into the mugs: how far the water is from the two lines in the end, both added up
    (m), if all of it is poured and shared well. The least comes first, of equal ones the one with fewer blocks."""
    gap = short_by(items)
    off = {
        name: abs(sum(raises_by(items[block].size) for block in blocks) - gap) for name, blocks in BLOCK_SETS.items()
    }
    return dict(sorted(off.items(), key=lambda entry: (round(entry[1], 5), len(BLOCK_SETS[entry[0]]))))


def best_blocks(items: dict[str, Item]) -> str:
    """The name of the set of blocks that leaves the least miss with the fewest blocks."""
    return next(iter(misses(items)))


def pour(rng: np.random.Generator, share: float) -> list[Item]:
    """Two mugs in the middle, the bottle on one side; the blocks lie anywhere around them."""
    side = float(rng.choice([-1.0, 1.0]))
    short, layers = next(kind[1:] for kind in SHORT_BY if share <= kind[0])
    small = (BLOCK_SIDE, BLOCK_SIDE, BLOCK_HEIGHT["small"])
    above = (WATER_PER_LAYER * layers + short * raises_by(small)) / 2  # of the line, over the inner floor
    wide, _, high = MUG_SCALE  # the line is painted on the mug before it is scaled
    line = {
        "centre": [round(float(v) / wide, 5) for v in MUG_AXIS],
        "radius": round(MUG_RADIUS / wide - 0.0004, 5),
        "height": round((above + MUG_FLOOR - MUG_ORIGIN) / high, 5),
        "width": round(LINE_WIDTH / high, 5),
    }

    def mug(name: str, x: float) -> Item:
        spot = (x + rng.uniform(-0.015, 0.015), -0.14 + rng.uniform(-0.02, 0.02))
        look = {"mass": 0.5, "visual": {"line": line}}
        return lying(name, "Rigid/mug/15", spot, rng.uniform(0, 360), scale=MUG_SCALE, **look)

    def mugs() -> list[Item]:
        pair = [mug("mug_a", side * 0.065), mug("mug_b", side * -0.08)]
        need(clear(*pair) >= 0.05 and abs(pair[0].pos[1] - pair[1].pos[1]) >= 0.01)
        return pair

    placed = draw(mugs)
    spot = (side * (0.27 + rng.uniform(-0.03, 0.04)), -0.10 + rng.uniform(-0.05, 0.05))
    look = {"mass": 0.15, "outline": "disc", "visual": {"layers": layers}}
    placed.append(lying("bottle", "Rigid/wuliangye/0", spot, rng.uniform(0, 360), **look))
    need(all(clear(placed[-1], mug) >= 0.07 for mug in placed[:-1]))

    def block(name: str) -> Item:
        kind = "big" if name == "block_big" else "small"
        asset, size = BLOCK_ASSET[kind], (BLOCK_SIDE, BLOCK_SIDE, BLOCK_HEIGHT[kind])
        scale = tuple(round(v / own, 6) for v, own in zip(size, FRAMES[asset]["size"], strict=True))
        spot = (rng.uniform(-0.32, 0.32), rng.uniform(-0.30, 0.02))
        look = {"mass": round(BLOCK_DENSITY * volume(size), 4), "visual": {"color": STONE}}
        item = lying(name, asset, spot, rng.uniform(0, 90), scale=scale, **look)
        need(all(clear(item, other) >= 0.05 for other in placed))
        need(all(turn(item.yaw, other.yaw) >= 5 for other in placed if other.name in BLOCKS) and turn(item.yaw) >= 5)
        need(in_sight(item))
        return item

    for name in rng.permutation(list(BLOCKS)):
        placed.append(draw(lambda name=str(name): block(name)))
    return placed


def liquid_in(bottle: Item) -> dict:
    """The liquid of pour_liquid_into_cup, equally dense, as a column that fits into the bottle below its shoulder.
    What starts in the wall or outside of it lies on the table from the first moment."""
    place, _ = asset_pose(bottle)
    return {"wuliangye": [column(json.loads(LIQUID.read_text(encoding="utf-8")), place, bottle.visual["layers"])]}


def column(liquid: dict, bottle, layers: int) -> dict:
    """The entry of a layout for a liquid in a bottle whose origin is at ``bottle``, that many particles high."""
    height = (layers - 1) * LAYER + 0.001  # the highest layer is safely below the top, so that it counts
    scale = [WIDER, WIDER, round(height / LIQUID_HEIGHT, 8)]
    middle = bottle[2] - BOTTLE_ORIGIN + LIQUID_FLOOR + height / 2
    return liquid | {
        "default_pos": [round(float(v), 6) for v in (*bottle[:2], middle)],
        "scale": [round(1 / v, 8) for v in scale],  # the loader applies the visual scale twice
        "visual": liquid["visual"] | {"scale": scale},
    }


LIQUID = Path(__file__).with_name("liquid.json")  # the entry "Fluid" of the saved scenes of pour_liquid_into_cup
LIQUID_HEIGHT, LAYER, WIDER = 0.070, 0.003, 1.12  # its own height, how far particles are apart, 3.02 cm in radius now
LIQUID_FLOOR, BOTTLE_ORIGIN = 0.006, 0.0597  # where it starts, and the bottle's own frame, above its underside


PILOTS: dict[str, Callable[[np.random.Generator, float], list[Item]]] = {
    "align_blocks_tri_plane": align,
    "push_T_two_targets": push_t,
    "pack_objects_into_box_knapsack": pack,
    "stack_bowls_with_blockers": bowls,
    "pour_liquid_into_cup_to_level": pour,
}


def sample(pilot: str, seed: int) -> dict[str, Item]:
    """The start scene of ``pilot`` for ``seed``: always the same objects for the same seed."""
    return deepcopy(_sample(pilot, seed))


# Scenes whose first draw did not stand still in the simulator (``settle.py``): both dolls in the bowls tumbled, every time.
REDRAWN = {("stack_bowls_with_blockers", 20)}


@lru_cache(maxsize=8)
def _sample(pilot: str, seed: int, attempts: int = 1200) -> dict[str, Item]:
    rng = np.random.default_rng([zlib.crc32(pilot.encode()), seed, *([1] if (pilot, seed) in REDRAWN else [])])
    # Where scenes come in kinds, this decides the kind: spread evenly, so ten seeds in a row hold every kind.
    share = (0.35 + seed * (math.sqrt(5) - 1) / 2) % 1
    for _ in range(attempts):
        try:
            items = PILOTS[pilot](rng, share)
            need(all(in_sight(item) for item in items))
            return {item.name: item for item in items}
        except Retry:
            continue
    raise RuntimeError(f"{pilot}: no valid scene for seed {seed} in {attempts} draws")


# Layout files ---------------------------------------------------------------------------------------------

PROCESS = "Process"  # key of a layout file with what KATA has to know about this scene; RoboDojo skips it


def episode_params(items: dict[str, Item]) -> dict:
    """What differs from scene to scene and has to be told to the scoring."""
    params = {}
    if "small_stand" in items:
        params["small_top"] = [round(edge, 4) for edge in items["small_stand"].size[:2]]
        params["least_weight"] = min(weight_to_move(items).values())
    if "doll_in_big" in items:
        params["own_mats"] = {name: [f"slot{mat}"] for name, mat in own_mats(items).items()}
        params["turned_mats"] = {name: [f"slot{4 - mat}"] for name, mat in own_mats(items).items()}
        params["heights"] = [round(items[name].size[2], 4) for name in DOLLS]
        # Two for the dolls and two for the bowls. With the medium bowl in the middle, for example, the small one goes into it
        # and both go into the big one. With the small one there it takes one more to stack them by size: the medium one has
        # to change hands on its way to the big one.
        params["fewest_grasps"] = 4 + len(to_shift(items)) + (middle_bowl(items) == "bowl_small")
    if "power_bank" in items:
        params["parts"] = PARTS
        params["loads"] = [[worth, sorted(row, key=list(GOODS).index)] for worth, row in loads()]
        params["best"] = BEST_WORTH
    if "t_big" in items:
        least = pairings(items)
        params["shapes"] = {name: rectangles(items[name]) for name in (*TEES, "outline_big", "outline_small")}
        params |= {f"miss_{big[2:]}_{small[2:]}": round(area, 7) for (big, small), area in least.items()}
        params["least_unmatched"] = round(min(least.values()), 7)
        red = sum(flat_area(params["shapes"][name]) for name in ("outline_big", "outline_small"))
        params["unmatched_span"] = round(red - min(least.values()), 7)
        params["close_enough"] = round(as_exact_as_asked(items, best_pair(items)) + 1e-6, 7)
        params["shortest_push"] = round(shortest_push(items), 4)
        params |= {f"across_{name[2:]}": float(name == across_small(items)) for name in ("t_big", "t_medium")}
    if "bottle" in items:
        off = misses(items)
        params["line"], params["water"] = line_of(items), water_of(items)
        params["least_miss"] = round(min(off.values()), 5)
        params["small_raises"] = round(raises_by(items["block_small_1"].size), 5)
        params["miss_span"] = round(2 * params["line"] - params["least_miss"], 5)
        params["enough_pickups"] = 1 + len(BLOCK_SETS[best_blocks(items)])  # the blocks, and one to spare
        params["block_sizes"] = [[round(v, 5) for v in items[name].size] for name in BLOCKS]
    return params


STAGE = {  # as in the saved layouts of the base tasks
    "Room": {
        "default": "Simple_Room_nolight",
        "default_pos": [0, 0, 0],
        "default_rot": [1, 0, 0, 0],
        "scale": [0.5] * 3,
    },
    "Table": {
        "default": "material_0122",
        "scale": [1.4, 1.1, 0.05],
        "default_pos": [0.0, -0.05, 0.74],
        "default_ori": [1.0, 0.0, 0.0, 0.0],
    },
    "Ground": {
        "geometry": "cube",
        "thickness": 0.1,
        "axis": "Z",
        "default_pos": [0.0, 0.0, 0.0],
        "materials": {"type": "mdl", "default": "material_0564", "random": False},
        "physics_material": {
            "static_friction": 1.0,
            "dynamic_friction": 1.0,
            "restitution": 0.0,
            "friction_combine_mode": "multiply",
            "restitution_combine_mode": "multiply",
            "compliant_contact_stiffness": 0.0,
            "compliant_contact_damping": 0.0,
        },
    },
    "Background": {"intensity": 1000, "category_name": "brown_photostudio_02_4k.hdr"},
}


def record(category: str, index: int, label: str, position, orientation, scale, physics: dict, visual: dict) -> dict:
    return {
        "category": category,
        "category_idx": index,
        "group": None,
        "relative_plane": "Table",
        "place_tag": None,
        "margin": 0.01,
        "check_mode": "bbox",
        "need_check_stable": True,
        "label": label,
        "default_pos": [round(float(v), 6) for v in position],
        "default_ori": [round(float(v), 8) for v in orientation],
        "scale": [round(float(v), 6) for v in scale],
        "physics": physics,
        "visual": visual,
    }


def quaternion_product(a, b) -> np.ndarray:
    """Rotation ``b`` followed by ``a`` (w, x, y, z)."""
    aw, av, bw, bv = a[0], np.array(a[1:]), b[0], np.array(b[1:])
    return np.array([aw * bw - av @ bv, *(aw * bv + bw * av + np.cross(av, bv))])


def asset_pose(item: Item) -> tuple[np.ndarray, np.ndarray]:
    """Where the simulator has to put the asset's origin, and how it has to turn it, for an item to lie as given."""
    frame = FRAMES[item.asset]
    offset = np.array(frame["origin"]) * rest_scale(item.asset, item.scale)
    half = math.radians(item.yaw) / 2
    place = np.array([*(item.rotation @ offset[:2]), offset[2]]) + np.array(item.pos) + (0.0, 0.0, TABLE_TOP)
    return place, quaternion_product((math.cos(half), 0.0, 0.0, math.sin(half)), frame["rotation"])


def rests(layout: dict) -> dict[str, tuple[list, list]]:
    """For every object of a layout file: how its asset is turned at rest and where its origin is then."""
    found = {}
    for kind in ("Rigid", "Geometry"):
        for category, entries in (layout.get(kind) or {}).items():
            for entry in entries:
                asset = f"{kind}/{category}/{entry['category_idx']}"
                if asset in FRAMES:
                    origin = np.array(FRAMES[asset]["origin"]) * rest_scale(asset, list(entry["scale"]))
                    found[entry["label"]] = (FRAMES[asset]["rotation"], origin.tolist())
    return found


def to_layout(items: dict[str, Item]) -> dict:
    layout: dict = {"Rigid": {}, "Geometry": {}}
    for item in items.values():
        kind, category, index = item.asset.split("/")
        if kind == "Rigid" and not item.mass:
            raise ValueError(f"{item.name} has no mass")
        physics = {"type": kind.lower(), "mass": item.mass or 0.5}  # a fixture does not move, whatever it weighs
        position, rotation = asset_pose(item)
        entry = record(
            category,
            int(index),
            item.name,
            position,
            rotation,
            item.scale,
            physics,
            item.visual,
        )
        layout.setdefault(kind, {}).setdefault(category, []).append(entry)
    if "bottle" in items:
        layout["Fluid"] = liquid_in(items["bottle"])
    pole = record(
        "camera_stand",
        0,
        "camera_stand",
        (0, -0.47, 0.765),
        (0.707, -0.707, 0, 0),
        (1, 1, 1),
        {"type": "geometry", "mass": 0.05},
        {},
    )
    layout["Geometry"]["camera_stand"] = [pole | {"relative_plane": "Ground"}]
    return layout | STAGE | {PROCESS: episode_params(items)}


def as_text(layout: dict) -> str:
    """A layout file with a value per line, as the simulator's own ones, but with everything that is there for KATA on one."""
    scene = json.dumps({key: value for key, value in layout.items() if key != PROCESS}, indent=1)
    return f'{scene[:-2]},\n "{PROCESS}": {json.dumps(layout[PROCESS])}\n}}\n'


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pilots", nargs="*", default=sorted(PILOTS))
    parser.add_argument("--seeds", default="0-9")
    args = parser.parse_args()
    first, last = (int(v) for v in args.seeds.split("-"))
    folder = OUTPUT / "0"
    folder.mkdir(parents=True, exist_ok=True)
    for pilot in args.pilots:
        for seed in range(first, last + 1):
            path = folder / f"{pilot}_{seed}.json"
            path.write_text(as_text(to_layout(sample(pilot, seed))), encoding="utf-8")
        print(f"{pilot}: wrote layouts {first} to {last}")


if __name__ == "__main__":
    main()
