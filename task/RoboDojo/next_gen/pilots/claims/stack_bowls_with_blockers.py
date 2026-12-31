"""What the design of bowls claims about its scenes."""

from __future__ import annotations

from itertools import combinations, pairwise, permutations
import math

import numpy as np

from task.RoboDojo.next_gen.pilots import sight
from task.RoboDojo.next_gen.pilots.claims import _stack_bowls_with_blockers_notch as notch
from task.RoboDojo.next_gen.pilots.layouts import Item, clear, stack_bowls_with_blockers as bowls
from task.RoboDojo.next_gen.pilots.layouts._stack_bowls_with_blockers_ways import FEET, cost_of_stack, shares
from task.RoboDojo.next_gen.pilots.layouts.stack_bowls_with_blockers import (
    BIG,
    BIG_BETWEEN,
    BOWL_MASS,
    MEDIUM_BETWEEN,
    SIDE_BY_SIDE,
    SMALL,
)

# What moving the big bowl costs ---------------------------------------------------------------------------------------

ALIKE = dict.fromkeys(BOWL_MASS, 1.0)
COSTS = {
    "grasps": (dict.fromkeys(BOWL_MASS, 0.0), 1.0, False),
    "way": (ALIKE, 0.0, True),
    "kg": (BOWL_MASS, 0.0, False),
}


# The scene ------------------------------------------------------------------------------------------------------------


def hidden_by(item: Item, others: list[Item], camera: str = "cam_head") -> float:
    """Share of the top of an item that dolls and bowls in front of it hide from a camera; each one counts as a full cylinder."""
    eye, points = np.array(sight.CAMERAS[camera][1]), sight._top(item)
    dark = np.zeros(len(points), bool)
    for other in others:
        way = points + np.linspace(0, 1, 60)[:, None, None] * (eye - points)
        inside = np.hypot(way[..., 0] - other.pos[0], way[..., 1] - other.pos[1]) < other.size[0] / 2
        dark |= (inside & (way[..., 2] < other.top) & (way[..., 2] > item.top + 1e-4)).any(axis=0)
    return float(dark.mean())


def between_rims(first: Item, second: Item) -> float:
    """Between two round things; ``clear`` takes them for polygons, which is up to 1.5 mm too much."""
    return math.dist(first.pos[:2], second.pos[:2]) - max(first.size[:2]) / 2 - max(second.size[:2]) / 2


def off_the_way(item: Item, small: Item, foot: np.ndarray) -> float:
    """Degrees between the way from the small bowl to its arm and the way to ``item``, seen from the small bowl."""
    a, b = foot - np.array(small.pos[:2]), np.array(item.pos[:2]) - np.array(small.pos[:2])
    return math.degrees(math.acos(float(a @ b / np.linalg.norm(a) / np.linalg.norm(b))))


