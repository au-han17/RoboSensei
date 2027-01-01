"""Where the mugs, the stones and the bottle start in pour, and how high the water stands with which stones.

Amounts of water are given as the height that they have in one empty mug.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from task.RoboDojo.next_gen.pilots import sight
from task.RoboDojo.next_gen.pilots.layouts import TABLE_TOP, Item, clear, draw, in_sight, lying, need

# A clear mug with a handle that points to +x: slim, and so high that all three stones lie under water at the line, whatever
# order they go in. If they stuck out, a pile would do something else than its volume says.
MUG = "Rigid/clear_mug/0"
MUG_RADIUS, MUG_DEPTH, MUG_WALL, MUG_FLOOR = 0.02695, 0.0998, 0.0030, 0.0076  # of the cavity; the floor is that thick
MUG_AREA = math.pi * MUG_RADIUS**2
MUG_OUTER = MUG_RADIUS + MUG_WALL
HANDLE = {"out": 0.026, "thick": 0.0045, "low": 0.030, "high": 0.085}  # half a ring, from height to height
LIP = 0.0002  # by which the white ring round the rim stands out
SLIPS = {"static_friction": 0.2, "dynamic_friction": 0.2}  # glass and polished stone
# Towards the rim the wall gets thinner on the inside, by so much over so much height: a stone that comes down beside the
# middle slides in. In the simulator small ones lay flat from up to 7 mm beside it, with a funnel of 4.5 mm only up to 4.
FUNNEL, WHITE = (0.0024, 0.0140), 0.0040  # and so high is the white ring
MUG_AXIS = np.array([-(HANDLE["out"] + HANDLE["thick"] - 0.001 - LIP) / 2, 0.0])  # from the middle of the outline
LINE, LINE_WIDTH = (0.0765, 0.0775), 0.002  # height of the red line above the inner floor, its middle
LINE_GAP = 0.0008  # between line and glass: with 0.2 mm the line is not drawn in scenes that stand far from the middle of the world
HANDLE_AWAY = 40.0  # degrees between the handle and the way to the camera of the arm at rest
# Solid round stones, two small ones and a big one. The fingers do not fit beside one into a mug, so none comes out again.
STONES = {"small": "Rigid/round_stone/0", "big": "Rigid/round_stone/1"}
# A stone with a sharp rim stays standing on it, so theirs is like two cones with an upright band for the fingers between.
STONE_WIDE, STONE_HIGH, DENSITY = 0.0460, {"small": 0.0155, "big": 0.0369}, 2400
STONE_FACE, STONE_SLOPE = 0.0195, 0.0057  # radius of the flat faces, and height of the slope beside each
BLOCKS = ("block_small_1", "block_small_2", "block_big")
BLOCK_SETS = {
    "nothing": (),
    "one_small": ("block_small_1",),
    "two_small": ("block_small_1", "block_small_2"),
    "one_big": ("block_big",),
    "small_and_big": ("block_small_1", "block_big"),
    "all_three": BLOCKS,
}
# (share of the scenes, best set of stones, how it ends: 1 short of the lines, -1 over them)
KINDS = (
    (0.08, "nothing", 1),
    (0.09, "one_small", -1),
    (0.09, "one_small", 1),
    (0.16, "two_small", -1),
    (0.20, "one_big", 1),
    (0.12, "small_and_big", -1),
    (0.10, "small_and_big", 1),
    (0.08, "all_three", -1),
    (0.08, "all_three", 1),
)
REST = (0.0017, 0.0022)  # by how much the best stones miss both lines, added up
CALLS = 400  # of an agent's tools: one attempt takes about a hundred, and there are two
LOOK_FIRST = ("left_wrist", "right_wrist")  # they show the level best
# For the films on the review page: which columns of the wrist cameras' pictures stand beside the head camera's, and what that is.
BESIDE_THE_HEAD = {"left_wrist": (264, 320), "right_wrist": (56, 320)}
PICTURE = ("one_small_block.jpg", "What one small block does, in the picture of the wrist camera: before, and after.")
FILMS_SHOW = "On the right of each film the left and the right mug, as the wrist camera of that side sees them while the arm is at rest."
CLOSE_ENOUGH = 0.0050  # how much further off than possible both levels together may end, as in the scoring
THROWN_AWAY = 0.005  # share of the liquid that may end on the table away from both mugs, as in the scoring
# The bottle of pour_liquid_into_cup, 1.2 times as high: the water for two such mugs fits into its straight part.
BOTTLE, BOTTLE_SCALE = "Rigid/wuliangye/0", (1.0, 1.0, 1.2)
BOTTLE_OUTLINE = (  # height over the underside, and radius of the outside. The simulator builds the wall, which is 5 mm thick,
    # from convex pieces with gaps between them: a particle in there is still in the bottle.
    (0.0, 0.0400, 0.0900, 0.1200, 0.1250, 0.1300, 0.1350, 0.1400, 0.1450, 0.1550, 0.1700, 0.1900, 0.2500, 0.2616),
    (0.0372, 0.0374, 0.0395, 0.0408, 0.0395, 0.0356, 0.0322, 0.0282, 0.0241, 0.0197, 0.0153, 0.0145, 0.0145, 0.0154),
)
ROOM = {"block": 0.06, "mug": 0.06, "bottle": 0.08}  # around a stone: to other stones, to the mugs and to the bottle
FAR_BASE = 0.51  # a stone lies no further than this from the base of either arm, so both get it


def mug_axis(mug: Item) -> np.ndarray:
    """The middle of the mug's opening, x and y."""
    return np.array(mug.pos[:2]) + mug.rotation @ MUG_AXIS


