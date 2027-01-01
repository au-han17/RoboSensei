"""What the design of align claims about its scenes."""

from __future__ import annotations

from itertools import combinations
import math

import numpy as np

from kata.geometry import ellipse_distance
from task.RoboDojo.next_gen.pilots import sight
from task.RoboDojo.next_gen.pilots.layouts import clear, out_of_line, turn
from task.RoboDojo.next_gen.pilots.layouts.align_blocks_tri_plane import (
    BASES,
    HAND_SPARE,
    LIMIT,
    NAMES,
    against,
    best_surface,
    costs,
    heavy,
    lifting,
    plate,
    seen_past,
    takeable,
    weight_to_move,
    weights,
)

STANDS = ("large_stand", "small_stand")
LIFTED = ("way with its lifts", "way with lifts of all four")
ROUND = {0.04: 0.0047, 0.03: 0.0035}  # radius of the rounded edges of the blocks, measured on their meshes


def least_length(edges: list[float], depth: float) -> float:
    """No table with a raised edge that is shorter inside it (m) lets a row of these blocks stand flat, in any order, place or
    direction, however much its blocks are shifted within the limit.

    A row is as long as its blocks together or longer, along any line, so the two faces at its ends are that far apart. Both
    corners of such a face have to lie inside the edge, with the radius of the rounded block to spare; there is most room for
    that along the long axis, with the face centred on it and a small block at the end. What lies the radius inside an
    ellipse lies in the ellipse with half axes shorter by the radius, too.
    """
    small = min(edges)
    r = ROUND[small]
    return 2 * (r + (sum(edges) / 2 - r) / math.sqrt(1 - ((small / 2 - r) / (depth / 2 - r)) ** 2))


def reach(edge: float, length: float, depth: float) -> float:
    """How far from the middle (m) the outer face of the last block of a row can lie, this block standing flat inside such an edge."""
    r = ROUND[edge]
    return r + (length / 2 - r) * math.sqrt(1 - ((edge / 2 - r) / (depth / 2 - r)) ** 2)


def room(edges: list[float], length: float, depth: float) -> float:
    """Room (m) that is left in a straight row of these blocks along the long axis, in their worst order: with the two biggest
    at its ends."""
    first, second = sorted(edges, reverse=True)[:2]
    return reach(first, length, depth) + reach(second, length, depth) - sum(edges)


def bow(length: float, depth: float, row: float) -> float:
    """How far the flattest stretch of an elliptic edge bends away from a straight line over the length of a row."""
    return depth / 2 * (1 - math.sqrt(1 - (row / length) ** 2))


