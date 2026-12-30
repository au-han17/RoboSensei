"""Turn a scripted execution into joint commands, for the simulator or for a stand-in without physics.

An execution is a function ``script(hands, scene)``: ``scene`` is the sampled start scene, ``hands`` a
:class:`Hands`, which reads object poses from its world and sends one command per step (25 per second), like a
policy. The world is either the running simulator (``rollout.py``) or :class:`Paper`, in which a closed hand
carries what is between its fingers and nothing else moves. Paper runs in milliseconds, so every waypoint of
every execution is checked for reach on many seeds before the simulator is started (``dry.py``).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from itertools import islice, product
import math

import numpy as np

from kata.geometry import quat_multiply
from task.RoboDojo.next_gen.pilots import arm, layouts, touch

STEP = 0.04  # seconds per command
SIDES = ("left", "right")
JOINT_STEP = 0.09  # largest joint change per command, 2.25 rad/s
FAST, SLOW = 0.35, 0.10  # fingertip speed in free space and near objects, m/s
SAG = 0.005  # by which the hand may dip below both ends of a movement of the joints
TURN = 0.08  # largest rotation of the hand per command, rad
SPARE = 0.02  # how much wider than an object the fingers open for it
STILL, MORE = 0.01, 12  # share of the opening by which fingers that have closed still move, and how often to look


class Unreachable(Exception):
    """No joint configuration of an arm gives the pose a script asks for."""


class Worse(Exception):
    """A rehearsal has run into something deeper than the best one before it: no need to go on."""


def rotation_of(quaternion) -> np.ndarray:
    w, x, y, z = np.asarray(quaternion, dtype=float) / math.hypot(*quaternion)
    return np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
            [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
            [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)],
        ]
    )


def rotations_of(quaternions: np.ndarray) -> np.ndarray:
    """:func:`rotation_of` for many rows at once."""
    w, x, y, z = (quaternions / np.linalg.norm(quaternions, axis=1, keepdims=True)).T
    rows = [
        [1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
        [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
        [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)],
    ]
    return np.moveaxis(np.array(rows), 2, 0)


def yaw_of(quaternion) -> float:
    r = rotation_of(quaternion)
    return math.degrees(math.atan2(r[1, 0], r[0, 0]))


def about_z(degrees: float) -> np.ndarray:
    return arm._turn((0, 0, 1), math.radians(degrees))


def _between(start: np.ndarray, end: np.ndarray):
    """Axis and angle that turn ``start`` into ``end``."""
    delta = end @ start.T
    angle = math.acos(float(np.clip((np.trace(delta) - 1) / 2, -1, 1)))
    if angle < 1e-6:
        return np.array([0.0, 0.0, 1.0]), 0.0
    if angle > math.pi - 1e-4:
        values, vectors = np.linalg.eigh((delta + delta.T) / 2)
        return vectors[:, np.argmax(values)], angle
    axis = np.array([delta[2, 1] - delta[1, 2], delta[0, 2] - delta[2, 0], delta[1, 0] - delta[0, 1]])
    return axis / np.linalg.norm(axis), angle


def _about(axis: np.ndarray, angle: float) -> np.ndarray:
    x, y, z = axis
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + math.sin(angle) * k + (1 - math.cos(angle)) * k @ k


def _course(count: int, careful: bool) -> np.ndarray:
    """Share of a movement that is done after each command: even, or with a gentle start and end."""
    if not careful or count < 3:
        return np.arange(1, count + 1) / count
    count = math.ceil(1.5 * count)
    return (1 - np.cos(np.pi * np.arange(1, count + 1) / count)) / 2


@dataclass
class Grip:
    """How a hand holds an object: hand pose in the object's frame, and how far the fingers open for it."""

    offset: np.ndarray
    rotation: np.ndarray
    width: float


