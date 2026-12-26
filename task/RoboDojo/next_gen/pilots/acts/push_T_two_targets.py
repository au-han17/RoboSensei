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
    """Poses along a polyline: the block turns evenly on the way, or first to the heading a goal has as third entry."""
    if len(goals) > 1 and len(goals[0]) == 3:
        bend = goals[0]
        middle = start[1] + (bend[2] - start[1] + 180.0) % 360.0 - 180.0
        return path(start, middle, [bend[:2]], count) + path((bend[:2], middle), end, goals[1:], count)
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


def way(scene, small_from, room: float = 1.0):
    """The matching T's way to its pad, past the spare one and the big one at home, with ``room`` times the space it
    needs whichever way it is turned. Every scene has one."""
    pad, block = scene["outline_big"], scene["t_match"]
    home = layouts.tee("big", "t_big", *pad.pos[:2], pad.yaw)
    found = layouts.way_round(
        small_from, scene["outline_small"].pos, [scene["t_spare"], home], room * layouts.passing(block)
    )[0]
    if not found:
        raise Unreachable("no way for t_match past the other blocks")
    return found


def narrow_way(hands: Hands, scene, name: str, room: float = 0.006) -> list:
    """The shortest way of a small block to the smaller pad on which it stays ``room`` clear of the others, turning
    evenly or by some part before the bend. It gets through gaps that ``way`` thinks too narrow."""
    (spot, quaternion), pad = hands.pose(name), scene["outline_small"]
    size = {"8.0": "small", "9.6": "medium"}[f"{100 * scene[name].size[0]:.1f}"]
    begin, goal = (np.asarray(spot[:2]), yaw_of(quaternion)), np.asarray(pad.pos[:2])
    others = [
        replace(scene[n], pos=tuple(hands.pose(n)[0]), yaw=yaw_of(hands.pose(n)[1]))
        for n in ("t_big", "t_spare", "t_match")
        if n != name
    ]
    x, y = np.meshgrid(np.arange(-0.38, 0.381, 0.02), np.arange(-0.34, 0.031, 0.02))
    bends = np.stack([x.ravel(), y.ravel()], axis=1)
    lengths = np.linalg.norm(bends - begin[0], axis=1) + np.linalg.norm(bends - goal, axis=1)
    near = [bends[i] for i in np.argsort(lengths) if lengths[i] < 1.6 * lengths.min()]
    turn = (pad.yaw - begin[1] + 180.0) % 360.0 - 180.0
    ways = [[goal], *([bend, goal] for bend in near)]
    ways += [[np.append(bend, begin[1] + part * turn), goal] for bend in near for part in (0.0, 0.33, 0.67, 1.0)]
    for goals in ways:
        poses = path(begin, pad.yaw, goals)
        if all(layouts.clear(layouts.tee(size, name, *p, yaw), other) >= room for p, yaw in poses for other in others):
            return goals
    raise Unreachable(f"no way for {name} past the other blocks")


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


def onto_small_pad(hands: Hands, scene, name: str, goals, **how) -> None:
    slide(hands, scene, name, goals, scene["outline_small"].yaw, **how)


def right_blocks(hands: Hands, scene, **how) -> None:
    big_home(hands, scene, **how)
    onto_small_pad(hands, scene, "t_match", way(scene, hands.pose("t_match")[0]), **how)


def looks_then_nudges(hands: Hands, scene) -> None:
    """The matching block ends 5.5 mm off; the hands go up, wait for a look and put it right."""
    big_home(hands, scene)
    *bends, goal = way(scene, hands.pose("t_match")[0])
    onto_small_pad(hands, scene, "t_match", [*bends, np.asarray(goal[:2]) + (0.0055, 0.0)])
    hands.wait(2.0)
    onto_small_pad(hands, scene, "t_match", [goal])


def big_aside_first(hands: Hands, scene) -> None:
    """The big block goes most of the way, off the small pad; it comes home last."""
    begin, whole, matching = hands.pose("t_big")[0], big_way(hands, scene), hands.pose("t_match")[0]

    def aside(share: float):
        def action(twin: Hands) -> None:
            slide(twin, scene, "t_big", first_part(begin, whole, share), scene["outline_big"].yaw)
            onto_small_pad(twin, scene, "t_match", way(scene, matching))

        return action

    # Not so near that the block that comes next pushes it.
    if not hands.first_clean(scene, map(aside, (0.62, 0.75, 0.88)), fine=0.001):
        raise Unreachable("no place on the way of the big block where it is out of the way")
    big_home(hands, scene)


def wrong_block(hands: Hands, scene) -> None:
    big_home(hands, scene)
    onto_small_pad(hands, scene, "t_spare", narrow_way(hands, scene, "t_spare"))


def wrong_then_corrects(hands: Hands, scene) -> None:
    wrong_block(hands, scene)
    back = scene["t_spare"]
    slide(hands, scene, "t_spare", [back.pos], back.yaw)
    onto_small_pad(hands, scene, "t_match", way(scene, hands.pose("t_match")[0]))


def straight_through(hands: Hands, scene) -> None:
    big_home(hands, scene)
    onto_small_pad(hands, scene, "t_match", [scene["outline_small"].pos])


def squeezes_past(hands: Hands, scene) -> None:
    big_home(hands, scene)
    onto_small_pad(hands, scene, "t_match", way(scene, hands.pose("t_match")[0], room=0.5))


def big_straight_through(hands: Hands, scene) -> None:
    slide(hands, scene, "t_big", [scene["outline_big"].pos], scene["outline_big"].yaw)
    onto_small_pad(hands, scene, "t_match", way(scene, hands.pose("t_match")[0]))


def shoves_the_big_one(hands: Hands, scene) -> None:
    onto_small_pad(hands, scene, "t_match", way(scene, hands.pose("t_match")[0]))
    big_home(hands, scene)


ACTS = {
    "right_blocks": right_blocks,
    "leaning_hand": partial(right_blocks, pitch=65.0),
    "looks_then_nudges": looks_then_nudges,
    "big_aside_first": big_aside_first,
    "near_block": wrong_block,
    "far_block": wrong_block,
    "near_block_then_corrects": wrong_then_corrects,
    "straight_through": straight_through,
    "squeezes_past": squeezes_past,
    "big_straight_through": big_straight_through,
    "shoves_the_big_one": shoves_the_big_one,
    "big_only": big_home,
}
