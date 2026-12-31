"""Robot motion for the push T pilot: blocks are taken by the stem and slid along the table, never lifted."""

from __future__ import annotations

from dataclasses import replace
from functools import partial

import numpy as np

from task.RoboDojo.next_gen.pilots import arm, layouts
from task.RoboDojo.next_gen.pilots.moves import Grip, Hands, Paper, Unreachable, about_z, yaw_of

SLIDE = 0.12  # m/s
UP = 0.045  # the hand leaves a block this far upwards; blocks are 1.5 cm high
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


def path(start, end: float, points, count: int = 12) -> list[tuple[np.ndarray, float]]:
    """Poses along a polyline from ``start`` (position and heading); the block turns evenly on the way to ``end``."""
    points = [np.asarray(start[0][:2]), *[np.asarray(p[:2]) for p in points]]
    lengths = [float(np.linalg.norm(b - a)) for a, b in zip(points, points[1:])]
    total, turn = sum(lengths), (end - start[1] + 180.0) % 360.0 - 180.0
    if total < 0.002:  # on the spot
        return [(points[-1], start[1] + turn * i / count) for i in range(1, count + 1)]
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


def in_reach(item: layouts.Item, points, yaw: float) -> bool:
    """Whether upright hands, changing over where one no longer reaches, can slide a block along ``points`` to ``yaw``."""
    start = (np.array(item.pos), item.yaw)
    poses = [(start[0][:2], start[1]), *path(start, yaw, points)]
    while len(poses) > 1:
        covered = max(stretch(side, grip, poses) for side in ("left", "right") for grip in holds(item))
        if not covered:
            return False
        poses = poses[covered:]
    return True


def slide(
    hands: Hands, scene, name: str, points, yaw: float, *, pitch: float = 90.0, turn: str = "on the way", wary=None
) -> None:
    """Slide a block along ``points`` and turn it to ``yaw``: on the way, first where it lies, or last when it is there.
    The hands change where one no longer reaches. ``wary``: the blocks that they should stay away from, and how far."""
    position, quaternion = hands.pose(name)
    start = (position[:2], yaw_of(quaternion))
    if turn == "first":
        poses = path(start, yaw, [start[0]])
        poses += path(poses[-1], yaw, points)
    elif turn == "last":
        poses = path(start, start[1], points)
        poses += path(poses[-1], yaw, points[-1:])
    else:
        poses = path(start, yaw, points)
    poses = [start, *poses]
    while len(poses) > 1:
        options = [
            (stretch(side, grip, poses), side, grip) for side in ("left", "right") for grip in holds(scene[name], pitch)
        ]
        covered = max(option[0] for option in options)
        if not covered:
            raise Unreachable(f"no hand slides {name} on from {np.round(poses[0][0], 2).tolist()}")
        ways = [
            partial(one_hold, name=name, poses=poses[: count + 1], side=side, grip=grip)
            for count, side, grip in options
            if count == covered
        ]
        hands.first_clean(scene, ways, fine=0.001, wary=wary)
        poses = poses[covered:]
    hands.all_home()


def one_hold(hands: Hands, name: str, poses, side: str, grip: Grip) -> None:
    hands.make_way(side, *(spot for spot, _ in poses))
    hands.take(side, name, grip, above=UP, over=0.06)
    for pose in poses[1:]:
        hands.line(side, *hand_at(grip, *pose), SLIDE)
    hands.wait(0.2)
    hands.release(side, UP)


def now(hands: Hands, scene) -> dict[str, layouts.Item]:
    """The scene with the blocks where they are by now."""
    found = dict(scene)
    for name in layouts.TEES:
        position, quaternion = hands.pose(name)
        found[name] = replace(scene[name], pos=tuple(position), yaw=yaw_of(quaternion))
    return found


def play(hands: Hands, scene, pair=None, *, limit: float = 1.15, **how) -> None:
    """Bring a pair of blocks, by default the best one, onto the big and the small red shape."""
    for name, points, yaw in layouts.pushes(scene, pair, limit):
        slide(hands, scene, name, points, yaw, **how)


