"""How high particle water stands in a mug, read the same way by the task and by the measurements."""

import numpy as np

from task.RoboDojo.next_gen.pilots import layouts

COLUMN = 0.005  # the surface is read in columns of this width
PARTICLE = 0.001  # radius of a particle: from the centre of the highest ones to the surface
FEWEST = 40  # with fewer particles there are only drops


def tops(points: np.ndarray, solids=()) -> np.ndarray:
    """Height of the water in every column that no solid covers.

    ``points`` are the particles inside the mug, with the middle of its floor as origin and z upwards. ``solids`` are
    (centre, rotation matrix, size) in the same frame. What lies on top of a solid or under it does not count.
    """
    free = np.ones(len(points), dtype=bool)
    for centre, rotation, size in solids:
        own = np.abs((points - centre) @ rotation)
        free &= (own[:, :2] > np.asarray(size[:2]) / 2 + PARTICLE).any(axis=1)
    points = points[free]
    if len(points) < FEWEST:
        return np.zeros(0)
    _, column = np.unique(np.round(points[:, :2] / COLUMN).astype(int), axis=0, return_inverse=True)
    heights = np.zeros(column.max() + 1)
    np.maximum.at(heights, column.reshape(-1), points[:, 2])
    return heights + PARTICLE


def inside(points: np.ndarray) -> np.ndarray:
    """Which points, in the frame of a mug's cavity, are in the cavity."""
    near = np.hypot(points[:, 0], points[:, 1]) < layouts.MUG_RADIUS + PARTICLE
    return near & (points[:, 2] > -2 * PARTICLE) & (points[:, 2] < layouts.MUG_DEPTH)
