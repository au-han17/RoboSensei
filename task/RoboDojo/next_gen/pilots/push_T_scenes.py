"""Lay out the 600 scenes of push T.

    python -m task.RoboDojo.next_gen.pilots.push_T_scenes places --again 24,34    # these scenes laid out anew
    python -m task.RoboDojo.next_gen.pilots.push_T_scenes order                   # so that the first ones are well mixed
    python -m task.RoboDojo.next_gen.pilots.push_T_scenes picture --again 14      # why no part decides by itself

Scene n always has the red shapes of line n of ``push_T_scenes.jsonl``. These sets of three were picked once, all together,
so that no simple habit finds the best way to deal out the blocks too often (docs/pilots/push_T_two_targets/design.md). Where
the shapes and the blocks lie is drawn until everything holds that ``lay_out`` asks for; ``claims/push_T_two_targets.py``
checks the same on the scenes in the file.
"""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
import json
import math

import numpy as np

from task.RoboDojo.next_gen.pilots.layouts import Item, Retry, clear, heading, in_sight, push_T_two_targets as P
from task.RoboDojo.next_gen.pilots.layouts.push_T_two_targets import REDS, TEES, tee

# Six places, 25 cm apart sideways and 19 cm in depth: three red shapes, two blocks, one stays free. They mirror each other,
# everything is dealt out to them at random, and either arm of a red shape can be the longer one: so neither arm of the
# robot is favoured.
PLACES = ((-0.25, -0.045), (0.0, -0.075), (0.25, -0.045), (-0.25, -0.235), (0.0, -0.265), (0.25, -0.235))
JITTER = (0.030, 0.025)
FORMS = (
    "bar_short",
    "bar_long",
    "stem_a",
    "stem_b",
    "stem_c",
)  # as in the user's notes; "stem_b": one arm longer, one shorter
WHY: Counter = Counter()


def want(fine: bool, why: str) -> None:
    if not fine:
        WHY[why] += 1
        raise Retry


def headings_apart(rng, count: int, least: float = 8.0) -> list[float]:
    """Headings modulo 90 degrees that differ from each other and from the sides of the table by ``least`` degrees."""
    spare = 90.0 - (count + 1) * least
    cuts = np.sort(rng.uniform(0, spare, count))
    return [float(v) for v in rng.permutation(cuts + least * np.arange(1, count + 1))]


def balance(item: Item, rects=None) -> np.ndarray:
    """Where a flat thing balances: the middle of its area."""
    rects = np.array(rects or P.rectangles(item))
    area = (rects[:, 1] - rects[:, 0]) * (rects[:, 3] - rects[:, 2])
    middle = [np.average((rects[:, k] + rects[:, k + 1]) / 2, weights=area) for k in (0, 2)]
    return np.array(item.pos[:2]) + item.rotation @ middle


def start_apart(items: dict[str, Item], homes: dict[str, Item]) -> float:
    """The least distance (m) from the balance point of a block to that of a red shape at the start, as the block lies or
    turned on the spot to the heading that it needs."""
    lying = [tee(name, *items[name].pos[:2], yaw) for name in TEES for yaw in (items[name].yaw, homes[name].yaw)]
    return min(math.dist(balance(block), balance(items[red], items[red].shape)) for block in lying for red in REDS)


def finger_room(block: Item, others: list[Item]) -> float:
    """How far the two fingers of the best hold stay clear of the other blocks (m). The holds are those of the scripts in
    ``acts/push_T_two_targets.py``: across the stem, or across the bar beside the stem. A finger opens 1 cm beside the block
    and is 2 cm thick."""
    length, width = block.size[:2]
    holds = [((0.18 * length, 0.0), (0.0, 1.0), width / 6)]
    holds += [((-0.375 * length, side * 0.36 * width), (1.0, 0.0), length / 8) for side in (-1, 1)]
    best = -math.inf
    for middle, along, half in holds:
        fingers = []
        for way in (-1, 1):
            at = np.array(block.pos[:2]) + block.rotation @ (np.array(middle) + way * (half + 0.015) * np.array(along))
            size = (0.03, 0.024, 0.05) if along[0] else (0.024, 0.03, 0.05)
            fingers.append(Item("finger", "", size, (*at, 0.0), block.yaw))
        best = max(best, min(clear(finger, other) for finger in fingers for other in others))
    return best


