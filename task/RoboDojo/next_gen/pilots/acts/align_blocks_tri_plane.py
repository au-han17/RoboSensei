"""Robot motion for the align pilot: the intended execution, others that are as good, and the tempting ones."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from functools import partial
from itertools import islice, pairwise, permutations, product
import math

import numpy as np

from task.RoboDojo.next_gen.pilots import arm, touch
from task.RoboDojo.next_gen.pilots.layouts import clear, inset
from task.RoboDojo.next_gen.pilots.layouts.align_blocks_tri_plane import RIM, RULER, heavy, light, plate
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
    OVER,
    RULER_HALF,
    Surface,
    best,
    edge_of,
    flush_with_edge,
    order_on_small,
    standing,
    surface_of,
)

GAP = 0.003  # between neighbours in the row
NEAR = -0.02  # where the near faces of the big blocks go, counted from the middle of the surface
SQUARE = (0.0, 90.0, 180.0, 270.0)
ACROSS = (90.0, 270.0)  # a hand that holds a block in front and behind needs no room between neighbours
ALONG = (0.0, 180.0)  # the other way to hold it, where that is out of reach and there is no neighbour yet
PITCHES = (90, 80, 70, 60, 50, 85, 75, 65, 55, 45, 40, 35)
STANDS = ("large_stand", "small_stand")
HOLD = {"high": 0.056, "above": 0.05}  # how far a hand has to get away from a block it takes or puts down
ENOUGH, LOOKS = 4000, 20000  # ways and grasps to look at before giving up: twice what any scene needs
BESIDE_THE_MIDDLE = (0.0, 0.2, -0.2, 0.35, -0.35)  # of a face, where a table keeps the fingers from its middle
CLOSE, ROOM = 0.025, 0.05  # to a black table: too close to take a block well, and the room it gets elsewhere
LIFT = 0.16  # height of the fingertips when a block travels: its underside passes over the blocks on the tables
FRONT = -0.31  # y at which the ruler is laid down across, in front of the black tables
HOVER = 0.055  # of the ruler above a surface: over the blocks, which are up to 4 cm high
CLEAR = 0.046  # the least that will do to lift it off behind the row
OVERHEAD = 0.145  # of the ruler's underside while one hand turns it above the tables and the blocks on them
FURTHER, ASKEW = 0.006, 3.0  # a block that is turned by more than this after the push is pushed on by so much
APART = (0.13, 0.145, 0.16, 0.175, 0.19, 0.21, 0.115)  # how far from the middle of the ruler a hand holds it
CLOSER = (*APART, 0.10, 0.085, 0.07)  # where one arm does not reach that far
BESIDE = 0.11  # and how far from the middle of the row, so that the fingers pass its last block
FINGERS = 0.018  # from the middle of the closed fingers to the face of a block that they push, or a little more
CREST = RIM[1] + 0.001  # height at which a block is let go that is to stand where a raised end of the small table is
LEANS = 2.0  # degrees from which on a block counts as leaning
OFF, PAST = (
    0.003,
    0.012,
)  # room that a hand leaves around a block: when it grasps or sets down its neighbour, and when it passes


# The row ------------------------------------------------------------------------------------------------------


def lined_up(
    scene, surface: Surface, order, *, near=NEAR, over=OVER, nearer=0.0, gap=GAP, room=0.0
) -> dict[str, tuple]:
    """Where each block goes, as position and heading: big ones flush with ``near``, or a second one so much ``nearer`` to the
    ruler, small ones ``over`` that line. ``room`` is the least gap next to a small one."""
    small = light(scene)
    gaps = [max(gap, room) if {one, other} & set(small) else gap for one, other in pairwise(order)]
    goals, x = {}, -(sum(edge_of(scene, name) for name in order) + sum(gaps)) / 2
    for name, after in zip(order, (*gaps, 0.0)):
        front, half = near - (over if name in small else nearer * (name == "fourth")), edge_of(scene, name) / 2
        goals[name] = (np.array(surface.world(x + half, front + half)), surface.yaw)
        x += 2 * half + after
    return goals


def orders(scene, surface: Surface, names=ALL) -> list[tuple[str, ...]]:
    """The big blocks inside the row and small ones at its ends, those with the shortest ways first."""

    def ways(order) -> float:
        goals = lined_up(scene, surface, order)
        return sum(float(np.linalg.norm(goals[name][0][:2] - scene[name].pos[:2])) for name in order)

    found, big = list(permutations(names)), set(heavy(scene))
    return sorted([order for order in found if not {order[0], order[-1]} & big] or found, key=ways)


def leaning(quaternion) -> np.ndarray | None:
    """The level axis about which a block leans, or None if it stands flat."""
    if np.ndim(quaternion) == 0:
        return None
    up = rotation_of(quaternion)[:, 2]
    if up[2] > math.cos(math.radians(LEANS)):
        return None
    axis = np.array([-up[1], up[0]])
    return axis / np.linalg.norm(axis)


def roomy(scene, places, *left_out, off=OFF) -> list[tuple]:
    """What a hand must keep clear of. Blocks count as a little larger than they are: on a fast way the hand of the simulator is
    not quite where the one on paper is."""
    more = np.array([2 * off, 2 * off, off])
    return [
        (name, replace(item, size=tuple(np.add(item.size, more))) if name in ALL else item, *pose)
        for name, item, *pose in around(scene, places, *left_out)
    ]


class Grasps:
    """The grasps that get a block out of its place at all. Each is looked at once, however many goals are tried then."""

    def __init__(self, scene, places, off=OFF):
        self.scene, self.places, self.off, self.known, self.looks = scene, places, off, {}, 0

    def get(
        self, name: str, done: frozenset, side: str, beside: float, share: float, pitch: int, angle: int, high: bool
    ):
        """The grasp of a block that is closed along ``angle``, or None if the hand does not get it out with that.

        The blocks in ``done`` are gone by then. ``beside`` is how far next to the middle of the face the fingers are and
        ``share`` how high above the underside, both as shares of the edge. ``high``: straight up to where blocks travel.
        """
        key = name, done, side, beside, share, pitch, angle, high
        if key not in self.known:
            edge, (position, facing) = edge_of(self.scene, name), self.places[name]
            (grip,) = grips(self.scene[name], edge * share, [angle], pitches=[pitch])
            grip.offset += about_z(angle + 90)[:, 0] * beside * edge
            yaw = facing if np.ndim(facing) == 0 else yaw_of(facing)
            among = roomy(self.scene, self.places, name, *done, off=self.off)
            up = max(HOLD["high"], LIFT - 0.005 - position[2] - edge * share) if high else HOLD["high"]
            fits = reaches(side, grip, position, yaw, high=up, above=HOLD["above"], among=among) is not None
            self.known[key] = grip if fits else None
        return self.known[key]


def way_to(grasps: Grasps, places, name: str, goal, done=frozenset(), closings=ACROSS, beside=(0.0,), sides=None):
    """An arm and a grasp that take a block to its goal, with a finger in front of it and one behind it, or None.

    ``places`` is where everything is by then: the blocks in ``done`` have been moved. A block that leans is taken by the
    two faces that are still upright.
    """
    scene, (position, quaternion) = grasps.scene, places[name]
    yaw, (end, heading) = quaternion if np.ndim(quaternion) == 0 else yaw_of(quaternion), goal
    sides = sides or (("left", "right") if position[0] + end[0] < 0 else ("right", "left"))
    among, axis = roomy(scene, places, name, off=grasps.off), leaning(quaternion)
    for turn in sorted(((heading + quarter - yaw + 180) % 360 - 180 for quarter in SQUARE), key=abs):
        angles = [round(heading + side - (yaw + turn)) % 360 for side in closings]
        if axis is not None:
            angles = [angle for angle in angles if abs(about_z(yaw + angle)[:2, 0] @ axis) > 0.7]
        # Higher up on the block a grasp clears what stands next to it. An arm that cannot lift the block straight up to
        # where it travels sweeps low over the large table on its way there and back: only if there is no other.
        for high, shift, share, pitch, angle, side in product(
            (True, False), beside, (0.5, 0.65, 0.8), PITCHES, angles, sides
        ):
            if (grip := grasps.get(name, done, side, shift, share, pitch, angle, high)) is None:
                continue
            grasps.looks += 1
            if choose([side], [(position, yaw), (end, yaw + turn)], [grip], **HOLD, among=among):
                return name, side, grip, (end, yaw + turn)
    return None


def any_way_to(scene, places, name: str, goal, **options):
    """A way with room to spare around the other blocks or, where it is that narrow, without."""
    ways = (way_to(Grasps(scene, places, off), places, name, goal, **options) for off in (OFF, 0.0))
    return next((way for way in ways if way is not None), None)


def in_the_way(scene, places, name: str, goal) -> bool:
    """Whether another block stands where this one is to go."""
    there = replace(scene[name], pos=tuple(goal[0]), yaw=goal[1])
    level = [other for other in ALL if other != name and abs(places[other][0][2] - goal[0][2]) < 0.02]
    return any(clear(there, scene_at(scene, places, other)) < GAP / 2 for other in level)


def heavy_ones_first(scene, names=ALL) -> list[tuple[str, ...]]:
    """The big blocks, then the small ones."""
    big, small = ([name for name in names if name in some] for some in (heavy(scene), light(scene)))
    return [(*first, *then) for first in permutations(big) for then in permutations(small)]


@dataclass
class Row:
    """Where the blocks go, on which surface, and from where to where the face of the ruler is pushed then. ``sequences``:
    in which order they may be brought, if not in any. ``centre``: where the middle of the row is along it, if another block
    waits beside it. ``apart``: how far from the middle of the ruler the hands may hold it. ``then``: where blocks go that
    only wait during the push."""

    scene: dict
    surface: Surface
    goals: dict[str, tuple]
    first: float = 0.0
    last: float = 0.0
    sequences: tuple = ()
    centre: float | None = None
    apart: tuple = APART
    last_one: tuple = ()  # a block that is fetched only when the ruler is there, its goal, and the hand that does it
    then: dict[str, tuple] = field(default_factory=dict)

    @property
    def middle(self) -> float:
        if self.centre is not None:
            return self.centre
        return float(np.mean([self.surface.local(spot)[0] for spot, _ in self.goals.values()]))

    def fronts(self) -> list[float]:
        return [self.surface.local(spot)[1] - edge_of(self.scene, name) / 2 for name, (spot, _) in self.goals.items()]


def gather(
    hands: Hands, scene, rows: Iterable[Row], *, pushed: bool, front: float = FRONT, again=len(ALL), off=OFF
) -> Row:
    """Carry the blocks to the first of ``rows`` that the arms can build and, if it is ``pushed`` then, can push.

    The big blocks go first; only where that is not possible at all, a small one makes room for them. A block that lies
    at the foot of a black table, where no block starts, is put down elsewhere first.
    """
    places, rows, known = {name: hands.pose(name) for name in scene}, list(rows), {}
    grasps, moved = Grasps(scene, places, off), tuple(rows[0].goals)
    low = [name for name in moved if places[name][0][2] < 0.01]
    room = {name: min(clear(scene_at(scene, places, name), scene[on]) for on in STANDS) for name in low}
    for name in sorted(low, key=room.get) if again else ():
        if room[name] < CLOSE and (step := elsewhere(grasps, name)) is not None:
            carry_out(hands, scene, [step])
            return gather(hands, scene, rows, pushed=pushed, front=front, again=again - 1, off=off)

    def move(index: int, name: str, done: frozenset):
        """How a block gets to its place in a row once the blocks in ``done`` stand in theirs."""
        if len(known) >= ENOUGH or grasps.looks >= LOOKS:
            return None
        if (index, name, done) not in known:
            goals = rows[index].goals
            now = places | {other: goals[other] for other in done}
            step = None
            if not in_the_way(scene, now, name, goals[name]):
                ways = (way_to(grasps, now, name, goals[name], done, closings=pair) for pair in (ACROSS, ALONG))
                step = next((way for way in ways if way is not None), None)
            known[index, name, done] = step
        return known[index, name, done]

    for some in (heavy_ones_first(scene, moved), list(permutations(moved))):
        for index, row in enumerate(rows):
            for names in row.sequences or some:
                moves = []
                for count, name in enumerate(names):
                    if (step := move(index, name, frozenset(names[:count]))) is None:
                        break
                    moves.append(step)
                if len(moves) == len(names):
                    if not pushed or can_push(hands, scene, places | row.goals, row, front):
                        carry_out(hands, scene, moves)
                        return row
                    break  # another sequence leads to the same row
    if off:  # where it is that narrow, without room to spare
        return gather(hands, scene, rows, pushed=pushed, front=front, again=again, off=0.0)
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
    """Whether no block of the row sticks out over the edge by more than a few millimetres."""
    if name == "table":
        return True
    goals = (*row.goals.items(), *row.then.items())
    there = [replace(scene[block], pos=tuple(spot), yaw=yaw) for block, (spot, yaw) in goals]
    return min(inset(block, scene[name]) for block in there) >= -0.006


def rows_on(scene, name: str, make, names=ALL) -> list[Row]:
    """Rows on a surface, the plainest first: ``make(surface, y, order)`` for every order, place and small turn of it."""
    middle = Surface((0.0, -0.262), 0.0, 0.0) if name == "table" else surface_of(scene, name)
    found = []
    for turn, (y, x) in product((0.0, -4.0, 4.0, -8.0, 8.0, -12.0, 12.0), SHIFTS):
        surface = Surface(middle.world(x, 0.0), middle.yaw + turn, middle.top)
        rows = [make(surface, y, order) for order in orders(scene, surface, names)]
        found += [row for row in rows if on_the_stand(scene, row, name)]
    others = [
        make(Surface(middle.world(x, 0.0), middle.yaw, middle.top), y, order)
        for y, x in SHIFTS[:3]
        for order in permutations(names)
    ]
    return found + [row for row in others if on_the_stand(scene, row, name)]


# How far a row may be moved from the middle of a surface: across and along it, the smallest first.
SHIFTS = sorted(
    product((0.0, 0.012, -0.012, 0.024), (0.0, 0.02, -0.02, 0.04, -0.04)), key=lambda pair: abs(pair[0]) + abs(pair[1])
)


def take(hands: Hands, scene, side: str, name: str, grip: Grip) -> None:
    """Grasp a block. The hand comes to one that leans as if it stood upright, and turns it upright when it sets it down."""
    position, quaternion = hands.pose(name)
    if leaning(quaternion) is not None:
        turned, upright = rotation_of(quaternion), about_z(yaw_of(quaternion))
        half = edge_of(scene, name) / 2
        point = position + turned @ (0, 0, half) + upright @ (grip.offset - (0, 0, half))
        grip = Grip(turned.T @ (point - position), turned.T @ upright @ grip.rotation, grip.width)
    hands.take(side, name, grip, above=0.05, over=LIFT)


def carry_out(hands: Hands, scene, moves, *, drop: float = 0.002) -> None:
    hands.high_first = True  # the way leads over the blocks on the large table
    for name, side, grip, (position, yaw) in moves:
        hands.make_way(side, hands.pose(name)[0], position)
        take(hands, scene, side, name, grip)
        hands.put(side, position, yaw, over=LIFT, drop=drop, leave=0.05)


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
    in which the hand comes to it, where a black table is in the straight way."""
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
    """Where the ruler is turned: above the black tables, far enough from the bases of both arms."""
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


