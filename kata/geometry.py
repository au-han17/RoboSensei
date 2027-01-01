"""Vectorised geometry and small combinatorial helpers used by signals and oracles.

Conventions: positions are ``[T, 3]`` arrays in the table frame (origin on the table top,
x to the robot's right, y away from the robot, z up); quaternions are ``[T, 4]`` in
``(w, x, y, z)`` order, matching ``LayoutManager.get_instance_pose``.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Sequence
from itertools import combinations, product
import math

import numpy as np

EPS = 1e-9
_AXES = {"x": (1.0, 0.0, 0.0), "y": (0.0, 1.0, 0.0), "z": (0.0, 0.0, 1.0)}


def cross(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """``np.cross`` for vectors along the last axis of two equal shapes: the same numbers, several times as fast."""
    a0, a1, a2 = a.tolist() if a.ndim == 1 else (a[..., 0], a[..., 1], a[..., 2])
    b0, b1, b2 = b.tolist() if b.ndim == 1 else (b[..., 0], b[..., 1], b[..., 2])
    parts = (a1 * b2 - a2 * b1, a2 * b0 - a0 * b2, a0 * b1 - a1 * b0)
    return np.array(parts) if a.ndim == 1 else np.stack(parts, axis=-1)


def quat_rotate(quat: np.ndarray, vec: Sequence[float]) -> np.ndarray:
    """Rotate ``vec`` by unit quaternions ``quat`` (``[..., 4]``, wxyz)."""
    q = np.asarray(quat, dtype=float)
    v = np.broadcast_to(np.asarray(vec, dtype=float), q.shape[:-1] + (3,))
    w = q[..., 0:1]
    u = q[..., 1:4]
    uv = cross(u, v)
    uuv = cross(u, uv)
    return v + 2.0 * (w * uv + uuv)


def quat_unrotate(quat: np.ndarray, vec: Sequence[float]) -> np.ndarray:
    """Express ``vec`` in the frame of unit quaternions ``quat`` (the inverse of :func:`quat_rotate`)."""
    return quat_rotate(np.asarray(quat, dtype=float) * np.array([1.0, -1.0, -1.0, -1.0]), vec)


def quat_multiply(a: Sequence[float], b: Sequence[float]) -> np.ndarray:
    """The rotation ``b`` followed by the rotation ``a``, both ``w, x, y, z``."""
    aw, ax, ay, az = (float(v) for v in a)
    bw, bx, by, bz = (float(v) for v in b)
    return np.array(
        [
            aw * bw - ax * bx - ay * by - az * bz,
            aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
        ]
    )


def quat_yaw(quat: np.ndarray) -> np.ndarray:
    """Heading (rotation about world z) of unit quaternions, in radians."""
    q = np.asarray(quat, dtype=float)
    w, x, y, z = q[..., 0], q[..., 1], q[..., 2], q[..., 3]
    return np.arctan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z))


def yaw_to_quat(yaw: np.ndarray | float) -> np.ndarray:
    """Quaternion (wxyz) for a pure rotation about world z."""
    half = 0.5 * np.asarray(yaw, dtype=float)
    zeros = np.zeros_like(half)
    return np.stack([np.cos(half), zeros, zeros, np.sin(half)], axis=-1)


def wrap_angle(angle: np.ndarray | float, period: float = 2.0 * np.pi) -> np.ndarray:
    """Wrap ``angle`` into ``[-period / 2, period / 2)``."""
    return (np.asarray(angle, dtype=float) + 0.5 * period) % period - 0.5 * period


def axis_tilt(quat: np.ndarray, axis: str = "z") -> np.ndarray:
    """Angle between a body axis and world +z (0 = that axis points straight up)."""
    world = quat_rotate(quat, _AXES[axis])
    return np.arccos(np.clip(world[..., 2], -1.0, 1.0))


_HALF = float(np.sqrt(0.5))
# For each side of a cube that can point up (+x, +y, +z, -x, -y, -z): the turn that makes that side the top.
_TOPS = np.array(
    [
        [_HALF, 0.0, _HALF, 0.0],
        [_HALF, -_HALF, 0.0, 0.0],
        [1.0, 0.0, 0.0, 0.0],
        [_HALF, 0.0, -_HALF, 0.0],
        [_HALF, _HALF, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
    ]
)


def stand_cube(pos: np.ndarray, quat: np.ndarray, edge: float) -> tuple[np.ndarray, np.ndarray]:
    """Pose of a cube as if the side that points up were its top; ``pos`` is the middle of the side opposite the top.

    A cube looks the same on every side, but its origin and its heading belong to one of them.
    """
    pos, quat = np.asarray(pos, dtype=float), np.asarray(quat, dtype=float)
    ups = np.stack([quat_rotate(quat, _AXES[axis])[..., 2] for axis in "xyz"], axis=-1)
    side = np.argmax(np.abs(ups), axis=-1)
    side = side + 3 * (np.take_along_axis(ups, side[..., None], axis=-1)[..., 0] < 0)
    turn = _TOPS[side]
    w, u = quat[..., :1], quat[..., 1:]
    a, v = turn[..., :1], turn[..., 1:]
    stood = np.concatenate([w * a - np.sum(u * v, axis=-1, keepdims=True), w * v + a * u + np.cross(u, v)], axis=-1)
    half = (0.0, 0.0, edge / 2)
    return pos + quat_rotate(quat, half) - quat_rotate(stood, half), stood


def cumulative_path(pos: np.ndarray) -> np.ndarray:
    """Cumulative path length of a ``[T, d]`` track (first element is 0)."""
    pos = np.asarray(pos, dtype=float)
    if len(pos) < 2:
        return np.zeros(len(pos))
    step = np.linalg.norm(np.diff(pos, axis=0), axis=1)
    return np.concatenate(([0.0], np.cumsum(step)))


def _principal_frame(points: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return (unit principal direction ``[T, 2]``, centred points ``[T, n, 2]``)."""
    centred = points - points.mean(axis=1, keepdims=True)
    sxx = (centred[..., 0] ** 2).sum(axis=1)
    syy = (centred[..., 1] ** 2).sum(axis=1)
    sxy = (centred[..., 0] * centred[..., 1]).sum(axis=1)
    theta = 0.5 * np.arctan2(2.0 * sxy, sxx - syy)
    return np.stack([np.cos(theta), np.sin(theta)], axis=1), centred


