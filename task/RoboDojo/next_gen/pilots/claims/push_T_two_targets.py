"""What the design of push T claims about its scenes."""

from __future__ import annotations

from itertools import combinations, pairwise
import math

import numpy as np

from task.RoboDojo.next_gen.pilots import layouts
from task.RoboDojo.next_gen.pilots.layouts import clear, heading, turn


def least_by_trying(kind: str, scale: tuple[float, float]) -> float:
    """The least area (m2) a block leaves unmatched on a red shape, found by laying it down in every direction and
    everywhere on a grid, and closer and closer around the best places. ``layouts.best_fit`` only tries one direction."""

    def around(poses: np.ndarray, way: float, angle: float, steps: int) -> np.ndarray:
        s = np.linspace(-1.0, 1.0, steps)
        moves = np.stack([axis.ravel() for axis in np.meshgrid(way * s, way * s, angle * s)], axis=1)
        return (poses[:, None] + moves[None]).reshape(-1, 3)

    turns = np.stack([np.zeros(24), np.zeros(24), np.arange(0, 360, 15)], axis=1)
    poses = around(turns, 0.04, 0.0, 9)
    for way, angle in ((0.005, 5.0), (0.002, 2.0), (0.0008, 0.8), (0.0003, 0.3)):
        poses = around(poses[np.argsort(layouts.left_at(kind, scale, poses))[:12]], way, angle, 5)
    return float(layouts.left_at(kind, scale, poses).min())


def facts(scene: dict) -> dict:
    red = {name: scene[name] for name in ("outline_big", "outline_small")}
    blocks = [scene[name] for name in layouts.TEES]
    least = layouts.pairings(scene)
    (pair, best), (_, second) = list(least.items())[:2]
    first = layouts.across_small(scene)
    homes = {name: layouts.home_of(scene, name, shape) for name, shape in zip(pair, red, strict=True)}
    straight = layouts.pushes(scene)
    walked = sum(
        sum(math.dist(a, b) for a, b in pairwise([scene[name].pos[:2], *points])) for name, points, _ in straight
    )
    direct = sum(math.dist(scene[name].pos[:2], points[-1]) for name, points, _ in straight)
    habits = layouts.tempting_pairs(scene)
    net = min(least, key=lambda names: abs(layouts.net_unmatched(scene, names)))
    fits = [(block.name[2:], shape.scale[:2]) for block in blocks for shape in red.values()]
    single = [layouts.best_fit(*fit)[0] for fit in fits]
    in_the_way = first != pair[1]
    laid = [
        layouts.covered(homes[name], shape) * layouts.flat_area(layouts.rectangles(shape))
        for name, shape in zip(pair, red.values(), strict=True)
    ]
    three, without = (layouts.all_three_laid(scene, with_the_pair)[0] for with_the_pair in (True, False))
    apart = [clear(a, b) for a, b in combinations(blocks, 2)]
    apart += [clear(a, b) for a in blocks for b in red.values() if (a.name, b.name) != (first, "outline_small")]
    return {
        "best_leaves_cm2": 1e4 * best,
        "next_leaves_more_cm2": 1e4 * (second - best),
        "next_leaves_more_share": second / best - 1,
        "all_three_do_better": best - three >= 1e-4,
        "all_three_do_without_the_pair": without <= best + layouts.as_exact_as_asked(scene, pair),
        "a_block_on_a_shape_leaves_cm2": 1e4 * min(single),
        "may_leave_more_cm2": 1e4 * layouts.as_exact_as_asked(scene, pair),
        "trying_finds_less_cm2": 1e4 * max(fit - least_by_trying(*how) for fit, how in zip(single, fits, strict=True)),
        "less_red_elsewhere_cm2": 1e4
        * (layouts.red_left(scene, pair) - min(layouts.red_left(scene, names) for names in least)),
        "bigger_by": layouts.flat_area(layouts.rectangles(red["outline_big"]))
        / layouts.flat_area(layouts.rectangles(red["outline_small"])),
        "lies_on_it": min(
            area / layouts.flat_area(layouts.rectangles(part))
            for area, name, shape in zip(laid, pair, red.values(), strict=True)
            for part in [min((homes[name], shape), key=lambda item: layouts.flat_area(layouts.rectangles(item)))]
        ),
        "covered": layouts.covered(scene[first], red["outline_small"]),
        "not_there_yet_cm": 100 * layouts.middles_apart(scene[first], red["outline_small"]),
        "must_give_way_mm": 1000 * layouts.must_give_way(scene[first], homes[pair[1]]) if in_the_way else math.inf,
        "moves_from_there_cm": 100 * (math.inf if in_the_way else math.dist(scene[first].pos, homes[first].pos)),
        "the_one_there_is_right": not in_the_way,
        "biggest_on_the_smaller": pair[1] == "t_big",
        "small_shape_in_the_middle": abs(red["outline_small"].pos[0]) < 0.1,
        "turn_needed_deg": min(heading(scene[name].yaw, home.yaw) for name, home in homes.items()),
        "off_the_table_deg": min(turn(item.yaw) for item in scene.values()),
        "off_each_other_deg": min(turn(a.yaw, b.yaw) for a, b in combinations(scene.values(), 2)),
        "way_over_straight": walked / direct,
        "clearance_cm": 100 * min(apart),
        "x_reach_cm": 100 * max(abs(item.pos[0]) for item in scene.values()),
        "y_near_cm": 100 * min(item.pos[1] for item in scene.values()),
        "y_far_cm": 100 * max(item.pos[1] for item in scene.values()),
        "leaves_out_the_big_one": "t_big" not in pair,
        "leaves_out_the_medium_one": "t_medium" not in pair,
        "leaves_out_the_small_one": "t_small" not in pair,
        "short_and_over_set_off": net == pair,
        "by_what_sticks_out": layouts.by_what_sticks_out(scene) == pair,
        "outline_readable_mm": 1000 * readable(scene[first], red["outline_small"]),
    } | {f"habit_{name}": choice == pair for name, choice in habits.items()}