def outline_of(size) -> list[tuple[float, float]]:
    """Radius and height of the outline of a stone with these outer measures."""
    foot = [(0.0, 0.0), (STONE_FACE, 0.0), (size[0] / 2, STONE_SLOPE)]
    return foot + [(r, size[2] - z) for r, z in reversed(foot)]


def volume(size) -> float:
    """Of a stone, given its outer measures."""
    outline = outline_of(size)
    slabs = zip(outline, outline[1:], strict=False)
    return math.pi / 3 * sum((a * a + a * b + b * b) * (z - y) for (a, y), (b, z) in slabs)


def raises_by(size) -> float:
    """How much higher the water stands in a mug with a stone of this size under it (m)."""
    return volume(size) / MUG_AREA


def _size(kind: str) -> tuple[float, float, float]:
    return STONE_WIDE, STONE_WIDE, STONE_HIGH[kind]


RAISES = {
    name: raises_by(_size("small" if "small" in name else "big")) for name in BLOCKS
}  # what each stone does, the same in every scene
SUMS = {name: sum(RAISES[block] for block in blocks) for name, blocks in BLOCK_SETS.items()}


def level_with(liquid: float, sizes=()) -> float:
    """Level in a mug whose water alone would stand ``liquid`` high, with stones of these sizes that lie flat on each other."""
    if liquid <= 0.0:
        return 0.0
    foot, below = 0.0, liquid  # the stones that lie all under water push it up by what they raise it
    for size in sizes:
        rise, top = raises_by(size), foot + size[2]
        if below + rise >= top:
            below, foot = below + rise, top
            continue
        return (below - rise * foot / size[2]) / (1 - rise / size[2])  # it sticks out, and what lies on it is dry
    return below


def line_of(items: dict[str, Item]) -> float:
    """Height of the red line in the mugs of this scene, above their inner floor."""
    return round(items["mug_a"].visual["line"]["height"] - MUG_FLOOR, 6)


def water_of(items: dict[str, Item]) -> float:
    """How high the water in the bottle would stand in two empty mugs, both added up."""
    return items["bottle"].visual["water"]


def short_by(items: dict[str, Item]) -> float:
    """How much water is missing for both lines, as a height in one mug (m)."""
    return 2 * line_of(items) - water_of(items)


def misses(items: dict[str, Item], lost: float = 0.0) -> dict[str, float]:
    """For everything that can go into the mugs: how far the water is from the two lines in the end, both added up (m), if
    all of it is poured and shared well. The least comes first. ``lost`` is what has been spilled."""
    gap = short_by(items) + lost
    off = {name: abs(total - gap) for name, total in SUMS.items()}
    return dict(sorted(off.items(), key=lambda entry: (round(entry[1], 6), len(BLOCK_SETS[entry[0]]))))


def best_blocks(items: dict[str, Item], lost: float = 0.0) -> str:
    """The name of the set of stones that leaves the least miss."""
    return next(iter(misses(items, lost)))


