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
    IN_BOWLS,
    ON_MATS,
    PASSING,
    PASSING_BIG,
    clear,
    covered,
    gap,
    heading,
    inset,
    must_give_way,
    out_of_line,
    sample,
    tee,
    to_shift,
    turn,
    way_round,
)

# align_blocks_tri_plane -----------------------------------------------------------------------------------

BLOCKS = ("big0", "small0", "small1", "big1")
SURFACES = ("small_stand", "large_stand", "table")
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
    lifted = {s: sum(b.mass for b in blocks.values() if b.on != s) for s in SURFACES}
    lifts = {s: sum(b.on != s for b in blocks.values()) for s in SURFACES}
    small, large = stands["small_stand"], stands["large_stand"]
    room = {name: row_room(*stand.size[:2], edges) for name, stand in stands.items()}
    others = [*blocks.values(), scene["ruler"]]
    on_table = [scene["small1"], scene["ruler"], small, large]
    return {
        "row_cm": 100 * sum(edges),
        "row_fits_small_stand": room["small_stand"] > 0,
        "small_stand_margin_cm": 100 * abs(room["small_stand"]),
        "small_stand_margin_share": abs(room["small_stand"]) / sum(edges),
        "large_stand_spare_cm": 100 * room["large_stand"],
        "small_stand_area_share": small.size[0] * small.size[1] / sum(e * e for e in edges),
        "table_extra_weight": lifted["table"] / lifted["large_stand"] - 1,
        "large_extra_weight_over_small": lifted["large_stand"] / lifted["small_stand"] - 1,
        "lifts_large": lifts["large_stand"],
        "lifts_table": lifts["table"],
        "stand_gap_cm": 100 * gap(small.corners, large.corners),
        "block_to_edge_deg": min(turn(b.yaw, stands[b.on].yaw) for b in blocks.values() if b.on != "table"),
        "table_block_to_others_deg": min(turn(scene["small1"].yaw, o.yaw) for o in (small, large, scene["ruler"])),
        "stand_to_table_edge_deg": min(turn(stand.yaw) for stand in stands.values()),
        "block_inset_cm": 100 * min(inset(b, stands[b.on]) for b in blocks.values() if b.on != "table"),
        "clearance_on_table_cm": 100
        * min(gap(a.corners, b.corners) for i, a in enumerate(on_table) for b in on_table[i + 1 :]),
        "ruler_to_table_deg": turn(scene["ruler"].yaw),
        "out_of_line_cm": 100 * out_of_line(blocks["small0"], blocks["big0"], blocks["big1"]),
        "x_reach_cm": 100 * max(abs(o.pos[0]) for o in others),
    }


# push_T_two_targets ---------------------------------------------------------------------------------------


def push_t_facts(scene: dict) -> dict:
    small, medium, big = scene["t_small"], scene["t_medium"], scene["t_big"]
    small_pad, big_pad = scene["outline_small"], scene["outline_big"]
    home = tee("big", "home", *big_pad.pos[:2], big_pad.yaw)

    def distance(a, b) -> float:
        return float(np.hypot(a.pos[0] - b.pos[0], a.pos[1] - b.pos[1]))

    straight = distance(small, small_pad)
    way = way_round(small.pos, small_pad.pos, [medium, home], PASSING)[1]
    big_way = way_round(big.pos, big_pad.pos, [medium, small], PASSING_BIG)[1]
    blocks = [small, medium, big]
    apart = [(a, b) for i, a in enumerate(blocks) for b in blocks[i + 1 :]]
    apart += [(small, small_pad), (medium, small_pad), *((b, big_pad) for b in blocks), (small_pad, home)]
    return {
        "small_rim_mm": 500 * min(small_pad.size[i] - small.size[i] for i in (0, 1)),
        "big_rim_mm": 500 * min(big_pad.size[i] - big.size[i] for i in (0, 1)),
        "medium_too_large_mm": 1000 * min(medium.size[i] - small_pad.size[i] for i in (0, 1)),
        "medium_over_small": medium.size[0] / small.size[0] - 1,
        "medium_under_big": 1 - medium.size[0] / big.size[0],
        "lure_share_of_push": distance(medium, small_pad) / straight,
        "way_over_straight": way / straight,
        "big_way_over_straight": big_way / distance(big, big_pad),
        "pad_covered": covered(big, small_pad),
        "big_must_give_way_mm": 1000 * must_give_way(big, small_pad),
        "turn_needed_deg": min(
            heading(a.yaw, b.yaw) for a, b in ((small, small_pad), (big, big_pad), (medium, small_pad))
        ),
        "off_right_angle_deg": min(
            turn(a.yaw, b.yaw) for a, b in ((small, small_pad), (big, big_pad), (medium, small_pad))
        ),
        "clearance_cm": 100 * min(clear(a, b) for a, b in apart),
        "x_reach_cm": 100 * max(abs(item.pos[0]) for item in scene.values()),
        "y_near_cm": 100 * min(item.pos[1] for item in scene.values()),
        "y_far_cm": 100 * max(item.pos[1] for item in scene.values()),
    }