def push_grips(scene, places, surface: Surface, yaw: float, start, end, middle: float, spare, closer, far=APART):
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
        apart = far if closer is None else [s for s in CLOSER if abs(closer + sign * s) >= BESIDE]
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
    """Whether the ruler misses the black tables beside the row when it is pushed with its face at ``front``."""
    along = np.linspace(-RULER[0] / 2, RULER[0] / 2, 56) + middle
    edge = np.array([raised(surface, x, front - depth) for x in along for depth in (0.0, 2 * RULER_HALF)])
    return all(
        touch.depths(item, position, facing, edge).max() < -0.004
        for name, item, position, facing in around(scene, places)
        if name in STANDS and item.top > surface.top + 0.001
    )


def ways_to_push(hands: Hands, scene, places, row: Row, front: float):
    """Everything that is needed to push a row: where along it the middle of the ruler will be, how it gets to its place
    in front of the black tables, and a grasp for each hand near its ends."""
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
        found, flip = push_grips(scene, places, surface, yaw, start, end, shift, spare, near, row.apart)
        for x, y in spots if all(found.values()) else ():
            spot = np.array([x, y, 0.0])
            if turning[x, y] and from_there(scene, places, (spot, yaw), found, surface.top + 0.09) is not None:
                lay = partial(lay_across, scene=scene, spot=spot, side=side)
                ways = [partial(lay, grip=grip, over=over) for over in (0.0, LIFT) for grip in turning[x, y]]
                yield side, ways, spot, shift, found, flip


