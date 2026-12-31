"""Robot motion for the bowls pilot: dolls are held by the head end, bowls by the rim.

One bowl is in reach of the left arm only and one of the right arm only. Either the big one is put down where both arms
get to it, or the arm that has it gets the far bowl from the other one, in the air or by way of the table.
"""

from __future__ import annotations

from dataclasses import replace
from functools import partial
from itertools import islice, product
import math

import numpy as np

from task.RoboDojo.next_gen.pilots import arm, layouts
from task.RoboDojo.next_gen.pilots.moves import SLOW, Grip, Hands, Unreachable, about_z, choose, reaches, yaw_of
from task.RoboDojo.next_gen.pilots.strategies.stack_bowls_with_blockers import BLOCKERS, BY_SIZE, SEAT

CAREFUL = 0.5
HANG = {
    "bowl_big": 31,
    "bowl_medium": 15,
    "bowl_small": 9,
}  # degrees a bowl turns in the hand, measured in the simulator
# Height to keep over things on the way. A bowl may hang that much lower than planned, because the arm lags behind and the
# heavy bowl leans further out in a turn.
SWAY = {"bowl_big": 0.035, "bowl_medium": 0.015, "bowl_small": 0.015}
TRAIL = 0.012  # and while a doll does: a stretched arm lags 2 cm behind on its way up
SETTLE = 0.16  # seconds for the hand to get to the top before it goes across
OVER = 0.20  # height at which things travel: a doll held near its top clears the bowls and the row
ACROSS_A_BOWL = 0.27  # and a bowl that has to go across another one
OFF = 0.003  # added to the height at which a bowl comes to rest on another one: it sits lower where it leans
LET_GO = 0.016  # in the nest the fingers open no wider: the outer one stands between two rims and pushes them apart
MAT = 0.005
FRONT = (0.34, -0.26)  # a bowl from beyond the end of the row goes by way of here: before the row, not over it
AROUND = tuple(range(0, 360, 15))
BETWEEN = (0.0, -0.17, 0.12)  # where one hand gives a bowl to the other
ACROSS = (45, 60, 30, 75)  # how far each hand turns towards the other one there


def round_grips(item, share: float):
    """Around a doll at ``share`` of its height, steepest first; it is round, so every heading will do."""
    for pitch in (90, 80, 70, 60, 50):
        for angle in AROUND:
            rotation = arm.down(angle) if pitch == 90 else arm.hand(pitch, angle)
            yield Grip(np.array([0.0, 0.0, share * item.size[2]]), about_z(-item.yaw) @ rotation, item.size[0] + 0.02)


def rim_grip(item, pitch: float, at: float, closing: float) -> Grip:
    """One finger inside the bowl and one outside, 1.2 cm below the rim, at a place on it seen from the middle."""
    radius = item.size[0] / 2 - 0.004
    spot = radius * np.array([math.cos(math.radians(at)), math.sin(math.radians(at))])
    rotation = arm.down(closing) if pitch == 90 else arm.hand(pitch, closing)
    offset = about_z(-item.yaw) @ np.array([*spot, item.size[2] - 0.012 - 0.0126 + 0.02])
    return Grip(offset, about_z(-item.yaw) @ rotation, 0.035)


def rim_grips(item):
    for pitch, at, back in product((90, 80, 70, 60, 50), AROUND, (0, 180)):
        yield rim_grip(item, pitch, at, at + back)


def arrives(hands: Hands, side: str, grip: Grip, goal, yaw: float) -> float:
    """How high above ``goal`` the arm can hold the hand before it comes down there, up to ``OVER``."""
    point, facing = goal + about_z(yaw) @ grip.offset, about_z(yaw) @ grip.rotation
    for height in np.arange(OVER, point[2], -0.01):
        if arm.inverse(side, [*point[:2], height], facing, hands.joints[side]) is not None:
            return float(height)
    return float(point[2])


