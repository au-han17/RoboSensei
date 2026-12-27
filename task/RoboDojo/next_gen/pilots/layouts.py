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
from dataclasses import dataclass, field
from functools import lru_cache
from itertools import combinations
import json
import math
from pathlib import Path
import zlib

import numpy as np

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
    outline: str = "box"  # "box", "disc", or "t" for a T whose bar is at the -x end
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
        length, width = self.size[:2]
        bar, stem = length / 4, width / 3  # proportions of Rigid/t/0
        pieces = [(-length / 2, -length / 2 + bar, width / 2), (-length / 2 + bar, length / 2, stem / 2)]
        return [
            np.array([[x0, -y], [x1, -y], [x1, y], [x0, y]]) @ self.rotation.T + np.array(self.pos[:2])
            for x0, x1, y in pieces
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
    return min(
        _segment_distance(p, polygon[i], polygon[(i + 1) % len(polygon)])
        for points, polygon in ((first, second), (second, first))
        for p in points
        for i in range(len(polygon))
    )


def clear(first: Item, second: Item) -> float:
    """Free distance between two footprints of any outline."""
    return min(gap(a, b) for a in first.parts for b in second.parts)


def inset(item: Item, surface: Item) -> float:
    """How far the footprint of ``item`` stays inside the edges of ``surface`` (negative if it sticks out)."""
    local = (item.corners - np.array(surface.pos[:2])) @ surface.rotation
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

STAND_ASSET, STAND_SIZE = "Geometry/laptop_stand/1", (0.307, 0.123, 0.078)
# The small stand comes in two kinds that look alike: the 14 cm row does not fit on one and fits on the other.
SMALL_STAND_LENGTH = {"short": (0.112, 0.122), "long": (0.157, 0.167)}
SMALL_STAND_DEPTH = 0.090
BIG = {"asset": "Rigid/block/7", "size": (0.04, 0.04, 0.04), "mass": 0.30}
SMALL = {"asset": "Rigid/block/20", "size": (0.03, 0.03, 0.03), "mass": 0.15}
STAND_GAP = 0.10
# Largest heading of the block that stays on the large stand. The set square meets its corner and turns it flush only
# while it pushes; the corner rubs along the edge, and beyond some 30 degrees the block slides on without turning.
STANDING_TURN = 22


ROW = 0.14  # length of the four blocks shoulder to shoulder
BLOCK = {"big0": BIG, "big1": BIG, "small0": SMALL, "small1": SMALL}
# How much heavier a big block is than a small one; the instruction says it, in words, and it differs from scene to scene.
RATIOS = {1.5: "one and a half times", 2: "twice", 3: "three times"}
# The kinds of scene: up to which share, how long the small stand is, what starts on it, on the large stand and on the
# table, and how heavy a big block is. The least weight has to move, in this order, to the small stand (twice), the
# large one (three times), and the table (twice). In the last two kinds the same picture has another answer, depending on
# whether two small blocks weigh more than a big one.
ALIGN_KINDS = [
    (0.10, "long", ("big0", "small0"), ("big1",), "small1", 3),
    (0.20, "long", ("big0", "small0"), ("small1",), "big1", 2),
    (0.27, "short", ("big0", "small0"), ("big1",), "small1", 1.5),
    (0.35, "long", ("big1",), ("big0", "small0"), "small1", 2),
    (0.45, "short", ("big0", "small0"), ("small1",), "big1", 2),
    (0.71, "long", ("big0",), ("small0", "small1"), "big1", 1.5),
    (1.00, "short", ("big0",), ("small0", "small1"), "big1", 3),
]


def weight_to_move(scene: dict[str, Item]) -> dict[str, float]:
    """Kilograms that are not yet on each surface the row fits on."""
    fits = {"table": True, "large_stand": True, "small_stand": scene["small_stand"].size[0] >= ROW}
    return {
        surface: round(sum(scene[name].mass for name in BLOCK if scene[name].on != surface), 3)
        for surface in fits
        if fits[surface]
    }


def best_surface(scene: dict[str, Item]) -> str:
    """The surface to which the least weight has to be moved."""
    weight = weight_to_move(scene)
    return min(weight, key=weight.__getitem__)


def align(rng: np.random.Generator, share: float) -> list[Item]:
    kind, on_small, on_large, on_table, ratio = next(row[1:] for row in ALIGN_KINDS if share < row[0])
    blocks = {
        name: {**block, "mass": round(ratio * SMALL["mass"], 3)} if block is BIG else block
        for name, block in BLOCK.items()
    }
    length = rng.uniform(*SMALL_STAND_LENGTH[kind])
    size = (round(float(length), 4), SMALL_STAND_DEPTH, STAND_SIZE[2])

    def stands() -> tuple[Item, Item]:
        large = Item(
            "large_stand",
            STAND_ASSET,
            STAND_SIZE,
            (0.12 + rng.uniform(-0.02, 0.02), -0.10 + rng.uniform(-0.015, 0.015), 0.0),
            either_way(rng, 8, 16),
        )
        small = Item(
            "small_stand",
            STAND_ASSET,
            size,
            (-0.215 + rng.uniform(-0.02, 0.02), -0.12 + rng.uniform(-0.02, 0.02), 0.0),
            # Turned further to the left, its far end is out of the right hand's reach for the set square.
            float(rng.uniform(-25, -10) if rng.random() < 0.5 else rng.uniform(10, 16)),
            scale=(size[0] / STAND_SIZE[0], size[1] / STAND_SIZE[1], 1.0),
        )
        need(turn(large.yaw, small.yaw) >= 8 and gap(large.corners, small.corners) >= STAND_GAP)
        return large, small

    large, small = draw(stands)

    def set_square() -> Item:
        spot = (rng.uniform(-0.03, 0.03), -0.275 + rng.uniform(-0.01, 0.01), 0.0)
        yaw = either_way(rng, 3, 8)
        ruler = Item("ruler", "Rigid/triangular_prism/0", (0.55, 0.027, 0.020), spot, yaw, mass=0.06)
        need(min(turn(yaw, stand.yaw) for stand in (large, small)) >= 3)
        need(min(gap(ruler.corners, other.corners) for other in (large, small)) >= 0.025)
        return ruler

    ruler = draw(set_square)

    def on(surface: Item, name: str, kind: dict, margin: float, most: float = 45) -> Item:
        """A block anywhere on a stand, turned against its edges. Its heading decides how much room is left."""
        yaw = surface.yaw + either_way(rng, 12, most)
        half = (
            kind["size"][0]
            / 2
            * (abs(math.cos(math.radians(yaw - surface.yaw))) + math.sin(math.radians(turn(yaw, surface.yaw))))
        )
        room = np.array(surface.size[:2]) / 2 - margin - half
        need(bool((room > 0).all()))
        x, y = surface.rotation @ rng.uniform(-room, room) + np.array(surface.pos[:2])
        block = Item(name, pos=(x, y, surface.top), yaw=(yaw + 90 * rng.integers(4)) % 360, on=surface.name, **kind)
        need(inset(block, surface) >= margin - 1e-9)
        return block

    def standing(surface: Item, names: tuple[str, ...], margin: float, most: float) -> list[Item]:
        """One or two blocks on a stand; the first is turned by at most ``most``."""
        placed = [on(surface, name, blocks[name], margin, most if i == 0 else 45) for i, name in enumerate(names)]
        if len(placed) == 2:
            first, second = placed
            need(turn(first.yaw, second.yaw) >= 10)
            # Two squares closer than their inner circles plus the gap cannot be far enough apart.
            need(math.dist(first.pos, second.pos) >= 0.02 + 0.015 + 0.015)
            need(gap(first.corners, second.corners) >= 0.015)
        return placed

    def lying_on_table() -> Item:
        # Between the stands: behind the large one a hand cannot come down without touching it.
        spot = (rng.uniform(-0.14, -0.07), rng.uniform(0.0, 0.08), 0.0)
        block = Item(on_table, pos=spot, yaw=float(rng.uniform(0, 90)), **blocks[on_table])
        need(min(turn(block.yaw, other.yaw) for other in (large, small, ruler)) >= 12)
        need(min(gap(block.corners, other.corners) for other in (large, small, ruler)) >= 0.025)
        return block

    first = draw(lambda: standing(small, on_small, 0.008, 45), 4000)

    def rest() -> list[Item]:
        blocks = standing(large, on_large, 0.015, STANDING_TURN)
        # The three blocks on the stands do not happen to be in line already.
        need(out_of_line(*first, *blocks) >= 0.012)
        return blocks

    return [large, small, *first, *draw(rest, 4000), draw(lying_on_table), ruler]


# push_T_two_targets ---------------------------------------------------------------------------------------

T_SCALE = {"small": 1.0, "medium": 1.2, "big": 1.6}
RED, SLATE = [0.75, 0.05, 0.05], [0.10, 0.17, 0.33]
PAD_NARROWER = 6.4 / 6.8  # the pad's bar is 8 mm wider than the T's but its length only 4 mm: even out the rim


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


def pad(kind: str, name: str, x: float, y: float, yaw: float) -> Item:
    s = T_SCALE[kind]
    return Item(
        name,
        "Geometry/t_cushion/0",
        (0.084 * s, 0.064 * s, 0.0001),
        (x, y, 0.0),
        yaw % 360,
        scale=(s, s * PAD_NARROWER, 1.0),
        visual={"color": RED},
        outline="t",
    )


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
    bends = bends[_free(bends, obstacles) >= radius]
    lengths = np.linalg.norm(bends - s, axis=1) + np.linalg.norm(bends - g, axis=1)
    for index in np.argsort(lengths):
        if lengths[index] > limit * np.linalg.norm(g - s):
            break
        bend = bends[index]
        way = np.concatenate([s + share * (bend - s), bend + share * (g - bend)])
        if _free(way, obstacles).min() >= radius:
            return [bend, g], float(lengths[index])
    return [], math.inf


# The kinds of scene: which size the smaller pad is made for, and whether that block starts near the pad or on the
# other side of the table. No habit ("the near one", "the far one", "the smallest") is right in all of them.
PUSH_KINDS = [(0.25, "small", False), (0.5, "medium", False), (0.75, "small", True), (1.0, "medium", True)]


SEEN = 0.7  # share of every object that some camera shows while the arms are still at rest


def in_sight(item: Item) -> bool:
    from task.RoboDojo.next_gen.pilots import sight

    return max(sight.shown(item).values()) >= SEEN


def push_t(rng: np.random.Generator, share: float) -> list[Item]:
    size, near = next((size, near) for upto, size, near in PUSH_KINDS if share < upto)
    other = {"small": "medium", "medium": "small"}[size]

    def around(x: float, y: float, dx: float, dy: float) -> tuple[float, float]:
        return x + rng.uniform(-dx, dx), y + rng.uniform(-dy, dy)

    def turned(from_yaw: float) -> float:
        """A heading clearly different from ``from_yaw`` that is not a multiple of 90 degrees off it."""
        yaw = from_yaw + either_way(rng, 35, 145)
        need(turn(yaw, from_yaw) >= 10 and turn(yaw) >= 8)
        return yaw

    def pads() -> tuple[Item, Item]:
        small = pad(size, "outline_small", *around(0.25, -0.225, 0.03, 0.025), rng.uniform(0, 360))
        big = pad("big", "outline_big", *around(0.01, -0.085, 0.03, 0.02), rng.uniform(0, 360))
        need(turn(small.yaw) >= 10 and turn(big.yaw) >= 10 and turn(big.yaw, small.yaw) >= 10)
        need(math.dist(small.pos, big.pos) >= 0.24)
        return small, big

    small_pad, big_pad = draw(pads)

    def big_t() -> Item:
        """The big T starts across the far side of the small outline, so it has to leave first."""
        angle = math.radians(rng.uniform(55, 125))
        away = rng.uniform(0.075, 0.105)
        x, y = small_pad.pos[0] + away * math.cos(angle), small_pad.pos[1] + away * math.sin(angle)
        block = tee("big", "t_big", x, y, turned(big_pad.yaw))
        need(0.11 <= covered(block, small_pad) <= 0.32)
        need(turn(block.yaw, small_pad.yaw) >= 8)
        need(must_give_way(block, small_pad, size) >= 0.020)
        need(clear(block, big_pad) >= 0.03 and in_sight(block))
        return block

    big = draw(big_t, 500)

    def far_t() -> Item:
        kind, name = (other, "t_spare") if near else (size, "t_match")
        # Beside the hand, not under it: at 0.30 to 0.40 the hand at rest hides a block from the head camera.
        block = tee(kind, name, *around(-0.255, -0.205, 0.025, 0.045), turned(small_pad.yaw))
        need(clear(block, big_pad) >= 0.03 and in_sight(block))
        need(min(turn(block.yaw, thing.yaw) for thing in (big, big_pad)) >= 8)
        return block

    far = draw(far_t)

    def near_t() -> Item:
        away, angle = rng.uniform(0.145, 0.175), math.radians(rng.uniform(160, 200))
        x, y = small_pad.pos[0] + away * math.cos(angle), small_pad.pos[1] + away * math.sin(angle)
        need(y >= -0.25)
        yaw = turned(small_pad.yaw)
        need(min(turn(yaw, thing.yaw) for thing in (big, big_pad, far)) >= 8)
        kind, name = (size, "t_match") if near else (other, "t_spare")
        block = tee(kind, name, x, y, yaw)
        need(min(clear(block, thing) for thing in (small_pad, big_pad, big, far)) >= 0.025 and in_sight(block))
        start, goal, middle = (np.array(item.pos[:2]) for item in (far, small_pad, block))
        need(_segment_distance(middle, start, goal) <= 0.035)  # it stands in the way of the far one
        match, spare = (block, far) if near else (far, block)
        home = tee("big", "t_big", *big_pad.pos[:2], big_pad.yaw)
        length = way_round(match.pos, small_pad.pos, [spare, home], passing(match), 1.12)[1]
        need(length <= 1.12 * math.dist(match.pos, small_pad.pos))
        length = way_round(big.pos, big_pad.pos, [block, far], passing(big), 1.12)[1]
        need(length <= 1.12 * math.dist(big.pos, big_pad.pos))
        return block

    items = [small_pad, big_pad, big, draw(near_t, 200), far]
    if rng.random() < 0.5:  # the far block may be on either side, so neither arm is favoured
        for item in items:
            item.pos = (-item.pos[0], *item.pos[1:])
            item.yaw = (180.0 - item.yaw) % 360
    return items


def straight_home_hits(big: Item, big_pad: Item, others: list[Item]) -> bool:
    """Whether the big T runs into another block if it is slid straight to its pad, turning evenly on the way."""
    start, goal = np.array(big.pos[:2]), np.array(big_pad.pos[:2])
    turned = (big_pad.yaw - big.yaw + 180.0) % 360.0 - 180.0
    way = (tee("big", "t", *(start + s * (goal - start)), big.yaw + s * turned) for s in np.linspace(0, 1, 41))
    return any(clear(block, other) <= 0 for block in way for other in others)


def must_give_way(big: Item, small_pad: Item, size: str) -> float:
    """How far the big T has to be shoved, at least, before the block of that size can lie on the smaller pad."""
    home, least = tee(size, "home", *small_pad.pos[:2], small_pad.yaw), math.inf
    for angle in np.radians(np.arange(0, 360, 15)):
        low, high = 0.0, 0.12
        while high - low > 0.0005:
            middle = (low + high) / 2
            x, y = big.pos[0] + middle * math.cos(angle), big.pos[1] + middle * math.sin(angle)
            low, high = (low, middle) if clear(tee("big", "big", x, y, big.yaw), home) > 0 else (middle, high)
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


def _within(points: np.ndarray, polygon: np.ndarray) -> np.ndarray:
    """Which points lie inside a convex polygon given counter-clockwise."""
    edges = np.roll(polygon, -1, axis=0) - polygon
    rel = points[:, None, :] - polygon[None, :, :]
    return np.all(edges[None, :, 0] * rel[:, :, 1] - edges[None, :, 1] * rel[:, :, 0] >= 0, axis=1)


# pack_objects_into_box_knapsack ---------------------------------------------------------------------------

# Wider, so that the best set goes in with 2 cm to spare, a little less deep, and low: the gripper's fingers get
# down between an item and a wall only where the wall is low.
BOX_SCALE = (1.085, 0.9425, 0.36)
BOX_FLOOR = (0.180, 0.173)  # inner floor along and across the box, after scaling
BOX_FLOOR_AT = (-0.005, 0.0)  # its centre in the frame of the box's outline (the flaps are not alike)
BOX_BASE = 0.0012  # thickness of the bottom
MUD = [0.045, 0.022, 0.008]  # the instruction calls the shoe muddy, so it has to look like that
GOODS = {  # name: (asset, mass)
    "shoe": ("Rigid/shoe/6", 0.32),
    "toothbrush": ("Rigid/electric_toothbrush/0", 0.08),
    "car": ("Rigid/car/0", 0.45),
    "hammer": ("Rigid/hammer/2", 0.35),
    "power_bank": ("Rigid/power_bank/2", 0.22),
    "tape": ("Rigid/correction_tape/0", 0.12),
}
SPOILS = [("shoe", "toothbrush", "toothbrush"), ("hammer", "car", "car")]  # packed together, the third is lost
# As it is, the tape would all but fit in beside the best set. The power bank and the car are made too long to lie
# beside the handle of the hammer: with its head behind them there is not enough floor.
SCALES = {"tape": (1.0, 1.25, 1.0), "power_bank": (1.0, 1.12, 1.0), "car": (1.08, 1.0, 1.0)}


def arrives(names, values: dict[str, int]) -> int:
    """What a load is worth after the ride."""
    lost = {loser for a, b, loser in SPOILS if a in names and b in names}
    return sum(values[name] for name in names if name not in lost)


def loads(items: dict[str, Item]) -> list[tuple[int, tuple[str, ...]]]:
    """Every load that fits side by side, the best one first; of two that are worth the same, the smaller one."""
    values = {name: items[name].value for name in GOODS}
    sets = [names for count in range(1, len(GOODS) + 1) for names in combinations(GOODS, count)]
    fitting = [names for names in sets if sum(items[name].size[1] for name in names) <= BOX_FLOOR[1]]
    return sorted(((arrives(names, values), names) for names in fitting), key=lambda load: (-load[0], len(load[1])))


# The kinds of scene, by what is worth taking. No habit ("shoe out", "the three that lie lowest", "the dearest of
# each pair", "neither mud nor steel") is right in more than half of them.
LOADS = [
    (1 / 4, ("toothbrush", "hammer", "power_bank")),
    (1 / 2, ("toothbrush", "car", "power_bank")),
    (2 / 3, ("shoe", "power_bank")),
    (5 / 6, ("shoe", "hammer")),
    (1.0, ("shoe", "car")),
]
LEAD = (1.03, 1.08)  # the best load over the second best one


@lru_cache(1)
def price_lists() -> dict[tuple[str, ...], np.ndarray]:
    """For each kind of scene every list of values that makes it the best load by ``LEAD``, in the order of ``GOODS``."""
    ranges = [range(35, 125, 5), range(30, 85, 5), range(15, 75, 5), range(15, 75, 5), range(10, 75, 5)]
    lists = np.array(np.meshgrid(*ranges, indexing="ij")).reshape(5, -1).T
    ordered = np.sort(lists, axis=1)
    lists = lists[(np.diff(ordered, axis=1) > 0).all(axis=1) & (lists[:, 0] == ordered[:, -1])]
    column = {name: lists[:, i] for i, name in enumerate(list(GOODS)[:5])}
    wanted = [names for _, names in LOADS]
    worth = np.stack([sum(column[name] for name in names) for names in wanted], axis=1)
    lead = np.sort(worth, axis=1)[:, -1] / np.sort(worth, axis=1)[:, -2]
    close = (LEAD[0] <= lead) & (lead <= LEAD[1])
    found = {names: close & (worth.argmax(axis=1) == i) for i, names in enumerate(wanted)}
    # Who forgets that steel breaks the car takes the hammer instead of the power bank.
    found["toothbrush", "car", "power_bank"] &= column["hammer"] > column["power_bank"]
    return {names: lists[chosen] for names, chosen in found.items()}


def shoe_against_the_rest(lists: np.ndarray) -> np.ndarray:
    """What the shoe is worth more than the toothbrush, plus what else would have to stay out for the shoe: the lesser
    of the power bank and the dearer one of car and hammer; as a share of the shoe's value. The first has to outweigh
    the second for the shoe to pay off."""
    shoe, toothbrush, car, hammer, power_bank = lists.T
    return (shoe - toothbrush + np.minimum(power_bank, np.maximum(car, hammer))) / shoe


def prices(rng: np.random.Generator, items: dict[str, Item], wanted: tuple[str, ...]) -> None:
    """Values with which ``wanted`` is the best load. The two sides of the sum are drawn from the same range for every
    kind of scene, so that neither of them, nor a glance at one price, tells the kind."""
    lists = price_lists()[wanted]
    away = np.abs(shoe_against_the_rest(lists) - rng.uniform(0.4, 1.0))
    alike = lists[away <= max(0.03, away.min())]
    worth = dict(zip(GOODS, alike[rng.integers(len(alike))].tolist(), strict=False))
    for name, item in items.items():
        item.value = 0 if name == "tape" else worth.get(name)
    ranked = loads(items)
    need(all(set(wanted) <= set(names) for value, names in ranked if value == ranked[0][0]))  # no ties
    second = next(value for value, _ in ranked if value < ranked[0][0])
    need(LEAD[0] <= ranked[0][0] / second <= LEAD[1])


def pack(rng: np.random.Generator, share: float) -> list[Item]:
    box = lying(
        "box",
        "Rigid/box/0",
        (rng.uniform(-0.02, 0.02), rng.uniform(-0.10, -0.07)),
        either_way(rng, 8, 20),
        scale=BOX_SCALE,
        mass=0.8,
    )
    inside = box.rotation @ (np.array(BOX_FLOOR_AT) + rng.uniform(-0.003, 0.003, 2)) + np.array(box.pos[:2])
    asset, mass = GOODS["tape"]
    tape = lying(
        "tape", asset, (*inside, BOX_BASE), box.yaw + either_way(rng, 38, 46), scale=SCALES["tape"], mass=mass, on="box"
    )
    placed = [box]

    def beside(name: str) -> Item:
        zone = rng.integers(5)
        if zone == 4:
            x, y = rng.uniform(-0.14, 0.14), rng.uniform(-0.31, -0.27)
        else:
            x, y = rng.uniform(0.22, 0.40) * (1 if zone % 2 else -1), rng.uniform(-0.27, -0.03)
        asset, mass = GOODS[name]
        visual = {"color": MUD} if name == "shoe" else {}
        scale = SCALES.get(name, (1.0, 1.0, 1.0))
        item = lying(name, asset, (x, y), rng.uniform(0, 360), scale=scale, mass=mass, visual=visual)
        need(all(clear(item, other) >= 0.025 for other in placed))
        need(turn(item.yaw) >= 5 and all(turn(item.yaw, other.yaw) >= 5 for other in placed))
        need(float(item.corners[:, 1].min()) >= -0.35 and float(np.abs(item.corners[:, 0]).max()) <= 0.48)
        need(in_sight(item))
        return item

    for name in rng.permutation(["shoe", "toothbrush", "hammer", "car", "power_bank"]):
        placed.append(draw(lambda name=name: beside(str(name))))
    items = {item.name: item for item in [placed[0], tape, *placed[1:]]}
    wanted = next(names for upto, names in LOADS if share < upto)
    draw(lambda: prices(rng, items, wanted) or True, 4000)
    return list(items.values())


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

    plans = row_plans(0 if share < ROW_COMPLETE else 1)
    standing, places = plans[rng.integers(len(plans))]
    row = [
        doll(name, rank, (*mats[place].pos[:2], MAT_HEIGHT), f"mat{place}")
        for name, rank, place in zip(ON_MATS, standing, places, strict=True)
    ]

    def three() -> list[Item]:
        spots = [
            (0.27 + rng.uniform(-0.03, 0.03), -0.23 + rng.uniform(-0.025, 0.025)),
            (0.02 + rng.uniform(-0.03, 0.03), -0.24 + rng.uniform(-0.025, 0.025)),
            (-0.24 + rng.uniform(-0.03, 0.03), -0.23 + rng.uniform(-0.03, 0.03)),
        ]
        found = [
            lying(name, BOWL_ASSET[name], (side * x, y), rng.uniform(0, 360), outline="disc", mass=BOWL_MASS[name])
            for name, (x, y) in zip(rng.permutation(list(BOWL_ASSET)).tolist(), spots, strict=True)
        ]
        need(all(clear(a, b) >= 0.035 for i, a in enumerate(found) for b in [*found[i + 1 :], *mats]))
        heights = [bowl.pos[1] for bowl in found]
        need(max(heights) - min(heights) >= 0.02)  # not in a line of their own
        return sorted(found, key=lambda bowl: list(BOWL_ASSET).index(bowl.name))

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
    return list(items.values())


CARRY = 0.62  # as far as a hand reaches that is tilted by 30 degrees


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

MUG_AXIS = np.array([-0.0136, 0.0])  # of the cavity, from the middle of the outline; the handle points to +x
MUG_RADIUS, MUG_FLOOR, MUG_DEPTH = 0.0290, 0.0059, 0.0688  # of the cavity; its floor is above the underside
MUG_AREA = math.pi * MUG_RADIUS**2
# What the bottle holds, in layers of particles, and the levels in both mugs added up once it is empty (m). Measured
# with ``liquid.py``, less the 0.5 mm that stay behind in the bottle. More than 34 layers do not fit into it.
WATER = {25: 0.0539, 26: 0.0560, 29: 0.0623, 30: 0.0641, 33: 0.0702, 34: 0.0722}
# (up to which share of the scenes, height of the red line above the inner floor, what the bottle holds). In a quarter
# of the scenes nothing but water is needed, and 7 mm of it are left over; in 40 percent the bottle is about 9 mm short
# for both mugs, in 35 about 17 mm. A low line does not promise that the water suffices, and a high one does not tell
# which gap it will be.
KINDS = (
    (0.125, 0.0316, 33),
    (0.250, 0.0326, 34),
    (0.300, 0.0316, 25),
    (0.350, 0.0326, 26),
    (0.500, 0.0399, 33),
    (0.650, 0.0408, 34),
    (0.825, 0.0399, 29),
    (1.000, 0.0408, 30),
)
STONES = {  # width, depth, height, or for a round one diameter, height
    "small_cube": (0.0285, 0.0285, 0.0285),
    # Round, because the corners of a cube that lifts the water as much divide it into pockets that take long to even
    # out; flat, so that it ends well under water: what lies on a stone that sticks out runs off for 400 commands.
    "cylinder": (0.0445, 0.031),
    "wide_cube": (0.048, 0.048, 0.048),  # narrower than a mug, but its corners do not go in
}
ROUNDED = 0.92  # how far a stone's corners are apart, as a share of what sharp ones would be; measured on the mesh
STONE_ASSET = {"small_cube": "Rigid/block/20", "cylinder": "Rigid/minus/0", "wide_cube": "Rigid/block/7"}
SOLIDS = ("solid_1", "solid_2", "solid_3")  # the three stones, dealt out anew in every scene
SOLID_DENSITY, STONE = 2400, [0.05, 0.05, 0.048]  # a light material would float


def mug_axis(mug: Item) -> np.ndarray:
    """The middle of the mug's opening, x and y."""
    return np.array(mug.pos[:2]) + mug.rotation @ MUG_AXIS


# A stone that is put into standing water comes to rest on a layer of it, and water keeps a little distance from a cube.
# Measured with ``liquid.py``.
UNDER_STONE, KEPT_OFF = 0.003, 1.04


def footprint(size) -> float:
    """Area that a solid (width, depth, height) or (diameter, height) covers (m2)."""
    return math.pi * size[0] ** 2 / 4 if len(size) == 2 else size[0] * size[1]


def volume(size) -> float:
    return footprint(size) * size[-1]


def pushed_aside(size, level: float) -> float:
    """How much water a solid in a mug pushes aside if the water stands at ``level`` (m3)."""
    return footprint(size) * min(max(level - UNDER_STONE, 0.0), size[-1] * (1.0 if len(size) == 2 else KEPT_OFF))


def level_with(liquid: float, solids=()) -> float:
    """Level in a mug whose liquid alone would stand ``liquid`` metres high, with solids standing in it side by
    side: they push it up as far as they are under the surface."""
    low, high = 0.0, 0.5
    for _ in range(60):
        level = (low + high) / 2
        under = sum(pushed_aside(size, level) for size in solids)
        low, high = (level, high) if level * MUG_AREA - under < liquid * MUG_AREA else (low, level)
    return level


MUG_ORIGIN = 0.0381  # of the mug's own frame, above its underside


def line_of(items: dict[str, Item]) -> float:
    """Height of the red line in the mugs of this scene, above their inner floor."""
    return round(items["mug_a"].visual["line"]["height"] + MUG_ORIGIN - MUG_FLOOR, 5)


def water_of(items: dict[str, Item]) -> float:
    """How high the water in the bottle would stand in one empty mug."""
    return WATER[items["bottle"].visual["layers"]]


def shape_of(item: Item) -> tuple[float, ...]:
    """The size of a stone as in ``STONES``."""
    return (item.size[0], item.size[2]) if item.outline == "disc" else item.size


def solids_of(items: dict[str, Item]) -> dict[str, tuple[float, ...]]:
    return {name: shape_of(items[name]) for name in SOLIDS}


def stone_of(item: Item) -> str:
    """Which of ``STONES`` this is."""
    own = shape_of(item)
    alike = [name for name, size in STONES.items() if len(size) == len(own)]
    return min(alike, key=lambda name: math.dist(STONES[name], own))


def goes_in(size) -> bool:
    """Whether a solid drops into a mug: in no position are its corners further apart than the mug is wide."""
    return corners_of(size) < 2 * MUG_RADIUS


def corners_of(size) -> float:
    """How far the corners of a stone are apart, across its slimmest section; for a round one, its diameter."""
    return size[0] if len(size) == 2 else ROUNDED * math.hypot(*sorted(size)[:2])


def lacks(items: dict[str, Item], solids=()) -> float:
    """How much water is missing for both lines once ``solids`` stand in the mugs, as a height in one mug."""
    line = line_of(items)
    under = sum(pushed_aside(size, line) for size in solids)
    return 2 * line - under / MUG_AREA - water_of(items)


def closes_gap(items: dict[str, Item], name: str) -> bool:
    """Whether this one solid brings both mugs to within 3.3 mm of the line, if the water is shared well."""
    size = shape_of(items[name])
    return goes_in(size) and lacks(items, [size]) < 2 * 0.0033


def off_with(items: dict[str, Item], name: str) -> float:
    """Where the second mug ends, against the line, when the first is at the line, the bottle is empty and the
    solid ``name`` goes in after that."""
    line = line_of(items)
    return level_with(water_of(items) - line, [shape_of(items[name])]) - line


def fitting(items: dict[str, Item]) -> str | None:
    """The smallest solid that makes up for the water that is missing, if any is."""
    if lacks(items) <= 0:
        return None
    return min((name for name in SOLIDS if closes_gap(items, name)), key=lambda name: volume(shape_of(items[name])))


def pour(rng: np.random.Generator, share: float) -> list[Item]:
    """Two mugs in the middle, the bottle on one side; the solids lie anywhere around them."""
    side = float(rng.choice([-1.0, 1.0]))
    above, layers = next(kind[1:] for kind in KINDS if share < kind[0])
    height = round(above + MUG_FLOOR - MUG_ORIGIN, 5)
    line = {"centre": MUG_AXIS.tolist(), "radius": MUG_RADIUS - 0.0004, "height": height}

    def mug(name: str, x: float) -> Item:
        spot = (x + rng.uniform(-0.015, 0.015), -0.14 + rng.uniform(-0.02, 0.02))
        return lying(name, "Rigid/mug/15", spot, rng.uniform(0, 360), mass=0.5, visual={"line": line})

    def mugs() -> list[Item]:
        pair = [mug("mug_a", side * 0.065), mug("mug_b", side * -0.08)]
        need(clear(*pair) >= 0.05 and abs(pair[0].pos[1] - pair[1].pos[1]) >= 0.01)
        return pair

    placed = draw(mugs)
    spot = (side * (0.27 + rng.uniform(-0.03, 0.04)), -0.10 + rng.uniform(-0.05, 0.05))
    look = {"mass": 0.15, "outline": "disc", "visual": {"layers": layers}}
    placed.append(lying("bottle", "Rigid/wuliangye/0", spot, rng.uniform(0, 360), **look))
    need(all(clear(placed[-1], mug) >= 0.07 for mug in placed[:-1]))

    def solid(name: str, stone: str) -> Item:
        size, asset, outline = STONES[stone], STONE_ASSET[stone], "disc" if len(STONES[stone]) == 2 else "box"
        full = (size[0], *size) if outline == "disc" else size
        scale = tuple(round(v / own, 6) for v, own in zip(full, FRAMES[asset]["size"], strict=True))
        spot = (rng.uniform(-0.32, 0.32), rng.uniform(-0.30, 0.02))
        look = {"mass": round(SOLID_DENSITY * volume(size), 4), "visual": {"color": STONE}, "outline": outline}
        item = lying(name, asset, spot, rng.uniform(0, 90), scale=scale, **look)
        need(all(clear(item, other) >= 0.05 for other in placed))
        need(all(turn(item.yaw, other.yaw) >= 5 for other in placed if other.name in SOLIDS) and turn(item.yaw) >= 5)
        need(in_sight(item))
        return item

    for name, stone in zip(SOLIDS, rng.permutation(list(STONES)), strict=True):
        placed.append(draw(lambda name=name, stone=str(stone): solid(name, stone)))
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
LIQUID_HEIGHT, LAYER, WIDER = 0.070, 0.003, 1.08  # its own height, how far particles are apart, 2.92 cm in radius now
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


@lru_cache(maxsize=8)
def _sample(pilot: str, seed: int, attempts: int = 200) -> dict[str, Item]:
    rng = np.random.default_rng([zlib.crc32(pilot.encode()), seed])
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


def worded(instruction: str, params: dict) -> str:
    """The instruction as the robot gets it: with the values of this scene, if it names any."""
    known = dict(zip(GOODS, params.get("values", ()), strict=False))
    if "big_weight" in params:
        known["ratio"] = RATIOS[round(params["big_weight"] / SMALL["mass"], 2)]
    return " ".join(instruction.format(**known).split())


def episode_params(items: dict[str, Item]) -> dict:
    """What differs from scene to scene and has to be told to the scoring."""
    params = {}
    if "small_stand" in items:
        params["small_top"] = [round(edge, 4) for edge in items["small_stand"].size[:2]]
        params["least_weight"] = min(weight_to_move(items).values())
        params["big_weight"] = items["big0"].mass
        params["weights"] = [items[name].mass for name in ("big0", "small0", "small1", "big1")]
    if "doll_in_big" in items:
        params["own_mats"] = {name: [f"slot{mat}"] for name, mat in own_mats(items).items()}
        params["turned_mats"] = {name: [f"slot{4 - mat}"] for name, mat in own_mats(items).items()}
        params["heights"] = [round(items[name].size[2], 4) for name in DOLLS]
        params["fewest_pickups"] = 4 + len(to_shift(items))
    if "tape" in items:
        ranked = loads(items)
        params["values"] = [items[name].value for name in GOODS]
        params |= {f"worth_{name}": items[name].value for name in GOODS if name != "tape"}
        params["best"] = ranked[0][0]
        params["n_best"] = len(ranked[0][1])
        params["next_best"] = next(value for value, _ in ranked if value < ranked[0][0])
    if "bottle" in items:
        params["line"] = line_of(items)
        bulk = {name: round(1e6 * volume(size), 1) for name, size in solids_of(items).items()}
        params |= {f"bulk_{name}": ml for name, ml in bulk.items()}
        params["needed"] = bulk[solid] if (solid := fitting(items)) else 0.0
        params["short"] = round(max(0.0, lacks(items)), 4)
        params["solid_sizes"] = [[round(v, 5) for v in size] for size in solids_of(items).values()]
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
            path.write_text(json.dumps(to_layout(sample(pilot, seed)), indent=1) + "\n")
        print(f"{pilot}: wrote layouts {first} to {last}")


if __name__ == "__main__":
    main()