# pack_objects_into_box_knapsack ---------------------------------------------------------------------------

EXPENSIVE = {"shoe", "toothbrush", "car", "hammer"}


@lru_cache(None)
def packing() -> dict:
    """What the outlines of the items allow, from ``packing_sets.json`` (the same for every seed)."""
    rows = json.loads(Path(__file__).with_name("packing_sets.json").read_text(encoding="utf-8"))
    along, across = BOX_FLOOR
    spare = [max(across - row["nested_along"], along - row["nested_across"]) for row in rows]
    fits = [row for row, room in zip(rows, spare, strict=True) if room >= 0]
    best = fits[0]

    def load(*names) -> dict:
        return next(row for row in rows if set(row["items"]) == set(names))

    glances = {
        "without what does harm": load("toothbrush", "car", "power_bank"),
        "without what suffers": load("shoe", "hammer"),
        "the best set and the tape stays": load("toothbrush", "hammer", "tape"),
    }
    flat = [row for row in rows if row["side_by_side"] <= max(BOX_FLOOR)]
    naive = max(flat, key=lambda row: row["price"])
    four, room = next((r, s) for r, s in zip(rows, spare, strict=True) if set(r["items"]) == EXPENSIVE)
    better = [room for row, room in zip(rows, spare, strict=True) if row["arrives"] > best["arrives"]]
    return {
        "best_is_expected": float(set(best["items"]) == {"toothbrush", "hammer", "power_bank"}),
        "best_over_glances": best["arrives"] / max(row["arrives"] for row in glances.values()) - 1,
        "dearest_of_each_pair_over_floor": load("shoe", "hammer", "power_bank")["side_by_side"] / across - 1,
        "best_spare_cm": 100 * (across - best["side_by_side"]),
        "best_over_next": best["arrives"] / fits[1]["arrives"] - 1,
        "best_over_naive": best["arrives"] / naive["arrives"] - 1,
        "naive_arrives": naive["arrives"],
        "naive_price_over_best": naive["price"] / best["price"] - 1,
        "four_too_wide_cm": -100 * room,
        "four_side_by_side_over_floor": four["side_by_side"] / across - 1,
        "better_sets_too_wide_cm": -100 * max(better),
    }


