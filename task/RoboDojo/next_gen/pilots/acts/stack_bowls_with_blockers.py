"""Robot motion for the bowls pilot: dolls are held by the head end, bowls by the rim."""

from __future__ import annotations

from dataclasses import replace
from functools import partial
from itertools import islice
import math

import numpy as np

from task.RoboDojo.next_gen.pilots import arm, layouts
from task.RoboDojo.next_gen.pilots.moves import Grip, Hands, Unreachable, about_z, choose, yaw_of

CAREFUL = 0.5
SWAY = 0.035  # height to keep over things while a bowl travels: it hangs up to 15 degrees askew from the hand
OVER = 0.20  # height at which things travel: a doll held near its top clears the bowls and the row
SEAT = {"bowl_medium": 0.0194, "bowl_small": 0.0194 + 0.0072}  # underside in the nest, from the big bowl's
LET_GO = 0.016  # in the nest the fingers open no wider: the outer one stands between two rims and pushes them apart
MAT = 0.005
BLOCKERS = tuple(layouts.IN_BOWLS)
AROUND = tuple(range(0, 360, 15))


def round_grips(item, share: float):
    """Around a doll at ``share`` of its height, steepest first; it is round, so every heading will do."""
    for pitch in (90, 80, 70, 60, 50):
        for angle in AROUND:
            rotation = arm.down(angle) if pitch == 90 else arm.hand(pitch, angle)
            yield Grip(np.array([0.0, 0.0, share * item.size[2]]), about_z(-item.yaw) @ rotation, item.size[0] + 0.02)


def rim_grips(item):
    """One finger inside the bowl, one outside, 1.2 cm below the rim."""
    radius = item.size[0] / 2 - 0.004
    for pitch in (90, 80, 70, 60, 50):
        for at in AROUND:
            spot = radius * np.array([math.cos(math.radians(at)), math.sin(math.radians(at))])
            for closing in (at, at + 180):
                rotation = arm.down(closing) if pitch == 90 else arm.hand(pitch, closing)
                offset = about_z(-item.yaw) @ np.array([*spot, item.size[2] - 0.012 - 0.0126 + 0.02])
                yield Grip(offset, about_z(-item.yaw) @ rotation, 0.035)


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
    attempts = (partial(pick_and_place, name=name, goal=goal, drop=drop, **way) for way in found)
    if not hands.first_clean(scene, attempts, fine):
        raise Unreachable(f"{name} cannot be taken to {np.round(goal, 2).tolist()} in one go")


def pick_and_place(hands: Hands, name, side, grip, goal, yaw, drop) -> None:
    hands.make_way(side, hands.pose(name)[0], goal)
    hands.careful(*((CAREFUL, SWAY) if name.startswith("bowl") else ()))  # a fast hand swings a bowl by its rim
    hands.take(side, name, grip, over=OVER)
    hands.up(side, OVER)
    hands.put(side, goal, yaw, over=OVER, drop=drop, width=LET_GO if name in SEAT else None)
    hands.up(side, OVER)


def doll_to(hands: Hands, scene, name: str, mat: int) -> None:
    set_doll(hands, scene, name, (*scene[f"mat{mat}"].pos[:2], MAT))


def set_doll(hands: Hands, scene, name: str, goal) -> None:
    bring(hands, scene, name, np.array(goal, dtype=float), round_grips(scene[name], 0.68), drop=0.002)


def sort_dolls(hands: Hands, scene, order=BLOCKERS) -> None:
    """The doll of the row that is in the way moves up first, then the two from the bowls find their mats free."""
    own = layouts.own_mats(scene)
    for name in (*layouts.to_shift(scene), *order):
        doll_to(hands, scene, name, own[name])


def nest(hands: Hands, scene, name: str) -> None:
    base = hands.pose("bowl_big")[0]
    # A nested bowl touches the one below, and so does the finger on the outside of its rim.
    bring(hands, scene, name, base + (0, 0, SEAT[name]), rim_grips(scene[name]), drop=0.004, fine=0.008, high=150)


