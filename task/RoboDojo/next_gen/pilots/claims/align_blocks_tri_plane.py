"""What the design of align claims about its scenes."""

from __future__ import annotations

from collections import Counter
from itertools import combinations
import math

import numpy as np

from task.RoboDojo.next_gen.pilots import layouts
from task.RoboDojo.next_gen.pilots.layouts import clear, inset, turn

STANDS = ("large_stand", "small_stand")


def room_for_a_row(stand: layouts.Item, width: float = layouts.BIG["size"][0]) -> float:
    """Length of the longest straight row, as wide as a big block, that lies fully on a stand."""
    a, b = np.array(stand.size[:2]) / 2
    return 2 * a * math.sqrt(1 - (width / 2 / b) ** 2)


def bow(stand: layouts.Item, length: float = layouts.ROW) -> float:
    """How far the flattest stretch of a stand's edge bends away from a straight line over the length of a row."""
    a, b = np.array(stand.size[:2]) / 2
    return b * (1 - math.sqrt(1 - (length / 2 / a) ** 2))


def facts(scene: dict) -> dict:
    blocks = [scene[name] for name in layouts.BLOCK]
    stands, ruler = [scene[name] for name in STANDS], scene["ruler"]
    best = layouts.best_surface(scene)
    others = [name for name in ("table", *STANDS) if name != best]
    weight, count = layouts.weight_to_move(scene), layouts.blocks_to_move(scene)
    ways = {name: layouts.ways_to(scene, name) for name in weight}
    trip = {name: layouts.ways_to(scene, name, ruler=True) for name in weight}
    hand = {name: layouts.by_hand(scene, name, layouts.HAND_SPARE if name == best else 0.0) for name in weight}
    raised = [block for block in blocks if block.on != "table"]
    loose = [block for block in blocks if block.on == "table"]
    there = Counter(block.on for block in blocks)
    return {
        "row_to_spare_cm": 100 * min(room_for_a_row(stand) - layouts.ROW for stand in stands),
        "edge_bends_mm": 1000 * min(bow(stand) for stand in stands),
        "more_weight_kg": min(weight[name] for name in others) - weight[best],
        "more_blocks": min(count[name] for name in others) - count[best],
        "longer_ways_cm": 100 * (min(ways[name][0] for name in others) - ways[best][0]),
        "more_work": min(ways[name][1] for name in others) / ways[best][1] - 1,
        "longer_ways_with_ruler_cm": 100 * (min(trip[name][0] for name in others) - trip[best][0]),
        "more_work_with_ruler": min(trip[name][1] for name in others) / trip[best][1] - 1,
        "by_hand_grasps": hand[best][0],
        "by_hand_more_grasps": min(hand[name][0] for name in others) - hand[best][0],
        "by_hand_more_lifted_kg": min(hand[name][1] for name in others) - hand[best][1],
        "by_hand_table_lifts_more_kg": hand["table"][1] - hand[best][1],
        "by_hand_longer_ways_cm": 100 * (min(hand[name][2] for name in others) - hand[best][2]),
        "by_hand_more_work": min(hand[name][3] for name in others) / hand[best][3] - 1,
        "large_is_best": best == "large_stand",
        "small_is_best": best == "small_stand",
        "table_is_best": best == "table",
        "where_two_blocks_are": there[best] == 2,
        "both_stands_hold_two": all(there[name] == 2 for name in STANDS),
        "stand_gap_cm": 100 * clear(*stands),
        "stand_heights_apart_cm": 100 * abs(stands[0].size[2] - stands[1].size[2]),
        "ruler_from_depth_deg": abs((ruler.yaw - 90 + 90) % 180 - 90),
        "ruler_to_stands_cm": 100 * min(clear(ruler, stand) for stand in stands),
        "ruler_beside_the_best": min(stands, key=lambda stand: math.dist(stand.pos, ruler.pos)).name == best,
        "far_arm_to_stand_cm": 100
        * max(math.dist(stand.pos[:2], (-math.copysign(0.30, stand.pos[0]), -0.45)) for stand in stands),
        "block_to_block_deg": min(turn(a.yaw, b.yaw) for a, b in combinations(raised, 2) if a.on == b.on),
        "off_the_stands_axis_deg": min(
            layouts.across_stand(a, b, scene[a.on]) for a, b in combinations(raised, 2) if a.on == b.on
        ),
        "block_inset_cm": 100 * min(inset(block, scene[block.on]) for block in raised),
        "out_of_line_cm": 100 * min(layouts.out_of_line(*three) for three in combinations(blocks, 3)),
        "clearance_on_table_cm": 100
        * min((clear(b, other) for b in loose for other in (*stands, ruler)), default=math.inf),
        "x_reach_cm": 100 * max(abs(item.pos[0]) for item in (*blocks, ruler)),
    }