def facts(scene: dict) -> dict:
    blocks, tables, ruler = [scene[name] for name in NAMES], [scene[name] for name in STANDS], scene["ruler"]
    large, small = tables
    edges = [block.size[0] for block in blocks]
    mine, bare = costs(scene, "large_stand"), costs(scene, "table")
    here = [block for block in blocks if block.on == "small_stand"]
    three = max((sorted(three, reverse=True) for three in combinations(edges, 3)), key=sum)
    long, deep, _ = plate(small)
    weight = weight_to_move(scene)

    def to_edge(stand) -> float:
        half = np.array(plate(stand)[:2]) / 2
        there = [
            (block.corners - np.array(stand.pos[:2])) @ stand.rotation for block in blocks if block.on == stand.name
        ]
        return 1000 * min((-float(ellipse_distance(corners, half).max()) for corners in there), default=math.inf)

    def apart(on: str) -> float:
        there = [block for block in blocks if block.on == on]
        return 100 * min((clear(a, b) for a, b in combinations(there, 2)), default=math.inf)

    return {
        "large_is_best": best_surface(scene) == "large_stand" and not against(scene),
        "small_is_short_mm": 1000 * (least_length(edges, deep) - long),
        "three_fit_with_mm": 1000 * room(three, long, deep),
        "flat_is_longer_mm": 1000 * (long - sum(edges)),
        "looks_longer_mm": 1000 * (small.size[0] - sum(edges)),
        "large_to_spare_cm": 100 * room(edges, *plate(large)[:2]),
        "edge_bends_mm": 1000 * bow(*plate(large)[:2], sum(edges)),
        "more_weight": bare["weight"] - mine["weight"],
        "row_on_the_bare_table": 65 + 15 * weight["large_stand"] / weight["table"],
        "more_blocks": bare["blocks"] - mine["blocks"],
        "longer_ways_cm": 100 * (bare["way"] - mine["way"]),
        "more_work": bare["weight x way"] / mine["weight x way"] - 1,
        "longer_ways_with_lifts_cm": 100 * min(bare[way] - mine[way] for way in LIFTED),
        "more_work_with_lifts": min(bare["weight x " + way] / mine["weight x " + way] for way in LIFTED) - 1,
        "less_lifting": lifting(scene, "large_stand") <= lifting(scene, "table"),
        "longer_ways_with_ruler_cm": 100 * (bare["way with the ruler"] - mine["way with the ruler"]),
        "more_work_with_ruler": bare["weight x way with the ruler"] / mine["weight x way with the ruler"] - 1,
        "by_hand_more_grasps": bare["by hand: grasps"] - mine["by hand: grasps"],
        "by_hand_more_lifted": bare["by hand: weight picked up"] - mine["by hand: weight picked up"],
        "by_hand_longer_ways_cm": 100 * (bare["by hand: way"] - mine["by hand: way"]),
        "by_hand_more_work": bare["by hand: weight x way"] / mine["by hand: weight x way"] - 1,
        "small_needs_no_more": sum(block.mass for block in here)
        >= sum(b.mass for b in blocks if b.on == "large_stand"),
        "small_holds_two": len(here) == 2,
        "large_holds_most": sum(block.on == "large_stand" for block in blocks) == max(len(here), 2),
        "two_big": len(heavy(scene)) == 2,
        "weight_ratio": weights(scene).max(),
        "tables_apart_cm": 100 * clear(*tables),
        "tables_off_parallel_deg": turn(large.yaw, small.yaw),
        "ruler_to_tables_cm": 100 * min(clear(ruler, table) for table in tables),
        "ruler_from_depth_deg": abs((ruler.yaw - 90 + 90) % 180 - 90),
        "block_to_block_deg": min(turn(a.yaw, b.yaw) for a, b in combinations(blocks, 2) if a.on == b.on)
        if max(sum(b.on == s for b in blocks) for s in (*STANDS, "table")) > 1
        else math.inf,
        "out_of_line_cm": 100 * min(out_of_line(*three) for three in combinations(blocks, 3)),
        "to_raised_edge_mm": to_edge(small),
        "to_large_edge_mm": to_edge(large),
        "apart_on_small_cm": apart("small_stand"),
        "apart_on_large_cm": apart("large_stand"),
        "loose_block_free_cm": 100
        * min((clear(b, other) for b in blocks if b.on == "table" for other in (*tables, ruler)), default=math.inf),
        "nearer_arm_cm": 100 * max(np.linalg.norm(np.array(block.pos[:2]) - BASES, axis=1).min() for block in blocks),
        "farther_arm_cm": 100 * max(np.linalg.norm(np.array(table.pos[:2]) - BASES, axis=1).max() for table in tables),
        "seen_past_tables": min(seen_past(scene, name) for name in NAMES),
        "head_sees": min(sight.shown(scene[name])["cam_head"] for name in NAMES),
        "all_takeable": all(takeable(scene, name) for name in NAMES),
        "farthest_back_cm": 100 * max(item.parts[0][:, 1].max() for item in scene.values()),
    }


