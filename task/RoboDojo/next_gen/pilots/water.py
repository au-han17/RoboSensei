"""How high particle water stands in a mug, read the same way by the task and by the measurements."""

import numpy as np

from task.RoboDojo.next_gen.pilots import layouts

COLUMN = 0.005  # the surface is read in columns of this width
PARTICLE = 0.001  # radius of a particle: from the centre of the highest ones to the surface
FEWEST = 40  # with fewer particles there are only drops


def tops(points: np.ndarray, solids=()) -> np.ndarray:
    """Height of the water in every column that no solid covers.

    ``points`` are the particles inside the mug, with the middle of its floor as origin and z upwards. ``solids`` are
    (centre, rotation matrix, size) in the same frame, the size as in ``layouts.STONES``. What lies on top of a solid or
    under it does not count. Nothing is returned until the water covers half of the floor that is free: before that it is
    a jet, not a surface.
    """
    points = points[_beside(points, solids)]
    if len(points) < FEWEST:
        return np.zeros(0)
    wet, column = np.unique(np.round(points[:, :2] / COLUMN).astype(int), axis=0, return_inverse=True)
    if len(wet) < _free_columns(solids) / 2:
        return np.zeros(0)
    heights = np.zeros(column.max() + 1)
    np.maximum.at(heights, column.reshape(-1), points[:, 2])
    return heights + PARTICLE


def _beside(points: np.ndarray, solids) -> np.ndarray:
    """Which points are neither in a solid nor above or below it."""
    free = np.ones(len(points), dtype=bool)
    for centre, rotation, size in solids:
        own = np.abs((points - centre) @ rotation)[:, :2]
        if len(size) == 2:
            free &= np.hypot(*own.T) > size[0] / 2 + PARTICLE
        else:
            free &= (own > np.asarray(size[:2]) / 2 + PARTICLE).any(axis=1)
    return free


def _free_columns(solids) -> int:
    """Number of columns between the walls of a mug that are free from its floor to its rim."""
    steps = np.arange(-int(layouts.MUG_RADIUS / COLUMN) - 1, int(layouts.MUG_RADIUS / COLUMN) + 2) * COLUMN
    middles = np.stack(np.meshgrid(steps, steps), axis=-1).reshape(-1, 2)
    middles = middles[np.hypot(*middles.T) < layouts.MUG_RADIUS]
    free = np.ones(len(middles), dtype=bool)
    for height in np.arange(0.0, layouts.MUG_DEPTH, COLUMN) if solids else ():
        free &= _beside(np.column_stack([middles, np.full(len(middles), height)]), solids)
    return int(free.sum())


def inside(points: np.ndarray) -> np.ndarray:
    """Which points, in the frame of a mug's cavity, are in the cavity."""
    near = np.hypot(points[:, 0], points[:, 1]) < layouts.MUG_RADIUS + PARTICLE
    return near & (points[:, 2] > -2 * PARTICLE) & (points[:, 2] < layouts.MUG_DEPTH)