def room_for_hands(items: dict[str, Item], plan, homes: dict[str, Item]) -> float:
    """The least room of the fingers when they take a block at its start and when they let go of it at home."""
    now, least = {name: items[name] for name in TEES}, math.inf
    for name, *_ in plan:
        others = [now[other] for other in TEES if other != name]
        least = min(least, finger_room(now[name], others), finger_room(homes[name], others))
        now[name] = homes[name]
    return least


def foreign_cover(items: dict[str, Item], plan) -> float:
    """The largest share of what it can cover there that a block covers of a red shape where it does not belong, on its way
    home, whether it is turned before the way, after it or during the last piece of it."""
    most, deal = 0.0, P.best_deal(items)
    for name, points, yaw in plan:
        block = items[name]
        spin = (yaw - block.yaw + 180) % 360 - 180
        pieces = list(zip([np.array(block.pos[:2]), *points[:-1]], points, strict=True))
        for n, (start, end) in enumerate(pieces):
            for share in np.linspace(0, 1, 13):
                for turned in {0.0, 1.0, share * (n == len(pieces) - 1)}:
                    there = tee(name, *(start + share * (end - start)), block.yaw + spin * turned)
                    for red, own in zip(REDS, deal, strict=True):
                        if own != name:
                            most = max(most, P.share_covered(there, items[red]))
    return most


