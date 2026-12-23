"""Robot motion for the align pilot: the reference execution and the lures."""

from __future__ import annotations

from itertools import permutations
import math

import numpy as np

from task.RoboDojo.next_gen.pilots import arm
from task.RoboDojo.next_gen.pilots.moves import SLOW, Grip, Hands, Unreachable, choose, grips, yaw_of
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
        position, quaternion = hands.pose(name)
        start = (position, yaw_of(quaternion))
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
    carry_out(hands, moves)
    for side in ("left", "right"):
        hands.home(side)
    return row


def carry_out(hands: Hands, moves) -> None:
    for name, side, grip, (position, yaw) in moves:
        other = "left" if side == "right" else "right"
        if np.abs(hands.joints[other]).max() > 0.01:
            hands.home(other)
        hands.take(side, name, grip, over=LIFT)
        hands.put(side, position, yaw, over=LIFT)


def hold_ruler(hands: Hands, scene, surface, start: float, end: float, middle: float):
    """An arm and a grasp of the set square that carry its middle from ``start`` to ``end`` along the push."""
    position, quaternion = hands.pose("ruler")
    for flip in (0.0, 180.0):
        poses = [(raised(surface, middle, y), surface.yaw + flip) for y in (start, end)]
        if picked := choose(("right", "left"), [(position, yaw_of(quaternion)), *poses], ruler_grips(scene)):
            return *picked, flip
    raise Unreachable("the set square cannot be brought to the row")


def ruler_grips(scene) -> list[Grip]:
    return [
        Grip(np.array([shift, 0.0, -0.001 + (arm.TIP - arm.GRASP)]), grip.rotation, 0.05)
        for shift in (0.0, 0.05, -0.05, 0.10, -0.10, 0.15, -0.15, 0.2, -0.2)
        for grip in grips(scene["ruler"], 0.0, (90, 270), pitches=(90, 80, 70, 60), width=0.027)
    ]


def raised(surface, x, y, clearance=0.003):
    return np.array(surface.world(x, y)) + (0, 0, clearance)


def push(hands: Hands, scene, surface, first: float, last: float, middle: float):
    """Carry the set square to the near side of the row and push its face from ``first`` to ``last``."""
    start, end = first - RULER_HALF, last - RULER_HALF
    side, grip, flip = hold_ruler(hands, scene, surface, start, end, middle)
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


def near_corner(scene, surface) -> float:
    """How far in the direction of the push the corner of the standing big block is that the ruler meets first."""
    across = surface.local(scene["big1"].pos)[1]
    turn = math.radians((scene["big1"].yaw - surface.yaw) % 90)
    return across - 0.02 * (math.cos(turn) + math.sin(turn))


def middle_of(row) -> float:
    return float(np.mean([x for x, _ in row.values()]))


OTHERS = tuple(name for name in ALL if name != "big1")


def gathers_on_large_stand(hands: Hands, scene) -> None:
    surface = surface_of(scene, "large_stand")
    corner = near_corner(scene, surface)
    row = gather(hands, scene, surface, "big1", OTHERS, corner + 0.002, 0.145)
    set_aside(hands, scene, push(hands, scene, surface, corner - 0.012, corner + 0.016, middle_of(row)))


def tries_small_stand_first(hands: Hands, scene) -> None:
    small = surface_of(scene, "small_stand")
    taken = [small.local(scene[n].pos) for n in ("big0", "small0")]
    corners = [(x, y) for x in (-0.042, 0.042) for y in (-0.022, 0.022)]
    free = sorted(corners, key=lambda c: -min(math.dist(c, t) for t in taken))
    for spot in free:
        if (moves := plan_moves(hands, scene, small, {"small1": spot}, ("small1",))) is not None:
            break
    else:
        raise Unreachable("the table block cannot be set on the small stand")
    carry_out(hands, moves)
    hands.wait(0.8)
    gathers_on_large_stand(hands, scene)


def pushes_before_gathering(hands: Hands, scene) -> None:
    surface = surface_of(scene, "large_stand")
    corner = near_corner(scene, surface)
    along = float(surface.local(scene["big1"].pos)[0])
    set_aside(hands, scene, push(hands, scene, surface, corner - 0.012, corner + 0.016, along))
    row = gather(hands, scene, surface, "big1", OTHERS, corner + 0.022, 0.145)
    set_aside(hands, scene, push(hands, scene, surface, corner + 0.004, corner + 0.034, middle_of(row)))


