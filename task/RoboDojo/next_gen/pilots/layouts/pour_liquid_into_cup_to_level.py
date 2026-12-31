"""Where the mugs, the blocks and the bottle start in pour, and how high the liquid stands with which blocks."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from task.RoboDojo.next_gen.pilots.layouts import FRAMES, Item, asset_pose, clear, draw, in_sight, lying, need, turn

# The mug of pour_liquid_into_cup, slimmer and a little higher, so that the water of one bottle stands deep in two of them:
# deep water has room for thick blocks, and what a thick block does is far more than a pour or a look is out by.
MUG_SCALE = (0.80, 0.80, 1.10)
MUG_AXIS = 0.80 * np.array([-0.0136, 0.0])  # of the cavity, from the middle of the outline; the handle points to +x
MUG_RADIUS, MUG_FLOOR, MUG_DEPTH = (
    0.80 * 0.0290,
    1.1 * 0.0059,
    1.1 * 0.0688,
)  # of the cavity; its floor over the underside
MUG_AREA = math.pi * MUG_RADIUS**2
# How much one particle raises the water in a mug (m), measured near the line with ``liquid.py``, and the particles in one
# layer of the bottle. More than 34 layers do not fit into it.
PER_PARTICLE, IN_LAYER = 10.26e-6, 317
WATER_PER_LAYER = PER_PARTICLE * IN_LAYER
# Three blocks of one footprint: two small ones and a big one, twice as high. Two of them do not fit beside each other in a
# mug, but a small one and the big one on top of each other still lie under water at the line. Of all three only the
# lowest three quarters do, which is as much as a small one and the big one together.
BLOCK_SIDE, BLOCK_HEIGHT = 0.0280, {"small": 0.0170, "big": 0.0340}
BLOCKS = ("block_small_1", "block_small_2", "block_big")
BLOCK_ASSET = {"small": "Rigid/block/20", "big": "Rigid/block/7"}
BLOCK_DENSITY, STONE = 2400, [0.05, 0.05, 0.048]  # a light material would float
# What can go into the mugs. Two small blocks are as much as the big one.
BLOCK_SETS = {
    "nothing": (),
    "one_small": ("block_small_1",),
    "one_big": ("block_big",),
    "two_small": ("block_small_1", "block_small_2"),
    "small_and_big": ("block_small_1", "block_big"),
    "all_three": BLOCKS,
}
# (up to which share of the scenes, how much the bottle is short of both lines in heights that one small block raises
# the water, layers of water). No set of blocks makes up for that exactly: the best one misses by a sixth of a small
# block, too low or too high, and the next best by five sixths. Beside a small block and the big one on top of each other
# the simulated surface stands about 4 mm lower than real water would, so shortages of 2.17 and 3.17 are left out: there the
# wrong set would look as close as the right one, or closer. With 2.83 the two look about equally far off (see "Where the
# eye can hardly tell" on the design page). The best set ends too low in 56% of the scenes, too high in 44%. In
# the last kind everything is needed, and the blocks have to be shared out between the mugs before the first one is full.
# The line goes up and down with the liquid. Most kinds come with two amounts, so that its height, 55.0 to 57.1 mm, does
# not tell the kind: lines at 55.0 to 55.5 mm and at 56.6 to 57.1 mm belong to the same four kinds, those at 56.0 mm to two.
SHORT_BY = (
    (0.22, 0.17, 34),
    (0.28, 0.83, 32),
    (0.34, 0.83, 33),
    (0.44, 1.17, 31),
    (0.54, 1.17, 32),
    (0.71, 1.83, 30),
    (0.785, 2.83, 27),
    (0.86, 2.83, 28),
    (0.93, 4.17, 24),
    (1.00, 4.17, 25),
)
UNDER_BLOCK = 0.0025  # of water stays under a block that is put into standing water (measured with ``liquid.py``)
# How much lower than the count the surface looks in the simulator (m), by the height of the blocks in the mug: the mean of
# all recordings, for blocks that were put into standing water and for blocks that the water was poured onto. It varies: for
# a small block and the big one in standing water between 2.1 and 6.7 mm.
PILES = (0.0, 0.0170, 0.0340, 0.0510, 0.0680)
LOOKS_LOWER = {"water_first": (0.0, 0.0001, 0.0007, 0.0042, 0.0045), "blocks_first": (0.0, 0.0, 0.0002, 0.0014, 0.0014)}


def mug_axis(mug: Item) -> np.ndarray:
    """The middle of the mug's opening, x and y."""
    return np.array(mug.pos[:2]) + mug.rotation @ MUG_AXIS


def volume(size) -> float:
    return size[0] * size[1] * size[2]


def raises_by(size) -> float:
    """How much higher the water stands in a mug with a block of this size under it (m)."""
    return volume(size) / MUG_AREA


