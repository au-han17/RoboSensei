"""How many hands get hold of the small bowl in the notch, with and without the doll that stands before it.

Every way of the hand across the rim is tried (``rim_hands``), with the kinematics of the arm and the shapes of the paper
test (``touch``): it must touch nothing, come in over the last 6 cm and lift the bowl by 5 cm.
"""

from __future__ import annotations

from functools import lru_cache
from itertools import product
import math

import numpy as np

from task.RoboDojo.next_gen.pilots import arm, touch
from task.RoboDojo.next_gen.pilots.layouts import Item


def inverse_many(side: str, targets: np.ndarray, rotations: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """``arm.inverse`` for many hands at once: joints (rows, 6), and which rows the arm can take."""
    pointing, closing = rotations[:, :, 0], rotations[:, :, 1]
    t = targets - np.array(arm.BASE[side]) - (arm.GRASP + arm.KNUCKLE) * pointing
    x, y, z, dx, dy, dz = t[:, 1], -t[:, 0], t[:, 2], pointing[:, 1], -pointing[:, 0], pointing[:, 2]
    flat = np.hypot(x, y)
    ok, flat = flat >= 0.03, np.maximum(flat, 0.03)
    first = np.arctan2(y, x) + np.arcsin(arm.SIDE / flat)
    c, s = np.cos(first), np.sin(first)
    aside = -s * dx + c * dy
    ok &= np.abs(aside) <= 0.9999
    fifth = -np.arcsin(np.clip(aside, -0.9999, 0.9999))
    pitch = np.arctan2(dz, c * dx + s * dy)
    along = c * x + s * y - arm.WRIST * np.cos(pitch) - arm.SHOULDER[0]
    height = z - arm.WRIST * np.sin(pitch) - arm.SHOULDER[1]
    distance = np.hypot(along, height)
    ok &= (distance > abs(arm.UPPER - arm.FORE) + 1e-6) & (distance < arm.UPPER + arm.FORE - 1e-6)
    distance = np.maximum(distance, 1e-3)
    bend = np.clip((arm.UPPER**2 + distance**2 - arm.FORE**2) / (2 * arm.UPPER * distance), -1, 1)
    upper = np.arctan2(height, along) + np.arccos(bend)
    fore = np.arctan2(height - arm.UPPER * np.sin(upper), along - arm.UPPER * np.cos(upper))
    second = (math.pi - upper + math.pi / 2) % (2 * math.pi) - math.pi / 2
    slope = fore - arm.BEND
    third = (slope + second + math.pi / 2) % (2 * math.pi) - math.pi / 2
    fourth = (pitch - slope + math.pi) % (2 * math.pi) - math.pi
    cp, sp, c5, s5 = np.cos(pitch), np.sin(pitch), np.cos(fifth), np.sin(fifth)
    second_axis = np.stack([-s5 * s * cp - c5 * c, s5 * c * cp - c5 * s, s5 * sp], axis=1)
    third_axis = np.stack([s * sp, -c * sp, cp], axis=1)
    sixth = np.arctan2((third_axis * closing).sum(axis=1), (second_axis * closing).sum(axis=1))
    joints = np.stack([first, second, third, fourth, fifth, sixth], axis=1)
    ok &= ((joints > arm.LOW - arm.EDGE) & (joints < arm.HIGH + arm.EDGE)).all(axis=1)
    return np.clip(joints, arm.LOW, arm.HIGH), ok


@lru_cache(maxsize=1)
def rim_hands() -> tuple[np.ndarray, np.ndarray]:
    """Every hand that closes across a wall: 24 places on the rim, 9 tilts from straight down to nearly level, 24 headings, 3
    rolls, either way round. The fingers may close up to 45 degrees off the straight line through the wall."""
    rotations, spots = [], []
    for at, tilt, yaw, roll, flip in product(
        range(0, 360, 15), range(0, 81, 10), range(-180, 180, 15), (-20, 0, 20), (1, -1)
    ):
        if tilt == 0 and yaw:
            continue
        out = np.array([math.cos(math.radians(at)), math.sin(math.radians(at)), 0.0])
        s, c = math.sin(math.radians(tilt)), math.cos(math.radians(tilt))
        pointing = np.array([-math.sin(math.radians(yaw)) * s, math.cos(math.radians(yaw)) * s, -c])
        across = out - (out @ pointing) * pointing
        if np.linalg.norm(across) < 1e-3:
            continue
        across /= np.linalg.norm(across)
        a = math.radians(roll)
        closing = math.cos(a) * across + math.sin(a) * np.cross(pointing, across)
        if closing @ out < math.cos(math.radians(45)):
            continue
        rotations.append(np.column_stack([pointing, flip * closing, np.cross(pointing, flip * closing)]))
        spots.append(out)
    return np.array(rotations), np.array(spots)


def is_clear(side: str, joints: np.ndarray, width: float, objects: list[Item], chunk: int = 1500) -> np.ndarray:
    """Which poses of the arm leave the table and these things alone, with the fingers ``width`` apart."""
    good = np.ones(len(joints), bool)
    for start in range(0, len(joints), chunk):
        part = joints[start : start + chunk]
        rows = len(part)
        still = [
            (
                i.name,
                i,
                np.tile(np.array(i.pos, float), (rows, 1)),
                np.tile(np.eye(3), (rows, 1, 1)),
                np.ones(rows, bool),
            )
            for i in objects
        ]
        for deep in touch.hits(side, arm.links(side, part), [arm.command_for(width)] * rows, still).values():
            good[start : start + chunk] &= deep <= 0
    return good


def comes_in(side: str, target: np.ndarray, rotations: np.ndarray, width: float, objects: list[Item]) -> np.ndarray:
    """Which hands can come in over the last 6 cm: along their own direction, from above, or halfway between."""
    good = np.zeros(len(target), bool)
    up = np.tile([0.0, 0.0, 1.0], (len(target), 1))
    half = up - rotations[:, :, 0]
    for way in (-rotations[:, :, 0], up, half / np.maximum(np.linalg.norm(half, axis=1), 1e-9)[:, None]):
        rest = np.nonzero(~good)[0]
        for back in (0.02, 0.04, 0.06):
            joints, ok = inverse_many(side, target[rest] + back * way[rest], rotations[rest])
            rest, joints = rest[ok], joints[ok]
            rest = rest[is_clear(side, joints, width, objects)]
        good[rest] = True
    return good


def ways_to_take(side: str, bowl: Item, others: list[Item], doll: Item) -> tuple[int, int]:
    """How many hands get hold of the rim without the doll, and how many of those are left with it."""
    rotations, spots = rim_hands()
    joints_of = []
    for depth in (0.010, 0.020):
        tip = np.array(bowl.pos) + (bowl.size[0] / 2 - 0.003) * spots + np.array([0.0, 0.0, bowl.size[2] - depth])
        target = tip - (arm.TIP - arm.GRASP) * rotations[:, :, 0]
        joints, ok = inverse_many(side, target, rotations)
        index = np.nonzero(ok)[0]
        fits = np.zeros(len(index), bool)
        for width in (0.02, 0.035, 0.05):
            rest = np.nonzero(~fits)[0]
            here = rest[is_clear(side, joints[index[rest]], width, [bowl, *others])]
            fits[here] = comes_in(side, target[index[here]], rotations[index[here]], width, [bowl, *others])
        index = index[fits]
        for step in (0.025, 0.05):
            up, ok = inverse_many(side, target[index] + (0, 0, step), rotations[index])
            index, up = index[ok], up[ok]
            index = index[is_clear(side, up, 0.006, others)]
        joints_of.append(joints[index])
    joints = np.concatenate(joints_of)
    left = np.zeros(len(joints), bool)
    for width in (0.02, 0.035, 0.05):
        left |= is_clear(side, joints, width, [doll])
    return len(joints), int(left.sum())
