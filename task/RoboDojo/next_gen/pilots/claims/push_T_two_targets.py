"""What the design of push T claims about its scenes."""

from __future__ import annotations

from itertools import combinations, pairwise, permutations
import math

import numpy as np

from kata import geometry as geo
from task.RoboDojo.next_gen.pilots import push_T_scenes as made
from task.RoboDojo.next_gen.pilots.layouts import clear, heading, push_T_two_targets as T, turn
from task.RoboDojo.next_gen.pilots.layouts.push_T_two_targets import REDS, TEES

AREA = np.array([24.0 * T.T_SCALE[name] ** 2 for name in TEES])  # cm2
SCALES = np.array([T.T_SCALE[name] for name in TEES])
STEADY = (0.0025, 2.5)  # m and degrees: so far off may all three blocks lie, in any direction


def shared(name: str, shape: tuple, poses: np.ndarray) -> np.ndarray:
    """The area (m2) that a block covers of a red shape, for many poses (x, y, degrees) seen from its bar."""
    spots = np.column_stack([poses[:, :2], np.zeros(len(poses))])
    block = geo.rect_corners(T.scaled(T.T_BLOCK, (T.T_SCALE[name],) * 2), spots, np.radians(poses[:, 2]))
    red = geo.rect_corners(shape, np.zeros((len(poses), 3)), np.zeros(len(poses)))
    return sum(geo.convex_overlap(block[:, i], red[:, j]) for i in range(2) for j in range(2))


def most_by_trying(name: str, shape: tuple) -> float:
    """The largest area (m2) that a block covers of a red shape, found by laying it down in every direction and everywhere on
    a grid, and closer and closer around the best places. ``geometry.best_lay`` only tries right angles."""

    def around(poses: np.ndarray, way: float, angle: float, steps: int) -> np.ndarray:
        s = np.linspace(-1.0, 1.0, steps)
        moves = np.stack([axis.ravel() for axis in np.meshgrid(way * s, way * s, angle * s)], axis=1)
        return (poses[:, None] + moves[None]).reshape(-1, 3)

    middle = (shape[0][0] + shape[1][1]) / 2
    turns = np.stack([np.full(24, middle), np.zeros(24), np.arange(0, 360, 15)], axis=1)
    poses = around(turns, 0.04, 0.0, 9)
    for way, angle in ((0.005, 5.0), (0.002, 2.0), (0.0008, 0.8), (0.0003, 0.3)):
        poses = around(poses[np.argsort(-shared(name, shape, poses))[:10]], way, angle, 5)
    return float(shared(name, shape, poses).max())


def worst_loss(name: str, shape: tuple, way: float, angle: float) -> float:
    """What a block leaves more unmatched (m2) if it lies that far beside its best place, in the worst direction."""
    most, (x, y, quarter) = T.best_place(name, shape)
    round_ = np.radians(np.arange(0, 360, 15))
    off = [(x + way * math.cos(a), y + way * math.sin(a), 90 * quarter + s * angle) for a in round_ for s in (-1, 1)]
    return 2 * (most - float(shared(name, shape, np.array(off)).min()))


# Habits: what a robot picks that does not add up all nine fits ------------------------------------------------


def in_order(value) -> tuple[int, ...]:
    """The small, the medium and the big block on the red shapes in the order of ``value``."""
    found = np.zeros(3, dtype=int)
    found[np.argsort(value, kind="stable")] = (0, 1, 2)
    return tuple(int(v) for v in found)


def one_by_one(cost: np.ndarray) -> tuple[int, ...]:
    """The best single fit first, then the best of what is left. ``cost``: [block, red shape]."""
    cost, found = cost.copy(), [-1, -1, -1]
    for _ in range(3):
        i, j = np.unravel_index(int(cost.argmin()), cost.shape)
        found[j] = int(i)
        cost[i, :], cost[:, j] = np.inf, np.inf
    return tuple(found)