def readable(block: layouts.Item, shape: layouts.Item) -> float:
    """How much (m) of the far side of the bar, of an end of the bar and of the end of the stem the head camera sees at
    least past the block that lies across the shape: that tells how long and how wide it is."""
    bar, one_end, other_end, stem = layouts.edges_seen(shape, block)
    return min(bar, max(one_end, other_end), stem)


CLAIMS = [
    ("a_block_on_a_shape_leaves_cm2", ">=", 1.99, "no block matches either red shape"),
    ("best_leaves_cm2", ">=", 6.0, "so even the best pair leaves something unmatched"),
    ("next_leaves_more_cm2", ">=", 14.99, "and every other pair leaves clearly more"),
    (
        "may_leave_more_cm2",
        "<=",
        14.0,
        "what both blocks of the best pair leave more if they lie 3 mm and 3 degrees off, which still passes",
    ),
    ("trying_finds_less_cm2", "<=", 0.15, "no other way to lay a block matches better than the one scored as best"),
    (
        "lies_on_it",
        ">=",
        0.8,
        "where it matches best, a block covers most of the shape or lies on it with most of itself",
    ),
    (
        "short_and_over_set_off",
        ">=",
        1,
        "the same two blocks are best if what is short is set off against what is over",
    ),
    ("less_red_elsewhere_cm2", "<=", 0.61, "and if only the red counts that stays visible"),
    ("bigger_by", ">=", 1.039, "one red shape is bigger than the other"),
    ("covered", ">=", 0.09, "the block across the smaller shape really lies on it (10%, on a 2 mm grid)"),
    ("covered", "<=", 0.37, "and leaves enough of the red visible to judge its size (35% covered)"),
    ("not_there_yet_cm", ">=", 5.5, "and it does not count as having arrived on it, which it does within 5 cm"),
    (
        "outline_readable_mm",
        ">=",
        7.99,
        "the head camera sees where it ends: far side, stem and one end of the bar",
    ),
    (
        "by_what_sticks_out",
        ">=",
        1,
        "the big block belongs where less of it sticks out, or nowhere: that is always right",
    ),
    ("must_give_way_mm", ">=", 19.9, "if another one belongs there, that does not fit before it has moved by 2 cm"),
    ("moves_from_there_cm", ">=", 4.0, "if it belongs there itself, it has to be moved by more than that"),
    ("turn_needed_deg", ">=", 34.99, "both blocks have to be turned"),
    ("off_the_table_deg", ">=", 7.99, "nothing is parallel to the table"),
    ("off_each_other_deg", ">=", 7.99, "nor to anything else, and no turn is a multiple of 90 degrees"),
    ("way_over_straight", "<=", 1.151, "there is a way past the other blocks that is hardly longer"),
    ("clearance_cm", ">=", 1.99, "closed fingers fit between any two things"),
    ("x_reach_cm", "<=", 45.0, "everything lies in the range of push_T, left to right"),
    ("y_near_cm", ">=", -28.0, "and front"),
    ("y_far_cm", "<=", 7.0, "and back (the range of stack_bowls)"),
]
SHARES = [
    (
        "leaves_out_the_big_one",
        0.03,
        0.15,
        "each of the three blocks is the one to leave out in some scenes: the big one",
    ),
    ("leaves_out_the_medium_one", 0.03, 0.15, "the medium one"),
    (
        "leaves_out_the_small_one",
        0.75,
        0.95,
        "mostly the small one, but which of the others goes where is open then",
    ),
    (
        "all_three_do_better",
        0.15,
        0.4,
        "in some scenes a third block beside the pair covers more than it sticks out",
    ),
    (
        "all_three_do_without_the_pair",
        0.15,
        0.35,
        "in some scenes all three blocks leave no more than that pair may without it, and pass",
    ),
    ("habit_biggest_on_biggest", 0.0, 0.75, "no habit is right everywhere: the biggest on the biggest"),
    ("habit_by_order_of_size", 0.0, 0.75, "the two biggest, in order"),
    ("habit_best_single_fit_first", 0.0, 0.76, "the best single fit first"),
    ("habit_like_to_like", 0.0, 0.75, "each shape gets the block nearest to it in size"),
    ("habit_swapped_if_alike", 0.0, 0.76, "the same, but swapped if the red shapes are about equally big"),
    ("habit_without_the_least_alike", 0.0, 0.75, "the block least like either shape stays out"),
    ("habit_smaller_shape_first", 0.0, 0.75, "the smaller shape gets what fits it best"),
    ("habit_bigger_on_the_longer", 0.0, 0.75, "of the two blocks of that size the bigger on the longer shape"),
    ("habit_bigger_on_the_wider", 0.0, 0.75, "on the wider one"),
    ("habit_bigger_on_the_likest", 0.0, 0.75, "or on the one that looks more like a block"),
    ("habit_nearest_blocks", 0.0, 0.35, "the nearest blocks"),
    ("habit_leaves_the_one_that_lies_there", 0.3, 0.5, "the one that lies on the smaller shape stays there"),
    (
        "the_one_there_is_right",
        0.3,
        0.5,
        "the block across the smaller shape belongs there in four scenes of ten",
    ),
    ("biggest_on_the_smaller", 0.2, 0.4, "the biggest block belongs on the smaller shape in three of ten"),
    (
        "small_shape_in_the_middle",
        0.4,
        0.6,
        "either shape can lie in the middle: the smaller one in half of the scenes",
    ),
]
