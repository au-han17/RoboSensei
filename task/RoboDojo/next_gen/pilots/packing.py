"""How the goods of the pack pilot lie together in the box, from the measured shape of each one, and which loads fit.

    python -m task.RoboDojo.next_gen.pilots.packing 15000           # search until every load has had so many starts
    python -m task.RoboDojo.next_gen.pilots.packing 20000 --only "kind 1: four" --only "kind 3: hammer"
    python -m task.RoboDojo.next_gen.pilots.packing                 # lay the tightest layouts once more and say what they need
    python -m task.RoboDojo.next_gen.pilots.packing --picture docs/pilots/pack_objects_into_box_knapsack/what_fits.png

Everything here is in the frame of the box's floor: x runs from flap to flap, y across, and the origin is the middle of the
floor, which is 2 cm longer across than from flap to flap. In a row, a thing lies at (x, y) with its long side along x, turned by
0 or 180 degrees. The things have other sizes in each kind of scene, so everything asks for the kind first.

The search lays the things of a load flat on the floor of a box that is as much wider than long as ours, anywhere and at any angle.
They are cut at several heights, and at none of them may two outlines overlap or stick out of the box: the shoe leans over the
handle of the hammer. A thing starts anywhere and is pushed out of the others until nothing overlaps; then the box shrinks for as
long as that still works. The smallest box that some of many thousand starts end in is what a load needs. ``packing.json`` holds
it. A search finds layouts; it does not prove that there is none tighter.
It needs numba, pxr and Assets/, and takes an hour or two.
"""

from __future__ import annotations

import argparse
from functools import cache, lru_cache
from itertools import combinations, product
import json
import math
from multiprocessing import Pool
from pathlib import Path
import time

import numpy as np

from task.RoboDojo.next_gen.pilots import layouts, touch
from task.RoboDojo.next_gen.pilots.layouts import pack_objects_into_box_knapsack as pack

# How wide the floor is, from one low wall to the other, and how much longer: less than nothing, for it is 2 cm longer across than
# from flap to flap. ``edge`` is everywhere the width of a box that is as much wider than long as ours.
EDGE = pack.BOX_FLOOR[1]
LONGER = pack.BOX_FLOOR[0] - EDGE
TOUCH = 0.001  # two things meet where their heights overlap by more than this
SPARE = 0.007  # what must not fit is looked for in a box that is longer and wider by this (m)
FOUND = Path(__file__).with_name("packing.json")


# Rows ------------------------------------------------------------------------------------------------------


@cache
def slabs(kind: int, name: str, turned: int = 0) -> np.ndarray:
    """A thing as upright boxes, one for each slice along its length: from and to in x, y and z, around its middle."""
    item = pack.good(name, kind)
    length, width, height = item.size
    if item.asset not in touch.shapes()["long"]:
        return np.array([[-length / 2, length / 2, -width / 2, width / 2, 0.0, height]])
    rows = touch.shapes()["long"][item.asset]
    size = np.array([rows[-1, 1] - rows[0, 0], rows[:, 3].max() - rows[:, 2].min(), rows[:, 5].max()])
    rows = rows * np.repeat(np.array(item.size) / size, 2)
    return rows if turned == 0 else np.column_stack([-rows[:, [1, 0]], -rows[:, [3, 2]], rows[:, 4:]])


def room_along(kind: int, name: str) -> float:
    """How far from the middle of the floor a thing may lie along the box."""
    return (EDGE + LONGER - pack.good(name, kind).size[0]) / 2


def against(kind: int, name: str, x: float, turned: int, towards: int, lying=()) -> float:
    """Where across the box a thing comes to rest that is pushed ``towards`` one side, 1 or -1, until it meets the wall or
    one of the things ``lying`` there, given as (name, x, y, turned)."""
    mine = slabs(kind, name, turned)
    edge = (mine[:, 3] if towards > 0 else -mine[:, 2]).max()
    limit = EDGE / 2 - edge
    for other, x2, y2, turned2 in lying:
        theirs = slabs(kind, other, turned2)
        along = np.minimum(mine[:, None, 1] + x, theirs[None, :, 1] + x2) - np.maximum(
            mine[:, None, 0] + x, theirs[None, :, 0] + x2
        )
        high = np.minimum(mine[:, None, 5], theirs[None, :, 5]) - np.maximum(mine[:, None, 4], theirs[None, :, 4])
        meet = (along > 0) & (high > TOUCH)
        if meet.any():
            near = theirs[None, :, 2] + y2 if towards > 0 else -(theirs[None, :, 3] + y2)
            face = mine[:, None, 3] if towards > 0 else -mine[:, None, 2]
            limit = min(limit, float((near - face)[meet].min()))
    return towards * limit


def small_tape(kind: int, names) -> bool:
    """The tape of the third kind does not reach from end to end, so it has to lie where its neighbours are."""
    return "tape" in names and pack.good("tape", kind).size[0] < EDGE / 2


