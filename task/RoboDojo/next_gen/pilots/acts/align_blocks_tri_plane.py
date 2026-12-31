"""Robot motion for the align pilot: the intended execution, others that are as good, and the tempting ones."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace
from functools import partial
from itertools import islice, permutations, product
import math

import numpy as np

from task.RoboDojo.next_gen.pilots import arm, touch
from task.RoboDojo.next_gen.pilots.layouts import RULER, clear, inset
from task.RoboDojo.next_gen.pilots.moves import (
    FAST,
    SLOW,
    Grip,
    Hands,
    Paper,
    Unreachable,
    about_z,
    around,
    choose,
    grips,
    reaches,
    rotation_of,
    yaw_of,
)
from task.RoboDojo.next_gen.pilots.strategies.align_blocks_tri_plane import (
    ALL,
    BIG,
    EDGE,
    OVER,
    RULER_HALF,
    SMALL,
    Surface,
    best,
    flush_with_edge,
    other_stand,
    surface_of,
)

GAP = 0.003  # between neighbours in the row
NEAR = -0.02  # where the near faces of the big blocks go, counted from the middle of the surface
SQUARE = (0.0, 90.0, 180.0, 270.0)
ACROSS = (90.0, 270.0)  # a hand that holds a block in front and behind needs no room between neighbours
PITCHES = (90, 80, 70, 60, 50, 85, 75, 65, 55, 45, 40, 35)
STANDS = ("large_stand", "small_stand")
HOLD = {"high": 0.056, "above": 0.05}  # how far a hand has to get away from a block it takes or puts down
ENOUGH, LOOKS = 4000, 20000  # ways and grasps to look at before giving up: twice what any scene needs
BESIDE_THE_MIDDLE = (0.0, 0.2, -0.2, 0.35, -0.35)  # of a face, where a stand keeps the fingers from its middle
CLOSE, ROOM = 0.025, 0.05  # to a stand: too close to take a block well, and the room it gets elsewhere
LIFT = 0.16  # height of the fingertips when a block travels: its underside passes over the blocks on the stands
FRONT = -0.31  # y at which the ruler is laid down across, in front of the stands
HOVER = 0.055  # of the ruler above a surface: over the blocks, which are up to 4 cm high
CLEAR = 0.046  # the least that will do to lift it off behind the row
OVERHEAD = 0.145  # of the ruler's underside while one hand turns it above the stands and the blocks on them
FURTHER, ASKEW = 0.006, 3.0  # a block that is turned by more than this after the push is pushed on by so much
APART = (0.13, 0.145, 0.16, 0.175, 0.19, 0.21, 0.115)  # how far from the middle of the ruler a hand holds it
CLOSER = (*APART, 0.10, 0.085, 0.07)  # where one arm does not reach that far
BESIDE = 0.11  # and how far from the middle of the row, so that the fingers pass its last block


# The row ------------------------------------------------------------------------------------------------------


def lined_up(surface: Surface, order, *, near=NEAR, over=OVER, gap=GAP) -> dict[str, tuple]:
    """Where each block goes, as position and heading: big ones flush with ``near``, small ones ``over`` that line."""
    goals, x = {}, -(sum(EDGE[name] for name in order) + gap * (len(order) - 1)) / 2
    for name in order:
        front = near - (over if name in SMALL else 0.0)
        goals[name] = (np.array(surface.world(x + EDGE[name] / 2, front + EDGE[name] / 2)), surface.yaw)
        x += EDGE[name] + gap
    return goals


def orders(scene, surface: Surface) -> list[tuple[str, ...]]:
    """The big blocks in the middle and a small one at each end, those with the shortest ways first."""

    def ways(order) -> float:
        goals = lined_up(surface, order)
        return sum(float(np.linalg.norm(goals[name][0][:2] - scene[name].pos[:2])) for name in order)

    found = [(a, *bigs, b) for a, b in permutations(SMALL) for bigs in permutations(BIG)]
    return sorted(found, key=ways)


class Grasps:
    """The grasps that get a block out of its place at all. Each is looked at once, however many goals are tried then."""

    def __init__(self, scene, places):
        self.scene, self.places, self.known, self.looks = scene, places, {}, 0

    def get(self, name: str, done: frozenset, side: str, beside: float, share: float, pitch: int, angle: int):
        """The grasp of a block that is closed along ``angle``, or None if the hand does not get it out with that.

        The blocks in ``done`` are gone by then. ``beside`` is how far next to the middle of the face the fingers are and
        ``share`` how high above the underside, both as shares of the edge.
        """
        key = name, done, side, beside, share, pitch, angle
        if key not in self.known:
            (grip,) = grips(self.scene[name], EDGE[name] * share, [angle], pitches=[pitch])
            grip.offset += about_z(angle + 90)[:, 0] * beside * EDGE[name]
            position, facing = self.places[name]
            yaw = facing if np.ndim(facing) == 0 else yaw_of(facing)
            among = around(self.scene, self.places, name, *done)
            fits = reaches(side, grip, position, yaw, **HOLD, among=among) is not None
            self.known[key] = grip if fits else None
        return self.known[key]


def way_to(grasps: Grasps, places, name: str, goal, done=frozenset(), closings=ACROSS, beside=(0.0,)):
    """An arm and a grasp that take a block to its goal, with a finger in front of it and one behind it, or None.

    ``places`` is where everything is by then: the blocks in ``done`` have been moved.
    """
    scene, (position, quaternion) = grasps.scene, places[name]
    yaw, (end, heading) = quaternion if np.ndim(quaternion) == 0 else yaw_of(quaternion), goal
    sides = ("left", "right") if position[0] + end[0] < 0 else ("right", "left")
    among = around(scene, places, name)
    for turn in sorted(((heading + quarter - yaw + 180) % 360 - 180 for quarter in SQUARE), key=abs):
        angles = [round(heading + side - (yaw + turn)) % 360 for side in closings]
        # higher up on the block a grasp clears what stands next to it
        for shift, share, pitch, angle, side in product(beside, (0.5, 0.65, 0.8), PITCHES, angles, sides):
            if (grip := grasps.get(name, done, side, shift, share, pitch, angle)) is None:
                continue
            grasps.looks += 1
            if choose([side], [(position, yaw), (end, yaw + turn)], [grip], **HOLD, among=among):
                return name, side, grip, (end, yaw + turn)
    return None


def in_the_way(scene, places, name: str, goal) -> bool:
    """Whether another block stands where this one is to go."""
    there = replace(scene[name], pos=tuple(goal[0]), yaw=goal[1])
    level = [other for other in ALL if other != name and abs(places[other][0][2] - goal[0][2]) < 0.02]
    return any(clear(there, scene_at(scene, places, other)) < GAP / 2 for other in level)


def heavy_ones_first() -> list[tuple[str, ...]]:
    """The two big blocks, then the two small ones."""
    return [(*bigs, *smalls) for bigs in permutations(BIG) for smalls in permutations(SMALL)]


@dataclass
class Row:
    """Where the blocks go, on which surface, and from where to where the face of the ruler is pushed then."""

    surface: Surface
    goals: dict[str, tuple]
    first: float = 0.0
    last: float = 0.0

    @property
    def middle(self) -> float:
        return float(np.mean([self.surface.local(spot)[0] for spot, _ in self.goals.values()]))

    def fronts(self, names=ALL) -> list[float]:
        return [self.surface.local(self.goals[name][0])[1] - EDGE[name] / 2 for name in names]


def gather(hands: Hands, scene, rows: Iterable[Row], *, pushed: bool, front: float = FRONT, again=len(ALL)) -> Row:
    """Carry the blocks to the first of ``rows`` that the arms can build and, if it is ``pushed`` then, can push.

    The big blocks go first; only where that is not possible at all, a small one makes room for them. A block that lies
    at the foot of a stand, where no block starts, is put down elsewhere first.
    """
    places, rows, known = {name: hands.pose(name) for name in scene}, list(rows), {}
    grasps = Grasps(scene, places)
    low = [name for name in ALL if places[name][0][2] < 0.01]
    room = {name: min(clear(scene_at(scene, places, name), scene[on]) for on in STANDS) for name in low}
    for name in sorted(low, key=room.get) if again else ():
        if room[name] < CLOSE and (step := elsewhere(grasps, name)) is not None:
            carry_out(hands, [step])
            return gather(hands, scene, rows, pushed=pushed, front=front, again=again - 1)

    def move(index: int, name: str, done: frozenset):
        """How a block gets to its place in a row once the blocks in ``done`` stand in theirs."""
        if len(known) >= ENOUGH or grasps.looks >= LOOKS:
            return None
        if (index, name, done) not in known:
            goals = rows[index].goals
            now = places | {other: goals[other] for other in done}
            blocked = in_the_way(scene, now, name, goals[name])
            known[index, name, done] = None if blocked else way_to(grasps, now, name, goals[name], done)
        return known[index, name, done]

    for sequences in (heavy_ones_first(), list(permutations(ALL))):
        for index, row in enumerate(rows):
            for names in sequences:
                moves = []
                for count, name in enumerate(names):
                    if (step := move(index, name, frozenset(names[:count]))) is None:
                        break
                    moves.append(step)
                if len(moves) == len(names):
                    if not pushed or can_push(hands, scene, places | row.goals, row, front):
                        carry_out(hands, moves)
                        return row
                    break  # another sequence leads to the same row
    raise Unreachable("no row of blocks both arms can build")


def scene_at(scene, places, name: str):
    """A block as it stands now."""
    position, facing = places[name]
    return replace(scene[name], pos=tuple(position), yaw=facing if np.ndim(facing) == 0 else yaw_of(facing))


def elsewhere(grasps: Grasps, name: str):
    """A way for a block to a place on the table with room all around it, or None if it has that already."""
    scene, places = grasps.scene, grasps.places
    others = [scene_at(scene, places, other) for other in ALL if other != name] + [scene[on] for on in STANDS]
    if min(clear(scene_at(scene, places, name), other) for other in others) >= ROOM:
        return None
    side = 1 if places[name][0][0] > 0 else -1
    for x, y in product((0.05, 0.12, -0.03, 0.20, -0.10, 0.28), (-0.27, -0.24, 0.10)):
        there = replace(scene[name], pos=(side * x, y, 0.0), yaw=0.0)
        if min(clear(there, other) for other in others) >= ROOM:
            goal = (np.array([side * x, y, 0.0]), 0.0)
            if (move := way_to(grasps, places, name, goal, closings=SQUARE, beside=BESIDE_THE_MIDDLE)) is not None:
                return move
    return None


def can_push(hands: Hands, scene, places, row: Row, front: float) -> bool:
    return next(ways_to_push(hands, scene, places, row, front), None) is not None


def on_the_stand(scene, row: Row, name: str) -> bool:
    """Whether no block of the row sticks out over the rim by more than a few millimetres."""
    if name == "table":
        return True
    there = [replace(scene[block], pos=tuple(spot), yaw=yaw) for block, (spot, yaw) in row.goals.items()]
    return min(inset(block, scene[name]) for block in there) >= -0.006


def rows_on(scene, name: str, make) -> list[Row]:
    """Rows on a surface, the plainest first: ``make(surface, y, order)`` for every order, place and small turn of it."""
    middle = Surface((0.0, -0.262), 0.0, 0.0) if name == "table" else surface_of(scene, name)
    found = []
    for turn, (y, x) in product((0.0, -4.0, 4.0, -8.0, 8.0, -12.0, 12.0), shifts_on(name)):
        surface = Surface(middle.world(x, 0.0), middle.yaw + turn, middle.top)
        rows = [make(surface, y, order) for order in orders(scene, surface)]
        found += [row for row in rows if on_the_stand(scene, row, name)]
    others = [
        make(Surface(middle.world(x, 0.0), middle.yaw, middle.top), y, order)
        for y, x in shifts_on(name)[:3]
        for order in permutations(ALL)
    ]
    return found + [row for row in others if on_the_stand(scene, row, name)]


def carry_out(hands: Hands, moves) -> None:
    hands.high_first = True  # the way leads over the blocks on the large stand
    for name, side, grip, (position, yaw) in moves:
        hands.make_way(side, hands.pose(name)[0], position)
        hands.take(side, name, grip, above=0.05, over=LIFT)
        hands.put(side, position, yaw, over=LIFT, leave=0.05)


# The ruler ----------------------------------------------------------------------------------------------------


def raised(surface: Surface, x, y, clearance=0.003):
    return np.array(surface.world(x, y)) + (0, 0, clearance)


def ruler_grips(scene, shifts=(0.0, 0.03, -0.03, 0.06, -0.06, 0.09, -0.09), pitches=(90, 80, 70, 65, 60, 55, 50)):
    """Grasps across the ruler, ``shifts`` from its middle."""
    return [
        Grip(np.array([shift, 0.0, -0.001 + (arm.TIP - arm.GRASP)]), grip.rotation, 0.05)
        for shift in shifts
        for grip in grips(scene["ruler"], 0.0, ACROSS, pitches=pitches, width=0.027)
    ]


def lay_across(hands: Hands, scene, spot, *, side: str, grip: Grip, over: float = 0.0) -> None:
    """One hand picks the ruler up, turns it above everything and lays it down at ``spot``, parallel to the front edge
    of the table. Its near end swings to the middle of the table, away from the arm that holds it. ``over`` is the height
    in which the hand comes to it, where a stand is in the straight way."""
    position, quaternion = hands.pose("ruler")
    now, turn = yaw_of(quaternion), quarter_turn(side, yaw_of(quaternion))
    hands.aside("left" if side == "right" else "right")
    hands.take(side, "ruler", grip, above=0.05, over=over)
    hands.up(side, OVERHEAD + grip.offset[2])
    hands.line(side, *hands.hand_for(side, overhead(position), now + turn))
    hands.line(side, *hands.hand_for(side, (*spot[:2], OVERHEAD), now + turn))
    hands.put(side, spot, now + turn, over=0.0, leave=0.05)
    hands.wait(0.2)


def quarter_turn(side: str, now: float) -> float:
    """By how much the ruler is turned from its heading so that its near end swings away from the arm that holds it."""
    return -(now % 180) if side == "right" else 180 - now % 180


def overhead(position) -> np.ndarray:
    """Where the ruler is turned: above the stands, far enough from the bases of both arms."""
    return np.array([0.55 * position[0], -0.09, OVERHEAD])


def can_turn(side: str, grip: Grip, position, now: float, spot) -> bool:
    """Whether an arm can take the ruler all the way of ``lay_across`` without its wrist reaching a stop."""
    turn, high = quarter_turn(side, now), np.array([*position[:2], OVERHEAD])
    way = [(np.asarray(position) + (0, 0, 0.05), 0.0), (position, 0.0), (high, 0.0)]
    way += [(high + share * (overhead(position) - high), share * turn) for share in (0.25, 0.5, 0.75, 1.0)]
    way += [((*spot[:2], OVERHEAD), turn), ((*spot[:2], 0.05), turn), (spot, turn)]
    near = None
    for place, turned in way:
        facing = about_z(now + turned)
        joints = arm.inverse(side, np.asarray(place) + facing @ grip.offset, facing @ grip.rotation, near)
        if joints is None or (near is not None and abs(joints[5] - near[5]) > math.pi):
            return False
        near = joints
    return True


def push_grips(scene, places, surface: Surface, yaw: float, start: float, end: float, middle: float, spare, closer):
    """For each hand the grasps near its end of the ruler, clear of the row, that carry it from ``start`` to ``end``.

    ``spare`` is how much further than that both arms have to reach: the edge is led by eye and never quite there.
    ``closer`` is how far ``middle`` lies from that of the row where the hands may hold the ruler nearer to its middle.
    """
    flip = 0.0 if abs((yaw - surface.yaw + 180) % 360 - 180) <= 90 else 180.0
    poses = [
        (raised(surface, middle, start - spare), surface.yaw + flip, HOVER + 0.01),
        (raised(surface, middle, end + spare / 2), surface.yaw + flip, CLEAR),
    ]

    def reach(side: str, options, among=()):
        return (
            grip
            for grip in options
            if all(reaches(side, grip, *pose[:2], high=pose[2], among=among) is not None for pose in poses)
        )

    found = {}
    for side, sign in (("right", 1), ("left", -1)):
        apart = APART if closer is None else [s for s in CLOSER if abs(closer + sign * s) >= BESIDE]
        found[side] = list(reach(side, ruler_grips(scene, [sign * s if flip == 0.0 else -sign * s for s in apart])))
    if all(found.values()):  # only then is it worth looking what the hands would run into, and a few of them will do
        objects = around(scene, places, "ruler")
        found = {side: list(islice(reach(side, options, objects), 8)) for side, options in found.items()}
    return found, flip


def from_there(scene, places, lies, found, height: float):
    """The first of these grasps per hand that also picks the ruler up where it ``lies``, or None."""
    objects, picked = around(scene, places, "ruler"), {}
    for side, options in found.items():
        for grip in options:
            if reaches(side, grip, *lies, high=height, among=objects) is not None:
                picked[side] = grip
                break
        else:
            return None
    return picked


def passes(scene, places, surface: Surface, middle: float, front: float) -> bool:
    """Whether the ruler misses the stands beside the row when it is pushed with its face at ``front``."""
    along = np.linspace(-RULER[0] / 2, RULER[0] / 2, 56) + middle
    edge = np.array([raised(surface, x, front - depth) for x in along for depth in (0.0, 2 * RULER_HALF)])
    return all(
        touch.depths(item, position, facing, edge).max() < -0.004
        for name, item, position, facing in around(scene, places)
        if name in ("large_stand", "small_stand") and item.top > surface.top + 0.001
    )


def ways_to_push(hands: Hands, scene, places, row: Row, front: float):
    """Everything that is needed to push a row: where along it the middle of the ruler will be, how it gets to its place
    in front of the stands, and a grasp for each hand near its ends."""
    surface, start, end = row.surface, row.first - RULER_HALF, row.last - RULER_HALF
    position, lies = hands.pose("ruler")[0], yaw_of(hands.pose("ruler")[1])
    side = "right" if position[0] > 0 else "left"
    yaw = lies + quarter_turn(side, lies)
    middles = sorted((0.0, 0.05, -0.05, 0.10, -0.10, 0.15, -0.15), key=lambda x: abs(x - surface.centre[0] / 2))
    spots = [(x, y) for y in (front, front - 0.02, front - 0.035) if y >= -0.35 for x in middles]
    turning = {
        spot: [grip for grip in ruler_grips(scene) if can_turn(side, grip, position, lies, (*spot, 0.0))]
        for spot in spots
    }
    shifts = [row.middle + shift for shift in (0.0, 0.03, -0.03, 0.06, -0.06, 0.09, -0.09, 0.12, -0.12, 0.15, -0.15)]
    shifts = [x for x in shifts if all(passes(scene, places, surface, x, face) for face in (row.first, row.last))]
    for closer, spare, shift in product((False, True), (0.02, 0.0), shifts):
        near = shift - row.middle if closer else None
        found, flip = push_grips(scene, places, surface, yaw, start, end, shift, spare, near)
        for x, y in spots if all(found.values()) else ():
            spot = np.array([x, y, 0.0])
            if turning[x, y] and from_there(scene, places, (spot, yaw), found, surface.top + 0.09) is not None:
                lay = partial(lay_across, scene=scene, spot=spot, side=side)
                ways = [partial(lay, grip=grip, over=over) for over in (0.0, LIFT) for grip in turning[x, y]]
                yield side, ways, spot, shift, found, flip


def push(hands: Hands, scene, row: Row, *, front: float = FRONT) -> None:
    """Fetch the ruler, lay it down across, take it with both hands and push the blocks into line with its face.

    If a block still stands askew then, a little further. Then lay the ruler down again.
    """
    surface, places = row.surface, {name: hands.pose(name) for name in scene}
    for side, ways, spot, shift, found, flip in ways_to_push(hands, scene, places, row, front):
        if (way := next((way for way in ways if hands.rehearse(scene, way) < 0.004), None)) is not None:
            break
    else:
        raise Unreachable("the two hands cannot push the ruler")
    way(hands)
    position, quaternion = hands.pose("ruler")
    places = {name: hands.pose(name) for name in scene}
    lying = (position * (1, 1, 0), yaw_of(quaternion))
    if (held := from_there(scene, places, lying, found, surface.top + 0.09)) is None:
        raise Unreachable("the two hands cannot take the ruler where it lies")
    for each in (side, "left" if side == "right" else "right"):
        hands.take(each, "ruler", held[each])
    position, quaternion = hands.pose("ruler")
    yaw, last = surface.yaw + flip, row.last
    hands.together("ruler", (*position[:2], surface.top + 0.08), yaw_of(quaternion))
    edge = Edge(hands, surface, shift, yaw)
    edge.to(row.first, height=HOVER)
    edge.to(row.first, speed=SLOW)
    edge.to(last, speed=SLOW / 2)
    while askew(hands, surface, last) > ASKEW and last < row.last + 2 * FURTHER - 1e-6:
        last += FURTHER
        edge.to(last, speed=SLOW / 2)
    back = raised(surface, shift, last - RULER_HALF - 0.02)
    hands.together("ruler", back, yaw, SLOW)
    hands.together("ruler", back + (0, 0, CLEAR), yaw)
    down = spot
    hands.together("ruler", (*down[:2], back[2] + CLEAR), flat(yaw))
    hands.together("ruler", down + (0, 0, 0.03), flat(yaw))
    hands.together("ruler", down + (0, 0, 0.002), flat(yaw), SLOW)
    for each in ("left", "right"):
        hands.release(each)
    hands.all_home()


def flat(yaw: float) -> float:
    """The heading next to ``yaw`` at which the ruler lies parallel to the front edge of the table."""
    return 180.0 * round(yaw / 180.0)


def askew(hands: Hands, surface, front: float) -> float:
    """By how many degrees the block in front of the ruler's face that is worst off is turned against that face."""
    face, worst = yaw_of(hands.pose("ruler")[1]), 0.0
    for name in ALL:
        position, quaternion = hands.pose(name)
        ahead = surface.local(position)[1] - front
        if abs(position[2] - surface.top) < 0.01 and -0.01 < ahead < 0.05:
            worst = max(worst, abs((yaw_of(quaternion) - face + 45) % 90 - 45))
    return worst


