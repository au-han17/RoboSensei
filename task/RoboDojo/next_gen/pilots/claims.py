"""Check what each pilot's design claims about its scene, over many seeds and without the evaluator.

    python -m task.RoboDojo.next_gen.pilots.claims align_blocks_tri_plane --seeds 2000

``facts`` returns the numbers a claim rests on for one seed. ``CLAIMS`` lists the claims. The report gives the
worst value over all seeds, and the command fails if any seed breaks a claim.
"""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import combinations, pairwise, permutations
import json
import math
import os
from pathlib import Path
import sys

import numpy as np

from kata.spec import load_spec
from task.RoboDojo.next_gen.pilots import layouts, packing, sight
from task.RoboDojo.next_gen.pilots.layouts import clear, heading, inset, sample, turn
from task.RoboDojo.next_gen.pilots.strategies import pour_liquid_into_cup_to_level as water_pilot

SPECS = Path(__file__).with_name("specs")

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


# push_T_two_targets ---------------------------------------------------------------------------------------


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


# pack_objects_into_box_knapsack ---------------------------------------------------------------------------


@lru_cache(1)
def load_facts() -> dict:
    """What holds in every scene, because the things and the box are always the same."""
    loads, (across, best) = layouts.loads(), (layouts.BOX_FLOOR[1], layouts.BEST_LOAD)
    searched = {(tuple(entry["load"]), entry["worth_over"]): entry for entry in packing.searched()}

    def lacks_mm(names, over: float) -> float:
        """How much wider the box would have to be, or how much wider at least if none was wide enough, for the things to be
        worth more than ``over`` in it."""
        entry = searched[names, over]
        return round(1000 * ((entry["narrowest"] or entry["searched_from"]) - across), 1)

    valuables = [layouts.good(name) for name in layouts.GOODS if layouts.VALUES[name]]
    price = {item.name: layouts.VALUES[item.name] for item in valuables}
    # What comes to mind when the price counts: the dearest first, or the dearest for the room, the weight or the length it takes.
    by_price = [
        lambda item: price[item.name],
        lambda item: price[item.name] / item.size[1],
        lambda item: price[item.name] / (item.size[0] * item.size[1]),
        lambda item: price[item.name] / item.size[0],
        lambda item: price[item.name] / item.mass,
    ]
    ranked = [sorted(valuables, key=measure, reverse=True) for measure in by_price]
    side_by_side = packing.row(best)

    def apart_mm(row) -> float:
        """How near shoe and toothbrush come to each other when things lie side by side in this order."""
        spots = packing.row(row)
        return 1000 * packing.apart(*((n, *spots[n][:2], math.radians(spots[n][2])) for n in ("shoe", "toothbrush")))

    outer = [
        layouts.BOX_FLOOR[1] / 2 + y + packing.slabs(name, turned)[:, 3].max()
        for name, (_, y, turned) in side_by_side.items()
    ]
    return {
        "best_worth": loads[0][0],
        "worth_more_than_next": loads[0][0] - max(worth for worth, _ in loads if worth < loads[0][0]),
        "right_orders": sum(layouts.arrives(row) == loads[0][0] for row in permutations(best)),
        "best_to_spare_cm": 100 * (across - max(outer)),
        "dearest_do_not_fit_mm": lacks_mm(layouts.TOO_MUCH[0], 0.0),
        "nor_on_other_sides_mm": min(lacks_mm(names, 0.0) for names in layouts.TURNED_OVER),
        "more_does_not_fit_mm": min(lacks_mm(names, layouts.BEST_WORTH) for names in layouts.TOO_MUCH),
        "nor_turned_over_mm": min(lacks_mm(names, layouts.BEST_WORTH) for names in layouts.TURNED_OVER),
        "next_lacks_mm": abs(min(lacks_mm(names, over) for names, over in searched if names == layouts.JUST_SO)),
        "others_fit_mm": min(
            1000 * (across - entry["narrowest"])
            for (names, _), entry in searched.items()
            if names not in (*layouts.TOO_MUCH, *layouts.TURNED_OVER, layouts.JUST_SO)
        ),
        "sums_of_four_too_wide_cm": 100
        * (min(sum(layouts.good(name).size[1] for name in names) for names in combinations(layouts.GOODS, 4)) - across),
        "packed_by_price": any({item.name for item in order[:4]} == {*best} for order in ranked),
        "right_apart_mm": min(
            apart_mm(row) for row in permutations(best) if layouts.arrives(row) == loads[0][0] and packing.row(row)
        ),
        "outlines_as_told": {
            name: parts
            for signal in ("shoe_to_toothbrush", "hammer_to_car")
            for name, parts in load_spec(SPECS / "pack_objects_into_box_knapsack.yml")
            .signals[signal]["apart"][2]
            .items()
        }
        == layouts.OUTLINES,
        "deeper_than_the_shoe_mm": 1000 * (layouts.BOX_RIM - layouts.BOX_BASE - layouts.good("shoe").size[2]),
        "longest_to_spare_cm": 100 * (layouts.BOX_FLOOR[0] - max(item.size[0] for item in valuables)),
        "longest_over_shortest": max(i.size[0] for i in valuables) / min(i.size[0] for i in valuables),
    }