@cache
def row(kind: int, names: tuple[str, ...], wall: int = -1) -> dict[str, tuple[float, float, int]] | None:
    """Things side by side in this order, starting at one wall, each as close to the ones before as it goes: (x, y, turned) for
    each, or None if they take more than the box has. Some lie at one end of the box, so a hammer's head finds room."""
    best, least, middle = None, EDGE + 1e-6, small_tape(kind, names)
    ends = {
        name: (0.0,) if middle else (0.0, *(s * (room_along(kind, name) - 0.003) for s in (1, -1))) for name in names
    }
    if any(room_along(kind, name) < 0.003 for name in names):
        return None
    for choice in product(*(product(ends[name], (0, 180)) for name in names)):
        lying = []
        for name, (x, turned) in zip(names, choice, strict=True):
            lying.append((name, x, against(kind, name, x, turned, wall, lying), turned))
        edge = max(float((-wall * (y + slabs(kind, name, turned)[:, 2:4])).max()) for name, _, y, turned in lying)
        if edge + EDGE / 2 < least - 1e-6:
            best, least = {name: (x, y, turned) for name, x, y, turned in lying}, edge + EDGE / 2
    return best


def spot(box: layouts.Item, x: float, y: float) -> np.ndarray:
    """A place on the floor of the box, on the table."""
    return box.rotation @ (np.array(pack.BOX_FLOOR_AT) + (x, y)) + np.array(box.pos[:2])


def place_in(box: layouts.Item, position) -> tuple[float, float]:
    """The other way round: where on the floor of the box a place on the table is."""
    x, y = (np.asarray(position[:2]) - box.pos[:2]) @ box.rotation - pack.BOX_FLOOR_AT
    return float(x), float(y)


# What a load is worth as it lies ------------------------------------------------------------------------------

# Other sides on which a thing may lie, too: what points up then, in its own frame as it lies on the table.
OTHER_SIDES = {
    "shoe/1": (-0.023, -0.966, -0.258),
    "shoe/2": (-0.042, 0.994, -0.103),
    "car/1": (0.036, 0.0, -0.999),
    "hammer/1": (0.0, 0.0, -1.0),
}
FLAT = 0.010  # how much higher than on the table a part of a thing may be that still counts as flat (m)


def thing(name: str) -> str:
    """Which thing it is: shoe/1 is a shoe on its side, car/up a car that is raised as far as a flat thing may be."""
    return name.partition("/")[0]


@cache
def _parts(kind: int, name: str) -> list[dict]:
    """What a line has to cross to pass through the thing. On another side that is a box around it, which is a little more."""
    if thing(name) == name:
        return pack.parts_of(pack.good(name, kind))
    around = np.concatenate([points for _, points in outlines(kind, name)])
    (x0, y0), (x1, y1) = around.min(axis=0).tolist(), around.max(axis=0).tolist()
    return [{"box": [x0, x1, y0, y1]}]


@cache
def _outline(kind: int, name: str) -> list[dict]:
    return pack.outline_of(pack.good(name, kind)) if thing(name) == name else _parts(kind, name)


def _turn(angle: float) -> np.ndarray:
    """Points in rows times this are turned by the angle."""
    c, s = math.cos(angle), math.sin(angle)
    return np.array([[c, s], [-s, c]])


def _corners(parts: list[dict]) -> np.ndarray:
    return np.array([(x, y) for part in parts for b in part.values() for x in b[:2] for y in b[2:4]])


def apart(kind: int, one: tuple, other: tuple) -> float:
    """How far apart two things are where they are nearest, seen from above (m): each is (name, x, y, angle in radians)."""
    least = math.inf
    for (name, *middle, turn), (name2, *middle2, turn2) in ((one, other), (other, one)):
        x0, x1, y0, y1 = np.array([b[:4] for part in _outline(kind, name2) for b in part.values()]).T
        corners = _corners(_outline(kind, name)) @ _turn(turn) + middle - np.array(middle2)
        x, y = (corners @ _turn(-turn2)).T[:, :, None]
        off = np.hypot(np.maximum(np.maximum(x0 - x, x - x1), 0), np.maximum(np.maximum(y0 - y, y - y1), 0))
        least = min(least, float(off.min()))
    return least


def _side_towards(kind: int, one: tuple, other: tuple) -> np.ndarray:
    """The two ends of the side that a thing turns to another: of the four sides of the rectangle around it the one beyond
    which the other lies furthest, drawn halfway to the middle of the thing, for a shoe is narrower at its toe than there."""
    (name, *middle, turn), (name2, *middle2, turn2) = one, other
    mine = _corners(_parts(kind, name))
    theirs = (_corners(_parts(kind, name2)) @ _turn(turn2) + middle2 - np.array(middle)) @ _turn(-turn)
    low, high = mine.min(axis=0), mine.max(axis=0)
    side = int(np.argmax([*(theirs.min(axis=0) - high), *(low - theirs.max(axis=0))]))
    ends = np.array([low, high])
    inside = 0.75 if side < 2 else 0.25
    ends[:, side % 2] = inside * high[side % 2] + (1 - inside) * low[side % 2]
    return ends @ _turn(turn) + middle


def _surrounds(points: np.ndarray, point) -> bool:
    """Whether a point lies within the tight string around others: seen from it, they are nowhere all on one side."""
    angles = np.sort(np.arctan2(*(points - point).T[::-1]))
    return bool(np.diff(np.append(angles, angles[0] + 2 * math.pi)).max() < math.pi)