def lay_out(rng: np.random.Generator, row: dict, own_there: bool) -> dict[str, Item]:
    """One draw of where everything lies. ``own_there``: the block that lies across a red shape belongs there."""
    spots, slant = rng.permutation(6), headings_apart(rng, 6)

    def at(n: int) -> tuple[float, float]:
        return tuple(float(PLACES[spots[n]][axis] + rng.uniform(-JITTER[axis], JITTER[axis])) for axis in (0, 1))

    items: dict[str, Item] = {}
    for n, (red, measures, least) in enumerate(zip(REDS, row["shapes"], row["least"], strict=True)):
        parts = P.red_shape(red, measures, least, *at(n), slant[n] + 90 * int(rng.integers(4)))
        items |= {part.name: part for part in parts}
    whole = {red: items[red].whole for red in REDS}
    for one, other in combinations(whole.values(), 2):
        want(clear(one, other) >= 0.02, "red shapes too close")
    deal, homes = P.best_deal(items), P.homes(items)
    for one, other in combinations(homes.values(), 2):
        want(clear(one, other) >= 0.02, "homes too close")
    for red, name in zip(REDS, deal, strict=True):
        want(P.at_hand(*homes[name].pos[:2]), "home out of reach")
        others = [whole[other] for other in REDS if other != red]
        want(min(clear(homes[name], other) for other in others) >= 0.01, "a home reaches over another red shape")
    want(all(in_sight(item) for item in [*items.values(), *whole.values()]), "red shape out of sight")

    def heading_of(name: str, n: int) -> float:
        ways = [slant[n] + 90 * quarter for quarter in range(4)]
        return float(rng.choice([way for way in ways if 35 <= heading(way, homes[name].yaw) <= 145]))

    n = int(rng.integers(3))
    under, owner = REDS[n], deal[n]
    first = owner if own_there else str(rng.choice([name for name in TEES if name != owner]))
    rest = [str(name) for name in rng.permutation([name for name in TEES if name != first])]
    for k, name in enumerate(rest):
        items[name] = block = tee(name, *at(3 + k), heading_of(name, 3 + k))
        want(P.at_hand(*block.pos[:2]), "block out of reach")
        want(min(clear(block, red) for red in whole.values()) >= 0.015, "block too close to a red shape")
        want(in_sight(block), "block out of sight")
    want(clear(*(items[name] for name in rest)) >= 0.025, "blocks too close")
    lies, yaw = None, heading_of(first, 5)
    middle = np.array(row_middle(items[under]))
    for _ in range(40):
        angle, away = math.radians(rng.uniform(40, 140)), rng.uniform(0.04, 0.13)
        block = tee(first, *(middle + away * np.array([math.cos(angle), math.sin(angle)])), yaw)
        if not P.within_push(*block.pos[:2]) or not 0.10 <= P.covered(block, whole[under]) <= 0.35:
            continue
        # Nobody may take it for a block that has been laid there, or has arrived.
        if P.share_covered(block, items[under]) > 0.5:
            continue
        if math.dist(balance(block), balance(items[under], items[under].shape)) < 0.055:
            continue
        if min(clear(block, items[name]) for name in rest) < 0.025:
            continue
        if min(clear(block, whole[red]) for red in REDS if red != under) < 0.01:
            continue
        seen = P.edges_seen(items[under], [block])
        if min(seen.values()) < 0.006 or min(seen[edge] for edge in P.OUTER) < 0.010:
            continue
        if not own_there and clear(block, homes[owner]) > 0:
            continue  # it is in the way of the block that belongs there
        lies = block
        break
    want(lies is not None, "no place across a red shape")
    want(in_sight(lies), "block out of sight")
    items[first] = lies
    want(start_apart(items, homes) >= 0.055, "arrived before it is pushed")
    for red in REDS:
        if red != under:
            seen = P.edges_seen(items[red], [items[name] for name in TEES])
            want(min(seen.values()) >= 0.006, "edge of a red shape out of sight")
    ways = [math.dist(items[name].pos[:2], homes[name].pos[:2]) for name in TEES]
    want(max(ways) <= 0.60, "too far")
    want(min(ways) >= 0.04, "already there")
    plan = P.pushes(items)
    want(plan is not None, "no free ways")
    want(foreign_cover(items, plan) < 0.6, "a way leads right over another red shape")
    want(room_for_hands(items, plan, homes) >= 0.002, "no room for the fingers")
    from task.RoboDojo.next_gen.pilots.acts.push_T_two_targets import in_reach

    want(all(in_reach(items[name], points, yaw) for name, points, yaw in plan), "a hand cannot follow")
    return items


def row_middle(bar: P.Bar) -> tuple[float, float]:
    """Middle of the box around a whole red shape."""
    (x0, _, y0, y1), (_, x1, *_) = bar.shape
    return tuple(np.array(bar.pos[:2]) + bar.rotation @ ((x0 + x1) / 2, (y0 + y1) / 2))


def one_scene(job: tuple[int, dict, int]) -> tuple[int, dict | None, Counter]:
    """Line ``seed`` of the file, laid out anew. ``again`` counts up for another place each time."""
    seed, row, again = job
    rng = np.random.default_rng([7, seed, again])
    WHY.clear()
    for _ in range(6000):
        try:
            items = lay_out(rng, row, seed % 3 == 0)
        except Retry:
            continue
        at = {red: [*row_middle(items[red]), items[red].yaw] for red in REDS}
        at |= {name: [*items[name].pos[:2], items[name].yaw] for name in TEES}
        kept = {name: [round(x, 5), round(y, 5), round(yaw, 3)] for name, (x, y, yaw) in at.items()}
        return seed, row | {"at": kept, "again": again}, Counter(WHY)
    return seed, None, Counter(WHY)


def places(seeds: list[int], again: int) -> None:
    rows = list(P.drawn())
    with ProcessPoolExecutor(14) as pool:
        for seed, row, _ in pool.map(one_scene, [(seed, rows[seed], again) for seed in seeds]):
            if row is None:
                print(f"no place for scene {seed}")
            else:
                rows[seed] = row
    P.FILE.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    print(f"{len(seeds)} scenes laid out")