def way_out(here: dict[str, layouts.Item], name: str, home: layouts.Item, room: float = 0.006) -> list[np.ndarray]:
    """The shortest way home of a block from where it is by now, straight or with one bend, on which it stays ``room``
    clear of the others. If it starts closer to one of them, it must not get any closer than that."""
    start, others = here[name], [here[n] for n in layouts.TEES if n != name]
    least = min(room, min(layouts.clear(start, other) for other in others) - 0.0005)
    x, y = np.meshgrid(np.arange(-0.38, 0.381, 0.03), np.arange(-0.34, 0.031, 0.03))
    begin, goal, bends = np.array(start.pos[:2]), np.array(home.pos[:2]), np.stack([x.ravel(), y.ravel()], axis=1)
    lengths = np.linalg.norm(bends - begin, axis=1) + np.linalg.norm(bends - goal, axis=1)
    for points in ([goal], *([bends[i], goal] for i in np.argsort(lengths))):
        poses = path((begin, start.yaw), home.yaw, points)
        if all(
            layouts.clear(replace(start, pos=(*spot, 0.0), yaw=yaw), other) >= least
            for spot, yaw in poses
            for other in others
        ):
            return points
    raise Unreachable(f"no way for {name} past the other blocks")


def go_on(hands: Hands, scene, *names: str) -> None:
    """Bring these blocks of the best pair home from where they are by now."""
    pair = dict(zip(layouts.best_pair(scene), ("outline_big", "outline_small"), strict=True))
    for name in names:
        home = layouts.home_of(scene, name, pair[name])
        slide(hands, scene, name, way_out(now(hands, scene), name, home), home.yaw)


# Executions ---------------------------------------------------------------------------------------------------


def looks_then_nudges(hands: Hands, scene) -> None:
    """The last block ends 8 mm off; the hand goes up for a look and nudges it onto its shape."""
    *before, (name, points, yaw) = layouts.pushes(scene)
    for each, way, heading in before:
        slide(hands, scene, each, way, heading)
    slide(hands, scene, name, [*points[:-1], points[-1] + (0.008, 0.0)], yaw)
    hands.wait(1.5)
    slide(hands, scene, name, points[-1:], yaw)


def aside_first(hands: Hands, scene) -> None:
    """The block across the smaller shape is only pushed part of the way, the smaller shape served, then the first one
    brought home."""
    (name, points, yaw), (other, way, heading) = layouts.pushes(scene)
    begin = np.asarray(hands.pose(name)[0][:2])

    def part(share: float):
        def action(hands: Hands) -> None:
            slide(hands, scene, name, [begin + share * (points[0] - begin)], yaw)
            slide(hands, scene, other, way, heading)

        return action

    # Not so near that the block that comes next pushes it.
    if not hands.first_clean(scene, map(part, (0.62, 0.75, 0.88)), fine=0.001):
        raise Unreachable("no place on the way of the first block where it is out of the way")
    go_on(hands, scene, name)


def off_by(hands: Hands, scene, way: float, angle: float) -> None:
    """The best pair, but both blocks end that far beside where they should lie (m and degrees)."""
    for name, points, yaw in layouts.pushes(scene):
        if name in layouts.best_pair(scene):
            points, yaw = [*points[:-1], points[-1] + (way, 0.0)], yaw + angle
        slide(hands, scene, name, points, yaw)


def tempted(hands: Hands, scene, habit: str) -> None:
    """The pair that a habit picks, matched to the red shapes as well as it goes."""
    play(hands, scene, layouts.tempting_pairs(scene)[habit], limit=2.5)