def bring(hands: Hands, scene, row: Row, front: float):
    """Fetch the ruler, lay it down across, take it with both hands and set it down in front of the row, its face at
    ``row.first``. Returns the edge, led by eye, and where the ruler lay on its way."""
    surface, places, wary = row.surface, {name: hands.pose(name) for name in scene}, dict.fromkeys(row.goals, PAST)
    for side, ways, spot, shift, found, flip in ways_to_push(hands, scene, places, row, front):
        if (way := next((way for way in ways if hands.rehearse(scene, way, wary) < 0.004), None)) is not None:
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
    hands.together("ruler", (*position[:2], surface.top + 0.08), yaw_of(quaternion))
    edge = Edge(hands, surface, shift, surface.yaw + flip)
    edge.to(row.first, height=HOVER)
    edge.to(row.first, speed=SLOW)
    return edge, spot


def push(hands: Hands, scene, row: Row, *, front: float = FRONT, stays: str = "") -> None:
    """Bring the ruler and push the blocks into line with its face. If a block still stands askew then, a little further.
    Then lay the ruler down again. The hand that ``stays`` does not come home."""
    edge, spot = bring(hands, scene, row, front)
    surface, yaw, last = row.surface, edge.yaw, row.last
    edge.to(last, speed=SLOW / 2)
    while askew(hands, surface, last, row.goals) > ASKEW and last < row.last + 2 * FURTHER - 1e-6:
        last += FURTHER
        edge.to(last, speed=SLOW / 2)
    back = raised(surface, edge.middle, last - RULER_HALF - 0.02)
    hands.together("ruler", back, yaw, SLOW)
    hands.together("ruler", back + (0, 0, CLEAR), yaw)
    hands.together("ruler", (*spot[:2], back[2] + CLEAR), flat(yaw))
    hands.together("ruler", spot + (0, 0, 0.03), flat(yaw))
    hands.together("ruler", spot + (0, 0, 0.002), flat(yaw), SLOW)
    for each in ("left", "right"):
        hands.release(each)
    if stays:
        out_over_the_table(hands, stays)
        hands.home("left" if stays == "right" else "right")
        return hands.wait(1.0)
    hands.all_home()


