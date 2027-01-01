"""Where the bowls, the mats and the dolls start, and what has to be carried where.

There are three kinds of scenes. In all of them one bowl is in reach of the left arm only and one of the right arm only, a
doll stands in the big bowl and one in the medium bowl, and one sees that the dolls on the mats are out of order. In the
third kind the tallest doll stands beside the small bowl, in the notch next to the big one, and no hand gets hold of that
bowl before the doll is gone.
"""

from __future__ import annotations

from itertools import combinations, permutations, product
import math

import numpy as np

from task.RoboDojo.next_gen.pilots.layouts import (
    FRAMES,
    Item,
    clear,
    draw,
    either_way,
    in_sight,
    lying,
    need,
    turn,
)
from task.RoboDojo.next_gen.pilots.layouts._stack_bowls_with_blockers_ways import shares

BIG, MEDIUM, SMALL = "bowl_big", "bowl_medium", "bowl_small"
BOWL_ASSET = {BIG: "Rigid/bowl/11", MEDIUM: "Rigid/bowl/2", SMALL: "Rigid/bowl/1"}
BOWL_FLOOR = {BIG: 0.0166, MEDIUM: 0.0065, SMALL: 0.0065}  # inner floor above the underside
# As if of one material, 1.3 to 1.5 g for each cm3 of the wall: that is 432, 118 and 73 cm3, measured on the meshes.
BOWL_MASS = {BIG: 0.57, MEDIUM: 0.18, SMALL: 0.11}
DOLL_HEIGHT = (0.105, 0.093, 0.0825, 0.073, 0.065)  # tallest first: neighbours differ by 12 to 13 percent
DOLL_MASS = 0.05  # as in sort_nesting_dolls_by_size
# How high the foot of each doll, tallest first, stands above the underside of the bowl. Measured on the meshes: the wall
# starts to rise 18 mm from the middle, and the feet have radii of 28 to 18 mm. A doll that starts lower is inside the
# wall, and the simulator throws it out; at some headings it tipped over.
DOLL_STANDS = {
    BIG: (0.0178, 0.0172, 0.0168, 0.0167, 0.0167),
    MEDIUM: (0.0078, 0.0072, 0.0066, 0.0065, 0.0065),
}
DOLL_DROP = 0.0003  # above that at the start; from 1 mm one of 18 dolls fell over, from 0.5 mm none
# Degrees between the headings of the tallest doll and the medium bowl. At 136 it tips over by itself, every time; 2 to
# either side it stands, and so it does at every tenth degree of the circle, in both bowls (``settle.py``).
DOLL_FALLS, DOLL_KEEPS_OFF = 136, 5
ON_MATS = ("doll_row0", "doll_row1", "doll_row2")  # the last one may stand beside the small bowl
IN_BOWLS = {"doll_in_big": BIG, "doll_in_medium": MEDIUM}
DOLLS = (*ON_MATS, *IN_BOWLS)
MAT_PITCH, MAT_HEIGHT = 0.11, 0.005
# One bowl stands where only the left arm gets to it, one where only the right arm does, and one between them in front
# of the row, or beside the first. A stretched arm with a level hand reaches 0.772 m, the nearest rim of an outer bowl
# is 0.79 m or more from the other arm. The outer places, to either side, are drawn each on its own and are no mirror images.
OUTER, MIDDLE = ((0.43, 0.54), (-0.10, 0.10)), (0.0, -0.25)
NOT_MIRRORED = 0.03
OUT_OF_REACH = 0.79
CARRY = 0.62  # as far as a hand reaches that is tilted by 30 degrees
FAR_CARRY = 0.68  # the doll beside the bowl may go to the far end of the row, with a hand tilted by 45 to 50 degrees

# The kinds of scenes and their shares. The big bowl stands on one side, or in the middle in the second kind.
MEDIUM_BETWEEN, BIG_BETWEEN, SIDE_BY_SIDE = "medium between", "big between", "side by side"
KINDS = {MEDIUM_BETWEEN: 0.30, BIG_BETWEEN: 0.30, SIDE_BY_SIDE: 0.40}
# The notch: how far the small bowl is from the foot of its arm, how far that way is turned outward (degrees), where the
# big bowl and the tallest doll stand as seen from the small bowl (degrees off the way to the arm, on either side of it),
# and the gaps between their rims.
FAR, OUTWARD = (0.665, 0.675), (14, 26)
BIG_AT, DOLL_AT = (34, 39), (28, 33)
BIG_GAP, DOLL_GAP = (0.004, 0.006), (0.002, 0.003)