def bring(hands: Hands, scene, name: str, goal, options, *, drop: float, fine: float = 0.0, high: int = 0) -> None:
    """One pick and one place with whichever arm reaches both; the heading of round things does not matter.

    ``high``: of this many ways, those that come in highest are tried first.
    """
    position, quaternion = hands.pose(name)
    yaw = yaw_of(quaternion)
    sides = ("left", "right") if position[0] + goal[0] < 0 else ("right", "left")
    options = list(options)

    def ways():
        for turn in (0, 30, -30, 60, -60, 90, -90, 120, -120, 180):
            for grip in options:
                for side in sides:
                    if choose((side,), ((position, yaw), (goal, yaw + turn)), (grip,)):
                        yield {"side": side, "grip": grip, "yaw": yaw + turn}

    found = ways()
    if high:
        found = sorted(islice(found, high), key=lambda way: -round(arrives(hands, goal=goal, **way), 2))
    by = [()]
    if name.startswith("bowl") and abs(position[0]) > FRONT[0]:
        front = (math.copysign(FRONT[0], position[0]), FRONT[1], OVER)
        between = [other for other in BY_SIZE if other != name and _between(hands.pose(other)[0], position, goal)]
        top = [(*hands.pose(other)[0][:2], ACROSS_A_BOWL) for other in between]
        by = [(front, *top), (front,), ()] if top else [(front,), ()]
    attempts = (partial(pick_and_place, name=name, goal=goal, drop=drop, by=b, **way) for way in found for b in by)
    if not hands.first_clean(scene, attempts, fine, tries=96 if name.startswith("bowl") else 24):
        raise Unreachable(f"{name} cannot be taken to {np.round(goal, 2).tolist()} in one go")


def _between(place, start, goal) -> bool:
    """Whether a bowl stands on the way along the table: neither at its start nor where it ends."""
    return min(start[0], goal[0]) + 0.05 < place[0] < max(start[0], goal[0]) - 0.05


def pick_and_place(hands: Hands, name, side, grip, goal, yaw, drop, by=()) -> None:
    hands.high_first = True  # out of a bowl and over the row: up before across, for that a stretched arm draws back
    hands.make_way(side, hands.pose(name)[0], goal)
    into = tuple(other for other in BY_SIZE if np.hypot(*(hands.pose(other)[0] - goal)[:2]) < 0.03)
    hands.careful(*((CAREFUL, SWAY[name], HANG[name], into) if name in HANG else (1.0, TRAIL)))  # a fast hand swings it
    hands.take(side, name, grip, over=OVER)
    hands.up(side, OVER)
    hands.wait(SETTLE)
    for x, y, height in by:
        point, facing = hands.hand_for(side, (x, y, 0.0), yaw)
        hands.swing(side, (*point[:2], height), facing, over=height)
    hands.put(side, goal, yaw, over=OVER, drop=drop, width=LET_GO if goal[2] > 0.006 and name in BY_SIZE else None)
    hands.up(side, OVER)


# Dolls --------------------------------------------------------------------------------------------------------


def doll_to(hands: Hands, scene, name: str, mat: int) -> None:
    set_doll(hands, scene, name, (*scene[f"mat{mat}"].pos[:2], MAT))


def set_doll(hands: Hands, scene, name: str, goal) -> None:
    bring(hands, scene, name, np.array(goal, dtype=float), round_grips(scene[name], 0.68), drop=0.002)


def sort_dolls(hands: Hands, scene, order=BLOCKERS) -> None:
    """The doll of the row that is in the way moves up first, then the two from the bowls find their mats free."""
    own = layouts.own_mats(scene)
    for name in (*layouts.to_shift(scene), *order):
        doll_to(hands, scene, name, own[name])


def slide_doll(hands: Hands, scene, name: str, mat: int) -> None:
    """Along the table to the next mat, held but not lifted: 2 mm are enough to get over the edge of a mat."""
    position, quaternion = hands.pose(name)
    goal, yaw = np.array([*scene[f"mat{mat}"].pos[:2], position[2]]), yaw_of(quaternion)
    sides = ("left", "right") if position[0] + goal[0] < 0 else ("right", "left")

    def slide(hands: Hands, side: str, grip: Grip) -> None:
        hands.make_way(side, position, goal)
        hands.careful()
        hands.take(side, name, grip, over=OVER)
        for spot in (position, goal):
            hands.line(side, hands.hand_for(side, spot + (0.0, 0.0, 0.002), yaw)[0], speed=SLOW)
        hands.release(side)
        hands.up(side, OVER)

    ways = (
        partial(slide, side=side, grip=grip)
        for grip in round_grips(scene[name], 0.68)
        for side in sides
        if choose((side,), ((position, yaw), (goal, yaw)), (grip,))
    )
    if not hands.first_clean(scene, ways):
        raise Unreachable(f"{name} cannot be slid to mat {mat}")


