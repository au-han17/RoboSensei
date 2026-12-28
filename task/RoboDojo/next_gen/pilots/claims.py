"""Check what each pilot's design claims about its scene, over many seeds and without the evaluator.

    python -m task.RoboDojo.next_gen.pilots.claims align_blocks_tri_plane --seeds 2000

``facts`` returns the numbers a claim rests on for one seed. ``CLAIMS`` lists the claims. The report gives the
worst value over all seeds, and the command fails if any seed breaks a claim.
"""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations, pairwise, permutations
import json
import math
import os
import sys

import numpy as np

from task.RoboDojo.next_gen.pilots import layouts, sight
from task.RoboDojo.next_gen.pilots.layouts import clear, heading, inset, sample, turn

# align_blocks_tri_plane -----------------------------------------------------------------------------------

STANDS = ("large_stand", "small_stand")


def room_for_a_row(stand: layouts.Item, width: float = layouts.BIG["size"][0]) -> float:
    """Length of the longest straight row, as wide as a big block, that lies fully on a stand."""
    a, b = np.array(stand.size[:2]) / 2
    return 2 * a * math.sqrt(1 - (width / 2 / b) ** 2)


def bow(stand: layouts.Item, length: float = layouts.ROW) -> float:
    """How far the flattest stretch of a stand's edge bends away from a straight line over the length of a row."""
    a, b = np.array(stand.size[:2]) / 2
    return b * (1 - math.sqrt(1 - (length / 2 / a) ** 2))


def align_facts(scene: dict) -> dict:
    blocks = [scene[name] for name in layouts.BLOCK]
    stands, ruler = [scene[name] for name in STANDS], scene["ruler"]
    best = layouts.best_surface(scene)
    others = [name for name in ("table", *STANDS) if name != best]
    weight, count = layouts.weight_to_move(scene), layouts.blocks_to_move(scene)
    ways = {name: layouts.ways_to(scene, name) for name in weight}
    raised = [block for block in blocks if block.on != "table"]
    (loose,) = [block for block in blocks if block.on == "table"]
    there = Counter(block.on for block in blocks)
    return {
        "row_to_spare_cm": 100 * min(room_for_a_row(stand) - layouts.ROW for stand in stands),
        "edge_bends_mm": 1000 * min(bow(stand) for stand in stands),
        "more_weight_kg": min(weight[name] for name in others) - weight[best],
        "more_blocks": min(count[name] for name in others) - count[best],
        "longer_ways_cm": 100 * (min(ways[name][0] for name in others) - ways[best][0]),
        "more_work": min(ways[name][1] for name in others) / ways[best][1] - 1,
        "large_is_best": best == "large_stand",
        "small_is_best": best == "small_stand",
        "table_is_best": best == "table",
        "where_two_blocks_are": there[best] == 2,
        "stand_gap_cm": 100 * clear(*stands),
        "stand_heights_apart_cm": 100 * abs(stands[0].size[2] - stands[1].size[2]),
        "ruler_from_depth_deg": abs((ruler.yaw - 90 + 90) % 180 - 90),
        "ruler_to_stands_cm": 100 * min(clear(ruler, stand) for stand in stands),
        "block_to_block_deg": min(turn(a.yaw, b.yaw) for a, b in combinations(raised, 2) if a.on == b.on),
        "block_inset_cm": 100 * min(inset(block, scene[block.on]) for block in raised),
        "out_of_line_cm": 100 * min(layouts.out_of_line(*three) for three in combinations(raised, 3)),
        "clearance_on_table_cm": 100 * min(clear(loose, other) for other in (*stands, ruler)),
        "x_reach_cm": 100 * max(abs(item.pos[0]) for item in (*blocks, ruler)),
    }


# push_T_two_targets ---------------------------------------------------------------------------------------