def corrects_itself(hands: Hands, scene) -> None:
    """Brings the biggest block onto the bigger shape, sees that it is the wrong one, takes it back and starts over."""
    wrong = layouts.tempting_pairs(scene)["biggest_on_biggest"]
    for name, points, yaw in layouts.pushes(scene, wrong, 2.5):
        back = np.asarray(hands.pose(name)[0][:2])
        slide(hands, scene, name, points, yaw)
        if name == wrong[0]:
            break
    hands.wait(1.0)
    slide(hands, scene, name, [*points[:-1][::-1], back], yaw)
    here, small = now(hands, scene), layouts.home_of(scene, layouts.best_pair(scene)[1], "outline_small")
    first = layouts.across_small(scene)
    if first not in layouts.best_pair(scene) and not layouts.apart(here[first], small, 0.012):
        (name, points, yaw), *_ = layouts.pushes(scene)
        slide(hands, scene, name, points, yaw)
    go_on(hands, scene, *sorted(layouts.best_pair(scene), key=lambda name: name != first))


def shoves_it_off(hands: Hands, scene) -> None:
    """Brings the block for the smaller shape first and lets it push off the one that lies across it."""
    plan = {name: (points, yaw) for name, points, yaw in layouts.pushes(scene)}
    big, small = layouts.best_pair(scene)
    slide(hands, scene, small, *plan[small])
    if isinstance(hands.world, Paper):  # where nothing gives way, it has to be put there
        name, home = layouts.across_small(scene), layouts.home_of(scene, small, "outline_small")
        position, quaternion = hands.pose(name)
        off = (position - home.pos) / np.linalg.norm(position - home.pos)
        there = (replace(scene[name], pos=tuple(position + away * off)) for away in np.arange(0.0, 0.2, 0.005))
        hands.world.at[name] = (np.array(next(t for t in there if layouts.clear(t, home) > 0.002).pos), quaternion)
    go_on(hands, scene, big)


def covers_the_rest(hands: Hands, scene) -> None:
    """Lays the best pair and then slides the third block onto red that those two leave showing."""
    play(hands, scene)
    slide(hands, scene, *layouts.way_to_the_rest(scene))


def the_other_three(hands: Hands, scene) -> None:
    """All three blocks, two of them side by side on one shape, but not the best pair among them. For the last centimetres
    the hand takes a new hold, with no finger between the block and its neighbour."""
    for name, points, yaw in layouts.other_three(scene)[1]:
        wary = {other: 0.004 for other in layouts.TEES if other != name}
        slide(hands, scene, name, points[:-1], yaw, wary=wary)
        slide(hands, scene, name, points[-1:], yaw, wary=wary)


def one_shape_only(hands: Hands, scene) -> None:
    for name, points, yaw in layouts.pushes(scene):
        slide(hands, scene, name, points, yaw)
        if name == layouts.best_pair(scene)[0]:
            break


HABITS = (
    "leaves_the_one_that_lies_there",
    "like_to_like",
    "swapped_if_alike",
    "without_the_least_alike",
    "bigger_on_the_longer",
    "bigger_on_the_wider",
    "bigger_on_the_likest",
    "smaller_shape_first",
    "best_single_fit_first",
    "biggest_on_biggest",
    "by_order_of_size",
)
ACTS = {
    "best_pair": play,
    "leaning_hand": partial(play, pitch=65.0),
    "turns_before_the_way": partial(play, turn="first"),
    "turns_on_the_red": partial(play, turn="last"),
    "aside_first": aside_first,
    "looks_then_nudges": looks_then_nudges,
    "corrects_itself": corrects_itself,
    "shoves_it_off": shoves_it_off,
    "covers_the_rest": covers_the_rest,
    "other_three_as_good": the_other_three,
    "other_three_too_much": the_other_three,
    "a_little_off": partial(off_by, way=0.002, angle=2.0),
    "three_mm_off": partial(off_by, way=0.003, angle=3.0),
    "askew": partial(off_by, way=0.009, angle=10.0),
    **{habit: partial(tempted, habit=habit) for habit in HABITS},
    "one_shape_only": one_shape_only,
}
REFERENCE = "best_pair"  # the way in which the design means it to be done
