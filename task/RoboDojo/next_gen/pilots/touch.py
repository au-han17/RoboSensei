"""Whether the body of a hand runs into an object, without a simulator.

    python -m task.RoboDojo.next_gen.pilots.touch     # measure the shapes again, needs trimesh, pxr and Assets/

A grasp is planned for the point between the fingertips, but a finger is 2 cm thick further up, a camera sits
on the wrist, and behind a hand that points level the forearm sweeps the table too. ``Paper`` (``moves.py``) hands
every command to :func:`hits`, :func:`bumps` and :func:`crossing`, many commands at once, and notes what runs into
what, so a script that would knock over a neighbour is found on paper. The shapes are the convex hulls the simulator
uses for the hand and the forearm; objects are boxes, or for round ones the measured radius at each height, or for
long ones like a hammer the measured width and height of each slice along their length.
"""

from __future__ import annotations

from collections.abc import Iterable
from functools import lru_cache
from itertools import pairwise
import json
import math
from pathlib import Path

import numpy as np

from task.RoboDojo.next_gen.pilots import arm, layouts

SHAPES = Path(__file__).with_name("shapes.json")
# The open box of Rigid/box/0, measured on its mesh: low walls in front and behind, and at both ends a wall that
# goes on as a flap leaning outward. Per height: outer and inner face of the left end, inner and outer of the right.
BOX = (0.29128, 0.17, 0.18182)
BOX_ENDS = np.array(
    [
        [0.0, -0.101, -0.098, 0.088, 0.091],
        [0.095, -0.103, -0.098, 0.088, 0.092],
        [0.110, -0.113, -0.105, 0.093, 0.102],
        [0.182, -0.146, -0.139, 0.139, 0.146],
    ]
)
BOX_SIDE, BOX_HEIGHT = 0.082, 0.098  # inner face and height of the walls in front and behind
BOX_BOTTOM = 0.0034
# The mug of the pour pilot: its body is a cup beside the middle of the outline, the handle a bar towards +x.
MUG = {"axis": -0.0136, "outer": 0.0322, "inner": 0.0290, "floor": 0.0059, "handle": (0.018, 0.0454, 0.011)}
SLIDING = {"link7": 1.0, "link8": -1.0}  # the fingers and the direction in which each one opens
NESTED = 0.03  # a bowl whose middle is this near to that of another one goes into it; further away, it goes across


class Rows(dict):
    """The rows of one kind of shape by asset: from ``shapes.json``, or measured for one task, see ``measure_assets``."""

    def __init__(self, kind: str, known: dict):
        super().__init__(known)
        self.kind = kind

    def __missing__(self, asset: str) -> np.ndarray:
        self[asset] = np.array(layouts.measured(asset)[self.kind])
        return self[asset]

    def __contains__(self, asset) -> bool:
        return super().__contains__(asset) or self.kind in layouts.measured(asset)


@lru_cache(maxsize=1)
def shapes() -> dict:
    found = json.loads(SHAPES.read_text(encoding="utf-8"))
    kinds = ("hand", "forearm", "round", "long")
    rows = {kind: {name: np.array(values) for name, values in found[kind].items()} for kind in kinds}
    return rows | {kind: Rows(kind, rows[kind]) for kind in ("round", "long")}


@lru_cache(maxsize=1)
def insides() -> dict[str, np.ndarray]:
    """Points inside the lower half of the fingers. The walls of the box are 3 mm thick and slip between those on the
    surface: a finger that comes down on top of a wall seemed to touch nothing."""
    found = {}
    for name, way in SLIDING.items():
        points = shapes()["hand"][name]
        low = points[points[:, 0] > arm.TIP - 0.045]
        face = way * float((way * low[:, 1]).min())  # the flat side that faces the other finger
        layers = [
            np.column_stack([low[:, 0], face + part * (low[:, 1] - face), low[:, 2]]) for part in np.arange(8) / 8
        ]
        found[name] = np.concatenate(layers)
    return found