def kind_for(share: float) -> tuple[str, float | None]:
    """The kind of a scene and the side of the big bowl (-1 left, 1 right, None between the arms), for the number that
    spreads scenes evenly over the kinds. Within a kind the sides change four times, so ten seeds in a row have both."""
    first = 0.0
    for kind, width in KINDS.items():
        if share < first + width or kind == SIDE_BY_SIDE:
            return kind, None if kind == BIG_BETWEEN else (-1.0, 1.0)[int(4 * (share - first) / width) % 2]
        first += width
    raise ValueError(share)


def kind_of(items: dict[str, Item]) -> str:
    if items["doll_row2"].on == "table":
        return SIDE_BY_SIDE
    return BIG_BETWEEN if only_arm(items[BIG]) is None else MEDIUM_BETWEEN


# The row of dolls: a doll is its rank, 0 for the tallest, and a row says which one stands on which mat -----------------


def _goals() -> tuple[dict, dict]:
    """The two complete rows in order of height."""
    return {rank: rank for rank in range(5)}, {rank: 4 - rank for rank in range(5)}


def _rings(at: dict, goal: dict) -> int:
    """Rings of dolls that stand on each other's mats. Each takes one grasp more, to set one of them aside."""
    who, seen, found = {mat: doll for doll, mat in at.items()}, set(), 0
    for doll in at:
        path, here = [], doll
        while here is not None and here not in seen and here not in path:
            path.append(here)
            here = who.get(goal[here]) if goal[here] != at[here] else None
        found += here is not None and here in path
        seen |= set(path)
    return found


def _monotone(at: dict) -> bool:
    order = [doll for _, doll in sorted((mat, doll) for doll, mat in at.items())]
    return order in (sorted(order), sorted(order)[::-1])


def starts(count: int, ranks=range(5), most: int = 2) -> list[tuple[tuple, tuple]]:
    """Dolls (by rank) on mats at the start, never in order: no complete row leaves all of them where they are, and three
    dolls neither rise nor fall along the row. One or two of them have to move, and none has to be set aside on the way,
    not in either direction that moves the fewest, for ``own_mats`` may take any of those."""
    found = []
    for dolls, mats in product(combinations(ranks, count), permutations(range(5), count)):
        at = dict(zip(dolls, mats, strict=True))
        wrong = [sum(goal[doll] != mat for doll, mat in at.items()) for goal in _goals()]
        if (count == 3 and _monotone(at)) or not 1 <= min(wrong) <= most:
            continue
        if any(n == min(wrong) and _rings(at, goal) for n, goal in zip(wrong, _goals(), strict=True)):
            continue
        found.append((dolls, mats))
    return found


STARTS = {3: starts(3), 2: starts(2, range(1, 5))}  # with the tallest beside the bowl, two of the others are on mats


def cramped(dolls: tuple, mats: tuple) -> bool:
    """Between two dolls there are fewer mats than dolls that belong there. Two dolls always rise or fall along the row, so
    this is how one sees that they are out of order. It holds for 30 of the 98 ways in ``STARTS``."""
    return abs(mats[0] - mats[1]) < abs(dolls[0] - dolls[1])


# The scene ------------------------------------------------------------------------------------------------------------


def turned(vector, degrees: float) -> np.ndarray:
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return np.array([c * vector[0] - s * vector[1], s * vector[0] + c * vector[1]])