def traits(row: dict) -> tuple[bool, dict[str, float]]:
    """Whether the block that lies across a red shape belongs there, and what else tells one scene from another."""
    from task.RoboDojo.next_gen.pilots.claims import push_T_two_targets as claims

    items = {item.name: item for item in P.built(row)}
    deal, (across, under) = P.best_deal(items), P.lies_across(items)
    least = np.array([[1e4 * items[red].least[name] for red in REDS] for name in TEES])
    numbers = tuple(TEES.index(name) for name in deal)
    found = {
        f"wrong: {habit}": float(way != numbers)
        for habit, way in claims.habits([items[r].shape for r in REDS], least).items()
    }
    found |= {f"form: {form}": float(sum(shape["form"] == form for shape in row["shapes"])) for form in FORMS}
    found |= {f"across: {name}": float(name == across) for name in TEES}
    return deal[REDS.index(under)] == across, found


def in_order(rows: list[dict]) -> list[dict]:
    """The scenes in an order in which the first ten, the first fifty and so on are as mixed as all of them. In every third
    one the block across a red shape belongs there. The first ten, which are played most, have at least two red shapes with
    one arm too long and one too short, the small block across a red shape, and a scene for every habit in which it is wrong."""
    known = [traits(row) for row in rows]
    names = list(known[0][1])
    table = np.array([[found[name] for name in names] for _, found in known])
    goal = table.mean(axis=0)

    def mixed(weight: np.ndarray) -> list[int]:
        left = {own: [n for n, (belongs, _) in enumerate(known) if belongs == own] for own in (True, False)}
        order, so_far = [], np.zeros(len(names))
        while left[True] or left[False]:
            some = left[len(order) % 3 == 0] or left[True] or left[False]
            far = (weight * (so_far + table[some] - (len(order) + 1) * goal) ** 2).sum(axis=1)
            order.append(some.pop(int(far.argmin())))
            so_far += table[order[-1]]
        return order

    rare = np.array([name.startswith("wrong") and share < 0.25 for name, share in zip(names, goal, strict=True)])
    for more in (0, 1, 2, 4, 8, 16):  # the habits that are seldom wrong count more and more
        order = mixed(1.0 + more * rare)
        first = dict(zip(names, table[order[:10]].sum(axis=0), strict=True))
        wrong = [count for name, count in first.items() if name.startswith("wrong")]
        if min(wrong) >= 1 and first["form: stem_b"] >= 2 and first["across: t_small"] >= 1:
            print("the first ten:", {name: round(count) for name, count in first.items()})
            return [rows[n] for n in order]
    raise Retry("no order whose first ten are mixed as they should be")


