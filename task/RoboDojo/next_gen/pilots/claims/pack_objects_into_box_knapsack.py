"""What the design of pack claims about its scenes."""

from __future__ import annotations

from collections.abc import Iterable
from functools import lru_cache
from itertools import combinations, permutations
import math

from task.RoboDojo.next_gen.pilots import packing, sight
from task.RoboDojo.next_gen.pilots.layouts import clear, pack_objects_into_box_knapsack as pack, turn

THE_FOUR = {"shoe", "toothbrush", "car", "hammer"}  # of the base task: they fit, but not so that they are worth more
TOO_LARGE = (  # what ``packing.py`` has searched for and must not have found in the box
    "four dearest",
    "five things worth 248.25",
    "shoe, car, hammer and power bank worth 235.25",
    "shoe, car and power bank",
    "the four of the base task worth more than the best box",
    "power bank alone",
    "hammer alone",
)


def goes_in(kind: int, names: Iterable[str]) -> bool:
    """Whether the search could lay all these things flat into the box."""
    names = {*names}
    return all((name,) not in pack.TOO_MUCH[kind] for name in names) and (
        len(names) < 3 or names in packing.go_in(kind)
    )


def in_turn(kind: int, ranking: Iterable[str]) -> tuple[str, ...]:
    """What somebody packs who goes through the things in this order and takes what still goes in beside the others."""
    chosen: tuple[str, ...] = ()
    for name in ranking:
        if goes_in(kind, (*chosen, name)):
            chosen = (*chosen, name)
    return chosen


def left_over(kind: int, big) -> tuple[str, ...]:
    """What is left if everything too long stays out, then the worthless tape, and then the biggest until the rest goes in."""
    names = [name for name in pack.VALUES if pack.VALUES[name] and goes_in(kind, [name])]
    while not goes_in(kind, names):
        names.remove(max(names, key=big))
    return (*names, "tape") if goes_in(kind, [*names, "tape"]) else tuple(names)


def spacer_first(kind: int) -> tuple[str, ...]:
    """Shoe and toothbrush, the narrowest thing that goes in with them, and then the dearest. If that thing is the hammer,
    the toy car comes after all else that has a price, for the hammer harms it."""
    pair = ("shoe", "toothbrush")
    others = sorted(
        (n for n in pack.GOODS if goes_in(kind, (*pair, n))), key=lambda name: pack.good(name, kind).size[1]
    )
    spacer = next(name for name in others if name not in pair)
    harmed = {"car"} if spacer == "hammer" else set()
    dear = sorted(pack.GOODS, key=lambda name: (not pack.VALUES[name], name in harmed, -pack.VALUES[name]))
    return in_turn(kind, (*pair, spacer, *(name for name in dear if name not in (*pair, spacer))))


@lru_cache
def habits(kind: int) -> dict[str, tuple[str, ...]]:
    """What goes in by simple rules that need no sum. None of them thinks about what harms what."""
    size = {name: pack.good(name, kind).size for name in pack.GOODS}
    dear = sorted(pack.GOODS, key=lambda name: -pack.VALUES[name])  # the tape comes last
    ways = {}
    for what, big in {
        "floor": lambda name: size[name][0] * size[name][1],
        "width": lambda name: size[name][1],
        "length": lambda name: size[name][0],
        "volume": lambda name: math.prod(size[name]),
    }.items():
        by_size = sorted(pack.GOODS, key=big)
        ways[f"leaves the two biggest out, by {what}"] = tuple(by_size[:4])
        ways[f"leaves out what is too long, the tape and then the biggest, by {what}"] = left_over(kind, big)
        ways[f"smallest first, by {what}"] = in_turn(kind, by_size)
        ways[f"biggest first, by {what}"] = in_turn(kind, by_size[::-1])
        ways[f"{MOST_PRICE}, by {what}"] = in_turn(kind, sorted(dear, key=lambda n, big=big: -pack.VALUES[n] / big(n)))
    fours = [names for names in combinations(pack.GOODS, 4) if goes_in(kind, names)]
    ways["the four that fill the floor best"] = max(fours, key=lambda f: sum(size[n][0] * size[n][1] for n in f))
    ways["leaves the two cheapest out"] = tuple(dear[:4])
    ways["dearest first"] = in_turn(kind, dear[:-1])
    ways[DEAREST_FIRST] = in_turn(kind, dear)
    ways[SPACER_FIRST] = spacer_first(kind)
    for name in ("shoe", "car", "hammer"):
        ways[f"without the {name}, dearest first"] = in_turn(kind, [other for other in dear if other != name])
    for one in pack.KINDS:
        best = pack.best_of(one)[1]
        ways[f"always the best box of kind {one}"] = best if goes_in(kind, best) else ()
    return ways


