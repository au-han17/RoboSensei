"""What the design of pack claims about its scenes."""

from __future__ import annotations

from functools import lru_cache
from itertools import combinations, permutations
import math
from pathlib import Path

from kata.spec import load_spec
from task.RoboDojo.next_gen.pilots import layouts, packing, sight
from task.RoboDojo.next_gen.pilots.layouts import clear, turn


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
            for name, parts in load_spec(
                Path(__file__).resolve().parents[1] / "specs" / "pack_objects_into_box_knapsack.yml"
            )
            .signals[signal]["apart"][2]
            .items()
        }
        == layouts.OUTLINES,
        "deeper_than_the_shoe_mm": 1000 * (layouts.BOX_RIM - layouts.BOX_BASE - layouts.good("shoe").size[2]),
        "longest_to_spare_cm": 100 * (layouts.BOX_FLOOR[0] - max(item.size[0] for item in valuables)),
        "longest_over_shortest": max(i.size[0] for i in valuables) / min(i.size[0] for i in valuables),
    }


def facts(scene: dict) -> dict:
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


CLAIMS = [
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
]
SHARES = [
    (
        "car_is_farthest",
        0.0,
        0.15,
        "whoever takes the four valuable things nearest to the box is hardly ever right",
    ),
]
