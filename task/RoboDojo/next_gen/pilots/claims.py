"""Check what each pilot's design claims about its scene, over many seeds and without the evaluator.

    python -m task.RoboDojo.next_gen.pilots.claims align_blocks_tri_plane --seeds 2000

``facts`` returns the numbers a claim rests on for one seed. ``CLAIMS`` lists the claims. The report gives the
worst value over all seeds, and the command fails if any seed breaks a claim.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import combinations, pairwise, permutations
import json
import os
from pathlib import Path
import sys

import numpy as np

from task.RoboDojo.next_gen.pilots import layouts, sight
from task.RoboDojo.next_gen.pilots.layouts import (
    BOX_FLOOR,
    BOX_FLOOR_AT,
    DOLLS,
    GOODS,
    IN_BOWLS,
    ON_MATS,
    arrives,
    best_surface,
    clear,
    covered,
    doll_carries,
    gap,
    heading,
    inset,
    loads,
    must_give_way,
    one_arm,
    out_of_line,
    passing,
    sample,
    straight_home_hits,
    tee,
    to_shift,
    turn,
    way_round,
    weight_to_move,
)

# align_blocks_tri_plane -----------------------------------------------------------------------------------

BLOCKS = ("big0", "small0", "small1", "big1")
ALIGN_TOLERANCE = 0.005  # what a placed block and a measured edge may be off by, together


def row_room(length: float, depth: float, blocks: list[float]) -> float:
    """Largest spare length for a straight row of square blocks lying fully on a ``length`` x ``depth`` top.

    The row may be turned by any angle and the blocks may come in any order, flush on one face or centred;
    negative means that even the shortest row sticks out by that much.
    """
    angles = np.radians(np.arange(0.0, 90.01, 0.25))
    cos, sin = np.cos(angles), np.sin(angles)
    span, best = sum(blocks), -np.inf
    # Lower bound of the space a row needs: its centre line of length ``span`` with the smallest block at both
    # ends, so no order or offset of the blocks can need less.
    end = min(blocks)
    along = (length - end * sin) / np.maximum(cos, 1e-9)
    across = (depth - end * cos) / np.maximum(sin, 1e-9)
    best = float(np.minimum(along, across).max())
    return best - span


def align_facts(scene: dict) -> dict:
    blocks = {name: scene[name] for name in BLOCKS}
    edges = [block.size[0] for block in blocks.values()]
    stands = {name: scene[name] for name in ("small_stand", "large_stand")}
    weight, best = weight_to_move(scene), best_surface(scene)
    others_weight = [w for name, w in weight.items() if name != best]
    small, large = stands["small_stand"], stands["large_stand"]
    room = {name: row_room(*stand.size[:2], edges) for name, stand in stands.items()}
    others = [*blocks.values(), scene["ruler"]]
    (single,) = [block for block in blocks.values() if block.on == "table"]
    raised = [block for block in blocks.values() if block.on != "table"]
    on_table = [single, scene["ruler"], small, large]
    there = {name: [n for n, block in blocks.items() if block.on == name] for name in weight}  # where the row fits
    pair = next((name for name, names in there.items() if len(names) == 2), None)
    single_big = next((name for name, names in there.items() if len(names) == 1 and names[0].startswith("big")), None)
    return {
        "row_cm": 100 * sum(edges),
        "small_stand_margin_cm": 100 * abs(room["small_stand"]),
        "small_stand_margin_share": abs(room["small_stand"]) / sum(edges),
        "large_stand_spare_cm": 100 * room["large_stand"],
        "small_stand_area_share": small.size[0] * small.size[1] / sum(e * e for e in edges),
        "next_surface_share_more": min(others_weight) / weight[best] - 1,
        "blocks_to_move": sum(block.on != best for block in blocks.values()),
        "large_is_best": best == "large_stand",
        "small_is_best": best == "small_stand",
        "table_is_best": best == "table",
        "small_if_it_fits_else_large": best == ("small_stand" if room["small_stand"] > 0 else "large_stand"),
        # The first of these rules got every scene right while a big block weighed twice as much as a small one everywhere.
        "most_blocks_else_single_big": best == (pair or single_big),
        "single_big_else_most_blocks": best == (single_big or pair),
        "small_if_it_fits_else_least": room["small_stand"] <= 0 or best == "small_stand",
        "stand_gap_cm": 100 * gap(small.corners, large.corners),
        "block_to_edge_deg": min(turn(b.yaw, stands[b.on].yaw) for b in raised),
        "table_block_to_others_deg": min(turn(single.yaw, o.yaw) for o in (small, large, scene["ruler"])),
        "stand_to_table_edge_deg": min(turn(stand.yaw) for stand in stands.values()),
        "block_inset_cm": 100 * min(inset(b, stands[b.on]) for b in raised),
        "clearance_on_table_cm": 100
        * min(gap(a.corners, b.corners) for i, a in enumerate(on_table) for b in on_table[i + 1 :]),
        "ruler_to_table_deg": turn(scene["ruler"].yaw),
        "ruler_to_stands_deg": min(turn(scene["ruler"].yaw, stand.yaw) for stand in stands.values()),
        "out_of_line_cm": 100 * out_of_line(*raised),
        "x_reach_cm": 100 * max(abs(o.pos[0]) for o in others),
    }


# push_T_two_targets ---------------------------------------------------------------------------------------


def push_t_facts(scene: dict) -> dict:
    match, spare, big = scene["t_match"], scene["t_spare"], scene["t_big"]
    small_pad, big_pad = scene["outline_small"], scene["outline_big"]
    home = tee("big", "home", *big_pad.pos[:2], big_pad.yaw)

    def distance(a, b) -> float:
        return float(np.hypot(a.pos[0] - b.pos[0], a.pos[1] - b.pos[1]))

    near, far = sorted((match, spare), key=lambda block: distance(block, small_pad))
    way = way_round(match.pos, small_pad.pos, [spare, home], passing(match))[1]
    big_way = way_round(big.pos, big_pad.pos, [spare, match], passing(big))[1]
    blocks = [match, spare, big]
    apart = [(a, b) for i, a in enumerate(blocks) for b in blocks[i + 1 :]]
    apart += [(match, small_pad), (spare, small_pad), *((b, big_pad) for b in blocks), (small_pad, home)]
    small, medium = sorted((match, spare), key=lambda block: block.size[0])
    return {
        "match_rim_mm": 500 * min(small_pad.size[i] - match.size[i] for i in (0, 1)),
        "big_rim_mm": 500 * min(big_pad.size[i] - big.size[i] for i in (0, 1)),
        "spare_off_mm": 1000 * min(abs(spare.size[i] - small_pad.size[i]) for i in (0, 1)),
        "medium_over_small": medium.size[0] / small.size[0] - 1,
        "medium_under_big": 1 - medium.size[0] / big.size[0],
        "near_share_of_push": distance(near, small_pad) / distance(far, small_pad),
        "way_over_straight": way / distance(match, small_pad),
        "big_way_over_straight": big_way / distance(big, big_pad),
        "pad_covered": covered(big, small_pad),
        "big_must_give_way_mm": 1000 * must_give_way(big, small_pad, "small" if match is small else "medium"),
        "turn_needed_deg": min(
            heading(a.yaw, b.yaw) for a, b in ((match, small_pad), (big, big_pad), (spare, small_pad))
        ),
        "off_right_angle_deg": min(
            turn(a.yaw, b.yaw) for a, b in ((match, small_pad), (big, big_pad), (spare, small_pad))
        ),
        "off_the_table_deg": min(turn(item.yaw) for item in scene.values()),
        "clearance_cm": 100 * min(clear(a, b) for a, b in apart),
        "x_reach_cm": 100 * max(abs(item.pos[0]) for item in scene.values()),
        "y_near_cm": 100 * min(item.pos[1] for item in scene.values()),
        "y_far_cm": 100 * max(item.pos[1] for item in scene.values()),
        "far_one_is_right": match is far,
        "smallest_is_right": match is small,
        "big_straight_home_hits": straight_home_hits(big, big_pad, [match, spare]),
        "hits_the_right_one": straight_home_hits(big, big_pad, [match]),
    }


# pack_objects_into_box_knapsack ---------------------------------------------------------------------------


@lru_cache(None)
def packing_sets() -> dict[frozenset, tuple[float, float]]:
    """Room that every set of items leaves in the box (m), side by side and nested as tightly as the shapes allow.

    From ``packing_sets.json``, the same for every seed; below zero the set does not fit.
    """
    rows = json.loads(Path(__file__).with_name("packing_sets.json").read_text(encoding="utf-8"))
    along, across = BOX_FLOOR
    return {
        frozenset(row["items"]): (
            across - row["side_by_side"],
            max(across - row["nested_along"], along - row["nested_across"]),
        )
        for row in rows
    }


def packing(scene: dict) -> dict:
    """What the values of this scene make of that."""
    rooms, values = packing_sets(), {name: scene[name].value for name in GOODS}
    value = {names: arrives(names, values) for names in rooms}
    best_value, best = loads(scene)[0]
    fits = [names for names, (_, nested) in rooms.items() if nested >= 0]
    lower = max(value[names] for names in fits if value[names] < best_value)
    four = frozenset(sorted(values, key=values.get)[-4:])
    # What a rule of thumb packs: nothing that harms, nothing that suffers, or the dearer one of each pair.
    glances = [
        load
        for load in (
            ("toothbrush", "car", "power_bank"),
            ("shoe", "hammer"),
            ("shoe", "car"),
            ("shoe", "power_bank"),
            ("toothbrush", "hammer", "power_bank"),
            ("toothbrush", "hammer", "tape"),
        )
        if set(load) != set(best)
    ]
    dearest = max((names for names, (room, _) in rooms.items() if room >= 0), key=lambda s: sum(values[n] for n in s))
    return {
        "best_even_nested": float(max(value[names] for names in fits) == best_value),
        "best_spare_cm": 100 * rooms[frozenset(best)][0],
        "best_over_next": best_value / lower - 1,
        "best_over_glances": best_value / max(arrives(load, values) for load in glances) - 1,
        "four_too_wide_cm": -100 * rooms[four][1],
        "four_side_by_side_over_floor": -rooms[four][0] / BOX_FLOOR[1],
        "better_sets_too_wide_cm": -100 * max(rooms[names][1] for names in rooms if value[names] > best_value),
        "shoe_stays_out": "shoe" not in best,
        "hammer_goes_in": "hammer" in best,
        "car_goes_in": "car" in best,
        "the_three_lowest": set(best) == {"toothbrush", "hammer", "power_bank"},
        "sticker_prices_mislead": arrives(dearest, values) < best_value,
        "shoe_with_the_dearest": set(best) == {"shoe", max(("hammer", "car", "power_bank"), key=values.get)},
        "shoe_by_ratio": ("shoe" in best) == (values["shoe"] >= 1.75 * values["toothbrush"]),
        "shoe_by_difference": ("shoe" in best) == (values["shoe"] - values["toothbrush"] >= 35),
        "shoe_by_price": ("shoe" in best) == (values["shoe"] >= 90),
    }


def pack_facts(scene: dict) -> dict:
    box, tape = scene["box"], scene["tape"]
    others = [item for name, item in scene.items() if name not in ("box", "tape")]
    middle = box.rotation @ np.array(BOX_FLOOR_AT) + np.array(box.pos[:2])
    reach = np.abs((tape.corners - middle) @ box.rotation).max(axis=0)
    ground = [box, *others]
    return packing(scene) | {
        "strip_beside_tape_cm": 100 * float((np.array(BOX_FLOOR) / 2 - reach).max()),
        "tape_inside_cm": 100 * float((np.array(BOX_FLOOR) / 2 - reach).min()),
        "tape_to_box_deg": turn(tape.yaw, box.yaw),
        "apart_deg": min(turn(a.yaw, b.yaw) for i, a in enumerate(ground) for b in ground[i + 1 :]),
        "box_to_table_deg": turn(box.yaw),
        "clearance_cm": 100 * min(clear(a, b) for i, a in enumerate(ground) for b in ground[i + 1 :]),
        "x_reach_cm": 100 * max(abs(item.pos[0]) for item in others),
        "y_far_cm": 100 * max(item.pos[1] for item in others),
    }


# stack_bowls_with_blockers --------------------------------------------------------------------------------


def bowls_facts(scene: dict) -> dict:
    mats, heights = [scene[f"mat{i}"] for i in range(5)], [scene[name].size[2] for name in DOLLS]
    now = {name: int(scene[name].on[-1]) for name in ON_MATS}
    # Every way to put five dolls on five mats so that they stand in order, and how many of the row it moves.
    sorted_rows = [
        dict(zip(DOLLS, places, strict=True))
        for places in permutations(range(5))
        if np.all(np.diff([heights[places.index(mat)] for mat in range(5)]) < 0)
        or np.all(np.diff([heights[places.index(mat)] for mat in range(5)]) > 0)
    ]
    moved = sorted(sum(row[name] != mat for name, mat in now.items()) for row in sorted_rows)
    free = [mat for mat in range(5) if mat not in now.values()]
    filled = [now | dict(zip(IN_BOWLS, mats, strict=True)) for mats in (free, free[::-1])]

    def distance(a, b) -> float:
        return float(np.hypot(a.pos[0] - b.pos[0], a.pos[1] - b.pos[1]))

    near = min(free, key=lambda mat: distance(scene["bowl_big"], mats[mat]))
    nearest = now | {"doll_in_big": near, "doll_in_medium": next(mat for mat in free if mat != near)}
    bowls = [scene[name] for name in ("bowl_big", "bowl_medium", "bowl_small")]
    apart = [clear(a, b) for i, a in enumerate(bowls) for b in [*bowls[i + 1 :], *mats]]
    tall = sorted(heights, reverse=True)
    return {
        "to_shift": moved[0],
        "fewest_agrees": float(moved[0] == len(to_shift(scene)) and moved[1] > moved[0]),
        "other_way_round_moves_more": moved[1] - moved[0],
        "a_doll_has_to_shift": moved[0] > 0,
        "filling_in_order_is_right": any(row in sorted_rows for row in filled),
        "nearest_free_mats_are_right": nearest in sorted_rows,
        "height_step": min(a / b for a, b in pairwise(tall)) - 1,
        "largest_height_step": max(a / b for a, b in pairwise(tall)) - 1,
        "height_step_mm": 1000 * min(a - b for a, b in pairwise(tall)),
        "above_rim_cm": 100 * min(scene[d].pos[2] + scene[d].size[2] - scene[b].size[2] for d, b in IN_BOWLS.items()),
        "clearance_cm": 100 * min(apart),
        "row_clearance_cm": 100 * min(clear(scene[a], scene[b]) for a, b in combinations(ON_MATS, 2)),
        "mats_apart_cm": 100 * min(clear(a, b) for a, b in pairwise(mats)),
        "bowls_across_cm": 100 * float(np.ptp([bowl.pos[1] for bowl in bowls])),
        "doll_carry_cm": 100 * max(one_arm(*ends) for ends in doll_carries(scene)),
        "bowl_carry_cm": 100 * one_arm(scene["bowl_medium"], scene["bowl_big"]),
        "small_bowl_carry_cm": 100 * one_arm(scene["bowl_small"], scene["bowl_medium"]),
        "mat_reach_cm": 100 * max(min(np.hypot(m.pos[0] - x, m.pos[1] + 0.45) for x in (-0.3, 0.3)) for m in mats),
        "x_reach_cm": 100 * max(abs(item.pos[0]) for item in scene.values()),
        "y_far_cm": 100 * max(item.pos[1] for item in scene.values()),
    }


# pour_liquid_into_cup_to_level ----------------------------------------------------------------------------


def seen_inside(mug, height: float, radius: float = layouts.MUG_RADIUS) -> float:
    """Share of a circle inside the mug, ``height`` above its floor, that the head camera sees past the rim."""
    angles = np.linspace(0, 2 * np.pi, 180, endpoint=False)
    middle, camera = layouts.mug_axis(mug), np.array(sight.CAMERAS["cam_head"][1])
    ring = middle + radius * np.stack([np.cos(angles), np.sin(angles)], axis=1)
    points = np.column_stack([ring, np.full(len(ring), mug.pos[2] + layouts.MUG_FLOOR + height)])
    rim = mug.pos[2] + layouts.MUG_FLOOR + layouts.MUG_DEPTH
    share = (rim - points[:, 2]) / (camera[2] - points[:, 2])
    crossing = points[:, :2] + share[:, None] * (camera[:2] - points[:, :2])
    return float((np.hypot(*(crossing - middle).T) <= layouts.MUG_RADIUS + 1e-6).mean())


def first_mug_may_be_off(scene: dict, stone: str) -> float:
    """By how many mm, up or down, the first mug may miss the line so that the second still ends within 3 mm of it."""
    line, whole, size = layouts.line_of(scene), layouts.water_of(scene), layouts.shape_of(scene[stone])
    off = np.arange(0, 3.01, 0.05)
    good = [
        all(abs(layouts.level_with(whole - line - side * mm / 1000, [size]) - line) <= 0.0033 for side in (-1, 1))
        for mm in off
    ]
    return float(off[good.index(False) - 1] if False in good else off[-1])


def pour_facts(scene: dict) -> dict:
    solids, line, whole = layouts.solids_of(scene), layouts.line_of(scene), layouts.water_of(scene)
    rest = min(whole - line, line)  # what the second mug gets
    short, best = 1000 * layouts.lacks(scene), layouts.fitting(scene)
    going_in = {name: size for name, size in solids.items() if layouts.goes_in(size)}
    # What stays missing in both mugs together with one solid, however the water is shared and whenever it goes in.
    # A miss of twice 3.3 mm can be shared so that both mugs still pass.
    missing = {name: 1000 * layouts.lacks(scene, [size]) for name, size in going_in.items()}
    enough = [name for name in missing if layouts.closes_gap(scene, name)]
    too_small = [value for name, value in missing.items() if name not in enough]
    too_large = [off for name in enough if (off := 1000 * layouts.off_with(scene, name)) > 2 * 3.3]
    volume = {name: layouts.volume(size) for name, size in solids.items()}
    corners = [layouts.corners_of(size) for size in solids.values()]
    everything = list(scene.values())
    apart = [(a, b) for i, a in enumerate(everything) for b in everything[i + 1 :]]
    loose = [scene[name] for name in solids]
    needed = short > 0
    return {
        "water_to_spare_mm": -short if not needed else np.inf,
        "short_by_mm": short if needed else np.inf,
        "best_off_mm": abs(1000 * layouts.off_with(scene, best)) if needed else 0.0,
        "first_mug_may_be_off_mm": first_mug_may_be_off(scene, best) if needed else np.inf,
        "wrong_one_misses_by_mm": min(too_small) if needed and too_small else np.inf,
        "wrong_one_misses_by_share": min(too_small) / (1000 * line) if needed and too_small else 0.0,
        "too_large_by_mm": min(too_large) if needed and too_large else np.inf,
        "line_seen": min(seen_inside(scene[mug], line) for mug in ("mug_a", "mug_b")),
        "rest_level_seen": min(seen_inside(scene[mug], rest) for mug in ("mug_a", "mug_b")),
        "goes_in_by_mm": 1000 * min(2 * layouts.MUG_RADIUS - c for c in corners if c < 2 * layouts.MUG_RADIUS),
        "too_wide_by_mm": 1000
        * min((c - 2 * layouts.MUG_RADIUS for c in corners if c > 2 * layouts.MUG_RADIUS), default=np.inf),
        "too_wide_side_mm": 1000 * min(2 * layouts.MUG_RADIUS - size[0] for size in solids.values()),
        "water_suffices": not needed,
        "small_gap": needed and short < 14,
        "wide_gap": short >= 14,
        "smallest_if_dry": not needed or best == min(volume, key=volume.get),
        "largest_that_goes_in_if_dry": not needed or best == max(going_in, key=volume.get),
        "line_tells": short >= 14 if line > 0.035 else not needed,
        "clearance_cm": 100 * min(layouts.clear(a, b) for a, b in apart),
        "solids_apart_deg": min(turn(a.yaw, b.yaw) for i, a in enumerate(loose) for b in loose[i + 1 :]),
        "solids_to_table_deg": min(turn(item.yaw) for item in loose),
        "x_reach_cm": 100 * max(abs(item.pos[0]) for item in everything),
        "y_far_cm": 100 * max(item.pos[1] for item in everything),
    }


# name: (fact, comparison, limit, what it means)
CLAIMS = {
    "align_blocks_tri_plane": [
        ("small_stand_margin_cm", ">=", 100 * 3 * ALIGN_TOLERANCE, "the row clearly fits on the small stand or not"),
        ("small_stand_margin_share", "<=", 0.25, "but only just, so it has to be worked out"),
        ("small_stand_area_share", ">=", 1.5, "and the blocks would fit there as a cluster"),
        ("large_stand_spare_cm", ">=", 5.0, "the row fits on the large stand with room to work"),
        ("next_surface_share_more", ">=", 0.14, "another surface takes at least a seventh more weight"),
        ("next_surface_share_more", "<=", 0.3334, "but at most a third more weight, so it has to be added up"),
        ("blocks_to_move", ">=", 2, "and something has to be moved in any case"),
        ("stand_gap_cm", ">=", 10.0, "crossing between the stands is a real move"),
        ("block_to_edge_deg", ">=", 11.99, "no block starts parallel to an edge of its stand"),
        ("table_block_to_others_deg", ">=", 11.99, "nor the table block to anything near it"),
        ("stand_to_table_edge_deg", ">=", 8.0, "no stand is parallel to the table"),
        ("ruler_to_table_deg", ">=", 2.99, "nor is the set square"),
        ("ruler_to_stands_deg", ">=", 2.99, "which is not parallel to a stand either"),
        ("out_of_line_cm", ">=", 1.2, "the three blocks on the stands do not start in line"),
        ("block_inset_cm", ">=", 0.79, "every block starts fully on its stand"),
        ("clearance_on_table_cm", ">=", 2.49, "a gripper fits between the things on the table"),
    ],
}
CLAIMS["push_T_two_targets"] = [
    ("match_rim_mm", ">=", 1.99, "one of the two smaller blocks fits the smaller pad with a rim all round"),
    ("big_rim_mm", ">=", 1.99, "and so does the big one"),
    ("spare_off_mm", ">=", 7.9, "the other one is too large or too small for it both ways"),
    ("medium_over_small", "<=", 0.25, "but the two are close enough to be mistaken for each other"),
    ("medium_under_big", ">=", 0.24, "and is clearly not the big one"),
    ("near_share_of_push", "<=", 0.40, "the near block needs less than half the pushing of the far one"),
    ("way_over_straight", "<=", 1.121, "a way round the spare block exists and is hardly longer"),
    ("big_way_over_straight", "<=", 1.15, "the big T can go home without touching the others"),
    ("pad_covered", ">=", 0.10, "the big T really is in the way on the smaller pad"),
    ("pad_covered", "<=", 0.32, "and leaves enough of the pad visible to judge its size"),
    ("big_must_give_way_mm", ">=", 20, "no block gets onto the smaller pad without shoving it by more than 1 cm"),
    ("turn_needed_deg", ">=", 34.99, "every block has to be turned"),
    ("off_right_angle_deg", ">=", 9.99, "and never by a multiple of 90 degrees"),
    ("off_the_table_deg", ">=", 7.99, "nothing is parallel to the table"),
    ("clearance_cm", ">=", 2.49, "a closed gripper fits between any two things"),
    ("x_reach_cm", "<=", 45.0, "everything lies in the range of push_T, left to right"),
    ("y_near_cm", ">=", -25.0, "and front"),
    ("y_far_cm", "<=", 7.0, "and back (the range of stack_bowls)"),
]
CLAIMS["pack_objects_into_box_knapsack"] = [
    ("best_even_nested", ">=", 1.0, "no other load is worth more, even nested as tightly as the shapes allow"),
    ("best_spare_cm", ">=", 1.5, "the best one goes in side by side with room for the gripper to work"),
    ("best_over_next", ">=", 0.0299, "the next best one is worth less, by the values that the instruction states"),
    ("best_over_next", "<=", 0.0801, "but not so much less that a glance settles it"),
    (
        "best_over_glances",
        ">=",
        0.0299,
        "so is every other load that a rule of thumb packs: no harm, no victims, the dearer of each pair",
    ),
    ("four_too_wide_cm", ">=", 0.5, "the four most valuable items do not fit, even nested"),
    ("four_side_by_side_over_floor", "<=", 0.32, "but not so much too wide that a glance settles it"),
    ("better_sets_too_wide_cm", ">=", 0.5, "nor does any set that would be worth more"),
    ("strip_beside_tape_cm", "<=", 2.3, "nothing goes in flat beside the tape (the toothbrush needs 2.0 cm and air)"),
    ("tape_inside_cm", ">=", 0.5, "the tape lies free of the walls"),
    ("tape_to_box_deg", ">=", 37.9, "across the floor"),
    ("apart_deg", ">=", 4.99, "nothing is parallel to anything else"),
    ("box_to_table_deg", ">=", 7.99, "nor the box to the table"),
    ("clearance_cm", ">=", 2.49, "a gripper fits between any two things"),
    ("x_reach_cm", "<=", 45.0, "everything lies in the range of pack_objects_into_box, left to right"),
    ("y_far_cm", "<=", 4.0, "and hardly further back"),
]
CLAIMS["stack_bowls_with_blockers"] = [
    ("fewest_agrees", ">=", 1.0, "of all rows in order, one moves the fewest dolls, and it is the one scored as best"),
    ("to_shift", "<=", 1, "at most one doll of the row has to make way"),
    ("other_way_round_moves_more", ">=", 1, "turning the row round takes more pick-ups"),
    ("height_step", ">=", 0.12, "neighbours in height differ by more than any error of measurement"),
    ("height_step_mm", ">=", 8.0, "in millimetres"),
    ("largest_height_step", "<=", 0.25, "but have to be compared"),
    ("above_rim_cm", ">=", 0.1, "no doll is hidden behind the rim of its bowl"),
    ("clearance_cm", ">=", 3.49, "a gripper fits between bowls and mats"),
    ("row_clearance_cm", ">=", 3.0, "and between the dolls of the row"),
    ("mats_apart_cm", ">=", 0.5, "the mats do not touch"),
    ("bowls_across_cm", ">=", 1.99, "the bowls are not in a line"),
    ("mat_reach_cm", "<=", 53.0, "every mat is in reach of a hand tilted by less than 15 degrees"),
    ("doll_carry_cm", "<=", 62.0, "one arm gets every doll from its place to its mat, tilted by 30 degrees at most"),
    ("bowl_carry_cm", "<=", 62.0, "and the medium bowl into the big one"),
    ("small_bowl_carry_cm", "<=", 62.0, "and the small bowl into the medium one, before or after that"),
    ("x_reach_cm", "<=", 45.0, "everything lies in the range of stack_bowls, left to right"),
    ("y_far_cm", "<=", 9.0, "and hardly further back"),
]
CLAIMS["pour_liquid_into_cup_to_level"] = [
    ("water_to_spare_mm", ">=", 6.99, "where no solid is needed, the water clearly suffices"),
    ("short_by_mm", ">=", 9.0, "elsewhere the bottle runs dry when the second mug is clearly short"),
    ("best_off_mm", "<=", 1.9, "and one solid brings it to the line"),
    ("wrong_one_misses_by_mm", ">=", 8.2, "a solid that is too small leaves one mug outside the 3 mm in any case"),
    ("wrong_one_misses_by_share", "<=", 0.26, "but comes close enough to need working out"),
    ("too_large_by_mm", ">=", 8.2, "one that is too large overshoots by as much once the bottle is empty"),
    ("goes_in_by_mm", ">=", 5.0, "every solid either drops into a mug at any heading"),
    ("too_wide_by_mm", ">=", 4.0, "or clearly does not, across the corners"),
    ("too_wide_side_mm", ">=", 10.0, "although its sides are much narrower than the mug"),
    ("line_seen", ">=", 0.3, "the head camera sees a good part of the line inside each mug"),
    ("rest_level_seen", ">=", 0.15, "and the surface of the rest against the far wall"),
    ("clearance_cm", ">=", 2.49, "a gripper fits between any two things"),
    ("solids_apart_deg", ">=", 4.99, "no two solids are parallel"),
    ("solids_to_table_deg", ">=", 4.99, "nor is one parallel to the table"),
    ("x_reach_cm", "<=", 45.0, "everything lies within reach, left to right"),
    ("y_far_cm", "<=", 4.0, "and front to back"),
]
# name: (fact that is true or false in a scene, least and largest share of the scenes, what it means)
SHARES = {
    "align_blocks_tri_plane": [
        ("small_is_best", 0.15, 0.25, "no surface is right by habit: not the small stand"),
        ("large_is_best", 0.35, 0.45, "nor the large one"),
        ("table_is_best", 0.35, 0.45, "nor the table"),
        ("small_if_it_fits_else_large", 0.20, 0.40, "nor the small stand if the row fits and otherwise the large one"),
        ("most_blocks_else_single_big", 0.60, 0.75, "nor where two blocks are and otherwise where a big one is"),
        ("single_big_else_most_blocks", 0.40, 0.75, "nor the other way round"),
    ],
    "push_T_two_targets": [
        ("far_one_is_right", 0.4, 0.6, "neither 'the near block' nor 'the far block' is a rule that works"),
        ("smallest_is_right", 0.4, 0.6, "nor does 'the smaller block to the smaller pad'"),
        ("big_straight_home_hits", 0.35, 0.65, "sliding the big T straight home runs into a block in half of them"),
        ("hits_the_right_one", 0.1, 0.35, "and that is often the matching one"),
    ],
    "pack_objects_into_box_knapsack": [
        ("shoe_stays_out", 0.4, 0.6, "'no mud in the box' is right only half of the time"),
        (
            "the_three_lowest",
            0.15,
            0.35,
            "'whatever stays below the walls', always the same three, is right in a quarter",
        ),
        ("car_goes_in", 0.32, 0.52, "the car goes in when it is worth more than the hammer that would break it"),
        ("hammer_goes_in", 0.32, 0.52, "and the hammer as often"),
        ("shoe_with_the_dearest", 0.4, 0.6, "'the shoe and the dearest thing it does not harm' is right in half"),
        ("shoe_by_ratio", 0.4, 0.8, "how many times the toothbrush the shoe is worth does not settle it"),
        ("shoe_by_difference", 0.4, 0.8, "nor how much more"),
        ("shoe_by_price", 0.4, 0.8, "nor the price of the shoe alone"),
        ("sticker_prices_mislead", 0.4, 0.6, "the dearest things that fit are not the best load half of the time"),
    ],
    "pour_liquid_into_cup_to_level": [
        ("water_suffices", 0.18, 0.32, "nothing has to go into a mug in a quarter of the scenes"),
        ("small_gap", 0.33, 0.47, "the small cube is right in 40 percent"),
        ("wide_gap", 0.28, 0.42, "and the cylinder in 35 percent, so no stone is right by habit"),
        ("smallest_if_dry", 0.5, 0.72, "nor is the smallest one whenever the bottle runs dry"),
        ("largest_that_goes_in_if_dry", 0.5, 0.72, "nor the largest one that goes into a mug"),
        ("line_tells", 0.45, 0.67, "the height of the line does not tell how much is missing"),
    ],
    "stack_bowls_with_blockers": [
        ("a_doll_has_to_shift", 0.7, 0.9, "mostly a doll of the row has to make way, but not always"),
        ("filling_in_order_is_right", 0.1, 0.3, "putting the two dolls on the free mats is mostly wrong"),
        ("nearest_free_mats_are_right", 0.0, 0.15, "and on the nearest ones nearly always"),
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
