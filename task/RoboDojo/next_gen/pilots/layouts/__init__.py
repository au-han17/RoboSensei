"""The start scene of a pilot for any seed, and the layout file Isaac Sim loads it from.

    python -m task.RoboDojo.next_gen.pilots.layouts align_blocks_tri_plane --seeds 0-9

Positions are drawn from the ranges in ``docs/pilots/<pilot>/design.md`` and rejected until every clearance holds, so
whatever is claimed about a scene can be checked over all seeds instead of on one drawing (``claims``).

This file holds what the tasks share. Each task has a file of its own beside it, named like the task, with

    scene(rng, share)           the items of one draw; ``share`` runs evenly from 0 to 1 over the seeds, for kinds of scenes
    params(items)               what differs from scene to scene and has to be told to the scoring
    more_of_the_layout(items)   further entries of the layout file, if any
    REDRAWN                     seeds whose first draw did not stand still in the simulator, if any

Lengths are metres in the frame of RoboDojo's saved scenes: x to the right, y away from the robot, z up from the
table top. The arms stand at y = -0.45; the centre of the table is at y = -0.05, not at the origin.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass, field, replace
from functools import cache, lru_cache, partial
from importlib import import_module
from itertools import combinations, islice, permutations, product
import json
import math
from pathlib import Path
import zlib

import numpy as np

from kata import geometry as geo
from kata.geometry import ellipse_distance

ROOT = Path(__file__).resolve().parents[5]
OUTPUT = ROOT / "task/RoboDojo/layouts/arx_x5"
TABLE_TOP = 0.765
MEASURED = Path(__file__).parent.with_name("measured")


@cache
def measured(asset: str) -> dict:
    """What ``measure_assets.py`` wrote about an asset outside the common tables, or what an object of our own says itself."""
    kind, category, index = asset.split("/")
    own = ROOT / "task/RoboDojo/objects" / kind / category / f"{int(index):05d}" / "metadata.json"
    for file in (MEASURED / f"{kind}.{category}.{int(index)}.json", own):
        if file.exists():
            return json.loads(file.read_text(encoding="utf-8"))
    return {}


class Frames(dict):
    """How each asset lies on a surface: the common table ``asset_frames.json``, and what was measured for one task."""

    def __missing__(self, asset: str) -> dict:
        self[asset] = measured(asset)["frame"]
        return self[asset]

    def __contains__(self, asset) -> bool:
        return super().__contains__(asset) or "frame" in measured(asset)


FRAMES = Frames(json.loads(Path(__file__).parent.with_name("asset_frames.json").read_text(encoding="utf-8")))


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
    outline: str = "box"  # "box", "disc", "ellipse", or "rects" for several rectangles, such as a T
    value: int | None = None  # what the instruction says it is worth
    rects: tuple = ()  # for "rects": the rectangles (x0, x1, y0, y1) that make up the footprint, in its own frame
    physics: dict = field(default_factory=dict)  # further entries for the simulator, such as {"convex_hull": True}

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
            for x0, x1, y0, y1 in self.rects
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


def out_of_line(*blocks: Item) -> float:
    """Largest distance of the blocks from the straight line that fits them best."""
    points = np.array([block.pos[:2] for block in blocks])
    points -= points.mean(axis=0)
    across = np.linalg.svd(points, full_matrices=False)[2][1]
    return float(np.abs(points @ across).max())


def within(points: np.ndarray, polygon: np.ndarray) -> np.ndarray:
    """Which points lie inside a convex polygon given counter-clockwise."""
    edges = np.roll(polygon, -1, axis=0) - polygon
    rel = points[:, None, :] - polygon[None, :, :]
    return np.all(edges[None, :, 0] * rel[:, :, 1] - edges[None, :, 1] * rel[:, :, 0] >= 0, axis=1)


SEEN = 0.7  # share of every object that some camera shows while the arms are still at rest


def in_sight(item: Item, beyond: float = -1.0) -> bool:
    from task.RoboDojo.next_gen.pilots import sight

    return max(sight.shown(item, beyond).values()) >= SEEN


class Scene(dict):
    """The items of a start scene by name, and the task it belongs to."""

    pilot: str = ""


def part(pilot: str):
    """The file of a task."""
    return import_module(f"{__name__}.{pilot}")


PILOTS = tuple(sorted(file.stem for file in Path(__file__).parent.glob("*.py") if not file.stem.startswith("_")))


def __getattr__(name: str):
    """What a task's own file defines can be read as if it stood here."""
    if not name.startswith("__"):
        for pilot in PILOTS:
            if name in vars(part(pilot)):
                return getattr(part(pilot), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def sample(pilot: str, seed: int) -> Scene:
    """The start scene of ``pilot`` for ``seed``: always the same objects for the same seed."""
    return deepcopy(_sample(pilot, seed))


@lru_cache(maxsize=8)
def _sample(pilot: str, seed: int, attempts: int = 1200) -> Scene:
    again = [1] if seed in getattr(part(pilot), "REDRAWN", ()) else []
    rng = np.random.default_rng([zlib.crc32(pilot.encode()), seed, *again])
    # Where scenes come in kinds, this decides the kind: spread evenly, so ten seeds in a row hold every kind.
    share = (0.35 + seed * (math.sqrt(5) - 1) / 2) % 1
    for _ in range(attempts):
        try:
            items = part(pilot).scene(rng, share)
            need(all(in_sight(item) for item in items))
            found = Scene({item.name: item for item in items})
            found.pilot = pilot
            return found
        except Retry:
            continue
    raise RuntimeError(f"{pilot}: no valid scene for seed {seed} in {attempts} draws")


# Layout files ---------------------------------------------------------------------------------------------

PROCESS = "Process"  # key of a layout file with what KATA has to know about this scene; RoboDojo skips it


def episode_params(items: Scene) -> dict:
    """What differs from scene to scene and has to be told to the scoring."""
    return part(items.pilot).params(items)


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
    for kind in ("Rigid", "Geometry", "Articulation"):
        for category, entries in (layout.get(kind) or {}).items():
            for entry in entries:
                asset = f"{kind}/{category}/{entry['category_idx']}"
                if asset in FRAMES:
                    origin = np.array(FRAMES[asset]["origin"]) * rest_scale(asset, list(entry["scale"]))
                    found[entry["label"]] = (FRAMES[asset]["rotation"], origin.tolist())
    return found


def to_layout(items: Scene) -> dict:
    layout: dict = {"Rigid": {}, "Geometry": {}}
    for item in items.values():
        kind, category, index = item.asset.split("/")
        if kind == "Rigid" and not item.mass:
            raise ValueError(f"{item.name} has no mass")
        # A fixture does not move, whatever it weighs.
        physics = {"type": kind.lower(), "mass": item.mass or 0.5, **item.physics}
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
    if more := getattr(part(items.pilot), "more_of_the_layout", None):
        layout |= more(items)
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
    surroundings = {key: value for key, value in STAGE.items() if key not in layout}  # a task may have its own
    return layout | surroundings | {PROCESS: episode_params(items)}


def as_text(layout: dict) -> str:
    """A layout file with a value per line, as the simulator's own ones, but with everything that is there for KATA on one."""
    scene = json.dumps({key: value for key, value in layout.items() if key != PROCESS}, indent=1)
    return f'{scene[:-2]},\n "{PROCESS}": {json.dumps(layout[PROCESS])}\n}}\n'


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pilots", nargs="*", default=PILOTS)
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