def scene(rng: np.random.Generator, share: float) -> list[Item]:
    """The row is mirrored for half of the seeds, so it falls from left to right or from right to left once it is sorted."""
    kind, where = kind_for(share)
    side, lean = float(rng.choice([-1.0, 1.0])), math.radians(either_way(rng, 4, 9))
    centre = np.array([rng.uniform(-0.02, 0.02), rng.uniform(-0.04, -0.02)])
    along = side * np.array([math.cos(lean), side * math.sin(lean)])

    def mat(index: int) -> Item:
        x, y = centre + (index - 2) * MAT_PITCH * along
        yaw = math.degrees(lean) + either_way(rng, 5, 20)
        need(turn(yaw) >= 3)
        return lying(f"mat{index}", "Geometry/cube_cushion/1", (x, y), yaw)

    mats = [draw(lambda index=index: mat(index)) for index in range(5)]

    def doll(name: str, rank: int, pos, on: str = "table") -> Item:
        asset = f"Rigid/matryoshka_dolls/{rank}"
        scale = (round(DOLL_HEIGHT[rank] / FRAMES[asset]["size"][2], 6),) * 3
        return lying(name, asset, pos, rng.uniform(0, 360), scale=scale, outline="disc", on=on, mass=DOLL_MASS)

    def bowl(name: str, spot) -> Item:
        return lying(name, BOWL_ASSET[name], spot, rng.uniform(0, 360), outline="disc", mass=BOWL_MASS[name])

    def outer(s: float) -> tuple[float, float]:
        return s * rng.uniform(*OUTER[0]), rng.uniform(*OUTER[1])

    def three() -> tuple[list[Item], np.ndarray | None]:
        """The bowls, and in the notch the place of the doll beside the small one."""
        middle, beside = (MIDDLE[0] + rng.uniform(-0.05, 0.05), MIDDLE[1] + rng.uniform(-0.02, 0.02)), None
        if kind == MEDIUM_BETWEEN:
            found, arms = (
                [bowl(BIG, outer(where)), bowl(MEDIUM, middle), bowl(SMALL, outer(-where))],
                (
                    where,
                    None,
                    -where,
                ),
            )
        elif kind == BIG_BETWEEN:
            s = float(rng.choice([-1.0, 1.0]))
            found, arms = [bowl(BIG, middle), bowl(MEDIUM, outer(s)), bowl(SMALL, outer(-s))], (None, s, -s)
        else:
            away = math.radians(rng.uniform(*OUTWARD))
            out = np.array([where * math.sin(away), math.cos(away)])  # from the foot of the arm to the small bowl
            spot = np.array([0.30 * where, -0.45]) + rng.uniform(*FAR) * out
            hand = float(rng.choice([-1.0, 1.0]))  # whether the big bowl stands on the outer or on the inner side
            small = bowl(SMALL, spot)
            rim, wide = small.size[0] / 2, doll("", 0, (0, 0)).size[0] / 2
            apart = rim + FRAMES[BOWL_ASSET[BIG]]["size"][0] / 2 + rng.uniform(*BIG_GAP)
            big = bowl(BIG, spot + apart * turned(-out, hand * rng.uniform(*BIG_AT)))
            beside = spot + (rim + wide + rng.uniform(*DOLL_GAP)) * turned(-out, -hand * rng.uniform(*DOLL_AT))
            found, arms = [big, bowl(MEDIUM, outer(-where)), small], (where, -where, where)
        need(all(clear(a, b) >= 0.035 for a in found for b in mats))
        need(all(only_arm(a) == SIDE[s] for a, s in zip(found, arms, strict=True)))
        need(kind == SIDE_BY_SIDE or all(clear(a, b) >= 0.035 for a, b in combinations(found, 2)))
        need(mirrored(found) >= NOT_MIRRORED)
        need(all(in_sight(a) for a in found))
        return found, beside

    stack, beside = draw(three)
    plans = STARTS[2 if kind == SIDE_BY_SIDE else 3]
    standing, places = plans[rng.integers(len(plans))]
    row = [
        doll(name, rank, (*mats[place].pos[:2], MAT_HEIGHT), f"mat{place}")
        for name, rank, place in zip(ON_MATS, standing, places, strict=False)
    ]
    if kind == SIDE_BY_SIDE:
        row.append(doll("doll_row2", 0, (*beside, 0.0)))
    here = {0, *standing} if kind == SIDE_BY_SIDE else set(standing)
    loose = rng.permutation([rank for rank in range(5) if rank not in here]).tolist()
    held = []
    for (name, below), rank in zip(IN_BOWLS.items(), loose, strict=True):
        under = next(b for b in stack if b.name == below)

        def inside(name=name, rank=rank, below=below, under=under) -> Item:
            item = doll(name, rank, (*under.pos[:2], round(DOLL_STANDS[below][rank] + DOLL_DROP, 4)), below)
            off = abs((item.yaw - under.yaw - DOLL_FALLS + 180) % 360 - 180)
            need((rank, below) != (0, MEDIUM) or off >= DOLL_KEEPS_OFF)
            return item

        held.append(draw(inside))
    items = {item.name: item for item in [*mats, *row, *stack, *held]}
    need(all(in_sight(item) for item in items.values()))
    for name in to_move(items):
        need(one_arm(*way_of(items, name)) <= (FAR_CARRY if items[name].on == "table" else CARRY))
    # Comes last, so that a scene that was drawn before there was this condition, and meets it, is still the same.
    need(kind != SIDE_BY_SIDE or cramped(standing, places))
    return list(items.values())