def line_residual(points: np.ndarray) -> np.ndarray:
    """Largest perpendicular distance of ``[T, n, 2]`` points to their best-fit line."""
    points = np.asarray(points, dtype=float)
    if points.shape[1] < 3:
        return np.zeros(points.shape[0])
    direction, centred = _principal_frame(points)
    normal = np.stack([-direction[:, 1], direction[:, 0]], axis=1)
    return np.abs((centred * normal[:, None, :]).sum(axis=2)).max(axis=1)


def anchor_offset(points: np.ndarray) -> np.ndarray:
    """Distance of the remaining points to the line through the two farthest-apart points.

    Two points always define a line, so the staging quality of a row of ``n`` objects is how
    far the other ``n - 2`` are from the line its two end points define.  For three points this
    is the triangle's shortest altitude.
    """
    points = np.asarray(points, dtype=float)
    steps, count, _ = points.shape
    if count < 3:
        return np.zeros(steps)
    diff = points[:, :, None, :] - points[:, None, :, :]
    dist2 = (diff**2).sum(axis=3)
    first, second = np.divmod(dist2.reshape(steps, -1).argmax(axis=1), count)
    rows = np.arange(steps)
    start = points[rows, first]
    chord = points[rows, second] - start
    length = np.linalg.norm(chord, axis=1)
    rel = points - start[:, None, :]
    cross = chord[:, None, 0] * rel[..., 1] - chord[:, None, 1] * rel[..., 0]
    out = np.abs(cross).max(axis=1) / np.maximum(length, EPS)
    out[length < EPS] = 0.0
    return out