CELLS = 8  # a block is counted in this many parts along each of its edges


def level_around(liquid: float, blocks) -> float:
    """Level in a mug whose water alone would stand ``liquid`` metres high, with blocks in it, each given by its centre,
    its rotation in the frame of the mug's cavity and its size: they push it up as far as they are under the surface."""
    if liquid <= 0.0 or not blocks:
        return max(liquid, 0.0)
    steps = (np.arange(CELLS) + 0.5) / CELLS - 0.5
    parts = np.stack(np.meshgrid(steps, steps, steps), axis=-1).reshape(-1, 3)
    heights = np.concatenate([centre[2] + parts * size @ np.asarray(turned)[2] for centre, turned, size in blocks])
    amounts = np.concatenate([np.full(len(parts), volume(size) / len(parts) / MUG_AREA) for _, _, size in blocks])
    thick = min(size[2] for _, _, size in blocks) / CELLS
    low, high = liquid, liquid + float(amounts.sum())
    for _ in range(40):
        level = (low + high) / 2
        under = float(amounts @ np.clip((level - heights) / thick + 0.5, 0.0, 1.0))
        low, high = (level, high) if level - under < liquid else (low, level)
    return level


def level_with(liquid: float, sizes=(), under=()) -> float:
    """The same with blocks of these sizes that lie flat in the mug, one on the other, with a layer of water ``under``
    each of them that went in after the water."""
    blocks, floor = [], 0.0
    for size, gap in zip(sizes, under or [0.0] * len(sizes), strict=True):
        blocks.append((np.array([0.0, 0.0, floor + gap + size[2] / 2]), np.eye(3), np.asarray(size)))
        floor += gap + size[2]
    return level_around(liquid, blocks)


def looks_lower(height: float, first: str = "water_first") -> float:
    """How much lower than it is the water looks beside blocks that are ``height`` metres high together (m)."""
    return float(np.interp(height, PILES, LOOKS_LOWER[first]))


MUG_ORIGIN = 1.1 * 0.0381  # of the mug's own frame, above its underside
LINE_WIDTH = 0.0015  # of the red line; its middle counts, and to aim at one of its edges costs 0.75 mm
CLOSE_ENOUGH = 0.0050  # how much further off than possible both levels together may end (m), as in the scoring


def line_of(items: dict[str, Item]) -> float:
    """Height of the red line in the mugs of this scene, above their inner floor."""
    return round(items["mug_a"].visual["line"]["height"] * MUG_SCALE[2] + MUG_ORIGIN - MUG_FLOOR, 5)


def water_of(items: dict[str, Item]) -> float:
    """How high the water in the bottle would stand in two empty mugs, both added up."""
    return WATER_PER_LAYER * items["bottle"].visual["layers"]


def short_by(items: dict[str, Item]) -> float:
    """How much water is missing for both lines, as a height in one mug (m)."""
    return 2 * line_of(items) - water_of(items)


def misses(items: dict[str, Item]) -> dict[str, float]:
    """For everything that can go into the mugs: how far the water is from the two lines in the end, both added up
    (m), if all of it is poured and shared well. The least comes first, of equal ones the one with fewer blocks."""
    gap = short_by(items)
    off = {
        name: abs(sum(raises_by(items[block].size) for block in blocks) - gap) for name, blocks in BLOCK_SETS.items()
    }
    return dict(sorted(off.items(), key=lambda entry: (round(entry[1], 5), len(BLOCK_SETS[entry[0]]))))


def best_blocks(items: dict[str, Item]) -> str:
    """The name of the set of blocks that leaves the least miss with the fewest blocks."""
    return next(iter(misses(items)))


