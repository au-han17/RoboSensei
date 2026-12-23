"""Turn a scripted execution into joint commands, for the simulator or for a stand-in without physics.

An execution is a function ``script(hands, scene)``: ``scene`` is the sampled start scene, ``hands`` a
:class:`Hands`, which reads object poses from its world and sends one command per step (25 per second), like a
policy. The world is either the running simulator (``rollout.py``) or :class:`Paper`, in which a closed hand
carries what is between its fingers and nothing else moves. Paper runs in milliseconds, so every waypoint of
every execution is checked for reach on many seeds before the simulator is started (``dry.py``).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
import math

import numpy as np

from kata.geometry import quat_multiply, quat_rotate
from task.RoboDojo.next_gen.pilots import arm, layouts

STEP = 0.04  # seconds per command
SIDES = ("left", "right")
JOINT_STEP = 0.09  # largest joint change per command, 2.25 rad/s
FAST, SLOW = 0.35, 0.10  # fingertip speed in free space and near objects, m/s
TURN = 0.08  # largest rotation of the hand per command, rad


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
        self.steps = 0

    # One command per call ---------------------------------------------------------------------------------

    def send(self, count: int = 1) -> None:
        for _ in range(count):
            self.world.command({side: (self.joints[side], self.opening[side]) for side in SIDES})
            self.steps += 1

    def wait(self, seconds: float) -> None:
        self.send(max(1, round(seconds / STEP)))

    def grip(self, side: str, width: float, seconds: float = 0.24) -> None:
        """Open or close to ``width`` metres between the pads; 0 squeezes whatever is in between."""
        start, end = self.opening[side], float(np.clip(width / arm.OPENING, 0.0, 1.0))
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
        count = max(1, math.ceil(max(np.linalg.norm(target - start) / (speed * STEP), angle / TURN)))
        for i in range(1, count + 1):
            ease = i / count
            goal = arm.inverse(
                side, start + ease * (target - start), _about(axis, ease * angle) @ facing, self.joints[side]
            )
            if goal is None:
                raise Unreachable(f"{side} hand at {np.round(start + ease * (target - start), 3).tolist()} on a line")
            self._to(side, goal)

    def _to(self, side: str, goal: np.ndarray) -> None:
        start = self.joints[side].copy()
        count = max(1, math.ceil(np.abs(goal - start).max() / JOINT_STEP))
        for i in range(1, count + 1):
            self.joints[side] = start + (goal - start) * i / count
            self.send()

    def swing(self, side: str, target, rotation, over: float = 0.0) -> None:
        """To a pose far away: up to height ``over`` if the hand is lower, across, and down.

        Where the arm cannot hold the hand that high above the target, it arrives as high as it can.
        """
        start, _ = self.tip(side)
        target = np.asarray(target, dtype=float)
        if start[2] < over - 0.01:
            self.up(side, over)
        for height in (*np.arange(over, target[2], -0.01), target[2]):
            goal = arm.inverse(side, [*target[:2], height], rotation, self.joints[side])
            if goal is not None:
                break
        else:
            raise Unreachable(f"{side} hand at {np.round(target, 3).tolist()}")
        self._to(side, goal)
        self.line(side, target, rotation)

    def home(self, side: str) -> None:
        """Back to the start pose: up first, then all joints together."""
        self.up(side, 0.18)
        self._to(side, arm.HOME.copy())

    # Objects ----------------------------------------------------------------------------------------------

    def pose(self, name: str) -> tuple[np.ndarray, np.ndarray]:
        return self.world.pose(name)

    def take(
        self, side: str, name: str, grip: Grip, *, above: float = 0.06, over: float = 0.0, squeeze: float = 0.0
    ) -> None:
        """Grasp an object: hover, open just wide enough, go down, close."""
        position, quaternion = self.pose(name)
        turned = rotation_of(quaternion)
        point, facing = position + turned @ grip.offset, turned @ grip.rotation
        hover = point - above * facing[:, 0]
        self.opening[side] = min(1.0, grip.width / arm.OPENING)
        self.swing(side, hover, facing, over=over or hover[2])
        self.line(side, point, facing, SLOW)
        self.grip(side, squeeze)
        self.wait(0.12)
        self.holding[side] = (name, grip)
        self.world.grasped(side, name)

    def put(self, side: str, position, yaw: float, *, over: float, drop: float = 0.002, leave: float = 0.06) -> None:
        """Set the held object down upright at ``position`` (its footprint centre) with heading ``yaw``."""
        self.bring(side, position, yaw, over=over, above=drop)
        self.release(side, leave)

    def bring(self, side: str, position, yaw: float, *, over: float, above: float = 0.0) -> None:
        point, facing = self.hand_for(side, position, yaw)
        high = above > 0.05  # let go from here: nothing to approach
        self.swing(side, point + (0, 0, above if high else above + 0.05), facing, over=over)
        if not high:
            self.line(side, point + (0, 0, 0.03 + above), facing)
        self.line(side, point + (0, 0, above), facing, SLOW)
        self.wait(0.12)

    def hand_for(self, side: str, position, yaw: float) -> tuple[np.ndarray, np.ndarray]:
        """Where the hand has to be for the object it holds to stand at ``position`` with heading ``yaw``."""
        _, grip = self.holding[side]
        turned = about_z(yaw)
        return np.asarray(position, dtype=float) + turned @ grip.offset, turned @ grip.rotation

    def release(self, side: str, leave: float = 0.06) -> None:
        name, grip = self.holding.pop(side)
        self.grip(side, min(arm.OPENING, grip.width))
        self.world.released(side, name)
        self.wait(0.08)
        self.back(side, leave, least=min(leave, 0.05))

    def back(self, side: str, distance: float, least: float) -> None:
        """Back along the hand's own direction, at least ``least`` and up to ``distance`` where the arm allows it."""
        position, facing = self.tip(side)
        gone = self._free_way(side, -facing[:, 0], distance)
        if gone < least - 1e-6:
            raise Unreachable(f"{side} hand cannot back off from {np.round(position, 3).tolist()}")
        self.line(side, position - gone * facing[:, 0], facing)

    def up(self, side: str, height: float) -> None:
        """Straight up to ``height``, or as far as the arm gets with the hand turned as it is."""
        position, _ = self.tip(side)
        gone = self._free_way(side, np.array([0.0, 0.0, 1.0]), height - position[2])
        if gone > 0:
            self.line(side, position + (0, 0, gone))

    def _free_way(self, side: str, direction: np.ndarray, distance: float) -> float:
        """How much of ``distance`` the fingertips can go in a straight line with the hand turned as it is."""
        position, facing = self.tip(side)
        near, gone = self.joints[side], 0.0
        while gone < distance:
            step = min(distance, gone + 0.01)
            near = arm.inverse(side, position + step * direction, facing, near)
            if near is None:
                break
            gone = step
        return gone