def row_error(points: np.ndarray, yaw: np.ndarray, edges: Sequence[float]) -> np.ndarray:
    """How far a row of upright cubes is from straight: the gap that a ruler laid along it leaves at most, ``[T]``.

    ``points`` are the middles ``[T, n, 2]``, ``yaw`` the headings ``[T, n]``, ``edges`` the lengths of the sides. The
    ruler may lie against the faces on one side, against those on the other, or through the middles, whichever fits
    best: cubes of different sizes are in a row when they are flush and also when they are centred. Quarter turns are
    the same. A cube that is turned against the row counts with its corner.
    """
    points, half = np.asarray(points, dtype=float), np.asarray(edges, dtype=float) / 2.0
    direction, centred = _principal_frame(points)
    along = np.arctan2(direction[:, 1], direction[:, 0])
    turned = wrap_angle(np.asarray(yaw, dtype=float) - along[:, None], np.pi / 2.0)
    off = np.radians(np.arange(-15.0, 15.01, 0.25))  # headings of the ruler that are tried, against that line
    angle = along[:, None] + off
    middle = -np.sin(angle)[:, :, None] * centred[:, None, :, 0] + np.cos(angle)[:, :, None] * centred[:, None, :, 1]
    lean = turned[:, None, :] - off[None, :, None]
    corner, face = np.abs(half * np.sin(lean)), half * np.cos(lean)
    widths = [
        (middle + side * face + corner).max(axis=2) - (middle + side * face - corner).min(axis=2)
        for side in (-1.0, 0.0, 1.0)
    ]
    return np.min(widths, axis=(0, 2))


def beyond_line(point: np.ndarray, start: np.ndarray, end: np.ndarray) -> np.ndarray:
    """Distance of ``[T, 2]`` points from the line ``start`` to ``end``, positive on its left."""
    chord, away = end - start, point - start
    length = np.linalg.norm(chord, axis=1)
    return (chord[:, 0] * away[:, 1] - chord[:, 1] * away[:, 0]) / np.maximum(length, EPS)


def spread(points: np.ndarray) -> np.ndarray:
    """Largest pairwise distance among ``[T, n, d]`` points."""
    points = np.asarray(points, dtype=float)
    if points.shape[1] < 2:
        return np.zeros(points.shape[0])
    diff = points[:, :, None, :] - points[:, None, :, :]
    return np.sqrt((diff**2).sum(axis=3).reshape(points.shape[0], -1).max(axis=1))


def rms_radius(points: np.ndarray) -> np.ndarray:
    """Root-mean-square distance of ``[T, n, d]`` points to their centroid."""
    points = np.asarray(points, dtype=float)
    centred = points - points.mean(axis=1, keepdims=True)
    return np.sqrt((centred**2).sum(axis=2).mean(axis=1))


def gap_cv(points: np.ndarray) -> np.ndarray:
    """Coefficient of variation of consecutive gaps along the row's principal axis."""
    points = np.asarray(points, dtype=float)
    if points.shape[1] < 3:
        return np.zeros(points.shape[0])
    direction, centred = _principal_frame(points)
    along = np.sort((centred * direction[:, None, :]).sum(axis=2), axis=1)
    gaps = np.diff(along, axis=1)
    return gaps.std(axis=1) / np.maximum(gaps.mean(axis=1), EPS)


def point_rect_distance(local_xy: np.ndarray, half: Sequence[float]) -> np.ndarray:
    """Distance from points (in the rectangle's frame) to an axis-aligned rectangle."""
    local_xy = np.asarray(local_xy, dtype=float)
    dx = np.maximum(np.abs(local_xy[..., 0]) - half[0], 0.0)
    dy = np.maximum(np.abs(local_xy[..., 1]) - half[1], 0.0)
    return np.hypot(dx, dy)


