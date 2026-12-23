"""Robot motion for the push T pilot: blocks are taken by the stem and slid along the table, never lifted."""

from __future__ import annotations

from dataclasses import replace
from functools import partial

import numpy as np

from task.RoboDojo.next_gen.pilots import arm, layouts
from task.RoboDojo.next_gen.pilots.moves import Grip, Hands, Unreachable, about_z, yaw_of

SLIDE = 0.12  # m/s
UP = 0.045  # the hand leaves a block this far upwards; blocks are at most 2.4 cm high
FLOOR = 0.003 + arm.TIP - arm.GRASP  # height of the pads' middle with the fingertips 3 mm above the table


def holds(item: layouts.Item, pitch: float = 90.0):
    """Grasps for a hand pointing straight down: across the stem, which runs along +x, or across the bar.

    At another ``pitch`` the hand leans along the stem, so far that its palm stays above the table.
    """
    length, width = item.size[:2]
    if pitch != 90.0:
        for angle in (90.0, 270.0):
            yield Grip(np.array([length * 0.18, 0.0, FLOOR + 0.003]), arm.hand(pitch, angle), width / 3 + 0.02)
        return
    for angle in (90.0, 270.0):
        yield Grip(np.array([length * 0.18, 0.0, FLOOR]), arm.down(angle), width / 3 + 0.02)
    for angle in (0.0, 180.0):  # beside the stem, where both faces of the bar are free
        for side in (-1, 1):
            yield Grip(np.array([-length * 3 / 8, side * width * 0.36, FLOOR]), arm.down(angle), length / 4 + 0.02)


def hand_at(grip: Grip, position, yaw: float):
    turned = about_z(yaw)
    return np.array([*position[:2], 0.0]) + turned @ grip.offset, turned @ grip.rotation


def path(start, end, goals, count=12):
    """Poses along a polyline: the block turns evenly on the way."""
    points = [np.asarray(start[0][:2]), *[np.asarray(g[:2]) for g in goals]]
    lengths = [float(np.linalg.norm(b - a)) for a, b in zip(points, points[1:])]
    total, turn = max(sum(lengths), 1e-6), (end - start[1] + 180.0) % 360.0 - 180.0
    poses, done = [], 0.0
    for a, b, length in zip(points, points[1:], lengths):
        for i in range(1, count + 1):
            poses.append((a + (b - a) * i / count, start[1] + turn * (done + length * i / count) / total))
        done += length
    return poses


def stretch(side: str, grip: Grip, poses) -> int:
    """How many of ``poses`` one hold covers: reachable without a jump, and the hand can leave at the end."""
    before, covered = None, 0
    for index, pose in enumerate(poses):
        point, facing = hand_at(grip, *pose)
        joints = arm.inverse(side, point, facing, before)
        if joints is None or (before is not None and np.abs(joints - before).max() > 0.6):
            break
        leaves = arm.inverse(side, point + (0, 0, UP + 0.001), facing) is not None
        if index == 0 and not leaves:
            break
        if leaves:
            covered = index
        before = joints
    return covered


def slide(hands: Hands, scene, name: str, goals, yaw: float, pitch: float = 90.0) -> None:
    """Slide a block along ``goals`` and turn it to ``yaw``; the hands change where one no longer reaches."""
    position, quaternion = hands.pose(name)
    start = (position[:2], yaw_of(quaternion))
    poses = [start, *path(start, yaw, goals)]
    while len(poses) > 1:
        options = [
            (stretch(side, grip, poses), side, grip) for side in ("left", "right") for grip in holds(scene[name], pitch)
        ]
        covered, side, grip = max(options, key=lambda option: option[0])
        if not covered:
            raise Unreachable(f"no hand slides {name} on from {np.round(poses[0][0], 2).tolist()}")
        hands.make_way(side, *(spot for spot, _ in poses[: covered + 1]))
        hands.take(side, name, grip, above=UP, over=0.06)
        for pose in poses[1 : covered + 1]:
            hands.line(side, *hand_at(grip, *pose), SLIDE)
        hands.wait(0.2)
        hands.release(side, UP)
        poses = poses[covered:]
    hands.home(side)
    hands.all_home()  # the other one may have stepped aside


