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

from kata.geometry import quat_multiply, quat_rotate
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


def rotation_of(quaternion) -> np.ndarray:
    return np.column_stack([quat_rotate(np.asarray(quaternion, dtype=float), axis) for axis in np.eye(3)])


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

    def careful(self, pace: float = 1.0, sway: float = 0.0) -> None:
        """Carry at ``pace``, and keep ``sway`` more height over things: what is held by its edge hangs askew."""
        self.pace = pace
        self.sway = self.world.sway = sway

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
        position, rotation, _ = arm.forward(side, self.joints[side])
        return position, rotation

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
        (here, facing, _), (there, turned, _) = arm.forward(side, start), arm.forward(side, goal)
        way = [arm.forward(side, start + share * (goal - start))[0][2] for share in (0.2, 0.35, 0.5, 0.65, 0.8)]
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

    def rehearse(self, scene: dict[str, layouts.Item], action: Callable[[Hands], None], wary=None) -> float:
        """Run ``action`` on paper from here: how deep something runs into something else, infinite if stuck."""
        paper = Paper(scene)
        paper.wary = wary or {}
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
            paper.grasped(side, name)
        try:
            action(twin)
        except Unreachable:
            return math.inf
        return max((depth for depth, _ in paper.hits.values()), default=0.0)

    def first_clean(
        self, scene, actions: Iterable[Callable[[Hands], None]], fine: float = 0.0, tries: int = 24, wary=None
    ) -> bool:
        """Carry out the first action that touches nothing in rehearsal, or the one that touches least.

        ``fine`` is a depth that does not matter, for things that are meant to end up against each other; ``wary``
        says from which objects the hands should stay away, and how far.
        """
        best, least = None, math.inf
        for action in islice(actions, tries):
            if (depth := self.rehearse(scene, action, wary)) < least:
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
        self, side: str, position, yaw: float, *, over: float, drop: float = 0.002, leave: float = 0.06, width=None
    ) -> None:
        """Set the held object down upright at ``position`` (its footprint centre) with heading ``yaw``."""
        self.bring(side, position, yaw, over=over, above=drop)
        self.release(side, leave, width, falls=drop)

    def bring(self, side: str, position, yaw: float, *, over: float, above: float = 0.0) -> None:
        point, facing = self.hand_for(side, position, yaw)
        high = above > 0.05  # let go from here: nothing to approach
        self.swing(side, point + (0, 0, above if high else above + 0.05), facing, over=over)
        self.wait(0.12)
        point, facing = self._as_it_sits(side, position, yaw, above) or (point, facing)
        if not high:
            self.line(side, point + (0, 0, 0.03 + above), facing)
        self.line(side, point + (0, 0, above), facing, SLOW)
        self.wait(0.12)
        self.put_right(side, position, yaw, above)

    def put_right(self, side: str, position, yaw: float, above: float) -> None:
        """Move the held object on to where it should be by now, if it has slipped or was held up on the way."""
        for _ in range(2):
            at, _ = self.pose(self.holding[side][0])
            if np.linalg.norm((at - position)[:2]) < 0.002:
                return
            seat, (tip, now) = self._as_it_sits(side, position, yaw, above), self.tip(side)
            goal, facing = (seat[0] + (0, 0, above), seat[1]) if seat else (tip, now)
            if seat is None or not self._can_go(side, goal, facing):
                # The arm cannot make up for the turn as well, its wrist is at the stop, say: across only.
                goal, facing = tip + (*(position - at)[:2], 0.0), now
                if not self._can_go(side, goal, facing):
                    return
            self.line(side, goal, facing, SLOW)
            self.wait(0.12)

    def _as_it_sits(self, side: str, position, yaw: float, above: float) -> tuple[np.ndarray, np.ndarray] | None:
        """``hand_for`` with the object as it has come to sit in the hand, or None if the arm cannot make up for it."""
        name, grip = self.holding[side]
        (tip, facing), (at, quaternion) = self.tip(side), self.pose(name)
        turned = rotation_of(quaternion)
        self.holding[side] = name, Grip(turned.T @ (tip - at), turned.T @ facing, grip.width)
        point, hand = self.hand_for(side, position, yaw)
        heights = (above, above + 0.03) if above <= 0.05 else (above,)
        if all(_onward(side, point + (0, 0, z), hand, self.joints[side]) is not None for z in heights):
            return point, hand
        self.holding[side] = name, grip
        return None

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
        gone = self._free_way(side, np.array([0.0, 0.0, 1.0]), height - position[2])
        if gone > 0:
            self.line(side, position + (0, 0, gone))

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
        for back in (0.0, 0.02, 0.04):
            near = arm.inverse(side, point - back * facing[:, 0], facing, joints)
            openings = [arm.command_for(width) for width in (grip.width, grip.width - SPARE)]
            if near is None or any(touch.hits(side, near, opening, among) for opening in openings):
                return None
    return joints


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