def ellipse_distance(local_xy: np.ndarray, half: Sequence[float]) -> np.ndarray:
    """Distance of ``[T, 2]`` points to the edge of an ellipse with these half axes, negative inside."""
    a, b = float(half[0]), float(half[1])
    # The nearest point of the edge, by the angle at which it lies: a few steps along the evolute, for any ellipse.
    x, y = np.abs(np.asarray(local_xy, dtype=float)).T
    cos = sin = np.full(len(x), math.sqrt(0.5))
    for _ in range(6):
        ex, ey = (a * a - b * b) * cos**3 / a, (b * b - a * a) * sin**3 / b
        reach = np.hypot(a * cos - ex, b * sin - ey)
        qx, qy = x - ex, y - ey
        away = np.maximum(np.hypot(qx, qy), EPS)
        cos, sin = np.clip((qx * reach / away + ex) / a, 0.0, 1.0), np.clip((qy * reach / away + ey) / b, 0.0, 1.0)
        norm = np.maximum(np.hypot(cos, sin), EPS)
        cos, sin = cos / norm, sin / norm
    distance = np.hypot(a * cos - x, b * sin - y)
    return np.where((x / a) ** 2 + (y / b) ** 2 <= 1.0, -distance, distance)


def rect_corners(rects: Sequence[Sequence[float]], pos: np.ndarray, yaw: np.ndarray) -> np.ndarray:
    """Corners ``[T, n, 4, 2]``, counter-clockwise, of rectangles ``[x0, x1, y0, y1]`` that ride on a body."""
    x0, x1, y0, y1 = np.asarray(rects, dtype=float).T
    local = np.stack([np.stack([x0, x1, x1, x0], axis=1), np.stack([y0, y0, y1, y1], axis=1)], axis=2)  # [n, 4, 2]
    cos, sin = np.cos(yaw)[:, None, None], np.sin(yaw)[:, None, None]
    x = cos * local[None, ..., 0] - sin * local[None, ..., 1] + np.asarray(pos)[:, None, None, 0]
    y = sin * local[None, ..., 0] + cos * local[None, ..., 1] + np.asarray(pos)[:, None, None, 1]
    return np.stack([x, y], axis=-1)


def convex_overlap(first: np.ndarray, second: np.ndarray) -> np.ndarray:
    """Area ``[T]`` that two convex polygons ``[T, n, 2]`` and ``[T, m, 2]``, both counter-clockwise, share.

    The corners of the shared polygon are the corners of either that lie in the other, and the crossings of their edges.
    """
    first, second = np.asarray(first, dtype=float), np.asarray(second, dtype=float)
    shift = first.mean(axis=1, keepdims=True)
    first, second = first - shift, second - shift

    def edges(polygon: np.ndarray) -> np.ndarray:
        return np.roll(polygon, -1, axis=1) - polygon

    def cross(a: np.ndarray, b: np.ndarray) -> np.ndarray:
        return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]

    def within(points: np.ndarray, polygon: np.ndarray) -> np.ndarray:
        side = cross(edges(polygon)[:, None], points[:, :, None] - polygon[:, None])
        return np.all(side >= -1e-12, axis=2)

    p, r = first[:, :, None], edges(first)[:, :, None]
    q, s = second[:, None], edges(second)[:, None]
    across = cross(r, s)
    parallel = np.abs(across) < 1e-15
    safe = np.where(parallel, 1.0, across)
    t, u = cross(q - p, s) / safe, cross(q - p, r) / safe
    meets = ~parallel & (t >= 0) & (t <= 1) & (u >= 0) & (u <= 1)
    steps = len(first)
    points = np.concatenate([first, second, (p + t[..., None] * r).reshape(steps, -1, 2)], axis=1)
    valid = np.concatenate([within(first, second), within(second, first), meets.reshape(steps, -1)], axis=1)
    count = np.maximum(valid.sum(axis=1), 1)
    centre = np.where(valid[..., None], points, 0.0).sum(axis=1) / count[:, None]
    points = np.where(valid[..., None], points - centre[:, None], 0.0)
    angle = np.where(valid, np.arctan2(points[..., 1], points[..., 0]), np.inf)
    order = np.argsort(angle, axis=1)
    ring = np.take_along_axis(points, order[..., None], axis=1)
    known = np.take_along_axis(valid, order, axis=1)
    ring = np.where(known[..., None], ring, ring[:, :1])  # the rest repeats the first corner and closes the ring
    area = 0.5 * cross(ring, np.roll(ring, -1, axis=1)).sum(axis=1)
    return np.where(valid.sum(axis=1) >= 3, np.maximum(area, 0.0), 0.0)