def set_down(hands: Hands, scene, name: str) -> None:
    """On the table, wherever there is room near the robot."""
    others = [replace(item, pos=tuple(hands.pose(n)[0])) for n, item in scene.items() if n != name]
    away = [*others, *(replace(scene["bowl_big"], pos=(*at, 0.0)) for at in kept_free(scene))]
    for x, y in product(
        (0.24, -0.24, 0.30, -0.30, 0.18, -0.18, 0.36, -0.36, 0.12, -0.12), (-0.20, -0.16, -0.28, -0.34)
    ):
        if x * hands.pose(name)[0][0] < 0:
            continue
        spot = replace(scene[name], pos=(x, y, 0.0))
        if min(layouts.clear(spot, other) for other in away) >= 0.03:
            try:
                return set_doll(hands, scene, name, spot.pos)
            except Unreachable:
                continue
    raise Unreachable(f"no free spot for {name}")


def kept_free(scene) -> list[tuple[float, float]]:
    """Where the big bowl will be put down."""
    return [] if layouts.middle_bowl(scene) == "bowl_big" else [layouts.beside(scene, "bowl_big")]


def fill_free_mats(hands: Hands, scene, nearest: bool = False) -> None:
    own, taken = layouts.own_mats(scene), {scene[name].on for name in layouts.ON_MATS}
    free, order = [i for i in range(5) if f"mat{i}" not in taken], sorted(BLOCKERS, key=lambda name: own[name])
    if nearest:
        bowl, order = np.array(scene["bowl_big"].pos), BLOCKERS
        free.sort(key=lambda i: float(np.linalg.norm(np.array(scene[f"mat{i}"].pos) - bowl)))
    for name, mat in zip(order, free, strict=True):
        doll_to(hands, scene, name, mat)


# Bowls --------------------------------------------------------------------------------------------------------


def onto(hands: Hands, scene, name: str, below: str) -> None:
    """A nested bowl touches the one below, and so does the finger on the outside of its rim."""
    goal = hands.pose(below)[0] + (0.0, 0.0, SEAT[below, name] + OFF)
    bring(hands, scene, name, goal, rim_grips(scene[name]), drop=0.004, fine=0.008, high=150)


def next_to_the_middle(hands: Hands, scene, name: str) -> None:
    """On the table next to the bowl that both arms reach."""
    bring(hands, scene, name, np.array([*layouts.beside(scene, name), 0.0]), rim_grips(scene[name]), drop=0.003)


def far_bowl(scene) -> str:
    """The bowl that the arm next to the big one does not reach."""
    return next(name for name in BY_SIZE if name not in ("bowl_big", layouts.middle_bowl(scene)))


def stack(hands: Hands, scene) -> None:
    """By size, where both arms reach."""
    if layouts.middle_bowl(scene) != "bowl_big":
        next_to_the_middle(hands, scene, "bowl_big")
    onto(hands, scene, "bowl_medium", "bowl_big")
    onto(hands, scene, "bowl_small", "bowl_medium")
    hands.all_home()


def give(hands: Hands, name: str, far: str, near: str, first: Grip, turn: float, second: Grip) -> None:
    """The ``far`` hand holds a bowl between the arms by the one side of its rim, the ``near`` one takes the other."""
    hands.high_first = True
    hands.make_way(far, hands.pose(name)[0])
    hands.careful(CAREFUL, SWAY[name], HANG[name])
    hands.take(far, name, first, over=OVER)
    hands.up(far, OVER)
    hands.wait(SETTLE)
    hands.bring(far, BETWEEN, turn, over=OVER)
    hands.take(near, name, second, over=OVER)
    hands.release(far, 0.05)
    hands.home(far)


def pass_over(hands: Hands, scene, name: str, below: str) -> None:
    """From hand to hand in the air, and then onto the bowl that only the second arm reaches."""
    near = layouts.arm_at(scene["bowl_big"])
    far, inward = ("left", -1) if near == "right" else ("right", 1)  # to which side the far hand turns
    position, quaternion = hands.pose(name)
    yaw, goal = yaw_of(quaternion), hands.pose(below)[0] + (0.0, 0.0, SEAT[below, name] + OFF)

    def ways():
        for pitch, ahead, back in product((60, 50, 70), ACROSS, (0, 180)):
            mine, yours = inward * ahead, -inward * ahead
            for turn in range(0, 360, 30):  # of the bowl on its way to the middle; there the hands face each other
                first = rim_grip(scene[name], pitch, mine + back - turn, mine - turn)
                if choose((far,), ((position, yaw), (BETWEEN, yaw + turn)), (first,)) is None:
                    continue
                for over in (180, 150, 210):
                    second = rim_grip(scene[name], pitch, mine + back + over - turn, yours - turn)
                    second = turned_to_the_rim(scene[name], second, mine + back + over - turn, yours - turn, pitch)
                    if reaches(near, second, BETWEEN, yaw + turn) is None:
                        continue
                    for on in range(0, 360, 45):
                        if reaches(near, second, goal, yaw + on) is not None:
                            yield partial(hand_over, first=first, turn=yaw + turn, second=second, on=yaw + on)
                            break

    def hand_over(hands: Hands, first, turn, second, on) -> None:
        give(hands, name, far, near, first, turn, second)
        hands.up(near, OVER)
        hands.wait(SETTLE)
        hands.put(near, goal, on, over=OVER, drop=0.004, width=LET_GO)
        hands.up(near, OVER)

    if not hands.first_clean(scene, ways(), 0.008, tries=60):
        raise Unreachable(f"{name} cannot be passed from the {far} hand to the {near} one")