def average_worth(kind: int, names, poses) -> float:
    """What a load is worth on arrival, on average, as it lies: ``poses`` are (x, y, angle in radians). The rule of the scoring:
    a thing keeps two others apart if the straight line from middle to middle runs right through it, or if its own middle lies
    between the sides that they turn to each other, and if there is room for it."""
    lying = {thing(n): (n, *(float(v) for v in pose)) for n, pose in zip(names, poses, strict=True)}

    def keeps_apart(name: str, a: str, b: str) -> bool:
        way, x, y, turn = lying[name]
        parts = _parts(kind, way)
        ends = [(np.array(lying[n][1:3]) - (x, y)) @ _turn(-turn) for n in (a, b)]
        holds = any(
            b[0] <= p[0] <= b[1] and b[2] <= p[1] <= b[3] for part in parts for b in part.values() for p in ends
        )
        if not holds and any(pack.line_meets(*ends, part) for part in parts):
            return True
        sides = [_side_towards(kind, lying[one], lying[other]) for one, other in ((a, b), (b, a))]
        return _surrounds(np.concatenate(sides), (x, y))

    def between(a: str, b: str) -> set[str]:
        """The shoe comes first: only it counts between hammer and toy car."""
        found = sorted((n for n in lying if n not in (a, b) and keeps_apart(n, a, b)), key=lambda n: n != "shoe")
        gap = apart(kind, lying[a], lying[b]) if found else 0.0
        least = pack.ROOM_FOR_THE_SHOE if {a, b} == {"hammer", "car"} else pack.ROOM[0]
        return {*found} if gap >= pack.ROOM[1] else {*found[: int(gap >= least)]}

    return pack.worth((*lying,), between)


# Searching ------------------------------------------------------------------------------------------------

CUTS = (0.004, 0.010, 0.016, 0.023, 0.032, 0.042)  # heights above the floor at which things are cut (m)
# Where something is raised: right below the top of the handle of the hammer and of the small tape, 1.2 cm, over which a thing
# that is raised as far as a flat one may be cannot pass.
RAISED = (0.004, 0.0115, 0.016, 0.023, 0.032, 0.042)
POINTS, FINE = 56, 4000  # along each outline; pixels per metre
GRID, REACH = 0.0005, 0.15  # of the picture that tells how deep a point is in an outline, and how far that goes (m)
WHEELS = 161  # pixels: gaps in the shell of the car, at the wheels, through which a toothbrush would slip under it
ENOUGH = 3e-6  # sum of the squared overlaps (m2) that counts as none: about half a millimetre at a dozen points


def mesh_of(kind: int, name: str):
    """The thing as it lies on the floor."""
    import trimesh

    item = pack.good(thing(name), kind)
    mesh = touch._mesh(item.asset)
    mesh.vertices *= pack.stretched(item)
    if up := OTHER_SIDES.get(name.removesuffix("/up")):
        turn = trimesh.geometry.align_vectors(up, (0, 0, 1))
        long_side = math.atan2(turn[1, 0], turn[0, 0])
        mesh.apply_transform(trimesh.transformations.rotation_matrix(-long_side, (0, 0, 1)) @ turn)
        low, high = mesh.bounds
        mesh.apply_translation((*(-(low + high) / 2)[:2], -low[2]))
    return mesh


def seen_from_above(kind: int, name: str) -> np.ndarray:
    """The outline of a thing as it lies, over all heights."""
    import cv2

    mesh, size = mesh_of(kind, name), 2 * math.ceil(REACH * FINE)
    picture = np.zeros((size, size), np.uint8)
    for corner in np.round((mesh.vertices[mesh.faces][:, :, :2] + REACH) * FINE * 16).astype(np.int32):
        cv2.fillConvexPoly(picture, corner, 1, shift=4)
    picture = cv2.morphologyEx(picture, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    parts = cv2.findContours(picture, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
    return max(parts, key=cv2.contourArea)[:, 0] / FINE - REACH


def _evenly(ring: np.ndarray) -> np.ndarray:
    ring = np.vstack([ring, ring[:1]])
    way = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))])
    steps = np.linspace(0, way[-1], POINTS, endpoint=False)
    return np.column_stack([np.interp(steps, way, ring[:, k]) for k in (0, 1)])