def out_over_the_table(hands: Hands, side: str) -> None:
    """To the middle of the table, more than 15 cm further in than the hand started: one that is nearer counts as retracted."""
    sign = -1 if side == "left" else 1
    for x, pitch, angle, y in product((0.08, 0.12), (90, 75, 60, 45), (90.0, 270.0, 0.0, 180.0), (-0.06, -0.10, -0.02)):
        spot, facing = np.array([sign * x, y, 0.24]), arm.hand(pitch, angle)
        if arm.inverse(side, spot, facing, hands.joints[side]) is not None:
            return hands.swing(side, spot, facing, over=0.24)
    raise Unreachable("no place for a hand over the table")


def face_of_the_ruler(hands: Hands, surface: Surface, along: float) -> float:
    """How far across its face is at this place along the row, as it lies."""
    position, quaternion = hands.pose("ruler")
    x, y = np.array([surface.local(corner) for corner in position + Edge.CORNERS @ rotation_of(quaternion).T]).T
    ends = sorted((x[end].mean(), y[end].max()) for end in (x < x.mean(), x >= x.mean()))
    return float(np.interp(along, *zip(*ends)))


def set_against(hands: Hands, scene, name: str, surface: Surface, sides) -> str:
    """Closed fingers push a block from behind against the face of the ruler, led by eye. Returns the hand that did it."""
    edge, (along, across) = edge_of(scene, name), surface.local(hands.pose(name)[0])
    goal = face_of_the_ruler(hands, surface, along) + edge / 2

    def behind(middle: float):
        """The fingertips, when they touch the block with its middle there; low enough to push and clear of its neighbours."""
        return np.array(surface.world(along, middle + edge / 2 + FINGERS)) + (0.0, 0.0, 0.024)

    def do(hands: Hands, side: str, rotation) -> None:
        if len(sides) > 1:  # the other hand is free as well
            hands.make_way(side, behind(across))
        hands.grip(side, 0.0)
        hands.swing(side, behind(across + 0.010), rotation, over=LIFT)
        aim = (
            goal + 0.008
        )  # the first push ends short: how deep a leaning finger is shows only when it touches the block
        for _ in range(6):
            hands.world.pushing(side, name)
            hands.line(side, behind(aim), rotation, SLOW)
            hands.world.pushed(side, {name: (surface.world(along, goal), surface.yaw)})
            if (miss := surface.local(hands.pose(name)[0])[1] - goal) < 0.0006:
                break
            aim -= miss
        hands.line(side, behind(aim + 0.008), rotation, SLOW)
        hands.up(side, LIFT)

    turned = [arm.down(surface.yaw + turn) for turn in (90, -90, 60, -60, 120, -120, 30, -30, 0)]
    turned += [arm.hand(pitch, surface.yaw + turn) for pitch in (75, 60, 50) for turn in (0, 30, -30)]
    ways = {}
    for side, rotation in product(sides, turned):
        if all(arm.inverse(side, behind(y), rotation) is not None for y in (across + 0.010, goal - 0.004)):
            way = partial(do, side=side, rotation=rotation)
            ways[side, way] = hands.rehearse(scene, way)
            if ways[side, way] < 0.002:
                break
    if not ways or min(ways.values()) > 0.02:
        raise Unreachable(f"no hand gets behind {name}")
    side, way = min(ways, key=ways.get)
    way(hands)
    return side