def best_shift(block: Sequence[Sequence[float]], outline: Sequence[Sequence[float]]) -> tuple[float, float]:
    """How far (m) a flat shape has to be moved along x over another one to share the most area with it, and that area.

    Both are made of rectangles ``[x0, x1, y0, y1]``, point the same way and are symmetric about the x axis. Of equally
    good places the middle one counts. Searched in steps of 0.1 mm, up to 6 cm either way.
    """
    shift = np.arange(-0.06, 0.06005, 0.0001)
    shared = np.zeros(len(shift))
    for x0, x1, y0, y1 in block:
        for u0, u1, v0, v1 in outline:
            along = np.minimum(x1 + shift, u1) - np.maximum(x0 + shift, u0)
            shared += np.maximum(along, 0.0) * max(min(y1, v1) - max(y0, v0), 0.0)
    good = shift[shared >= shared.max() - 1e-9]
    middle = float(good[np.argmin(np.abs(good - (good[0] + good[-1]) / 2))])
    return round(middle, 4), float(shared.max())


def best_lay(block: Sequence[Sequence[float]], outline: Sequence[Sequence[float]]) -> tuple[float, tuple]:
    """The largest area (m2) that a flat shape can share with another one, and where it lies then, seen from that one:
    x, y (m) and quarter turns.

    Both are made of rectangles ``[x0, x1, y0, y1]`` and need not be symmetric. At each quarter turn the shared area is
    linear in x and in y between the places where edges meet, so trying those is exact. Of equally good places it takes the
    middle, where that is as good. Headings in between are not tried: only a shape that does not fit gains by them.
    """
    way, other = np.asarray(block, dtype=float), np.asarray(outline, dtype=float)

    def shared(xs, ys) -> np.ndarray:
        laps = np.zeros((len(xs), len(ys)))
        for (x0, x1, y0, y1), (u0, u1, v0, v1) in product(way, other):
            along = np.minimum(x1 + xs, u1) - np.maximum(x0 + xs, u0)
            across = np.minimum(y1 + ys, v1) - np.maximum(y0 + ys, v0)
            laps += np.outer(np.maximum(along, 0.0), np.maximum(across, 0.0))
        return laps

    best, place = -1.0, (0.0, 0.0, 0)
    for quarter in range(4):
        edges = ((other[:, part], way[:, part]) for part in (slice(0, 2), slice(2, 4)))
        xs, ys = (np.unique(np.subtract.outer(theirs, own).round(9)) for theirs, own in edges)
        laps = shared(xs, ys)
        if laps.max() > best + 1e-12:
            best = float(laps.max())
            i, j = np.nonzero(laps >= best - 1e-12)
            row = i == i[0]
            for x, y in (
                ((xs[i].min() + xs[i].max()) / 2, (ys[j].min() + ys[j].max()) / 2),
                (xs[i[0]], (ys[j[row]].min() + ys[j[row]].max()) / 2),
                (xs[i[0]], ys[j[0]]),
            ):
                place = (float(x), float(y), quarter)
                if shared(np.array([x]), np.array([y]))[0, 0] >= best - 1e-12:
                    break
        way = np.stack([-way[:, 3], -way[:, 2], way[:, 0], way[:, 1]], axis=1)
    return best, place


def body_axes(quat: np.ndarray) -> np.ndarray:
    """The x, y and z axis of a thing in the world, one row for each: ``[T, 3, 3]``."""
    return np.stack([quat_rotate(quat, _AXES[axis]) for axis in "xyz"], axis=1)


def line_crosses_box(start: np.ndarray, end: np.ndarray, middle: np.ndarray, axes: np.ndarray, half) -> np.ndarray:
    """Whether the straight line between two points crosses a box, seen from above, for every row. ``axes`` are the
    axes of the box as from :func:`body_axes`, ``half`` its half lengths along them."""
    way, between = (end - start)[:, :2], (start + end)[:, :2] / 2 - middle[:, :2]
    edges = axes[:, :, :2] * np.asarray(half, dtype=float)[None, :, None]  # half edges of the box, seen from above
    apart = np.zeros(len(way), dtype=bool)
    for along in (way, *np.moveaxis(edges, 1, 0)):  # they are apart if a gap shows along one of these
        across = np.stack([-along[:, 1], along[:, 0]], axis=1)
        reach = np.abs(np.einsum("tkd,td->tk", edges, across)).sum(axis=1) + np.abs((way * across).sum(axis=1)) / 2
        apart |= np.abs((between * across).sum(axis=1)) > reach + EPS
    return ~apart