CLAIMS = [
    (
        "row_to_spare_cm",
        ">=",
        2.0,
        "a straight row of the four blocks fits on either stand, in the right direction",
    ),
    ("edge_bends_mm", ">=", 14.0, "no edge is a ruler: along it a row is bent by more than twice what passes"),
    ("more_blocks", ">=", 0, "no surface needs fewer blocks moved than the best one"),
    ("more_weight_kg", ">=", 0.149, "less weight"),
    ("longer_ways_cm", ">=", 1.99, "shorter ways"),
    ("more_work", ">=", 0.049, "and less weight times distance, so every reading of 'efficiency' agrees"),
    ("longer_ways_with_ruler_cm", ">=", 1.99, "also with the way of the ruler counted"),
    ("more_work_with_ruler", ">=", 0.049, "in metres and in weight times distance"),
    ("by_hand_grasps", "<=", 3, "set down by hand, a row on the best stand takes three grasps: one block can stay"),
    ("by_hand_more_grasps", ">=", 0, "no other surface needs fewer, straightening included"),
    ("by_hand_more_lifted_kg", ">=", 0, "nor less weight lifted"),
    ("by_hand_table_lifts_more_kg", ">=", 0.149, "the table needs one small block more lifted at least"),
    ("by_hand_longer_ways_cm", ">=", 1.99, "and every other surface takes longer ways"),
    ("by_hand_more_work", ">=", 0.049, "and more weight times distance"),
    ("table_is_best", "<=", 0, "and it is never the table, which has the most room"),
    ("stand_gap_cm", ">=", 9.99, "crossing between the stands is a real move"),
    ("stand_heights_apart_cm", ">=", 2.7, "and no row can run over both"),
    ("ruler_from_depth_deg", "<=", 8.01, "the ruler lies along the depth of the table"),
    ("ruler_from_depth_deg", ">=", 2.99, "but not parallel to its edge"),
    ("ruler_to_stands_cm", ">=", 8.99, "with room for a hand on either side"),
    ("far_arm_to_stand_cm", "<=", 63.5, "the arm of the other side reaches either stand as well"),
    ("block_to_block_deg", ">=", 11.99, "two blocks on one stand are not parallel"),
    ("off_the_stands_axis_deg", ">=", 9.99, "nor lined up with the stand"),
    ("out_of_line_cm", ">=", 1.19, "nor do any three blocks stand in line"),
    ("block_inset_cm", ">=", 0.99, "every block starts fully on its stand"),
    ("clearance_on_table_cm", ">=", 2.99, "fingers fit round the block on the table"),
    ("x_reach_cm", "<=", 45.0, "everything lies in the range of align_blocks, left to right"),
]
SHARES = [
    ("large_is_best", 0.4, 0.6, "the large stand is right in half of the scenes"),
    ("small_is_best", 0.4, 0.6, "and the small one in the other half"),
    ("where_two_blocks_are", 1.0, 1.0, "it is always a stand that holds two blocks already"),
    ("both_stands_hold_two", 0.4, 0.6, "but in half of the scenes both do, and only the weight tells"),
    (
        "ruler_beside_the_best",
        0.65,
        0.85,
        "the ruler lies beside the best stand in three of four scenes, not always",
    ),
]