def in_turn(least: np.ndarray, blocks=None, reds=None) -> tuple[int, ...]:
    """The blocks, or the red shapes, in that order: each takes what fits it best of what is left."""
    cost, found = least.copy(), [-1, -1, -1]
    for n in range(3):
        i, j = (blocks[n], -1) if blocks is not None else (-1, reds[n])
        i, j = (i, int(cost[i].argmin())) if j < 0 else (int(cost[:, j].argmin()), j)
        found[j] = int(i)
        cost[i, :], cost[:, j] = np.inf, np.inf
    return tuple(found)


def alike_swapped(value: np.ndarray, limit: float) -> tuple[int, ...]:
    """In order of size, but the two red shapes that are about equally large the other way round."""
    order, blocks = np.argsort(value, kind="stable"), [0, 1, 2]
    gaps = np.diff(value[order])
    n = int(gaps.argmin())
    if gaps[n] < limit:
        blocks[n], blocks[n + 1] = blocks[n + 1], blocks[n]
    found = np.zeros(3, dtype=int)
    found[order] = blocks
    return tuple(int(v) for v in found)


def by_parts(parts: list[int], size: np.ndarray) -> tuple[int, ...]:
    """Every red shape gets the block that its exact part was made for. If two were made for the same block, these two get it
    and the one that is left over, in order of size."""
    if len(set(parts)) == 3:
        return tuple(parts)
    if len(set(parts)) == 1:
        return in_order(size)
    twice = max(set(parts), key=parts.count)
    pair = sorted((j for j in range(3) if parts[j] == twice), key=lambda j: size[j])
    found = list(parts)
    found[pair[0]], found[pair[1]] = sorted((twice, ({0, 1, 2} - set(parts)).pop()))
    return tuple(found)


def exact_part(shape: tuple) -> tuple[str, int] | None:
    """Which part of a red shape has the measures of which block's part."""
    (x0, x1, y0, y1), (_, u1, v0, v1) = shape
    for i, k in enumerate(SCALES / 100):
        if abs(x1 - x0 - 2 * k) < 2e-5 and abs(y1 - y0 - 6 * k) < 2e-5:
            return "bar", i
        if abs(v1 - v0 - 2 * k) < 2e-5 and abs(u1 - x1 - 6 * k) < 2e-5:
            return "stem", i
    return None


def habits(shapes: list[tuple], least: np.ndarray) -> dict[str, tuple[int, ...]]:
    """``least``: [block, red shape] in cm2."""
    size = np.array([1e4 * T.flat_area(shape) for shape in shapes])
    long = np.array([100 * (shape[1][1] - shape[0][0]) for shape in shapes])
    wide = np.array([100 * (shape[0][3] - shape[0][2]) for shape in shapes])
    stem = np.array([100 * (shape[1][1] - shape[0][1]) for shape in shapes])
    thick = np.array([round(100 * (shape[0][1] - shape[0][0]), 1) for shape in shapes])
    laps = (AREA[:, None] + size - least) / 2
    parts = [exact_part(shape)[1] for shape in shapes]
    fitting = np.array([[0.0 if part == i else 1000.0 for part in parts] for i in range(3)])
    return {
        "biggest_on_biggest": in_order(size),
        "biggest_on_biggest_by_the_frame": in_order(long * wide),
        "best_single_fit_first": one_by_one(least),
        "best_single_fit_as_a_share": one_by_one(1 - laps / (AREA[:, None] + size - laps)),
        "longest_on_longest": in_order(long),
        "widest_on_widest": in_order(wide),
        "longest_stem_on_longest_stem": in_order(stem),
        "best_single_fit_for_its_size": one_by_one(least / size),
        "exact_part_first": one_by_one(least + fitting),
        "thickest_first": one_by_one(least + 1000 * abs(2 * SCALES[:, None] - thick)),
        "bars_only": one_by_one(abs(6 * SCALES[:, None] - wide)),
        "stems_only": one_by_one(abs(6 * SCALES[:, None] - stem)),
        "big_block_first": in_turn(least, blocks=(2, 1, 0)),
        "small_block_first": in_turn(least, blocks=(0, 1, 2)),
        "biggest_shape_first": in_turn(least, reds=np.argsort(-size)),
        "smallest_shape_first": in_turn(least, reds=np.argsort(size)),
        "in_order_but_alike_swapped": alike_swapped(size, 8.0),
        "by_the_exact_parts": by_parts(parts, size),
        "by_thickness_then_area": in_order(1e3 * thick + size),
        "by_thickness_then_length": in_order(1e3 * thick + long),
        "by_thickness_then_stem": in_order(1e3 * thick + stem),
        "by_thickness_then_bar": in_order(1e3 * thick + wide),
        "by_the_area_of_the_stem": in_order(thick * stem),
        "by_thickness_times_length": in_order(thick * long),
        "by_the_smaller_part": in_order(thick * np.minimum(stem, wide)),
    }