def orders(row: tuple[str, ...]) -> dict[str, list[tuple[str, ...]]]:
    """The orders that simple rules leave open for these things."""

    def off(order, a: str, b: str) -> int:
        return abs(order.index(a) - order.index(b)) if {a, b} <= {*order} else 0

    def furthest(some):
        return [
            order
            for order in some
            if off(order, "shoe", "toothbrush") == max(off(o, "shoe", "toothbrush") for o in some)
        ]

    def shielded(order) -> bool:
        if not {"hammer", "car", "shoe"} <= {*order}:
            return True
        return off(order, "hammer", "shoe") + off(order, "shoe", "car") == off(order, "hammer", "car")

    every = list(permutations(row))
    walls = furthest(every)
    return {
        "in any order": every,
        "shoe and toothbrush at opposite walls": walls,
        "opposite walls, and hammer and toy car not side by side if that goes": [
            order for order in walls if off(order, "hammer", "car") != 1
        ]
        or walls,
        SHIELDED: furthest([order for order in every if shielded(order)]),
    }


DEAREST_FIRST = "dearest first, and the tape if it still goes in"
MOST_PRICE = "the most price for its size first, and the tape if it still goes in"
SPACER_FIRST = (
    "shoe, toothbrush, the narrowest thing that goes in with them, and then the dearest that the hammer does not harm"
)
SHIELDED = "the shoe between hammer and toy car, then shoe and toothbrush as far apart as goes"


@lru_cache(1)
def right_by_habit() -> dict[tuple[str, str], dict[int, float]]:
    """How often each way to choose with each way to order ends with the best box, for each kind of scenes."""
    found: dict = {}
    for kind in pack.KINDS:
        for way, load in habits(kind).items():
            for how, some in orders(load).items():
                right = [pack.arrives(order) == pack.best_of(kind)[0] for order in some if goes_in(kind, load)]
                found.setdefault((way, how), {})[kind] = sum(right) / max(len(right), 1)
    return found


def most_often(wanted) -> float:
    """In what share of all scenes the most successful of the rules is right for which ``wanted(way, order)`` holds."""
    return max(sum(kinds.values()) / len(kinds) for rule, kinds in right_by_habit().items() if wanted(*rule))


def held_wide(kind: int, name: str) -> float:
    """How wide a thing is at its middle, where the fingers hold it."""
    parts = packing.slabs(kind, name)
    there = parts[(parts[:, 0] < 0.01) & (parts[:, 1] > -0.01)]
    return float(there[:, 3].max() - there[:, 2].min())


