"""Robot motion for the align pilot: the reference execution and the lures."""

from __future__ import annotations

from dataclasses import replace
from functools import partial
from itertools import permutations, product
import math

import numpy as np

from task.RoboDojo.next_gen.pilots import arm
from task.RoboDojo.next_gen.pilots.layouts import clear, inset
from task.RoboDojo.next_gen.pilots.moves import (
    FAST,
    SLOW,
    Grip,
    Hands,
    Unreachable,
    around,
    choose,
    grips,
    rotation_of,
    yaw_of,
)
from task.RoboDojo.next_gen.pilots.strategies.align_blocks_tri_plane import (
    ALL,
    EDGE,
    RULER_HALF,
    Surface,
    row_fits,
)

GAPS = (0.013, 0.022, 0.030)  # between neighbours in the row, the first that leaves room for the hand
SQUARE = (0.0, 90.0, 180.0, 270.0)
HOVER = 0.055  # of the set square above a surface: over the blocks, which are up to 4 cm high
CLEAR = 0.046  # the least that will do to lift it off behind the row
OFF_THE_GROUND = 0.002  # a block that is slid along does not rub on the stand, or it stays behind in the fingers
PUSH = 0.024  # from the corner of the standing block on; 22 degrees off, it needs some 14 mm to come round
LIFT = 0.16  # height of the fingertips when a block travels: its underside passes over the blocks on the stands


def surface_of(scene, name) -> Surface:
    if name == "table":
        return Surface((-0.05, -0.27), 0.0, 0.0)
    return Surface(scene[name].pos, scene[name].yaw, scene[name].top)


def rows(scene, surface, fixed: str | None, near: float, limit: float, gap: float):
    """Orders and positions of the four blocks along x; ``fixed`` keeps its place. Compact rows only."""
    along = surface.local(scene[fixed].pos)[0] if fixed else 0.0
    found = []
    for order in permutations(ALL):
        spots, x = {}, 0.0
        for name in order:
            spots[name] = x + EDGE[name] / 2
            x += EDGE[name] + gap
        shift = along - spots[fixed] if fixed else -(x - gap) / 2
        ends = shift, shift + x - gap
        if max(abs(ends[0]), abs(ends[1])) <= limit:
            row = {name: (spots[name] + shift, near + EDGE[name] / 2) for name in order}
            found.append((abs(sum(ends)), row))
    return [row for _, row in sorted(found, key=lambda pair: pair[0])]


def plan_moves(hands: Hands, scene, surface, row, names):
    """An arm, a grasp and a heading for every block that has to be moved, or None."""
    moves, places = [], {name: hands.pose(name) for name in scene}
    for name in names:
        position, quaternion = places[name]
        start = (position, yaw_of(quaternion))
        best = None
        for quarter in SQUARE:
            goal = (surface.world(*row[name]), surface.yaw + quarter)
            options = grips(scene[name], EDGE[name] * 0.45, SQUARE, pitches=(90, 75, 60, 50, 45))
            sides = ("left", "right") if start[0][0] < 0 else ("right", "left")
            if picked := choose(sides, (start, goal), options, among=around(scene, places, name)):
                best = (name, *picked, goal)
                break
        if best is None:
            return None
        moves.append(best)
        places[name] = best[-1]
    return moves


def gather(hands: Hands, scene, surface, fixed, names, near, limit, gaps=GAPS, first=0):
    """Build a row, the most central first; ``first`` skips that many rows."""
    plans = (
        (row, plan_moves(hands, scene, surface, row, order))
        for gap in gaps
        for order in permutations(names)
        for row in rows(scene, surface, fixed, near, limit, gap)[first:]
    )
    row, moves = next((plan for plan in plans if plan[1] is not None), (None, None))
    if moves is None:
        raise Unreachable("no row of blocks both arms can build")
    carry_out(hands, moves)
    for side in ("left", "right"):
        hands.home(side)
    return row


def carry_out(hands: Hands, moves) -> None:
    for name, side, grip, (position, yaw) in moves:
        hands.make_way(side, hands.pose(name)[0], position)
        hands.take(side, name, grip, above=0.05, over=LIFT)
        hands.put(side, position, yaw, over=LIFT, leave=0.05)