def push_t_facts(scene: dict) -> dict:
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
    single = [layouts.best_fit(block.name[2:], shape.scale[0])[0] for block in blocks for shape in red.values()]
    apart = [clear(a, b) for a, b in combinations(blocks, 2)]
    apart += [clear(a, b) for a in blocks for b in red.values() if (a.name, b.name) != (first, "outline_small")]
    return {
        "best_leaves_cm2": 1e4 * best,
        "next_leaves_more_cm2": 1e4 * (second - best),
        "next_leaves_more_share": second / best - 1,
        "a_block_on_a_shape_leaves_cm2": 1e4 * min(single),
        "covered": layouts.covered(scene[first], red["outline_small"]),
        "must_give_way_mm": 1000 * layouts.must_give_way(scene[first], homes[pair[1]]),
        "the_one_there_is_wrong": first != pair[1],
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
    } | {f"habit_{name}": choice == pair for name, choice in habits.items()}


# pack_objects_into_box_knapsack ---------------------------------------------------------------------------


def pack_facts(scene: dict) -> dict:
    box, goods = scene["box"], [scene[name] for name in layouts.GOODS]
    loads = layouts.loads()
    (value, best), (second, _) = loads[0], next(load for load in loads if load[0] < loads[0][0])
    dearest = sorted(layouts.VALUES, key=layouts.VALUES.get)[-4:]
    fours, fives = ([layouts.width(names) for names in combinations(layouts.GOODS, n)] for n in (4, 5))
    # What a rule of thumb packs: the four dearest, nothing that harms, nothing that suffers, the dearer of each pair.
    glances = (
        tuple(dearest),
        ("toothbrush", "car", "power_bank", "tape"),
        ("shoe", "hammer", "power_bank", "tape"),
        ("toothbrush", "hammer", "power_bank", "tape"),
    )
    return {
        "best_worth": value,
        "worth_more_than_next": value - second,
        "worth_more_than_glances": value - max(layouts.arrives(load) for load in glances),
        "four_to_spare_cm": 100 * (layouts.BOX_FLOOR[1] - max(fours)),
        "five_too_wide_cm": 100 * (min(fives) - layouts.BOX_FLOOR[1]),
        "a_fifth_harms": all(layouts.spoiled(names) for names in combinations(layouts.GOODS, 5)),
        "best_and_tape_to_spare_cm": 100 * (layouts.BOX_FLOOR[1] - layouts.width({*best, "tape"})),
        "deeper_than_the_shoe_mm": 1000 * (layouts.BOX_RIM - layouts.BOX_BASE - scene["shoe"].size[2]),
        "longest_to_spare_cm": 100 * (layouts.BOX_FLOOR[0] - max(item.size[0] for item in goods)),
        "a_wrong_one_is_nearer": any(
            clear(box, scene[left]) < clear(box, scene[taken]) for taken, left in layouts.STAYS_FOR.items()
        ),
        "apart_deg": min(turn(a.yaw, b.yaw) for a, b in combinations([box, *goods], 2)),
        "to_table_deg": min(turn(item.yaw) for item in [box, *goods]),
        "clearance_cm": 100 * min(clear(a, b) for a, b in combinations([box, *goods], 2)),
        "x_reach_cm": 100 * max(abs(item.pos[0]) for item in goods),
        "y_far_cm": 100 * max(item.pos[1] for item in goods),
    }


# stack_bowls_with_blockers --------------------------------------------------------------------------------


