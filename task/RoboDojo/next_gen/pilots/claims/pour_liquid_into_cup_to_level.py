"""What the design of pour claims about its scenes."""

from __future__ import annotations

from itertools import combinations, permutations
import math

import numpy as np

from task.RoboDojo.next_gen.pilots import layouts, sight
from task.RoboDojo.next_gen.pilots.layouts import clear, pour_liquid_into_cup_to_level as pour
from task.RoboDojo.next_gen.pilots.strategies import pour_liquid_into_cup_to_level as plays

LOST = 0.005  # share of the water that a good pour loses at most, by hand
BOTTLE_WIDE = 0.041  # radius of the bottle at the height of a mug


def camera_for(mug: layouts.Item) -> str:
    """The wrist camera of the resting arm that stands on the side of this mug."""
    return "cam_right_wrist" if mug.pos[0] > 0 else "cam_left_wrist"


def ring(mug: layouts.Item, height: float, radius: float, sides: int = 72) -> np.ndarray:
    """Points on a circle around the axis of a mug, at a height above its inner floor."""
    angles = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    x, y = layouts.mug_axis(mug)
    z = mug.pos[2] + layouts.MUG_FLOOR + height
    return np.column_stack([x + radius * np.cos(angles), y + radius * np.sin(angles), np.full(sides, z)])


def share_seen(camera: str, points: np.ndarray) -> float:
    pixels = sight.project(camera, points)
    with np.errstate(invalid="ignore"):
        there = (pixels >= 0).all(axis=1) & (pixels[:, 0] < sight.SIZE[0]) & (pixels[:, 1] < sight.SIZE[1])
    inside = pixels[there].astype(int)
    return float((~sight.hidden()[camera][inside[:, 1], inside[:, 0]]).sum()) / len(points)


def front_seen(mug: layouts.Item, height: float) -> float:
    """Share of the half of the glass that faces the wrist camera, at this height above the floor, that it sees."""
    camera = camera_for(mug)
    eye, middle = np.array(sight.CAMERAS[camera][1])[:2], layouts.mug_axis(mug)
    points = ring(mug, height, layouts.MUG_OUTER)
    towards = (points[:, :2] - middle) @ (eye - middle) / (layouts.MUG_OUTER * np.linalg.norm(eye - middle))
    return share_seen(camera, points[towards > 0.35])


def pixels_per_mm(mug: layouts.Item, height: float) -> float:
    """Of height on the glass that faces the wrist camera."""
    camera, middle = camera_for(mug), layouts.mug_axis(mug)
    eye = np.array(sight.CAMERAS[camera][1])[:2]
    front = middle + layouts.MUG_RADIUS * (eye - middle) / np.linalg.norm(eye - middle)
    z = mug.pos[2] + layouts.MUG_FLOOR + height
    a, b = sight.project(camera, np.array([[*front, z], [*front, z - 0.01]]))
    return float(abs(b[1] - a[1])) / 10