def hold_ruler(hands: Hands, scene, surface, start: float, end: float, middle: float, spare: float = 0.0):
    """A grasp per hand near the ends of the set square, clear of the row, that carry it from ``start`` to ``end``.

    ``spare`` is how much further than that both arms have to reach: the edge is led by eye and never quite there.
    """
    position, quaternion = hands.pose("ruler")
    now = yaw_of(quaternion)
    flip = 180.0 if abs((now - surface.yaw + 180) % 360 - 180) > 90 else 0.0
    poses = [
        (position, now, surface.top + 0.09),
        (raised(surface, middle, start - spare), surface.yaw + flip, HOVER + 0.01),
        (raised(surface, middle, end + spare / 2), surface.yaw + flip, CLEAR),
    ]
    objects, found = around(scene, {name: hands.pose(name) for name in scene}, "ruler"), {}
    for side, sign in (("right", 1), ("left", -1)):
        shifts = [sign * s if flip == 0.0 else -sign * s for s in (0.13, 0.145, 0.16, 0.175, 0.19, 0.21, 0.115)]
        if (picked := choose((side,), poses, ruler_grips(scene, shifts), among=objects)) is None:
            raise Unreachable(f"the {side} hand cannot push its end of the set square")
        found[side] = picked[1]
    return found, flip


def ruler_grips(scene, shifts=(0.0, 0.05, -0.05, 0.10, -0.10, 0.15, -0.15, 0.2, -0.2)) -> list[Grip]:
    return [
        Grip(np.array([shift, 0.0, -0.001 + (arm.TIP - arm.GRASP)]), grip.rotation, 0.05)
        for shift in shifts
        for grip in grips(scene["ruler"], 0.0, (90, 270), pitches=(90, 80, 70, 65, 60, 55, 50), width=0.027)
    ]


def raised(surface, x, y, clearance=0.003):
    return np.array(surface.world(x, y)) + (0, 0, clearance)


def push(hands: Hands, scene, surface, first: float, last: float, middle: float):
    """Both hands carry the set square to the near side of the row and push its face from ``first`` to ``last``."""
    start, end = first - RULER_HALF, last - RULER_HALF
    shifts = (0.0, 0.03, -0.03, 0.06, -0.06, 0.09, -0.09, 0.12, -0.12)  # the set square is four rows long
    for spare, shift in product((0.02, 0.0), shifts):
        try:
            found, flip = hold_ruler(hands, scene, surface, start, end, middle + shift, spare)
        except Unreachable:
            continue
        middle += shift
        break
    else:
        raise Unreachable("the two hands cannot push the set square")
    for side, grip in found.items():
        hands.take(side, "ruler", grip)
    position, quaternion = hands.pose("ruler")
    yaw = surface.yaw + flip
    hands.together("ruler", (*position[:2], surface.top + 0.08), yaw_of(quaternion))
    edge = Edge(hands, surface, middle, yaw)
    edge.to(first, height=HOVER)
    edge.to(first, speed=SLOW)
    edge.to(last, speed=SLOW / 2)
    return raised(surface, middle, end - 0.02), yaw


class Edge:
    """The front edge of the set square, led by eye.

    Its cross-section is a triangle, so between two fingers it rolls until one of its sides lies flat on a pad, by
    up to 34 degrees and at any moment. After every movement the edge is looked at and put right.
    """

    CORNERS = np.array([(x, y, z) for x in (-0.275, 0.275) for y, z in ((-0.0135, 0), (0.0135, 0), (0, 0.020))])

    def __init__(self, hands: Hands, surface, middle: float, yaw: float):
        self.hands, self.surface, self.middle, self.yaw = hands, surface, middle, yaw
        self.off = np.zeros(3)  # what has to be added to the command: forward, up, turned

    def look(self) -> np.ndarray:
        """How far forward the edge is, how high its lowest point, and by how many degrees it is not square."""
        position, quaternion = self.hands.pose("ruler")
        corners = position + self.CORNERS @ rotation_of(quaternion).T
        along, across = np.array([self.surface.local(corner) for corner in corners]).T
        ends = [(along[side].mean(), across[side].max()) for side in (along < self.middle, along >= self.middle)]
        skew = math.degrees(math.atan2(ends[1][1] - ends[0][1], ends[1][0] - ends[0][0]))
        return np.array([(ends[0][1] + ends[1][1]) / 2, corners[:, 2].min() - self.surface.top, skew])

    def to(self, front: float, *, height: float = 0.003, speed: float = FAST) -> None:
        goal = np.array([front, height, 0.0])
        for _ in range(4):
            forward, up, turned = goal + self.off
            place = raised(self.surface, self.middle, forward - RULER_HALF, up)
            self.hands.together("ruler", place, self.yaw + turned, speed)
            self.hands.wait(0.2)
            miss = goal - self.look()
            if abs(miss[0]) < 0.001 and miss[1] < 0.002 and abs(miss[2]) < 0.5:
                break
            self.off += np.clip(miss, (-0.02, -0.02, -5.0), (0.02, 0.02, 5.0))