def boxes_apart(first: tuple, second: tuple) -> np.ndarray:
    """Distance ``[T]`` between two boxes seen from above, 0 where one covers part of the other. Each box is its middle
    ``[T, 3]``, its axes as from :func:`body_axes`, and its half lengths along them."""
    signs = np.array(list(product((-1.0, 1.0), repeat=3)))
    ends = [(i, j) for i, j in combinations(range(8), 2) if (signs[i] != signs[j]).sum() == 1]
    starts, stops = np.array(ends).T
    edges = [axes[:, :, :2] * np.asarray(half, dtype=float)[None, :, None] for _, axes, half in (first, second)]
    middles = [middle[:, None, :2] for middle, *_ in (first, second)]
    corners = [at + np.einsum("ck,tkd->tcd", signs, edge) for at, edge in zip(middles, edges, strict=True)]
    least = np.full(len(corners[0]), np.inf)
    for points, others in (corners, corners[::-1]):
        way = others[:, stops] - others[:, starts]  # along the edges of the other box
        to = points[:, :, None] - others[:, None, starts]
        share = np.clip((to * way[:, None]).sum(axis=3) / np.maximum((way**2).sum(axis=2), 1e-18)[:, None], 0.0, 1.0)
        away = np.linalg.norm(to - share[..., None] * way[:, None], axis=3)
        least = np.minimum(least, away.min(axis=(1, 2)))
    between, apart = (second[0] - first[0])[:, :2], np.zeros(len(least), dtype=bool)
    for along in (edge[:, k] for edge in edges for k in range(3)):  # they are apart if a gap shows along one of these
        across = np.stack([-along[:, 1], along[:, 0]], axis=1)
        reach = sum(np.abs(np.einsum("tkd,td->tk", edge, across)).sum(axis=1) for edge in edges)
        apart |= np.abs((between * across).sum(axis=1)) > reach + EPS
    return np.where(apart, least, 0.0)


def levenshtein(a: Sequence, b: Sequence) -> int:
    """Edit distance between two symbol sequences."""
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, item_a in enumerate(a, start=1):
        cur = [i]
        for j, item_b in enumerate(b, start=1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (item_a != item_b)))
        prev = cur
    return prev[-1]


def common_prefix(a: Sequence, b: Sequence) -> int:
    """Length of the longest common prefix."""
    count = 0
    for item_a, item_b in zip(a, b, strict=False):
        if item_a != item_b:
            break
        count += 1
    return count


def lis_length(values: Sequence[float], *, strict: bool = False) -> int:
    """Length of the longest non-decreasing (or strictly increasing) subsequence."""
    tails: list[float] = []
    for value in values:
        index = bisect_left(tails, value) if strict else bisect_right(tails, value)
        if index == len(tails):
            tails.append(value)
        else:
            tails[index] = value
    return len(tails)


def kendall_distance(coords: np.ndarray, keys: Sequence[float], *, descending: bool = False) -> np.ndarray:
    """Normalised count of pairs whose spatial order disagrees with their key order.

    ``coords`` is ``[T, n]`` (one coordinate per item); returns ``[T]`` in ``[0, 1]``.
    Pairs with equal keys are ignored.
    """
    coords = np.asarray(coords, dtype=float)
    steps, count = coords.shape
    wrong = np.zeros(steps)
    pairs = 0
    sign = -1.0 if descending else 1.0
    for i in range(count):
        for j in range(i + 1, count):
            want = np.sign(keys[i] - keys[j]) * sign
            if want == 0:
                continue
            pairs += 1
            wrong += np.sign(coords[:, i] - coords[:, j]) != want
    return wrong / pairs if pairs else wrong