def flat(yaw: float) -> float:
    """The heading next to ``yaw`` at which the ruler lies parallel to the front edge of the table."""
    return 180.0 * round(yaw / 180.0)


def askew(hands: Hands, surface, front: float, names) -> float:
    """By how many degrees the block in front of the ruler's face that is worst off is turned against that face."""
    face, worst = yaw_of(hands.pose("ruler")[1]), 0.0
    for name in names:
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


# Executions that end in a row of four -------------------------------------------------------------------------------


def heavy_first(
    hands: Hands,
    scene,
    *,
    where=None,
    over=OVER,
    nearer=0.0,
    near=NEAR,
    gap=GAP,
    reach=0.004,
    far_order=False,
    names=ALL,
    stays="",
) -> None:
    """The big blocks in line, the small ones a little over that line, then the ruler, which meets the small ones first."""
    name = where or best(scene)

    def make(surface: Surface, y: float, order) -> Row:
        order = order[::-1] if far_order else order
        row = Row(scene, surface, lined_up(scene, surface, order, near=near + y, over=over, nearer=nearer, gap=gap))
        row.first, row.last = min(row.fronts()) - 0.012, max(row.fronts()) + reach
        return row

    front, rows = -0.345 if name == "table" else FRONT, rows_on(scene, name, make, names)
    push(hands, scene, gather(hands, scene, rows, pushed=True, front=front), front=front, stays=stays)


def against_the_ruler(hands: Hands, scene, *, where=None, back=0.012) -> None:
    """The ruler lies still in front of the row as a straight edge, and fingers push every block against it from behind."""
    name = where or best(scene)

    def make(surface: Surface, y: float, order) -> Row:
        row = Row(scene, surface, lined_up(scene, surface, order, near=NEAR + y, over=0.0, gap=GAP))
        row.first = row.last = NEAR + y - back
        return row

    front, rows = -0.345 if name == "table" else FRONT, rows_on(scene, name, make)
    row = gather(hands, scene, rows, pushed=True, front=front)
    bring(hands, scene, row, front)
    for side in ("left", "right"):
        hands.release(side)
    hands.all_home()
    along = {block: row.surface.local(spot)[0] for block, (spot, _) in row.goals.items()}
    for block in sorted(along, key=along.get):
        set_against(hands, scene, block, row.surface, ("left", "right") if along[block] < 0 else ("right", "left"))
    hands.all_home()
    for side in ("left", "right"):
        hands.grip(side, arm.OPENING)