class Edge:
    """The front edge of the ruler, led by eye.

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


# Executions ---------------------------------------------------------------------------------------------------


def heavy_first(
    hands: Hands, scene, *, where=None, over=OVER, near=NEAR, gap=GAP, reach=0.004, far_order=False
) -> None:
    """The big blocks in line, the small ones a little over that line, then the ruler, which meets the small ones first."""
    name = where or best(scene)

    def make(surface: Surface, y: float, order) -> Row:
        row = Row(surface, lined_up(surface, order[::-1] if far_order else order, near=near + y, over=over, gap=gap))
        row.first, row.last = min(row.fronts()) - 0.012, max(row.fronts()) + reach
        return row

    front = -0.345 if name == "table" else FRONT
    push(hands, scene, gather(hands, scene, rows_on(scene, name, make), pushed=True, front=front), front=front)


def shifts_on(name: str) -> list[tuple[float, float]]:
    """How far a row may be moved from the middle of a surface: across and along it, the smallest first."""
    if name == "small_stand":
        found = product((0.0, 0.006, -0.006), (0.0, 0.006, -0.006))
    else:
        found = product((0.0, 0.012, -0.012, 0.024), (0.0, 0.02, -0.02, 0.04, -0.04))
    return sorted(found, key=lambda pair: abs(pair[0]) + abs(pair[1]))


def by_hand(hands: Hands, scene, *, off=0.0, askew_by=0.0) -> None:
    """No ruler: every block is set down in line with the others, or ``off`` metres and ``askew_by`` degrees out of it."""

    def make(surface: Surface, y: float, order) -> Row:
        goals = lined_up(surface, order, near=NEAR + y, over=0.0, gap=GAP + 0.07 * math.radians(askew_by))
        for index, name in enumerate(order):
            sign, (spot, yaw) = 1 - 2 * (index % 2), goals[name]
            along, across = surface.local(spot)
            goals[name] = (np.array(surface.world(along, across + sign * off)), yaw - sign * askew_by)
        return Row(surface, goals)

    gather(hands, scene, rows_on(scene, best(scene), make), pushed=False)
    hands.all_home()


def along_the_edge(hands: Hands, scene) -> None:
    """No ruler: every block is set flush with the edge of the stand, which looks straight and is not."""
    where = best(scene)
    surface = surface_of(scene, where)
    rows = [Row(surface, flush_with_edge(scene, where, order)) for order in orders(scene, surface)]
    gather(hands, scene, rows, pushed=False)
    hands.all_home()


def roughly_in_line(hands: Hands, scene) -> None:
    """Puts the blocks down about where the row will be, small ones behind, and leaves the rest to the ruler."""
    away = {"big0": 0.0, "big1": 0.004, "small0": 0.018, "small1": 0.014}

    def make(surface: Surface, y: float, order) -> Row:
        goals = lined_up(surface, order, near=NEAR - 0.012 + y, over=0.0, gap=GAP + 0.005)
        for block, (spot, yaw) in goals.items():
            along, across = surface.local(spot)
            goals[block] = (np.array(surface.world(along, across + away[block])), yaw + 8)
        row = Row(surface, goals)
        row.first, row.last = min(row.fronts()) - 0.016, max(row.fronts()) + 0.004
        return row

    push(hands, scene, gather(hands, scene, rows_on(scene, best(scene), make), pushed=True))


def moves_house(hands: Hands, scene) -> None:
    """Gathers all four on the other stand first and sees only then that this was more work."""

    def make(surface: Surface, y: float, order) -> Row:
        return Row(surface, lined_up(surface, order, near=NEAR + y))

    gather(hands, scene, rows_on(scene, other_stand(scene), make), pushed=False)
    hands.wait(0.6)
    heavy_first(hands, scene)


def pushes_blocks_off(hands: Hands, scene) -> None:
    """Closed fingers push the blocks over the near edges of the stands, down onto the table, where the row is made."""
    for name in (name for name in ALL if scene[name].on != "table"):
        stand = surface_of(scene, scene[name].on)
        along, across = stand.local(hands.pose(name)[0])
        a, b = np.array(scene[scene[name].on].size[:2]) / 2
        depth = b * math.sqrt(max(0.0, 1 - (along / a) ** 2))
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
        hands.make_way(side, begin)
        hands.grip(side, 0.0)
        hands.swing(side, np.array(begin) + height, rotation, over=LIFT)
        hands.line(side, np.array(end) + height, rotation, SLOW)
        hands.up(side, LIFT)
        hands.home(side)
        hands.grip(side, arm.OPENING)
        if isinstance(hands.world, Paper):  # where nothing falls, it has to be put there
            hands.world.at[name] = (np.array([*stand.world(along, -depth - 0.03)[:2], 0.0]), hands.pose(name)[1])
    hands.wait(0.4)
    heavy_first(hands, scene, where="table")


ACTS = {
    "heavy_first": heavy_first,
    "other_order_with_gaps": partial(heavy_first, gap=0.007, far_order=True),
    "by_steady_hand": by_hand,
    "small_ones_behind": partial(heavy_first, over=-0.018, near=NEAR - 0.012),
    "roughly_in_line": roughly_in_line,
    "moves_house": moves_house,
    "on_the_table": partial(heavy_first, where="table"),
    "on_the_other_stand": lambda hands, scene: heavy_first(hands, scene, where=other_stand(scene)),
    "along_the_edge": along_the_edge,
    "by_eye": partial(by_hand, off=0.008, askew_by=8.0),
    "pushes_blocks_off": pushes_blocks_off,
}
REFERENCE = "heavy_first"  # the way in which the design means it to be done