SIDE = {-1.0: "left", 1.0: "right", None: None}


def mirrored(three: list[Item]) -> float:
    """How far the bowl on one side is from the mirror image of the nearest one on the other side."""
    left, right = ([item.pos for item in three if s * item.pos[0] > 0.2] for s in (-1, 1))
    return min(math.hypot(a[0] + b[0], a[1] - b[1]) for a, b in product(left, right))


def only_arm(bowl: Item) -> str | None:
    """The one arm that can get to a bowl, or None if both can take it. In between nothing is allowed."""
    rim = {}
    for arm, x in (("left", -0.3), ("right", 0.3)):
        rim[arm] = math.hypot(bowl.pos[0] - x, bowl.pos[1] + 0.45) - max(bowl.size[:2]) / 2
    if max(rim.values()) <= CARRY - 0.10:
        return None
    need(max(rim.values()) >= OUT_OF_REACH)
    return min(rim, key=rim.get)


def arm_at(item: Item) -> str:
    return "left" if item.pos[0] < 0 else "right"


def one_arm(*places: Item) -> float:
    """How far the better placed arm has to reach to get to all of these places."""
    return min(max(math.hypot(at.pos[0] - x, at.pos[1] + 0.45) for at in places) for x in (-0.3, 0.3))


# What has to move -----------------------------------------------------------------------------------------------------


def own_mats(items: dict[str, Item]) -> dict[str, int]:
    """The mat of every doll in the complete row, for a direction in which the fewest dolls have to move."""
    ranks = {name: rank for rank, name in enumerate(sorted(DOLLS, key=lambda name: -items[name].size[2]))}
    ways = [ranks, {name: 4 - rank for name, rank in ranks.items()}]
    return max(ways, key=lambda way: sum(items[name].on == f"mat{way[name]}" for name in ON_MATS))


def to_shift(items: dict[str, Item]) -> list[str]:
    """The dolls outside the bowls that are not on their mat: those of the row that are in the way, and one beside a bowl."""
    return [name for name, mat in own_mats(items).items() if name in ON_MATS and items[name].on != f"mat{mat}"]


def to_move(items: dict[str, Item], first=()) -> list[str]:
    """All dolls that have to move, in an order in which each one finds its mat free. Those in ``first`` go first where
    they can; otherwise the dolls outside the bowls do."""
    own = own_mats(items)
    at = {name: items[name].on for name in own}
    left, order = [*first, *(n for n in (*to_shift(items), *IN_BOWLS) if n not in first)], []
    while left:
        taken = {on for on in at.values()}
        name = next(n for n in left if f"mat{own[n]}" not in taken - {at[n]})
        at[name] = f"mat{own[name]}"
        order.append(name)
        left.remove(name)
    return order


def way_of(items: dict[str, Item], name: str) -> tuple[Item, Item]:
    """From where to where a doll goes: its bowl, its mat or its place on the table, and its mat in the row."""
    return items.get(items[name].on, items[name]), items[f"mat{own_mats(items)[name]}"]


def turned_row(items: dict[str, Item]) -> list[tuple[str, int | None]]:
    """The fewest moves that sort the row the other way round: which doll goes to which mat, or (None) is put aside."""
    goal = {name: 4 - mat for name, mat in own_mats(items).items()}
    at = {name: int(items[name].on[3:]) if items[name].on.startswith("mat") else None for name in goal}
    moves = []
    while wrong := [name for name in goal if at[name] != goal[name]]:
        free = [name for name in wrong if goal[name] not in at.values()]
        name = free[0] if free else next(name for name in wrong if at[name] is not None)
        at[name] = goal[name] if free else None
        moves.append((name, at[name]))
    return moves