def bowls_facts(scene: dict) -> dict:
    mats, dolls = [scene[f"mat{i}"] for i in range(5)], [scene[name] for name in layouts.DOLLS]
    heights = [doll.size[2] for doll in dolls]
    now = {name: int(scene[name].on[-1]) for name in layouts.ON_MATS}
    # Every way to put five dolls on five mats so that they stand in order, and how many of the row it moves.
    sorted_rows = [
        dict(zip(layouts.DOLLS, places, strict=True))
        for places in permutations(range(5))
        if len(set(np.sign(np.diff([heights[places.index(mat)] for mat in range(5)])))) == 1
    ]
    moved = sorted(sum(row[name] != mat for name, mat in now.items()) for row in sorted_rows)
    free = [mat for mat in range(5) if mat not in now.values()]
    filled = [now | dict(zip(layouts.IN_BOWLS, places, strict=True)) for places in (free, free[::-1])]
    near = min(free, key=lambda mat: math.dist(scene["bowl_big"].pos, mats[mat].pos))
    nearest = now | {"doll_in_big": near, "doll_in_medium": next(mat for mat in free if mat != near)}
    bowls = [scene[name] for name in layouts.BOWL_ASSET]
    reach = {bowl.name: layouts.only_arm(bowl) for bowl in bowls}
    tall = sorted(heights, reverse=True)
    middle = layouts.middle_bowl(scene)
    return {
        "to_shift": moved[0],
        "fewest_agrees": float(moved[0] == len(layouts.to_shift(scene)) and moved[1] > moved[0]),
        "a_doll_has_to_shift": moved[0] > 0,
        "filling_in_order_is_right": any(row in sorted_rows for row in filled),
        "nearest_free_mats_are_right": nearest in sorted_rows,
        "row_in_order_now": float(
            len(set(np.sign(np.diff([scene[n].size[2] for n in sorted(now, key=now.get)])))) == 1
        ),
        "one_bowl_for_each_arm": float(sorted(map(str, reach.values())) == ["None", "left", "right"]),
        "big_in_the_middle": middle == "bowl_big",
        "medium_in_the_middle": middle == "bowl_medium",
        "small_in_the_middle": middle == "bowl_small",
        "height_step": min(a / b for a, b in pairwise(tall)) - 1,
        "height_step_mm": 1000 * min(a - b for a, b in pairwise(tall)),
        "largest_height_step": max(a / b for a, b in pairwise(tall)) - 1,
        "above_rim_cm": 100 * min(scene[doll].top - scene[bowl].size[2] for doll, bowl in layouts.IN_BOWLS.items()),
        "clearance_cm": 100 * min(clear(a, b) for i, a in enumerate(bowls) for b in [*bowls[i + 1 :], *mats]),
        "row_clearance_cm": 100 * min(clear(scene[a], scene[b]) for a, b in combinations(layouts.ON_MATS, 2)),
        "mats_apart_cm": 100 * min(clear(a, b) for a, b in pairwise(mats)),
        "doll_carry_cm": 100 * max(layouts.one_arm(*ends) for ends in layouts.doll_carries(scene)),
        "x_reach_cm": 100 * max(abs(item.pos[0]) for item in scene.values()),
        "y_far_cm": 100 * max(item.pos[1] for item in scene.values()),
    }


# pour_liquid_into_cup_to_level ----------------------------------------------------------------------------


def seen_inside(mug: layouts.Item, height: float) -> float:
    """Share of a circle on the mug's inner wall, ``height`` above its floor, that the head camera sees past the rim."""
    angles = np.linspace(0, 2 * np.pi, 180, endpoint=False)
    middle, camera = layouts.mug_axis(mug), np.array(sight.CAMERAS["cam_head"][1])
    ring = middle + layouts.MUG_RADIUS * np.stack([np.cos(angles), np.sin(angles)], axis=1)
    points = np.column_stack([ring, np.full(len(ring), mug.pos[2] + layouts.MUG_FLOOR + height)])
    rim = mug.pos[2] + layouts.MUG_FLOOR + layouts.MUG_DEPTH
    share = (rim - points[:, 2]) / (camera[2] - points[:, 2])
    crossing = points[:, :2] + share[:, None] * (camera[:2] - points[:, :2])
    return float((np.hypot(*(crossing - middle).T) <= layouts.MUG_RADIUS + 1e-6).mean())


