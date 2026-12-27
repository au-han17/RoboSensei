"""Whether the body of a hand runs into an object, without a simulator.

    python -m task.RoboDojo.next_gen.pilots.touch     # measure the shapes again, needs trimesh, pxr and Assets/

A grasp is planned for the point between the fingertips, but a finger is 2 cm thick further up, a camera sits
on the wrist, and behind a hand that points level the forearm sweeps the table too. ``Paper`` (``moves.py``) calls :func:`depths` at every command and notes what the hands run into, so
a script that would knock over a neighbour is found on paper. The shapes are the convex hulls the simulator uses
for the hand and the forearm; objects are boxes, or for round ones the measured radius at each height, or for long
ones like a hammer the measured width and height of each slice along their length.
"""

from __future__ import annotations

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


@lru_cache(maxsize=1)
def shapes() -> dict:
    found = json.loads(SHAPES.read_text(encoding="utf-8"))
    kinds = ("hand", "forearm", "round", "long")
    return {kind: {name: np.array(values) for name, values in found[kind].items()} for kind in kinds}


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


def body(side: str, joints, opening: float) -> dict[str, np.ndarray]:
    """Points on the surface of the hand's parts in the frame of the pilots; ``opening`` is the gripper command."""
    origin, rotation, _ = arm.forward(side, joints, reach=0.0)
    parts = {}
    for name, points in shapes()["hand"].items():
        slide = SLIDING.get(name, 0.0) * arm.slide(opening)
        parts[name] = origin + (points + (0.0, slide, 0.0)) @ rotation.T
    return parts


def fingers(side: str, joints, opening: float) -> np.ndarray:
    """Points inside the lower half of both fingers, in the frame of the pilots."""
    origin, rotation, _ = arm.forward(side, joints, reach=0.0)
    slides = {name: (0.0, way * arm.slide(opening), 0.0) for name, way in SLIDING.items()}
    return np.concatenate([origin + (insides()[name] + slide) @ rotation.T for name, slide in slides.items()])


def forearm(side: str, joints) -> np.ndarray:
    """Points on the surface of the links between the elbow and the hand."""
    frames, links = arm.forearm(side, joints), shapes()["forearm"].values()
    return np.concatenate([origin + points @ turned.T for (origin, turned), points in zip(frames, links, strict=True)])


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


def _solid(item: layouts.Item, points: np.ndarray) -> np.ndarray:
    length, width, height = item.size
    if item.asset in shapes()["round"]:  # rows of height, inner and outer radius
        heights, inner, outer = shapes()["round"][item.asset].T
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
        x, y, z = points.T
        radius, (near, far, thick) = np.hypot(x - MUG["axis"], y), MUG["handle"]
        wall = np.minimum(MUG["outer"] - radius, np.maximum(radius - MUG["inner"], MUG["floor"] - z))
        handle = np.minimum(np.minimum(x - near, far - x), np.minimum(thick - np.abs(y), radius - MUG["outer"] + 0.002))
        return np.minimum(np.maximum(wall, handle), np.minimum(z, height - z))
    if item.name == "box":
        x, y, z = (points / (np.array(item.size) / BOX)).T
        half, (levels, *faces) = BOX[1] / 2, BOX_ENDS.T
        left, left_in, right_in, right = (np.interp(z, levels, face) for face in faces)
        inside = np.minimum(np.minimum(z, BOX[2] - z), half - np.abs(y))
        ends = np.maximum(np.minimum(x - left, left_in - x), np.minimum(x - right_in, right - x))
        sides = np.minimum(np.minimum(x - left, right - x), np.minimum(np.abs(y) - BOX_SIDE, BOX_HEIGHT - z))
        bottom = np.minimum(np.minimum(x - left, right - x), BOX_BOTTOM - z)
        return np.minimum(inside, np.maximum(np.maximum(ends, sides), bottom))
    if item.outline == "t":
        bar, stem = length / 4, width / 3
        cross = _in_box(points, (-length / 2, -width / 2, 0.0), (-length / 2 + bar, width / 2, height))
        return np.maximum(cross, _in_box(points, (-length / 2 + bar, -stem / 2, 0.0), (length / 2, stem / 2, height)))
    return _in_box(points, (-length / 2, -width / 2, 0.0), (length / 2, width / 2, height))


