"""The start scene of a pilot for any seed, and the layout file Isaac Sim loads it from.

    python -m task.RoboDojo.next_gen.pilots.layouts align_blocks_tri_plane --seeds 0-9

``scenes.py`` holds the drafts shown in the deck. This module replaces it pilot by pilot: positions are drawn
from the ranges in ``docs/pilots/<pilot>/design.md`` and rejected until every clearance holds, so whatever is
claimed about a scene can be checked over all seeds instead of on one drawing (``claims.py``).

Lengths are metres in the table frame: x to the right, y away from the robot, z up from the table top.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
from dataclasses import dataclass, field
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
OUTPUT = ROOT / "task/RoboDojo/layouts/arx_x5"
TABLE_TOP = 0.765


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
    origin: float | None = None  # height of the asset's origin above its underside; half the height if unset
    on: str = "table"
    visual: dict = field(default_factory=dict)

    @property
    def rotation(self) -> np.ndarray:
        c, s = math.cos(math.radians(self.yaw)), math.sin(math.radians(self.yaw))
        return np.array([[c, -s], [s, c]])

    @property
    def corners(self) -> np.ndarray:
        half = np.array(self.size[:2]) / 2
        return np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * half @ self.rotation.T + np.array(self.pos[:2])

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


def inset(item: Item, surface: Item) -> float:
    """How far the footprint of ``item`` stays inside the edges of ``surface`` (negative if it sticks out)."""
    local = (item.corners - np.array(surface.pos[:2])) @ surface.rotation
    return float((np.array(surface.size[:2]) / 2 - np.abs(local)).min())


def turn(first: float, second: float = 0.0) -> float:
    """Angle in degrees between the sides of two rectangles, 0 to 45."""
    angle = abs(first - second) % 90.0
    return min(angle, 90.0 - angle)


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
SMALL_STAND_SIZE = (0.120, 0.080, 0.078)
BIG = {"asset": "Rigid/block/7", "size": (0.04, 0.04, 0.04), "mass": 0.30}
SMALL = {"asset": "Rigid/block/20", "size": (0.03, 0.03, 0.03), "mass": 0.15}
STAND_GAP = 0.10


def align(rng: np.random.Generator) -> list[Item]:
    def stands() -> tuple[Item, Item]:
        large = Item(
            "large_stand",
            STAND_ASSET,
            STAND_SIZE,
            (0.12 + rng.uniform(-0.02, 0.02), rng.uniform(-0.015, 0.015), 0.0),
            either_way(rng, 8, 18),
        )
        small = Item(
            "small_stand",
            STAND_ASSET,
            SMALL_STAND_SIZE,
            (-0.21 + rng.uniform(-0.02, 0.02), -0.02 + rng.uniform(-0.02, 0.02), 0.0),
            either_way(rng, 10, 25),
            scale=(SMALL_STAND_SIZE[0] / STAND_SIZE[0], SMALL_STAND_SIZE[1] / STAND_SIZE[1], 1.0),
        )
        need(turn(large.yaw, small.yaw) >= 8 and gap(large.corners, small.corners) >= STAND_GAP)
        return large, small

    large, small = draw(stands)

    def set_square() -> Item:
        spot = (rng.uniform(-0.01, 0.01), -0.235 + rng.uniform(-0.01, 0.01), 0.0)
        ruler = Item(
            "ruler", "Rigid/triangular_prism/0", (0.55, 0.027, 0.020), spot, float(rng.uniform(-6, 6)), mass=0.06
        )
        need(min(gap(ruler.corners, other.corners) for other in (large, small)) >= 0.025)
        return ruler

    ruler = draw(set_square)

    def on(surface: Item, name: str, kind: dict, margin: float) -> Item:
        """A block anywhere on a stand, turned against its edges. Its heading decides how much room is left."""
        yaw = surface.yaw + either_way(rng, 12, 45)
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

    def pair() -> tuple[Item, Item]:
        big0, small0 = on(small, "big0", BIG, 0.008), on(small, "small0", SMALL, 0.008)
        need(turn(big0.yaw, small0.yaw) >= 10)
        # Two squares closer than their inner circles plus the gap cannot be far enough apart.
        need(math.dist(big0.pos, small0.pos) >= 0.02 + 0.015 + 0.015)
        need(gap(big0.corners, small0.corners) >= 0.015)
        return big0, small0

    def on_table() -> Item:
        spot = (rng.uniform(-0.16, 0.05), rng.uniform(-0.19, -0.12), 0.0)
        block = Item("small1", pos=spot, yaw=float(rng.uniform(0, 90)), **SMALL)
        need(min(turn(block.yaw, other.yaw) for other in (large, small, ruler)) >= 12)
        need(min(gap(block.corners, other.corners) for other in (large, small, ruler)) >= 0.025)
        return block

    big0, small0 = draw(pair, 4000)
    return [large, small, big0, small0, draw(lambda: on(large, "big1", BIG, 0.015)), draw(on_table), ruler]


PILOTS: dict[str, Callable[[np.random.Generator], list[Item]]] = {"align_blocks_tri_plane": align}


def sample(pilot: str, seed: int, *, attempts: int = 200) -> dict[str, Item]:
    """The start scene of ``pilot`` for ``seed``: always the same objects for the same seed."""
    rng = np.random.default_rng([sorted(PILOTS).index(pilot), seed])
    for _ in range(attempts):
        try:
            return {item.name: item for item in PILOTS[pilot](rng)}
        except Retry:
            continue
    raise RuntimeError(f"{pilot}: no valid scene for seed {seed} in {attempts} draws")


# Layout files ---------------------------------------------------------------------------------------------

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


def to_layout(items: dict[str, Item]) -> dict:
    layout: dict = {"Rigid": {}, "Geometry": {}}
    for item in items.values():
        kind, category, index = item.asset.split("/")
        origin = item.size[2] / 2 if item.origin is None else item.origin
        half = math.radians(item.yaw) / 2
        physics = {"type": kind.lower()} | ({"mass": item.mass} if item.mass else {"mass": 0.5})
        position = (item.pos[0], item.pos[1], TABLE_TOP + item.pos[2] + origin)
        entry = record(
            category,
            int(index),
            item.name,
            position,
            (math.cos(half), 0, 0, math.sin(half)),
            item.scale,
            physics,
            item.visual,
        )
        layout.setdefault(kind, {}).setdefault(category, []).append(entry)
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
    return layout | STAGE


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