def pour_facts(scene: dict) -> dict:
    line, water = layouts.line_of(scene), layouts.water_of(scene)
    off, best = layouts.misses(scene), layouts.best_blocks(scene)
    small, big = (scene[name].size for name in ("block_small_1", "block_big"))
    everything = list(scene.values())
    loose = [scene[name] for name in layouts.BLOCKS]
    # Two small blocks do what the big one does, so what counts as "next" is the next amount, not the next name.
    other = [miss for miss in off.values() if miss > off[best] + 1e-4]
    # What stands in the two mugs if the first is filled to the line and the rest goes into the second.
    rest = min(water - line, line)
    under = {name: line - sum(scene[block].size[2] for block in blocks) for name, blocks in layouts.BLOCK_SETS.items()}
    return {
        "line_mm": 1000 * line,
        "best_misses_by_mm": 1000 * off[best],
        "next_misses_by_mm": 1000 * min(other),
        "next_misses_more_by_small_blocks": (min(other) - off[best]) / layouts.raises_by(small),
        "water_ml": 1e6 * water * layouts.MUG_AREA,
        "water_short_ml": 1e6 * layouts.short_by(scene) * layouts.MUG_AREA,
        "small_raises_mm": 1000 * layouts.raises_by(small),
        "big_is_two_small": abs(layouts.volume(big) / layouts.volume(small) - 2),
        "goes_in_by_mm": 1000 * (2 * layouts.MUG_RADIUS - math.hypot(*big[:2])),
        "not_beside_each_other_mm": 1000 * (math.hypot(small[0], 2 * small[0]) - 2 * layouts.MUG_RADIUS),
        "two_lie_under_the_line_mm": 1000 * under["small_and_big"],
        "all_three_stick_out": under["all_three"] - 3 * layouts.UNDER_BLOCK < 0,
        "line_seen": min(seen_inside(scene[mug], line) for mug in ("mug_a", "mug_b")),
        "rest_seen": min(seen_inside(scene[mug], rest) for mug in ("mug_a", "mug_b")),
        "clearance_cm": 100 * min(clear(a, b) for a, b in combinations(everything, 2)),
        "blocks_apart_deg": min(turn(a.yaw, b.yaw) for a, b in combinations(loose, 2)),
        "blocks_to_table_deg": min(turn(item.yaw) for item in loose),
        "x_reach_cm": 100 * max(abs(item.pos[0]) for item in everything),
        "y_far_cm": 100 * max(item.pos[1] for item in everything),
    } | {f"right_{name}": best == name for name in layouts.BLOCK_SETS if name != "two_small"}