class Hands:
    def __init__(self, world):
        self.world = world
        self.joints = {side: arm.HOME.copy() for side in SIDES}
        self.opening = dict.fromkeys(SIDES, 1.0)
        self.holding: dict[str, tuple[str, Grip]] = {}
        self.pace = 1.0  # share of the usual speed while a hand holds something; below 1 it also starts smoothly
        self.sway = 0.0
        self.high_first = False  # a stretched arm draws back until it can lift, rather than rise on its way across
        self.steps = 0

    def careful(self, pace: float = 1.0, sway: float = 0.0, hang: float = 0.0, into=()) -> None:
        """Carry at ``pace``, and keep ``sway`` more height over things. What is held by its edge hangs askew: by ``hang``
        degrees in rehearsal, and in the simulator as it will. ``into`` names the bowls that a bowl is to be set into."""
        self.pace = pace
        self.sway = self.world.sway = sway
        self.world.hang = hang
        self.world.into = into

    # One command per call ---------------------------------------------------------------------------------

    def send(self, count: int = 1) -> None:
        for _ in range(count):
            self.world.command({side: (self.joints[side], self.opening[side]) for side in SIDES})
            self.steps += 1

    def wait(self, seconds: float) -> None:
        self.send(max(1, round(seconds / STEP)))

    def grip(self, side: str, width: float, seconds: float = 0.24) -> None:
        """Open or close to ``width`` metres between the pads; 0 squeezes whatever is in between."""
        start, end = self.opening[side], arm.command_for(width)
        count = max(1, round(seconds / STEP))
        for i in range(1, count + 1):
            self.opening[side] = start + (end - start) * i / count
            self.send()

    # Motion -----------------------------------------------------------------------------------------------

    def tip(self, side: str) -> tuple[np.ndarray, np.ndarray]:
        return arm.place(side, self.joints[side])

    def line(self, side: str, target, rotation=None, speed: float = FAST) -> None:
        """Fingertips in a straight line, the hand turning evenly on the way."""
        start, facing = self.tip(side)
        target = np.asarray(target, dtype=float)
        axis, angle = _between(facing, facing if rotation is None else rotation)
        careful = self._careful()
        if careful and speed > SLOW:
            speed = max(SLOW, self.pace * speed)
        count = max(1, math.ceil(max(np.linalg.norm(target - start) / (speed * STEP), angle / TURN)))
        for ease in _course(count, careful):
            point, turned = start + ease * (target - start), _about(axis, ease * angle) @ facing
            goal = _onward(side, point, turned, self.joints[side])
            if goal is None and not isinstance(self.world, Paper):
                goal = self._tilted_a_little(side, point, turned)
            if goal is None:
                raise Unreachable(f"{side} hand at {np.round(start + ease * (target - start), 3).tolist()} on a line")
            self._to(side, goal)

    def _tilted_a_little(self, side: str, point: np.ndarray, rotation: np.ndarray) -> np.ndarray | None:
        """Joints for a place at the edge of the reach, where a few millimetres between the rehearsal and the real
        scene decide. The rehearsal itself has to do without this."""
        now = self.joints[side]
        for tilt, sign, axis in product((2, 4, 6, 8), (1, -1), (0, 1, 2)):
            turned = _about(rotation[:, axis], math.radians(sign * tilt)) @ rotation
            if (goal := _onward(side, point, turned, now)) is not None:
                return goal
        return None

    def _careful(self) -> bool:
        return bool(self.holding) and self.pace < 1.0

    def _to(self, side: str, goal: np.ndarray) -> None:
        self._all_to({side: goal})

    def swing(self, side: str, target, rotation, over: float = 0.0) -> None:
        """To a pose far away: up to height ``over`` if the hand is lower, across, and down.

        Where the arm cannot hold the hand that high above the target, it arrives as high as it can.
        """
        start, _ = self.tip(side)
        target = np.asarray(target, dtype=float)
        if start[2] < over - 0.01:
            self.up(side, over)
            if self.high_first and self.tip(side)[0][2] < over - 0.01:
                self._draw_back(side, over)
        for height in (*np.arange(over, target[2], -0.01), target[2]):
            goal = arm.inverse(side, [*target[:2], height], rotation, self.joints[side])
            if goal is not None:
                break
        else:
            raise Unreachable(f"{side} hand at {np.round(target, 3).tolist()}")
        self._stay_up(side, goal)
        self.line(side, target, rotation)

    def _draw_back(self, side: str, height: float) -> None:
        """Up to ``height`` on a way towards the arm's own base, no further than it takes."""
        position, facing = self.tip(side)
        way = np.array(arm.BASE[side][:2]) - position[:2]
        for distance in np.arange(0.02, 0.21, 0.02):
            goal = np.array([*(position[:2] + distance * way / np.linalg.norm(way)), height])
            if self._can_go(side, goal, facing):
                return self.line(side, goal, facing)

    def _stay_up(self, side: str, goal: np.ndarray, depth: int = 3) -> None:
        """All joints together, by way of points in between where the hand would sag on the way."""
        start = self.joints[side]
        (here, facing), (there, turned) = arm.place(side, start), arm.place(side, goal)
        way = [arm.place(side, start + share * (goal - start))[0][2] for share in (0.2, 0.35, 0.5, 0.65, 0.8)]
        if depth and min(way) < min(here[2], there[2]) - SAG:
            axis, angle = _between(facing, turned)
            middle = arm.inverse(side, (here + there) / 2, _about(axis, angle / 2) @ facing, (start + goal) / 2)
            if middle is not None:
                self._stay_up(side, middle, depth - 1)
                self._stay_up(side, goal, depth - 1)
                return
        self._to(side, goal)

    def home(self, side: str) -> None:
        """Back to the start pose: up first, then all joints together."""
        self.up(side, 0.18)
        self._to(side, arm.HOME.copy())

    def at_home(self, side: str) -> bool:
        return bool(np.abs(self.joints[side] - arm.HOME).max() < 0.01)

    def all_home(self) -> None:
        for side in SIDES:
            if not self.at_home(side):
                self.home(side)

    def aside(self, side: str) -> None:
        """Turn an idle arm outward, off the half of the table where the other one is about to work."""
        self.up(side, 0.18)
        self._to(side, arm.ASIDE[side].copy())

    def make_way(self, side: str, *places) -> None:
        """Take the other arm home, or aside where ``side`` is about to work at ``places`` on the other's half."""
        other = "left" if side == "right" else "right"
        sign = 1 if other == "right" else -1
        if max(sign * place[0] for place in places) > 0.05:
            self.aside(other)
        elif not self.at_home(other):
            self.home(other)

    # Rehearsing -------------------------------------------------------------------------------------------

    def rehearse(
        self, scene: dict[str, layouts.Item], action: Callable[[Hands], None], wary=None, limit: float = math.inf
    ) -> float:
        """Run ``action`` on paper from here: how deep something runs into something else, infinite if the arm gets stuck
        or something is run into as deep as ``limit``."""
        paper = Paper(scene)
        paper.wary, paper.limit = wary or {}, limit
        paper.at = {name: self.pose(name) for name in scene}
        twin = Hands(paper)
        twin.joints = {side: joints.copy() for side, joints in self.joints.items()}
        twin.opening = dict(self.opening)
        twin.careful(self.pace, self.sway)
        twin.high_first = self.high_first
        paper.last = {side: (twin.joints[side], twin.opening[side]) for side in SIDES}
        for side, (name, grip) in self.holding.items():
            twin.holding[side] = (name, grip)
            paper.closing(side, name, grip.width - SPARE)
            paper.grasped(side, name, hangs=False)  # it does already
        try:
            action(twin)
            return max((depth for depth, _ in paper.hits.values()), default=0.0)
        except (Unreachable, Worse):
            return math.inf

    def first_clean(
        self, scene, actions: Iterable[Callable[[Hands], None]], fine: float = 0.0, tries: int = 24, wary=None
    ) -> bool:
        """Carry out the first action that touches nothing in rehearsal, or the one that touches least.

        ``fine`` is a depth that does not matter, for things that are meant to end up against each other; ``wary``
        says from which objects the hands should stay away, and how far.
        """
        best, least = None, math.inf
        for action in islice(actions, tries):
            if (depth := self.rehearse(scene, action, wary, least)) < least:
                best, least = action, depth
            if depth <= fine:
                break
        if best is None:
            return False
        best(self)
        return True

    # Objects ----------------------------------------------------------------------------------------------

    def pose(self, name: str) -> tuple[np.ndarray, np.ndarray]:
        return self.world.pose(name)

    def level(self, mug: str) -> float:
        """How high the water stands in a mug, for the pour pilot."""
        return self.world.level(mug)

    def spilled(self) -> float:
        """Share of the water that is on the table, for the pour pilot."""
        return self.world.spilled()

    def left(self) -> float:
        """Share of the water that is still in the bottle, for the pour pilot."""
        return self.world.left()

    def reset_scene(self) -> None:
        """Have everything put back to where it was at the start, arms included. The script remembers what it saw."""
        self.world.reset_scene()
        self.joints = {side: arm.HOME.copy() for side in SIDES}
        self.opening = dict.fromkeys(SIDES, 1.0)
        self.holding = {}

    def take(
        self, side: str, name: str, grip: Grip, *, above: float = 0.06, over: float = 0.0, squeeze: float = 0.0
    ) -> None:
        """Grasp an object: hover, open just wide enough, go down, close. If the fingers close on nothing, once more."""
        self._reach_and_close(side, name, grip, above, over, squeeze)
        if self.world.missed(side, name):
            self.world.note("missed", side, name)
            self.grip(side, grip.width)
            position, facing = self.tip(side)
            self.line(side, position - above * facing[:, 0], facing, SLOW)
            self._reach_and_close(side, name, grip, above, 0.0, squeeze)
        self.holding[side] = (name, grip)
        self.world.grasped(side, name)

    def _reach_and_close(self, side: str, name: str, grip: Grip, above: float, over: float, squeeze: float) -> None:
        position, quaternion = self.pose(name)
        turned = rotation_of(quaternion)
        point, facing = position + turned @ grip.offset, turned @ grip.rotation
        hover = point - above * facing[:, 0]
        self.opening[side] = arm.command_for(grip.width)
        self.swing(side, hover, facing, over=over or hover[2])
        self.line(side, point, facing, SLOW)
        self.world.closing(side, name, grip.width - SPARE)
        self.grip(side, squeeze)
        self.wait(0.12)
        for _ in range(MORE):  # turned one way, a wrist closes its fingers more slowly than turned the other way
            before = self.world.fingers(side)
            self.wait(0.08)
            if abs(self.world.fingers(side) - before) < STILL:
                break

    def put(
        self,
        side: str,
        position,
        yaw: float,
        *,
        over: float,
        drop: float = 0.002,
        leave: float = 0.06,
        width=None,
        among: Iterable = (),
    ) -> None:
        """Set the held object down upright at ``position`` (its footprint centre) with heading ``yaw``. ``among`` is what
        stands around there, from ``around``: the hand does not run into it to lay down level what hangs askew."""
        self.bring(side, position, yaw, over=over, above=drop, among=among)
        if isinstance(self.world, Paper) and self.world.askew(side, position):
            raise Unreachable(f"{side} hand cannot turn {self.holding[side][0]} back upright")
        self.release(side, leave, width, falls=drop)

    def bring(self, side: str, position, yaw: float, *, over: float, above: float = 0.0, among: Iterable = ()) -> None:
        point, facing = self.hand_for(side, position, yaw)
        high = above > 0.05  # let go from here: nothing to approach
        self.swing(side, point + (0, 0, above if high else above + 0.05), facing, over=over)
        self.wait(0.12)
        point, facing = self._as_it_sits(side, position, yaw, above, among) or (point, facing)
        if not high:
            self.line(side, point + (0, 0, 0.03 + above), facing)
        self.line(side, point + (0, 0, above), facing, SLOW)
        self.wait(0.12)
        self.put_right(side, position, yaw, above, among)

    def put_right(self, side: str, position, yaw: float, above: float, among: Iterable = ()) -> None:
        """Move the held object on to where it should be by now, if it has slipped or was held up on the way.

        An object that the arm cannot turn back as well stays where it is: shifted all the same, a bowl that already
        sat askew in the nest was jammed, and letting go of it flung the nest apart.
        """
        for _ in range(2):
            at, _ = self.pose(self.holding[side][0])
            if np.linalg.norm((at - position)[:2]) < 0.002:
                return
            seat = self._as_it_sits(side, position, yaw, above, among)
            if seat is None or not self._can_go(side, seat[0] + (0, 0, above), seat[1]):
                return
            self.line(side, seat[0] + (0, 0, above), seat[1], SLOW)
            self.wait(0.12)

    def _as_it_sits(
        self, side: str, position, yaw: float, above: float, among: Iterable = ()
    ) -> tuple[np.ndarray, np.ndarray] | None:
        """``hand_for`` with the object as it has come to sit in the hand, or None if the arm cannot make up for it.

        Where the hand would run into something in ``among``, it makes up for a part only. What still hangs askew then
        comes level on the floor: turned flat all the same, a hand rested on the edge of the box and tipped it.
        """
        name, grip = self.holding[side]
        (tip, facing), (at, quaternion) = self.tip(side), self.pose(name)
        turned = rotation_of(quaternion)
        self.holding[side] = name, Grip(turned.T @ (tip - at), turned.T @ facing, grip.width)
        point, hand = self.hand_for(side, position, yaw)
        axis, angle = _between(hand, facing)
        heights = (above, above + 0.03) if above <= 0.05 else (above,)

        def ways(share: float) -> tuple[np.ndarray, list]:
            """The hand turned back by ``share`` of what would be needed, 1 for not at all, and the joints for it."""
            turning = _about(axis, share * angle) @ hand
            return turning, [_onward(side, point + (0, 0, z), turning, self.joints[side]) for z in heights]

        shares, limit = (0.0,), math.inf
        if among and angle > math.radians(2):
            shares = (0.0, 0.25, 0.5, 0.75, 1.0)
            limit = (
                self._deep(side, ways(1.0)[1], grip.width - SPARE, among) + 0.002
            )  # no deeper than it would be anyway
        for share in shares:
            turning, joints = ways(share)
            if all(way is not None for way in joints):
                if limit == math.inf or self._deep(side, joints, grip.width - SPARE, among) <= limit:
                    return point, turning
        self.holding[side] = name, grip
        return None

    def _deep(self, side: str, ways, width: float, among: Iterable) -> float:
        """How deep the hand, closed on something ``width`` wide, is in anything in ``among``; 4 mm around it count as well."""
        rows = [way for way in ways if way is not None]
        if not rows:
            return 0.0
        count = len(rows)
        still = [
            (name, item, np.tile(position, (count, 1)), np.tile(rotation, (count, 1, 1)), np.ones(count, bool))
            for name, item, position, rotation in among
        ]
        wary = {name: 0.004 for name, *_ in still}
        found = touch.hits(side, arm.links(side, np.array(rows)), [arm.command_for(width)] * count, still, wary=wary)
        return max((float(deep.max()) for deep in found.values()), default=0.0)

    def hand_for(self, side: str, position, yaw: float) -> tuple[np.ndarray, np.ndarray]:
        """Where the hand has to be for the object it holds to stand at ``position`` with heading ``yaw``."""
        _, grip = self.holding[side]
        turned = about_z(yaw)
        return np.asarray(position, dtype=float) + turned @ grip.offset, turned @ grip.rotation

    def release(self, side: str, leave: float = 0.06, width: float | None = None, falls: float = 0.0) -> None:
        """Let go and back off. The fingers open to ``width``, or as far as they did before the grasp."""
        name, grip = self.holding.pop(side)
        self.grip(side, min(arm.OPENING, width or grip.width))
        self.world.released(side, name)
        if isinstance(self.world, Paper) and falls <= 0.02:
            self.world.settle(name, falls)
        self.wait(0.08)
        self.back(side, leave, least=min(leave, 0.05))

    def back(self, side: str, distance: float, least: float) -> None:
        """Back along the hand's own direction, at least ``least`` and up to ``distance`` where the arm allows it.

        Where it does not, more steeply upward, and in the last resort straight up while the hand tilts.
        """
        position, facing = self.tip(side)
        for upward in (0.0, 0.5, 1.0, 3.0):
            way = -facing[:, 0] + (0.0, 0.0, upward)
            way /= np.linalg.norm(way)
            gone = self._free_way(side, way, distance)
            if gone >= least - 1e-6:
                return self.line(side, position + gone * way, facing)
        for tilt, axis in product((10, -10, 20, -20, 30, -30), (1, 2)):
            turned = _about(facing[:, axis], math.radians(tilt)) @ facing
            if self._can_go(side, position + (0, 0, least), turned):
                return self.line(side, position + (0, 0, least), turned, SLOW)
        raise Unreachable(f"{side} hand cannot back off from {np.round(position, 3).tolist()}")

    def up(self, side: str, height: float) -> None:
        """Straight up to ``height``, or as far as the arm gets with the hand turned as it is."""
        position, _ = self.tip(side)
        gone = self.highest(side, height) - position[2]
        if gone > 0:
            self.line(side, position + (0, 0, gone))

    def highest(self, side: str, height: float) -> float:
        """How high the fingertips get straight up from here with the hand turned as it is, up to ``height``."""
        now = self.tip(side)[0][2]
        return now + self._free_way(side, np.array([0.0, 0.0, 1.0]), height - now)

    def together(self, name: str, position, yaw: float, speed: float = FAST) -> None:
        """Move an object that several hands hold in a straight line to a pose; every hand keeps its grasp."""
        grips = {side: grip for side, (held, grip) in self.holding.items() if held == name}
        side, grip = next(iter(grips.items()))
        tip, facing = self.tip(side)
        turned = facing @ grip.rotation.T
        start = tip - turned @ grip.offset
        axis, angle = _between(turned, about_z(yaw))
        target = np.asarray(position, dtype=float)
        ends = [np.linalg.norm(target + about_z(yaw) @ g.offset - self.tip(s)[0]) for s, g in grips.items()]
        count = max(1, math.ceil(max(max(ends) / (speed * STEP), angle / TURN)))
        for i in range(1, count + 1):
            whole = _about(axis, i / count * angle) @ turned
            centre, goals = start + i / count * (target - start), {}
            for side, grip in grips.items():
                goals[side] = arm.inverse(side, centre + whole @ grip.offset, whole @ grip.rotation, self.joints[side])
                if goals[side] is None:
                    raise Unreachable(f"{side} hand carrying {name} with the other at {np.round(centre, 3).tolist()}")
            self._all_to(goals)

    def _all_to(self, goals: dict[str, np.ndarray]) -> None:
        starts = {side: self.joints[side].copy() for side in goals}
        far = max(np.abs(goal - starts[side]).max() for side, goal in goals.items())
        careful = self._careful()
        count = max(1, math.ceil(far / (JOINT_STEP * (self.pace if careful else 1.0))))
        for ease in _course(count, careful):
            for side, goal in goals.items():
                self.joints[side] = starts[side] + (goal - starts[side]) * ease
            self.send()

    def _can_go(self, side: str, target: np.ndarray, rotation: np.ndarray, steps: int = 12) -> bool:
        """Whether the arm can hold the hand all along the way that ``line`` takes to this pose."""
        start, facing = self.tip(side)
        axis, angle = _between(facing, rotation)
        near = self.joints[side]
        for share in np.arange(1, steps + 1) / steps:
            near = _onward(side, start + share * (target - start), _about(axis, share * angle) @ facing, near)
            if near is None:
                return False
        return True

    def _free_way(self, side: str, direction: np.ndarray, distance: float) -> float:
        """How much of ``distance`` the fingertips can go in a straight line with the hand turned as it is."""
        position, facing = self.tip(side)
        near, gone = self.joints[side], 0.0
        while gone < distance:
            step = min(distance, gone + 0.01)
            near = _onward(side, position + step * direction, facing, near)
            if near is None:
                break
            gone = step
        return gone