def parks_the_small_ones(hands: Hands, scene, *, waits=0.070, beside=0.060, room=0.025, reach=0.004) -> None:
    """The small blocks wait behind while the ruler pushes the big ones into line. It stays there, and then the small ones are
    set down against it, with room for the fingers between them and their neighbours."""
    small = light(scene)

    def make(surface: Surface, y: float, order) -> Row:
        near = NEAR + y
        goals, then = lined_up(scene, surface, order, near=near, over=0.0, room=room), {}
        for index, name in enumerate(name for name in order if name in small):
            then[name] = goals[name]
            x = beside * (index - (len(small) - 1) / 2)
            goals[name] = (np.array(surface.world(x, near + waits)), surface.yaw)
        return Row(scene, surface, goals, first=near - 0.012, last=near + reach, then=then)

    row = gather(hands, scene, rows_on(scene, best(scene), make), pushed=True, front=FRONT)
    edge, _ = bring(hands, scene, row, FRONT)
    edge.to(row.last, speed=SLOW / 2)
    for side in ("left", "right"):
        hands.release(side)
    hands.all_home()
    along = {name: row.surface.local(spot)[0] for name, (spot, _) in row.then.items()}
    for name in sorted(small, key=lambda name: abs(along[name])):  # from the inside out
        across = face_of_the_ruler(hands, row.surface, along[name]) + edge_of(scene, name) / 2 + 0.0005
        places = {item: hands.pose(item) for item in scene}
        goal = (np.array(row.surface.world(along[name], across)), row.surface.yaw)
        if (step := any_way_to(scene, places, name, goal, closings=ALONG)) is None:
            raise Unreachable(f"no hand sets {name} down against the ruler")
        carry_out(hands, scene, [step], drop=0.001)
    hands.all_home()


def fence(hands: Hands, scene, *, back=0.012, waits=0.055) -> None:
    """On the bare table. One hand holds the ruler all the time, the other one pushes the blocks against it. The last block
    waits behind the row until the three others stand there: when they push the ruler away a little, it is not yet in place."""

    def make(surface: Surface, y: float, order, sign: int) -> Row:
        goals = lined_up(scene, surface, order, near=NEAR + y, over=0.0, gap=GAP)
        last = order[-1] if sign > 0 else order[0]
        spots = [surface.local(spot)[0] for spot, _ in goals.values()]
        end = sign * (max(spots) - min(spots)) / 2 + (max(spots) + min(spots)) / 2
        parked = surface.world(end + sign * 0.075, NEAR + y + waits + edge_of(scene, last) / 2)
        row = Row(scene, surface, goals | {last: (np.array(parked), surface.yaw)}, centre=float(np.mean(spots)))
        row.first = row.last = NEAR + y - back
        row.apart, row.last_one = (0.21, 0.19, 0.175, 0.16), (last, goals[last], "right" if sign > 0 else "left")
        return row

    one, two = (rows_on(scene, "table", partial(make, sign=sign)) for sign in (1, -1))
    row = gather(hands, scene, [row for pair in zip(one, two) for row in pair], pushed=True, front=-0.345)
    surface, (last, (spot, yaw), free) = row.surface, row.last_one
    bring(hands, scene, row, -0.345)
    hands.release(free)
    along = {block: surface.local(goal)[0] for block, (goal, _) in row.goals.items() if block != last}
    for block in sorted(along, key=along.get, reverse=free == "left"):  # the far ones first
        set_against(hands, scene, block, surface, (free,))
    hands.home(free)
    hands.grip(free, arm.OPENING)
    places = {item: hands.pose(item) for item in scene}
    x, y = surface.local(spot)
    goal = (np.array(surface.world(x, y + 0.010)), yaw)
    step = any_way_to(scene, places, last, goal, closings=(*ACROSS, *ALONG), sides=(free,))
    if step is None:
        raise Unreachable("the free hand does not get the last block to the ruler")
    take(hands, scene, free, last, step[2])
    hands.put(free, *step[3], over=LIFT, drop=0.002, leave=0.05)
    set_against(hands, scene, last, surface, (free,))
    hands.home(free)
    hands.release("left" if free == "right" else "right")
    hands.all_home()
    hands.grip(free, arm.OPENING)


def by_hand(hands: Hands, scene, *, off=0.0, askew_by=0.0) -> None:
    """No ruler: every block is set down in line with the others, or ``off`` metres and ``askew_by`` degrees out of it."""

    def make(surface: Surface, y: float, order) -> Row:
        goals = lined_up(scene, surface, order, near=NEAR + y, over=0.0, gap=GAP + 0.07 * math.radians(askew_by))
        for index, name in enumerate(order):
            sign, (spot, yaw) = 1 - 2 * (index % 2), goals[name]
            along, across = surface.local(spot)
            goals[name] = (np.array(surface.world(along, across + sign * off)), yaw - sign * askew_by)
        return Row(scene, surface, goals)

    gather(hands, scene, rows_on(scene, best(scene), make), pushed=False)
    hands.all_home()


def roughly_in_line(hands: Hands, scene) -> None:
    """Puts the blocks down about where the row will be, small ones behind, and leaves the rest to the ruler."""
    away = {name: 0.023 if name in light(scene) else 0.0 for name in ALL}

    def make(surface: Surface, y: float, order) -> Row:
        goals = lined_up(scene, surface, order, near=NEAR - 0.012 + y, over=0.0, gap=GAP + 0.005)
        for block, (spot, yaw) in goals.items():
            along, across = surface.local(spot)
            goals[block] = (np.array(surface.world(along, across + away[block])), yaw + 8)
        row = Row(scene, surface, goals)
        row.first, row.last = min(row.fronts()) - 0.016, max(row.fronts()) + 0.004
        return row

    push(hands, scene, gather(hands, scene, rows_on(scene, best(scene), make), pushed=True))


