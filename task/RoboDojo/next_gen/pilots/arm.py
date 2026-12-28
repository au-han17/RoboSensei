"""Kinematics of the two X5 arms without a simulator: where the fingertips are, and joints that put them there.

Used to check that every pose an execution needs can be reached on every seed (``claims.py``) and to turn the
waypoints of a scripted execution into joint commands. The link lengths are those of
``Assets/Robots/x5/X5A.urdf``; the forward model is compared with poses read from the simulator in ``check``.

    python -m task.RoboDojo.next_gen.pilots.arm

Positions are in the frame of the pilots, see ``layouts.py``. A grasp is given by
the point between the fingertips, the direction the hand points in, and the line along which it closes.
"""

from __future__ import annotations

import math

import numpy as np

BASE = {"left": (-0.3, -0.45, 0.0), "right": (0.3, -0.45, 0.0)}  # each faces +y
# Per joint: offset from the previous one, whether the frame flips about x, and the axis it turns about.
CHAIN = (
    ((0.0, 0.0, 0.0605), 1, (0, 0, 1)),
    ((0.02, 0.0, 0.04), 1, (0, 1, 0)),
    ((-0.264, 0.0, 0.0), -1, (0, 1, 0)),
    ((0.245, 0.0, -0.056), 1, (0, 1, 0)),
    ((0.06775, 0.0005, -0.0865), 1, (0, 0, 1)),
    ((0.02895, 0.0, 0.0865), -1, (1, 0, 0)),
)
TIP = 0.1576  # from link6 to the very end of the fingers, along its x axis
GRASP = 0.145  # to the middle of the finger pads (gripper_bias of the robot config)
SCALE = (-0.010, 0.044)  # joint position of a finger at gripper command 0 and 1 (gripper_scale)
OPENING = 2 * SCALE[1]  # largest distance between the pads
# The URDF allows several turns. These keep the arm in the postures it can take without folding into itself.
LOW = np.array([-2.0, 0.0, 0.0, -1.7, -1.6, -3.1])
HIGH = np.array([2.0, 3.6, 3.2, 1.7, 1.6, 3.1])
EDGE = 1e-6
HOME = np.zeros(6)
ASIDE = {side: np.array([turn, 0.0, 0.0, 0.0, 0.0, 0.0]) for side, turn in (("left", 1.2), ("right", -1.2))}


def slide(command: float) -> float:
    """How far each finger is from the middle, in metres, for a gripper command from 0 to 1.

    The command runs from -10 to 44 mm (``gripper_scale``), so the fingers have met at 0.185 already; what is
    below that is the squeeze on an object.
    """
    return max(0.0, SCALE[0] + (SCALE[1] - SCALE[0]) * command)


def command_for(width: float) -> float:
    """The gripper command that leaves ``width`` metres between the pads; 0, a firm squeeze, for no width."""
    if width <= 0:
        return 0.0
    return min(1.0, (width / 2 - SCALE[0]) / (SCALE[1] - SCALE[0]))


def _turn(axis, angle) -> np.ndarray:
    c, s = math.cos(angle), math.sin(angle)
    if axis[0]:
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis[1]:
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


FACING = _turn((0, 0, 1), math.pi / 2)
FLIP = np.diag([1.0, -1.0, -1.0])


def place(side: str, joints, reach: float = GRASP) -> tuple[np.ndarray, np.ndarray]:
    """Position ``reach`` along the hand and its rotation (columns: pointing, closing, up)."""
    x, y, z = BASE[side]
    # The columns of the rotation; plain numbers are ten times faster here than small arrays.
    ax, ay, az, bx, by, bz, cx, cy, cz = 0.0, 1.0, 0.0, -1.0, 0.0, 0.0, 0.0, 0.0, 1.0
    for ((ox, oy, oz), flip, axis), angle in zip(CHAIN, joints, strict=True):
        x, y, z = x + ax * ox + bx * oy + cx * oz, y + ay * ox + by * oy + cy * oz, z + az * ox + bz * oy + cz * oz
        if flip < 0:
            bx, by, bz, cx, cy, cz = -bx, -by, -bz, -cx, -cy, -cz
        c, s = math.cos(angle), math.sin(angle)
        if axis[2]:
            ax, ay, az, bx, by, bz = (
                *(c * ax + s * bx, c * ay + s * by, c * az + s * bz),
                *(c * bx - s * ax, c * by - s * ay, c * bz - s * az),
            )
        elif axis[1]:
            ax, ay, az, cx, cy, cz = (
                *(c * ax - s * cx, c * ay - s * cy, c * az - s * cz),
                *(c * cx + s * ax, c * cy + s * ay, c * cz + s * az),
            )
        else:
            bx, by, bz, cx, cy, cz = (
                *(c * bx + s * cx, c * by + s * cy, c * bz + s * cz),
                *(c * cx - s * bx, c * cy - s * by, c * cz - s * bz),
            )
    tip = np.array([x + reach * ax, y + reach * ay, z + reach * az])
    return tip, np.array([[ax, bx, cx], [ay, by, cy], [az, bz, cz]])


