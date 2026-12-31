"""What the design of bowls claims about its scenes."""

from __future__ import annotations

from itertools import combinations, pairwise, permutations
import math

import numpy as np

from task.RoboDojo.next_gen.pilots import layouts
from task.RoboDojo.next_gen.pilots.layouts import clear


def facts(scene: dict) -> dict:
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


CLAIMS = [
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
]
SHARES = [
    ("a_doll_has_to_shift", 0.7, 0.9, "mostly a doll of the row has to make way, but not always"),
    ("filling_in_order_is_right", 0.1, 0.3, "putting the two dolls on the free mats is mostly wrong"),
    ("nearest_free_mats_are_right", 0.0, 0.2, "and on the nearest ones nearly always"),
    ("big_in_the_middle", 0.25, 0.42, "each bowl is the one that both arms reach: the big one"),
    ("medium_in_the_middle", 0.25, 0.42, "the medium one"),
    ("small_in_the_middle", 0.25, 0.42, "the small one"),
]