def way(scene, small_from):
    pad = scene["outline_big"]
    home = layouts.tee("big", "t_big", *pad.pos[:2], pad.yaw)
    return layouts.way_round(
        small_from, scene["outline_small"].pos, [scene["t_spare"], home], layouts.passing(scene["t_match"])
    )[0]


def big_way(hands: Hands, scene) -> list:
    """The big block goes round the two others where it would brush against one of them."""
    pad, start = scene["outline_big"], hands.pose("t_big")[0]
    others = [replace(scene[n], pos=tuple(hands.pose(n)[0])) for n in ("t_spare", "t_match")]
    return list(layouts.way_round(start, pad.pos, others, layouts.passing(scene["t_big"]), 1.12)[0] or [pad.pos])


def big_home(hands: Hands, scene, **how) -> None:
    slide(hands, scene, "t_big", big_way(hands, scene), scene["outline_big"].yaw, **how)


def first_part(start, goals, share: float) -> list:
    """The first ``share`` of the way from ``start`` along ``goals``."""
    points = [np.asarray(p[:2], dtype=float) for p in (start, *goals)]
    left, part = share * sum(float(np.linalg.norm(b - a)) for a, b in zip(points, points[1:])), []
    for a, b in zip(points, points[1:]):
        length = float(np.linalg.norm(b - a))
        part.append(a + min(1.0, left / max(length, 1e-9)) * (b - a))
        left -= length
        if left <= 0:
            break
    return part


def onto_small_pad(hands: Hands, scene, name: str, goals=None, **how) -> None:
    pad = scene["outline_small"]
    slide(hands, scene, name, goals or [pad.pos], pad.yaw, **how)


def right_blocks(hands: Hands, scene, **how) -> None:
    big_home(hands, scene, **how)
    onto_small_pad(hands, scene, "t_match", way(scene, hands.pose("t_match")[0]), **how)


def big_aside_first(hands: Hands, scene) -> None:
    """The big block goes most of the way, off the small pad; it comes home last."""
    part = first_part(hands.pose("t_big")[0], big_way(hands, scene), 0.62)
    slide(hands, scene, "t_big", part, scene["outline_big"].yaw)
    onto_small_pad(hands, scene, "t_match", way(scene, hands.pose("t_match")[0]))
    big_home(hands, scene)


def wrong_block(hands: Hands, scene) -> None:
    big_home(hands, scene)
    onto_small_pad(hands, scene, "t_spare")


def wrong_then_corrects(hands: Hands, scene) -> None:
    wrong_block(hands, scene)
    back = scene["t_spare"]
    slide(hands, scene, "t_spare", [back.pos], back.yaw)
    onto_small_pad(hands, scene, "t_match", way(scene, hands.pose("t_match")[0]))


def straight_through(hands: Hands, scene) -> None:
    big_home(hands, scene)
    onto_small_pad(hands, scene, "t_match")


def big_straight_through(hands: Hands, scene) -> None:
    slide(hands, scene, "t_big", [scene["outline_big"].pos], scene["outline_big"].yaw)
    onto_small_pad(hands, scene, "t_match", way(scene, hands.pose("t_match")[0]))


def shoves_the_big_one(hands: Hands, scene) -> None:
    onto_small_pad(hands, scene, "t_match", way(scene, hands.pose("t_match")[0]))
    big_home(hands, scene)


ACTS = {
    "right_blocks": right_blocks,
    "leaning_hand": partial(right_blocks, pitch=65.0),
    "big_aside_first": big_aside_first,
    "near_block": wrong_block,
    "far_block": wrong_block,
    "near_block_then_corrects": wrong_then_corrects,
    "straight_through": straight_through,
    "big_straight_through": big_straight_through,
    "shoves_the_big_one": shoves_the_big_one,
    "big_only": big_home,
}