def beside_the_view(scene: dict, mug: layouts.Item) -> float:
    """How far the bottle stands beside the line from the wrist camera to the mug, glass to glass (m)."""
    a, b = np.array(sight.CAMERAS[camera_for(mug)][1])[:2], layouts.mug_axis(mug)
    point = np.array(scene["bottle"].pos[:2])
    t = np.clip((point - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
    return float(np.linalg.norm(point - a - t * (b - a))) - BOTTLE_WIDE - layouts.MUG_OUTER


def every_way(scene: dict, steps: int = 400) -> tuple[float, float, float]:
    """For all ways to lay the blocks into the two mugs, in any order, and to share the water between them: by how much more
    than the least the best of each way misses the lines, for the best set of blocks (at most), for every other set (at
    least), and for anything at all (at least). What stands over the rim is left out."""
    line, water, least = layouts.line_of(scene), layouts.water_of(scene), min(layouts.misses(scene).values())
    right, wrong = [], []
    for name, blocks in layouts.BLOCK_SETS.items():
        kinds = [plays.kind_of(block) for block in blocks]
        ways = {(order[:cut], order[cut:]) for order in set(permutations(kinds)) for cut in range(len(order) + 1)}
        for here, there in ways:
            best = np.inf
            for share in np.linspace(0, water, steps):
                a, b = (
                    layouts.level_with(w, [pour._size(kind) for kind in own])
                    for w, own in ((share, here), (water - share, there))
                )
                if max(a, b) <= layouts.MUG_DEPTH:
                    best = min(best, abs(a - line) + abs(b - line))
            (right if name == layouts.best_blocks(scene) else wrong).append(best - least)
    return max(right), min(wrong), min(right + wrong)


def above_the_least(scene: dict, share: float) -> tuple[float, float]:
    """After so much of the water was lost before the last block went in: how much more than the least the blocks miss that
    were the best before, and the best of all others. The plan is full up to 1.2 mm and gets nothing from 2.4 mm on."""
    off, best = layouts.misses(scene, share * layouts.water_of(scene)), layouts.best_blocks(scene)
    least = min(off.values())
    return off[best] - least, min(miss for name, miss in off.items() if name != best) - least


def facts(scene: dict) -> dict:
    line, water, gap = layouts.line_of(scene), layouts.water_of(scene), layouts.short_by(scene)
    off, best = layouts.misses(scene), layouts.best_blocks(scene)
    others = [miss for name, miss in off.items() if name != best]
    after = layouts.misses(scene, LOST * water)
    lead_after = min(miss for name, miss in after.items() if name != best) - after[best]
    edges = []
    for shift in (-pour.LINE_WIDTH, pour.LINE_WIDTH):  # one line higher and the other lower by half its width
        now = {name: abs(total - gap - shift) for name, total in pour.SUMS.items()}
        edges.append(min(miss for name, miss in now.items() if name != best) - now[best])
    right, wrong, anything = every_way(scene)
    mugs = [scene["mug_a"], scene["mug_b"]]
    loose = [scene[name] for name in layouts.BLOCKS]
    looks = [front_seen(mug, height) for mug in mugs for height in (line - 0.03, line - 0.01, line, line + 0.01)]
    scale = [pixels_per_mm(mug, line) for mug in mugs]
    full = layouts.MUG_AREA * (line + pour.SUMS["all_three"] - layouts.MUG_DEPTH)
    return (
        {
            "line_mm": 1000 * line,
            "water_ml": 1e6 * water * layouts.MUG_AREA,
            "best_misses_by_mm": 1000 * off[best],
            "next_misses_more_mm": 1000 * (min(others) - off[best]),
            "next_does_not_pass_by_mm": 1000 * (min(others) - off[best] - layouts.CLOSE_ENOUGH),
            "lead_after_half_percent_lost_mm": 1000 * lead_after,
            "others_after_1_percent_mm": 1000 * above_the_least(scene, 0.01)[1],
            "others_after_1_25_percent_mm": 1000 * above_the_least(scene, 0.0125)[1],
            "best_after_2_percent_mm": 1000 * above_the_least(scene, 0.02)[0],
            "lead_from_an_edge_mm": 1000 * min(edges),
            "right_blocks_any_way_mm": 1000 * right,
            "other_blocks_any_way_mm": 1000 * wrong,
            "anything_at_all_mm": 1000 * anything,
            "all_into_the_full_mug_over_ml": 1e6 * full,
            "line_seen": min(looks),
            "small_block_px": 1000 * pour.RAISES["block_small_1"] * min(scale),
            "lead_px": 1000 * (min(others) - off[best]) * min(scale),
            "line_px": 1000 * pour.LINE_WIDTH * min(scale),
            "bottle_beside_the_view_cm": 100 * min(beside_the_view(scene, mug) for mug in mugs),
            "clearance_cm": 100 * min(clear(a, b) for a, b in combinations(scene.values(), 2)),
            "far_arm_cm": 100 * max(math.hypot(abs(b.pos[0]) + 0.30, b.pos[1] + 0.45) for b in loose),
            "mugs_apart_cm": 100 * abs(mugs[0].pos[1] - mugs[1].pos[1]),
        }
        | {f"right_{name}": best == name for name in layouts.BLOCK_SETS}
        | {
            "never_over_does": plays.never_over(scene) == best,
            "until_reached_does": plays.until_reached(scene) == best,
            "small_first_does": plays.one_by_one(*layouts.BLOCKS)(scene) == best,
            "big_first_does": plays.one_by_one(*reversed(layouts.BLOCKS))(scene) == best,
            "own_height_does": plays.by_height(scene) == best,
            "halves_do": plays.halves(scene)[0] == best,
        }
    )


CLAIMS = [
    ("best_misses_by_mm", ">=", 1.69, "nothing brings the water to both lines exactly"),
    ("best_misses_by_mm", "<=", 2.21, "the best blocks leave both lines missed by about 2 mm, added up"),
    ("next_misses_more_mm", ">=", 5.4, "every other set of blocks misses by at least 5.4 mm more"),
    ("next_does_not_pass_by_mm", ">=", 0.4, "so it cannot pass, however well it is poured"),
    ("lead_after_half_percent_lost_mm", ">=", 4.0, "not even after half a percent of the water was lost"),
    (
        "others_after_1_percent_mm",
        ">=",
        2.4,
        "with one percent lost before the last block, other blocks get nothing for the plan",
    ),
    ("others_after_1_25_percent_mm", ">=", 1.2, "and with one and a quarter they still do not pass"),
    ("best_after_2_percent_mm", "<=", 1.2, "while the best blocks pass even after two percent"),
    ("lead_from_an_edge_mm", ">=", 1.0, "and the best is also best for one who goes by an edge of the line"),
    ("right_blocks_any_way_mm", "<=", 0.1, "the best blocks do as well in any order, in either mug or shared out"),
    ("other_blocks_any_way_mm", ">=", 5.4, "and no other blocks come near, however they are laid and the water shared"),
    ("anything_at_all_mm", ">=", -0.01, "nothing at all does better than the best blocks"),
    ("all_into_the_full_mug_over_ml", ">=", 30.0, "all blocks into the mug that stands at the line make it run over"),
    ("line_mm", ">=", 76.49, "the line is at nearly the same height in every scene"),
    ("line_mm", "<=", 77.51, "give or take half a millimetre"),
    ("line_seen", ">=", 0.85, "the wrist camera of the arm at rest sees the water and the line through the glass"),
    ("small_block_px", ">=", 10.0, "where a small block raises the water by ten pixels"),
    ("lead_px", ">=", 6.0, "and the next best blocks are off by six more"),
    ("line_px", ">=", 2.0, "the red line is two pixels wide"),
    ("bottle_beside_the_view_cm", ">=", 0.5, "and the bottle does not stand in the way"),
    ("clearance_cm", ">=", 5.0, "a hand fits between any two things"),
    ("far_arm_cm", "<=", 51.0, "either arm reaches every block"),
    ("mugs_apart_cm", ">=", 1.0, "the mugs do not stand side by side"),
]
SHARES = [
    ("right_nothing", 0.04, 0.14, "every set of blocks is the best in some of the scenes: none"),
    ("right_one_small", 0.10, 0.27, "one small one"),
    ("right_two_small", 0.08, 0.25, "both small ones"),
    ("right_one_big", 0.12, 0.30, "the big one"),
    ("right_small_and_big", 0.13, 0.32, "a small one and the big one"),
    ("right_all_three", 0.08, 0.25, "all three"),
    ("never_over_does", 0.0, 0.6, "no habit is right in more than six of ten: as much as goes in under the lines"),
    ("until_reached_does", 0.0, 0.6, "blocks until the lines are reached"),
    ("small_first_does", 0.0, 0.6, "the small ones first, until the lines are reached"),
    ("big_first_does", 0.0, 0.6, "the big one first, until the lines are reached"),
    ("own_height_does", 0.0, 0.6, "a block raises the water by its own height"),
    ("halves_do", 0.0, 0.6, "half of the water into each mug, and the blocks that do best there"),
]