CLAIMS = [
    ("small_is_short_mm", ">=", 2 * 1000 * LIMIT, "no row stands flat on the small table: it is short by two limits"),
    ("flat_is_longer_mm", ">=", 0.99, "though its flat part is longer than the row"),
    ("looks_longer_mm", ">=", 9.99, "and the whole tray 1 cm longer"),
    ("three_fit_with_mm", ">=", 8.0, "three of the four stand flat on it in a row, in any order"),
    ("large_to_spare_cm", ">=", 11.0, "the large table holds the row with room"),
    ("edge_bends_mm", ">=", 12.0, "its edge is no ruler: along it a row is bent by three times what passes"),
    ("large_is_best", ">=", 1, "the large table is better than the bare one by every cost below"),
    ("more_weight", ">=", 0.99, "the bare table needs at least one small block more moved"),
    ("row_on_the_bare_table", ">=", 70.0, "so a faultless row there gets 70 points at least"),
    ("row_on_the_bare_table", "<=", 77.0, "and 77 at most"),
    ("more_blocks", ">=", 0, "and no fewer blocks"),
    ("longer_ways_cm", ">=", 1.99, "its ways are longer"),
    ("more_work", ">=", 0.049, "and weight times way is more"),
    ("longer_ways_with_lifts_cm", ">=", 1.99, "also in three dimensions, with the lifts"),
    ("more_work_with_lifts", ">=", 0.049, "times weight or not"),
    ("longer_ways_with_ruler_cm", ">=", 1.99, "also with the way of the ruler"),
    ("more_work_with_ruler", ">=", 0.049, "times weight or not"),
    ("by_hand_more_grasps", ">=", 0, "set down by hand, it takes no fewer grasps, straightening included"),
    ("by_hand_more_lifted", ">=", 0, "nor less weight lifted"),
    ("by_hand_longer_ways_cm", ">=", 1.99, "but longer ways"),
    ("by_hand_more_work", ">=", 0.049, "and more weight times way"),
    ("weight_ratio", "<=", 2.501, "a big block weighs 2.5 times as much as a small one"),
    ("tables_apart_cm", ">=", 9.99, "crossing between the tables is a real move"),
    ("tables_off_parallel_deg", ">=", 7.99, "and they are not parallel"),
    ("ruler_to_tables_cm", ">=", 8.99, "a hand has room on either side of the ruler"),
    ("ruler_from_depth_deg", "<=", 8.01, "which lies along the depth of the table"),
    ("ruler_from_depth_deg", ">=", 2.99, "but not parallel to its edge"),
    ("block_to_block_deg", ">=", 11.99, "no two blocks on one surface are parallel"),
    ("out_of_line_cm", ">=", 1.19, "nor do any three stand in line"),
    ("to_raised_edge_mm", ">=", 3.99, "every block on the small table stands flat"),
    ("to_large_edge_mm", ">=", 1000 * (HAND_SPARE + 0.00499), "and on the large one well inside its edge"),
    ("apart_on_small_cm", ">=", 1.29, "fingers fit between two blocks on the small table"),
    ("apart_on_large_cm", ">=", 1.99, "and on the large one"),
    ("loose_block_free_cm", ">=", 2.99, "and round those on the bare table"),
    ("all_takeable", ">=", 1, "a hand can take every block without touching anything else"),
    ("nearer_arm_cm", "<=", 58.0, "every block is within reach of the nearer arm"),
    ("farther_arm_cm", "<=", 64.0, "and both tables of the farther one"),
    ("seen_past_tables", ">=", 0.99, "the head camera sees the top of every block past the tables and the others"),
    ("farthest_back_cm", "<=", 30.0, "the back of the table is free"),
]
SHARES = [
    ("two_big", 0.45, 0.55, "two big blocks in half of the scenes, one in the other half"),
    (
        "small_needs_no_more",
        0.35,
        0.45,
        "were it long enough, the small table would need no more weight than the large one",
    ),
    ("small_holds_two", 0.35, 0.45, "in as many it holds two blocks already"),
    ("less_lifting", 0.25, 0.35, "by lifting work alone the large table is better in these only: that is no criterion"),
]