@cache
def outlines(kind: int, name: str, cuts: tuple = CUTS) -> tuple[tuple[int, np.ndarray], ...]:
    """The thing as it lies on the floor, seen from above and cut at every level: the level and points along the outline. The
    hammer counts with its whole outline below the top of its handle, for its thin claw would be lost between two cuts."""
    import cv2
    import trimesh

    mesh, size, found = mesh_of(kind, name), 2 * math.ceil(REACH * FINE), []
    top, raised = mesh.bounds[1][2], FLAT if name.endswith("/up") else 0.0
    for level, height in enumerate(cuts):
        height -= raised
        if not 0.0005 < height < top:
            continue
        if thing(name) == "hammer" and height < 0.7 * top:
            found.append((level, _evenly(seen_from_above(kind, name))))
            continue
        lines = trimesh.intersections.mesh_plane(mesh, (0, 0, 1), (0, 0, height))[:, :, :2]
        picture = np.zeros((size, size), np.uint8)
        for a, b in np.round((lines + REACH) * FINE * 16).astype(int):
            cv2.line(picture, a.tolist(), b.tolist(), 255, 1, shift=4)
        picture = cv2.morphologyEx(picture, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        if thing(name) == "car":
            picture = cv2.copyMakeBorder(picture, 200, 200, 200, 200, cv2.BORDER_CONSTANT)
            disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (WHEELS, WHEELS))
            picture = cv2.morphologyEx(picture, cv2.MORPH_CLOSE, disc)[200:-200, 200:-200]
        for part in cv2.findContours(picture, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
            if cv2.contourArea(part) / FINE**2 > 0.03e-4:
                found.append((level, _evenly(part[:, 0] / FINE - REACH)))
    return tuple(found)


def _depth(outline: np.ndarray) -> np.ndarray:
    """A picture of how deep every point is in an outline, negative outside (m)."""
    import cv2

    size = round(2 * REACH / GRID)
    inside = np.zeros((size, size), np.uint8)
    cv2.fillPoly(inside, [np.round((outline + REACH) / GRID * 16).astype(np.int32)], 1, shift=4)
    deep, far = (cv2.distanceTransform(part, cv2.DIST_L2, 5) for part in (inside, 1 - inside))
    return ((deep - far) * GRID).astype(np.float32)


@cache
def _cut(kind: int, name: str, cuts: tuple) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    found = outlines(kind, name, cuts)
    return (
        np.array([p for _, p in found]),
        np.array([_depth(p) for _, p in found]),
        np.array([level for level, _ in found]),
    )


def _things(kind: int, names) -> tuple[np.ndarray, ...]:
    """Outlines, depths, whose they are and their levels, of a whole load."""
    heights = RAISED if any(name.endswith("/up") for name in names) else CUTS
    cuts = [_cut(kind, name, heights) for name in names]
    owner = np.concatenate([np.full(len(levels), i) for i, (*_, levels) in enumerate(cuts)])
    return *(np.concatenate([cut[k] for cut in cuts]) for k in (0, 1)), owner, np.concatenate([cut[2] for cut in cuts])


@lru_cache(1)
def _compiled():
    """The two inner loops, compiled when they are needed: nothing else here needs numba."""
    from numba import njit

    @njit(fastmath=True)
    def overlap(pose, points, depth, owner, level, edge, slope):
        """Sum of squared overlaps between things and with the walls, and its slope for each pose (x, y, angle)."""
        total, side = 0.0, depth.shape[1]
        slope[:] = 0.0
        for i in range(len(points)):
            a = owner[i]
            c, s = np.cos(pose[a, 2]), np.sin(pose[a, 2])
            for k in range(points.shape[1]):
                rx, ry = c * points[i, k, 0] - s * points[i, k, 1], s * points[i, k, 0] + c * points[i, k, 1]
                x, y = pose[a, 0] + rx, pose[a, 1] + ry
                out_x = max(0.0, x - (edge + LONGER) / 2) - max(0.0, -(edge + LONGER) / 2 - x)
                out_y = max(0.0, y - edge / 2) - max(0.0, -edge / 2 - y)
                if out_x != 0 or out_y != 0:
                    total += out_x * out_x + out_y * out_y
                    slope[a, 0] += 2 * out_x
                    slope[a, 1] += 2 * out_y
                    slope[a, 2] += 2 * (out_y * rx - out_x * ry)
                for j in range(len(points)):
                    b = owner[j]
                    if b == a or level[j] != level[i]:
                        continue
                    dx, dy = x - pose[b, 0], y - pose[b, 1]
                    if dx * dx + dy * dy > 0.0135:
                        continue
                    cb, sb = np.cos(pose[b, 2]), np.sin(pose[b, 2])
                    u, v = cb * dx + sb * dy, -sb * dx + cb * dy
                    row, column = int((v + REACH) / GRID), int((u + REACH) / GRID)
                    if row < 1 or column < 1 or row >= side - 1 or column >= side - 1:
                        continue
                    deep = depth[j, row, column]
                    if deep <= 0:
                        continue
                    du = (depth[j, row, column + 1] - depth[j, row, column - 1]) / (2 * GRID)
                    dv = (depth[j, row + 1, column] - depth[j, row - 1, column]) / (2 * GRID)
                    gx, gy = cb * du - sb * dv, sb * du + cb * dv
                    total += deep * deep
                    slope[a, 0] += 2 * deep * gx
                    slope[a, 1] += 2 * deep * gy
                    slope[a, 2] += 2 * deep * (gy * rx - gx * ry)
                    slope[b, 0] -= 2 * deep * gx
                    slope[b, 1] -= 2 * deep * gy
                    slope[b, 2] -= 2 * deep * (gy * dx - gx * dy)
        return total

    @njit(fastmath=True)
    def push_apart(pose, points, depth, owner, level, edge, steps):
        """Move and turn the things (Adam) until nothing overlaps or ``steps`` are over; what overlap is left."""
        slope, mean, square = np.zeros_like(pose), np.zeros_like(pose), np.zeros_like(pose)
        least, keep = 1e9, pose.copy()
        for t in range(1, steps + 1):
            now = overlap(pose, points, depth, owner, level, edge, slope)
            if now < least:
                least = now
                keep[:] = pose
            hopeless = (t == 60 and least > 5e-4) or (t == 100 and least > 1e-4)
            if now < 0.5 * ENOUGH or hopeless:
                break
            rate = 0.0025 * (1 - t / (steps + 1)) + 0.00004
            for i in range(pose.shape[0]):
                for k in range(3):
                    g = slope[i, k] / (0.6 if k == 2 else 1.0)
                    mean[i, k] = 0.85 * mean[i, k] + 0.15 * g
                    square[i, k] = 0.95 * square[i, k] + 0.05 * g * g
                    step = mean[i, k] / (1 - 0.85**t) / (np.sqrt(square[i, k] / (1 - 0.95**t)) + 1e-8)
                    pose[i, k] -= rate * (12.5 if k == 2 else 1.0) * step
        pose[:] = keep
        return least

    return push_apart


def push_apart(kind: int, names, poses, edge: float = EDGE) -> tuple[np.ndarray, float]:
    """Things that may overlap, pushed out of each other in a box of this size: where they lie then, and what overlap is left."""
    pose = np.array(poses, dtype=float)
    return pose, _compiled()(pose, *_things(kind, names), edge, 200)


def _some_start(n: int, rng, edge: float) -> np.ndarray:
    """Starts of all kinds: anywhere, rows one way or the other, and rows with one or two things crosswise at the end."""
    pose, mode, box = np.zeros((n, 3)), rng.integers(6), np.array([edge + LONGER, edge])
    if mode == 0:
        turn = rng.choice(4, n) * math.pi / 2 + rng.normal(0, rng.choice([0.05, 0.3]), n)
        return np.column_stack([rng.uniform(-0.42, 0.42, (n, 2)) * box, turn])
    if mode < 4:
        way = int(mode == 3)
        half = box[1 - way] / 2 - 0.02
        pose[rng.permutation(n), 1 - way] = np.linspace(-half, half, n)
        pose[:, way] = rng.normal(0, 0.015, n)
        pose[:, 2] = (rng.choice([0, 2], n) + way) * math.pi / 2 + rng.normal(0, 0.08, n)
        return pose
    few, order, end = rng.integers(1, 3), rng.permutation(n), rng.choice([-1, 1])
    if mode == 5:
        box = box[::-1]
    for i in order[:few]:
        turn = rng.choice([1, 3]) * math.pi / 2 + rng.normal(0, 0.1)
        pose[i] = (end * rng.uniform(0.25, 0.46) * box[0], rng.uniform(-0.3, 0.3) * box[1], turn)
    rest = order[few:]
    pose[rest, 1] = np.linspace(-box[1] / 2 + 0.03, box[1] / 2 - 0.03, len(rest))
    pose[rest, 0] = -end * rng.uniform(0, 0.08) * box[0]
    pose[rest, 2] = rng.choice([0, 2], len(rest)) * math.pi / 2 + rng.normal(0, 0.08, len(rest))
    if mode == 5:  # the same with the row along the box's other side
        pose = np.column_stack([-pose[:, 1], pose[:, 0], pose[:, 2] + math.pi / 2])
    return pose


def _shaken(pose: np.ndarray, rng, edge: float) -> np.ndarray:
    pose, n, what, box = pose.copy(), len(pose), rng.integers(6), np.array([edge + LONGER, edge])
    if what == 0 and n > 1:
        i, j = rng.choice(n, 2, replace=False)
        pose[[i, j], :2] = pose[[j, i], :2]
    elif what == 1:
        pose[rng.integers(n), 2] += rng.choice([0.5, 1, 1.5]) * math.pi
    elif what == 2:
        pose[rng.integers(n), :2] = rng.uniform(-0.4, 0.4, 2) * box
    elif what in (3, 4):
        pose[rng.integers(n), what - 3] = rng.uniform(-0.45, 0.45) * box[what - 3]
    pose[:, :2] += rng.normal(0, 0.006, (n, 2))
    pose[:, 2] += rng.normal(0, 0.12, n)
    return pose


def _one_thread() -> None:
    """OpenCV would open a thread for every core of the machine, in each of the processes that search."""
    import cv2

    cv2.setNumThreads(1)


def _search(job) -> tuple:
    """Within some seconds the smallest box for a load that is worth more than ``over`` in it. Half of the starts, if
    any are given, shake ``hints``: how the same things lay in the box in other sizes or on other sides."""
    kind, names, over, seed, seconds, edge, lies, hints = job
    push, things, rng, n = _compiled(), _things(kind, names), np.random.default_rng(seed), len(names)
    best, lies, tried, end = edge, None if lies is None else np.array(lies), 0, time.time() + seconds

    def fits(pose, edge: float) -> bool:
        return push(pose, *things, edge, 160) <= ENOUGH and (
            over <= 0 or average_worth(kind, names, pose.tolist()) > over
        )

    while time.time() < end:
        tried += 1
        if (best is None or best > EDGE + SPARE) and rng.random() < 0.6:  # straight at the size that matters
            edge = EDGE + SPARE
            pose = _some_start(n, rng, edge) if lies is None or rng.random() < 0.5 else _shaken(lies, rng, edge)
            if hints and rng.random() < 0.5:
                pose = _shaken(np.array(hints[rng.integers(len(hints))]), rng, edge)
        elif lies is None or rng.random() < 0.3:
            edge = (best or EDGE + 0.03) + rng.uniform(0, 0.02)
            pose = _some_start(n, rng, edge)
            if hints and rng.random() < 0.5:
                pose = _shaken(np.array(hints[rng.integers(len(hints))]), rng, edge)
        else:
            edge = best + rng.choice([0, 0.002, 0.005, 0.01])
            pose = _shaken(lies, rng, edge)
        if not fits(pose, edge):
            continue
        step = 0.003
        while edge > 0.08:
            for attempt in range(6):
                closer = pose.copy()
                closer[:, :2] *= (edge - step) / edge
                if attempt:
                    closer[:, :2] += rng.normal(0, 0.0015, (n, 2))
                    closer[:, 2] += rng.normal(0, 0.05, n)
                if fits(closer, edge - step):
                    break
            else:
                if step > 0.00025:
                    step = 0.001 if step > 0.001 else step / 2
                    continue
                break
            pose, edge = closer, edge - step
        if best is None or edge < best - 1e-5:
            best, lies = edge, pose.copy()
    return best, None if lies is None else np.round(lies, 5).tolist(), tried


def _goes_in(job) -> tuple[int, tuple[str, ...], bool]:
    """Whether some of the starts of so many seconds end with these things flat in the box, whatever they are worth."""
    kind, names, seconds = job
    push, things, rng, n = _compiled(), _things(kind, names), np.random.default_rng(len(names)), len(names)
    near, end = [], time.time() + seconds
    while time.time() < end:
        pose = _shaken(near[rng.integers(len(near))][1], rng, EDGE) if len(near) > 11 else _some_start(n, rng, EDGE)
        if rng.random() < 0.5:
            pose = _some_start(n, rng, EDGE)
        left = push(pose, *things, EDGE, 160)
        if left <= ENOUGH:
            return kind, names, True
        near = sorted([*near, (left, pose)], key=lambda one: one[0])[:12]
    return kind, names, False


def _as_in_the_first(names, kind: int = 3) -> bool:
    """Whether things are as large in a kind of scenes as in the first one, so that what was found there holds here."""
    return all(pack.KINDS[kind][thing(name)] == pack.KINDS[1][thing(name)] for name in names)


def cases() -> dict[str, tuple[int, tuple[str, ...], float]]:
    """What is searched for: kind, things, and what they have to be worth at least. The loads that must not fit are looked for on
    other sides as well, with single things raised as far as still counts as flat, and with both."""
    sides = [(shoe, car) for shoe in ("shoe", "shoe/1", "shoe/2") for car in ("car", "car/1")]
    dearest, five = ("shoe", "toothbrush", "car", "power_bank"), ("car", "shoe", "hammer", "tape", "toothbrush")
    found = {}

    def add(label: str, kind: int, names, over: float) -> None:
        other = [name for name in names if "/" in name]
        found[f"kind {kind}: {label}{f' ({chr(44).join(other)})' if other else ''}"] = (kind, tuple(names), over)

    def instead(names, others):
        return tuple(next((other for other in others if thing(other) == name), name) for name in names)

    for kind in (1, 3) if not _as_in_the_first(dearest) else (1,):
        for pair in sides:
            add("four dearest", kind, instead(dearest, pair), 0.0)
        for up in (
            ("shoe/up",),
            ("car/up",),
            ("power_bank/up",),
            ("shoe/up", "car/up"),
            ("shoe/up", "power_bank/up"),
            ("car/up", "power_bank/up"),
            ("shoe/2/up", "car/up"),
            ("shoe/1/up", "car/up"),
            ("shoe/2/up", "car/1/up"),
            ("shoe/2", "car/up", "power_bank/up"),
        ):
            add("four dearest", kind, instead(dearest, up), 0.0)
    for kind in (1, 2):
        for pair, steel in product(sides, ("hammer", "hammer/1")):
            add("five things worth 248.25", kind, instead(five, (*pair, steel)), 243.1)
        add("the four of the base task worth more than the best box", kind, ("car", "shoe", "hammer", "toothbrush"),
            pack.best_of(kind)[0] + 0.1)  # fmt: skip
        for up in (("shoe",), ("car",), ("tape",), ("shoe", "tape"), ("car", "tape")):
            add("five things worth 248.25", kind, instead(five, [f"{name}/up" for name in up]), 243.1)
    for others in (
        ("car/up", "shoe/2", "tape/up"),
        ("shoe/2/up", "tape/up"),
        ("car/1/up", "shoe/2", "tape/up"),
        ("car/1", "shoe/2/up", "tape/up"),
        ("car/1/up", "shoe/1", "tape/up"),
    ):
        add("five things worth 248.25", 2, instead(five, others), 243.1)
    add("shoe, car and power bank", 3, ("shoe", "car", "power_bank"), 214.9)
    add("shoe, car, hammer and power bank worth 235.25", 1, ("car", "shoe", "hammer", "power_bank"), 235.0)
    add("shoe, tape, car and toothbrush worth 228", 2, ("shoe", "tape", "car", "toothbrush"), 227.9)
    add("shoe, power bank, tape and toothbrush worth 213", 3, ("shoe", "power_bank", "tape", "toothbrush"), 212.9)
    for kind in pack.KINDS:
        worth, load = pack.best_of(kind)
        add("best box", kind, load, worth - 0.1)
    add("power bank alone", 2, ("power_bank",), 0.0)
    add("hammer alone", 3, ("hammer",), 0.0)
    return found


def sets_that_go_in(jobs: int, seconds: float = 8.0) -> dict[str, list[list[str]]]:
    """For each kind of scenes, all sets of three or more things that go in. A set can only do so if all smaller ones in it do."""
    found: set = set()
    with Pool(jobs, _one_thread) as pool:
        for count in range(3, len(pack.GOODS)):
            tries = [
                (kind, names, seconds)
                for kind in pack.KINDS
                for names in combinations([n for n in pack.GOODS if (n,) not in pack.TOO_MUCH[kind]], count)
                if count == 3 or all((kind, less) in found for less in combinations(names, count - 1))
            ]
            found |= {(kind, names) for kind, names, fits in pool.imap_unordered(_goes_in, tries, 1) if fits}
    order = sorted(found, key=lambda one: (len(one[1]), [list(pack.GOODS).index(n) for n in one[1]]))
    return {str(kind): [list(names) for k, names in order if k == kind] for kind in pack.KINDS}


@cache
def _known() -> dict:
    """What was found earlier, as far as the things still have the sizes for which it was found."""
    if not FOUND.exists():
        return {"loads": {}, "sets": {}}
    found = json.loads(FOUND.read_text(encoding="utf-8"))

    def same(kind: int, names) -> bool:
        return all(found["sizes"][str(kind)][name] == [*pack.good(name, kind).size] for name in names)

    loads = {name: e for name, e in found["loads"].items() if same(int(name[5]), map(thing, e["load"]))}
    dearest = [name for name in loads if name.startswith("kind 1: four dearest")]
    if dearest and _as_in_the_first(loads[dearest[0]]["load"]):
        loads |= {name.replace("kind 1", "kind 3"): loads[name] for name in dearest}
    return {"loads": loads, "sets": {k: names for k, names in found["sets"].items() if same(int(k), pack.GOODS)}}


def searched() -> dict[str, dict]:
    """What the search has found, for each of ``cases``: how wide the smallest box is, how the things lie in it, and how
    many starts it took."""
    return _known()["loads"]


@cache
def go_in(kind: int) -> frozenset[frozenset[str]]:
    """All sets of three or more things of a kind that the search could lay flat into the box, whatever they are worth."""
    return frozenset(frozenset(names) for names in _known()["sets"].get(str(kind), ()))


def needs(kind: int, label: str, raised: bool = True) -> float:
    """How wide the smallest box is in which the search could lay a load, on whatever side its things lie. Unless ``raised`` is
    false, single things may also be raised as far as still counts as flat. Endless if it found no way in any box."""
    return min(
        entry["edge"] or math.inf
        for name, entry in searched().items()
        if name.startswith(f"kind {kind}: {label}") and (raised or "/up" not in name)
    )


def draw(path: Path) -> None:
    """The best box of each kind, seen from above as the robot does, and below it what stays out, all to the same scale."""
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot

    colors = {
        "shoe": "#c8372d", "toothbrush": "#2f6f9f", "car": "#7fc8a9", "hammer": "#8a8f98", "power_bank": "#3b3b45",
        "tape": "#e9e4d8",
    }  # fmt: skip
    wide, front = (50 * edge for edge in (EDGE, EDGE + LONGER))  # from the middle to the walls and to the flaps (cm)
    figure, axes = pyplot.subplots(1, len(pack.KINDS), figsize=(13.5, 7.6), facecolor="white")
    for ax, kind in zip(axes, pack.KINDS, strict=True):
        worth, order = pack.best_of(kind)
        ax.add_patch(pyplot.Rectangle((-wide, -front), 2 * wide, 2 * front, fc="#e3c99f", ec="#7a5a2b", lw=2.5))
        for end in (1, -1):
            corners = [
                (-wide, end * front),
                (wide, end * front),
                (wide - 0.4, end * (front + 1.5)),
                (0.4 - wide, end * (front + 1.5)),
            ]
            ax.add_patch(pyplot.Polygon(corners, fc="#f1e3ca", ec="#7a5a2b", lw=1.0))
            ax.text(0, end * (front + 0.75), "flap", ha="center", va="center", fontsize=8.5, color="#7a5a2b")

        def paint(name: str, x: float, y: float, angle: float) -> None:
            points = 100 * seen_from_above(kind, name) @ _turn(angle) + (x, y)
            ax.add_patch(pyplot.Polygon(points, fc=colors[name], ec="#222", lw=0.8))
            long = 100 * pack.good(name, kind).size[0]
            title = "tape" if long < 8 else name.replace("_", " ")
            upright = math.degrees(angle) % 180
            ax.text(
                x, y, f"{title}\n{long:.1f} cm" if name != "toothbrush" else f"{title} {long:.1f} cm", fontsize=8.5,
                ha="center", va="center", color="black" if name in ("car", "tape", "hammer") else "white",
                rotation=upright - 180 if upright > 90 else upright,
            )  # fmt: skip

        for name, (x, y, turned) in row(kind, order).items():
            paint(name, 100 * y, -100 * x, math.radians(turned) - math.pi / 2)
        out = [name for name in pack.GOODS if name not in order]
        for name, x in zip(out, (-6.5, 6.5), strict=True):
            paint(name, x, -front - 18, math.pi / 2)
        ax.text(0, -front - 2.7, "stays out:", ha="center", va="center", fontsize=11)
        ax.set(xlim=(-13, 13), ylim=(-front - 32.5, front + 2), xticks=[], yticks=[], aspect="equal")
        ax.set_title(f"Kind {kind}: worth {worth:g} on average", fontsize=13, fontweight="bold")
        ax.spines[:].set_visible(False)
    figure.tight_layout()
    figure.savefig(path, dpi=110)


def _store(known: dict, sets: dict) -> None:
    order = {name: known[name] for name in cases() if name in known}
    sizes = {str(kind): {name: item.size for name, item in pack.goods(kind).items()} for kind in pack.KINDS}
    FOUND.write_text(json.dumps({"box": pack.BOX_FLOOR, "sizes": sizes, "loads": order, "sets": sets}, indent=1) + "\n")


def _search_one(job) -> tuple:
    return job[0], _search(job[1:])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("starts", type=int, nargs="?", default=0, help="go on until every load has had so many")
    parser.add_argument("--only", action="append", default=[], help="only loads whose name begins like this")
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--seconds", type=float, default=60, help="of searching before the next load has its turn")
    parser.add_argument("--begin-with", type=Path, help="a file like packing.json with more layouts to begin with")
    parser.add_argument("--picture", type=Path, help="only draw what is known already")
    args = parser.parse_args()
    if args.picture:
        draw(args.picture)
        return
    known, sets = dict(searched()), _known()["sets"]
    wanted = {name: case for name, case in cases().items() if not args.only or any(map(name.startswith, args.only))}
    more = json.loads(args.begin_with.read_text(encoding="utf-8"))["loads"].values() if args.begin_with else ()
    with Pool(args.jobs, _one_thread) as pool:
        while args.starts:
            # A load that fits is no news after some hundred starts; one that does not fit needs them all.
            left = {
                name: (args.starts if (known.get(name, {}).get("edge") or 1.0) > EDGE else 500)
                - known.get(name, {}).get("starts", 0)
                for name in wanted
            }
            jobs = []
            for name in [name for name in wanted if left[name] > 0]:
                kind, names, over = wanted[name]
                old = known.get(name, {"edge": None, "poses": None, "starts": 0})
                things = [*map(thing, names)]
                alike = [e for e in (*known.values(), *more) if e["poses"] and [*map(thing, e["load"])] == things]
                hints = [entry["poses"] for entry in sorted(alike, key=lambda entry: entry["edge"])[:24]]
                times = (
                    min(math.ceil(left[name] / max(old["starts"] / old.get("turns", 1), 1)), 6) if old["starts"] else 1
                )
                jobs += [
                    (
                        name,
                        kind,
                        names,
                        over,
                        1000 * old["starts"] + turn,
                        args.seconds,
                        old["edge"],
                        old["poses"],
                        hints,
                    )
                    for turn in range(times)
                ]
            if not jobs:
                break
            for name, (edge, poses, tried) in pool.imap_unordered(_search_one, jobs, 1):
                kind, names, over = wanted[name]
                old = known.get(name, {"edge": None, "poses": None, "starts": 0, "turns": 0})
                if edge is None or (old["edge"] is not None and old["edge"] <= round(edge, 5)):
                    edge, poses = old["edge"], old["poses"]
                known[name] = {
                    "load": names,
                    "worth_over": over,
                    "edge": None if edge is None else round(edge, 5),
                    "poses": poses,
                    "starts": old["starts"] + tried,
                    "turns": old["turns"] + 1,
                }
            _store(known, sets)
            print(
                f"{time.strftime('%H:%M:%S')}: {sum(n > 0 for n in left.values())} loads had another turn", flush=True
            )
    if args.starts and not args.only:
        _store(known, sets_that_go_in(args.jobs))
    for label, (kind, names, _) in wanted.items():
        entry = known.get(label)
        if entry is None or entry["edge"] is None:
            print(f"{label}: {'not searched yet' if entry is None else 'nothing found'}")
            continue
        poses, left = push_apart(kind, names, entry["poses"], entry["edge"] + 1e-4)
        worth = average_worth(kind, names, poses) if len(names) > 1 else 0.0
        less = 1000 * (EDGE - entry["edge"])
        print(
            f"{label}: {100 * entry['edge']:.2f} cm, {abs(less):.1f} mm {'less' if less >= 0 else 'more'} than there is,"
            f" worth {worth:.2f}, {'nothing overlaps' if left <= ENOUGH else f'OVERLAPS {left:.1e}'}, {entry['starts']} starts"
        )


if __name__ == "__main__":
    main()