def pack_facts(scene: dict) -> dict:
    box, goods = scene["box"], [scene[name] for name in layouts.GOODS]
    valuables = [item for item in goods if layouts.VALUES[item.name]]
    return load_facts() | {
        "sorted_by_side": len({scene[name].pos[0] < box.pos[0] for name in layouts.BEST_LOAD}) == 1,
        "a_wrong_one_is_nearer": any(
            layouts.nearer(box, scene[left], scene[taken]) for left in ("car", "tape") for taken in layouts.BEST_LOAD
        ),
        "car_is_farthest": max(valuables, key=lambda item: math.dist(item.pos, box.pos)).name == "car",
        "apart_deg": min(turn(a.yaw, b.yaw) for a, b in combinations([box, *goods], 2)),
        "to_table_deg": min(turn(item.yaw) for item in [box, *goods]),
        "clearance_cm": 100 * min(clear(a, b) for a, b in combinations([box, *goods], 2)),
        "steel_seen": max(sight.shown(scene["hammer"], beyond=0.25).values()),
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


def lead(scene: dict, shift: float = 0.0, looks: bool = False) -> float:
    """How much further off (m) than the best amount of stone every other one ends for someone who puts both lines together
    that much lower, or who goes by how high the water looks beside stones that were put into it. How they are shared
    between the mugs matters then: the best ones as it looks worst, the others as it looks best."""
    gap, best = layouts.short_by(scene), layouts.best_blocks(scene)

    def off(name: str) -> list[float]:
        sizes = [scene[block].size for block in layouts.BLOCK_SETS[name]]
        above = sum(map(layouts.raises_by, sizes)) - gap + shift
        heights = [size[2] for size in sizes] if looks else []
        here = [sum(some) for count in range(len(heights) + 1) for some in combinations(heights, count)]
        piles = [(pile, sum(heights) - pile) for pile in here]  # in one mug and in the other; a higher one sticks out
        return [
            abs(above - sum(map(layouts.looks_lower, both))) for both in piles if max(both) < layouts.line_of(scene)
        ]

    alike = ("one_big", "two_small")  # the same amount
    others = [name for name in layouts.BLOCK_SETS if name != best and not (best in alike and name in alike)]
    return min(min(off(name)) for name in others) - max(off(best))


def line_with(short: float, layers: int) -> float:
    """Height of the line in a kind of scene (m)."""
    small = layouts.raises_by((layouts.BLOCK_SIDE, layouts.BLOCK_SIDE, layouts.BLOCK_HEIGHT["small"]))
    return (layouts.WATER_PER_LAYER * layers + short * small) / 2


def pour_facts(scene: dict) -> dict:
    line, water = layouts.line_of(scene), layouts.water_of(scene)
    off, best = layouts.misses(scene), layouts.best_blocks(scene)
    small, big = (scene[name].size for name in ("block_small_1", "block_big"))
    everything = list(scene.values())
    loose = [scene[name] for name in layouts.BLOCKS]
    # Two small blocks do what the big one does, so what counts as "next" is the next amount, not the next name.
    other = [miss for miss in off.values() if miss > off[best] + 1e-4]
    passes = off[best] + layouts.CLOSE_ENOUGH
    # What stands in the two mugs if the first is filled to the line and the rest goes into the second.
    rest = min(water - line, line)
    under = {name: line - sum(scene[block].size[2] for block in blocks) for name, blocks in layouts.BLOCK_SETS.items()}
    return {
        "line_mm": 1000 * line,
        "kinds_with_this_line": len(
            {short for _, short, layers in layouts.SHORT_BY if abs(line_with(short, layers) - line) < 0.0005}
        ),
        "best_misses_by_mm": 1000 * off[best],
        "next_misses_by_mm": 1000 * min(other),
        "next_misses_more_by_small_blocks": (min(other) - off[best]) / layouts.raises_by(small),
        "first_mug_may_be_off_mm": 500 * layouts.CLOSE_ENOUGH,
        "wins_from_an_edge_by_mm": 1000 * min(lead(scene, both) for both in (-layouts.LINE_WIDTH, layouts.LINE_WIDTH)),
        "looks_best_by_mm": 1000 * lead(scene, looks=True),
        "looks_clearly_best": lead(scene, looks=True) >= 0.004,
        "next_does_not_pass_by_mm": 1000 * (min(other) - passes),
        "water_ml": 1e6 * water * layouts.MUG_AREA,
        "water_short_ml": 1e6 * layouts.short_by(scene) * layouts.MUG_AREA,
        "small_raises_mm": 1000 * layouts.raises_by(small),
        "big_is_two_small": abs(layouts.volume(big) / layouts.volume(small) - 2),
        "goes_in_by_mm": 1000 * (2 * layouts.MUG_RADIUS - math.hypot(*big[:2])),
        "not_beside_each_other_mm": 1000 * (math.hypot(small[0], 2 * small[0]) - 2 * layouts.MUG_RADIUS),
        "two_lie_under_the_line_mm": 1000 * under["small_and_big"],
        "all_three_stick_out": under["all_three"] - 3 * layouts.UNDER_BLOCK < 0,
        "a_pile_of_all_does": water_pilot.piled_up(scene) <= passes,
        "halves_do": water_pilot.best_for_halves(scene)[0] <= passes,
        "up_to_the_line_does": off[water_pilot.too_much(scene)] <= passes,
        "never_over_does": off[water_pilot.never_over(scene)] <= passes,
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
    ],
    "push_T_two_targets": [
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
    ],
    "pack_objects_into_box_knapsack": [
        ("best_worth", ">=", 243, "shoe, toothbrush, hammer and power bank are worth 243 on arrival, on average"),
        ("worth_more_than_next", ">=", 7.75, "no other load that fits is worth more than 235.25"),
        ("right_orders", "<=", 4, "and those four only in 4 of their 24 orders, 2 and their mirror images"),
        ("best_to_spare_cm", ">=", 2.0, "side by side they leave room for the fingers"),
        ("right_apart_mm", ">=", 50.0, "and shoe and toothbrush are far apart in them, where 3.5 cm would do"),
        ("outlines_as_told", ">=", 1, "the scoring knows the same outlines as the search for what fits"),
        ("dearest_do_not_fit_mm", ">=", 5.0, "the four dearest do not lie flat in the box, anywhere and at any angle"),
        ("nor_on_other_sides_mm", ">=", 2.0, "nor with the shoe on either side or the toy car on its roof"),
        (
            "more_does_not_fit_mm",
            ">=",
            5.0,
            "what would be worth more than the best load does not either: the four dearest, or all but the power bank",
        ),
        ("nor_turned_over_mm", ">=", 3.0, "nor that with the shoe on either side or the toy car on its roof"),
        (
            "next_lacks_mm",
            "<=",
            2.0,
            "the second best load takes as much room as there is, give or take: it counts as one that fits, and is worth less",
        ),
        ("others_fit_mm", ">=", 5.0, "the other loads that the design speaks of do fit"),
        ("sums_of_four_too_wide_cm", ">=", 1.0, "who adds up widths finds no four things that fit: they interlock"),
        (
            "packed_by_price",
            "<=",
            0,
            "nor does the price tell, alone or for the room, length or weight that a thing takes",
        ),
        ("longest_to_spare_cm", ">=", 0.7, "each thing fits lengthways"),
        ("longest_over_shortest", ">=", 1.5, "and they differ in length, up to 1.6 times"),
        ("deeper_than_the_shoe_mm", ">=", 3.0, "the box is as deep as the shoe is high"),
        ("sorted_by_side", "<=", 0, "what has to go in lies on both sides of the box"),
        (
            "a_wrong_one_is_nearer",
            ">=",
            1,
            "toy car or tape lies nearer to the box than something that goes in, by 2 cm at the edges and 3 cm at the middles",
        ),
        ("apart_deg", ">=", 4.99, "nothing is parallel to anything else"),
        ("to_table_deg", ">=", 4.99, "nor to the table"),
        ("clearance_cm", ">=", 2.49, "fingers fit between any two things"),
        ("steel_seen", ">=", 0.7, "a camera shows the head of the hammer, so it can be seen that it is steel"),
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
        ("best_misses_by_mm", ">=", 1.28, "nothing brings the water to both lines exactly"),
        ("best_misses_by_mm", "<=", 1.36, "the best that is possible misses by a sixth of a small block"),
        ("next_misses_by_mm", ">=", 6.5, "and the next best by five sixths of one, or more"),
        ("next_misses_more_by_small_blocks", "<=", 1.01, "at most one small block more, so it has to be worked out"),
        ("first_mug_may_be_off_mm", ">=", 2.5, "the first mug may be this far off, even on the wrong side of the line"),
        ("next_does_not_pass_by_mm", ">=", 0.15, "and still nothing but the best amount of stone passes"),
        ("wins_from_an_edge_by_mm", ">=", 2.15, "the best amount is also best for one who goes by an edge of the line"),
        (
            "looks_best_by_mm",
            ">=",
            2.0,
            "nor does any other look better, going by the mean of how much lower the simulated water stands beside stones",
        ),
        ("big_is_two_small", "<=", 1e-5, "two small blocks are as much as the big one"),
        ("line_mm", ">=", 55.0, "the line is at nearly the same height in every scene"),
        ("line_mm", "<=", 57.2, "give or take 1.1 mm"),
        ("kinds_with_this_line", ">=", 2, "and scenes with another best choice have it within half a millimetre"),
        ("goes_in_by_mm", ">=", 6.7, "every block drops into a mug at any heading"),
        ("not_beside_each_other_mm", ">=", 5.0, "but no two of them side by side"),
        ("two_lie_under_the_line_mm", ">=", 4.0, "small and big on top of each other lie under the line"),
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
        ("where_two_blocks_are", 1.0, 1.0, "it is always a stand that holds two blocks already"),
        ("both_stands_hold_two", 0.4, 0.6, "but in half of the scenes both do, and only the weight tells"),
        (
            "ruler_beside_the_best",
            0.65,
            0.85,
            "the ruler lies beside the best stand in three of four scenes, not always",
        ),
    ],
    "push_T_two_targets": [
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
    ],
    "pack_objects_into_box_knapsack": [
        (
            "car_is_farthest",
            0.0,
            0.15,
            "whoever takes the four valuable things nearest to the box is hardly ever right",
        ),
    ],
    "pour_liquid_into_cup_to_level": [
        ("right_nothing", 0.1, 0.25, "every choice is right in some of the scenes: no block at all"),
        ("right_one_small", 0.2, 0.4, "one small block"),
        ("right_one_big", 0.1, 0.25, "the big one or both small ones"),
        ("right_small_and_big", 0.1, 0.25, "a small one and the big one"),
        ("right_all_three", 0.05, 0.2, "all three"),
        ("all_three_stick_out", 1.0, 1.0, "which have to be shared out: piled up in one mug they stick out"),
        ("a_pile_of_all_does", 0.05, 0.2, "no habit is right everywhere: all three piled up in the second mug"),
        ("up_to_the_line_does", 0.35, 0.65, "blocks until the water has reached the line"),
        ("never_over_does", 0.35, 0.65, "blocks as long as it stays below"),
        ("halves_do", 0.45, 0.7, "half of the liquid into each mug and the blocks that do best then"),
        (
            "looks_clearly_best",
            0.75,
            0.95,
            "the best amount looks best by more than that varies, but not with 148 and 154 ml, where the eye can hardly tell",
        ),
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
