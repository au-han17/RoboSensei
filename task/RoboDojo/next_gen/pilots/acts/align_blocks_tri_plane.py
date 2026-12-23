"""Robot motion for the align pilot: the reference execution and the lures."""

from __future__ import annotations

from itertools import permutations
import math

import numpy as np

from task.RoboDojo.next_gen.pilots import arm
from task.RoboDojo.next_gen.pilots.moves import SLOW, Grip, Hands, Unreachable, choose, grips
from task.RoboDojo.next_gen.pilots.strategies.align_blocks_tri_plane import ALL, EDGE, RULER_HALF, Surface

GAP = 0.013  # between neighbours in the row: room for a finger
SQUARE = (0.0, 90.0, 180.0, 270.0)
LIFT = 0.16  # height of the fingertips when a block travels: its underside passes over the blocks on the stands


def surface_of(scene, name) -> Surface:
    if name == "table":
        return Surface((-0.05, -0.27), 0.0, 0.0)
    return Surface(scene[name].pos, scene[name].yaw, scene[name].top)


def rows(scene, surface, fixed: str | None, near: float, limit: float):
    """Orders and positions of the four blocks along x; ``fixed`` keeps its place. Compact rows only."""
    along = surface.local(scene[fixed].pos)[0] if fixed else 0.0
    found = []
    for order in permutations(ALL):
        spots, x = {}, 0.0
        for name in order:
            spots[name] = x + EDGE[name] / 2
            x += EDGE[name] + GAP
        shift = along - spots[fixed] if fixed else -(x - GAP) / 2
        ends = shift, shift + x - GAP
        if max(abs(ends[0]), abs(ends[1])) <= limit:
            row = {name: (spots[name] + shift, near + EDGE[name] / 2) for name in order}
            found.append((abs(sum(ends)), row))
    return [row for _, row in sorted(found, key=lambda pair: pair[0])]


def plan_moves(hands: Hands, scene, surface, row, names):
    """An arm, a grasp and a heading for every block that has to be moved, or None."""
    moves = []
    for name in names:
        start = (scene[name].pos, scene[name].yaw)
        best = None
        for quarter in SQUARE:
            goal = (surface.world(*row[name]), surface.yaw + quarter)
            options = grips(scene[name], EDGE[name] * 0.45, SQUARE, pitches=(90, 75, 60, 50, 45))
            sides = ("left", "right") if start[0][0] < 0 else ("right", "left")
            if picked := choose(sides, (start, goal), options):
                best = (name, *picked, goal)
                break
        if best is None:
            return None
        moves.append(best)
    return moves


def gather(hands: Hands, scene, surface, fixed, names, near, limit):
    for row in rows(scene, surface, fixed, near, limit):
        if (moves := plan_moves(hands, scene, surface, row, names)) is not None:
            break
    else:
        raise Unreachable("no row of blocks both arms can build")
    for name, side, grip, (position, yaw) in moves:
        other = "left" if side == "right" else "right"
        if np.abs(hands.joints[other]).max() > 0.01:
            hands.home(other)
        hands.take(side, name, grip, over=LIFT)
        hands.put(side, position, yaw, over=LIFT)
    for side in ("left", "right"):
        hands.home(side)
    return row


def hold_ruler(scene, surface, start: float, end: float, middle: float):
    """An arm and a grasp of the set square that carry its middle from ``start`` to ``end`` along the push."""
    item, options = scene["ruler"], []
    for shift in (0.0, 0.05, -0.05, 0.10, -0.10, 0.15, -0.15, 0.2, -0.2):
        for grip in grips(item, 0.0, (90, 270), pitches=(90, 80, 70, 60), width=0.027):
            options.append(Grip(np.array([shift, 0.0, -0.001 + (arm.TIP - arm.GRASP)]), grip.rotation, 0.05))
    for flip in (0.0, 180.0):
        poses = [(item.pos, item.yaw)]
        poses += [(raised(surface, middle, y), surface.yaw + flip) for y in (start, end)]
        if picked := choose(("right", "left"), poses, options):
            return *picked, flip
    raise Unreachable("the set square cannot be brought to the row")


def raised(surface, x, y, clearance=0.003):
    return np.array(surface.world(x, y)) + (0, 0, clearance)


def push(hands: Hands, scene, surface, first: float, last: float, middle: float):
    """Carry the set square to the near side of the row and push its face from ``first`` to ``last``."""
    start, end = first - RULER_HALF, last - RULER_HALF
    side, grip, flip = hold_ruler(scene, surface, start, end, middle)
    hands.take(side, "ruler", grip, squeeze=0.0)
    hands.up(side, surface.top + 0.10)
    hands.bring(side, raised(surface, middle, start), surface.yaw + flip, over=surface.top + 0.10)
    point, facing = hands.hand_for(side, raised(surface, middle, end), surface.yaw + flip)
    hands.line(side, point, facing, SLOW / 2)
    hands.wait(0.2)
    return side


def set_aside(hands: Hands, scene, side: str) -> None:
    """Lift the set square off, lay it down where it came from and go home."""
    position, facing = hands.tip(side)
    away = hands.hand_for(side, scene["ruler"].pos, scene["ruler"].yaw)[0]
    hands.line(side, position + 0.02 * np.array([*(away - position)[:2], 0]) / np.linalg.norm((away - position)[:2]))
    hands.up(side, position[2] + 0.06)
    hands.put(side, scene["ruler"].pos, scene["ruler"].yaw, over=position[2] + 0.06)
    hands.home(side)


def gathers_on_large_stand(hands: Hands, scene) -> None:
    surface = surface_of(scene, "large_stand")
    across = surface.local(scene["big1"].pos)[1]
    turn = math.radians((scene["big1"].yaw - surface.yaw) % 90)
    corner = across - 0.02 * (math.cos(turn) + math.sin(turn))  # the corner of the big block the push meets first
    row = gather(hands, scene, surface, "big1", [n for n in ALL if n != "big1"], corner + 0.002, 0.145)
    middle = float(np.mean([x for x, _ in row.values()]))
    side = push(hands, scene, surface, corner - 0.012, corner + 0.016, middle)
    set_aside(hands, scene, side)


ACTS = {"gathers_on_large_stand": gathers_on_large_stand}