@lru_cache
def load_facts(kind: int) -> dict:
    """What holds in every scene of a kind, because the things and the box are the same in all of them."""
    edge, (best, load) = packing.EDGE, pack.best_of(kind)
    things = pack.goods(kind)
    lacks = lambda label: 1000 * (packing.needs(kind, label) - edge)  # noqa: E731
    flat = lambda label: 1000 * (packing.needs(kind, label, raised=False) - edge)  # noqa: E731
    must_not = [label for label in TOO_LARGE if any(n.startswith(f"kind {kind}: {label}") for n in packing.searched())]
    sets = [{*names} for count in range(1, len(pack.GOODS) + 1) for names in combinations(pack.GOODS, count)]
    dearer = [names for names in sets if pack.worth((*names,), lambda a, b, names=names: names - {a, b}) > best]
    covered = [{*names} for names in pack.TOO_MUCH[kind]]
    orders = [order for order in permutations(load) if pack.arrives(order) == best]
    rows = {order: [row for wall in (1, -1) if (row := packing.row(kind, order, wall))] for order in orders}
    # What has to lie between shoe and toothbrush: one thing in the second kind of scenes, two in the others.
    needed = pack.ROOM[0 if kind == 2 else 1]

    def apart_mm(row: dict) -> float:
        """How near shoe and toothbrush come to each other."""
        return 1000 * packing.apart(kind, *((n, *row[n][:2], math.radians(row[n][2])) for n in ("shoe", "toothbrush")))

    def spare_cm(row: dict) -> float:
        across = [edge_ for n, (_, y, t) in row.items() for edge_ in (y + packing.slabs(kind, n, t)[:, 2:4]).ravel()]
        return 100 * (edge - (max(across) - min(across)))

    lengths = sorted(item.size[0] for item in things.values())
    return {
        "kind": kind,
        "worth_more_than_next": best - pack.next_best(kind)[0],
        "wrongly_listed": sum(
            goes_in(kind, names) == any({*much} <= names for much in (*pack.TOO_MUCH[kind], *pack.NOR_THESE[kind]))
            for names in sets
            if max(map(pack.arrives, permutations(names))) >= pack.next_best(kind)[0]
        ),
        "right_orders": len(orders),
        "not_searched": sum(names != THE_FOUR and not any(much <= names for much in covered) for names in dearer),
        "dearest_mm": flat("power bank alone" if kind == 2 else "four dearest"),
        "does_not_fit_mm": min(map(flat, must_not)),
        "nor_raised_mm": min(map(lacks, must_not)),
        "best_to_spare_cm": -lacks("best box") / 10,
        "for_the_fingers_cm": min(max(map(spare_cm, ways), default=0.0) for ways in rows.values()),
        "apart_to_spare_mm": min(apart_mm(row) for ways in rows.values() for row in ways) - 1000 * needed,
        "deeper_than_the_shoe_mm": 1000 * (pack.BOX_RIM - pack.BOX_BASE - things["shoe"].size[2]),
        "off_the_edges_cm": 100 * min(abs(length - side) for length in lengths for side in pack.BOX_FLOOR),
        "lengths_apart_cm": 100 * max(min(b - a, c - b) for a, b, c in combinations(lengths, 3)),
        "between_fingers_cm": 100 * max(held_wide(kind, name) for name in load if name != "hammer"),
        "lowest_mm": 1000 * min(0.0133 * pack.stretched(things["hammer"])[2], *(i.size[2] for i in things.values())),
    }


def facts(scene: dict) -> dict:
    box, goods = scene["box"], [scene[name] for name in pack.GOODS]
    kind = pack.kind_of(scene)
    best = pack.best_of(kind)[1]
    nearest = sorted(goods, key=lambda item: clear(box, item))[: len(best)]
    return load_facts(kind) | {
        "without_the_biggest": most_often(lambda way, _: way.startswith("leaves the two")),
        "opposite_walls": most_often(lambda way, order: "walls" in order and way != SPACER_FIRST),
        "other_habits": most_often(
            lambda way, order: (
                (way, order) != (DEAREST_FIRST, SHIELDED) and not way.startswith((MOST_PRICE, SPACER_FIRST))
            )
        ),
        "dearest_first": most_often(lambda way, order: (way, order) == (DEAREST_FIRST, SHIELDED)),
        "spacer_first": most_often(lambda way, order: (way, order) == (SPACER_FIRST, SHIELDED)),
        "price_for_size": most_often(lambda way, _: way.startswith(MOST_PRICE)),
        "a_wrong_one_is_nearer": any(
            pack.nearer(box, scene[out], scene[into]) for out in pack.GOODS if out not in best for into in best
        ),
        "nearest_are_best": {item.name for item in nearest} == {*best},
        "first_kind": kind == 1,
        "second_kind": kind == 2,
        "third_kind": kind == 3,
        "same_side": (scene["shoe"].pos[0] < 0) == (scene["toothbrush"].pos[0] < 0),
        "apart_deg": min(turn(a.yaw, b.yaw) for a, b in combinations([box, *goods], 2)),
        "to_table_deg": min(turn(item.yaw) for item in [box, *goods]),
        "clearance_cm": 100 * min(clear(a, b) for a, b in combinations([box, *goods], 2)),
        "steel_seen": max(sight.shown(scene["hammer"], beyond=0.25).values()),
        "x_reach_cm": 100 * max(abs(item.pos[0]) for item in goods),
        "y_far_cm": 100 * max(float(item.corners[:, 1].max()) for item in goods),
    }


