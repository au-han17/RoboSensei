"""How the goods of the pack pilot lie together in the box, from the measured shape of each one, and which loads fit.

    python -m task.RoboDojo.next_gen.pilots.packing --again          # search for all loads, needs numba, pxr and Assets/
    python -m task.RoboDojo.next_gen.pilots.packing                  # only for those that packing.json does not hold yet
    python -m task.RoboDojo.next_gen.pilots.packing --picture docs/pilots/pack_objects_into_box_knapsack/what_fits.png

Everything here is in the frame of the box's floor: x runs from flap to flap, y across, and the origin is the middle of the
floor. In a row, a thing lies at (x, y) with its long side along x, turned by 0 or 180 degrees.

The search lays the things of a load flat on the floor of a box, anywhere and at any angle. They are cut at several heights,
and at none of them may two outlines overlap or stick out of the box: the shoe leans over the handle of the hammer. A thing
starts anywhere and is pushed out of the others until nothing overlaps; then one wall moves in, 1 mm at a time, for as long as that
still works. The narrowest box that some of many thousand starts end in is what a load needs. ``packing.json`` holds it.
"""

from __future__ import annotations

import argparse
from functools import cache, lru_cache
from itertools import product
import json
import math
from multiprocessing import Pool
from pathlib import Path
import time

import numpy as np

from task.RoboDojo.next_gen.pilots import layouts, touch

LONG, ACROSS = layouts.BOX_FLOOR
TOUCH = 0.001  # two things meet where their heights overlap by more than this
FOUND = Path(__file__).with_name("packing.json")


@cache
def slabs(name: str, turned: int = 0) -> np.ndarray:
    """A thing as upright boxes, one for each slice along its length: from and to in x, y and z, around its middle."""
    item = layouts.good(name)
    length, width, height = item.size
    if item.asset not in touch.shapes()["long"]:
        return np.array([[-length / 2, length / 2, -width / 2, width / 2, 0.0, height]])
    rows = touch.shapes()["long"][item.asset]
    size = np.array([rows[-1, 1] - rows[0, 0], rows[:, 3].max() - rows[:, 2].min(), rows[:, 5].max()])
    rows = rows * np.repeat(np.array(item.size) / size, 2)
    return rows if turned == 0 else np.column_stack([-rows[:, [1, 0]], -rows[:, [3, 2]], rows[:, 4:]])


def room_along(name: str) -> float:
    """How far from the middle of the floor a thing may lie along the box."""
    return (LONG - layouts.good(name).size[0]) / 2


def against(name: str, x: float, turned: int, towards: int, lying=()) -> float:
    """Where across the box a thing comes to rest that is pushed ``towards`` one side, 1 or -1, until it meets the wall or
    one of the things ``lying`` there, given as (name, x, y, turned)."""
    mine = slabs(name, turned)
    edge = (mine[:, 3] if towards > 0 else -mine[:, 2]).max()
    limit = ACROSS / 2 - edge
    for other, x2, y2, turned2 in lying:
        theirs = slabs(other, turned2)
        along = np.minimum(mine[:, None, 1] + x, theirs[None, :, 1] + x2) - np.maximum(
            mine[:, None, 0] + x, theirs[None, :, 0] + x2
        )
        high = np.minimum(mine[:, None, 5], theirs[None, :, 5]) - np.maximum(mine[:, None, 4], theirs[None, :, 4])
        meet = (along > 0) & (high > TOUCH)
        if meet.any():
            near = theirs[None, :, 2] + y2 if towards > 0 else -(theirs[None, :, 3] + y2)
            face = mine[:, None, 3] if towards > 0 else -mine[:, None, 2]
            limit = min(limit, float((near - face)[meet].min()))
    return towards * limit


@cache
def row(names: tuple[str, ...], wall: int = -1) -> dict[str, tuple[float, float, int]] | None:
    """Things side by side in this order, starting at one wall, each as close to the ones before as it goes: (x, y, turned) for
    each, or None if they take more than the box has. Some lie at one end of the box, so a hammer's head finds room."""
    best, least = None, ACROSS + 1e-6
    ends = {name: (0.0, room_along(name) - 0.003, 0.003 - room_along(name)) for name in names}
    for choice in product(*(product(ends[name], (0, 180)) for name in names)):
        lying = []
        for name, (x, turned) in zip(names, choice, strict=True):
            lying.append((name, x, against(name, x, turned, wall, lying), turned))
        edge = max(float((-wall * (y + slabs(name, turned)[:, 2:4])).max()) for name, _, y, turned in lying)
        if edge + ACROSS / 2 < least - 1e-6:
            best, least = {name: (x, y, turned) for name, x, y, turned in lying}, edge + ACROSS / 2
    return best