def _kind_of(share: float) -> tuple[str, int]:
    upto = 0.0
    for part, best, ends in KINDS:
        upto += part
        if share < upto - 1e-9:
            return best, ends
    return KINDS[-1][1:]


def scene(rng: np.random.Generator, share: float) -> list[Item]:
    """Two mugs, each in front of the camera of an arm at rest; the bottle between them, a little behind; the stones between
    the arms. What can be seen is drawn without a look at the kind of scene."""
    side = float(rng.choice([-1.0, 1.0]))
    line, rest = round(float(rng.uniform(*LINE)), 5), float(rng.uniform(*REST))
    best, ends = _kind_of(share)
    water = round(2 * line - SUMS[best] - ends * rest, 6)
    band = {"centre": [0.0, 0.0], "radius": round(MUG_RADIUS - LINE_GAP, 5), "width": LINE_WIDTH}
    band["height"] = round(MUG_FLOOR + line, 5)

    def mug(name: str, where: float) -> Item:
        yaw, middle = rng.uniform(0, 360), np.array([where * rng.uniform(0.22, 0.27), rng.uniform(-0.06, -0.01)])
        eye = np.array(sight.CAMERAS["cam_right_wrist" if where > 0 else "cam_left_wrist"][1])[:2]
        towards = math.degrees(math.atan2(*(eye - middle)[::-1]))
        need(abs((yaw - towards + 180) % 360 - 180) >= HANDLE_AWAY)  # the handle does not hide the water
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        spot = middle - np.array([[c, -s], [s, c]]) @ MUG_AXIS
        return lying(name, MUG, spot, yaw, mass=0.5, visual={"line": band}, physics=SLIPS)

    def mugs() -> list[Item]:
        pair = [mug("mug_a", side), mug("mug_b", -side)]
        need(abs(pair[0].pos[1] - pair[1].pos[1]) >= 0.01)
        return pair

    placed = draw(mugs)
    spot = (side * rng.uniform(0.01, 0.07), rng.uniform(-0.02, 0.06))
    look = {"mass": 0.15, "outline": "disc", "visual": {"water": water}}
    placed.append(lying("bottle", BOTTLE, spot, rng.uniform(0, 360), scale=BOTTLE_SCALE, **look))
    need(all(clear(placed[-1], mug) >= 0.05 for mug in placed[:2]))

    def stone(name: str) -> Item:
        kind = "small" if "small" in name else "big"
        spot = (rng.uniform(-0.20, 0.20), rng.uniform(-0.33, -0.12))
        need(math.hypot(abs(spot[0]) + 0.30, spot[1] + 0.45) <= FAR_BASE)
        mass = round(DENSITY * volume(_size(kind)), 4)
        item = lying(name, STONES[kind], spot, rng.uniform(0, 360), mass=mass, outline="disc", physics=SLIPS)
        need(all(clear(item, other) >= ROOM[other.name.split("_")[0]] for other in placed))
        need(in_sight(item))
        return item

    for name in rng.permutation(list(BLOCKS)):
        placed.append(draw(lambda name=str(name): stone(name)))
    return placed


# The water in the bottle ------------------------------------------------------------------------------------

LIQUID = Path(__file__).resolve().parents[1] / "liquid.json"  # as in the saved scenes of pour_liquid_into_cup
GRAIN = 0.00225  # radius of a particle: about 3,300 of them in 300 ml, 0.04 mm of level each
COLUMN = 0.0302  # radius of the column of particles that starts in the bottle
# The column is a little lower than the water would stand, so that all of it is below the shoulder of the bottle. What a
# particle is worth follows from how many there are, see ``tasks/pour_liquid_into_cup_to_level.py``.
PACKED, FOOT = 0.93, 0.0105


def more_of_the_layout(items: dict[str, Item]) -> dict:
    """The water of pour_liquid_into_cup, with larger particles, which cost less, and drawn by ``standing.py``."""
    liquid, bottle = json.loads(LIQUID.read_text(encoding="utf-8")), items["bottle"]
    coarser = GRAIN / liquid["physics"]["particle_system"]["fluid_rest_offset"]
    system = liquid["physics"]["particle_system"] | {"isosurface": False}
    for name in ("particle_contact_offset", "contact_offset", "rest_offset", "fluid_rest_offset", "solid_rest_offset"):
        system[name] = round(system[name] * coarser, 7)
    height = PACKED * water_of(items) * MUG_AREA / (math.pi * COLUMN**2)
    scale = [1.12, 1.12, round(height / 0.070, 6)]  # of the asset, 2.70 cm in radius and 7.0 cm high
    entry = liquid | {
        "default_pos": [round(float(v), 6) for v in (*bottle.pos[:2], TABLE_TOP + FOOT + height / 2)],
        "scale": [round(1 / v, 8) for v in scale],  # the loader applies the visual scale twice
        "physics": liquid["physics"] | {"particle_system": system},
        "visual": liquid["visual"] | {"scale": scale},
    }
    return {"Fluid": {"wuliangye": [entry]}}