CLAIMS = [
    ("worth_more_than_next", ">=", 4.75, "the best box is worth at least 4.75 more than any other that fits"),
    (
        "wrongly_listed",
        "<=",
        0,
        "and the search agrees which things fit, of all that could be worth as much as the next one",
    ),
    ("right_orders", "<=", 4, "and only in 4 of the 24 orders of its things, 2 and their mirror images"),
    ("dearest_mm", ">=", 1000 * packing.SPARE, "the four dearest need a larger box, however they lie"),
    (
        "does_not_fit_mm",
        ">=",
        5.0,
        "and so does all else that would be worth more, by ten times what a hand misses a place by at worst",
    ),
    ("nor_raised_mm", ">=", 5.0, "even if single things are raised as far as still counts as flat"),
    ("not_searched", "<=", 0, "and these are all sets of things that could be worth more, however they lie"),
    ("best_to_spare_cm", ">=", 1.5, "the best things would fit into a much smaller box"),
    ("for_the_fingers_cm", ">=", 1.1, "and side by side they leave room for the fingers, in every right order"),
    ("apart_to_spare_mm", ">=", 5.0, "shoe and toothbrush are further apart in them than the scoring asks for"),
    ("off_the_edges_cm", ">=", 1.5, "no length is within 1.5 cm of an edge of the box"),
    ("lengths_apart_cm", ">=", 1.99, "and at least three lengths differ by 2 cm or more from each other"),
    (
        "between_fingers_cm",
        "<=",
        8.3,
        "whatever belongs into the box leaves the hand, which opens 8.8 cm, 2.5 mm on each side",
    ),
    ("lowest_mm", ">=", 11.0, "whatever lies on another thing sticks up by more than the 1 cm that counts as flat"),
    ("deeper_than_the_shoe_mm", ">=", 1.0, "the box is as deep as the shoe is high"),
    ("without_the_biggest", "<=", 0, "who leaves out the two biggest or the two cheapest things is never right"),
    (
        "opposite_walls",
        "<=",
        0.34,
        "with shoe and toothbrush at opposite walls no other way to choose is right in more than a third",
    ),
    ("other_habits", "<=", 0.67, "nor in any other order in more than two thirds of the scenes"),
    (
        "dearest_first",
        "<=",
        0.67,
        "not even the dearest first, then the tape, the shoe between hammer and toy car. The three best boxes make that right in two kinds",
    ),
    ("price_for_size", "<=", 0.67, "nor does it help more to divide the prices by floor, width, length or volume"),
    (
        "spacer_first",
        ">=",
        1,
        "only who has thought about what harms what needs no sum: shoe and toothbrush, the narrowest thing that goes in with them, then the dearest that the hammer does not harm, the shoe between hammer and toy car",
    ),
    (
        "a_wrong_one_is_nearer",
        ">=",
        1,
        "a thing that stays out lies nearer to the box than one that goes in, by 2 cm at the edges and 3 cm at the middles",
    ),
    ("apart_deg", ">=", 4.99, "nothing is parallel to anything else"),
    ("to_table_deg", ">=", 4.99, "nor to the table"),
    ("clearance_cm", ">=", 2.49, "fingers fit between any two things"),
    ("steel_seen", ">=", 0.7, "a camera shows the head of the hammer, so it can be seen that it is steel"),
    ("x_reach_cm", "<=", 45.0, "everything lies in the range of pack_objects_into_box, left to right"),
    ("y_far_cm", "<=", 20.0, "and the back of the table stays empty"),
]
SHARES = [
    ("first_kind", 0.25, 0.42, "a third of the scenes are of the first kind"),
    ("second_kind", 0.25, 0.42, "a third of the second"),
    ("third_kind", 0.25, 0.42, "and a third of the third"),
    ("nearest_are_best", 0.0, 0.10, "whoever takes the four things nearest to the box is hardly ever right"),
    ("same_side", 0.25, 0.55, "shoe and toothbrush may lie on the same side, where one hand is tempted to take both"),
]