def scene(rng: np.random.Generator, share: float) -> list[Item]:
    """Two mugs in the middle, the bottle on one side; the blocks lie anywhere around them."""
    side = float(rng.choice([-1.0, 1.0]))
    short, layers = next(kind[1:] for kind in SHORT_BY if share <= kind[0])
    small = (BLOCK_SIDE, BLOCK_SIDE, BLOCK_HEIGHT["small"])
    above = (WATER_PER_LAYER * layers + short * raises_by(small)) / 2  # of the line, over the inner floor
    wide, _, high = MUG_SCALE  # the line is painted on the mug before it is scaled
    line = {
        "centre": [round(float(v) / wide, 5) for v in MUG_AXIS],
        "radius": round(MUG_RADIUS / wide - 0.0004, 5),
        "height": round((above + MUG_FLOOR - MUG_ORIGIN) / high, 5),
        "width": round(LINE_WIDTH / high, 5),
    }

    def mug(name: str, x: float) -> Item:
        spot = (x + rng.uniform(-0.015, 0.015), -0.14 + rng.uniform(-0.02, 0.02))
        look = {"mass": 0.5, "visual": {"line": line}}
        return lying(name, "Rigid/mug/15", spot, rng.uniform(0, 360), scale=MUG_SCALE, **look)

    def mugs() -> list[Item]:
        pair = [mug("mug_a", side * 0.065), mug("mug_b", side * -0.08)]
        need(clear(*pair) >= 0.05 and abs(pair[0].pos[1] - pair[1].pos[1]) >= 0.01)
        return pair

    placed = draw(mugs)
    spot = (side * (0.27 + rng.uniform(-0.03, 0.04)), -0.10 + rng.uniform(-0.05, 0.05))
    look = {"mass": 0.15, "outline": "disc", "visual": {"layers": layers}}
    placed.append(lying("bottle", "Rigid/wuliangye/0", spot, rng.uniform(0, 360), **look))
    need(all(clear(placed[-1], mug) >= 0.07 for mug in placed[:-1]))

    def block(name: str) -> Item:
        kind = "big" if name == "block_big" else "small"
        asset, size = BLOCK_ASSET[kind], (BLOCK_SIDE, BLOCK_SIDE, BLOCK_HEIGHT[kind])
        scale = tuple(round(v / own, 6) for v, own in zip(size, FRAMES[asset]["size"], strict=True))
        spot = (rng.uniform(-0.32, 0.32), rng.uniform(-0.30, 0.02))
        look = {"mass": round(BLOCK_DENSITY * volume(size), 4), "visual": {"color": STONE}}
        item = lying(name, asset, spot, rng.uniform(0, 90), scale=scale, **look)
        need(all(clear(item, other) >= 0.05 for other in placed))
        need(all(turn(item.yaw, other.yaw) >= 5 for other in placed if other.name in BLOCKS) and turn(item.yaw) >= 5)
        need(in_sight(item))
        return item

    for name in rng.permutation(list(BLOCKS)):
        placed.append(draw(lambda name=str(name): block(name)))
    return placed


def liquid_in(bottle: Item) -> dict:
    """The liquid of pour_liquid_into_cup, equally dense, as a column that fits into the bottle below its shoulder.
    What starts in the wall or outside of it lies on the table from the first moment."""
    place, _ = asset_pose(bottle)
    return {"wuliangye": [column(json.loads(LIQUID.read_text(encoding="utf-8")), place, bottle.visual["layers"])]}


def column(liquid: dict, bottle, layers: int) -> dict:
    """The entry of a layout for a liquid in a bottle whose origin is at ``bottle``, that many particles high."""
    height = (layers - 1) * LAYER + 0.001  # the highest layer is safely below the top, so that it counts
    scale = [WIDER, WIDER, round(height / LIQUID_HEIGHT, 8)]
    middle = bottle[2] - BOTTLE_ORIGIN + LIQUID_FLOOR + height / 2
    return liquid | {
        "default_pos": [round(float(v), 6) for v in (*bottle[:2], middle)],
        "scale": [round(1 / v, 8) for v in scale],  # the loader applies the visual scale twice
        "visual": liquid["visual"] | {"scale": scale},
    }


LIQUID = (
    Path(__file__).resolve().parents[1] / "liquid.json"
)  # the entry "Fluid" of the saved scenes of pour_liquid_into_cup
LIQUID_HEIGHT, LAYER, WIDER = 0.070, 0.003, 1.12  # its own height, how far particles are apart, 3.02 cm in radius now
LIQUID_FLOOR, BOTTLE_ORIGIN = 0.006, 0.0597  # where it starts, and the bottle's own frame, above its underside


def params(items: dict[str, Item]) -> dict:
    off, line = misses(items), line_of(items)
    least = round(min(off.values()), 5)
    return {
        "line": line,
        "water": water_of(items),
        "least_miss": least,
        "small_raises": round(raises_by(items["block_small_1"].size), 5),
        "miss_span": round(2 * line - least, 5),
        "enough_pickups": 1 + len(BLOCK_SETS[best_blocks(items)]),  # the blocks, and one to spare
        "block_sizes": [[round(v, 5) for v in items[name].size] for name in BLOCKS],
    }


def more_of_the_layout(items: dict[str, Item]) -> dict:
    return {"Fluid": liquid_in(items["bottle"])}


TITLE = "Pour"
# What a reader of the blind round is told that the things are. Names that say nothing by themselves are dealt out anew for
# every scene: a fixed order could give an order away.
NEUTRAL = {
    "mug_a": "mug 1 ({width:.1f} cm wide and {depth:.1f} cm deep inside, with a red line around the inner wall {line:.1f} cm above its floor)",
    "mug_b": "mug 2 (like mug 1)",
    "bottle": "bottle (opaque, open at the top, with liquid in it)",
    "block_small_1": "block 1 (stone)",
    "block_small_2": "block 2 (stone)",
    "block_big": "block 3 (stone)",
}
ALIKE = [("block_small_1", "block_small_2", "block_big")]