def turned_to_the_rim(item, grip: Grip, at: float, closing: float, pitch: float) -> Grip:
    """The hand closes across the rim where it takes it, whichever way it comes from."""
    return min(
        (rim_grip(item, pitch, at, at + back) for back in (0, 180)),
        key=lambda g: abs(
            (at + (0 if g.rotation[:, 1] @ grip.rotation[:, 1] > 0 else 180) - closing + 180) % 360 - 180
        ),
    )


# Executions ---------------------------------------------------------------------------------------------------


def empties_sorts_stacks(hands: Hands, scene, order=BLOCKERS) -> None:
    sort_dolls(hands, scene, order)
    stack(hands, scene)


def slides_the_doll_up(hands: Hands, scene) -> None:
    own = layouts.own_mats(scene)
    for name in layouts.to_shift(scene):
        slide_doll(hands, scene, name, own[name])
    for name in BLOCKERS:
        doll_to(hands, scene, name, own[name])
    stack(hands, scene)


def passes_it_over(hands: Hands, scene, *, in_the_air: bool = True) -> None:
    """The big bowl stays where it stands, and the arm that reaches it gets the far bowl from the other one."""
    sort_dolls(hands, scene)
    for name, below in (("bowl_medium", "bowl_big"), ("bowl_small", "bowl_medium")):
        if name == far_bowl(scene) and in_the_air:
            pass_over(hands, scene, name, below)
            continue
        if name == far_bowl(scene):
            next_to_the_middle(hands, scene, name)
        onto(hands, scene, name, below)
    hands.all_home()


def onto_the_middle_one(hands: Hands, scene) -> None:
    """Each arm sets its bowl on the one in the middle, whatever the sizes."""
    sort_dolls(hands, scene)
    below = layouts.middle_bowl(scene)
    for name in (n for n in BY_SIZE if n != layouts.middle_bowl(scene)):
        onto(hands, scene, name, below)
        below = name
    hands.all_home()


def small_bowl_first(hands: Hands, scene) -> None:
    """Small into medium, then both into the big bowl."""
    sort_dolls(hands, scene, BLOCKERS[::-1])
    onto(hands, scene, "bowl_small", "bowl_medium")
    onto(hands, scene, "bowl_medium", "bowl_big")
    hands.all_home()


def dolls_on_the_table_first(hands: Hands, scene) -> None:
    for name in BLOCKERS:
        set_down(hands, scene, name)
    stack(hands, scene)
    own = layouts.own_mats(scene)  # the outer mat first: on the way there a hand is low and grazes a doll next to it
    sort_dolls(hands, scene, sorted(BLOCKERS, key=lambda name: -abs(own[name] - 2)))
    hands.all_home()


def sorts_again(hands: Hands, scene) -> None:
    """Fills the free mats, sees that the row is not in order, and sorts it."""
    fill_free_mats(hands, scene)
    own = layouts.own_mats(scene)
    spots = {name: np.array(scene[f"mat{mat}"].pos[:2]) for name, mat in own.items()}
    wrong = [name for name in own if np.linalg.norm(hands.pose(name)[0][:2] - spots[name]) > 0.02]
    while wrong:  # a doll whose mat is free goes there; if there is none, one makes room
        free = [
            name
            for name in wrong
            if all(np.linalg.norm(hands.pose(other)[0][:2] - spots[name]) > 0.04 for other in own if other != name)
        ]
        if free:
            doll_to(hands, scene, free[0], own[free[0]])
            wrong.remove(free[0])
        else:
            set_down(hands, scene, wrong[0])
    stack(hands, scene)