def fewest_grasps(items: dict[str, Item]) -> int:
    """One for each doll that has to move, and two for the bowls. Side by side the medium bowl has to change hands on its
    way to the big one, which takes one more."""
    return len(to_move(items)) + (3 if kind_of(items) == SIDE_BY_SIDE else 2)


def params(items: dict[str, Item]) -> dict:
    own, (moved, on_another) = own_mats(items), shares(items, BOWL_MASS)
    return {
        "own_mats": {name: [f"slot{mat}"] for name, mat in own.items()},
        "turned_mats": {name: [f"slot{4 - mat}"] for name, mat in own.items()},
        "fewest_grasps": fewest_grasps(items),
        "share_if_moved": moved,
        "share_if_on_another": on_another,
    }


def answer(items: dict[str, Item]) -> str:
    """What is right in a scene, for the evaluation log."""
    where = {-1: "on the left", 0: "in the middle", 1: "on the right"}
    base = where[int(np.sign(round(items[BIG].pos[0], 1)))]
    height = {name: rank + 1 for rank, name in enumerate(sorted(DOLLS, key=lambda name: -items[name].size[2]))}
    moved = sorted(height[name] for name in to_shift(items) if items[name].on.startswith("mat"))
    over = {MEDIUM_BETWEEN: "the small bowl has", SIDE_BY_SIDE: "the medium bowl has"}.get(kind_of(items))
    beside = " The tallest doll blocks the small bowl." if kind_of(items) == SIDE_BY_SIDE else ""
    return (
        f"The big bowl stands {base} and is the base; {over or 'no bowl has'} to change hands.{beside} "
        f"Of the dolls on the mats, {'number' if len(moved) == 1 else 'numbers'} {' and '.join(map(str, moved))} by height "
        f"{'has' if len(moved) == 1 else 'have'} to move, too."
    )


TITLE = "Bowls"
# What a reader of the blind round is told that the things are. Names that say nothing by themselves are dealt out anew for
# every scene: a fixed order could give an order away.
NEUTRAL = {
    **{f"mat{i}": f"mat {i + 1} (thin, fixed to the table)" for i in range(5)},
    "doll_row0": "doll a",
    "doll_row1": "doll b",
    "doll_row2": "doll c",
    "doll_in_big": "doll d",
    "doll_in_medium": "doll e",
    BIG: "bowl p",
    MEDIUM: "bowl q",
    SMALL: "bowl r",
}
ALIKE = [DOLLS, (BIG, MEDIUM, SMALL)]


