"""Particle water in a mug: which particles are in it, and how high its surface stands to the eye."""

import numpy as np

from task.RoboDojo.next_gen.pilots import layouts

COLUMN = 0.005  # the surface is read in columns of this width
PARTICLE = 0.001  # radius of a particle: from the centre of the highest ones to the surface
FEWEST = 40  # with fewer particles there are only drops


def inside(points: np.ndarray) -> np.ndarray:
    """Which points, in the frame of a mug's cavity, are in the cavity."""
    near = np.hypot(points[:, 0], points[:, 1]) < layouts.MUG_RADIUS + PARTICLE
    return near & (points[:, 2] > -2 * PARTICLE) & (points[:, 2] < layouts.MUG_DEPTH)


def tops(points: np.ndarray, blocks=()) -> np.ndarray:
    """Height of the surface in every column that no block covers.

    ``points`` are the particles inside the mug, with the middle of its floor as origin and z upwards. ``blocks`` are
    (centre, rotation matrix, size) in the same frame. What lies on top of a block or under it does not count. Nothing is
    returned until the water covers half of the floor that is free: before that it is a jet, not a surface.
    """
    points = points[_beside(points, blocks)]
    if len(points) < FEWEST:
        return np.zeros(0)
    wet, column = np.unique(np.round(points[:, :2] / COLUMN).astype(int), axis=0, return_inverse=True)
    if len(wet) < _free_columns(blocks) / 2:
        return np.zeros(0)
    heights = np.zeros(column.max() + 1)
    np.maximum.at(heights, column.reshape(-1), points[:, 2])
    return heights + PARTICLE


def _beside(points: np.ndarray, blocks) -> np.ndarray:
    """Which points are neither in a block nor above or below it."""
    free = np.ones(len(points), dtype=bool)
    for centre, rotation, size in blocks:
        own = np.abs((points - centre) @ rotation)[:, :2]
        free &= (own > np.asarray(size[:2]) / 2 + PARTICLE).any(axis=1)
    return free


def _free_columns(blocks) -> int:
    """Number of columns between the walls of a mug that are free from its floor to its rim."""
    steps = np.arange(-int(layouts.MUG_RADIUS / COLUMN) - 1, int(layouts.MUG_RADIUS / COLUMN) + 2) * COLUMN
    middles = np.stack(np.meshgrid(steps, steps), axis=-1).reshape(-1, 2)
    middles = middles[np.hypot(*middles.T) < layouts.MUG_RADIUS]
    free = np.ones(len(middles), dtype=bool)
    for height in np.arange(0.0, layouts.MUG_DEPTH, COLUMN) if blocks else ():
        free &= _beside(np.column_stack([middles, np.full(len(middles), height)]), blocks)
    return int(free.sum())