def picture(seed: int, file) -> None:
    """Two ways to deal out the blocks of a scene, each laid as well as it goes: every block on the red shape of which one part
    is made for it, as far as that goes, and the best deal."""
    from matplotlib import pyplot as plt
    from matplotlib.patches import Rectangle

    from task.RoboDojo.next_gen.pilots.claims import push_T_two_targets as claims

    scene = {item.name: item for item in P.built(P.drawn()[seed])}
    shapes = [scene[red].shape for red in REDS]
    least = np.array([[1e4 * scene[red].least[name] for red in REDS] for name in TEES])
    parts = [claims.exact_part(shape) for shape in shapes]
    rows = {
        "Every block where a part is made for it,\nas far as that goes": claims.habits(shapes, least)[
            "by_the_exact_parts"
        ],
        "The best way to deal them out": tuple(TEES.index(name) for name in P.best_deal(scene)),
    }
    sizes, colours = [name[2:] for name in TEES], {"red": "#d62f2f", "out": "#2b4a80", "both": "#d9d9d9"}
    figure, axes = plt.subplots(2, 3, figsize=(10.5, 8.2))
    for level, (line, (title, deal)) in enumerate(zip(axes, rows.items(), strict=True)):
        for n, (axis, i) in enumerate(zip(line, deal, strict=True)):
            covered, (x, y, quarter) = P.best_place(TEES[i], shapes[n])
            block = [np.array(part) for part in P.scaled(P.T_BLOCK, (P.T_SCALE[TEES[i]],) * 2)]
            c, s = round(math.cos(math.pi / 2 * quarter)), round(math.sin(math.pi / 2 * quarter))
            laid = []
            for x0, x1, y0, y1 in block:
                ends = np.array([(x0, y0), (x1, y1)]) @ np.array([[c, s], [-s, c]]) + (x, y)
                laid.append((ends[:, 0].min(), ends[:, 0].max(), ends[:, 1].min(), ends[:, 1].max()))
            both = [
                (max(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), min(a[3], b[3])) for a in laid for b in shapes[n]
            ]
            for rects, colour in ((shapes[n], "red"), (laid, "out"), (both, "both")):
                for x0, x1, y0, y1 in rects:
                    if x1 > x0 and y1 > y0:  # the stem points down
                        axis.add_patch(
                            Rectangle(
                                (100 * y0, -100 * x1), 100 * (y1 - y0), 100 * (x1 - x0), color=colours[colour], lw=0
                            )
                        )
            red = 1e4 * (P.flat_area(shapes[n]) - covered)
            out = abs(least[i, n] - red)
            which, owner = parts[n]
            if level == 0:  # the part that is made for a block, in black
                x0, x1, y0, y1 = shapes[n][0 if which == "bar" else 1]
                corner, size = (100 * y0, -100 * x1), (100 * (y1 - y0), 100 * (x1 - x0))
                axis.add_patch(Rectangle(corner, *size, fill=False, ec="black", lw=1.6, zorder=3))
                axis.set_title(f"shape {n + 1}: the {which} of the {sizes[owner]} block", fontsize=11)
            axis.text(
                0.5,
                -0.03,
                f"{sizes[i]} block: {red:.0f} + {out:.0f} = {least[i, n]:.0f} cm²",
                ha="center",
                va="top",
                transform=axis.transAxes,
                fontsize=11,
            )
            axis.set(xlim=(-9, 9), ylim=(-14.5, 2.5), aspect="equal")
            axis.axis("off")
        total = sum(least[i, n] for n, i in enumerate(deal))
        line[0].text(
            -0.08,
            0.5,
            f"{title}:\n{total:.0f} cm² unmatched",
            rotation=90,
            ha="center",
            va="center",
            transform=line[0].transAxes,
            fontsize=11,
        )
    names = {"red": "red left showing", "out": "block sticking out", "both": "matched"}
    marks = [Rectangle((0, 0), 1, 1, color=colours[k]) for k in names] + [
        Rectangle((0, 0), 1, 1, fill=False, ec="black")
    ]
    texts = [*names.values(), "part made for a block"]
    figure.legend(marks, texts, loc="lower center", ncol=4, frameon=False)
    figure.tight_layout(rect=(0.03, 0.04, 1, 1), h_pad=3.0)
    figure.savefig(file, dpi=110)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=("places", "order", "picture"))
    parser.add_argument("--again", default="", help="only these scenes, such as 24,34; none: all of them")
    parser.add_argument("--draw", type=int, default=1, help="another number gives other places")
    parser.add_argument("--out", default="docs/pilots/push_T_two_targets/which_block_where.png", help="for picture")
    args = parser.parse_args()
    if args.what == "picture":
        return picture(int(args.again or 14), args.out)
    if args.what == "order":
        rows = in_order(list(P.drawn()))
        P.FILE.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        return
    places([int(seed) for seed in args.again.split(",")] if args.again else list(range(len(P.drawn()))), args.draw)


if __name__ == "__main__":
    main()
