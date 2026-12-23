"""Robot motion for the bowls pilot: dolls are held by the head end, bowls by the rim."""

from __future__ import annotations

from functools import partial
import math

import numpy as np

from task.RoboDojo.next_gen.pilots import arm, layouts
from task.RoboDojo.next_gen.pilots.moves import Grip, Hands, Unreachable, about_z, choose, yaw_of

CAREFUL = 0.5
OVER = 0.20  # height at which things travel: a doll held near its top clears the bowls and the row
SEAT = {"bowl_medium": 0.0194, "bowl_small": 0.0194 + 0.0072}  # underside in the nest, from the big bowl's
MAT = 0.005
OWN = {"doll_9": "mat2", "doll_5": "mat4"}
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


def bring(hands: Hands, scene, name: str, goal, options, *, drop: float, fine: float = 0.0) -> None:
    """One pick and one place with whichever arm reaches both; the heading of round things does not matter."""
    position, quaternion = hands.pose(name)
    yaw = yaw_of(quaternion)
    sides = ("left", "right") if position[0] + goal[0] < 0 else ("right", "left")
    options = list(options)

    def attempts():
        for turn in (0, 30, -30, 60, -60, 90, -90, 120, -120, 180):
            for grip in options:
                for side in sides:
                    if choose((side,), ((position, yaw), (goal, yaw + turn)), (grip,)):
                        yield partial(
                            pick_and_place, name=name, side=side, grip=grip, goal=goal, yaw=yaw + turn, drop=drop
                        )

    if not hands.first_clean(scene, attempts(), fine):
        raise Unreachable(f"{name} cannot be taken to {np.round(goal, 2).tolist()} in one go")


def pick_and_place(hands: Hands, name, side, grip, goal, yaw, drop) -> None:
    hands.make_way(side, hands.pose(name)[0], goal)
    hands.pace = CAREFUL if name.startswith("bowl") else 1.0  # held by its rim, a bowl swings out of a fast hand
    hands.take(side, name, grip, over=OVER)
    hands.up(side, OVER)
    hands.put(side, goal, yaw, over=OVER, drop=drop)
    hands.up(side, OVER)


def doll_to(hands: Hands, scene, name: str, mat: str) -> None:
    goal = np.array([*scene[mat].pos[:2], MAT])
    bring(hands, scene, name, goal, round_grips(scene[name], 0.68), drop=0.002)


def nest(hands: Hands, scene, name: str) -> None:
    base = hands.pose("bowl_big")[0]
    # A nested bowl touches the one below, and so does the finger on the outside of its rim.
    bring(hands, scene, name, base + (0, 0, SEAT[name]), rim_grips(scene[name]), drop=0.004, fine=0.008)


def finish(hands: Hands) -> None:
    for side in ("left", "right"):
        hands.home(side)


def empties_sorts_nests(hands: Hands, scene, *, dolls=("doll_9", "doll_5"), mats=None) -> None:
    for name in dolls:
        doll_to(hands, scene, name, (mats or OWN)[name])
    nest(hands, scene, "bowl_medium")
    nest(hands, scene, "bowl_small")
    finish(hands)


def never_looks_inside(hands: Hands, scene) -> None:
    """The medium bowl goes into the big one with the small doll in it, and the small bowl lands on the doll."""
    doll_to(hands, scene, "doll_9", OWN["doll_9"])
    nest(hands, scene, "bowl_medium")
    on_doll(hands, scene)
    finish(hands)


def on_doll(hands: Hands, scene) -> None:
    doll = scene["doll_5"]
    top = hands.pose("doll_5")[0][2] + doll.size[2] - layouts.BOWL_FLOOR["bowl_small"]
    base = hands.pose("bowl_big")[0]
    goal = np.array([*base[:2], max(top, base[2] + SEAT["bowl_small"])])
    bring(hands, scene, "bowl_small", goal, rim_grips(scene["bowl_small"]), drop=0.004, fine=0.008)


def finds_it_late(hands: Hands, scene) -> None:
    begin = np.array(scene["bowl_small"].pos)
    doll_to(hands, scene, "doll_9", OWN["doll_9"])
    nest(hands, scene, "bowl_medium")
    on_doll(hands, scene)
    bring(hands, scene, "bowl_small", begin, rim_grips(scene["bowl_small"]), drop=0.002, fine=0.008)
    doll_to(hands, scene, "doll_5", OWN["doll_5"])
    nest(hands, scene, "bowl_small")
    finish(hands)


def knocks_a_doll_over(hands: Hands, scene) -> None:
    """On the way back from the row a closed hand tips the 11 cm doll over, away from the robot."""
    doll_to(hands, scene, "doll_9", OWN["doll_9"])
    doll = scene["doll_11"]
    near = np.array(doll.pos) + (0.0, -0.07, 0.75 * doll.size[2])
    for side in ("left", "right") if doll.pos[0] < 0 else ("right", "left"):
        for pitch in (50, 40, 60, 30, 70):
            rotation = arm.hand(pitch, 90)
            if all(arm.inverse(side, near + (0.0, y, 0.0), rotation) is not None for y in (0.0, 0.06, 0.12)):
                break
        else:
            continue
        break
    else:
        raise Unreachable("no hand gets at the doll")
    hands.make_way(side, near)
    hands.grip(side, 0.0)
    hands.swing(side, near, rotation, over=OVER)
    hands.line(side, near + (0.0, 0.12, 0.0), rotation)
    hands.up(side, OVER)
    hands.home(side)
    hands.grip(side, arm.OPENING)
    doll_to(hands, scene, "doll_5", OWN["doll_5"])
    nest(hands, scene, "bowl_medium")
    nest(hands, scene, "bowl_small")
    finish(hands)


def dolls_put_aside(hands: Hands, scene) -> None:
    side = np.sign(scene["bowl_big"].pos[0])
    for name, x, y in (("doll_9", 0.42, -0.08), ("doll_5", 0.14, -0.30)):
        bring(hands, scene, name, np.array([side * x, y, 0.0]), round_grips(scene[name], 0.68), drop=0.002)
    nest(hands, scene, "bowl_medium")
    nest(hands, scene, "bowl_small")
    finish(hands)


ACTS = {
    "empties_sorts_nests": empties_sorts_nests,
    "other_doll_first": partial(empties_sorts_nests, dolls=("doll_5", "doll_9")),
    "nearest_free_mat": partial(empties_sorts_nests, mats={"doll_9": "mat4", "doll_5": "mat2"}),
    "never_looks_inside": never_looks_inside,
    "finds_it_late": finds_it_late,
    "dolls_put_aside": dolls_put_aside,
    "knocks_a_doll_over": knocks_a_doll_over,
}
