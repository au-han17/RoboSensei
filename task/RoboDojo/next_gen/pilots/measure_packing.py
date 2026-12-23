"""Find the narrowest way every set of the pack pilot's items can lie in the box, and write ``packing_sets.json``.

    OMNI_KIT_ACCEPT_EULA=YES python -m task.RoboDojo.next_gen.pilots.measure_packing     # needs pxr, not the simulator

Widths of bounding boxes overstate what a set needs: a toothbrush can lie along the handle of a hammer. Here
each item is its real outline, seen from above. Items lie side by side in any order, either way round, either
face up, turned by up to 15 degrees (what counts as parallel) and shifted along the box as far as it allows; each
neighbouring pair is pushed together at its own best shift. How far a whole row reaches along the box is not
checked, so the result is a lower bound: a set that is too wide here does not fit.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
import itertools
import json
import math
from pathlib import Path

import numpy as np

from task.RoboDojo.next_gen.pilots.layouts import BOX_FLOOR, FRAMES, GOODS, SCALES, rest_scale
from task.RoboDojo.next_gen.pilots.measure_assets import mesh_points, rotate

OUTPUT = Path(__file__).with_name("packing_sets.json")
CELL = 0.002
TURNS = range(-15, 16, 3)  # degrees


def outline(asset: str, scale=(1.0, 1.0, 1.0)) -> np.ndarray:
    """The item seen from above, turned so that it is as narrow as it gets."""
    points = rotate(np.array(FRAMES[asset]["rotation"]), mesh_points(asset))[:, :2] * rest_scale(asset, scale)[:2]
    turns = np.radians(np.arange(-20, 21))
    return turned(points, min(turns, key=lambda t: np.ptp(turned(points, t)[:, 1])))


def turned(points: np.ndarray, angle: float) -> np.ndarray:
    c, s = math.cos(angle), math.sin(angle)
    points = points @ np.array([[c, -s], [s, c]])
    return points - (points.max(axis=0) + points.min(axis=0)) / 2


def edges(points: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Lower and upper edge of the outline along its length."""
    length = np.ptp(points[:, 0])
    count = int(np.ceil(length / CELL))
    cell = np.clip(((points[:, 0] + length / 2) / CELL).astype(int), 0, count - 1)
    low, high = np.full(count, np.inf), np.full(count, -np.inf)
    np.minimum.at(low, cell, points[:, 1])
    np.maximum.at(high, cell, points[:, 1])
    seen = np.isfinite(low)
    steps = np.arange(count)
    return np.interp(steps, steps[seen], low[seen]), np.interp(steps, steps[seen], high[seen])


def ways(points: np.ndarray) -> list[tuple[np.ndarray, np.ndarray]]:
    """The edges of an item for each of its two faces, both directions and all turns."""
    return [
        edges(turned(points * (1, face), math.radians(half + turn)))
        for face in (1, -1)
        for half in (0, 180)
        for turn in TURNS
    ]


def step(top: np.ndarray, bottom: np.ndarray, room: int) -> float:
    """Smallest distance between the middles of two neighbours in ``room`` cells of length."""
    a, b, best = len(top), len(bottom), np.inf
    for shift in range(a - room, room - b + 1):
        start, end = max(0, shift), min(a, shift + b)
        if max(a, shift + b) - min(0, shift) <= room and end > start:
            best = min(best, float(np.max(top[start:end] - bottom[start - shift : end - shift])))
    return best


def steps(job) -> np.ndarray:
    """``step`` for every way of the first item and every way of the second."""
    first, second, room = job
    return np.array([[step(top, bottom, room) for bottom, _ in second] for _, top in first])


def main() -> None:
    items = {name: outline(asset, SCALES.get(name, (1.0, 1.0, 1.0))) for name, (asset, _) in GOODS.items()}
    lying = {name: ways(points) for name, points in items.items()}
    above = {name: np.array([high.max() for _, high in lying[name]]) for name in items}
    below = {name: np.array([-low.min() for low, _ in lying[name]]) for name in items}
    wide = {name: float(np.ptp(points[:, 1])) for name, points in items.items()}
    along, across = (int(v / CELL) for v in BOX_FLOOR)
    pairs = [(a, b, room) for room in (along, across) for a, b in itertools.permutations(items, 2)]
    with ProcessPoolExecutor() as pool:
        found = pool.map(steps, [(lying[a], lying[b], room) for a, b, room in pairs], chunksize=1)
        between = dict(zip(pairs, found, strict=True))

    def width(names: tuple[str, ...], room: int) -> float:
        best = np.inf
        for order in itertools.permutations(names):
            reach = below[order[0]]  # per way of the last item so far: from the wall to its middle
            for a, b in itertools.pairwise(order):
                reach = (reach[:, None] + between[a, b, room]).min(axis=0)
            best = min(best, float((reach + above[order[-1]]).min()))
        return best

    rows = []
    for count in range(1, len(items) + 1):
        for names in itertools.combinations(items, count):
            rows.append(
                {
                    "items": list(names),
                    "side_by_side": round(sum(wide[n] for n in names), 4),
                    "nested_along": round(min(width(names, along), 1.0), 4),  # rows along the box
                    "nested_across": round(min(width(names, across), 1.0), 4),  # rows across it
                }
            )
    rows.sort(key=lambda row: row["side_by_side"])
    OUTPUT.write_text(
        "[\n" + ",\n".join(" " + json.dumps(row) for row in rows) + "\n]\n",
        encoding="utf-8",
    )
    for row in rows:
        print(row)


if __name__ == "__main__":
    main()