def gathers_on_table(hands: Hands, scene) -> None:
    """The set square moves nearer to the robot first; the row takes the strip in front of the stands."""
    aside = (np.array([0.0, -0.34, 0.0]), 0.0)
    ruler = scene["ruler"]
    if (picked := choose(("right", "left"), [(ruler.pos, ruler.yaw), aside], ruler_grips(scene))) is None:
        raise Unreachable("the set square cannot be laid aside")
    side, grip = picked
    hands.take(side, "ruler", grip)
    hands.up(side, 0.06)
    hands.put(side, *aside, over=0.06)
    hands.home(side)
    surface = surface_of(scene, "table")
    row = gather(hands, scene, surface, None, ALL, 0.002, 0.145)
    push(hands, scene, surface, -0.012, 0.014, middle_of(row))
    for each in ("left", "right"):
        if each in hands.holding:
            hands.release(each)
        hands.home(each)


def hangs_over_small_stand(hands: Hands, scene) -> None:
    """All four on the stand that needs the least lifting, shoulder to shoulder; both ends stick out."""
    surface = surface_of(scene, "small_stand")
    waiting = sorted(("big0", "small0"), key=lambda n: surface.local(scene[n].pos)[0])
    for order in (("big1", *waiting, "small1"), ("small1", *waiting, "big1")):
        x, row = -sum(EDGE[n] + 0.002 for n in order) / 2, {}
        for name in order:
            row[name] = (x + EDGE[name] / 2, 0.0)
            x += EDGE[name] + 0.002
        moves = [held_front_and_back(hands, scene, surface, name, row[name]) for name in (*waiting, "big1", "small1")]
        if all(moves):
            break
    else:
        raise Unreachable("the row cannot be built on the small stand")
    carry_out(hands, moves)
    for side in ("left", "right"):
        hands.home(side)
    set_aside(hands, scene, push(hands, scene, surface, -0.032, -0.018, 0.0))


def held_front_and_back(hands: Hands, scene, surface, name: str, spot):
    """Like ``plan_moves`` for one block, but no finger goes between neighbours in the row."""
    position, quaternion = hands.pose(name)
    start = (position, yaw_of(quaternion))
    for quarter in SQUARE:
        goal = (surface.world(*spot), surface.yaw + quarter)
        closing = (90.0 - quarter, 270.0 - quarter)
        options = grips(scene[name], EDGE[name] * 0.45, closing, pitches=(90, 80, 70, 60, 50))
        if picked := choose(("left", "right"), (start, goal), options, high=0.05, above=0.05):
            return (name, *picked, goal)
    return None


def pushes_blocks_off(hands: Hands, scene) -> None:
    """Closed fingers push the three blocks over the near edges; they drop 7.8 cm onto the table."""
    for name in ("big0", "small0", "big1"):
        stand = surface_of(scene, scene[name].on)
        along, across = stand.local(hands.pose(name)[0])
        depth = scene[scene[name].on].size[1] / 2
        begin, end = stand.world(along, across + EDGE[name] + 0.012), stand.world(along, -depth + 0.012)
        height = np.array([0.0, 0.0, 0.012])
        for side in ("left", "right") if begin[0] < 0 else ("right", "left"):
            for pitch in (90, 75, 60, 50):
                rotation = arm.down(stand.yaw) if pitch == 90 else arm.hand(pitch, stand.yaw)
                if all(arm.inverse(side, np.array(p) + height, rotation) is not None for p in (begin, end)):
                    break
            else:
                continue
            break
        else:
            raise Unreachable(f"no hand gets behind {name}")
        other = "left" if side == "right" else "right"
        hands.home(other)
        hands.grip(side, 0.0)
        hands.swing(side, np.array(begin) + height, rotation, over=LIFT)
        hands.line(side, np.array(end) + height, rotation, SLOW)
        hands.up(side, LIFT)
        hands.home(side)
        hands.grip(side, arm.OPENING)


ACTS = {
    "gathers_on_large_stand": gathers_on_large_stand,
    "gathers_on_table": gathers_on_table,
    "tries_small_stand_first": tries_small_stand_first,
    "pushes_before_gathering": pushes_before_gathering,
    "hangs_over_small_stand": hangs_over_small_stand,
    "pushes_blocks_off": pushes_blocks_off,
}