# name: (fact, comparison, limit, what it means)
CLAIMS = {
    "align_blocks_tri_plane": [
        (
            "row_to_spare_cm",
            ">=",
            2.0,
            "a straight row of the four blocks fits on either stand, in the right direction",
        ),
        ("edge_bends_mm", ">=", 12.0, "no edge is a ruler: along it a row is bent by four times what passes, or more"),
        ("more_blocks", ">=", 1, "one surface needs fewer blocks moved than any other"),
        ("more_weight_kg", ">=", 0.149, "less weight"),
        ("longer_ways_cm", ">=", 1.99, "shorter ways"),
        ("more_work", ">=", 0.049, "and less weight times distance, so every reading of 'efficiency' agrees"),
        ("table_is_best", "<=", 0, "and it is never the table, which has the most room"),
        ("stand_gap_cm", ">=", 9.99, "crossing between the stands is a real move"),
        ("stand_heights_apart_cm", ">=", 2.7, "and no row can run over both"),
        ("ruler_from_depth_deg", "<=", 8.01, "the ruler lies along the depth of the table"),
        ("ruler_from_depth_deg", ">=", 2.99, "but not parallel to its edge"),
        ("ruler_to_stands_cm", ">=", 8.99, "with room for a hand on either side"),
        ("block_to_block_deg", ">=", 11.99, "two blocks on one stand are not parallel"),
        ("out_of_line_cm", ">=", 1.19, "nor do the three on the stands stand in line"),
        ("block_inset_cm", ">=", 0.99, "every block starts fully on its stand"),
        ("clearance_on_table_cm", ">=", 2.99, "fingers fit round the block on the table"),
        ("x_reach_cm", "<=", 45.0, "everything lies in the range of align_blocks, left to right"),
    ],
    "push_T_two_targets": [
        ("a_block_on_a_shape_leaves_cm2", ">=", 1.5, "no block matches either red shape"),
        ("best_leaves_cm2", ">=", 8.0, "so even the best pair leaves something unmatched"),
        ("next_leaves_more_cm2", ">=", 10.0, "and every other pair leaves clearly more"),
        ("short_and_over_set_off", ">=", 1, "the same pair is best if what is short is set off against what is over"),
        ("the_one_there_is_wrong", ">=", 1, "the block that lies across the smaller shape never belongs on it"),
        ("covered", ">=", 0.10, "it really is in the way"),
        ("covered", "<=", 0.41, "and leaves enough of the red visible to judge its size"),
        ("must_give_way_mm", ">=", 19.9, "nothing gets onto the smaller shape before it has moved by 2 cm"),
        ("turn_needed_deg", ">=", 34.99, "both blocks have to be turned"),
        ("off_the_table_deg", ">=", 7.99, "nothing is parallel to the table"),
        ("off_each_other_deg", ">=", 7.99, "nor to anything else, and no turn is a multiple of 90 degrees"),
        ("way_over_straight", "<=", 1.151, "there is a way past the other blocks that is hardly longer"),
        ("clearance_cm", ">=", 1.99, "closed fingers fit between any two things"),
        ("x_reach_cm", "<=", 45.0, "everything lies in the range of push_T, left to right"),
        ("y_near_cm", ">=", -28.0, "and front"),
        ("y_far_cm", "<=", 7.0, "and back (the range of stack_bowls)"),
    ],
    "pack_objects_into_box_knapsack": [
        ("four_to_spare_cm", ">=", 0.5, "any four of the six things lie side by side in the box"),
        ("five_too_wide_cm", ">=", 0.4, "no five do"),
        ("a_fifth_harms", ">=", 1, "and even on top of each other, one of any five would be spoiled"),
        ("best_and_tape_to_spare_cm", ">=", 1.0, "the best load goes in with the tape as well"),
        ("longest_to_spare_cm", ">=", 2.0, "each thing fits lengthways"),
        ("deeper_than_the_shoe_mm", ">=", 3.0, "the box is as deep as the shoe is high"),
        ("best_worth", ">=", 215, "shoe, toy car and power bank arrive whole and are worth 215"),
        ("worth_more_than_next", ">=", 5, "nothing else that fits is worth as much, though 210 comes close"),
        (
            "worth_more_than_glances",
            ">=",
            5,
            "nor is what a rule of thumb packs: the four dearest, no harm, no victims",
        ),
        ("a_wrong_one_is_nearer", ">=", 1, "toothbrush or hammer lies nearer to the box than what goes in instead"),
        ("apart_deg", ">=", 4.99, "nothing is parallel to anything else"),
        ("to_table_deg", ">=", 4.99, "nor to the table"),
        ("clearance_cm", ">=", 2.49, "fingers fit between any two things"),
        ("x_reach_cm", "<=", 45.0, "everything lies in the range of pack_objects_into_box, left to right"),
        ("y_far_cm", "<=", 4.0, "and hardly further back"),
    ],
    "stack_bowls_with_blockers": [
        ("one_bowl_for_each_arm", ">=", 1, "one bowl only the left arm reaches, one only the right, one both"),
        ("row_in_order_now", ">=", 1, "the three dolls on the mats stand in order at the start"),
        ("fewest_agrees", ">=", 1, "of all complete rows in order, one moves the fewest dolls, the one scored as best"),
        ("to_shift", "<=", 1, "at most one doll of the row has to make way"),
        ("height_step", ">=", 0.12, "neighbours in height differ by more than any error of measurement"),
        ("height_step_mm", ">=", 8.0, "in millimetres"),
        ("largest_height_step", "<=", 0.25, "but have to be compared"),
        ("above_rim_cm", ">=", 0.1, "no doll is hidden behind the rim of its bowl"),
        ("clearance_cm", ">=", 3.49, "fingers fit between bowls and mats"),
        ("row_clearance_cm", ">=", 3.0, "and between the dolls of the row"),
        ("mats_apart_cm", ">=", 0.5, "the mats do not touch"),
        (
            "doll_carry_cm",
            "<=",
            62.0,
            "one arm gets every doll from its place to its mat, tilted by 30 degrees at most",
        ),
        ("x_reach_cm", "<=", 52.0, "everything lies in reach of one arm at least"),
        ("y_far_cm", "<=", 9.0, "and hardly further back than in stack_bowls"),
    ],
    "pour_liquid_into_cup_to_level": [
        ("best_misses_by_mm", ">=", 1.3, "nothing brings the water to both lines exactly"),
        ("best_misses_by_mm", "<=", 1.5, "the best that is possible misses by a quarter of a small block"),
        ("next_misses_by_mm", ">=", 4.2, "and the next best by three quarters of one, or more"),
        ("next_misses_more_by_small_blocks", "<=", 1.01, "at most one small block more, so it has to be worked out"),
        ("big_is_two_small", "<=", 1e-6, "two small blocks are as much as the big one"),
        ("line_mm", ">=", 49.9, "the line is at the same height in every scene"),
        ("line_mm", "<=", 50.6, "within a millimetre, so it does not tell how much is missing"),
        ("goes_in_by_mm", ">=", 5.0, "every block drops into a mug at any heading"),
        ("not_beside_each_other_mm", ">=", 5.0, "but no two of them side by side"),
        ("two_lie_under_the_line_mm", ">=", 5.0, "small and big on top of each other lie under the line"),
        ("line_seen", ">=", 0.3, "the head camera sees a good part of the line inside each mug"),
        ("clearance_cm", ">=", 4.9, "a hand fits between any two things"),
        ("blocks_apart_deg", ">=", 4.99, "no two blocks are parallel"),
        ("blocks_to_table_deg", ">=", 4.99, "nor is one parallel to the table"),
        ("x_reach_cm", "<=", 45.0, "everything lies within reach, left to right"),
        ("y_far_cm", "<=", 4.0, "and front to back"),
    ],
}
# name: (fact that is true or false in a scene, least and largest share of the scenes, what it means)
SHARES = {
    "align_blocks_tri_plane": [
        ("large_is_best", 0.4, 0.6, "the large stand is right in half of the scenes"),
        ("small_is_best", 0.4, 0.6, "and the small one in the other half"),
        ("where_two_blocks_are", 1.0, 1.0, "it is always the stand that holds two blocks already"),
    ],
    "push_T_two_targets": [
        ("leaves_out_the_big_one", 0.2, 0.5, "each of the three blocks is the one to leave out: the big one"),
        ("leaves_out_the_medium_one", 0.2, 0.5, "the medium one"),
        ("leaves_out_the_small_one", 0.2, 0.5, "the small one"),
        ("habit_biggest_on_biggest", 0.0, 0.7, "no habit is right everywhere: the biggest on the biggest"),
        ("habit_by_order_of_size", 0.0, 0.7, "the two biggest, in order"),
        ("habit_best_single_fit_first", 0.0, 0.7, "the best single fit first"),
        ("habit_nearest_blocks", 0.0, 0.3, "the nearest blocks"),
        ("habit_leaves_the_one_that_lies_there", 0.0, 0.0, "the one that lies on the smaller shape stays there"),
    ],
    "pour_liquid_into_cup_to_level": [
        ("right_nothing", 0.1, 0.25, "every choice is right in some of the scenes: no block at all"),
        ("right_one_small", 0.2, 0.4, "one small block"),
        ("right_one_big", 0.2, 0.4, "the big one or both small ones"),
        ("right_small_and_big", 0.1, 0.25, "a small one and the big one"),
        ("right_all_three", 0.05, 0.2, "all three"),
        ("all_three_stick_out", 1.0, 1.0, "which have to be shared out: piled up in one mug they stick out"),
    ],
    "stack_bowls_with_blockers": [
        ("a_doll_has_to_shift", 0.7, 0.9, "mostly a doll of the row has to make way, but not always"),
        ("filling_in_order_is_right", 0.1, 0.3, "putting the two dolls on the free mats is mostly wrong"),
        ("nearest_free_mats_are_right", 0.0, 0.2, "and on the nearest ones nearly always"),
        ("big_in_the_middle", 0.25, 0.42, "each bowl is the one that both arms reach: the big one"),
        ("medium_in_the_middle", 0.25, 0.42, "the medium one"),
        ("small_in_the_middle", 0.25, 0.42, "the small one"),
    ],
}
SEEN_CLAIM = ("seen", ">=", 0.7, "while the arms are at rest, a camera shows most of every object")
FACTS = {
    "align_blocks_tri_plane": align_facts,
    "push_T_two_targets": push_t_facts,
    "pack_objects_into_box_knapsack": pack_facts,
    "stack_bowls_with_blockers": bowls_facts,
    "pour_liquid_into_cup_to_level": pour_facts,
}


