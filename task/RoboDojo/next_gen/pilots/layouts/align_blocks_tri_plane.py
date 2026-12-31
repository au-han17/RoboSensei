"""Where the blocks, the two raised surfaces and the ruler of align start, and which surface needs the least."""

from __future__ import annotations

from functools import lru_cache, partial
from itertools import combinations, permutations
import math

import numpy as np

from kata.geometry import ellipse_distance
from task.RoboDojo.next_gen.pilots.layouts import FRAMES, Item, clear, draw, either_way, inset, need, out_of_line, turn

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


def scene(rng: np.random.Generator, share: float) -> list[Item]:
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


def params(items: dict[str, Item]) -> dict:
    return {
        "small_top": [round(edge, 4) for edge in items["small_stand"].size[:2]],
        "least_weight": min(weight_to_move(items).values()),
    }


TITLE = "Align"
# What a reader of the blind round is told that the things are. Names that say nothing by themselves are dealt out anew for
# every scene: a fixed order could give an order away.
NEUTRAL = {
    "large_stand": "stand 1 (solid, an ellipse seen from above, fixed to the table; the size is that of its flat top, and its height)",
    "small_stand": "stand 2 (solid, an ellipse seen from above, fixed to the table; the size is that of its flat top, and its height)",
    "big0": "block 1",
    "small0": "block 2",
    "big1": "block 3",
    "small1": "block 4",
    "ruler": "ruler (a long bar with a triangular cross-section)",
}
ALIKE = [("large_stand", "small_stand"), ("big0", "small0", "big1", "small1")]