def turns_the_row_round(hands: Hands, scene) -> None:
    for name, mat in layouts.turned_row(scene):
        if mat is None:
            set_down(hands, scene, name)
            continue
        try:
            doll_to(hands, scene, name, mat)
        except Unreachable:  # from one end of the row to the other: no arm carries it all the way
            set_down(hands, scene, name)
            doll_to(hands, scene, name, mat)
    stack(hands, scene)


def fills_free_mats(hands: Hands, scene, nearest: bool = False) -> None:
    fill_free_mats(hands, scene, nearest)
    stack(hands, scene)


def on_a_doll(hands: Hands, scene, name: str, doll: str) -> None:
    top = hands.pose(doll)[0] + (0.0, 0.0, scene[doll].size[2] - layouts.BOWL_FLOOR[name] + 0.002)
    bring(hands, scene, name, top, rim_grips(scene[name]), drop=0.004, fine=0.01)


def stacks_on_the_dolls(hands: Hands, scene) -> None:
    """The bowls go on top of each other with the dolls still in them."""
    if layouts.middle_bowl(scene) != "bowl_big":
        next_to_the_middle(hands, scene, "bowl_big")
    on_a_doll(hands, scene, "bowl_medium", "doll_in_big")
    on_a_doll(hands, scene, "bowl_small", "doll_in_medium")
    hands.all_home()


def falls_short(hands: Hands, scene) -> None:
    """The stack grows where the big bowl stands. The arm with the last bowl does not get there and lets go of it."""
    sort_dolls(hands, scene)
    onto(hands, scene, layouts.middle_bowl(scene), "bowl_big")
    towards = math.copysign(1.0, scene["bowl_big"].pos[0])
    name = far_bowl(scene)
    for x in (0.24, 0.20, 0.16, 0.12):
        try:
            bring(hands, scene, name, np.array([x * towards, -0.24, 0.0]), rim_grips(scene[name]), drop=0.003)
            return hands.all_home()
        except Unreachable:
            continue
    raise Unreachable(f"{name} gets nowhere near the stack")


def leaves_dolls_on_the_table(hands: Hands, scene) -> None:
    for name in BLOCKERS:
        set_down(hands, scene, name)
    stack(hands, scene)


def leaves_the_bowls(hands: Hands, scene) -> None:
    sort_dolls(hands, scene)
    hands.all_home()


def leaves_a_doll_lying(hands: Hands, scene) -> None:
    """On the way back from the row a closed hand tips a standing doll over, away from the robot. It stays there."""
    sort_dolls(hands, scene)

    def ways():
        for name in layouts.ON_MATS:
            if name in layouts.to_shift(scene):
                continue
            doll = scene[name]
            near = np.array(doll.pos) + (0.0, -0.07, 0.75 * doll.size[2])
            for side in ("left", "right") if doll.pos[0] < 0 else ("right", "left"):
                for pitch in (50, 40, 60, 30, 70):
                    rotation = arm.hand(pitch, 90)
                    if all(arm.inverse(side, near + (0.0, y, 0.0), rotation) is not None for y in (0.0, 0.06, 0.12)):
                        yield side, near, rotation

    if (way := next(ways(), None)) is None:
        raise Unreachable("no hand gets at a doll")
    side, near, rotation = way
    hands.make_way(side, near)
    hands.grip(side, 0.0)
    hands.swing(side, near, rotation, over=OVER)
    hands.line(side, near + (0.0, 0.12, 0.0), rotation)
    hands.up(side, OVER)
    hands.home(side)
    hands.grip(side, arm.OPENING)
    stack(hands, scene)


ACTS = {
    "empties_sorts_stacks": empties_sorts_stacks,
    "other_doll_first": partial(empties_sorts_stacks, order=BLOCKERS[::-1]),
    "slides_the_doll_up": slides_the_doll_up,
    "passes_it_over": passes_it_over,
    "puts_it_down_between": partial(passes_it_over, in_the_air=False),
    "onto_the_middle_one": onto_the_middle_one,
    "small_bowl_first": small_bowl_first,
    "dolls_on_the_table_first": dolls_on_the_table_first,
    "sorts_again": sorts_again,
    "turns_the_row_round": turns_the_row_round,
    "fills_free_mats": fills_free_mats,
    "nearest_free_mats": partial(fills_free_mats, nearest=True),
    "falls_short": falls_short,
    "leaves_a_doll_lying": leaves_a_doll_lying,
    "leaves_the_bowls": leaves_the_bowls,
    "leaves_dolls_on_the_table": leaves_dolls_on_the_table,
    "stacks_on_the_dolls": stacks_on_the_dolls,
}
REFERENCE = "empties_sorts_stacks"  # the way in which the design means it to be done