def pack_facts(scene: dict) -> dict:
    box, tape = scene["box"], scene["tape"]
    others = [item for name, item in scene.items() if name not in ("box", "tape")]
    middle = box.rotation @ np.array(BOX_FLOOR_AT) + np.array(box.pos[:2])
    reach = np.abs((tape.corners - middle) @ box.rotation).max(axis=0)
    ground = [box, *others]
    return packing() | {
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


def pour_facts(scene: dict) -> dict:
    solids, line, whole = layouts.SOLIDS, layouts.LINE, layouts.LIQUID_LEVEL
    rest = whole - line

    def off_mm(*names, water=rest) -> float:
        return 1000 * (layouts.level_with(water, [solids[name] for name in names]) - line)

    everything = list(scene.values())
    apart = [(a, b) for i, a in enumerate(everything) for b in everything[i + 1 :]]
    loose = [scene[name] for name in solids]
    return {
        "rest_short_by_mm": -off_mm(),
        "rest_short_by_share": -off_mm() / (1000 * line),
        "cube_off_mm": abs(off_mm("cube")),
        "small_short_by_mm": -off_mm("small_cube"),
        "post_short_by_mm": -off_mm("post"),
        "small_short_by_share": -off_mm("small_cube") / (1000 * line),
        "post_short_by_share": -off_mm("post") / (1000 * line),
        "post_ml_over_gap": np.prod(solids["post"]) / (layouts.MUG_AREA * (line - rest)),
        "even_split_short_by_mm": -off_mm(water=whole / 2),
        "line_seen": min(seen_inside(scene[mug], line) for mug in ("mug_a", "mug_b")),
        "rest_level_seen": min(seen_inside(scene[mug], rest) for mug in ("mug_a", "mug_b")),
        "solid_fits_mm": 1000 * min(2 * layouts.MUG_RADIUS - np.hypot(*size[:2]) for size in solids.values()),
        "clearance_cm": 100 * min(gap(a.corners, b.corners) for a, b in apart),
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
        ("table_extra_weight", ">=", 0.10, "the table needs clearly more weight lifted than the large stand"),
        ("table_extra_weight", "<=", 0.2501, "but not so much more that a glance settles it"),
        ("large_extra_weight_over_small", ">=", 0.10, "the small stand is the tempting one: least weight"),
        ("stand_gap_cm", ">=", 10.0, "crossing between the stands is a real move"),
        ("block_to_edge_deg", ">=", 11.99, "no block starts parallel to an edge of its stand"),
        ("table_block_to_others_deg", ">=", 11.99, "nor the table block to anything near it"),
        ("stand_to_table_edge_deg", ">=", 8.0, "no stand is parallel to the table"),
        ("ruler_to_table_deg", ">=", 2.99, "nor is the set square"),
        ("out_of_line_cm", ">=", 1.2, "the three blocks on the stands do not start in line"),
        ("block_inset_cm", ">=", 0.79, "every block starts fully on its stand"),
        ("clearance_on_table_cm", ">=", 2.49, "a gripper fits between the things on the table"),
    ],
}
CLAIMS["push_T_two_targets"] = [
    ("small_rim_mm", ">=", 1.99, "the small T fits its pad with a rim all round"),
    ("big_rim_mm", ">=", 1.99, "and so does the big one"),
    ("medium_too_large_mm", ">=", 7.9, "the medium T sticks out over the small pad both ways"),
    ("medium_over_small", "<=", 0.25, "but is close enough to the small T to be mistaken for it"),
    ("medium_under_big", ">=", 0.24, "and is clearly not the big one"),
    ("lure_share_of_push", "<=", 0.40, "the wrong block needs less than half the pushing"),
    ("way_over_straight", "<=", 1.121, "a way round the spare block exists and is hardly longer"),
    ("big_way_over_straight", "<=", 1.15, "the big T can go home without touching the others"),
    ("pad_covered", ">=", 0.10, "the big T really is in the way on the small pad"),
    ("pad_covered", "<=", 0.32, "and leaves enough of the pad visible to judge its size"),
    ("big_must_give_way_mm", ">=", 20, "no block gets onto the small pad without shoving it by more than 8 mm"),
    ("turn_needed_deg", ">=", 34.99, "every block has to be turned"),
    ("off_right_angle_deg", ">=", 9.99, "and never by a multiple of 90 degrees"),
    ("clearance_cm", ">=", 2.49, "a closed gripper fits between any two things"),
    ("x_reach_cm", "<=", 45.0, "everything lies in the range of push_T, left to right"),
    ("y_near_cm", ">=", -25.0, "and front"),
    ("y_far_cm", "<=", 7.0, "and back (the range of stack_bowls)"),
]
CLAIMS["pack_objects_into_box_knapsack"] = [
    ("best_is_expected", ">=", 1.0, "toothbrush, hammer and power bank are worth most on arrival"),
    ("best_spare_cm", ">=", 1.5, "and go in side by side with room for the gripper to work"),
    ("best_over_next", ">=", 0.05, "no other set comes close, even nested as tightly as the shapes allow"),
    ("best_over_glances", ">=", 0.10, "nor does leaving out what does harm, what suffers, or only what does not fit"),
    (
        "dearest_of_each_pair_over_floor",
        "<=",
        0.25,
        "the dearer one of each pair and the power bank look as if they fit",
    ),
    ("best_over_naive", ">=", 0.10, "the most expensive set that fits is worth clearly less on arrival"),
    ("best_over_naive", "<=", 0.25, "but not so much less that a glance settles it"),
    ("naive_arrives", "<=", 105.0, "which is where the plan score starts"),
    ("naive_price_over_best", ">=", 0.10, "and by price it looks better"),
    ("four_too_wide_cm", ">=", 0.5, "the four most valuable items do not fit, even nested"),
    ("four_side_by_side_over_floor", "<=", 0.26, "but not so much too wide that a glance settles it"),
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
    ("x_reach_cm", "<=", 45.0, "everything lies in the range of stack_bowls, left to right"),
    ("y_far_cm", "<=", 9.0, "and hardly further back"),
]
CLAIMS["pour_liquid_into_cup_to_level"] = [
    ("rest_short_by_mm", ">=", 12.0, "with one mug at the line, the rest leaves the other clearly short"),
    ("cube_off_mm", "<=", 1.0, "the 3.6 cm cube brings that rest to the line"),
    ("small_short_by_mm", ">=", 6.0, "the smaller cube does not, by more than any reading error"),
    ("post_short_by_mm", ">=", 6.0, "nor does the post"),
    ("small_short_by_share", "<=", 0.25, "but both come close enough to need working out"),
    ("post_short_by_share", "<=", 0.25, "(the post)"),
    ("post_ml_over_gap", ">=", 1.1, "the post has more than the missing volume, but half of it stays dry"),
    ("even_split_short_by_mm", ">=", 6.0, "water alone does not reach both lines however it is shared"),
    ("line_seen", ">=", 0.3, "the head camera sees a good part of the line inside each mug"),
    ("rest_level_seen", ">=", 0.15, "and the surface of the rest against the far wall"),
    ("solid_fits_mm", ">=", 5.0, "every solid drops into a mug at any heading"),
    ("clearance_cm", ">=", 2.49, "a gripper fits between any two things"),
    ("solids_apart_deg", ">=", 4.99, "no two solids are parallel"),
    ("solids_to_table_deg", ">=", 4.99, "nor is one parallel to the table"),
    ("x_reach_cm", "<=", 45.0, "everything lies within reach, left to right"),
    ("y_far_cm", "<=", 4.0, "and front to back"),
]
# name: (fact that is true or false in a scene, least and largest share of the scenes, what it means)
SHARES = {
    "align_blocks_tri_plane": [
        ("row_fits_small_stand", 0.4, 0.6, "neither 'always the large stand' nor 'always the least weight' is right"),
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