def grips(item: layouts.Item, height: float, closing: Iterable[float], *, pitches=(90, 75, 60, 50), width=None):
    """Grasps of an object ``height`` above its underside, for hands that close along the given headings."""
    for pitch in pitches:
        for angle in closing:
            rotation = arm.down(angle) if pitch == 90 else arm.hand(pitch, angle)
            across = (
                abs(math.cos(math.radians(angle))) * item.size[0] + abs(math.sin(math.radians(angle))) * item.size[1]
            )
            yield Grip(np.array([0.0, 0.0, height]), rotation, (width or across) + 0.02)


def reaches(side: str, grip: Grip, position, yaw: float, *, above: float = 0.06, high: float = 0.06):
    """Joints with which ``side`` holds the object at this pose, else None.

    The hand must also reach the point ``above`` back along its own direction and the one ``high`` straight up.
    """
    turned = about_z(yaw)
    point, facing = np.asarray(position, dtype=float) + turned @ grip.offset, turned @ grip.rotation
    joints = arm.inverse(side, point, facing)
    if joints is None:
        return None
    for leg in (np.array([0.0, 0.0, high]), -above * facing[:, 0]):
        if any(arm.inverse(side, point + share * leg, facing, joints) is None for share in (0.25, 0.5, 0.75, 1.0)):
            return None
    return joints


def choose(sides: Iterable[str], poses, options, *, above: float = 0.06, high: float = 0.06):
    """The first arm and grasp that reach the object in every one of ``poses``, as ``(side, grip)``, or None.

    A pose is ``(position, yaw in degrees)``, or ``(position, yaw, high)`` where the hand has to get higher than
    elsewhere; ``options`` are grasps, best first.
    """
    options = list(options)
    for grip in options:
        for side in sides:
            if all(
                reaches(side, grip, *pose[:2], above=above, high=pose[2] if len(pose) > 2 else high) is not None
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

    def command(self, action) -> None:
        for side, (name, offset, turn) in self.carried.items():
            tip, rotation, _ = arm.forward(side, action[side][0])
            whole = rotation @ turn
            self.at[name] = (tip + rotation @ offset, _quaternion(whole))
        self.log.append({side: arm.forward(side, joints)[0] for side, (joints, _) in action.items()})
        self.last = action

    def pose(self, name):
        return self.at[name]

    def grasped(self, side, name) -> None:
        tip, rotation, _ = arm.forward(side, self.last[side][0])
        position, quaternion = self.at[name]
        self.carried[side] = (name, rotation.T @ (position - tip), rotation.T @ rotation_of(quaternion))

    def released(self, side, name) -> None:
        self.carried.pop(side)


def _upright(yaw: float) -> np.ndarray:
    half = math.radians(yaw) / 2
    return np.array([math.cos(half), 0.0, 0.0, math.sin(half)])


def _quaternion(r: np.ndarray) -> np.ndarray:
    axis, angle = _between(np.eye(3), r)
    return quat_multiply([math.cos(angle / 2), *(math.sin(angle / 2) * axis)], [1, 0, 0, 0])