def depths(item: layouts.Item, position, rotation: np.ndarray, points: np.ndarray) -> np.ndarray:
    """How deep each point is inside the object when it is at this pose; negative outside."""
    return _solid(item, (points - np.asarray(position)) @ rotation)


def _sides(along: tuple[float, float], width: float, height: float) -> np.ndarray:
    """Points on the four upright sides of a box that reaches from one x to another."""
    steps = np.linspace(*along, 5), np.linspace(-width / 2, width / 2, 5), np.linspace(0, height, 3)
    grid = np.stack(np.meshgrid(*steps, indexing="ij"), axis=-1).reshape(-1, 3)
    return grid[np.isin(grid[:, 0], along) | np.isclose(np.abs(grid[:, 1]), width / 2)]


def frame_of(item: layouts.Item) -> np.ndarray:
    """Points on the surface of an object, in its own frame: enough to notice that it is carried into another."""
    length, width, height = item.size
    if item.asset in shapes()["round"]:
        levels, _, outer = shapes()["round"][item.asset].T
        up, across = height / levels[-1], max(length, width) / 2 / outer.max()
        angles = np.radians(np.arange(0, 360, 30))
        circle = np.stack([np.cos(angles), np.sin(angles), np.zeros(12)], axis=1)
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
    if item.outline == "t":  # the bar across one end and the stem from it to the other
        bar, stem = length / 4, width / 3
        return np.concatenate(
            [
                _sides((-length / 2, -length / 2 + bar), width, height),
                _sides((-length / 2 + bar, length / 2), stem, height),
            ]
        )
    return _sides((-length / 2, length / 2), width, height)


def bumps(item: layouts.Item, position, rotation: np.ndarray, objects, tolerance: float = 0.003) -> dict[str, float]:
    """What a carried object runs into and how deep."""
    points, found = frame_of(item) @ rotation.T + np.asarray(position), {}
    for name, other, place, facing in objects:
        if other.size[2] >= 0.006 and (deepest := float(depths(other, place, facing, points).max())) > tolerance:
            found[name] = deepest
    return found


def hits(side: str, joints, opening: float, objects, tolerance: float = 0.002, wary=None) -> dict[str, float]:
    """What the hand or the forearm runs into and how deep: names of ``objects`` (name, item, position, rotation) or
    ``table``. ``wary`` names objects that count as that much thicker: a mug falls over when it is only grazed."""
    wary = wary or {}
    found: dict[str, float] = {}
    hand = np.concatenate(list(body(side, joints, opening).values()))
    for points in (hand, forearm(side, joints)):
        if (below := wary.get("table", 0.0) - float(points[:, 2].min())) > tolerance + 0.001:
            found["table"] = max(below, found.get("table", 0.0))
        low, high = points.min(axis=0), points.max(axis=0)
        for name, item, position, rotation in objects:
            if item.size[2] < 0.006:  # mats and printed outlines
                continue
            reach = math.hypot(*item.size)
            if np.any(np.asarray(position) - reach > high) or np.any(np.asarray(position) + reach < low):
                continue
            solid = (
                np.concatenate([points, fingers(side, joints, opening)]) if name == "box" and points is hand else points
            )
            deepest = float(depths(item, position, rotation, solid).max()) + wary.get(name, 0.0)
            if deepest > tolerance:
                found[name] = max(deepest, found.get(name, 0.0))
    return found


HOUSING = (np.array([-0.03, -0.0863, -0.0303]), np.array([0.084, 0.0863, 0.0303]))  # of the gripper, on link6
LENS = (np.array([0.047, -0.045, 0.0]), np.array([0.088, 0.045, 0.072]))
FOREARM = 0.05  # radius that covers the links between the elbow and the hand


def crossing(joints: dict, opening: dict) -> float:
    """How deep the two hands and forearms are inside each other."""
    deepest = 0.0
    for side, other in (("left", "right"), ("right", "left")):
        points = np.concatenate(list(body(side, joints[side], opening[side]).values()))
        origin, rotation, _ = arm.forward(other, joints[other], reach=0.0)
        local = (points - origin) @ rotation
        width = 0.038 + arm.slide(opening[other])
        fingers = (np.array([0.07, -width, -0.03]), np.array([arm.TIP, width, 0.03]))
        deepest = max(deepest, *(float(_in_box(local, *box).max()) for box in (HOUSING, LENS, fingers)))
        chain = arm.bones(other, joints[other])[:4]
        for start, end in zip(chain[:-1], chain[1:], strict=True):
            along = np.clip((points - start) @ (end - start) / max((end - start) @ (end - start), 1e-9), 0.0, 1.0)
            near = np.linalg.norm(points - start - along[:, None] * (end - start), axis=1)
            deepest = max(deepest, FOREARM - float(near.min()))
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