def in_words(compiled, trace) -> list[str]:
    """What the scoring saw in an episode, for people who do not know its rules: the stack, the row, what it took, and what
    the run would get under the rules between which the user still has to choose."""
    names = (
        "n_steady",
        "n_on_dolls",
        "n_on_mats",
        "n_standing",
        "in_own_place",
        "in_turned_place",
        "retracted",
        "grasps",
    )
    names += ("passes", "leaning", "ever_on_a_doll", "only_the_order_is_wrong", "points_if_any_row")
    names += ("base_stayed", "base_was_off", "base_was_lifted", "big_on_another", "points_for_moving_it")
    names += ("points_if_moving_cost_all", "points_if_moving_failed_it")
    found = compiled.probe(trace, names)
    bowls = [name for name in (BIG, MEDIUM, SMALL) if trace.pos[name][-1, 2] < -0.10]
    dolls = int(sum(trace.pos[name][-1, 2] < -0.10 for name in DOLLS))
    said = [_stack_in_words(trace, round(found["n_steady"]), found["n_on_dolls"] > 0), _row_in_words(found, dolls)]
    if bowls or dolls:
        word = {BIG: "the big bowl", MEDIUM: "the medium bowl", SMALL: "the small bowl"}
        gone = [word[name] for name in bowls] + (
            [f"{('one', 'two', 'three', 'four', 'five')[dolls - 1]} of the dolls"] if dolls else []
        )
        text = " and ".join([", ".join(gone[:-1]), gone[-1]] if gone[1:] else gone)
        said.append(
            f"{text[0].upper()}{text[1:]} fell off the table and lie{'s' * (len(bowls) + dolls == 1)} on the floor."
        )
    if found["retracted"] < 1:
        said.append("At least one hand was not drawn back at the end.")
    if found["only_the_order_is_wrong"]:
        points = found["points_if_any_row"]
        said.append(
            f"Only that fails the run. If any row of the five counted as order, it would get {points:.0f} points."
        )
    elif not found["passes"]:
        said.append("To pass, all three bowls have to be stacked, the dolls in order and both hands back.")
    if not found["passes"]:
        return said
    free = round(trace.params["fewest_grasps"]) + 1
    enough = f"{free - 1} are enough, and " if found["grasps"] > free else ""
    said.append(f"It took {found['grasps']:.0f} grasps; {enough}up to {free} cost nothing.")
    if found["ever_on_a_doll"]:
        said.append("On the way a bowl was let go on top of a doll.")
    leans = compiled.series(trace, *compiled.spec.signals["leaning"]["cummax"]["max"]).values()  # dolls, bowls
    for what, lean in zip(("doll", "bowl"), (float(np.max(series)) for series in leans), strict=True):
        if lean > 0.5:
            said.append(
                f"On the way a {what} tipped by {math.degrees(lean):.0f} degrees without a hand; up to 29 cost nothing."
            )
    if found["base_stayed"] < 1:
        how = f"moved by {100 * found['base_was_off']:.1f} cm; up to 2 cm are free"
        if found["base_was_lifted"]:
            how = "lifted onto another one" if found["big_on_another"] else "lifted off the table"
        said += [
            f"The big bowl was {how}. That cost {found['points_for_moving_it']:.1f} points.",
            f"If moving it cost all of economy, this run would get {found['points_if_moving_cost_all']:.0f} points; "
            f"if it failed the run, {found['points_if_moving_failed_it']:.0f}.",
        ]
    return said


def _stack_in_words(trace, steady: int, on_a_doll: bool) -> str:
    at = {name: np.asarray(trace.pos[name])[-1] for name in BOWL_ASSET}
    word = {BIG: "big", MEDIUM: "medium", SMALL: "small"}
    lowest = min(at, key=lambda name: at[name][2])
    leans = {}
    for name in at:
        _, x, y, _ = np.asarray(trace.quat[name])[-1]
        lean = math.degrees(math.acos(max(-1.0, min(1.0, 1 - 2 * (x * x + y * y)))))
        leans[name] = min(lean, 180 - lean)  # upside down is all right
    upper = max((name for name in at if name != lowest), key=leans.get)
    if steady == 2:
        return (
            f"All three bowls are in one stack, the {word[lowest]} one at the bottom. The {word[upper]} one leans most, by "
            f"{leans[upper]:.0f} degrees; up to 60 count as steady."
        )
    many = "Only two of the three bowls lie in each other" if steady else "No bowl lies steadily in another one"
    if on_a_doll:
        return f"{many}: a bowl that rests on a doll does not count."
    near = any(math.dist(at[lowest][:2], at[other][:2]) < 0.12 for other in at if other != lowest)
    if near and leans[lowest] >= 10:
        return f"{many}: the lowest one leans by {leans[lowest]:.0f} degrees, and up to 10 count as steady."
    if near and leans[upper] >= 60:
        return f"{many}: the {word[upper]} one leans by {leans[upper]:.0f} degrees, and up to 60 count as steady."
    return f"{many}."


def _row_in_words(found: dict, on_the_floor: int) -> str:
    number = ("None", "One", "Two", "Three", "Four", "All five")
    on, right = round(found["n_on_mats"]), round(max(found["in_own_place"], found["in_turned_place"]))
    lie = max(0, 5 - round(found["n_standing"]) - on_the_floor)
    if on == right == 5:
        return "All five dolls stand on the mats in order of height."
    if on == 5:
        return f"All five dolls stand on the mats, but not in order of height: {5 - right} of them on the wrong mat."
    lying = f", and {number[lie].lower()} lie{'s' * (lie == 1)} on {'its' if lie == 1 else 'their'} side" if lie else ""
    return f"{number[on]} of the five dolls stand{'s' * (on == 1)} on mats{lying}."