def _onward(side: str, point, rotation: np.ndarray, near: np.ndarray) -> np.ndarray | None:
    """Joints for the next place on a way. A wrist at its stop finds the same place again by turning all the way round;
    on a way that does not count, since it would swing whatever the hand holds in a circle."""
    joints = arm.inverse(side, point, rotation, near)
    return None if joints is None or abs(joints[5] - near[5]) > math.pi else joints


def grips(item: layouts.Item, height: float, closing: Iterable[float], *, pitches=(90, 75, 60, 50), width=None):
    """Grasps of an object ``height`` above its underside, for hands that close along the given headings."""
    for pitch in pitches:
        for angle in closing:
            rotation = arm.down(angle) if pitch == 90 else arm.hand(pitch, angle)
            across = (
                abs(math.cos(math.radians(angle))) * item.size[0] + abs(math.sin(math.radians(angle))) * item.size[1]
            )
            yield Grip(np.array([0.0, 0.0, height]), rotation, (width or across) + SPARE)


def around(scene: dict[str, layouts.Item], places: dict, *left_out: str) -> list[tuple]:
    """The objects a hand must keep clear of: every one in ``places`` (name: position and quaternion or yaw)."""
    return [
        (name, scene[name], position, about_z(facing) if np.ndim(facing) == 0 else rotation_of(facing))
        for name, (position, facing) in places.items()
        if name not in left_out
    ]