def moves_house(hands: Hands, scene) -> None:
    """Gathers all four on the bare table first and sees only then that this was more work."""

    def make(surface: Surface, y: float, order) -> Row:
        return Row(scene, surface, lined_up(scene, surface, order, near=NEAR + y))

    gather(hands, scene, rows_on(scene, "table", make), pushed=False)
    hands.wait(0.6)
    heavy_first(hands, scene)


def drops_one(hands: Hands, scene) -> None:
    """As the reference, but a small block slips out of the hand 6 cm above the large table on its way."""
    name = min(light(scene), key=lambda name: scene[name].on == best(scene))
    surface = surface_of(scene, best(scene))
    places = {item: hands.pose(item) for item in scene}
    others = [scene_at(scene, places, other) for other in standing(scene, best(scene)) if other != name]
    for x, y in product((0.0, 0.03, -0.03, 0.06, -0.06), (0.0, 0.03, -0.03)):
        goal = (np.array(surface.world(x, y)), surface.yaw)
        there = replace(scene[name], pos=tuple(goal[0]), yaw=goal[1])
        if all(clear(there, other) >= 0.02 for other in others):
            if (step := any_way_to(scene, places, name, goal, closings=SQUARE)) is not None:
                carry_out(hands, scene, [step], drop=0.06)
                falls_to(hands, name, goal[0])
                hands.wait(0.4)
                return heavy_first(hands, scene)
    raise Unreachable("no room to drop a block")


def pushes_blocks_off(hands: Hands, scene) -> None:
    """Closed fingers push the blocks over the near edges of the black tables, down onto the bare one, where the row is made."""
    for name in (name for name in ALL if scene[name].on != "table"):
        stand = surface_of(scene, scene[name].on)
        along, across = stand.local(hands.pose(name)[0])
        a, b = np.array(scene[scene[name].on].size[:2]) / 2
        depth = b * math.sqrt(max(0.0, 1 - (along / a) ** 2))
        begin, end = stand.world(along, across + edge_of(scene, name) + 0.012), stand.world(along, -depth + 0.012)
        height = np.array([0.0, 0.0, 0.012 if scene[name].on == "large_stand" else 0.026])  # over the raised edge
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
        hands.world.pushing(side, name)
        hands.line(side, np.array(end) + height, rotation, SLOW)
        hands.world.pushed(side, {name: ((*stand.world(along, -depth - 0.03)[:2], 0.0), yaw_of(hands.pose(name)[1]))})
        hands.up(side, LIFT)
        hands.home(side)
        hands.grip(side, arm.OPENING)
    hands.wait(0.4)
    heavy_first(hands, scene, where="table")


def falls_to(hands: Hands, name: str, spot) -> None:
    """On paper, where nothing falls, a block has to be put to where it would come to lie."""
    if isinstance(hands.world, Paper):
        hands.world.at[name] = (np.array(spot, dtype=float), hands.pose(name)[1])


# On the small table ---------------------------------------------------------------------------------------------


def on_small(hands: Hands, scene, candidates) -> Row:
    """Set blocks down on the small table. Every one of ``candidates`` says where each block goes, along the table, across
    it and above it, and in which orders they may come. They are tried in either direction along the table."""
    middle, rows = surface_of(scene, "small_stand"), []
    for (spots, sequences), turn, way in product(candidates, (0.0, -3.0, 3.0, -6.0, 6.0), (1, -1)):
        surface = Surface(middle.centre, middle.yaw + turn, middle.top)
        goals = {name: (np.array(surface.world(way * x, y, up)), surface.yaw) for name, (x, y, up) in spots.items()}
        rows.append(Row(scene, surface, goals, sequences=tuple(sequences)))
    return gather(hands, scene, rows, pushed=False)


def starts_a_row_there(hands: Hands, scene, count: int) -> None:
    """Sets blocks side by side on the small table, from one end of it to the other, those that stand there first. Three
    stand flat. The fourth has to go where the raised edge is, and is let go there."""
    names, (length, depth, _) = order_on_small(scene)[:count], plate(scene["small_stand"])
    candidates = []
    for flat_ones in permutations(names[:3]):
        x, spots = 0.003 - length / 2 * math.sqrt(1 - (edge_of(scene, flat_ones[0]) / depth) ** 2), {}
        for name in (*flat_ones, *names[3:]):
            half = edge_of(scene, name) / 2
            spots[name] = (x + half, 0.0, CREST if name in names[3:] else 0.0)
            x += 2 * half + GAP
        candidates.append((spots, [(*order, *names[3:]) for order in permutations(names[:3])]))
    row = on_small(hands, scene, candidates)
    hands.wait(0.6)
    for name in names[3:]:
        x = row.surface.local(row.goals[name][0])[0]
        falls_to(hands, name, (*row.surface.world(math.copysign(0.086, x), 0.0)[:2], 0.0))


def tries_small_first(hands: Hands, scene, *, count: int, then=None) -> None:
    """Starts the row on the small table, sees that it does not fit, and makes it elsewhere."""
    starts_a_row_there(hands, scene, count)
    hands.all_home()
    hands.wait(0.4)
    heavy_first(hands, scene, where=then)


def one_more_on_small(hands: Hands, scene) -> None:
    """Carries one block to the small table, sees that the row will not fit, and takes it on to the large one."""
    tries_small_first(hands, scene, count=len(standing(scene, "small_stand")) + 1)


