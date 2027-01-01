"""Where the T blocks and the red shapes of push T start, and which block belongs on which shape.

The 600 scenes are drawn beforehand by ``push_T_scenes.py`` and kept in ``push_T_scenes.jsonl``, one in each line: over all of
them together no simple habit may find the right answer too often, and that cannot be had by drawing one scene at a time.

A deal says which block lies on which red shape: the names of the blocks on ``outline_1``, ``outline_2`` and ``outline_3``.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from functools import cache, lru_cache
from itertools import pairwise, permutations
import json
import math
from pathlib import Path

import numpy as np

from kata import geometry as geo
from task.RoboDojo.next_gen.pilots.layouts import Item, Retry, clear, heading, within

TEES, REDS = ("t_small", "t_medium", "t_big"), ("outline_1", "outline_2", "outline_3")
T_SCALE = {"t_small": 1.0, "t_medium": 1.5, "t_big": 1.8}
RED, SLATE = [0.75, 0.05, 0.05], [0.10, 0.17, 0.33]
# The rectangles [x0, x1, y0, y1] that make up a block of scale 1, bar and stem, measured on its mesh.
T_BLOCK = ((-0.04, -0.02, -0.03, 0.03), (-0.02, 0.04, -0.01, 0.01))
# A red shape is made of two flat red squares, one scaled to its bar and one to its stem. The stem reaches a little under
# the bar and lies a little lower, so that no seam shows and the two do not flicker.
SQUARE, EDGE, THIN, LAP, LOWER = "Geometry/red_square/0", 0.05, 0.0001, 0.001, 0.00002
SPARE = 1e-4  # m2 that a run may leave less than any other deal could, so that nothing hangs on a hair
FILE = Path(__file__).parent.with_name("push_T_scenes.jsonl")

Deal = tuple[str, str, str]
Way = tuple[str, list[np.ndarray], float]  # a block, the points its middle goes through, its heading at the end


@dataclass
class Bar(Item):
    """The bar of a red shape. It knows the whole of it: ``shape`` are the rectangles of bar and stem in its own frame, and
    ``least`` is the area (m2) that each block leaves unmatched on it at best, at any heading."""

    shape: tuple = ()
    least: dict[str, float] = field(default_factory=dict)

    @property
    def whole(self) -> Item:
        return Item(self.name, self.asset, self.size, self.pos, self.yaw, outline="rects", rects=self.shape)


def scaled(shape, scale) -> tuple:
    sx, sy = scale
    return tuple(
        (round(x0 * sx, 6), round(x1 * sx, 6), round(y0 * sy, 6), round(y1 * sy, 6)) for x0, x1, y0, y1 in shape
    )


def tee(name: str, x: float, y: float, yaw: float) -> Item:
    s = T_SCALE[name]
    return Item(
        name,
        "Rigid/t/0",
        (0.08 * s, 0.06 * s, 0.015),
        (float(x), float(y), 0.0),
        yaw % 360,
        mass=round(0.35 * s * s, 3),
        scale=(s, s, 1.0),
        visual={"color": SLATE},
        outline="t",  # the name by which touch.py knows its shape; everything else reads rects
        rects=scaled(T_BLOCK, (s, s)),
    )


def red_shape(name: str, measures: dict, least, x: float, y: float, yaw: float) -> tuple[Bar, Item]:
    """Bar and stem of a red shape. ``measures`` (cm): thickness ``t`` of the bar and ``w`` of the stem, how far the bar
    reaches to either side of the stem's middle line, ``a`` and ``b``, and length ``L`` of the stem. ``x`` and ``y`` are the
    middle of the box around the whole of it."""
    t, w, a, b, long = (measures[key] / 100 for key in ("t", "w", "a", "b", "L"))
    aside = (a - b) / 2  # from the middle of the bar to the middle line of the stem
    shape = scaled(
        ((-t / 2, t / 2, -(a + b) / 2, (a + b) / 2), (t / 2, t / 2 + long, aside - w / 2, aside + w / 2)), (1, 1)
    )

    def square(label: str, along: float, across: float, length: float, width: float, low: float, **more):
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        place = (x + c * along - s * across, y + s * along + c * across, -low)
        kind, size = (Bar if more else Item), (length, width, THIN)
        scale = (length / EDGE, width / EDGE, 1.0)
        return kind(label, SQUARE, size, place, yaw % 360, scale=scale, visual={"color": RED}, **more)

    known = {block: area / 1e4 for block, area in zip(TEES, least, strict=True)}
    bar = square(name, -long / 2, 0.0, t, a + b, 0.0, shape=shape, least=known)
    return bar, square(f"stem_{name[-1]}", (t - LAP) / 2, aside, long + LAP, w, LOWER)


def rectangles(item: Item) -> list[list[float]]:
    """What a flat thing is made of, in its own frame."""
    length, width = item.size[:2]
    return [list(rect) for rect in item.rects or ((-length / 2, length / 2, -width / 2, width / 2),)]


def flat_area(rects) -> float:
    return float(sum((x1 - x0) * (y1 - y0) for x0, x1, y0, y1 in rects))


@cache
def drawn() -> list[dict]:
    return [json.loads(line) for line in FILE.read_text(encoding="utf-8").splitlines()]


def built(row: dict) -> list[Item]:
    """The things of a scene as they are kept in the file."""
    items = []
    for name, measures, least in zip(REDS, row["shapes"], row["least"], strict=True):
        items += red_shape(name, measures, least, *row["at"][name])
    return items + [tee(name, *row["at"][name]) for name in TEES]


def scene(rng: np.random.Generator, share: float) -> list[Item]:
    seed = rng.bit_generator.seed_seq.entropy[1]  # nothing is left to chance here
    return built(drawn()[seed % len(drawn())])


# Which block belongs where ---------------------------------------------------------------------------------


@lru_cache(maxsize=4096)
def best_place(name: str, shape: tuple) -> tuple[float, tuple[float, float, int]]:
    """The largest area (m2) that a block can cover of a red shape with their edges in line, and where it lies then, seen
    from the bar of the shape: x, y and quarter turns."""
    return geo.best_lay(scaled(T_BLOCK, (T_SCALE[name],) * 2), shape)


def home_of(items: dict[str, Item], name: str, red: str) -> Item:
    """The block ``name`` where it matches a red shape best."""
    bar = items[red]
    _, (x, y, quarter) = best_place(name, bar.shape)
    return tee(name, *(np.array(bar.pos[:2]) + bar.rotation @ (x, y)), bar.yaw + 90 * quarter)


def deals(items: dict[str, Item]) -> dict[Deal, float]:
    """All six deals, the best first, and the area (m2) that each leaves unmatched at least, over all three red shapes: red
    left showing plus block sticking out."""
    least = {
        deal: sum(items[red].least[name] for name, red in zip(deal, REDS, strict=True)) for deal in permutations(TEES)
    }
    return dict(sorted(least.items(), key=lambda entry: entry[1]))


def best_deal(items: dict[str, Item]) -> Deal:
    return next(iter(deals(items)))


def close_enough(items: dict[str, Item]) -> float:
    """What a run may leave unmatched more than the least (m2): a little less than what the next best deal leaves more."""
    best, second = list(deals(items).values())[:2]
    return second - best - SPARE


def homes(items: dict[str, Item], deal: Deal | None = None) -> dict[str, Item]:
    """Where the blocks lie when they are dealt out like that, by default as they should be."""
    return {name: home_of(items, name, red) for name, red in zip(deal or best_deal(items), REDS, strict=True)}


def share_covered(block: Item, bar: Bar) -> float:
    """How much a block covers of a red shape, as a share of the most that it can cover there."""
    one, other = (
        geo.rect_corners(rects, np.array([[*item.pos[:2], 0.0]]), np.radians([item.yaw]))
        for item, rects in ((block, block.rects), (bar, bar.shape))
    )
    laps = sum(float(geo.convex_overlap(one[:, i], other[:, j])[0]) for i in range(2) for j in range(2))
    return laps / best_place(block.name, bar.shape)[0]


def lies_across(items: dict[str, Item]) -> tuple[str, str]:
    """The block that lies across a red shape at the start, and that shape."""
    return max(
        ((name, red) for name in TEES for red in REDS), key=lambda pair: share_covered(items[pair[0]], items[pair[1]])
    )


def tempting_deals(items: dict[str, Item]) -> dict[str, Deal]:
    """What four simple habits choose: the biggest block on the biggest shape, the longest on the longest, the thickest on
    the thickest (equally thick ones by area), and the best single fit first, then the best of what is left."""

    def in_order(size) -> Deal:
        order = sorted(REDS, key=size)
        return tuple(TEES[order.index(red)] for red in REDS)

    left, found = [(items[red].least[name], name, red) for name in TEES for red in REDS], {}
    while left:
        _, name, red = min(left)
        found[red] = name
        left = [fit for fit in left if fit[1] != name and fit[2] != red]
    return {
        "biggest_on_biggest": in_order(lambda red: flat_area(items[red].shape)),
        "longest_on_longest": in_order(lambda red: items[red].shape[1][1] - items[red].shape[0][0]),
        "thickest_on_thickest": in_order(lambda red: (thickness(items[red].shape), flat_area(items[red].shape))),
        "best_single_fit_first": tuple(found[red] for red in REDS),
    }


def thickness(shape) -> float:
    """Of the bar of a T; its stem is as thick."""
    return round(shape[0][1] - shape[0][0], 4)


# Ways home -------------------------------------------------------------------------------------------------


# What stands at the robot's edge of the table, with some room around it: the feet of the arms, and the black plate under the
# head camera (x -0.15 to 0.15, up to y = -0.425) with 3 cm for the fingers. A block that is pushed against one of them climbs
# up in the hand.
FEET = [Item("foot", "", (0.16, 0.13, 0.10), (side * 0.30, -0.45, 0.0), 0.0) for side in (-1, 1)]
PLATE = Item("plate", "", (0.36, 0.20, 0.01), (0.0, -0.495, 0.0), 0.0)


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


def free_way(start, goal, blocks: list[Item], radius: float, limit: float = 1.5) -> tuple[list[np.ndarray], float]:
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


def within_push(x, y):
    """Whether an arm still pushes a block whose middle is there, with the hand nearly upright."""
    return np.minimum(np.hypot(x - 0.30, y + 0.45), np.hypot(x + 0.30, y + 0.45)) <= 0.52


def at_hand(x: float, y: float) -> bool:
    """Whether a block can be left there and taken up again. Closer to its own base an arm gets stuck."""
    return bool(abs(x) <= 0.34 and y >= -0.30 and within_push(x, y))


def apart(first: Item, second: Item, margin: float) -> bool:
    """Whether two footprints keep that distance. Blocks far from each other are told from their middles alone."""
    reach = (math.hypot(*first.size[:2]) + math.hypot(*second.size[:2])) / 2 + margin
    return math.dist(first.pos[:2], second.pos[:2]) >= reach or clear(first, second) >= margin


@lru_cache(maxsize=512)
def _pushes(lies: tuple, limit: float) -> list[Way] | None:
    items, goals = ({name: tee(name, *place) for name, place in some} for some in lies)
    best, least = None, math.inf
    for order in permutations(TEES):
        now, plan, total = dict(items), [], 0.0
        for name in order:
            block, there, others = now[name], goals[name], [now[other] for other in TEES if other != name]
            if min(clear(there, other) for other in others) < 0.004:
                break
            points, length = free_way(block.pos, there.pos, [*others, PLATE], passing(block), limit)
            if length > limit * max(math.dist(block.pos, there.pos), 0.02):
                break
            plan.append((name, points, there.yaw))
            now[name], total = there, total + length
        else:
            if total < least - 1e-9:
                best, least = plan, total
    return best


def pushes(items: dict[str, Item], deal: Deal | None = None, limit: float = 1.15) -> list[Way] | None:
    """The shortest order in which the blocks can be pushed home one after the other, each on a way that is free and at
    most ``limit`` times the straight one; None if there is no such order."""
    there = homes(items, deal)
    lies = tuple(tuple((name, (*some[name].pos[:2], some[name].yaw)) for name in TEES) for some in (items, there))
    return _pushes(lies, limit)


def shortest_push(items: dict[str, Item]) -> float:
    """How far the middles of the blocks travel at least (m): straight home, plus the arc that the middle describes when a
    hand at the bar turns the block (at 3.8 cm times its scale)."""
    total = 0.0
    for name, there in homes(items).items():
        arc = 0.038 * T_SCALE[name] * math.radians(heading(there.yaw, items[name].yaw))
        total += math.dist(items[name].pos[:2], there.pos[:2]) + arc
    return total


# Ways between any two places, for the wrong deals and for putting them right -------------------------------


def moved(block: Item, x: float, y: float, yaw: float) -> Item:
    return replace(block, pos=(float(x), float(y), 0.0), yaw=float(yaw))


def poses_along(start: Item, points, yaw: float, count: int = 12) -> list[tuple[np.ndarray, float]]:
    """Where the middle of a block is on its way along ``points``, and its heading, which turns evenly to ``yaw``."""
    points = [np.array(start.pos[:2]), *[np.asarray(p[:2], dtype=float) for p in points]]
    lengths = [float(np.linalg.norm(b - a)) for a, b in zip(points, points[1:])]
    total, turn = sum(lengths), (yaw - start.yaw + 180.0) % 360.0 - 180.0
    if total < 0.002:  # on the spot
        return [(points[-1], start.yaw + turn * i / count) for i in range(1, count + 1)]
    poses, done = [], 0.0
    for a, b, length in zip(points, points[1:], lengths):
        poses += [
            (a + (b - a) * i / count, start.yaw + turn * (done + length * i / count) / total)
            for i in range(1, count + 1)
        ]
        done += length
    return poses


TURNS = ("on the way", "first", "last")


def every_5_mm(start: Item, points, yaw: float, turn: str = "on the way") -> np.ndarray:
    """All the poses (x, y, degrees) of a block on its way, also while it is turned where it starts or where it ends."""
    spin, spot = (yaw - start.yaw + 180.0) % 360.0 - 180.0, np.array(start.pos[:2])
    before, after = start.yaw + spin * (turn == "first"), start.yaw + spin * (turn != "last")
    far = sum(math.dist(a, b) for a, b in pairwise([spot, *points]))
    way = poses_along(moved(start, *spot, before), points, after, max(math.ceil(far / len(points) / 0.005), 1))
    poses = [(spot, before), *way]
    if turn != "on the way":
        spun = [(spot if turn == "first" else way[-1][0], start.yaw + spin * n / 12) for n in range(13)]
        poses = [*spun, *poses] if turn == "first" else [*poses, *spun]
    return np.array([(*where, heading_) for where, heading_ in poses])


def bowed(start, points, size: float) -> list[np.ndarray]:
    """A straight way of at least 8 cm, bowed to one side by ``size`` (m). Any other way stays as it is."""
    a, b = np.array(start, dtype=float), np.asarray(points[-1], dtype=float)
    far = math.dist(a, b)
    if len(points) > 1 or far < 0.08:
        return points
    side = np.array([b[1] - a[1], a[0] - b[0]]) / far
    return [a + t * (b - a) + 4 * t * (1 - t) * size * side for t in np.linspace(0, 1, 9)[1:]]


def as_if_laid(name: str, bar: Bar, poses: np.ndarray) -> float:
    """How far a block on its way looks as if it had been laid on a red shape: the largest share of its best there that it
    covers in any of these poses in which it points at most 30 degrees away from that best place or from the red shape. A
    rest counts as a try from 85% on."""
    most, (_, _, quarter) = best_place(name, bar.shape)
    ahead = math.radians(bar.yaw)
    way = (poses[:, :2] - np.array(bar.pos[:2])) @ np.array(
        [(math.cos(ahead), -math.sin(ahead)), (math.sin(ahead), math.cos(ahead))]
    )
    off = poses[:, 2] - bar.yaw
    near = np.any([np.abs((off - 90 * q + 180) % 360 - 180) <= 30.02 for q in {0, quarter}], axis=0)
    if not near.any():
        return 0.0
    spots = np.column_stack([way[near], np.zeros(near.sum())])
    block = geo.rect_corners(scaled(T_BLOCK, (T_SCALE[name],) * 2), spots, np.radians(off[near]))
    red = geo.rect_corners(bar.shape, 0 * spots, 0 * spots[:, 0])
    return float(sum(geo.convex_overlap(block[:, i], red[:, j]) for i in range(2) for j in range(2)).max()) / most


def _room(block: Item, spots: np.ndarray, yaws: np.ndarray, others: list[Item]) -> np.ndarray:
    """For many poses of a block at once: at least so far (m) is it from the others, below 0 where it lies on one. Between
    two rectangles this is the widest gap along the sides of either."""
    turn = np.radians(yaws)
    sides = np.stack([np.cos(turn), np.sin(turn), -np.sin(turn), np.cos(turn)], axis=-1).reshape(-1, 2, 2)
    x0, x1, y0, y1 = np.array(block.rects).T
    corners = np.stack([np.stack(pair, axis=-1) for pair in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], axis=1)
    own = spots[:, None, None] + np.einsum("pck,nkd->npcd", corners, sides)  # pose, rectangle, corner
    theirs = np.array([part for other in others for part in other.parts])  # rectangle, corner
    fixed = np.array([other.rotation.T for other in others for _ in other.parts])

    def gaps(mine: np.ndarray, yours: np.ndarray) -> np.ndarray:
        return np.maximum(yours.min(axis=3) - mine.max(axis=3), mine.min(axis=3) - yours.max(axis=3))

    widest = np.full((len(spots), len(x0), len(theirs)), -np.inf)
    for axis in range(2):
        along = np.einsum("npcd,nd->npc", own, sides[:, axis]), np.einsum("qcd,nd->nqc", theirs, sides[:, axis])
        widest = np.maximum(widest, gaps(along[0][:, :, None], along[1][:, None]))
        along = np.einsum("npcd,qd->npqc", own, fixed[:, axis]), np.einsum("qcd,qd->qc", theirs, fixed[:, axis])
        widest = np.maximum(widest, gaps(along[0], along[1][None, None]))
    return widest.min(axis=(1, 2))


BENDS = np.stack([v.ravel() for v in np.meshgrid(np.arange(-0.36, 0.361, 0.03), np.arange(-0.33, 0.091, 0.03))], axis=1)


def way_past(block: Item, goal: Item, others: list[Item], room: float = 0.006) -> list[np.ndarray] | None:
    """The shortest way of a block to ``goal``, straight or with one bend, on which it stays ``room`` clear of the others
    while it turns evenly. Where it starts or ends closer to one of them, it must not get any closer than that."""
    start, end, others = np.array(block.pos[:2]), np.array(goal.pos[:2]), [*others, *FEET, PLATE]
    room = min(room, *(clear(there, other) - 0.0005 for there in (block, goal) for other in others))
    bends = np.concatenate([[end], BENDS[within_push(*BENDS.T)]])  # the first one is the straight way
    first, second = np.linalg.norm(bends - start, axis=1), np.linalg.norm(bends - end, axis=1)
    order = np.argsort(first + second, kind="stable")
    bends, first, second = bends[order], first[order, None], second[order, None]
    share = np.linspace(0.0, 1.0, 16)[None]
    legs = (
        start + share[..., None] * (bends - start)[:, None],
        bends[:, None] + share[..., None] * (end - bends)[:, None],
    )
    spots = np.concatenate(legs, axis=1)  # way, point, x and y
    done = np.concatenate([first * share, first + second * share], axis=1) / np.maximum(first + second, 1e-9)
    if len(done) and math.dist(start, end) < 0.002:  # it turns on the spot
        done[0] = np.linspace(0.0, 1.0, 32)
    yaws = block.yaw + ((goal.yaw - block.yaw + 180.0) % 360.0 - 180.0) * done
    middle = _free(spots.reshape(-1, 2), [part for other in others for part in other.parts])
    middle = middle.reshape(len(bends), 32).min(axis=1)
    for index in np.flatnonzero(middle >= block.size[1] / 6 + room):  # else the stem runs into something at any heading
        if middle[index] < math.hypot(*block.size[:2]) / 2 + room:
            if _room(block, spots[index], yaws[index], others).min() < room:
                continue
        return [end] if second[index] < 1e-9 else [bends[index], end]
    return None


def way_round(block: Item, goal: Item, others: list[Item], room: float = 0.006) -> list[np.ndarray] | None:
    """The shortest way of a block to ``goal`` with two bends that leads round another block: that one lies between it and
    the straight way."""
    start, end, blocks, others = np.array(block.pos[:2]), np.array(goal.pos[:2]), others, [*others, *FEET, PLATE]
    ahead = (end - start) / max(math.dist(start, end), 1e-9)
    beside, found = np.array([-ahead[1], ahead[0]]), []
    for other in blocks:
        middle = np.array(other.pos[:2])
        side = beside if (middle - start) @ beside > 0 else -beside
        for out in np.arange(0.08, 0.201, 0.02):
            for before in (0.02, 0.06, 0.10, 0.14):
                for after in (0.02, 0.06, 0.10, 0.14):
                    points = [middle + out * side - before * ahead, middle + out * side + after * ahead, end]
                    length = sum(math.dist(a, b) for a, b in zip([start, *points], points))
                    if all(within_push(*point) for point in points[:2]) and _inside(middle, [start, *points]):
                        found.append((length, points))
    for _, points in sorted(found, key=lambda entry: entry[0]):
        spots, yaws = zip(*poses_along(block, points, goal.yaw, 16))
        if _room(block, np.array(spots), np.array(yaws), others).min() >= room:
            return points
    return None


def _inside(point: np.ndarray, corners: list[np.ndarray]) -> bool:
    """Whether a point lies within a polygon."""
    crossed = False
    for a, b in zip(corners, [*corners[1:], corners[0]]):
        if (a[1] > point[1]) != (b[1] > point[1]):
            crossed ^= bool(point[0] < a[0] + (point[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]))
    return crossed


def beside(here: dict[str, Item], name: str, goals: dict[str, Item], reds: list[Item]) -> list[Item]:
    """Free places on the table for a block that is in the way, the nearest first: off the other blocks, off the places
    where they are going and off the red shapes."""
    block, found = here[name], []
    keep_off = [here[other] for other in TEES if other != name] + [goals[other] for other in goals] + reds
    x, y = np.meshgrid(np.arange(-0.34, 0.341, 0.02), np.arange(-0.30, 0.061, 0.02))
    spots = np.stack([x.ravel(), y.ravel()], axis=1)
    spots = np.array([spot for spot in spots if at_hand(*spot)])
    for index in np.argsort(np.linalg.norm(spots - np.array(block.pos[:2]), axis=1)):
        there = moved(block, *spots[index], block.yaw)
        if all(apart(there, other, 0.012) for other in keep_off):
            found.append(there)
            if len(found) == 4:
                break
    return found


def ways_to(here: dict[str, Item], goals: dict[str, Item], reds: list[Item], room: float = 0.006) -> list[Way]:
    """How the blocks get from where they lie by now to ``goals``, one after the other, in the order in which they travel
    least. Where every way is closed, the block that is in the way is first pushed aside."""

    known: dict = {}

    def way(now: dict[str, Item], name: str) -> list[np.ndarray] | None:
        key = name, *((*now[other].pos[:2], now[other].yaw) for other in TEES)
        if key not in known:
            others = [now[other] for other in TEES if other != name]
            fits = min(clear(goals[name], other) for other in others) >= 0.004
            known[key] = way_past(now[name], goals[name], others, room) if fits else None
        return known[key]

    def least(now: dict[str, Item], waiting: tuple[str, ...]) -> tuple[float, list[Way]] | None:
        if not waiting:
            return 0.0, []
        best = None
        for name in waiting:
            points = way(now, name)
            if points is None:
                continue
            rest = least({**now, name: goals[name]}, tuple(other for other in waiting if other != name))
            if rest is not None:
                stops = [np.array(now[name].pos[:2]), *points]
                total = rest[0] + sum(math.dist(a, b) for a, b in zip(stops, stops[1:]))
                if best is None or total < best[0]:
                    best = total, [(name, points, goals[name].yaw), *rest[1]]
        return best

    waiting = tuple(goals)
    if found := least(here, waiting):
        return found[1]
    options = []
    for name in waiting:
        for there in beside(here, name, goals, reds):
            points = way_past(here[name], there, [here[other] for other in TEES if other != name], room)
            rest = points and least({**here, name: there}, waiting)
            if rest:
                options.append(
                    (rest[0] + math.dist(here[name].pos[:2], there.pos[:2]), name, points, there.yaw, rest[1])
                )
    if not options:
        raise Retry
    _, name, points, yaw, rest = min(options, key=lambda option: option[0])
    return [(name, points, yaw), *rest]


# What the scripted executions do ------------------------------------------------------------------------------


def there_already(block: Item, goal: Item) -> bool:
    return math.dist(block.pos[:2], goal.pos[:2]) < 0.004 and heading(block.yaw, goal.yaw) < 4.0


def worst_way(items: dict[str, Item], name: str, way: float, angle: float) -> tuple[float, float, float]:
    """The direction in which a block that ends ``way`` (m) and ``angle`` (degrees) beside its place covers least."""
    red = REDS[best_deal(items).index(name)]
    home, round_ = home_of(items, name, red), np.radians(range(0, 360, 15))
    options = [(way * math.cos(a), way * math.sin(a), side * angle) for a in round_ for side in (-1, 1)]

    def covers(off) -> float:
        return share_covered(moved(home, home.pos[0] + off[0], home.pos[1] + off[1], home.yaw + off[2]), items[red])

    return min(options, key=covers)


def on_the_bar(items: dict[str, Item], name: str) -> np.ndarray:
    """Where a block lies when its bar is on the middle of the red bar of its shape."""
    bar = items[REDS[best_deal(items).index(name)]]
    return np.array(bar.pos[:2]) + bar.rotation @ (0.03 * T_SCALE[name], 0.0)


def wrong_deal(items: dict[str, Item], wrong: int) -> Deal:
    """The best deal in which exactly so many blocks lie on a wrong shape: two swapped, or all three."""
    best, *others = deals(items)
    return next(deal for deal in others if sum(a != b for a, b in zip(deal, best, strict=True)) == wrong)


def all_wrong(items: dict[str, Item]) -> list[Deal]:
    """The two deals in which no block lies where it belongs."""
    best = best_deal(items)
    return [deal for deal in deals(items) if all(a != b for a, b in zip(deal, best, strict=True))]


def first_wrong(items: dict[str, Item]) -> tuple[str, str] | None:
    """The block that is nearest to a wrong red shape with a free place on it, and that shape."""
    deal, found = best_deal(items), []
    for name in TEES:
        others = [items[other] for other in TEES if other != name]
        for red, own in zip(REDS, deal, strict=True):
            there = home_of(items, name, red)
            if own != name and min(clear(there, other) for other in others) >= 0.012 and at_hand(*there.pos[:2]):
                if way_past(items[name], there, others):
                    found.append((math.dist(items[name].pos[:2], there.pos[:2]), name, red))
    return min(found)[1:] if found else None


def half_way(items: dict[str, Item]) -> tuple[str, float] | None:
    """The first block of the plan that can wait on its way, off every red shape and the places of the others, and how far
    along it that is."""
    goals = homes(items)
    for name, points, _ in pushes(items):
        start = np.array(items[name].pos[:2])
        for share in (0.5, 0.6, 0.4, 0.7, 0.3):
            there = moved(items[name], *(start + share * (points[0] - start)), items[name].yaw)
            blocks = [thing for other in TEES if other != name for thing in (items[other], goals[other])]
            laid = max(share_covered(there, items[red]) for red in REDS)
            if laid < 0.5 and at_hand(*there.pos[:2]) and all(clear(there, block) >= 0.03 for block in blocks):
                return name, share
    return None


def goes_round(items: dict[str, Item]) -> bool:
    """Whether some block can go home round another one."""
    now = {name: items[name] for name in TEES}
    for name, there in ((name, homes(items)[name]) for name, *_ in pushes(items)):
        if way_round(now[name], there, [now[other] for other in TEES if other != name]):
            return True
        now[name] = there
    return False


# What can be seen ------------------------------------------------------------------------------------------


def covered(block: Item, surface: Item) -> float:
    """Share of the footprint of ``surface`` that lies under ``block`` (on a 2 mm grid)."""
    inside = total = 0
    for part in surface.parts:
        low, high = part.min(axis=0), part.max(axis=0)
        x, y = np.meshgrid(np.arange(low[0], high[0], 0.002), np.arange(low[1], high[1], 0.002))
        points = np.stack([x.ravel(), y.ravel()], axis=1)
        points = points[within(points, part)]
        total += len(points)
        inside += int(np.any([within(points, piece) for piece in block.parts], axis=0).sum())
    return inside / max(total, 1)


OUTER = ("far side of the bar", "one end of the bar", "other end of the bar", "end of the stem")


def edges_seen(bar: Bar, blocks: list[Item]) -> dict[str, float]:
    """How much (m) of every edge of a red shape the head camera sees past the arms at rest and the blocks."""
    from task.RoboDojo.next_gen.pilots import sight

    (x0, x1, y0, y1), (_, u1, v0, v1) = bar.shape
    edges = {
        "far side of the bar": ((x0, y0), (x0, y1)),
        "one end of the bar": ((x0, y0), (x1, y0)),
        "other end of the bar": ((x0, y1), (x1, y1)),
        "end of the stem": ((u1, v0), (u1, v1)),
        "one side of the stem": ((x1, v0), (u1, v0)),
        "other side of the stem": ((x1, v1), (u1, v1)),
        "one arm": ((x1, y0), (x1, v0)),
        "other arm": ((x1, v1), (x1, y1)),
    }
    camera, mask, seen = np.array(sight.CAMERAS["cam_head"][1]), sight.hidden()["cam_head"], {}
    for name, (a, b) in edges.items():
        along = np.linspace(0, 1, 40)[:, None]
        points = (np.array(a) + along * (np.array(b) - a)) @ bar.rotation.T + np.array(bar.pos[:2])
        pixels = sight.project("cam_head", np.column_stack([points, np.zeros(len(points))]))
        shown = (pixels >= 0).all(axis=1) & (pixels[:, 0] < sight.SIZE[0]) & (pixels[:, 1] < sight.SIZE[1])
        shown[shown] = ~mask[pixels[shown, 1].astype(int), pixels[shown, 0].astype(int)]
        for block in blocks:
            for height in np.linspace(0, block.size[2], 3):  # of the block: it hides what lies behind it
                there = points + (camera[:2] - points) * height / camera[2]
                shown &= ~np.any([within(there, part) for part in block.parts], axis=0)
        seen[name] = float(shown.mean() * math.dist(a, b))
    return seen


def own_objects() -> list[Path]:
    """The flat red square of 5 cm. It is there for the eye only, as the red T of push_T is.

    RoboDojo has a flat square, ``cube_cushion``, but with a collider, and no entry of a scene switches one off."""
    from task.RoboDojo.next_gen.pilots import shapes_of_our_own as own

    square = own.Shape("Geometry", "red_square", 0)
    square.box("square", (EDGE, EDGE, THIN), (0.0, 0.0, THIN / 2), look=square.look("red", RED), solid=False)
    return [square.save()]


# For the scoring -------------------------------------------------------------------------------------------


def params(items: dict[str, Item]) -> dict:
    least, best = deals(items), min(deals(items).values())
    found = {"shapes": {name: rectangles(items[name]) for name in TEES}}
    found["shapes"] |= {red: [list(rect) for rect in items[red].shape] for red in REDS}
    found |= {f"miss_{''.join(name[2] for name in deal)}": round(area, 7) for deal, area in least.items()}
    found["least_unmatched"] = round(best, 7)
    found["unmatched_span"] = round(sum(flat_area(items[red].shape) for red in REDS) - best, 7)
    found["close_enough"] = round(close_enough(items), 7)
    found["shortest_push"] = round(shortest_push(items), 4)
    return found


def told(compiled, trace, card) -> dict[str, str]:
    """What stands beside the verdict and the score: whether each block lies on the right shape, which is not the same as
    passing, since the blocks have to lie there exactly as well; whether they would lie exactly enough if 7 mm and 7 degrees
    were allowed for each of them, as in push_T; and the count of the tries."""
    taken = [f"shape_{n}_taken" for n in (1, 2, 3)]
    last = {name: series[-1] for name, series in compiled.series(trace, "ten_points", "tried_again", *taken).items()}
    points, right = f"{last['ten_points']:.0f} of 10", card.axes["plan"] > 0.5
    return {
        "right deal": "yes" if right else "no",
        "each within 7 mm and 7°": "yes" if right and all(last[name] for name in taken) else "no",
        "first try": points if right else f"right answer not found, {last['tried_again']:.0f} more tries",
    }


def stays(compiled, trace, rest: float = 0.5) -> list[tuple[float, float | None, str, str]]:
    """What the count of the tries rests on, so that it can be checked against the film: when a block was laid on a red
    shape, when it was moved away again (None: never), which block and which red shape. ``rest``: as in ``laid_on`` of KATA."""
    found = []
    for name in TEES:
        signal = f"{name[2:]}_laid_on"
        on = compiled.series(trace, signal)[signal]
        steps = np.flatnonzero(on > 0)
        for stay in np.split(steps, np.flatnonzero(np.diff(on[steps])) + 1) if len(steps) else ():
            end = stay[-1] * trace.dt if stay[-1] < len(on) - 1 else None
            found.append((float(stay[0] * trace.dt - rest), end, name, REDS[int(on[stay[0]]) - 1]))
    return sorted(found, key=lambda stay: stay[0])


def place_in_words(x: float, y: float) -> str:
    """Near and far, left and right as the robot sees them."""
    side = "left" if x < -0.125 else "right" if x > 0.125 else "middle"
    return f"the {'near' if y < -0.155 else 'far'} {side} shape"


def listed(parts: list[str]) -> str:
    return " and ".join(filter(None, (", ".join(parts[:-1]), parts[-1])))


def in_words(compiled, trace) -> list[str]:
    """What the scoring saw in an episode, for people: the unmatched area, which block lies where and how exactly, the tries."""
    laid = {(name, red): f"{name[2]}{n}" for name in TEES for n, red in enumerate(REDS, 1)}
    beside = {pair: {"off_best_place": [*pair, "$shapes"]} for pair in laid}
    askew = {pair: {"yaw_err": list(pair)} for pair in laid}
    lifted = {name: f"{name[2:]}_carried" for name in TEES}
    least = {deal: f"$miss_{''.join(name[2] for name in deal)}" for deal in permutations(TEES)}
    wanted = ["unmatched_area", "ten_points", "tried_again", "arms_home", "$least_unmatched", "$close_enough"]
    wanted += [*laid.values(), *beside.values(), *askew.values(), *lifted.values(), *least.values()]
    wanted += [
        *(taken := [f"shape_{n}_taken" for n in (1, 2, 3)]),
        *(on_red := {name: f"{name[2:]}_on_red" for name in TEES}).values(),
    ]
    wanted += [{axis: red} for red in REDS for axis in "xy"]
    last = {name: float(series[-1]) for name, series in compiled.series(trace, *wanted).items()}
    seen = lambda signal: last[signal if isinstance(signal, str) else repr(signal)]  # noqa: E731
    cm2, best = 1e4, min(least, key=lambda deal: last[least[deal]])

    def place(red: str) -> str:
        return place_in_words(seen({"x": red}), seen({"y": red}))

    def dealt(deal: Deal) -> str:
        return listed([f"the {name[2:]} one on {place(REDS[deal.index(name)])}" for name in TEES]).replace(
            "one", "block", 1
        )

    left, possible = cm2 * last["unmatched_area"], cm2 * last["$least_unmatched"]
    allowed = possible + cm2 * last["$close_enough"]
    said = [f"{left:.1f} cm² stay unmatched: {possible:.1f} was possible, {allowed:.1f} is allowed."]
    if left > allowed + 0.05:
        said[0] += f" That is {left - allowed:.1f} too much."
    lies = {red: next((name for name in TEES if last[laid[name, red]] > 0.5), None) for red in REDS}
    if None in lies.values():
        empty = [place(red) for red, name in lies.items() if name is None]
        said.append(f"No block lies on {listed(empty)}.")
    elif tuple(lies.values()) == best:
        off = sorted(
            (1000 * seen(beside[pair]), math.degrees(seen(askew[pair])), pair[0])
            for red, name in lies.items()
            for pair in [(name, red)]
        )
        far = [f"the {name[2:]} one by {mm:.1f} mm and {deg:.1f}°" for mm, deg, name in reversed(off)]
        exactly = ", but not exactly enough" if left > allowed else ""
        off_by = listed(far).replace("one", "block", 1)
        said.append(f"Every block lies on the right shape{exactly}. Off their best places: {off_by}.")
        if left > allowed:
            enough = "would be exact enough" if all(last[name] for name in taken) else "would not be enough either"
            said.append(f"With a limit of 7 mm and 7° for each block that {enough}.")
        badly = [f"the {name[2:]} one" for name in TEES if last[on_red[name]] < 0.5]
        if badly:
            said.append(
                f"Less than two thirds of what it can cover there: {listed(badly)}. The shape does not count then."
            )
    else:
        exact = cm2 * last[least[tuple(lies.values())]]
        said.append(
            f"This is not the best way to deal out the blocks. However exactly they lie, it leaves {exact:.1f} cm²: {dealt(tuple(lies.values()))}."
        )
        said.append(f"The best way is {dealt(best)}.")
    names = [f"the {name[2:]} one" for name in TEES if last[lifted[name]] > 0.5]
    if names:
        said.append(f"Lifted or carried off the table, so not counted: {listed(names)}.")
        for name in TEES:
            up = np.asarray(trace.pos[name])[:, 2]
            above = (up - up[0] > 0.01) & (np.asarray(trace.held[name]) > 0)
            if last[lifted[name]] > 0.5 and 0 < above.sum() * trace.dt < 0.5:
                said.append(
                    f"The {name[2:]} one was at most {100 * float((up - up[0])[above].max()):.1f} cm above the table, for "
                    f"{above.sum() * trace.dt:.2f} s at {float(np.argmax(above)) * trace.dt:.1f} s. From 1 cm on it counts as lifted, however short that is."
                )
    if last["arms_home"] < 0.5:
        said.append("The arms were not both retracted.")
    found = tuple(lies.values()) == best
    if last["tried_again"] < 0.5:
        count = f": {last['ten_points']:.0f} of 10 points for the first try" if found else ""
        said.append(f"{'' if found else 'The right answer was not found. '}No block was laid on a second shape{count}.")
    else:
        moved = [
            f"the {name[2:]} one lay on {place(red)} from {begin:.0f} to {end:.0f} s"
            for begin, end, name, red in stays(compiled, trace)
            if end is not None
        ]
        more = f"{last['tried_again']:.0f} more {'try' if last['tried_again'] < 1.5 else 'tries'}"
        count = (
            f"{more}, {last['ten_points']:.0f} of 10 points"
            if found
            else f"The right answer was not found, with {more}"
        )
        said.append(f"{count}: {'; '.join(moved)}.")
    return said


# The habits that are right in more than 80% of all scenes (claims/push_T_two_targets.py), as somebody would name them.
USUAL = {
    "by_thickness_then_area": "by thickness",
    "by_thickness_then_length": "by thickness",
    "by_thickness_then_stem": "by thickness",
    "by_the_exact_parts": "by the part that fits exactly",
    "by_thickness_times_length": "by thickness times length",
    "by_the_area_of_the_stem": "by the area of the stem",
    "by_the_smaller_part": "by the smaller of its two parts",
}


def answer(items: dict[str, Item]) -> str:
    """What is right in a scene, for the evaluation log: the best way to deal out the blocks and the next best one, what they
    leave unmatched, and the usual habits that mislead here."""
    from task.RoboDojo.next_gen.pilots.claims.push_T_two_targets import habits

    (best, left), (second, more) = list(deals(items).items())[:2]
    on = {name: place_in_words(*items[red].pos[:2]) for name, red in zip(best, REDS, strict=True)}
    others = [name[2:] for name, instead in zip(best, second, strict=True) if name != instead]
    swapped = (
        f"{listed(sorted(others, key=['small', 'medium', 'big'].index))} swapped"
        if len(others) == 2
        else "all three elsewhere"
    )
    least = np.array([[1e4 * items[red].least[name] for red in REDS] for name in TEES])
    right = tuple(TEES.index(name) for name in best)
    found = habits([items[red].shape for red in REDS], least)
    wrong = list(dict.fromkeys(label for habit, label in USUAL.items() if found[habit] != right))
    return (
        f"Right: {listed([f'the {name[2:]} block on {on[name]}' for name in TEES])}. That leaves {1e4 * left:.1f} cm² "
        f"unmatched. Next best: {swapped}, {1e4 * more:.1f} cm²."
        + (f" Going {listed(wrong)} misleads here." if wrong else "")
    )


TITLE = "Push T"
# What a reader of the blind round is told that the things are. The red shapes come in no order; the names of the blocks are
# dealt out anew for every scene, since a fixed order could give one away.
NEUTRAL = {
    **{f"outline_{n}": f"red T shape {n} (flat, painted), its bar" for n in (1, 2, 3)},
    **{f"stem_{n}": f"red T shape {n} (flat, painted), its stem" for n in (1, 2, 3)},
    "t_big": "T block 1",
    "t_medium": "T block 2",
    "t_small": "T block 3",
}
ALIKE = [("t_big", "t_medium", "t_small")]


def in_a_brief(items: dict[str, Item], names: dict[str, str]) -> list[str]:
    """The list of things for a reader of the blind round: every T with the measures of its two parts."""
    lines = [
        "| Object | Bar, length x width (cm) | Stem, length x width (cm) | Arms of the bar on either side of the stem (cm) |"
        " Height (cm) | Area (cm2) | Mass (kg) | x, y |",
        "| :-- | :-- | :-- | :-- | --: | --: | --: | :-- |",
    ]
    for name in sorted((*TEES, *REDS), key=names.get):
        item, red = items[name], name in REDS
        (x0, x1, y0, y1), (_, u1, v0, v1) = item.shape if red else item.rects
        cells = [f"{100 * (y1 - y0):.1f} x {100 * (x1 - x0):.1f}", f"{100 * (u1 - x1):.1f} x {100 * (v1 - v0):.1f}"]
        cells += [f"{100 * (v0 - y0):.1f} and {100 * (y1 - v1):.1f}", "0" if red else f"{100 * item.size[2]:.1f}"]
        cells += [f"{1e4 * flat_area(item.shape if red else item.rects):.0f}", "-" if red else f"{item.mass:.2f}"]
        along, turned = (x0 + u1) / 2, math.radians(item.yaw)  # the middle of the box around the whole of it
        x, y = item.pos[0] + along * math.cos(turned), item.pos[1] + along * math.sin(turned)
        cells += [f"{round(100 * x)}, {round(100 * y)}"]
        lines.append(f"| {names[name].split(', its bar')[0]} | {' | '.join(cells)} |")
    return lines