# Objects of our own -----------------------------------------------------------------------------------------


def own_objects() -> list[Path]:
    """Two stones, and a clear mug: 24 staves and a floor to the simulator, and six short bars for its handle."""
    from task.RoboDojo.next_gen.pilots import shapes_of_our_own as own

    made = []
    for index, kind in enumerate(("small", "big")):
        width, _, height = _size(kind)
        shape = own.Shape("Rigid", "round_stone", index)
        grey = shape.look("stone", (0.12, 0.12, 0.115), roughness=0.75)
        outline = outline_of(_size(kind))
        shape.turned("seen", outline, look=grey)
        _hull(shape, outline[1:-1])
        folder = shape.save(round(DENSITY * volume(_size(kind)), 4))
        _tell(folder, "round", [[z, 0.0, r] for r, z in outline[1:-1]])
        made.append(folder)
    return [*made, _mug(own, 0, FUNNEL)]


def _hull(shape, outline, sides: int = 16) -> None:
    """A turned body for the simulator: one convex piece, which may have 64 corners."""
    angles, rings = 2 * np.pi * (np.arange(sides) + 0.5) / sides, len(outline)
    points = [(r * math.cos(a), r * math.sin(a), z) for r, z in outline for a in angles]
    faces = [tuple(range(sides))[::-1], tuple((rings - 1) * sides + k for k in range(sides))]
    for low in range(0, (rings - 1) * sides, sides):
        beside = [(low + k, low + (k + 1) % sides) for k in range(sides)]
        faces += [(a, b, b + sides, a + sides) for a, b in beside]
    shape.mesh("body", points, faces, solid=True)


def _mug(own, index: int, funnel) -> Path:
    shape = own.Shape("Rigid", "clear_mug", index)
    # A view goes through up to eight sides of it: anything lighter or denser than this looks like milk.
    glass, white = shape.look("glass", (0.15, 0.25, 0.30), roughness=0.05, opacity=0.10), shape.look("rim", (0.9,) * 3)
    inner, outer, top, (wide, high) = MUG_RADIUS, MUG_OUTER, MUG_FLOOR + MUG_DEPTH, funnel
    # The funnel is drawn no higher than the white ring: black reflections hang in the sides of a slope of clear glass.
    edge, clear = (inner, top - WHITE), 0.0001  # two surfaces in one place would flicker
    cup = [(0, 0), (outer, 0), (outer, top), (inner + wide, top), edge, (inner, MUG_FLOOR), (0, MUG_FLOOR)]
    shape.turned("seen", cup, look=glass)
    rim = [(inner - clear, top - WHITE), (inner + wide - clear, top + clear), (outer + LIP, top + clear)]
    shape.turned("rim", [*rim, (outer + LIP, top - 0.002)], look=white)
    _staves(shape, [(inner, 0.0), (outer, 0.0), (outer, top), (inner + wide, top), (inner, top - high)])
    shape.disc("floor", 2 * outer, 2 * outer, MUG_FLOOR)
    rows = _handle(shape, glass)
    folder = shape.save(0.5)
    _tell(folder, "long", _slices_of_the_cup() + rows)
    return folder


def _staves(shape, outline, count: int = 24) -> None:
    """The wall for the simulator: pieces with this outline of (radius, height), as wide as the outer side needs."""
    half = MUG_OUTER * math.tan(math.pi / count)
    for k in range(count):
        c, s = math.cos(2 * math.pi * k / count), math.sin(2 * math.pi * k / count)
        ends = [[(r * c - y * s, r * s + y * c, z) for r, z in outline] for y in (-half, half)]
        n = len(outline)
        sides = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        shape.mesh(
            f"wall{k}", [*ends[0], *ends[1]], [tuple(range(n))[::-1], tuple(range(n, 2 * n)), *sides], solid=True
        )