def set_aside(hands: Hands, scene, pushed) -> None:
    """Lift the set square off, lay it down where it came from and go home."""
    (position, yaw), ruler, high = pushed, scene["ruler"], np.array([0.0, 0.0, CLEAR])
    hands.together("ruler", position, yaw, SLOW)
    hands.together("ruler", position + high, yaw)
    hands.together("ruler", (*ruler.pos[:2], position[2] + high[2]), ruler.yaw)
    hands.together("ruler", np.array(ruler.pos) + (0, 0, 0.03), ruler.yaw)
    hands.together("ruler", np.array(ruler.pos) + (0, 0, 0.002), ruler.yaw, SLOW)
    for side in ("left", "right"):
        hands.release(side)
        hands.home(side)


def near_corner(scene, surface) -> float:
    """How far in the direction of the push the corner of the standing big block is that the ruler meets first."""
    across = surface.local(scene["big1"].pos)[1]
    turn = math.radians((scene["big1"].yaw - surface.yaw) % 90)
    return across - 0.02 * (math.cos(turn) + math.sin(turn))


def middle_of(row) -> float:
    return float(np.mean([x for x, _ in row.values()]))


OTHERS = tuple(name for name in ALL if name != "big1")


def gathers_on_large_stand(hands: Hands, scene, **row_like) -> None:
    surface = surface_of(scene, "large_stand")
    corner = near_corner(scene, surface)
    row = gather(hands, scene, surface, "big1", OTHERS, corner + 0.002, 0.145, **row_like)
    far = scene["large_stand"].size[1] / 2 - EDGE["big1"]  # where the block would reach the edge of the stand
    set_aside(hands, scene, push(hands, scene, surface, corner - 0.012, min(corner + PUSH, far), middle_of(row)))


def tries_small_stand_first(hands: Hands, scene) -> None:
    carry_out(hands, [onto_small_stand(hands, scene)])
    hands.wait(0.8)
    gathers_on_large_stand(hands, scene)


def onto_small_stand(hands: Hands, scene):
    """Where the hand can set the table block down next to the two on the small stand.

    There is no room for all of it beside them and the fingers, so it may stick out over the edge by up to 12 mm
    of its 40 or so; the spots where it sticks out least come first.
    """
    small, stand, block = surface_of(scene, "small_stand"), scene["small_stand"], scene["small1"]
    places = {name: hands.pose(name) for name in scene}
    objects, spots = around(scene, places, "small1"), []
    for x, y, turn in product(np.arange(-0.055, 0.056, 0.011), np.arange(-0.036, 0.037, 0.012), range(0, 90, 15)):
        there = replace(block, pos=tuple(small.world(x, y)), yaw=small.yaw + turn)
        room = min(clear(there, scene[name]) for name in ("big0", "small0"))
        if room >= 0.004 and (edge := inset(there, stand)) >= -0.012:
            spots.append((min(edge, 0.0), room, there))
    position, quaternion = places["small1"]
    start = (position, yaw_of(quaternion))
    for *_, there in sorted(spots, key=lambda spot: (-round(spot[0], 3), -spot[1])):
        options = grips(block, EDGE["small1"] * 0.6, SQUARE, pitches=(90, 80, 70, 60, 50))
        goal = (np.array(there.pos), there.yaw)
        if picked := choose(("left", "right"), (start, goal), options, among=objects):
            return ("small1", *picked, goal)
    raise Unreachable("the table block cannot be set on the small stand")


def pushes_before_gathering(hands: Hands, scene) -> None:
    surface = surface_of(scene, "large_stand")
    corner = near_corner(scene, surface)
    along = float(surface.local(scene["big1"].pos)[0])
    set_aside(hands, scene, push(hands, scene, surface, corner - 0.012, corner + PUSH - 0.008, along))
    row = gather(hands, scene, surface, "big1", OTHERS, corner + PUSH - 0.002, 0.145)
    set_aside(hands, scene, push(hands, scene, surface, corner + 0.004, corner + PUSH + 0.004, middle_of(row)))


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