# What counts as a try --------------------------------------------------------------------------------------------


def as_if_laid_on_the_way(scene: dict, plan) -> float:
    """How far any block looks as if it had been laid on a wrong red shape, anywhere on its way home: straight, bowed by 2 cm
    to either side or round another block, and turned before, on or after the way."""
    now, homes, most = {name: scene[name] for name in TEES}, T.homes(scene), 0.0
    for name, points, yaw in plan:
        start, others = now[name], [now[other] for other in TEES if other != name]
        ways = [(T.bowed(start.pos[:2], points, size), how) for size in (0.0, -0.02, 0.02) for how in T.TURNS]
        ways += [(way, "on the way") for way in [T.way_round(start, homes[name], others)] if way]
        for way, how in ways:
            most = max(most, on_wrong_shapes(scene, name, T.every_5_mm(start, way, yaw, how)))
        now[name] = homes[name]
    return most


def on_wrong_shapes(scene: dict, name: str, poses: np.ndarray) -> float:
    return max(
        T.as_if_laid(name, scene[red], poses) for red, own in zip(REDS, T.best_deal(scene), strict=True) if own != name
    )


def by_way_of_any_place(scene: dict, plan) -> float:
    """The same if each block is first pushed to some place on the table, wherever that is, and from there home."""
    rng = np.random.default_rng([int(1e4 * abs(value)) for name in TEES for value in scene[name].pos[:2]])
    now, homes, most = {name: scene[name] for name in TEES}, T.homes(scene), 0.0
    for name, points, yaw in plan:
        others = [now[other] for other in TEES if other != name]
        for spot in rng.permutation(T.BENDS):
            if (
                T.at_hand(*spot)
                and min(clear(T.moved(now[name], *spot, now[name].yaw), other) for other in others) >= 0.01
            ):
                break
        poses = T.every_5_mm(now[name], [spot, points[-1]], yaw, str(rng.choice(T.TURNS)))
        most, now[name] = max(most, on_wrong_shapes(scene, name, poses)), homes[name]
    return most


def badly_laid_counts(scene: dict, name: str, way: float, angle: float) -> float:
    """A block that is laid so far beside its best place on a wrong red shape: in which share of all directions that is a
    try, on the shape where it is less often one."""
    found = []
    for red, own in zip(REDS, T.best_deal(scene), strict=True):
        if own != name:
            most, (x, y, quarter) = T.best_place(name, scene[red].shape)
            round_ = np.radians(np.arange(0, 360, 15))
            off = [
                (x + way * math.cos(a), y + way * math.sin(a), 90 * quarter + s * angle)
                for a in round_
                for s in (-1, 1)
            ]
            found.append(float(np.mean(shared(name, scene[red].shape, np.array(off)) >= 0.85 * most)))
    return min(found)


# Facts --------------------------------------------------------------------------------------------------------