def _tell(folder: Path, kind: str, rows: list) -> None:
    """Add the shape for the check of what a hand touches, see ``touch.py``."""
    file = folder / "metadata.json"
    about = json.loads(file.read_text(encoding="utf-8")) | {kind: [[round(float(v), 5) for v in row] for row in rows]}
    file.write_text(json.dumps(about, indent=1) + "\n", encoding="utf-8")


def _slices_of_the_cup(count: int = 14) -> list[list[float]]:
    """The cup as a solid thing in slices along x: from, to, and the range of y and z there."""
    edges = np.linspace(-MUG_OUTER, MUG_OUTER, count + 1)
    widest = [0.0 if a < 0 < b else min(abs(a), abs(b)) for a, b in zip(edges, edges[1:], strict=False)]
    half = [math.sqrt(max(MUG_OUTER**2 - x**2, 0.0)) for x in widest]
    ends = zip(edges, edges[1:], half, strict=False)
    return [[a + MUG_AXIS[0], b + MUG_AXIS[0], -y, y, 0.0, MUG_FLOOR + MUG_DEPTH] for a, b, y in ends]


def _handle(shape, look) -> list[list[float]]:
    """Half a ring at the side of the cup, as a tube; returns its slices along x."""
    out, thick, low, high = HANDLE["out"], HANDLE["thick"], HANDLE["low"], HANDLE["high"]
    root, mid, half, sides = MUG_OUTER - 0.001, (low + high) / 2, (high - low) / 2, 16
    way = [np.array([root + out * math.sin(a), 0.0, mid - half * math.cos(a)]) for a in np.linspace(0, math.pi, 25)]
    across, points, faces = np.array([0.0, 1.0, 0.0]), [], []
    for i, middle in enumerate(way):
        along = way[min(len(way) - 1, i + 1)] - way[max(0, i - 1)]
        up = np.cross(along / np.linalg.norm(along), across)
        turns = 2 * np.pi * np.arange(sides) / sides
        points += [middle + thick * (math.cos(b) * across + math.sin(b) * up) for b in turns]
    for i in range(len(way) - 1):
        ring = range(sides)
        faces += [
            (i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k)
            for k in ring
        ]
    shape.mesh("handle_seen", points, faces, look=look)
    for i in range(0, 24, 4):
        start, end = way[i], way[i + 4]
        up = np.cross((end - start) / np.linalg.norm(end - start), across)
        ends = ((-1, -1), (1, -1), (1, 1), (-1, 1))
        corners = [p + 0.9 * thick * (s * across + r * up) for p in (start, end) for s, r in ends]
        box = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        shape.mesh(f"handle{i // 4}", corners, box, solid=True)
    edges = np.linspace(MUG_OUTER, root + out + thick, 7)
    reach = [half * math.sqrt(max(1 - (max(a - root, 0.0) / out) ** 2, 0.0)) + thick for a in edges[:-1]]
    pairs = zip(edges, edges[1:], reach, strict=False)
    return [[a + MUG_AXIS[0], b + MUG_AXIS[0], -thick, thick, mid - z, mid + z] for a, b, z in pairs]


# What the scoring and the reviewers are told ----------------------------------------------------------------


def params(items: dict[str, Item]) -> dict:
    line = line_of(items)
    least = min(misses(items).values())
    return {
        "line": line,
        "water": water_of(items),
        "least_miss": round(least, 5),
        "small_raises": round(RAISES["block_small_1"], 5),
        "big_raises": round(RAISES["block_big"], 5),
        "miss_span": round(2 * line - least, 5),
        "enough_pickups": 1 + len(BLOCK_SETS[best_blocks(items)]),  # the stones, and one to spare
        "block_sizes": [[round(v, 5) for v in items[name].size] for name in BLOCKS],
    }


def named(small: int, big: int) -> str:
    texts = ["", "one small block", "both small blocks"][small], "the big one" if small and big else "the big block"
    return " and ".join(text for text in (texts[0], texts[1] if big else "") if text) or "no block"


def named_set(name: str) -> str:
    return named(*(sum(kind in block for block in BLOCK_SETS[name]) for kind in ("small", "big")))