@cache
def searched() -> list[dict]:
    """What the search below has found, for each load and order that it was asked for."""
    return json.loads(FOUND.read_text(encoding="utf-8"))["loads"]


def found(names) -> dict[str, tuple[float, float, float]]:
    """How the things lie in the narrowest box that the search has found for this order: (x, y, degrees) for each."""
    for entry in searched():
        if entry["load"] == [*names]:
            return {
                n: (x, y, math.degrees(turn)) for n, (x, y, turn) in zip(entry["load"], entry["poses"], strict=True)
            }
    raise KeyError(f"{FOUND.name} does not hold {', '.join(names)}")


def spot(box: layouts.Item, x: float, y: float) -> np.ndarray:
    """A place on the floor of the box, on the table."""
    return box.rotation @ (np.array(layouts.BOX_FLOOR_AT) + (x, y)) + np.array(box.pos[:2])


def place_in(box: layouts.Item, position) -> tuple[float, float]:
    """The other way round: where on the floor of the box a place on the table is."""
    x, y = (np.asarray(position[:2]) - box.pos[:2]) @ box.rotation - layouts.BOX_FLOOR_AT
    return float(x), float(y)


# Searching ------------------------------------------------------------------------------------------------

LEVELS = (
    0.004,
    0.010,
    0.013,
    0.016,
    0.019,
    0.023,
    0.030,
    0.038,
    0.047,
)  # heights above the floor at which things are cut (m)
POINTS = 64  # along each outline
GRID, REACH = 0.0005, 0.14  # of the picture that tells how deep a point is in an outline, and how far that goes (m)
ENOUGH = 3e-6  # sum of the squared overlaps (m2) that counts as none: about half a millimetre at a dozen points


def kind(name: str) -> str:
    """Which thing it is, for a name of ``layouts.OTHER_SIDES`` like shoe/1."""
    return name.partition("/")[0]


def outlines(name: str) -> list[tuple[int, np.ndarray]]:
    """The thing as it lies on the floor, seen from above and cut at every level: the level and points along the outline."""
    import cv2
    import trimesh

    asset, _, scale = layouts.GOODS[kind(name)]
    mesh = touch._mesh(asset)
    mesh.vertices *= layouts.rest_scale(asset, scale)
    if up := layouts.OTHER_SIDES.get(name):
        turn = trimesh.geometry.align_vectors(up, (0, 0, 1))
        long_side = math.atan2(turn[1, 0], turn[0, 0])
        mesh.apply_transform(trimesh.transformations.rotation_matrix(-long_side, (0, 0, 1)) @ turn)
        low, high = mesh.bounds
        mesh.apply_translation((*(-(low + high) / 2)[:2], -low[2]))
    found, fine = [], 4000  # pixels per metre
    size = 2 * math.ceil(REACH * fine)
    for level, height in enumerate(LEVELS):
        lines = trimesh.intersections.mesh_plane(mesh, (0, 0, 1), (0, 0, height))[:, :, :2]
        picture = np.zeros((size, size), np.uint8)
        for a, b in np.round((lines + REACH) * fine * 16).astype(int):
            cv2.line(picture, a.tolist(), b.tolist(), 255, 1, shift=4)
        closed = cv2.morphologyEx(picture, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        for part in cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
            if cv2.contourArea(part) / fine**2 > 0.25e-4:
                around = np.concatenate([part[:, 0], part[:1, 0]]) / fine - REACH
                way = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(around, axis=0), axis=1))])
                steps = np.linspace(0, way[-1], POINTS, endpoint=False)
                found.append((level, np.column_stack([np.interp(steps, way, around[:, k]) for k in (0, 1)])))
    return found


def _depth(outline: np.ndarray) -> np.ndarray:
    """A picture of how deep every point is in an outline, negative outside (m)."""
    import cv2

    size = round(2 * REACH / GRID)
    inside = np.zeros((size, size), np.uint8)
    cv2.fillPoly(inside, [np.round((outline + REACH) / GRID * 16).astype(np.int32)], 1, shift=4)
    deep, far = (cv2.distanceTransform(part, cv2.DIST_L2, 5) for part in (inside, 1 - inside))
    return ((deep - far) * GRID).astype(np.float32)