PLATE = T.Item("plate", "", (0.30, 0.20, 0.01), (0.0, -0.525, 0.0), 0.0)  # as it is, without room for the fingers


def room_to_the_plate(scene: dict, plan) -> float:
    """How near (m) the blocks come to the black plate under the head camera on the ways of ``plan``."""
    near = math.inf
    for name, points, yaw in plan:
        spots, yaws = zip(*T.poses_along(scene[name], points, yaw, 30), strict=True)
        near = min(near, T._room(scene[name], np.array(spots), np.array(yaws), [PLATE]).min())
    return float(near)


def facts(scene: dict) -> dict:
    bars, blocks = [scene[red] for red in REDS], [scene[name] for name in TEES]
    whole, shapes = [bar.whole for bar in bars], [bar.shape for bar in bars]
    dealt, best = T.deals(scene), T.best_deal(scene)
    (first, second), homes = list(dealt.values())[:2], T.homes(scene)
    least = np.array([[1e4 * bar.least[name] for bar in bars] for name in TEES])
    size = [1e4 * T.flat_area(shape) for shape in shapes]
    tried = max(
        least[i, j] - (AREA[i] + size[j] - 2e4 * most_by_trying(name, shapes[j]))
        for i, name in enumerate(TEES)
        for j in range(3)
    )
    in_line = max(
        AREA[TEES.index(name)] + size[j] - 2e4 * T.best_place(name, shapes[j])[0] - least[TEES.index(name), j]
        for j, name in enumerate(best)
    )
    loss = sum(worst_loss(name, shape, *STEADY) for name, shape in zip(best, shapes, strict=True))
    across, under = T.lies_across(scene)
    owner, n = best[REDS.index(under)], REDS.index(under)
    free = [scene[name] for name in TEES if name != across]
    plan = T.pushes(scene)
    ways = {name: [np.array(scene[name].pos[:2]), *points] for name, points, _ in plan or ()}
    walked = sum(math.dist(a, b) for way in ways.values() for a, b in pairwise(way))
    straight = [math.dist(scene[name].pos[:2], homes[name].pos[:2]) for name in TEES]
    parts = [exact_part(shape) for shape in shapes]
    slants = [item.yaw for item in (*bars, *blocks)]
    seen = [T.edges_seen(bar, blocks) for bar in bars]
    corners = np.concatenate([part for item in (*whole, *blocks, *homes.values()) for part in item.parts])
    numbers = tuple(TEES.index(name) for name in best)
    far = np.array(
        [[math.dist(scene[name].pos[:2], T.home_of(scene, name, red).pos[:2]) for red in REDS] for name in TEES]
    )
    shortest = min(permutations(range(3)), key=lambda deal: sum(far[i, j] for j, i in enumerate(deal)))
    worst = {deal: max(least[TEES.index(name), j] for j, name in enumerate(deal)) for deal in dealt}
    return {
        "lead_cm2": 1e4 * (second - first),
        "lead_by_the_worst_shape_cm2": min(area for deal, area in worst.items() if deal != best) - worst[best],
        "to_the_plate_cm": 100 * room_to_the_plate(scene, plan) if plan else -math.inf,
        "left_to_spare_cm2": 1e4 * (T.close_enough(scene) - loss),
        "trying_finds_less_cm2": tried,
        "right_ones_in_line_cm2": in_line,
        "turned_right_round": max(T.best_place(name, shape)[1][2] for name, shape in zip(best, shapes, strict=True)),
        "on_red_share": min(
            1e4 * T.best_place(name, shape)[0] / AREA[TEES.index(name)] for name, shape in zip(best, shapes)
        ),
        "exact_bars": sum(part[0] == "bar" for part in parts if part),
        "exact_stems": sum(part[0] == "stem" for part in parts if part),
        "shapes_with_an_exact_part": sum(part is not None for part in parts),
        "shapes_without_a_fit_cm2": float(least.min()),
        "shortest_arm_mm": 1000 * min(min(s[1][2] - s[0][2], s[0][3] - s[1][3]) for s in shapes),
        "arms_differ_mm": 1000 * min(abs((s[1][2] - s[0][2]) - (s[0][3] - s[1][3])) for s in shapes),
        "areas_differ_cm2": min(abs(a - b) for a, b in combinations(size, 2)),
        "shapes_apart_cm": 100 * min(clear(a, b) for a, b in combinations(whole, 2)),
        "homes_apart_cm": 100 * min(clear(a, b) for a, b in combinations(homes.values(), 2)),
        "home_to_other_shape_cm": 100
        * min(clear(homes[name], whole[j]) for i, name in enumerate(best) for j in range(3) if j != i),
        "block_to_shape_cm": 100
        * min(clear(block, red) for block in blocks for red in whole if (block.name, red.name) != (across, under)),
        "free_block_to_shape_cm": 100 * min(clear(block, red) for block in free for red in whole),
        "blocks_apart_cm": 100 * min(clear(a, b) for a, b in combinations(blocks, 2)),
        "covered": T.covered(scene[across], whole[n]),
        "covers_of_its_best": max(T.share_covered(block, bar) for block in blocks for bar in bars),
        "in_the_way": owner == across or clear(scene[across], homes[owner]) <= 0,
        "outer_edge_under_it_mm": 1000 * min(seen[n][edge] for edge in T.OUTER),
        "edge_seen_mm": 1000 * min(length for some in seen for length in some.values()),
        "not_there_yet_cm": 100 * made.start_apart(scene, homes),
        "turn_least_deg": min(heading(scene[name].yaw, homes[name].yaw) for name in TEES),
        "turn_most_deg": max(heading(scene[name].yaw, homes[name].yaw) for name in TEES),
        "off_the_table_deg": min(turn(angle) for angle in slants),
        "off_each_other_deg": min(turn(a, b) for a, b in combinations(slants, 2)),
        "way_least_cm": 100 * min(straight),
        "way_most_cm": 100 * max(straight),
        "way_over_straight": walked / sum(straight) if plan else math.inf,
        "on_a_wrong_shape": made.foreign_cover(scene, plan) if plan else math.inf,
        "as_if_laid_on_the_way": as_if_laid_on_the_way(scene, plan) if plan else math.inf,
        "a_try_by_way_of_any_place": by_way_of_any_place(scene, plan) >= 0.85 if plan else True,
        "badly_laid_counts": min(badly_laid_counts(scene, name, 0.005, 5.0) for name in TEES),
        "habit_nearest_shape": all(far[i].argmin() == j for j, i in enumerate(numbers)),
        "habit_nearest_pair_first": one_by_one(far) == numbers,
        "habit_shortest_way": shortest == numbers,
        "finger_room_mm": 1000 * made.room_for_hands(scene, plan, homes) if plan else -math.inf,
        "x_reach_cm": 100 * np.abs(corners[:, 0]).max(),
        "y_near_cm": 100 * corners[:, 1].min(),
        "y_far_cm": 100 * corners[:, 1].max(),
        "belongs_there": owner == across,
        "small_one_across": across == "t_small",
        "medium_one_across": across == "t_medium",
        "big_one_across": across == "t_big",
        "two_shapes_made_for_one_block": len({part[1] for part in parts if part}) < 3,
    } | {f"habit_{name}": choice == numbers for name, choice in habits(shapes, least).items()}


