"""Where the T blocks and the red shapes of push T start, and which blocks leave the least unmatched."""

from __future__ import annotations

from dataclasses import replace
from functools import lru_cache
from itertools import islice, permutations, product
import math

import numpy as np

from kata import geometry as geo
from task.RoboDojo.next_gen.pilots.layouts import (
    Item,
    Retry,
    clear,
    draw,
    either_way,
    heading,
    in_sight,
    need,
    turn,
    within,
)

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
        outline="rects",
        rects=scaled(T_BLOCK, (s, s)),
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
        outline="rects",
        rects=scaled(T_RED, scale),
    )


def scaled(shape, scale) -> tuple:
    sx, sy = scale
    return tuple(
        (round(x0 * sx, 6), round(x1 * sx, 6), round(y0 * sy, 6), round(y1 * sy, 6)) for x0, x1, y0, y1 in shape
    )


def rectangles(item: Item) -> list[list[float]]:
    """Bar and stem of a T block or of a red T shape, in its own frame."""
    return [list(rect) for rect in item.rects]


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
    for (one_turn, first), (other_turn, second) in product(*(list(enumerate(ways)) for ways in turned)):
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
            places = (x, y, one_turn), (u, v, other_turn)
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


def scene(rng: np.random.Generator, share: float) -> list[Item]:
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

    now = {item.name: item for item in items}
    need(all(in_reach(now[name], points, yaw) for name, points, yaw in pushes(now)))  # and every way is open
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
            hidden |= np.any([within(there, part) for part in block.parts], axis=0)
        seen.append(float((~hidden).mean() * math.dist(a, b)))
    return seen


def params(items: dict[str, Item]) -> dict:
    least = pairings(items)
    found = {"shapes": {name: rectangles(items[name]) for name in (*TEES, "outline_big", "outline_small")}}
    found |= {f"miss_{big[2:]}_{small[2:]}": round(area, 7) for (big, small), area in least.items()}
    found["least_unmatched"] = round(min(least.values()), 7)
    red = sum(flat_area(found["shapes"][name]) for name in ("outline_big", "outline_small"))
    found["unmatched_span"] = round(red - min(least.values()), 7)
    found["close_enough"] = round(as_exact_as_asked(items, best_pair(items)) + 1e-6, 7)
    found["shortest_push"] = round(shortest_push(items), 4)
    return found | {f"across_{name[2:]}": float(name == across_small(items)) for name in ("t_big", "t_medium")}


TITLE = "Push T"
# What a reader of the blind round is told that the things are. Names that say nothing by themselves are dealt out anew for
# every scene: a fixed order could give an order away.
NEUTRAL = {
    "outline_small": "red T shape 1 (flat, painted)",
    "outline_big": "red T shape 2 (flat, painted)",
    "t_big": "T block 1",
    "t_medium": "T block 2",
    "t_small": "T block 3",
}
ALIKE = [("outline_small", "outline_big"), ("t_big", "t_medium", "t_small")]