@cache
def _cut(name: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    found = outlines(name)
    return (
        np.array([p for _, p in found]),
        np.array([_depth(p) for _, p in found]),
        np.array([level for level, _ in found]),
    )


def _things(names) -> tuple[np.ndarray, ...]:
    """Outlines, depths, whose they are and their levels, of a whole load."""
    cuts = [_cut(name) for name in names]
    owner = np.concatenate([np.full(len(levels), i) for i, (*_, levels) in enumerate(cuts)])
    return *(np.concatenate([cut[k] for cut in cuts]) for k in (0, 1)), owner, np.concatenate([cut[2] for cut in cuts])


@lru_cache(1)
def _compiled():
    """The two inner loops, compiled when they are needed: nothing else here needs numba."""
    from numba import njit

    @njit(fastmath=True)
    def overlap(pose, points, depth, owner, level, long, across, slope):
        """Sum of squared overlaps between things and with the walls, and its slope for each pose (x, y, angle)."""
        total, side = 0.0, depth.shape[1]
        slope[:] = 0.0
        for i in range(len(points)):
            a = owner[i]
            c, s = np.cos(pose[a, 2]), np.sin(pose[a, 2])
            for k in range(points.shape[1]):
                rx, ry = c * points[i, k, 0] - s * points[i, k, 1], s * points[i, k, 0] + c * points[i, k, 1]
                x, y = pose[a, 0] + rx, pose[a, 1] + ry
                out_x = max(0.0, x - long / 2) - max(0.0, -long / 2 - x)
                out_y = max(0.0, y - across / 2) - max(0.0, -across / 2 - y)
                if out_x != 0 or out_y != 0:
                    total += out_x * out_x + out_y * out_y
                    slope[a, 0] += 2 * out_x
                    slope[a, 1] += 2 * out_y
                    slope[a, 2] += 2 * (out_y * rx - out_x * ry)
                for j in range(len(points)):
                    b = owner[j]
                    if b == a or level[j] != level[i]:
                        continue
                    dx, dy = x - pose[b, 0], y - pose[b, 1]
                    if dx * dx + dy * dy > 0.0135:
                        continue
                    cb, sb = np.cos(pose[b, 2]), np.sin(pose[b, 2])
                    u, v = cb * dx + sb * dy, -sb * dx + cb * dy
                    row, column = int((v + REACH) / GRID), int((u + REACH) / GRID)
                    if row < 1 or column < 1 or row >= side - 1 or column >= side - 1:
                        continue
                    deep = depth[j, row, column]
                    if deep <= 0:
                        continue
                    du = (depth[j, row, column + 1] - depth[j, row, column - 1]) / (2 * GRID)
                    dv = (depth[j, row + 1, column] - depth[j, row - 1, column]) / (2 * GRID)
                    gx, gy = cb * du - sb * dv, sb * du + cb * dv
                    total += deep * deep
                    slope[a, 0] += 2 * deep * gx
                    slope[a, 1] += 2 * deep * gy
                    slope[a, 2] += 2 * deep * (gy * rx - gx * ry)
                    slope[b, 0] -= 2 * deep * gx
                    slope[b, 1] -= 2 * deep * gy
                    slope[b, 2] -= 2 * deep * (gy * dx - gx * dy)
        return total

    @njit(fastmath=True)
    def push_apart(pose, points, depth, owner, level, long, across, steps):
        """Move and turn the things (Adam) until nothing overlaps or ``steps`` are over; what overlap is left."""
        slope, mean, square = np.zeros_like(pose), np.zeros_like(pose), np.zeros_like(pose)
        least, keep = 1e9, pose.copy()
        for t in range(1, steps + 1):
            now = overlap(pose, points, depth, owner, level, long, across, slope)
            if now < least:
                least = now
                keep[:] = pose
            if now < 0.5 * ENOUGH:
                break
            rate = 0.0025 * (1 - t / (steps + 1)) + 0.00004
            for i in range(pose.shape[0]):
                for k in range(3):
                    g = slope[i, k] / (0.6 if k == 2 else 1.0)
                    mean[i, k] = 0.85 * mean[i, k] + 0.15 * g
                    square[i, k] = 0.95 * square[i, k] + 0.05 * g * g
                    step = mean[i, k] / (1 - 0.85**t) / (np.sqrt(square[i, k] / (1 - 0.95**t)) + 1e-8)
                    pose[i, k] -= rate * (12.5 if k == 2 else 1.0) * step
        pose[:] = keep
        return least

    return push_apart


@cache
def _parts(name: str) -> list[dict]:
    """What a line has to cross to pass through the thing. On another side that is a box around it, which is a little more."""
    if name in layouts.PARTS:
        return layouts.PARTS[name]
    around = np.concatenate([points for _, points in outlines(name)])
    (x0, y0), (x1, y1) = around.min(axis=0).tolist(), around.max(axis=0).tolist()
    return [{"box": [x0, x1, y0, y1]}]


def apart(one: tuple, other: tuple) -> float:
    """How far apart two things are where they are nearest, seen from above (m): each is (name, x, y, angle in radians)."""

    def parts(name: str) -> list[dict]:
        return layouts.OUTLINES.get(name) or _parts(name)

    least = math.inf
    for (name, *middle, turn), (name2, *middle2, turn2) in ((one, other), (other, one)):
        c, s = math.cos(turn2), math.sin(turn2)
        x0, x1, y0, y1 = np.array([bounds[:4] for part in parts(name2) for bounds in part.values()]).T
        for part in parts(name):
            ((_, bounds),) = part.items()
            corners = np.array([*product(bounds[:2], bounds[2:4])]) @ np.array(
                [[math.cos(turn), math.sin(turn)], [-math.sin(turn), math.cos(turn)]]
            )
            x, y = ((corners + middle - middle2) @ np.array([[c, -s], [s, c]])).T[:, :, None]
            off = np.hypot(np.maximum(np.maximum(x0 - x, x - x1), 0), np.maximum(np.maximum(y0 - y, y - y1), 0))
            least = min(least, float(off.min()))
    return least


def average_worth(names: tuple[str, ...], poses) -> float:
    """What a load is worth on arrival, on average, as it lies: ``poses`` are (x, y, angle in radians)."""
    lying = {kind(name): (name, np.array(pose[:2]), pose[2]) for name, pose in zip(names, poses, strict=True)}

    def crossed(name: str, a: str, b: str) -> bool:
        way, middle, turn = lying[name]
        c, s = math.cos(turn), math.sin(turn)
        start, end = ((lying[n][1] - middle) @ np.array([[c, -s], [s, c]]) for n in (a, b))
        return any(layouts.line_meets(start, end, part) for part in _parts(way))

    def between(a: str, b: str) -> set[str]:
        """What is on the line from middle to middle, as far as there is room for it. The shoe comes first: only it counts
        between hammer and toy car."""
        found = sorted((n for n in lying if n not in (a, b) and crossed(n, a, b)), key=lambda n: n != "shoe")
        gap = apart(*((name, *middle, turn) for name, middle, turn in (lying[a], lying[b]))) if found else 0.0
        return {*found} if gap >= layouts.ROOM[1] else {*found[: int(gap >= layouts.ROOM[0])]}

    return layouts.worth((*lying,), between)


def narrowest(job) -> dict:
    """Many starts within some seconds: the narrowest box that a load ends in, if it is worth enough there."""
    names, wide, over, up_to, seed, seconds = job
    push_apart, things = _compiled(), _things(names)
    rng, count = np.random.default_rng(seed), len(names)
    result = {"narrowest": None, "poses": None, "starts": 0, "packed": 0}

    def fits(pose, across: float) -> bool:
        return (
            push_apart(pose, *things, LONG, across, 200) <= ENOUGH
            and over < average_worth(names, pose.tolist()) <= up_to
        )

    begin = time.time()
    while time.time() - begin < seconds:
        result["starts"] += 1
        pose = np.column_stack(
            [
                rng.uniform(-0.42, 0.42, count) * LONG,
                rng.uniform(-0.42, 0.42, count) * wide,
                rng.choice([0, 1, 2, 3], count) * math.pi / 2 + rng.normal(0, rng.choice([0.05, 0.3]), count),
            ]
        )
        if result["starts"] % 2:  # half of the starts are rows
            pose[rng.permutation(count), 1] = np.linspace(-wide / 2 + 0.02, wide / 2 - 0.02, count)
            pose[:, 0] = rng.normal(0, 0.015, count)
            pose[:, 2] = rng.choice([0, 2], count) * math.pi / 2 + rng.normal(0, 0.08, count)
        if not fits(pose, wide):
            continue
        result["packed"] += 1
        across = wide
        while across > 0.14:
            for attempt in range(10):
                closer = pose.copy()
                closer[:, 1] *= (across - 0.001) / across
                if attempt:
                    closer[:, :2] += rng.normal(0, 0.0012, (count, 2))
                    closer[:, 2] += rng.normal(0, 0.04, count)
                if fits(closer, across - 0.001):
                    break
            else:
                break
            pose, across = closer, across - 0.001
        if result["narrowest"] is None or across < result["narrowest"]:
            result |= {"narrowest": round(across, 4), "poses": np.round(pose, 5).tolist()}
    return result


def seen_from_above(name: str) -> np.ndarray:
    """The outline of a thing as it lies on the table, over all heights."""
    import cv2

    asset, _, scale = layouts.GOODS[name]
    mesh = touch._mesh(asset)
    corners = (mesh.vertices * layouts.rest_scale(asset, scale))[mesh.faces][:, :, :2]
    picture = np.zeros((1200, 1200), np.uint8)
    for corner in np.round((corners + 0.15) * 4000 * 16).astype(np.int32):
        cv2.fillConvexPoly(picture, corner, 1, shift=4)
    parts = cv2.findContours(picture, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
    return max(parts, key=cv2.contourArea)[:, 0] / 4000 - 0.15


def draw(path: Path) -> None:
    """Three loads in the box as the robot sees it from above, with what each is worth."""
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot

    colors = {
        "shoe": "#e8a08f",
        "toothbrush": "#8fbfe0",
        "car": "#a5d6b0",
        "hammer": "#d9c58b",
        "power_bank": "#b9b4d6",
    }
    base, dearest = ("car", "shoe", "hammer", "toothbrush"), layouts.TOO_MUCH[0]
    needs = next(entry["narrowest"] for entry in searched() if entry["load"] == [*dearest])
    too_wide = f"The four dearest: {1000 * (needs - ACROSS):.0f} mm too wide"
    panels = (
        (
            "The best box: 243.00",
            "100 + 30 + 50 + 70% of 90",
            row(("toothbrush", "power_bank", "hammer", "shoe"), 1),
            ACROSS,
        ),
        ("The four of the base task: 230.25", "85% of 65 + 100 + 30 + 50% of 90", found(base), ACROSS),
        (too_wide, f"however they lie, they need {100 * needs:.1f} cm", found(dearest), needs),
    )
    figure, axes = pyplot.subplots(1, 3, figsize=(12.6, 5.0), facecolor="white")
    for ax, (title, sum_, load, across) in zip(axes, panels, strict=True):
        ax.add_patch(
            pyplot.Rectangle((-ACROSS / 2, -LONG / 2), ACROSS, LONG, fc="#f3e6cf", ec="#7a5a2b", lw=2.5, zorder=0)
        )
        for name, (x, y, degrees) in load.items():
            angle = math.radians(degrees)
            turn = np.array([[math.cos(angle), -math.sin(angle)], [math.sin(angle), math.cos(angle)]])
            points = seen_from_above(name) @ turn.T + (x, y)
            aside = (across - ACROSS) / 2  # what is too much sticks out at the right wall
            ax.add_patch(
                pyplot.Polygon(
                    np.column_stack([aside - points[:, 1], points[:, 0]]), fc=colors[name], ec="#444", lw=0.8
                )
            )
            upright = 90 if abs(math.cos(angle)) > 0.5 else 0
            ax.text(
                aside - y,
                x,
                name.replace("_", " "),
                ha="center",
                va="center",
                rotation=upright,
                fontsize=10.5,
                zorder=5,
            )
        if across > ACROSS:
            ax.axvspan(ACROSS / 2, across - ACROSS / 2, color="#c62828", alpha=0.35, zorder=4, lw=0)
        ax.set(xlim=(-0.122, 0.122), ylim=(-0.122, 0.122), xticks=[], yticks=[], aspect="equal")
        ax.set_title(title, fontsize=13, fontweight="bold")
        ax.set_xlabel(sum_, fontsize=11.5)
        ax.spines[:].set_visible(False)
    figure.tight_layout()
    figure.savefig(path, dpi=110)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seconds", type=float, default=45, help="for each load, on every core")
    parser.add_argument("--jobs", type=int, default=12)
    parser.add_argument("--again", action="store_true", help="also for the loads that packing.json holds already")
    parser.add_argument("--picture", type=Path, help="only draw what is known already")
    args = parser.parse_args()
    if args.picture:
        draw(args.picture)
        return
    found = {
        "box": [LONG, ACROSS],
        "sizes": {name: list(layouts.good(name).size) for name in layouts.GOODS},
        "loads": [] if args.again else searched(),
    }
    known = {((*entry["load"],), entry["worth_over"]) for entry in found["loads"]}
    with Pool(args.jobs) as pool:
        for names, wide, over, up_to in layouts.IN_QUESTION:
            if (names, over) in known:
                continue
            tries = pool.map(
                narrowest, [(names, wide, over, up_to, seed, args.seconds) for seed in range(args.jobs)], 1
            )
            best = min((t for t in tries if t["narrowest"]), key=lambda t: t["narrowest"], default=tries[0])
            count = {key: sum(t[key] for t in tries) for key in ("starts", "packed")}
            found["loads"].append({"load": names, "worth_over": over, **best, **count, "searched_from": wide})
            print(f"{', '.join(names)}, worth more than {over:g}: {best['narrowest']} m, {count}", flush=True)
    FOUND.write_text(json.dumps(found, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