def facts(scene: dict) -> dict:
    kind = bowls.kind_of(scene)
    mats, dolls = [scene[f"mat{i}"] for i in range(5)], [scene[name] for name in bowls.DOLLS]
    three = [scene[name] for name in bowls.BOWL_ASSET]
    heights = {doll.name: doll.size[2] for doll in dolls}
    now = {name: int(scene[name].on[3:]) for name in bowls.DOLLS if scene[name].on.startswith("mat")}
    loose = [name for name in bowls.DOLLS if name not in now]
    # Every way to put five dolls on five mats so that they stand in order, and how many of the row it moves.
    rows = [
        dict(zip(bowls.DOLLS, places, strict=True))
        for places in permutations(range(5))
        if len(set(np.sign(np.diff([heights[bowls.DOLLS[places.index(mat)]] for mat in range(5)])))) == 1
    ]
    wrong = sorted(sum(row[name] != mat for name, mat in now.items()) for row in rows)
    free = [mat for mat in range(5) if mat not in now.values()]
    seen = [
        heights[name] for name in sorted(now, key=now.get)
    ]  # the dolls on the mats, from one end of the row to the other
    # Two of them have fewer mats between them than there are dolls between them in height.
    cramped = any(
        sum(min(heights[a], heights[b]) < h < max(heights[a], heights[b]) for h in heights.values())
        > abs(now[a] - now[b]) - 1
        for a, b in combinations(now, 2)
    )
    filled = [now | dict(zip(loose, places, strict=True)) for places in permutations(free)]
    own, order, at = bowls.own_mats(scene), bowls.to_move(scene), {name: scene[name].on for name in bowls.DOLLS}
    held_up = 0
    for name in order:  # a doll whose mat is not free when its turn comes would have to be set aside first
        held_up += f"mat{own[name]}" in [on for other, on in at.items() if other != name]
        at[name] = f"mat{own[name]}"
    reach = {bowl.name: bowls.only_arm(bowl) for bowl in three}
    tall = sorted(heights.values(), reverse=True)
    beside = kind == SIDE_BY_SIDE
    stays = {cost: cost_of_stack(scene, *how) for cost, how in COSTS.items()}
    moved, on_another = shares(scene, BOWL_MASS)
    found = {
        "one_or_two_wrong": wrong[0],
        "seen_out_of_order": float(sorted(seen) != seen != sorted(seen, reverse=True) or cramped),
        "two_seen_out_of_order": float(cramped) if beside else 1.0,
        "fewest_agrees": float(wrong[0] == sum(name in now for name in bowls.to_shift(scene))),
        "filled_in_order": sum(row in rows for row in filled),
        "held_up": held_up,
        "bowls_for_the_left_arm": sum(side == "left" for side in reach.values()),
        "bowls_for_the_right_arm": sum(side == "right" for side in reach.values()),
        "medium_between": kind == MEDIUM_BETWEEN,
        "big_between": kind == BIG_BETWEEN,
        "side_by_side": beside,
        "big_left": reach[BIG] == "left",
        "big_right": reach[BIG] == "right",
        "height_step": min(a / b for a, b in pairwise(tall)) - 1,
        "height_step_mm": 1000 * min(a - b for a, b in pairwise(tall)),
        "largest_height_step": max(a / b for a, b in pairwise(tall)) - 1,
        "above_rim_cm": 100 * min(scene[doll].top - scene[bowl].size[2] for doll, bowl in bowls.IN_BOWLS.items()),
        "bowl_to_mat_cm": 100 * min(clear(a, b) for a in three for b in mats),
        "bowls_apart_cm": 100 if beside else 100 * min(clear(a, b) for a, b in combinations(three, 2)),
        "row_clearance_cm": 100 * min(clear(scene[a], scene[b]) for a, b in combinations(now, 2)),
        "mats_apart_cm": 100 * min(clear(a, b) for a, b in pairwise(mats)),
        "to_table_edge_cm": 100 * min(0.70 - abs(item.pos[0]) - item.size[0] / 2 for item in scene.values()),
        "behind_the_row_cm": 100
        * min(clear(item, Item("free", "", (0.44, 0.28, 0.0), (0.0, 0.26, 0.0))) for item in scene.values()),
        "doll_carry_cm": 100
        * max(bowls.one_arm(*bowls.way_of(scene, name)) for name in order if scene[name].on != "table"),
        "doll_beside_cm": 100 * bowls.one_arm(*bowls.way_of(scene, "doll_row2")) if beside else 0.0,
        "more_grasps_if_moved": stays["grasps"][1] - stays["grasps"][0],
        "more_way_if_moved": 100 * (stays["way"][1] / stays["way"][0] - 1),
        "more_weight_if_moved": 100 * (stays["kg"][1] / stays["kg"][0] - 1),
        "points_for_moving_it": 15 * (1 - moved),
        "points_for_another_base": 15 * (1 - on_another),
        "off_the_mirror_cm": 100 * bowls.mirrored(three),
        "small_bowl_from_arm_cm": 67.0,
        "big_from_small_mm": 5.0,
        "doll_from_small_mm": 2.5,
        "big_off_the_way": 35.0,
        "doll_off_the_way": 30.0,
        "hands_without_the_doll": 1000,
        "hands_past_the_doll": 0.0,
        "small_bowl_seen": 1.0,
    }
    if beside:
        small, big, doll = scene[SMALL], scene[BIG], scene["doll_row2"]
        side = bowls.only_arm(small)
        foot = FEET[int(side == "right")]
        free_hands, left = notch.ways_to_take(side, small, [big, scene["doll_in_big"]], doll)
        found |= {
            "small_bowl_from_arm_cm": 100 * math.dist(small.pos[:2], foot),
            "big_from_small_mm": 1000 * between_rims(big, small),
            "doll_from_small_mm": 1000 * between_rims(doll, small),
            "big_off_the_way": off_the_way(big, small, foot),
            "doll_off_the_way": off_the_way(doll, small, foot),
            "hands_without_the_doll": free_hands,
            "hands_past_the_doll": left,
            "small_bowl_seen": 1 - hidden_by(small, [doll, big, scene["doll_in_big"]]),
        }
    return found