def answer(items: dict[str, Item]) -> str:
    """What is right in a scene, for the evaluation log."""
    (best, least), (second, more) = list(misses(items).items())[:2]
    return (
        f"Right: {named_set(best)}. Both mugs together then end {1000 * least:.1f} mm off the lines. "
        f"Next best: {named_set(second)}, {1000 * more:.1f} mm."
    )


def in_words(compiled, trace) -> list[str]:
    """What the scoring saw in an episode, for people: how far both mugs together ended off the lines, what was possible and
    what is allowed, and which stones lie in the mugs."""
    parts = {"small one": ("small_1_in", "small_2_in"), "big one": ("big_in",)}
    wanted = ["miss", "off_a", "off_b", "lost_by_then", *(name for names in parts.values() for name in names)]
    wanted += ["$line", "$water", "$least_miss", *({"ext": f"level/{mug}"} for mug in ("mug_a", "mug_b"))]
    wanted += [{"x": "mug_a"}, {"ext": "in_bottle"}, {"ext": "spilled"}, "thrown_away"]
    last = {name: float(series[-1]) for name, series in compiled.series(trace, *wanted).items()}
    seen = lambda signal: last[repr(signal)]  # noqa: E731
    line, least, mm = last["$line"], last["$least_miss"], 1000.0
    left, lost = seen({"ext": "in_bottle"}), seen({"ext": "spilled"})
    said = [
        f"Both mugs together end {mm * last['miss']:.1f} mm off the lines: "
        f"{'with all of the liquid ' if lost > 0.005 else ''}{mm * least:.1f} mm was possible, "
        f"{mm * (least + CLOSE_ENOUGH):.1f} mm is allowed."
    ]

    def stands(mug: str) -> str:
        off = seen({"ext": f"level/{mug}"}) - line
        return f"{mm * abs(off):.1f} mm {'over' if off > 0 else 'under'} the line"

    sides = ("right", "left") if seen({"x": "mug_a"}) > 0 else ("left", "right")
    each = [f"in the {side} mug it stands {stands(mug)}" for side, mug in zip(sides, ("mug_a", "mug_b"), strict=True)]
    text = " and ".join(sorted(each)).replace("it stands", "the water stands", 1)
    said.append(f"{text[0].upper()}{text[1:]}.")
    rest = last["miss"] - last["off_a"] - last["off_b"]
    if rest > 0.0001:
        said.append(f"{mm * rest:.1f} mm are for liquid left in the bottle that has no room below the lines.")

    inside = [round(sum(last[name] for name in names)) for names in parts.values()]
    gap = 2 * line - last["$water"] * (1 - last["lost_by_then"])
    best = min(SUMS, key=lambda name: (round(abs(SUMS[name] - gap), 6), len(BLOCK_SETS[name])))
    here = "for the liquid that was left" if last["lost_by_then"] > 0.005 else "here"
    said.append(f"In the mugs: {named(*inside)}. The best choice {here}: {named_set(best)}.")
    said.append(f"Beside the mugs: {100 * lost:.1f}% of the liquid. Left in the bottle: {100 * left:.1f}%.")
    if last["thrown_away"] >= THROWN_AWAY:
        said.append(
            f"{100 * last['thrown_away']:.1f}% was poured onto the table on purpose, away from both mugs. So the run fails: all "
            "of the liquid has to go into the mugs."
        )
    return said


def told(compiled, trace, card) -> dict[str, str]:
    """What the page of films and its table say beside the verdict."""
    last = {name: 1000 * float(series[-1]) for name, series in compiled.series(trace, "miss", "$least_miss").items()}
    allowed = last["$least_miss"] + 1000 * CLOSE_ENOUGH
    return {"off the lines": f"{last['miss']:.1f} mm ({last['$least_miss']:.1f} possible, {allowed:.1f} allowed)"}


TITLE = "Pour"
# What a reader of the blind round is told that the things are. Names that say nothing by themselves are dealt out anew for
# every scene: a fixed order could give an order away.
NEUTRAL = {
    "mug_a": "mug 1 (clear, {width:.1f} cm wide and {depth:.1f} cm deep inside, with a red line around it {line:.1f} cm above its inner floor)",
    "mug_b": "mug 2 (like mug 1)",
    "bottle": "bottle (opaque, open at the top, with liquid in it)",
    "block_small_1": "block 1 (round, stone)",
    "block_small_2": "block 2 (round, stone)",
    "block_big": "block 3 (round, stone)",
}
ALIKE = [("block_small_1", "block_small_2", "block_big")]