def reaches(
    side: str, grip: Grip, position, yaw: float, *, above: float = 0.06, high: float = 0.06, among: Iterable = ()
):
    """Joints with which ``side`` holds the object at this pose, else None.

    The hand must also reach the point ``above`` back along its own direction and the one ``high`` straight up.
    Closed on the object and opened for it, it must not run into any of the objects ``among``, see ``around``.
    """
    turned = about_z(yaw)
    point, facing = np.asarray(position, dtype=float) + turned @ grip.offset, turned @ grip.rotation
    joints = arm.inverse(side, point, facing)
    if joints is None:
        return None
    for leg in (np.array([0.0, 0.0, high]), -above * facing[:, 0]):
        if any(arm.inverse(side, point + share * leg, facing, joints) is None for share in (0.25, 0.5, 0.75, 1.0)):
            return None
    if among:
        rows = [
            arm.inverse(side, point - back * facing[:, 0], facing, joints)
            for back in (0.0, 0.0, 0.02, 0.02, 0.04, 0.04)
        ]
        if any(near is None for near in rows):
            return None
        openings = [arm.command_for(width) for width in (grip.width, grip.width - SPARE)] * 3
        still = [
            (name, item, np.broadcast_to(place, (6, 3)), np.broadcast_to(turn, (6, 3, 3)), np.ones(6, dtype=bool))
            for name, item, place, turn in among
        ]
        if touch.hits(side, arm.links(side, np.array(rows)), openings, still):
            return None
    return joints


