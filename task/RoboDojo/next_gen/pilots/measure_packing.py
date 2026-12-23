"""Find the narrowest way every set of the pack pilot's items can lie in the box, and write ``packing_sets.json``.

    OMNI_KIT_ACCEPT_EULA=YES python -m task.RoboDojo.next_gen.pilots.measure_packing     # needs pxr, not the simulator

Widths of bounding boxes overstate what a set needs: a toothbrush can lie along the handle of a hammer. Here
each item is its real outline, seen from above. Items lie side by side in any order, either way round, either
face up and shifted along the box as far as it allows; each neighbouring pair is pushed together at its own best
shift. Pairs are treated on their own, so the result is a lower bound: a set that is too wide here does not fit.
"""

from __future__ import annotations

from functools import lru_cache
import itertools
import json
from pathlib import Path

import numpy as np

from task.RoboDojo.next_gen.pilots.layouts import BOX_FLOOR, FRAMES, GOODS, TAPE_SCALE, rest_scale
from task.RoboDojo.next_gen.pilots.measure_assets import mesh_points, rotate

OUTPUT = Path(__file__).with_name("packing_sets.json")
CELL = 0.004
SPOILS = [("shoe", "toothbrush", "toothbrush"), ("hammer", "car", "car")]


def outline(asset: str, scale=(1.0, 1.0, 1.0)) -> tuple[np.ndarray, np.ndarray, float]:
    """Lower and upper edge of the item along its length, turned to its narrowest, and its width."""
    points = rotate(np.array(FRAMES[asset]["rotation"]), mesh_points(asset))[:, :2] * rest_scale(asset, scale)[:2]
    points = points - points.mean(axis=0)
    turns = np.radians(np.arange(-20, 21))
    best = min(turns, key=lambda t: np.ptp(-np.sin(t) * points[:, 0] + np.cos(t) * points[:, 1]))
    c, s = np.cos(best), np.sin(best)
    points = np.stack([c * points[:, 0] + s * points[:, 1], -s * points[:, 0] + c * points[:, 1]], axis=1)
    points -= (points.max(axis=0) + points.min(axis=0)) / 2
    length, width = np.ptp(points, axis=0)
    count = int(np.ceil(length / CELL))
    cell = np.clip(((points[:, 0] + length / 2) / CELL).astype(int), 0, count - 1)
    low, high = np.full(count, np.inf), np.full(count, -np.inf)
    np.minimum.at(low, cell, points[:, 1])
    np.maximum.at(high, cell, points[:, 1])
    seen = np.isfinite(low)
    steps = np.arange(count)
    return np.interp(steps, steps[seen], low[seen]), np.interp(steps, steps[seen], high[seen]), float(width)


def main() -> None:
    scales = {"tape": TAPE_SCALE}
    items = {name: outline(asset, scales.get(name, (1.0, 1.0, 1.0))) for name, (asset, _, _) in GOODS.items()}
    ways = {
        name: [(lo, hi), (lo[::-1], hi[::-1]), (-hi, -lo), (-hi[::-1], -lo[::-1])]
        for name, (lo, hi, _) in items.items()
    }

    @lru_cache(None)
    def step(first: str, second: str, room: int) -> float:
        """Smallest distance between the middles of two neighbours."""
        best = np.inf
        for (_, top), (bottom, _) in itertools.product(ways[first], ways[second]):
            a, b = len(top), len(bottom)
            for shift in range(a - room, room - b + 1):
                if max(a, shift + b) - min(0, shift) > room:
                    continue
                start, end = max(0, shift), min(a, shift + b)
                best = min(best, float(np.max(top[start:end] - bottom[start - shift : end - shift])))
        return best

    def width(names: tuple[str, ...], room: int) -> float:
        return min(
            items[order[0]][2] / 2
            + items[order[-1]][2] / 2
            + sum(step(a, b, room) for a, b in itertools.pairwise(order))
            for order in itertools.permutations(names)
        )

    along, across = (int(v / CELL) for v in BOX_FLOOR)
    rows = []
    for count in range(1, len(items) + 1):
        for names in itertools.combinations(items, count):
            value = sum(GOODS[n][2] for n in names)
            lost = sum(GOODS[c][2] for a, b, c in SPOILS if a in names and b in names)
            rows.append(
                {
                    "items": list(names),
                    "price": value,
                    "arrives": value - lost,
                    "side_by_side": round(sum(items[n][2] for n in names), 4),
                    "nested_along": round(width(names, along), 4),  # rows across the box: 17.6 cm of floor
                    "nested_across": round(width(names, across), 4),  # rows along it: 18.0 cm
                }
            )
    rows.sort(key=lambda row: (-row["arrives"], row["side_by_side"]))
    OUTPUT.write_text(
        "[\n" + ",\n".join(" " + json.dumps(row) for row in rows) + "\n]\n",
        encoding="utf-8",
    )
    for row in rows[:28]:
        print(row)


if __name__ == "__main__":
    main()