CLAIMS = [
    ("one_or_two_wrong", ">=", 1, "the dolls on the mats are out of order: at least one of them has to move"),
    ("one_or_two_wrong", "<=", 2, "and at most two"),
    ("seen_out_of_order", ">=", 1, "one sees it: they neither rise nor fall, or too few mats lie between two of them"),
    ("two_seen_out_of_order", ">=", 1, "where only two stand on mats, there is always too little room between them"),
    ("filled_in_order", "<=", 0, "no way to put the loose dolls on the free mats gives a sorted row"),
    ("fewest_agrees", ">=", 1, "the row that is scored as best moves the fewest dolls"),
    ("held_up", "<=", 0, "no doll has to be set aside: in the order of moves each one finds its mat free"),
    ("bowls_for_the_left_arm", ">=", 1, "one bowl only the left arm reaches"),
    ("bowls_for_the_right_arm", ">=", 1, "and one only the right arm"),
    ("height_step", ">=", 0.12, "neighbours in height differ by more than any error of measurement"),
    ("height_step_mm", ">=", 8.0, "in millimetres"),
    ("largest_height_step", "<=", 0.25, "but have to be compared"),
    ("above_rim_cm", ">=", 0.1, "no doll is hidden behind the rim of its bowl"),
    ("bowl_to_mat_cm", ">=", 3.49, "fingers fit between bowls and mats"),
    ("bowls_apart_cm", ">=", 3.49, "and between the bowls, unless they stand side by side"),
    ("row_clearance_cm", ">=", 3.0, "and between the dolls of the row"),
    ("mats_apart_cm", ">=", 0.5, "the mats do not touch"),
    ("to_table_edge_cm", ">=", 3.5, "nothing stands at the edge of the table"),
    ("behind_the_row_cm", ">=", 5.0, "the table behind the row is empty"),
    ("doll_carry_cm", "<=", 62.0, "one arm gets every doll from its place to its mat, tilted by 30 degrees at most"),
    ("doll_beside_cm", "<=", 68.0, "and the doll beside the bowl, tilted by 45 to 50 degrees"),
    ("small_bowl_from_arm_cm", ">=", 66.4, "in the notch the small bowl stands at the end of the reach"),
    ("small_bowl_from_arm_cm", "<=", 67.6, "but within it"),
    ("big_from_small_mm", ">=", 3.9, "the big bowl next to it"),
    ("big_from_small_mm", "<=", 6.1, "almost touches it"),
    ("big_off_the_way", ">=", 33.9, "on one side of the way to the arm"),
    ("big_off_the_way", "<=", 39.1, "but close to it"),
    ("doll_from_small_mm", ">=", 1.9, "the doll does not touch the bowl"),
    ("doll_from_small_mm", "<=", 3.1, "and leaves no gap"),
    ("doll_off_the_way", ">=", 27.9, "on the other side of the way to the arm"),
    ("doll_off_the_way", "<=", 33.1, "it closes what is left"),
    ("hands_without_the_doll", ">=", 400, "without the doll hundreds of hands get hold of the small bowl"),
    ("hands_past_the_doll", "<=", 3, "with it at most three of those are left"),
    ("small_bowl_seen", ">=", 0.55, "the head camera sees most of the opening of the small bowl"),
    ("more_grasps_if_moved", ">=", 0.0, "moving the big bowl never takes fewer grasps"),
    ("more_way_if_moved", ">=", -0.001, "never a shorter way of the hands (percent)"),
    ("more_weight_if_moved", ">=", 5.0, "and always more weight moved over the way (percent)"),
    ("points_for_moving_it", ">=", 2, "so moving it to where both arms reach it never gets more than 98"),
    ("points_for_moving_it", "<=", 7, "and always 93 or more, if nothing else is lost"),
    ("points_for_another_base", ">=", 2, "a stack with the big bowl on another one never gets more than 98 either"),
    ("points_for_another_base", "<=", 7, "nor less than 93"),
    ("off_the_mirror_cm", ">=", 3, "the bowls on the two sides are no mirror images"),
]
SHARES = [
    ("medium_between", 0.25, 0.35, "kinds of scenes: the medium bowl between the arms"),
    ("big_between", 0.25, 0.35, "the big bowl between the arms"),
    ("side_by_side", 0.35, 0.45, "big and small bowl side by side, the tallest doll in the notch"),
    ("big_left", 0.28, 0.42, "the big bowl stands on the left"),
    ("big_right", 0.28, 0.42, "or on the right"),
]
