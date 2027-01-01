"""Robot motion for the push T pilot: blocks are taken by the stem or the bar and slid along the table, never lifted."""

from __future__ import annotations

from functools import partial
from itertools import pairwise
import math

import numpy as np

from task.RoboDojo.next_gen.pilots import arm, layouts
from task.RoboDojo.next_gen.pilots.layouts import push_T_two_targets as T
from task.RoboDojo.next_gen.pilots.layouts.push_T_two_targets import REDS, TEES
from task.RoboDojo.next_gen.pilots.moves import SLOW, Grip, Hands, Paper, Unreachable, about_z, yaw_of

SLIDE = 0.12  # m/s
UP = 0.045  # the hand leaves a block this far upwards; blocks are 1.5 cm high
LOOK = 0.8  # s, longer than a block has to rest to count as laid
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


def level(item: layouts.Item):
    """Grasps for carrying: across the stem where the block weighs as much on one side as on the other, or as near to that
    as a finger gets beside the bar. Held elsewhere it can hang down by 60 degrees and sweep away what lies below."""
    length, width = item.size[:2]
    for angle in (90.0, 270.0):
        yield Grip(np.array([max(-length / 8, 0.012 - length / 4), 0.0, FLOOR]), arm.down(angle), width / 3 + 0.02)


def hand_at(grip: Grip, position, yaw: float):
    turned = about_z(yaw)
    return np.array([*position[:2], 0.0]) + turned @ grip.offset, turned @ grip.rotation


def path(start, end: float, points, count: int = 12) -> list[tuple[np.ndarray, float]]:
    """Poses along a polyline from ``start`` (position and heading); the block turns evenly on the way to ``end``."""
    return T.poses_along(T.tee(TEES[0], *start[0][:2], start[1]), points, end, count)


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
    hands: Hands,
    scene,
    name: str,
    points,
    yaw: float,
    *,
    pitch: float = 90.0,
    turn: str = "on the way",
    rests: float = 0.0,
    leaves: bool = True,
    wary=None,
    lift: float = 0.0,
    bar_ahead: bool = False,
) -> None:
    """Slide a block along ``points`` and turn it to ``yaw``: on the way, first where it lies, or last when it is there.
    The hands change where one no longer reaches. ``rests``: after every so many metres the hand waits for a look, as after
    each of the short moves of a robot that is told them one by one. ``wary``: the blocks that the hands should stay away
    from, and how far. ``leaves``: the arms go home afterwards. ``lift``: the block is held so far above the table.
    ``bar_ahead``: it is taken by the stem only, so that no finger is in front of the bar."""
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
        grips = [g for g in holds(scene[name], pitch) if g.offset[0] > 0.0 or not bar_ahead]
        options = [(stretch(side, grip, poses), side, grip) for side in ("left", "right") for grip in grips]
        covered = max(option[0] for option in options)
        if not covered:
            raise Unreachable(f"no hand slides {name} on from {np.round(poses[0][0], 2).tolist()}")
        ways = [
            partial(one_hold, name=name, poses=poses[: count + 1], side=side, grip=grip, rests=rests, lift=lift)
            for count, side, grip in options
            if count == covered
        ]
        hands.first_clean(scene, ways, fine=0.001, wary=wary)
        poses = poses[covered:]
    if leaves:
        hands.all_home()


def one_hold(hands: Hands, name: str, poses, side: str, grip: Grip, rests: float = 0.0, lift: float = 0.0) -> None:
    hands.make_way(side, *(spot for spot, _ in poses))
    hands.take(side, name, grip, above=UP, over=0.06)
    since, up = 0.0, np.array([0.0, 0.0, lift])
    if lift:
        hands.line(side, hands.tip(side)[0] + up, speed=SLOW)
    for (before, _), pose in pairwise(poses):
        point, facing = hand_at(grip, *pose)
        hands.line(side, point + up, facing, SLIDE)
        since += math.dist(before, pose[0])
        if rests and since >= rests:
            hands.wait(LOOK)
            since = 0.0
    if lift:
        hands.line(side, hands.tip(side)[0] - up, speed=SLOW)
    hands.wait(0.2)
    hands.release(side, UP)


def now(hands: Hands, scene) -> dict[str, layouts.Item]:
    """The blocks where they are by now."""
    found = {}
    for name in TEES:
        position, quaternion = hands.pose(name)
        found[name] = T.moved(scene[name], *position[:2], yaw_of(quaternion))
    return found