class Paper:
    """The stand-in world: a closed hand carries what it grasped, everything else stays where it is."""

    def __init__(self, scene: dict[str, layouts.Item]):
        self.scene = scene
        self.at = {n: (np.array(i.pos, dtype=float), _upright(i.yaw)) for n, i in scene.items()}
        self.carried: dict[str, tuple[str, np.ndarray, np.ndarray]] = {}
        self.log: list[dict] = []
        self.between: dict[str, tuple[str, float]] = {}  # per hand, what it closes on or holds, and its width
        self.hits: dict[tuple[str, str], tuple[float, int]] = {}  # (hand or load, object): greatest depth, when
        self.water = {"bottle": layouts.water_of(scene)} if "bottle" in scene else {}
        self.sway = 0.0
        self.wary: dict[str, float] = {}  # objects the hands should not even come near, and how near is too near

    def command(self, action) -> None:
        before = {name: self.at[name][0] for name, _, _ in self.carried.values()}
        for side, (name, offset, turn) in self.carried.items():
            tip, rotation, _ = arm.forward(side, action[side][0])
            whole = rotation @ turn
            self.at[name] = (tip + rotation @ offset, _quaternion(whole))
        self.log.append({side: arm.forward(side, joints)[0] for side, (joints, _) in action.items()})
        self.last = action
        self.feel(action, before)
        if self.water:
            self.run_out()

    def run_out(self) -> None:
        """A rough stand-in for the water: past an angle that grows as the bottle empties, it runs into a mug."""
        position, quaternion = self.at["bottle"]
        axis = rotation_of(quaternion)[:, 2]
        tilt = math.degrees(math.acos(float(np.clip(axis[2], -1, 1))))
        left = self.water["bottle"]
        flow = min(left, 0.0001 * max(0.0, tilt - 84 - 45 * (1 - left / layouts.water_of(self.scene))), 0.0015)
        if flow > 0:
            mouth = position + self.scene["bottle"].size[2] * axis
            for name, (place, facing) in self.at.items():
                middle = place[:2] + rotation_of(facing)[:2, :2] @ layouts.MUG_AXIS
                if name.startswith("mug") and np.hypot(*(mouth[:2] - middle)) < layouts.MUG_RADIUS:
                    self.water[name] = self.water.get(name, 0.0) + flow
            self.water["bottle"] = left - flow

    def level(self, mug: str) -> float:
        solids = layouts.solids_of(self.scene).items()
        inside = [size for name, size in solids if layouts.goes_in(size) and self.over(name, mug)]
        return layouts.level_with(self.water.get(mug, 0.0), inside)

    def spilled(self) -> float:
        return 1.0 - sum(self.water.values()) / layouts.water_of(self.scene)

    def feel(self, action, before) -> None:
        """Note what the hands and their loads run into; ``before`` is where the loads were one command ago."""
        everything = [(n, item, self.at[n][0], rotation_of(self.at[n][1])) for n, item in self.scene.items()]
        for side, (joints, opening) in action.items():
            held, width = self.between.get(side, ("", 0.0))
            opening = max(opening, arm.command_for(width))
            others = [entry for entry in everything if entry[0] != held]
            for name, depth in touch.hits(side, joints, opening, others, wary=self.wary).items():
                self._note(f"the {side} hand", name, depth)
        if (depth := touch.crossing({s: a[0] for s, a in action.items()}, {s: a[1] for s, a in action.items()})) > 0:
            self._note("one arm", "the other", depth)
        for carried in {name for name, _, _ in self.carried.values()}:
            others = [entry for entry in everything if entry[0] != carried]
            position, rotation = self.at[carried][0], rotation_of(self.at[carried][1])
            if self.sway and np.linalg.norm((position - before[carried])[:2]) > 0.004:
                position = position - (0.0, 0.0, self.sway)
            for name, depth in touch.bumps(self.scene[carried], position, rotation, others).items():
                self._note(carried, name, depth)

    def _note(self, what: str, name: str, depth: float) -> None:
        if depth > self.hits.get((what, name), (0.0, 0))[0]:
            self.hits[what, name] = (depth, len(self.log))

    def pose(self, name):
        return self.at[name]

    def closing(self, side, name, width) -> None:
        self.between[side] = (name, width)

    def missed(self, side, name) -> bool:
        return False

    def fingers(self, side) -> float:
        return 0.0

    def grasped(self, side, name) -> None:
        tip, rotation, _ = arm.forward(side, self.last[side][0])
        position, quaternion = self.at[name]
        self.carried[side] = (name, rotation.T @ (position - tip), rotation.T @ rotation_of(quaternion))

    def released(self, side, name) -> None:
        self.carried.pop(side)
        self.between.pop(side, None)
        if name in layouts.SOLIDS and any(self.over(name, mug) for mug in ("mug_a", "mug_b")):
            # Nothing falls on paper, but this has to get out of the way.
            goes_in = layouts.goes_in(self.scene[name].size)
            self.at[name][0][2] = layouts.MUG_FLOOR + (0.0 if goes_in else layouts.MUG_DEPTH)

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