def gathers_on_small_stand(hands: Hands, scene, pushing=True) -> None:
    """Shoulder to shoulder on the small stand. If that is too short, both ends of the row stick out."""
    surface = surface_of(scene, "small_stand")
    waiting = sorted(("big0", "small0"), key=lambda n: surface.local(scene[n].pos)[0])
    ways = (
        partial(row_on_small_stand, scene=scene, surface=surface, order=order, slides=slides, lifts=lifts)
        for order in (("small1", *waiting, "big1"), ("big1", *waiting, "small1"))  # the big one comes from the right
        for slides in permutations(waiting)
        for lifts in permutations(("big1", "small1"))
    )
    if not hands.first_clean(scene, ways, fine=0.001):
        raise Unreachable("the row cannot be built on the small stand")
    for side in ("left", "right"):
        hands.home(side)
    if pushing:
        set_aside(hands, scene, push(hands, scene, surface, -0.034, -0.012, 0.0))


def row_on_small_stand(hands: Hands, scene, surface, order, slides, lifts, gap=0.003) -> None:
    """The two blocks that are there are slid into line, the other two are set down at the ends."""
    x, row = -sum(EDGE[n] + gap for n in order) / 2, {}
    for name in order:
        row[name] = (x + (EDGE[name] + gap) / 2, 0.0)
        x += EDGE[name] + gap
    for name in (*slides, *lifts):
        places = {n: hands.pose(n) for n in scene}
        if (move := held_front_and_back(scene, places, surface, name, row[name], name in slides)) is None:
            raise Unreachable(f"{name} cannot be put in its place in the row")
        if name in lifts:
            carry_out(hands, [move])
            continue
        _, side, grip, (position, yaw) = move
        hands.make_way(side, hands.pose(name)[0], position)
        hands.take(side, name, grip, above=0.05, over=LIFT)
        hands.line(side, hands.tip(side)[0] + (0, 0, OFF_THE_GROUND), speed=SLOW)
        hands.line(side, *hands.hand_for(side, np.array(position) + (0, 0, OFF_THE_GROUND), yaw), SLOW)
        hands.put_right(side, np.array(position), yaw, OFF_THE_GROUND)
        hands.release(side)


def held_front_and_back(scene, places, surface, name: str, spot, sliding=False):
    """Like ``plan_moves`` for one block, but no finger goes between neighbours in the row.

    A block that is slid is turned as little as possible, and the hand has to be able to follow all the way.
    """
    position, quaternion = places[name]
    yaw = yaw_of(quaternion)
    end = np.array(surface.world(*spot))
    turns = sorted(((surface.yaw + quarter - yaw + 180) % 360 - 180 for quarter in SQUARE), key=abs)
    among = around(scene, places, name)
    for turn in turns:
        goal = (end, yaw + turn)
        closing = [surface.yaw + side - goal[1] for side in (90.0, 270.0)]
        options = [
            grip
            for share in (0.45, 0.65)  # of its height: the higher grasp clears what stands next to it
            for grip in grips(
                scene[name], EDGE[name] * share, closing, pitches=(90, 80, 70, 60, 50, 85, 75, 65, 55, 45, 40, 35)
            )
        ]
        shares = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0) if sliding else (0.0, 1.0)
        poses = [(position + share * (end - position), yaw + share * turn) for share in shares]
        if picked := choose(("left", "right"), poses, options, high=0.05, above=0.05, among=among):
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


def lines_up_by_hand(hands: Hands, scene) -> None:
    """The row on the cheapest surface; the set square stays where it is."""
    if row_fits(scene):
        gathers_on_small_stand(hands, scene, pushing=False)
        return
    surface = surface_of(scene, "large_stand")
    gather(hands, scene, surface, "big1", OTHERS, near_corner(scene, surface) + 0.002, 0.145)


def gathers_where_least_is_carried(hands: Hands, scene) -> None:
    (gathers_on_small_stand if row_fits(scene) else gathers_on_large_stand)(hands, scene)


ACTS = {
    "gathers_where_least_is_carried": gathers_where_least_is_carried,
    "ignores_the_small_stand": gathers_on_large_stand,
    "other_order_with_gaps": partial(gathers_on_large_stand, gaps=(0.022, 0.030), first=4),
    "gathers_on_table": gathers_on_table,
    "tries_small_stand_first": tries_small_stand_first,
    "pushes_before_gathering": pushes_before_gathering,
    "hangs_over_small_stand": gathers_on_small_stand,
    "lines_up_by_hand": lines_up_by_hand,
    "pushes_blocks_off": pushes_blocks_off,
}