def measure(task: tuple[str, int]) -> dict:
    pilot, seed = task
    scene = sample(pilot, seed)
    return FACTS[pilot](scene) | {"seen": min(max(sight.shown(item).values()) for item in scene.values())}


def check(pilot: str, seeds: int) -> dict:
    with ProcessPoolExecutor(min(16, os.cpu_count() or 1)) as pool:
        rows = list(pool.map(measure, [(pilot, seed) for seed in range(seeds)], chunksize=16))
    report = {"pilot": pilot, "seeds": seeds, "claims": []}
    for fact, comparison, limit, meaning in [*CLAIMS[pilot], SEEN_CLAIM]:
        values = np.array([row[fact] for row in rows], dtype=float)
        worst = float(values.min() if comparison == ">=" else values.max())
        broken = int((values < limit).sum() if comparison == ">=" else (values > limit).sum())
        report["claims"].append(
            {
                "fact": fact,
                "worst": round(worst, 4),
                "limit": f"{comparison} {limit:g}",
                "broken": broken,
                "claim": meaning,
            }
        )
    for fact, low, high, meaning in SHARES.get(pilot, []):
        share = float(np.mean([bool(row[fact]) for row in rows]))
        report["claims"].append(
            {
                "fact": f"share of scenes with {fact}",
                "worst": round(share, 3),
                "limit": f"in {low:g} to {high:g}",
                "broken": 0 if low <= share <= high else seeds,
                "claim": meaning,
            }
        )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pilots", nargs="*", default=sorted(CLAIMS))
    parser.add_argument("--seeds", type=int, default=2000)
    parser.add_argument("--json")
    args = parser.parse_args()
    reports = [check(pilot, args.seeds) for pilot in args.pilots]
    for report in reports:
        print(f"{report['pilot']}: {report['seeds']} seeds")
        for row in report["claims"]:
            mark = f"BROKEN for {row['broken']} seeds" if row["broken"] else "holds"
            print(f"  {mark:6s} {row['claim']}: {row['fact']} {row['limit']}, worst {row['worst']}")
    if args.json:
        with open(args.json, "w") as file:
            json.dump(reports, file, indent=1)
    return int(any(row["broken"] for report in reports for row in report["claims"]))


if __name__ == "__main__":
    sys.exit(main())