def within_grasp(item: layouts.Item, others: Iterable[layouts.Item], *, narrow=False) -> bool:
    """Whether an arm can take a thing square to its sides and lift it without touching any of ``others``. ``narrow``:
    only across its narrow side, with the fingertips at half its height."""
    others = list(others)
    among = around({o.name: o for o in others}, {o.name: (np.array(o.pos), o.yaw) for o in others})
    closing = (90.0, 270.0) if narrow else (0.0, 90.0, 180.0, 270.0)
    heights = [item.size[2] / 2 + arm.TIP - arm.GRASP] if narrow else [item.size[2] * s for s in (0.5, 0.65, 0.8)]
    options = [
        grip for height in heights for grip in grips(item, height, closing, pitches=range(90, 45 if narrow else 34, -5))
    ]
    sides = ("left", "right") if item.pos[0] < 0 else ("right", "left")
    return choose(sides, [(np.array(item.pos), item.yaw)], options, above=0.05, high=0.06, among=among) is not None


def choose(sides: Iterable[str], poses, options, *, above: float = 0.06, high: float = 0.06, among: Iterable = ()):
    """The first arm and grasp that reach the object in every one of ``poses``, as ``(side, grip)``, or None.

    A pose is ``(position, yaw in degrees)``, or ``(position, yaw, high)`` where the hand has to get higher than
    elsewhere; ``options`` are grasps, best first. ``among`` are the objects to keep clear of, see ``around``.
    """
    options = list(options)
    for grip in options:
        for side in sides:
            if all(
                reaches(side, grip, *pose[:2], above=above, high=pose[2] if len(pose) > 2 else high, among=among)
                is not None
                for pose in poses
            ):
                return side, grip
    return None