CLAIMS = [
    ("shapes_with_an_exact_part", ">=", 3, "one part of every red shape has the measures of a block's part"),
    (
        "exact_bars",
        ">=",
        1,
        "at least one has a horizontal part that fits a block exactly, and its stem is off the middle",
    ),
    ("exact_stems", ">=", 1, "at least one has a vertical part that fits, and the arms beside it are unevenly long"),
    ("shapes_without_a_fit_cm2", ">=", 1.99, "but no block matches any red shape"),
    ("arms_differ_mm", ">=", 1.99, "no red shape is symmetric"),
    ("shortest_arm_mm", ">=", 7.99, "and none looks like an L"),
    ("lead_cm2", ">=", 19.99, "every other way to deal out the blocks leaves clearly more unmatched than the best one"),
    (
        "lead_by_the_worst_shape_cm2",
        ">=",
        0.99,
        "which also leaves less than any other on the worst of its three shapes",
    ),
    (
        "left_to_spare_cm2",
        ">=",
        0.0,
        "all three blocks may lie 2.5 mm and 2.5 degrees off, in the worst direction, and pass",
    ),
    ("trying_finds_less_cm2", "<=", 0.15, "no way to lay a block matches better than what counts as its best"),
    ("right_ones_in_line_cm2", "<=", 0.05, "the right block matches best with its stem along the stem"),
    ("turned_right_round", "<=", 0, "and pointing the same way"),
    ("on_red_share", ">=", 0.6, "and lies on red with most of itself, so all three blocks are needed"),
    ("areas_differ_cm2", ">=", 0.79, "no two red shapes are equally big"),
    ("shapes_apart_cm", ">=", 1.99, "the red shapes lie apart"),
    ("homes_apart_cm", ">=", 1.99, "and so do the blocks when they are home"),
    ("home_to_other_shape_cm", ">=", 0.99, "none of them reaches over to another red shape"),
    ("free_block_to_shape_cm", ">=", 1.49, "two blocks start off the red shapes"),
    ("blocks_apart_cm", ">=", 2.49, "a finger fits between any two blocks"),
    ("covered", ">=", 0.09, "the third one lies across a red shape (10%, on a 2 mm grid)"),
    ("covered", "<=", 0.37, "and leaves most of it visible (35% covered)"),
    ("covers_of_its_best", "<=", 0.505, "no block has been laid at the start: that takes 85% of the best"),
    ("not_there_yet_cm", ">=", 5.49, "nor has any arrived on a red shape, not even if it is turned where it lies"),
    ("in_the_way", ">=", 1, "the block across a red shape belongs there or has to go first"),
    ("outer_edge_under_it_mm", ">=", 9.99, "the head camera sees where the red shape under it ends"),
    ("edge_seen_mm", ">=", 5.99, "and a part of every edge of every red shape"),
    ("turn_least_deg", ">=", 34.99, "every block has to be turned"),
    ("turn_most_deg", "<=", 145.01, "but not right round"),
    ("off_the_table_deg", ">=", 7.99, "nothing is parallel to the table"),
    ("off_each_other_deg", ">=", 7.99, "nor to anything else"),
    ("way_least_cm", ">=", 3.99, "every block has to be moved"),
    ("way_most_cm", "<=", 60.01, "within the reach of the arms"),
    (
        "way_over_straight",
        "<=",
        1.151,
        "one after the other they get home on ways that are hardly longer than straight",
    ),
    ("on_a_wrong_shape", "<=", 0.601, "and none of these ways leads right over a wrong shape"),
    (
        "as_if_laid_on_the_way",
        "<=",
        0.849,
        "nor do ways bowed by 2 cm or round another block: wherever the hand stops for a look, that is no try (85%)",
    ),
    ("badly_laid_counts", ">=", 0.5, "but a block laid 5 mm and 5 degrees off on a wrong shape is one"),
    ("finger_room_mm", ">=", 1.99, "with room for the fingers at both ends"),
    ("to_the_plate_cm", ">=", 3.0, "and far from the black plate under the head camera"),
    ("x_reach_cm", "<=", 45.0, "everything lies in the range of push_T, left to right"),
    ("y_near_cm", ">=", -39.0, "and front"),
    ("y_far_cm", "<=", 15.0, "and back, also when it is home"),
]
# How often a habit may be right. The first four are what a robot most likely starts with; the last eight follow how thick the
# shapes are, or which block they are made for, and cannot be wrong more often: what fits is about as thick. The seven that are
# right in more than 80% are named in ``answer`` of the layouts where they mislead.
MOST_LIKELY, OTHERS, NATURAL = 0.61, 0.81, 0.89
SHARES = [
    ("belongs_there", 0.28, 0.40, "the block across a red shape belongs there in a third of the scenes"),
    ("small_one_across", 0.2, 0.47, "each block is the one that lies across: the small one"),
    ("medium_one_across", 0.2, 0.47, "the medium one"),
    ("big_one_across", 0.2, 0.47, "the big one"),
    ("a_try_by_way_of_any_place", 0.0, 0.05, "first to any place at all on the table and then home: hardly ever a try"),
    ("habit_nearest_shape", 0.0, 0.33, "each block onto the red shape nearest to it is hardly ever right"),
    ("habit_nearest_pair_first", 0.0, 0.33, "nor the nearest two first, then the next"),
    ("habit_shortest_way", 0.0, 0.33, "nor the deal with the shortest ways"),
    ("two_shapes_made_for_one_block", 0.3, 0.9, "often two red shapes are made for the same block"),
    ("habit_biggest_on_biggest", 0.0, MOST_LIKELY, "no habit is right everywhere: the biggest on the biggest, by area"),
    ("habit_biggest_on_biggest_by_the_frame", 0.0, MOST_LIKELY, "by the frame around it"),
    ("habit_best_single_fit_first", 0.0, MOST_LIKELY, "the best single fit first"),
    ("habit_best_single_fit_as_a_share", 0.0, MOST_LIKELY, "as a share of both"),
    ("habit_longest_on_longest", 0.0, OTHERS, "the longest on the longest"),
    ("habit_widest_on_widest", 0.0, OTHERS, "the widest on the widest"),
    ("habit_longest_stem_on_longest_stem", 0.0, OTHERS, "the longest stem on the longest stem"),
    ("habit_best_single_fit_for_its_size", 0.0, OTHERS, "the best fit for the size of the red shape first"),
    ("habit_exact_part_first", 0.0, OTHERS, "the part that fits exactly first"),
    ("habit_thickest_first", 0.0, OTHERS, "the thickest on the thickest"),
    ("habit_bars_only", 0.0, OTHERS, "by the bars alone"),
    ("habit_stems_only", 0.0, OTHERS, "by the stems alone"),
    ("habit_big_block_first", 0.0, OTHERS, "the big block first, where it fits best"),
    ("habit_small_block_first", 0.0, OTHERS, "the small one first"),
    ("habit_biggest_shape_first", 0.0, OTHERS, "the biggest red shape first, with what fits best"),
    ("habit_smallest_shape_first", 0.0, OTHERS, "the smallest first"),
    ("habit_in_order_but_alike_swapped", 0.0, OTHERS, "in order of size, two that are about alike swapped"),
    ("habit_by_the_exact_parts", 0.80, NATURAL, "each on the shape that is made for it, two for the same one by size"),
    ("habit_by_thickness_then_area", 0.80, NATURAL, "the thickest on the thickest, equally thick ones by area"),
    ("habit_by_thickness_then_length", 0.80, NATURAL, "equally thick ones by length"),
    ("habit_by_thickness_then_stem", 0.80, NATURAL, "equally thick ones by the length of the stem"),
    ("habit_by_thickness_then_bar", 0.0, NATURAL, "equally thick ones by the length of the bar"),
    ("habit_by_the_area_of_the_stem", 0.80, NATURAL, "in order of the area of the stem"),
    ("habit_by_thickness_times_length", 0.80, NATURAL, "in order of thickness times length"),
    ("habit_by_the_smaller_part", 0.80, NATURAL, "in order of the smaller of the two parts"),
]