def links(side: str, joints: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Origins (rows, 6, 3) and rotations (rows, 6, 3, 3) of all six links, for many rows of joints at once."""
    rows, (c, s) = len(joints), (np.cos(joints), np.sin(joints))
    position, rotation = np.broadcast_to(BASE[side], (rows, 3)), np.broadcast_to(FACING, (rows, 3, 3))
    origins, turned = np.empty((rows, 6, 3)), np.empty((rows, 6, 3, 3))
    for i, (offset, flip, axis) in enumerate(CHAIN):
        position = position + rotation @ np.array(offset)
        first, second = {0: (1, 2), 1: (2, 0), 2: (0, 1)}[axis.index(1)]
        rotation = rotation @ FLIP if flip < 0 else rotation.copy()
        one, other = rotation[:, :, first].copy(), rotation[:, :, second].copy()
        rotation[:, :, first] = c[:, i, None] * one + s[:, i, None] * other
        rotation[:, :, second] = c[:, i, None] * other - s[:, i, None] * one
        origins[:, i], turned[:, i] = position, rotation
    return origins, turned


def forward(side: str, joints, reach: float = GRASP):
    """Position ``reach`` along the hand, its rotation (columns: pointing, closing, up) and the Jacobian."""
    position, rotation = np.array(BASE[side], dtype=float), FACING
    origins, axes = [], []
    for (offset, flip, axis), angle in zip(CHAIN, joints, strict=True):
        position = position + rotation @ np.array(offset)
        if flip < 0:
            rotation = rotation @ FLIP
        origins.append(position)
        axes.append(rotation @ np.array(axis, dtype=float))
        rotation = rotation @ _turn(axis, angle)
    tip = position + reach * rotation[:, 0]
    axes, origins = np.array(axes), np.array(origins)
    return tip, rotation, np.concatenate([np.cross(axes, tip - origins), axes], axis=1).T


def bones(side: str, joints) -> np.ndarray:
    """The elbow, the joints of the wrist and the end of the fingers, as points along the arm."""
    position, rotation, points = np.array(BASE[side], dtype=float), FACING, []
    for (offset, flip, axis), angle in zip(CHAIN, joints, strict=True):
        position = position + rotation @ np.array(offset)
        points.append(position)
        rotation = rotation @ (FLIP if flip < 0 else np.eye(3)) @ _turn(axis, angle)
    return np.array([*points[2:], position + TIP * rotation[:, 0]])


def forearm(side: str, joints) -> list[tuple[np.ndarray, np.ndarray]]:
    """Origin and rotation of the three links between the elbow and the hand (link3 to link5)."""
    position, rotation, frames = np.array(BASE[side], dtype=float), FACING, []
    for (offset, flip, axis), angle in zip(CHAIN, joints, strict=True):
        position = position + rotation @ np.array(offset)
        rotation = rotation @ (FLIP if flip < 0 else np.eye(3)) @ _turn(axis, angle)
        frames.append((position, rotation))
    return frames[2:5]


def hand(point_down: float, heading: float, closing: float = 0.0) -> np.ndarray:
    """Rotation of a hand that points ``point_down`` degrees below the horizontal towards ``heading`` (degrees,
    0 = away from the robot, positive = to its left) and is rolled by ``closing`` degrees about that direction.

    At 90 degrees down and no roll the fingers close along the x axis for heading 0.
    """
    pitch, yaw = math.radians(point_down), math.radians(heading)
    base = _turn((0, 0, 1), yaw) @ FACING @ _turn((0, 1, 0), pitch)
    return base @ _turn((1, 0, 0), math.radians(closing))


def down(closing: float) -> np.ndarray:
    """A hand pointing straight down whose fingers close along ``closing`` degrees from the x axis."""
    c, s = math.cos(math.radians(closing)), math.sin(math.radians(closing))
    pointing, along = np.array([0.0, 0.0, -1.0]), np.array([c, s, 0.0])
    return np.column_stack([pointing, along, np.cross(pointing, along)])


# Closed form. Joints 2, 3 and 4 turn about parallel axes, so between the shoulder and the wrist the arm moves in
# a vertical plane that joint 1 turns towards the wrist; joint 5 swings the hand out of that plane, joint 6 rolls it.
SHOULDER = (0.02, 0.1005)  # in the plane, from the base
UPPER = 0.264
FORE, BEND = math.hypot(0.245, 0.056), math.atan2(0.056, 0.245)
WRIST, SIDE, KNUCKLE = 0.06775, 0.0005, 0.02895


def inverse(side: str, target, rotation, near=None, reach: float = GRASP):
    """Joints for a hand pose (elbow up, facing the target), or None if the arm cannot take it.

    ``near`` only decides between two rolls of the hand that differ by a full turn.
    """
    pointing = rotation[:, 0]
    x, y, z = np.asarray(target, dtype=float) - BASE[side] - (reach + KNUCKLE) * pointing
    x, y = y, -x  # the arm faces +y
    dx, dy, dz = pointing[1], -pointing[0], pointing[2]
    flat = math.hypot(x, y)
    if flat < 0.03:
        return None
    first = math.atan2(y, x) + math.asin(SIDE / flat)
    c, s = math.cos(first), math.sin(first)
    aside = -s * dx + c * dy
    if abs(aside) > 0.9999:
        return None
    fifth = -math.asin(aside)
    pitch = math.atan2(dz, c * dx + s * dy)
    along = c * x + s * y - WRIST * math.cos(pitch) - SHOULDER[0]
    height = z - WRIST * math.sin(pitch) - SHOULDER[1]
    distance = math.hypot(along, height)
    if not abs(UPPER - FORE) + 1e-6 < distance < UPPER + FORE - 1e-6:
        return None
    upper = math.atan2(height, along) + math.acos((UPPER**2 + distance**2 - FORE**2) / (2 * UPPER * distance))
    fore = math.atan2(height - UPPER * math.sin(upper), along - UPPER * math.cos(upper))
    second = (math.pi - upper + math.pi / 2) % (2 * math.pi) - math.pi / 2
    slope = fore - BEND
    third = (slope + second + math.pi / 2) % (2 * math.pi) - math.pi / 2
    fourth = (pitch - slope + math.pi) % (2 * math.pi) - math.pi
    # How far the hand is rolled from where the first five joints leave it: along its second and third axis there.
    (cp, sp), (c5, s5) = (math.cos(pitch), math.sin(pitch)), (math.cos(fifth), math.sin(fifth))
    ahead = (-s * cp, c * cp, sp)
    closing = rotation[:, 1].tolist()
    along_second = (s5 * ahead[0] - c5 * c, s5 * ahead[1] - c5 * s, s5 * ahead[2])
    along_third = (s * sp, -c * sp, cp)
    sixth = math.atan2(
        sum(u * v for u, v in zip(along_third, closing, strict=True)),
        sum(u * v for u, v in zip(along_second, closing, strict=True)),
    )
    joints = np.array([first, second, third, fourth, fifth, sixth])
    if near is not None:
        for other in (sixth - 2 * math.pi, sixth + 2 * math.pi):
            if LOW[5] <= other <= HIGH[5] and abs(other - near[5]) < abs(joints[5] - near[5]):
                joints[5] = other
    # A folded elbow is exactly at its limit, as at home, and rounding must not put it beyond.
    return np.clip(joints, LOW, HIGH) if (joints > LOW - EDGE).all() and (joints < HIGH + EDGE).all() else None


def check() -> None:
    """Compare with link6 at home as read from Isaac Sim 6.1, and solve poses the solver has to find back."""
    position, rotation, _ = forward("left", HOME, 0.0)
    assert np.allclose(position, (-0.2995, -0.3523, 0.9215 - 0.765), atol=2e-4), position
    assert np.allclose(rotation, FACING, atol=1e-3), rotation
    rng, found, inside = np.random.default_rng(0), 0, 0
    for _ in range(2000):
        joints = rng.uniform(LOW, HIGH)
        point, rotation, jacobian = forward("right", joints)
        step = rng.normal(size=6) * 1e-6
        assert np.allclose(forward("right", joints + step)[0] - point, jacobian[:3] @ step, atol=1e-10)
        solved = inverse("right", point, rotation, near=joints)
        wrist = point - (GRASP + KNUCKLE) * rotation[:, 0] - BASE["right"]
        ahead = -wrist[0] * math.sin(joints[0]) + wrist[1] * math.cos(joints[0])
        inside += ahead > 0.03 and joints[2] < math.pi - BEND  # the postures the closed form covers
        if solved is not None:
            found += 1
            back, turned, _ = forward("right", solved)
            assert np.allclose(back, point, atol=1e-9) and np.allclose(turned, rotation, atol=1e-9)
    print(f"arm: forward model matches the simulator at home; {found} of 2000 random poses solved, {inside} expected")
    assert found >= inside


if __name__ == "__main__":
    check()