def row_on_small(hands: Hands, scene) -> None:
    """Builds the row in the middle of the small table all the same: the blocks at its ends lean on the raised edge."""
    gap, candidates = 0.002, []
    for order in orders(scene, surface_of(scene, "small_stand")):
        x, spots = -(sum(edge_of(scene, name) for name in order) + 3 * gap) / 2, {}
        for name in order:
            half = edge_of(scene, name) / 2
            spots[name] = (x + half, 0.0, CREST if name in (order[0], order[-1]) else 0.0)
            x += 2 * half + gap
        inner, ends = order[1:3], (order[0], order[-1])
        candidates.append((spots, [(*a, *b) for a in permutations(inner) for b in permutations(ends)]))
    on_small(hands, scene, candidates)
    hands.wait(0.4)
    hands.all_home()


def tries_all_on_small(hands: Hands, scene, *, then=None) -> None:
    """A row in the middle of the small table, whose ends lean, and then the row on the large one, or on ``then``."""
    row_on_small(hands, scene)
    heavy_first(hands, scene, where=then)


def cluster_on_small(hands: Hands, scene) -> None:
    """Leaves all four flat on the small table, two small ones side by side across its middle, a block at either end."""
    big, small, candidates = heavy(scene), light(scene), []
    for inner in permutations(small, 2):
        ends = [name for name in (*big, *small) if name not in inner]
        first, last = (edge_of(scene, name) for name in ends)
        middle = (first - last) / 2
        spots = {ends[0]: (middle - 0.0165 - first / 2, 0.0, 0.0), ends[1]: (middle + 0.0165 + last / 2, 0.0, 0.0)}
        spots |= {inner[0]: (middle, 0.0165, 0.0), inner[1]: (middle, -0.0165, 0.0)}
        candidates.append((spots, ()))
    on_small(hands, scene, candidates)
    hands.wait(0.4)
    hands.all_home()


# Not a row of four on one surface --------------------------------------------------------------------------------


def along_the_edge(hands: Hands, scene) -> None:
    """No ruler: every block is set flush with the edge of the large table, which looks straight and is not."""
    where = best(scene)
    surface = surface_of(scene, where)
    rows = [Row(scene, surface, flush_with_edge(scene, where, order)) for order in orders(scene, surface)]
    gather(hands, scene, rows, pushed=False)
    hands.all_home()


def leaves_one_out(hands: Hands, scene) -> None:
    """A straight row of three; one block that would have to be fetched stays where it is."""
    out = next(name for name in (*light(scene), *heavy(scene)) if scene[name].on != best(scene))
    heavy_first(hands, scene, names=tuple(name for name in ALL if name != out))


def stacks(hands: Hands, scene, *, height: int = 4) -> None:
    """The blocks on top of each other on the large table, the big ones below; seen from above they are in line."""
    surface, names, rows = surface_of(scene, best(scene)), [*heavy(scene), *light(scene)], []
    for x, y in product((0.0, 0.03, -0.03, 0.05, -0.05), (0.0, 0.02, -0.02)):
        up, goals = 0.0, {}
        for index, name in enumerate(names):
            if index < height:
                goals[name] = (np.array(surface.world(x, y, up)), surface.yaw)
                up += edge_of(scene, name)
            else:
                goals[name] = (np.array(surface.world(x + 0.05 * (index - height + 1), y)), surface.yaw)
        rows.append(Row(scene, surface, goals, sequences=(tuple(names),)))
    gather(hands, scene, rows, pushed=False)
    hands.all_home()


def one_hand_stays_out(hands: Hands, scene) -> None:
    """As the reference, but in the end one hand is out over the table. It must not come home before: that ends the episode."""
    heavy_first(hands, scene, stays="right" if scene["ruler"].pos[0] > 0 else "left")


ACTS = {
    "heavy_first": heavy_first,
    "with_gaps": partial(heavy_first, gap=0.007, far_order=True),
    "against_the_ruler": against_the_ruler,
    "by_steady_hand": by_hand,
    "tries_one_on_small": one_more_on_small,
    "tries_all_on_small": tries_all_on_small,
    "fourth_falls_off": partial(tries_small_first, count=4),
    "tries_then_the_bare_table": partial(tries_all_on_small, then="table"),
    "moves_house": moves_house,
    "small_ones_behind": partial(heavy_first, over=-0.020, near=NEAR - 0.012),
    "one_big_nearer": partial(heavy_first, nearer=0.020),
    "parks_the_small_ones": parks_the_small_ones,
    "roughly_in_line": roughly_in_line,
    "drops_one": drops_one,
    "on_the_table": partial(heavy_first, where="table"),
    "fence_that_gives_way": fence,
    "pushes_blocks_off": pushes_blocks_off,
    "row_on_small": row_on_small,
    "cluster_on_small": cluster_on_small,
    "along_the_edge": along_the_edge,
    "by_eye": partial(by_hand, off=0.008, askew_by=8.0),
    "leaves_one_out": leaves_one_out,
    "stacks_four": stacks,
    "one_hand_stays_out": one_hand_stays_out,
}
REFERENCE = "heavy_first"  # the way in which the design means it to be done
