"""What the design of pour claims about its scenes."""

from __future__ import annotations

from itertools import combinations
import math

import numpy as np

from task.RoboDojo.next_gen.pilots import layouts, sight
from task.RoboDojo.next_gen.pilots.layouts import clear, turn
from task.RoboDojo.next_gen.pilots.strategies import pour_liquid_into_cup_to_level as water_pilot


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


def facts(scene: dict) -> dict:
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


CLAIMS = [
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
]
SHARES = [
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
]