def nest_all(hands: Hands, scene) -> None:
    nest(hands, scene, "bowl_medium")
    nest(hands, scene, "bowl_small")
    for side in ("left", "right"):
        hands.home(side)


def empties_sorts_nests(hands: Hands, scene, order=BLOCKERS) -> None:
    sort_dolls(hands, scene, order)
    nest_all(hands, scene)


def set_down(hands: Hands, scene, name: str) -> None:
    """On the table, wherever there is room near the robot."""
    others = [replace(item, pos=tuple(hands.pose(n)[0])) for n, item in scene.items() if n != name]
    for x in (0.0, 0.08, -0.08, 0.14, -0.14, 0.42, -0.42, 0.20, -0.20):
        for y in (-0.36, -0.32, -0.28, -0.12):
            spot = replace(scene[name], pos=(x, y, 0.0))
            if min(layouts.clear(spot, other) for other in others) >= 0.03:
                try:
                    return set_doll(hands, scene, name, spot.pos)
                except Unreachable:
                    continue
    raise Unreachable(f"no free spot for {name}")


def finds_its_mat_taken(hands: Hands, scene) -> None:
    own = layouts.own_mats(scene)
    taken = {scene[name].on for name in layouts.to_shift(scene)}
    first = next(name for name in BLOCKERS if f"mat{own[name]}" in taken)
    set_down(hands, scene, first)
    sort_dolls(hands, scene, (first, *(name for name in BLOCKERS if name != first)))
    nest_all(hands, scene)


def fills_free_mats(hands: Hands, scene, nearest: bool = False) -> None:
    own, taken = layouts.own_mats(scene), {scene[name].on for name in layouts.ON_MATS}
    free, order = [i for i in range(5) if f"mat{i}" not in taken], sorted(BLOCKERS, key=lambda name: own[name])
    if nearest:
        bowl, order = np.array(scene["bowl_big"].pos), BLOCKERS
        free.sort(key=lambda i: float(np.linalg.norm(np.array(scene[f"mat{i}"].pos) - bowl)))
    for name, mat in zip(order, free, strict=True):
        doll_to(hands, scene, name, mat)
    nest_all(hands, scene)


def nests_first(hands: Hands, scene) -> None:
    for name in BLOCKERS:
        set_down(hands, scene, name)
    nest_all(hands, scene)
    own = layouts.own_mats(scene)  # the outer mat first: on the way there a hand is low and grazes a doll next to it
    sort_dolls(hands, scene, sorted(BLOCKERS, key=lambda name: -abs(own[name] - 2)))
    for side in ("left", "right"):
        hands.home(side)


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
    nest_all(hands, scene)


def stacks_on_the_dolls(hands: Hands, scene) -> None:
    """The bowls go on top of each other with the dolls still in them."""
    for name, below in (("bowl_medium", "doll_in_big"), ("bowl_small", "doll_in_medium")):
        doll = hands.pose(below)[0]
        top = doll + (0.0, 0.0, scene[below].size[2] - layouts.BOWL_FLOOR[name] + 0.002)
        bring(hands, scene, name, top, rim_grips(scene[name]), drop=0.004, fine=0.01)
    for side in ("left", "right"):
        hands.home(side)


def dolls_put_aside(hands: Hands, scene) -> None:
    for name in BLOCKERS:
        set_down(hands, scene, name)
    nest_all(hands, scene)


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
    nest_all(hands, scene)


ACTS = {
    "empties_sorts_nests": empties_sorts_nests,
    "other_doll_first": partial(empties_sorts_nests, order=BLOCKERS[::-1]),
    "finds_its_mat_taken": finds_its_mat_taken,
    "fills_free_mats": fills_free_mats,
    "nearest_free_mats": partial(fills_free_mats, nearest=True),
    "nests_first": nests_first,
    "turns_the_row_round": turns_the_row_round,
    "stacks_on_the_dolls": stacks_on_the_dolls,
    "dolls_put_aside": dolls_put_aside,
    "leaves_a_doll_lying": leaves_a_doll_lying,
}