def play(hands: Hands, scene, **how) -> None:
    """The best deal: each block on its shortest free way."""
    for name, points, yaw in T.pushes(scene):
        slide(hands, scene, name, points, yaw, **how)


def deal_out(hands: Hands, scene, deal=None, **how) -> None:
    """Bring the blocks from where they lie by now to their places in a deal, by default the best one. Those that are there
    stay, and one that is in the way of all others goes aside first."""
    here = now(hands, scene)
    goals = {name: goal for name, goal in T.homes(scene, deal).items() if not T.there_already(here[name], goal)}
    try:
        ways = T.ways_to(here, goals, [scene[red].whole for red in REDS])
    except layouts.Retry as error:
        raise Unreachable("the blocks are in each other's way") from error
    for name, points, yaw in ways:
        slide(hands, scene, name, points, yaw, **how)


# With closed fingers ------------------------------------------------------------------------------------------

BESIDE = 0.0115  # half the width of the closed fingers where the upper edge of a block touches them
CLOSED = 0.014  # height of the pads' middle for it: the fingertips are 1.5 mm above the table


def contacts(name: str) -> list[tuple[np.ndarray, np.ndarray]]:
    """Where closed fingers can push a T, seen from its middle, and in which direction."""
    k = T.T_SCALE[name] / 100
    ahead, back, left, right = (np.array(way, dtype=float) for way in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    found = [((-4 * k, y), ahead) for y in (0.0, -1.0 * k, 1.0 * k, BESIDE - 3 * k, 3 * k - BESIDE)]
    found += [((-2 * k, side * 2 * k), back) for side in (-1, 1)] + [((4 * k, 0.0), back)]
    for side, way in ((1, right), (-1, left)):
        found += [((x, side * k), way) for x in (-2 * k + 1.1 * BESIDE, k, 4 * k - BESIDE)]
        found.append(((-3 * k, 3 * side * k), way))
    return [(np.array(spot), way) for spot, way in found]


def shifted(name: str, spot: np.ndarray, way: np.ndarray, far) -> tuple[np.ndarray, np.ndarray]:
    """How a block on the table gives way to a push over ``far`` metres: shift of its middle, and turn in radians. A push
    past its balance point turns it, the more the further past it is; the fingers touch it along their width."""
    middle = np.array([-0.01 * T.T_SCALE[name], 0.0])  # its balance point
    lever = way[0] * (middle[1] - spot[1]) - way[1] * (middle[0] - spot[0])
    lever = np.sign(lever) * max(abs(lever) - 0.8 * BESIDE, 0.0)
    size = 0.026 * T.T_SCALE[name]  # how far its weight lies from the balance point, on average
    turn = np.asarray(far) * lever / (size**2 + lever**2)
    ahead = np.asarray(far) * size**2 / (size**2 + lever**2)
    c, s = np.cos(turn), np.sin(turn)
    swung = np.stack(
        [middle[0] - (c * middle[0] - s * middle[1]), middle[1] - (s * middle[0] + c * middle[1])], axis=-1
    )
    return ahead[..., None] * way + swung, turn


def with_closed_fingers(hands: Hands, scene, name: str, goal: layouts.Item, tries: int = 40) -> None:
    """Push a block to ``goal`` with the fingers closed, in single short pushes. After each one the hand looks where the
    block is and picks the next two such that they leave it as near to its place as can be."""
    k = T.T_SCALE[name]
    lengths = np.array([0.002, 0.005, 0.01, 0.02, 0.035, 0.05])
    pushes = [(spot, way, far) for spot, way in contacts(name) for far in lengths]
    moves = [shifted(name, spot, way, far) for spot, way, far in pushes]
    shift, turn = np.array([m[0] for m in moves]), np.array([m[1] for m in moves])

    def left(spots: np.ndarray, yaws: np.ndarray) -> np.ndarray:
        """How far a corner of the block is from its place, more or less."""
        off = np.abs((yaws - math.radians(goal.yaw) + math.pi) % (2 * math.pi) - math.pi)
        return np.linalg.norm(spots - np.array(goal.pos[:2]), axis=-1) + 0.05 * k * off

    def turned(yaws: np.ndarray, vectors: np.ndarray) -> np.ndarray:
        c, s = np.cos(yaws), np.sin(yaws)
        return np.stack([c * vectors[..., 0] - s * vectors[..., 1], s * vectors[..., 0] + c * vectors[..., 1]], axis=-1)

    for _ in range(tries):
        position, quaternion = hands.pose(name)
        yaw = np.array(math.radians(yaw_of(quaternion)))
        if left(position[:2], yaw) < 0.002:
            break
        once, angle = position[:2] + turned(yaw, shift), yaw + turn
        twice = once[:, None] + turned(angle[:, None], shift[None])
        after = np.minimum(left(twice, angle[:, None] + turn[None]) + 0.0005, left(once, angle)[:, None]).min(axis=1)
        for index in np.argsort(after + 0.02 * np.array([far for *_, far in pushes])[:]):
            if after[index] > left(position[:2], yaw):
                continue
            spot, way, far = pushes[index]
            if one_push(hands, scene, name, spot, way, far, (once[index], angle[index])):
                break
        else:
            break
    hands.all_home()


def one_push(hands: Hands, scene, name: str, spot, way, far: float, ends) -> bool:
    position, quaternion = hands.pose(name)
    turned = about_z(yaw_of(quaternion))[:2, :2]
    ahead, touch = turned @ way, position[:2] + turned @ spot
    begin, end = touch - (BESIDE + 0.008) * ahead, touch + (far - BESIDE) * ahead
    facing = math.degrees(math.atan2(ahead[1], ahead[0])) + 90.0  # both fingers side by side against the block

    def option(side: str, rotation):
        def action(hands: Hands) -> None:
            hands.make_way(side, begin, end)
            hands.grip(side, 0.0)
            hands.swing(side, (*begin, CLOSED), rotation, over=0.06)
            hands.world.pushing(side, name)
            hands.line(side, (*end, CLOSED), rotation, 0.05)
            hands.wait(0.2)
            hands.world.pushed(side, {name: ((*ends[0], 0.0), math.degrees(ends[1]))})
            hands.line(side, (*(end - 0.01 * ahead), CLOSED), rotation, SLOW)
            hands.up(side, 0.06)

        return action

    options = []
    for side in ("left", "right"):
        for angle in (facing, facing + 180.0):
            rotation = arm.down(angle)
            if all(arm.inverse(side, (*p, z), rotation) is not None for p in (begin, end) for z in (CLOSED, 0.07)):
                options.append((option(side, rotation), side))
    options.sort(key=lambda entry: entry[1] != ("left" if touch[0] < 0 else "right"))
    return bool(options) and hands.first_clean(scene, [action for action, _ in options], fine=0.002)


# In the hand ---------------------------------------------------------------------------------------------------


def carry(hands: Hands, scene, name: str, goal, yaw: float, *, lift: float = 0.05) -> None:
    """Pick a block up and set it down at ``goal`` (x, y and, if it is not the table, the height of its underside)."""
    position, quaternion = hands.pose(name)
    start, end = (position, yaw_of(quaternion)), (np.array([*goal[:2], goal[2] if len(goal) > 2 else 0.0]), yaw)

    def options():
        for side in ("left", "right") if position[0] < 0 else ("right", "left"):
            for grip in (*level(scene[name]), *holds(scene[name])):
                places = [(hand_at(grip, *pose), pose[0][2]) for pose in (start, end)]
                heights = (0.0, lift + 0.03)
                if all(arm.inverse(side, p + (0, 0, z + h), r) is not None for (p, r), z in places for h in heights):
                    yield partial(over, side=side, grip=grip)

    def over(hands: Hands, side: str, grip: Grip) -> None:
        hands.make_way(side, start[0], end[0])
        hands.take(side, name, grip, above=UP, over=0.06)
        if lift < 0.02:  # hardly off the table: straight up, across and down
            point, facing = hands.hand_for(side, end[0], yaw)
            hands.line(side, hands.tip(side)[0] + (0, 0, lift), speed=SLOW)
            hands.line(side, point + (0, 0, lift), facing, SLOW)
            hands.line(side, point, facing, SLOW)
            return hands.release(side, UP)
        hands.up(side, start[0][2] + grip.offset[2] + lift)
        hands.put(side, end[0], yaw, over=end[0][2] + grip.offset[2] + lift, drop=0.001, leave=UP)

    if not hands.first_clean(scene, options(), fine=0.002):
        raise Unreachable(f"no hand carries {name} to {np.round(end[0], 2).tolist()}")
    hands.all_home()


# Executions ---------------------------------------------------------------------------------------------------


def all_but_last(hands: Hands, scene) -> tuple[str, list[np.ndarray], float]:
    """Bring two blocks home; the third one, with its way and heading."""
    *before, last = T.pushes(scene)
    for name, points, yaw in before:
        slide(hands, scene, name, points, yaw)
    return last


def round_another(hands: Hands, scene) -> None:
    """Each block that can goes round another one instead of straight home, in steps of 2 cm with a look after each."""
    for name, points, yaw in T.pushes(scene):
        here = now(hands, scene)
        others = [here[other] for other in TEES if other != name]
        way = T.way_round(here[name], T.homes(scene)[name], others)
        slide(hands, scene, name, way or points, yaw, rests=0.02)


def big_one_with_closed_fingers(hands: Hands, scene) -> None:
    """The big block, 1.1 kg, is pushed home with closed fingers, the two others slide in the hand."""
    homes = T.homes(scene)
    for name, points, yaw in T.pushes(scene):
        if name == "t_big":
            with_closed_fingers(hands, scene, name, homes[name])
        else:
            slide(hands, scene, name, points, yaw)


def half_way_first(hands: Hands, scene) -> None:
    """One block is pushed half way and left there, the others go home, and then it follows."""
    name, share = T.half_way(scene)
    points = next(points for each, points, _ in T.pushes(scene) if each == name)
    start = np.array(scene[name].pos[:2])
    slide(hands, scene, name, [start + share * (points[0] - start)], scene[name].yaw)
    deal_out(hands, scene)


def looks_then_nudges(hands: Hands, scene, *, lift: float = 0.0) -> None:
    """The last block ends 8 mm and 6 degrees off; the hand goes up for a look and sets it right: with a nudge, or by lifting
    it a few millimetres."""
    name, points, yaw = all_but_last(hands, scene)
    slide(hands, scene, name, [*points[:-1], points[-1] + (0.008, 0.0)], yaw + 6.0)
    hands.wait(1.5)
    if lift:
        carry(hands, scene, name, points[-1], yaw, lift=lift)
    else:
        slide(hands, scene, name, points[-1:], yaw)


def set_down_beside(hands: Hands, scene) -> None:
    """The last block is lifted over, set down 9 cm beside the middle of its shape and pushed on from there."""
    name, points, yaw = all_but_last(hands, scene)
    position, quaternion = hands.pose(name)
    back = position[:2] - points[-1]
    carry(hands, scene, name, points[-1] + 0.09 * back / np.linalg.norm(back), yaw_of(quaternion))
    slide(hands, scene, name, points[-1:], yaw)


def off_by(hands: Hands, scene, *, way: float, angle: float) -> None:
    """The best deal, but every block ends that far beside its place, in the direction that costs most."""
    for name, points, yaw in T.pushes(scene):
        x, y, turn = T.worst_way(scene, name, way, angle)
        slide(hands, scene, name, [*points[:-1], points[-1] + (x, y)], yaw + turn)


def one_wrong_at_first(hands: Hands, scene) -> None:
    """One block is laid on a wrong red shape; the robot sees it and pushes it on to its own."""
    name, red = T.first_wrong(scene)
    there = T.home_of(scene, name, red)
    slide(hands, scene, name, T.way_past(scene[name], there, [scene[n] for n in TEES if n != name]), there.yaw)
    hands.wait(1.0)
    deal_out(hands, scene)


def put_right(hands: Hands, scene, *deals) -> None:
    """The blocks are laid by one wrong deal after the other, and then put right."""
    for deal in deals:
        deal_out(hands, scene, deal)
        hands.wait(1.0)
    deal_out(hands, scene)


def shoves(hands: Hands, scene, *, repairs: bool) -> None:
    """On its way home the second block is led against the first one, which already lies on its shape, and shoves it about
    3 cm away. Its bar goes ahead: otherwise the fingers get there first, and not the block."""
    first, (name, points, yaw), third = T.pushes(scene)
    slide(hands, scene, *first)
    here = now(hands, scene)
    laid, block = here[first[0]], here[name]
    start = np.array(block.pos[:2])
    ahead = np.array(laid.pos[:2]) - start
    far, ahead = float(np.linalg.norm(ahead)), ahead / np.linalg.norm(ahead)
    facing = math.degrees(math.atan2(-ahead[1], -ahead[0]))  # the stem runs along +x
    ways = np.arange(0.0, far, 0.002)
    touch = next(way for way in ways if layouts.clear(T.moved(block, *(start + way * ahead), facing), laid) <= 0.0)
    slide(hands, scene, name, [start + max(touch - 0.02, 0.0) * ahead], facing, leaves=False)
    slide(hands, scene, name, [start + (touch + 0.03) * ahead], facing, bar_ahead=True)
    if isinstance(hands.world, Paper):  # nothing gives way there
        shoved = np.array([*(np.array(laid.pos[:2]) + 0.03 * ahead), 0.0])
        hands.world.at[first[0]] = (shoved, hands.pose(first[0])[1])
    slide(hands, scene, name, [start, *points], yaw)
    if repairs:
        deal_out(hands, scene)
    else:
        slide(hands, scene, *third)


def tempted(hands: Hands, scene, *, habit: str) -> None:
    deal_out(hands, scene, T.tempting_deals(scene)[habit])


def bars_on_the_bars(hands: Hands, scene) -> None:
    """The right deal, but every block with its bar on the middle of the red bar, where its stem misses the red one."""
    for name, points, yaw in T.pushes(scene):
        slide(hands, scene, name, [*points[:-1], T.on_the_bar(scene, name)], yaw)


def carried_low(hands: Hands, scene, *, lift: float = 0.009) -> None:
    """The best deal on the same ways, but every block is held 9 mm above the table on its way."""
    for name, points, yaw in T.pushes(scene):
        slide(hands, scene, name, points, yaw, lift=lift)


def carried(hands: Hands, scene, *, count: int) -> None:
    """The best deal, but so many of the blocks are picked up and set down on their shapes."""
    left = count
    for name, points, yaw in T.pushes(scene):
        if left:
            try:
                carry(hands, scene, name, points[-1], yaw)
                left -= 1
                continue
            except Unreachable:  # no hand reaches from one end to the other: another block then
                pass
        slide(hands, scene, name, points, yaw)
    if left:
        raise Unreachable("too few blocks that one hand can carry home")


def hand_stays_out(hands: Hands, scene) -> None:
    """The right deal, but the last hand stays over the block that it has brought."""
    slide(hands, scene, *all_but_last(hands, scene), leaves=False)
    hands.wait(3.0)


def stacked(hands: Hands, scene) -> None:
    """The first block is laid where it belongs, the two others are set down on top of it."""
    first, *others = T.pushes(scene)
    slide(hands, scene, *first)
    for n, (name, *_) in enumerate(others, start=1):
        carry(hands, scene, name, (*first[1][-1], 0.015 * n), first[2], lift=0.06)


ACTS = {
    "best_deal": play,
    "leaning_hand": partial(play, pitch=65.0),
    "turns_before_the_way": partial(play, turn="first"),
    "turns_on_the_red": partial(play, turn="last"),
    "in_short_moves": partial(play, rests=0.02),
    "round_another_block": round_another,
    "big_one_with_closed_fingers": big_one_with_closed_fingers,
    "half_way_first": half_way_first,
    "looks_then_nudges": looks_then_nudges,
    "lifts_a_little_to_set_right": partial(looks_then_nudges, lift=0.006),
    "all_a_little_off": partial(off_by, way=0.0025, angle=2.5),
    "one_wrong_at_first": one_wrong_at_first,
    "two_swapped_then_put_right": lambda hands, scene: put_right(hands, scene, T.wrong_deal(scene, 2)),
    "all_wrong_then_put_right": lambda hands, scene: put_right(hands, scene, T.wrong_deal(scene, 3)),
    "every_block_on_every_shape": lambda hands, scene: put_right(hands, scene, *T.all_wrong(scene)),
    "shoves_a_laid_one_and_repairs": partial(shoves, repairs=True),
    "next_best_deal": lambda hands, scene: deal_out(hands, scene, list(T.deals(scene))[1]),
    "worst_deal": lambda hands, scene: deal_out(hands, scene, list(T.deals(scene))[-1]),
    "biggest_on_biggest": partial(tempted, habit="biggest_on_biggest"),
    "longest_on_longest": partial(tempted, habit="longest_on_longest"),
    "thickest_on_thickest": partial(tempted, habit="thickest_on_thickest"),
    "best_single_fit_first": partial(tempted, habit="best_single_fit_first"),
    "bars_on_the_bars": bars_on_the_bars,
    "all_5_mm_off": partial(off_by, way=0.005, angle=5.0),
    "all_9_mm_off": partial(off_by, way=0.009, angle=10.0),
    "one_carried": partial(carried, count=1),
    "all_carried": partial(carried, count=3),
    "all_carried_low": carried_low,
    "set_down_beside_then_pushed": set_down_beside,
    "one_shape_left_empty": all_but_last,
    "laid_one_shoved_and_left": partial(shoves, repairs=False),
    "hand_stays_over_the_table": hand_stays_out,
    "stacked": stacked,
}
REFERENCE = "best_deal"  # the way in which the design means it to be done