def _mesh(asset: str):
    """The visible surface of an asset in the frame of the layouts: middle of its outline at 0, standing on z = 0."""
    from pxr import Usd, UsdGeom
    import trimesh

    kind, category, index = asset.split("/")
    stage = Usd.Stage.Open(str(layouts.ROOT / f"Assets/Object/RoboDojo/{kind}/{category}/{int(index):05d}/object.usdz"))
    cache, pieces = UsdGeom.XformCache(), []
    for prim in stage.Traverse():
        if not prim.IsA(UsdGeom.Mesh) or "collision" in str(prim.GetPath()).lower():
            continue
        mesh = UsdGeom.Mesh(prim)
        points = np.array(mesh.GetPointsAttr().Get(), dtype=float)
        matrix = np.array(cache.GetLocalToWorldTransform(prim))
        points = points @ matrix[:3, :3] + matrix[3, :3]
        counts, faces = np.array(mesh.GetFaceVertexCountsAttr().Get()), np.array(mesh.GetFaceVertexIndicesAttr().Get())
        starts = np.concatenate([[0], np.cumsum(counts)[:-1]])
        fans = [(faces[s], faces[s + i], faces[s + i + 1]) for s, c in zip(starts, counts) for i in range(1, c - 1)]
        pieces.append(trimesh.Trimesh(points, fans, process=False))
    whole = trimesh.util.concatenate(pieces)
    frame = layouts.FRAMES[asset]
    w, x, y, z = frame["rotation"]
    whole.apply_transform(trimesh.transformations.quaternion_matrix((w, x, y, z)))
    low, high = whole.bounds
    whole.apply_translation(-np.array([*(low + high)[:2] / 2, low[2]]))
    return whole


def _long(asset: str, slices: int = 24) -> list:
    """For slices along x: from, to, and the range of y and z there."""
    import trimesh

    points, _ = trimesh.sample.sample_surface(_mesh(asset), 60000, seed=0)
    edges, rows = np.linspace(points[:, 0].min(), points[:, 0].max(), slices + 1), []
    for start, end in pairwise(edges):
        near = points[(points[:, 0] >= start) & (points[:, 0] <= end)]
        rows.append([round(float(v), 4) for v in (start, end, *np.ravel(np.stack([near.min(0), near.max(0)], 1)[1:]))])
    return rows


def _round(asset: str) -> list:
    """Height, inner and outer radius of an upright round object; the inner radius is 0 where it is solid."""
    import trimesh

    whole, category = _mesh(asset), asset.split("/")[1]
    high = whole.bounds[1]
    points, _ = trimesh.sample.sample_surface(whole, 60000, seed=0)
    radius, height, rows = np.hypot(points[:, 0], points[:, 1]), high[2], []
    for level in np.linspace(0, height, 13):
        near = radius[np.abs(points[:, 2] - level) < height / 26]
        hollow = float(np.percentile(near, 2)) if category == "bowl" and level > height / 8 else 0.0
        rows.append([round(float(v), 4) for v in (level, hollow, near.max())])
    return rows


def main() -> None:
    kinds = ("/bowl/", "/matryoshka_dolls/", "/wuliangye/", "/minus/")
    rounds = [name for name in layouts.FRAMES if any(kind in name for kind in kinds)]
    long = [asset for name, (asset, _) in layouts.GOODS.items() if name != "tape"]
    found = {"hand": _hand(), "forearm": _forearm(), "round": {name: _round(name) for name in rounds}}
    found["long"] = {name: _long(name) for name in long}
    SHAPES.write_text(json.dumps(found, separators=(",", ":")) + "\n", encoding="utf-8")
    for name, rows in found["round"].items():
        print(name, rows)
    for name, points in (found["hand"] | found["forearm"]).items():
        print(name, len(points), np.min(points, axis=0), np.max(points, axis=0))


if __name__ == "__main__":
    main()