@dataclass
class Moment:
    """What :meth:`Paper.look` needs to know of one command."""

    action: dict  # hand: joints and opening
    at: dict  # object: position and quaternion
    held: dict  # hand: what it closes on or holds, and how wide that is
    loads: dict  # carried object: how much lower it may hang


@dataclass
class Hanging:
    """A bowl held by the rim. Its wall slopes, and turns until it lies flat between the pads: the far side goes down, first
    with its edge on the table, and from some height on in the air."""

    axis: np.ndarray  # level and across the closing direction, in the frame of the hand
    most: float  # degrees
    low: float  # height of the fingertips at the grasp
    wide: float
    angle: float = 0.0

    def lean(self, height: float) -> np.ndarray:
        lifted = math.asin(float(np.clip((height - self.low) / self.wide, 0.0, 1.0)))
        self.angle = max(self.angle, min(math.radians(self.most), lifted))
        return _about(self.axis, self.angle)


class Paper:
    """The stand-in world: a closed hand carries what it grasped, everything else stays where it is."""

    TOGETHER = 64  # so many commands are looked at together, which is far quicker than one by one

    def __init__(self, scene: dict[str, layouts.Item]):
        self.scene = scene
        self.reset_scene()
        self.actions: list[dict] = []
        self.unseen: list[Moment] = []
        self.found: dict[tuple[str, str], tuple[float, int]] = {}
        self.sway = 0.0
        self.hang = 0.0
        self.into: tuple[str, ...] = ()
        self.wary: dict[str, float] = {}  # objects the hands should not even come near, and how near is too near
        self.limit = math.inf  # deeper than this, a rehearsal is of no use any more

    @property
    def hits(self) -> dict[tuple[str, str], tuple[float, int]]:
        """(hand or load, object): how deep the one was in the other at most, and at which command."""
        self.look()
        return self.found

    @property
    def log(self) -> list[dict]:
        """Where the fingertips were at every command."""
        return [{side: arm.place(side, joints)[0] for side, (joints, _) in a.items()} for a in self.actions]

    def reset_scene(self) -> None:
        self.at = {n: (np.array(i.pos, dtype=float), _upright(i.yaw)) for n, i in self.scene.items()}
        self.carried: dict[str, tuple[str, np.ndarray, np.ndarray]] = {}
        self.hung: dict[str, Hanging] = {}  # per hand, how what it holds by the edge turns about the fingertips
        self.between: dict[
            str, tuple[tuple[str, ...], float]
        ] = {}  # per hand, what it closes on, holds or pushes, how wide
        self.water = {"bottle": layouts.water_of(self.scene)} if "bottle" in self.scene else {}

    def command(self, action) -> None:
        before = {name: self.at[name][0] for name, _, _ in self.carried.values()}
        for side, (name, offset, turn) in self.carried.items():
            tip, rotation = arm.place(side, action[side][0])
            lean = self.hung[side].lean(tip[2]) if side in self.hung else np.eye(3)
            whole = rotation @ lean @ turn
            self.at[name] = (tip + rotation @ lean @ offset, _quaternion(whole))
        self.actions.append(action)
        self.last = action
        moves = {name: np.linalg.norm((self.at[name][0] - was)[:2]) > 0.004 for name, was in before.items()}
        loads = {name: self.sway if moving else 0.0 for name, moving in moves.items()}
        self.unseen.append(Moment(action, dict(self.at), dict(self.between), loads))
        if len(self.unseen) >= self.TOGETHER:
            self.look()
        if self.water:
            self.run_out()

    def run_out(self) -> None:
        """A rough stand-in for the water: past an angle that grows as the bottle or a mug empties, it runs into a mug."""
        for source, left in list(self.water.items()):
            position, quaternion = self.at[source]
            turned = rotation_of(quaternion)
            axis, high = turned[:, 2], self.scene[source].size[2]
            tilt = math.degrees(math.acos(float(np.clip(axis[2], -1, 1))))
            if source == "bottle":
                starts, lip = 84 + 45 * (1 - left / layouts.water_of(self.scene)), position + high * axis
            else:
                starts = math.degrees(math.atan2(layouts.MUG_DEPTH - left, layouts.MUG_RADIUS))
                down = layouts.MUG_RADIUS * axis[:2] / max(float(np.hypot(*axis[:2])), 1e-9)
                lip = position + turned[:, :2] @ layouts.MUG_AXIS + high * axis + (*down, 0.0)
            flow = min(left, 0.0001 * max(0.0, tilt - starts), 0.0015)
            if flow <= 0:
                continue
            for name, (place, facing) in self.at.items():
                middle = place[:2] + rotation_of(facing)[:2, :2] @ layouts.MUG_AXIS
                if name.startswith("mug") and name != source and np.hypot(*(lip[:2] - middle)) < layouts.MUG_RADIUS:
                    self.water[name] = self.water.get(name, 0.0) + flow
            self.water[source] -= flow

    def level(self, mug: str) -> float:
        inside = [self.scene[name].size for name in layouts.BLOCKS if self.over(name, mug)]
        return layouts.level_with(self.water.get(mug, 0.0), inside)

    def spilled(self) -> float:
        return 1.0 - sum(self.water.values()) / layouts.water_of(self.scene)

    def left(self) -> float:
        return self.water["bottle"] / layouts.water_of(self.scene)

    def look(self) -> None:
        """Note what the hands and their loads have run into since the last look."""
        moments, self.unseen = self.unseen, []
        if not moments:
            return
        rows, first = len(moments), len(self.actions) - len(moments) + 1
        poses = {name: self._poses(name, moments) for name in self.scene}
        links, openings = {}, {}
        for side in SIDES:
            joints, opened = zip(*(m.action[side] for m in moments), strict=True)
            links[side], openings[side] = arm.links(side, np.array(joints)), opened
            held = [m.held.get(side, ((), 0.0)) for m in moments]
            wide = [max(o, arm.command_for(width)) for o, (_, width) in zip(opened, held, strict=True)]
            others = [
                (name, item, *poses[name], np.array([name not in h for h, _ in held]))
                for name, item in self.scene.items()
            ]
            for name, deep in touch.hits(side, links[side], wide, others, wary=self.wary).items():
                self._note(f"the {side} hand", name, deep, first)
        self._note("one arm", "the other", touch.crossing(links, openings), first)
        for carried in {name for m in moments for name in m.loads}:
            when = np.array([i for i in range(rows) if carried in moments[i].loads])
            lower = np.array([[0.0, 0.0, moments[i].loads[carried]] for i in when])
            positions, rotations = (values[when] for values in poses[carried])
            others = [(n, i, poses[n][0][when], poses[n][1][when]) for n, i in self.scene.items() if n != carried]
            found = touch.bumps(self.scene[carried], positions - lower, rotations, others, into=self.into)
            for name, deep in found.items():
                all_rows = np.zeros(rows)
                all_rows[when] = deep
                self._note(carried, name, all_rows, first)
        if max((depth for depth, _ in self.found.values()), default=0.0) >= self.limit:
            raise Worse

    def _poses(self, name: str, moments: list[Moment]) -> tuple[np.ndarray, np.ndarray]:
        """Position and rotation of an object at each of these moments."""
        seen = [m.at[name] for m in moments]
        if all(pose is seen[0] for pose in seen):
            position, quaternion = seen[0]
            return (
                np.broadcast_to(position, (len(seen), 3)),
                np.broadcast_to(rotation_of(quaternion), (len(seen), 3, 3)),
            )
        return np.array([p for p, _ in seen]), rotations_of(np.array([q for _, q in seen]))

    def _note(self, what: str, name: str, deep: np.ndarray, first: int) -> None:
        row = int(deep.argmax())
        if deep[row] > self.found.get((what, name), (0.0, 0))[0]:
            self.found[what, name] = (float(deep[row]), first + row)

    def pose(self, name):
        return self.at[name]

    def closing(self, side, name, width) -> None:
        self.between[side] = ((name,), width)

    def missed(self, side, name) -> bool:
        return False

    def fingers(self, side) -> float:
        return 0.0

    def grasped(self, side, name, hangs: bool = True) -> None:
        tip, rotation = arm.place(side, self.last[side][0])
        position, quaternion = self.at[name]
        aloft = name in {held for held, _, _ in self.carried.values()}  # the other hand has it
        self.carried[side] = (name, rotation.T @ (position - tip), rotation.T @ rotation_of(quaternion))
        if self.hang and hangs:
            axis = np.cross((0.0, 0.0, 1.0), rotation[:, 1])
            axis *= -np.sign(np.cross(axis, position - tip)[2]) / np.linalg.norm(axis)  # the far side goes down
            wide = self.scene[name].size[0]
            self.hung[side] = Hanging(rotation.T @ axis, self.hang, tip[2] - (wide if aloft else 0.0), wide)

    def pushing(self, side, *names) -> None:
        """From here on the closed fingers of a hand push something, and that something else: they are meant to touch it."""
        self.between[side] = (names, 0.0)

    def pushed(self, side, ends: dict) -> None:
        """The push is over, and on paper, where nothing gives way, what was pushed is put to where it ends."""
        self.between.pop(side, None)
        for name, (position, yaw) in ends.items():
            self.at[name] = (np.array(position, dtype=float), _upright(yaw))

    def askew(self, side, position) -> bool:
        """Whether what hangs from the hand would come down more than 1 cm off its place or 10 degrees off upright."""
        if side not in self.hung:
            return False
        at, quaternion = self.at[self.carried[side][0]]
        return bool(np.hypot(*(at - position)[:2]) > 0.01 or rotation_of(quaternion)[2, 2] < math.cos(math.radians(10)))

    def released(self, side, name) -> None:
        self.carried.pop(side)
        self.between.pop(side, None)
        if self.hung.pop(side, None) and name not in {held for held, _, _ in self.carried.values()}:
            position, quaternion = self.at[name]
            self.at[name] = (position, _upright(yaw_of(quaternion)))
        mug = next((mug for mug in ("mug_a", "mug_b") if name in layouts.BLOCKS and self.over(name, mug)), None)
        if mug:  # nothing falls on paper, but this has to get out of the way
            aloft = {name, *(carried for carried, _, _ in self.carried.values())}
            below = [n for n in layouts.BLOCKS if n not in aloft and self.over(n, mug)]
            height = layouts.MUG_FLOOR + sum(self.scene[n].size[2] for n in below)
            position, quaternion = self.at[name]
            self.at[name] = (np.array([*position[:2], height]), quaternion)

    def settle(self, name: str, falls: float) -> None:
        """What is let go a little above its place comes to rest on it. Left hanging, a car in the box seemed to be
        8 mm higher than it was, and a finger beside it to pass over the wall."""
        position, quaternion = self.at[name]
        self.at[name] = (position - (0.0, 0.0, falls), quaternion)

    def over(self, name: str, mug: str) -> bool:
        middle = self.at[mug][0][:2] + rotation_of(self.at[mug][1])[:2, :2] @ layouts.MUG_AXIS
        return bool(np.hypot(*(self.at[name][0][:2] - middle)) < 0.02)


def _upright(yaw: float) -> np.ndarray:
    half = math.radians(yaw) / 2
    return np.array([math.cos(half), 0.0, 0.0, math.sin(half)])


def _quaternion(r: np.ndarray) -> np.ndarray:
    axis, angle = _between(np.eye(3), r)
    return quat_multiply([math.cos(angle / 2), *(math.sin(angle / 2) * axis)], [1, 0, 0, 0])
