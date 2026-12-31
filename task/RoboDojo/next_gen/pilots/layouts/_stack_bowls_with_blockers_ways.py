"""What it costs to bring the three bowls together, by grasps, by the way of the hands or by the weight that is carried, for every
place of the stack and either base. The scoring gets two numbers of it, see ``shares``.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np

from task.RoboDojo.next_gen.pilots.layouts import Item

BIG, MEDIUM, SMALL = "bowl_big", "bowl_medium", "bowl_small"
GRID = np.array([(x, y) for x in np.arange(-0.60, 0.601, 0.03) for y in np.arange(-0.36, 0.241, 0.03)])
FEET = np.array([[-0.30, -0.45], [0.30, -0.45]])  # of the arms
REACH = 0.72  # of a hand tilted by 60 degrees; 76 cm is all that one tilted by 70 degrees has
NUDGE = 0.05  # closer than this to its place, the big bowl has not been moved
RADIUS = {BIG: 0.09, MEDIUM: 0.07, SMALL: 0.055}


@lru_cache(maxsize=1)
def _between() -> np.ndarray:
    return np.linalg.norm(GRID[:, None] - GRID[None], axis=2)


@lru_cache(maxsize=1)
def _within() -> np.ndarray:
    return np.linalg.norm(GRID[:, None] - FEET, axis=2) <= REACH


def _ways_from(start: np.ndarray, far: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Shortest way along the table and fewest grasps for a bowl from each row of ``start`` to every point of the grid: with
    one arm where one reaches both ends, else from one hand to the other at the best point that both reach."""
    here, ok = np.linalg.norm(start[:, None] - FEET, axis=2) <= REACH, _within()
    both = np.nonzero(ok.all(axis=1))[0]
    relay = np.array([(row[both, None] + _between()[both]).min(axis=0) for row in far])
    one = (here[:, None, :] & ok[None]).any(axis=2)
    way = np.where(one, far, relay)
    way[:, ~ok.any(axis=1)] = np.inf
    way[~here.any(axis=1)] = np.inf
    return way, np.where(one, 1.0, 2.0)


def _leg(a, b, way_a, way_b) -> tuple[float, float]:
    """From one bowl to another one: metres and grasps."""
    if ((np.linalg.norm(FEET - a, axis=1) <= REACH) & (np.linalg.norm(FEET - b, axis=1) <= REACH)).any():
        return float(np.linalg.norm(a - b)), 1.0
    return float((way_a + way_b).min()), 2.0


def cost_of_stack(
    scene: dict[str, Item],
    weight: dict[str, float],
    per_grasp: float = 0.0,
    hand: bool = False,
    base: str = BIG,
    away: float = NUDGE,
    for_both: bool = False,
) -> tuple[float, float]:
    """The least cost of all plans that end with both other bowls in or on ``base``: if that one stays, and if it ends at
    least ``away`` metres off, with ``for_both`` where both arms reach it. ``weight`` per metre of each bowl, ``per_grasp``
    for each grasp. ``hand``: two bowls in each other count as one, as they do for the way of the hand. The other two may
    meet first, anywhere, and go on together. Nothing is in the way of anything, so the true cost of a plan can be higher."""
    names = (base, *(name for name in (BIG, MEDIUM, SMALL) if name != base))
    start = np.array([scene[name].pos[:2] for name in names])
    far = np.linalg.norm(start[:, None] - GRID[None], axis=2)
    way, legs = _ways_from(start, far)
    grid, grid_legs = _ways_from(GRID, _between())
    big, one, two = (weight[name] for name in names)
    pair = max(one, two) if hand else one + two

    def cost(each, metres, grasps):
        known = np.isfinite(metres)
        return np.where(known, each * np.where(known, metres, 0) + per_grasp * grasps, np.inf)

    def there(x_way, x_legs) -> np.ndarray:
        """Both others to x, by way of a point of the grid where they meet."""
        meet = cost(one, way[1], legs[1]) + cost(two, way[2], legs[2])
        return (meet[:, None] + cost(pair, x_way, x_legs)).min(axis=0)

    # x = the place of the base.
    at = [np.linalg.norm(start[0] - s) for s in start]
    same = [
        ((np.linalg.norm(FEET - start[0], axis=1) <= REACH) & (np.linalg.norm(FEET - s, axis=1) <= REACH)).any()
        for s in start
    ]
    direct = [at[i] if same[i] else (way[i] + way[0]).min() for i in (1, 2)]
    steps = [1.0 if same[i] else 2.0 for i in (1, 2)]
    apart = cost(one, direct[0], steps[0]) + cost(two, direct[1], steps[1])
    on_one = min(  # one goes into the other where that stands, and both go on
        cost(pair, direct[0], steps[0]) + cost(two, *_leg(start[2], start[1], way[2], way[1])),
        cost(pair, direct[1], steps[1]) + cost(one, *_leg(start[1], start[2], way[1], way[2])),
    )
    stays = min(float(there(way[0][:, None], legs[0][:, None])[0]), float(apart), float(on_one))
    # x = any point of the grid where the base has room.
    room = (far[0] >= away) & (far[1] >= RADIUS[base] + RADIUS[names[1]]) & (far[2] >= RADIUS[base] + RADIUS[names[2]])
    room &= _within().all(axis=1) | (not for_both)
    apart = cost(one, way[1], legs[1]) + cost(two, way[2], legs[2])
    on_one = cost(two, *_leg(start[2], start[1], way[2], way[1])) + cost(pair, way[1], legs[1])
    on_two = cost(one, *_leg(start[1], start[2], way[1], way[2])) + cost(pair, way[2], legs[2])
    others = np.minimum.reduce([there(grid, grid_legs), apart, on_one, on_two])
    return stays, float(np.where(room, others + cost(big, way[0], legs[0]), np.inf).min())


MOVED = 0.10  # from this far on the big bowl counts as moved in full


@lru_cache(maxsize=4096)
def _shares(at: tuple, weights: tuple) -> tuple[float, float]:
    scene = {name: Item(name, "", (1.0, 1.0, 1.0), (*place, 0.0)) for name, place in at}
    weight = dict(weights)
    stays, _ = cost_of_stack(scene, weight)
    _, moved = cost_of_stack(scene, weight, away=MOVED, for_both=True)
    other = min(min(cost_of_stack(scene, weight, base=base)) for base in (MEDIUM, SMALL))
    return round(stays / moved, 3), round(stays / other, 3)


def shares(items: dict[str, Item], weight: dict[str, float]) -> tuple[float, float]:
    """Weight times way of the best plan, as a share of that of the best plan that sets the big bowl down at least 10 cm away
    where both arms reach it, and as a share of that of the best plan that ends with the big bowl on another one."""
    at = tuple((name, tuple(round(float(v), 4) for v in items[name].pos[:2])) for name in (BIG, MEDIUM, SMALL))
    return _shares(at, tuple(sorted(weight.items())))