@lru_cache(maxsize=1)
def _hand_points() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Points on the surface of the hand and points inside the lower half of its fingers, with how each one moves when
    the fingers open."""
    skin = [(points, SLIDING.get(name, 0.0)) for name, points in shapes()["hand"].items()]
    flesh = [(insides()[name], way) for name, way in SLIDING.items()]
    found = []
    for parts in (skin, flesh):
        found += [np.concatenate([p for p, _ in parts]), np.concatenate([np.full(len(p), way) for p, way in parts])]
    return tuple(found)


def _hands(origins, turned, slides, points, ways) -> np.ndarray:
    """``points`` of the hand in the frame of the pilots, for each pose of link6 and opening of the fingers: an array of
    (poses, 3, points)."""
    return turned @ points.T + origins[:, :, None] + turned[:, :, 1, None] * (slides[:, None] * ways)[:, None]


def _forearms(origins, turned) -> np.ndarray:
    """Points on the surface of the links between the elbow and the hand, for each pose."""
    links = enumerate(shapes()["forearm"].values(), 2)
    return np.concatenate([turned[:, i] @ points.T + origins[:, i, :, None] for i, points in links], axis=2)


def _slices(item: layouts.Item, points: np.ndarray) -> np.ndarray:
    """A long object as slices along x, each with its own range of y and z."""
    rows = shapes()["long"][item.asset]
    size = np.array([rows[-1, 1] - rows[0, 0], rows[:, 3].max() - rows[:, 2].min(), rows[:, 5].max()])
    x, y, z = (points / (np.array(item.size) / size)).T  # the item may be scaled
    row = rows[np.clip(np.searchsorted(rows[:, 1], x), 0, len(rows) - 1)]
    ends = np.minimum(x - rows[0, 0], rows[-1, 1] - x)
    return np.minimum(
        ends, np.minimum(np.minimum(y - row[:, 2], row[:, 3] - y), np.minimum(z - row[:, 4], row[:, 5] - z))
    )


def _in_box(points, low, high) -> np.ndarray:
    return np.minimum(points - low, np.asarray(high) - points).min(axis=1)


def _solid(item: layouts.Item, points: np.ndarray, full: bool = False) -> np.ndarray:
    """How deep each point is in the object, in its own frame. ``full``: a bowl or bottle counts as solid."""
    length, width, height = item.size
    if item.asset in shapes()["round"]:  # rows of height, inner and outer radius
        heights, inner, outer = shapes()["round"][item.asset].T
        inner = np.zeros_like(inner) if full else inner
        across, up = max(length, width) / 2 / outer.max(), height / heights[-1]  # the item may be scaled
        heights, inner, outer = up * heights, across * inner, across * outer
        radius, z = np.hypot(points[:, 0], points[:, 1]), points[:, 2]
        wall = np.minimum(np.interp(z, heights, outer) - radius, radius - np.interp(z, heights, inner))
        solid = np.interp(z, heights, inner) <= 0.0
        wall[solid] = (np.interp(z, heights, outer) - radius)[solid]
        return np.minimum(wall, np.minimum(z, height - z))
    if item.asset in shapes()["long"]:
        return _slices(item, points)
    if item.asset == "Rigid/mug/15":
        x, y, z = (points / np.array(item.scale)).T  # it is as wide in x as in y
        radius, (near, far, thick) = np.hypot(x - MUG["axis"], y), MUG["handle"]
        wall = np.minimum(MUG["outer"] - radius, np.maximum(radius - MUG["inner"], MUG["floor"] - z))
        handle = np.minimum(np.minimum(x - near, far - x), np.minimum(thick - np.abs(y), radius - MUG["outer"] + 0.002))
        return item.scale[0] * np.minimum(np.maximum(wall, handle), np.minimum(z, height / item.scale[2] - z))
    if item.name == "box":
        x, y, z = (points / (np.array(item.size) / BOX)).T
        half, (levels, *faces) = BOX[1] / 2, BOX_ENDS.T
        left, left_in, right_in, right = (np.interp(z, levels, face) for face in faces)
        inside = np.minimum(np.minimum(z, BOX[2] - z), half - np.abs(y))
        ends = np.maximum(np.minimum(x - left, left_in - x), np.minimum(x - right_in, right - x))
        sides = np.minimum(np.minimum(x - left, right - x), np.minimum(np.abs(y) - BOX_SIDE, BOX_HEIGHT - z))
        bottom = np.minimum(np.minimum(x - left, right - x), BOX_BOTTOM - z)
        return np.minimum(inside, np.maximum(np.maximum(ends, sides), bottom))
    if item.outline == "ellipse":
        half = np.array([length, width]) / 2
        level = np.linalg.norm(points[:, :2] / half, axis=1)  # 1 on the rim; from there the distance to first order
        steep = np.linalg.norm(points[:, :2] / half**2, axis=1)
        inward = level * (1 - level) / np.maximum(steep, 1e-9)
        return np.minimum(np.where(level < 1e-6, half.min(), inward), np.minimum(points[:, 2], height - points[:, 2]))
    if item.outline == "t":
        bar, stem = length / 4, width / 3
        cross = _in_box(points, (-length / 2, -width / 2, 0.0), (-length / 2 + bar, width / 2, height))
        return np.maximum(cross, _in_box(points, (-length / 2 + bar, -stem / 2, 0.0), (length / 2, stem / 2, height)))
    return _in_box(points, (-length / 2, -width / 2, 0.0), (length / 2, width / 2, height))


def depths(item: layouts.Item, position, rotation: np.ndarray, points: np.ndarray) -> np.ndarray:
    """How deep each point is inside the object when it is at this pose; negative outside."""
    return _solid(item, (points - np.asarray(position)) @ rotation)


def _through_walls(box: layouts.Item, positions, rotations, points: np.ndarray) -> np.ndarray:
    """How far below the rim of the open box a body reaches through one of its walls, one row for each pose of its
    ``points`` (poses, 3, points): it has points on both sides of that wall, and both lie lower than the rim. Minus
    infinity where it reaches through none. A point is never deeper in a wall than half its thickness, so to
    :func:`_solid` a power bank that was carried straight through one seemed to touch it by 2 mm."""
    scale = np.array(box.size) / BOX
    x, y, z = np.moveaxis(rotations.transpose(0, 2, 1) @ (points - positions[:, :, None]) / scale[:, None], 1, 0)
    half, (levels, *faces) = BOX[1] / 2, BOX_ENDS.T
    left, left_in, right_in, right = (np.interp(z, levels, face) for face in faces)
    ends, sides = (np.abs(y) < half) & (z < BOX[2]), (x > left) & (x < right) & (z < BOX_HEIGHT)
    walls = (
        (ends & (x < left), ends & (x > left_in), BOX[2]),
        (ends & (x > right), ends & (x < right_in), BOX[2]),
        (sides & (y < -half), sides & (y > -BOX_SIDE), BOX_HEIGHT),
        (sides & (y > half), sides & (y < BOX_SIDE), BOX_HEIGHT),
    )
    deepest = np.full(len(points), -np.inf)
    for outside, inside, rim in walls:
        lowest = [np.where(part, z, np.inf).min(axis=1) for part in (outside, inside)]
        deepest = np.maximum(deepest, rim - np.maximum(*lowest))
    return scale[2] * deepest


def _sides(along: tuple[float, float], width: float, height: float) -> np.ndarray:
    """Points on the four upright sides of a box that reaches from one x to another, along it at most 3 cm apart."""
    count = max(5, math.ceil((along[1] - along[0]) / 0.03) + 1)
    steps = np.linspace(*along, count), np.linspace(-width / 2, width / 2, 5), np.linspace(0, height, 3)
    grid = np.stack(np.meshgrid(*steps, indexing="ij"), axis=-1).reshape(-1, 3)
    return grid[np.isin(grid[:, 0], along) | np.isclose(np.abs(grid[:, 1]), width / 2)]


def frame_of(item: layouts.Item, turns: int = 12) -> np.ndarray:
    """Points on the surface of an object, in its own frame: enough to notice that it is carried into another. Round
    ones have ``turns`` of them at every height."""
    length, width, height = item.size
    if item.asset in shapes()["round"]:
        levels, _, outer = shapes()["round"][item.asset].T
        up, across = height / levels[-1], max(length, width) / 2 / outer.max()
        angles = np.linspace(0, 2 * math.pi, turns, endpoint=False)
        circle = np.stack([np.cos(angles), np.sin(angles), np.zeros(turns)], axis=1)
        return np.concatenate([across * r * circle + (0, 0, up * z) for z, r in zip(levels, outer, strict=True)])
    if item.asset in shapes()["long"]:
        rows = shapes()["long"][item.asset]
        scale = np.array(item.size) / (rows[-1, 1] - rows[0, 0], rows[:, 3].max() - rows[:, 2].min(), rows[:, 5].max())
        corners = [
            ((a + b) / 2, y, z) for a, b, y0, y1, z0, z1 in rows for y in (y0, y1) for z in (z0, (z0 + z1) / 2, z1)
        ]
        ends = [
            (x, y, z) for x, row in ((rows[0, 0], rows[0]), (rows[-1, 1], rows[-1])) for y in row[2:4] for z in row[4:]
        ]
        return np.array(corners + ends) * scale
    if item.outline == "ellipse":
        angles = np.radians(np.arange(0, 360, 15))
        rim = np.stack([length / 2 * np.cos(angles), width / 2 * np.sin(angles), 0 * angles], axis=1)
        return np.concatenate([rim, rim + (0, 0, height)])
    if item.outline == "t":  # the bar across one end and the stem from it to the other
        bar, stem = length / 4, width / 3
        return np.concatenate(
            [
                _sides((-length / 2, -length / 2 + bar), width, height),
                _sides((-length / 2 + bar, length / 2), stem, height),
            ]
        )
    return _sides((-length / 2, length / 2), width, height)


class Cloud:
    """Points of one thing at many poses, (poses, 3, points), and how far they reach."""

    def __init__(self, points: np.ndarray):
        self.points, self.low, self.high = points, points.min(axis=2), points.max(axis=2)

    def inside(self, item: layouts.Item, positions, rotations, margin: float = 0.0, full: bool = False) -> np.ndarray:
        """For each pose how deep the deepest point is in the object at its own pose of that row; minus infinity where
        none is nearer to it than ``margin``."""
        found, reach = np.full(len(self.points), -np.inf), math.hypot(*item.size) + margin
        near = np.nonzero(((positions - reach <= self.high) & (positions + reach >= self.low)).all(axis=1))[0]
        if len(near):
            local = rotations[near].transpose(0, 2, 1) @ (self.points[near] - positions[near, :, None])
            length, width, height = item.size
            within = (np.abs(local[:, 0]) < length / 2 + margin) & (np.abs(local[:, 1]) < width / 2 + margin)
            row, point = np.nonzero(within & (local[:, 2] > -margin) & (local[:, 2] < height + margin))
            if len(row):
                np.maximum.at(found, near[row], _solid(item, local[row, :, point], full))
        return found


def _across(item: layouts.Item, positions, rotations, other: layouts.Item, places, facings) -> np.ndarray:
    """How deep one bowl is in another that it goes across and not into. A wall is 5 mm thick, so no point is ever more than
    2.5 mm deep in it: from outside, the other bowl has to count as full."""
    found = np.full(len(positions), -np.inf)
    rows = np.nonzero(np.linalg.norm((positions - places)[:, :2], axis=1) > NESTED)[0]
    if len(rows):
        cloud = Cloud(rotations[rows] @ frame_of(item, turns=36).T + positions[rows, :, None])
        found[rows] = cloud.inside(other, places[rows], facings[rows], full=True)
    return found


def bumps(
    item: layouts.Item, positions, rotations, objects, tolerance: float = 0.003, into: Iterable[str] = ()
) -> dict[str, np.ndarray]:
    """What a carried object runs into and how deep, one row for each of its poses. ``objects`` are (name, item,
    positions, rotations) with as many rows; ``into`` names the bowls that a carried one is to be set into or onto."""
    cloud, found = Cloud(rotations @ frame_of(item).T + positions[:, :, None]), {}
    for name, other, places, facings in objects:
        if other.size[2] >= 0.006:
            deep = cloud.inside(other, places, facings)
            if name == "box":
                deep = np.maximum(deep, _through_walls(other, places, facings, cloud.points))
            if "bowl" in item.asset and "bowl" in other.asset and name not in into:
                deep = np.maximum(deep, _across(item, positions, rotations, other, places, facings))
            if (deep > tolerance).any():
                found[name] = np.where(deep > tolerance, deep, 0.0)
    return found


def hits(side: str, links, openings, objects, tolerance: float = 0.002, wary=None) -> dict[str, np.ndarray]:
    """What the hand or the forearm runs into and how deep, one row for each pose of the arm (``arm.links``): names of
    ``objects`` (name, item, positions, rotations, which rows count) or ``table``. ``wary`` names objects that count as
    that much thicker: a mug falls over when it is only grazed."""
    (origins, turned), wary, found = links, wary or {}, {}
    slides = np.array([arm.slide(opening) for opening in openings])
    skin, ways, flesh, moves = _hand_points()

    def note(name: str, deep: np.ndarray, least: float) -> None:
        if (deep > least).any():
            found[name] = np.maximum(np.where(deep > least, deep, 0.0), found.get(name, 0.0))

    hand = Cloud(_hands(origins[:, 5], turned[:, 5], slides, skin, ways))
    kinds = shapes()
    for cloud, kind in ((hand, "hand"), (Cloud(_forearms(origins, turned)), "forearm")):
        note("table", wary.get("table", 0.0) - cloud.low[:, 2], tolerance + 0.001)
        for name, item, positions, rotations, counts in objects:
            if item.size[2] < 0.006:  # mats and printed outlines
                continue
            more = wary.get(name, 0.0)
            deep = cloud.inside(item, positions, rotations, more)
            if name == "box" and cloud is hand:
                off = np.linalg.norm(origins[:, 5] - positions, axis=1)
                rows = np.nonzero(off < AROUND_HAND + math.hypot(*item.size))[0]
                if len(rows):
                    within = Cloud(_hands(origins[rows, 5], turned[rows, 5], slides[rows], flesh, moves))
                    deep[rows] = np.maximum(deep[rows], within.inside(item, positions[rows], rotations[rows], more))
            if name == "box":  # each part by itself: two fingers may well have a wall between them
                ends = np.cumsum([len(points) for points in kinds[kind].values()])
                for part in np.split(cloud.points, ends[:-1], axis=2):
                    deep = np.maximum(deep, _through_walls(item, positions, rotations, part))
            note(name, np.where(counts, deep + more, 0.0), tolerance)
    return found


HOUSING = (np.array([-0.03, -0.0863, -0.0303]), np.array([0.084, 0.0863, 0.0303]))  # of the gripper, on link6
LENS = (np.array([0.047, -0.045, 0.0]), np.array([0.088, 0.045, 0.072]))
FOREARM = 0.05  # radius that covers the links between the elbow and the hand
AROUND_HAND = 0.20  # radius around link6 that covers the whole hand


def _off_segment(points, start, end) -> np.ndarray:
    """Distance of points (rows, 3, any number) from one line for each row."""
    way, points = end - start, points - start[:, :, None]
    long = np.maximum((way * way).sum(axis=1), 1e-9)
    along = np.clip((way[:, None] @ points)[:, 0] / long[:, None], 0.0, 1.0)
    return np.linalg.norm(points - way[:, :, None] * along[:, None], axis=1)


def crossing(links: dict, openings: dict) -> np.ndarray:
    """How deep the two hands and forearms are inside each other, one row for each pose of both arms."""
    deepest = np.zeros(len(links["left"][0]))
    skin, ways, _, _ = _hand_points()
    for side, other in (("left", "right"), ("right", "left")):
        (origins, turned), (others, facing) = links[side], links[other]
        chain = [others[:, i] for i in range(2, 6)]
        off_arm = np.min([_off_segment(origins[:, 5, :, None], *ends)[:, 0] for ends in pairwise(chain)], axis=0)
        off_hand = np.linalg.norm(origins[:, 5] - others[:, 5], axis=1)
        rows = np.nonzero((off_arm < AROUND_HAND + FOREARM) | (off_hand < 2 * AROUND_HAND))[0]
        if not len(rows):
            continue
        slides = {s: np.array([arm.slide(openings[s][row]) for row in rows]) for s in (side, other)}
        points = _hands(origins[rows, 5], turned[rows, 5], slides[side], skin, ways)
        local = facing[rows, 5].transpose(0, 2, 1) @ (points - others[rows, 5, :, None])
        wide = 0.038 + slides[other]
        fingers = np.array([[[0.07, -w, -0.03], [arm.TIP, w, 0.03]] for w in wide])
        for low, high in (*((b[0][None], b[1][None]) for b in (HOUSING, LENS)), (fingers[:, 0], fingers[:, 1])):
            deep = np.minimum(local - low[:, :, None], high[:, :, None] - local).min(axis=1).max(axis=1)
            deepest[rows] = np.maximum(deepest[rows], deep)
        for start, end in pairwise(chain):
            deep = FOREARM - _off_segment(points, start[rows], end[rows]).min(axis=1)
            deepest[rows] = np.maximum(deepest[rows], deep)
    return deepest


# Measuring --------------------------------------------------------------------------------------------------


def _spread(mesh, count: int) -> np.ndarray:
    """Points spread evenly over the convex hull of a mesh, and its corners."""
    import trimesh

    hull = mesh.convex_hull
    points, _ = trimesh.sample.sample_surface_even(hull, count, seed=0)
    return np.concatenate([hull.vertices[:: max(1, len(hull.vertices) // 60)], points])


def _hand() -> dict[str, list]:
    import trimesh
    from trimesh.transformations import euler_matrix, translation_matrix

    folder = layouts.ROOT / "Assets/Robots/x5/meshes"
    mount = translation_matrix((0.057, 0, 0)) @ euler_matrix(0, 0, -math.pi)
    lens = mount @ translation_matrix((-0.0275, 0, 0.05)) @ euler_matrix(0, 0.3491, math.pi)
    places = {
        "link6": ("link6.STL", np.eye(4)),
        "link7": ("link7.STL", translation_matrix((0.08657, 0.024896, -0.0002436))),
        "link8": ("link8.STL", translation_matrix((0.08657, -0.0249, -0.00024366))),
        "camera_base": ("camera_base.glb", mount),
        "camera": ("camera.glb", lens @ euler_matrix(0, 0, -math.pi / 2)),
    }
    found = {}
    for name, (file, place) in places.items():
        mesh = trimesh.load(folder / file, force="mesh")
        mesh.apply_transform(place)
        found[name] = np.round(_spread(mesh, 260 if name in SLIDING else 90), 4).tolist()
    return found


def _forearm() -> dict[str, list]:
    import trimesh

    folder = layouts.ROOT / "Assets/Robots/x5/meshes"
    links = {"link3": 200, "link4": 90, "link5": 90}
    return {
        name: np.round(_spread(trimesh.load(folder / f"{name}.STL", force="mesh"), count), 4).tolist()
        for name, count in links.items()
    }


def _mesh(asset: str, frame: dict | None = None):
    """The visible surface of an asset in the frame of the layouts: middle of its outline at 0, standing on z = 0."""
    from pxr import Usd, UsdGeom
    import trimesh

    from task.RoboDojo.next_gen.pilots.measure_assets import file_of

    stage = Usd.Stage.Open(str(file_of(asset)))
    cache, pieces = UsdGeom.XformCache(), []
    for prim in stage.Traverse():
        if "collision" in str(prim.GetPath()).lower() or UsdGeom.Imageable(prim).ComputeVisibility() == "invisible":
            continue
        matrix = np.array(cache.GetLocalToWorldTransform(prim))
        if prim.IsA(UsdGeom.Cube):
            box = trimesh.creation.box(extents=[UsdGeom.Cube(prim).GetSizeAttr().Get()] * 3)
            pieces.append(trimesh.Trimesh(box.vertices @ matrix[:3, :3] + matrix[3, :3], box.faces, process=False))
        if not prim.IsA(UsdGeom.Mesh):
            continue
        mesh = UsdGeom.Mesh(prim)
        points = np.array(mesh.GetPointsAttr().Get(), dtype=float)
        points = points @ matrix[:3, :3] + matrix[3, :3]
        counts, faces = np.array(mesh.GetFaceVertexCountsAttr().Get()), np.array(mesh.GetFaceVertexIndicesAttr().Get())
        starts = np.concatenate([[0], np.cumsum(counts)[:-1]])
        fans = [(faces[s], faces[s + i], faces[s + i + 1]) for s, c in zip(starts, counts) for i in range(1, c - 1)]
        pieces.append(trimesh.Trimesh(points, fans, process=False))
    whole = trimesh.util.concatenate(pieces)
    w, x, y, z = (frame or layouts.FRAMES[asset])["rotation"]
    whole.apply_transform(trimesh.transformations.quaternion_matrix((w, x, y, z)))
    low, high = whole.bounds
    whole.apply_translation(-np.array([*(low + high)[:2] / 2, low[2]]))
    return whole


def _long(asset: str, slices: int = 24, frame: dict | None = None) -> list:
    """For slices along x: from, to, and the range of y and z there."""
    import trimesh

    points, _ = trimesh.sample.sample_surface(_mesh(asset, frame), 60000, seed=0)
    edges, rows = np.linspace(points[:, 0].min(), points[:, 0].max(), slices + 1), []
    for start, end in pairwise(edges):
        near = points[(points[:, 0] >= start) & (points[:, 0] <= end)]
        rows.append([round(float(v), 4) for v in (start, end, *np.ravel(np.stack([near.min(0), near.max(0)], 1)[1:]))])
    return rows


def _round(asset: str, hollow: bool = False, frame: dict | None = None) -> list:
    """Height, inner and outer radius of an upright round object; the inner radius is 0 where it is solid."""
    import trimesh

    whole, category = _mesh(asset, frame), asset.split("/")[1]
    high = whole.bounds[1]
    points, _ = trimesh.sample.sample_surface(whole, 60000, seed=0)
    radius, height, rows = np.hypot(points[:, 0], points[:, 1]), high[2], []
    for level in np.linspace(0, height, 13):
        near = radius[np.abs(points[:, 2] - level) < height / 26]
        inner = float(np.percentile(near, 2)) if hollow or category == "bowl" and level > height / 8 else 0.0
        rows.append([round(float(v), 4) for v in (level, inner if inner > 0.004 else 0.0, near.max())])
    return rows


def main() -> None:
    kinds = ("/bowl/", "/matryoshka_dolls/", "/wuliangye/", "/minus/")
    rounds = [name for name in layouts.FRAMES if any(kind in name for kind in kinds)]
    long = [asset for name, (asset, *_) in layouts.GOODS.items() if name != "tape"]
    found = {"hand": _hand(), "forearm": _forearm(), "round": {name: _round(name) for name in rounds}}
    found["long"] = {name: _long(name) for name in long}
    SHAPES.write_text(json.dumps(found, separators=(",", ":")) + "\n", encoding="utf-8")
    for name, rows in found["round"].items():
        print(name, rows)
    for name, points in (found["hand"] | found["forearm"]).items():
        print(name, len(points), np.min(points, axis=0), np.max(points, axis=0))


if __name__ == "__main__":
    main()
