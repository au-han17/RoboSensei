"""Scripted episodes for pour_balls_into_vase_gather_first.

Nominal scene: the cup with four balls stands on the left, the vase in the middle. ball5 lies nearer to the cup,
ball4 and ball6 nearer to the vase. As the regions of the spec have it, the cup's origin is its centre and the
vase's its base: balls in the cup lie on its floor, 2.8 cm below the origin, gather at the low side when the cup
tips and run along the wall to the lip once it is past horizontal.

The cup is tipped with its centre 20 cm above the vase's base, where none of its corners reaches below the rim, so
each ball falls a few centimetres through the air before it is inside the vase. One case lets the cup down into the
mouth instead: there a ball that is still in the cup is inside the vase's region as well.
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
FLOOR, WALL, LIP = -0.028, 0.028, 0.036  # ball centres in the cup: on its floor, against its wall, at its rim
# The pile in the corner of the cup: (towards the low side, sideways) of each ball.
SLOTS = (
    (0.028, 0.0),
    (0.0263, 0.0096),
    (0.0263, -0.0096),
    (0.0185, 0.005),
    (0.0185, -0.005),
    (0.0175, 0.014),
    (0.0175, -0.014),
)
MOUTH = {"cup": 0.045, "vase": 0.135}  # height above a container's origin at which a ball is let go, inside its mouth
INSET = {"cup": 0.02, "vase": 0.03}  # ... and how far inside the rim, on the side the ball comes from
POUR_HEIGHT = 0.20  # cup centre above the vase's base while pouring: every corner of the tipping cup clears the rim
LOW_POUR = 0.17  # ... or with the cup let down into the mouth: its region and the vase's then overlap
FULL_TIP = 1.9
TABLE = 0.02  # height at which a loose ball lies on the table


def _tipped(angle):
    """Cup tipped by ``angle`` towards +x."""
    return np.array([np.cos(angle / 2), 0.0, np.sin(angle / 2), 0.0])


def _in_cup(along, low, side, angle):
    """Offset from the cup's centre of a point ``along`` its axis and ``low`` towards the side it tips to."""
    return np.array([along * np.sin(angle) + low * np.cos(angle), side, along * np.cos(angle) - low * np.sin(angle)])


def _fall(start, end):
    """Free fall from rest at ``start`` to ``end``, one position a step, drifting sideways on the way."""
    drops = []
    while (drop := 4.9 * (0.05 * (len(drops) + 1)) ** 2) < start[2] - end[2]:
        drops.append(drop)
    drift = np.append((end - start)[:2], 0.0) / (len(drops) + 1)
    return [start + (index + 1) * drift - [0.0, 0.0, drop] for index, drop in enumerate(drops)] + [end]


def _play(compiled, strategy):
    s = Scenario(compiled)
    riders = [f"ball{index}" for index in range(4)]  # balls in the cup, in the order of their slots
    home = s.pos["cup"].copy()
    grip = {("left_gripper", "cup"): 0.02}

    def ride(angle=0.0, run=0.0):
        """Balls in the cup: in the corner under the low side, or (``run`` = 1) queued along the wall up to the lip."""
        for place, (ball, (low, side)) in enumerate(zip(riders, SLOTS, strict=False)):
            along = FLOOR + run * (LIP - 0.008 * place - FLOOR)
            s.pos[ball] = s.pos["cup"] + _in_cup(along, low + run * (WALL - low), side, angle)

    def bed(ball):
        turn = 2.4 * int(ball[-1])
        return s.pos["vase"] + [0.015 * np.cos(turn), 0.015 * np.sin(turn), 0.01]

    def drop_in(arm, ball, container, clear=0.0):
        """Lift a loose ball, carry it level to the near edge of a mouth, lower it in and let go; it falls to the bottom.

        ``clear`` raises the level it is carried at, for a way that leads over the vase.
        """
        centre = s.pos[container]
        towards = (s.pos[ball] - centre)[:2]
        reach = (0.05 if container == "vase" else 0.032) - INSET[container]
        edge = centre + np.append(towards / np.linalg.norm(towards) * reach, MOUTH[container])
        level = max(edge[2] + 0.03, clear)
        hold = {(f"{arm}_gripper", ball): 0.02}
        if s.holding.get(ball) != arm:
            s.grasp(arm, ball)
        for spot, steps in ((np.append(s.pos[ball][:2], level), 5), (np.append(edge[:2], level), 8), (edge, 2)):
            s.move({ball: spot, f"{arm}_ee": spot + UP}, steps, contacts=hold)
        s.release(ball, 1)
        if container == "cup":
            riders.append(ball)
            low, side = SLOTS[len(riders) - 1]
            s.move({ball: centre + _in_cup(FLOOR, low, side, 0.0)}, 2)
        else:
            s.move({ball: bed(ball)}, 3)

    def cup_to(spot, steps, angle=0.0):
        targets = {"cup": spot, "left_ee": spot + UP}
        for ball, (low, side) in zip(riders, SLOTS, strict=False):
            targets[ball] = spot + _in_cup(FLOOR, low, side, angle)
        s.move(targets, steps, contacts=grip)

    def tip(begin, end, steps, run=(0.0, 0.0)):
        for index in range(1, steps + 1):
            share = index / steps
            s.quat["cup"] = _tipped(begin + (end - begin) * share)
            ride(begin + (end - begin) * share, run[0] + (run[1] - run[0]) * share)
            s.step(1, contacts=grip)

    def pour(gap=0.02, height=POUR_HEIGHT, first_try=None, miss=()):
        """Lift the cup over the vase, tip it and let the balls run out; ``miss`` lists balls that bounce off the rim."""
        s.grasp("left", "cup")
        spot = s.pos["vase"] + [-gap, 0.0, height]
        cup_to(home + [0.0, 0.0, 0.24], 6)
        cup_to(spot + [0.0, 0.0, 0.05], 8)
        cup_to(spot, 4)
        if (
            first_try is not None
        ):  # tips, stops short of horizontal where nothing comes out, and sets the cup level again
            tip(0.0, first_try, 8)
            s.step(6, contacts=grip)
            tip(first_try, 0.3, 6)
            tip(0.3, 1.5, 8)
        else:
            tip(0.0, 1.5, 10)
        tip(1.5, FULL_TIP, 4, run=(0.0, 1.0))
        falling = {}
        while riders or falling:
            for ball in list(falling):
                s.pos[ball] = falling[ball].pop(0)
                if not falling[ball]:
                    del falling[ball]
            if riders:
                ball = riders.pop(0)
                lip = s.pos[ball].copy()
                if ball in miss:  # clips the rim and ends on the table beside the vase
                    side = 0.03 if lip[1] >= spot[1] else -0.03
                    falling[ball] = _fall(lip, np.array([s.pos["vase"][0] - 0.10, spot[1] + side, TABLE]))
                else:
                    falling[ball] = _fall(lip, bed(ball))
                ride(FULL_TIP, 1.0)
            s.step(1, contacts=grip)
        tip(FULL_TIP, 0.0, 8)
        cup_to(home + [0.0, 0.0, 0.24], 8)
        cup_to(home, 6)
        s.release("cup")

    s.move(
        {ball: s.pos["cup"] + _in_cup(FLOOR, low, side, 0.0) for ball, (low, side) in zip(riders, SLOTS, strict=False)},
        2,
    )
    s.step(2)  # the balls in the cup have settled on its floor
    if strategy == "pour_first":
        pour(gap=0.01, height=LOW_POUR)
        for ball in ("ball5", "ball6", "ball4"):
            drop_in("left" if ball == "ball5" else "right", ball, "vase")
    elif strategy == "all_to_cup":
        drop_in("left", "ball5", "cup")
        drop_in("right", "ball6", "cup")
        drop_in("right", "ball4", "cup", clear=0.20)  # the way to the cup leads over the vase
        pour()
    elif strategy == "far_containers":
        drop_in("left", "ball5", "vase")
        drop_in("right", "ball6", "cup")
        drop_in("right", "ball4", "cup", clear=0.20)  # the way to the cup leads over the vase
        pour()
    else:
        drop_in("left", "ball5", "cup")
        drop_in("right", "ball6", "vase")
        drop_in("right", "ball4", "vase")
        if strategy == "by_hand":
            for ball in list(riders):  # picked out of the standing cup one at a time; the cup is never tipped
                riders.remove(ball)
                s.grasp("left", ball)
                above = s.pos["cup"] + [0.0, 0.0, 0.10]
                s.move({ball: above, "left_ee": above + UP}, 4, contacts={("left_gripper", ball): 0.02})
                drop_in("left", ball, "vase")
        elif strategy == "tips_twice":
            pour(first_try=1.2)
        elif strategy in ("off_centre", "loses_two"):
            pour(gap=0.07, miss=("ball1", "ball3"))
            if strategy == "off_centre":
                drop_in("right", "ball1", "vase")
                drop_in("right", "ball3", "vase")
        else:
            pour()
    s.go_home()
    s.step(6)
    return s.build()


def gathers_then_pours_once(compiled):
    return _play(compiled, "expert")


def pours_before_gathering(compiled):
    return _play(compiled, "pour_first")


def everything_into_the_cup(compiled):
    return _play(compiled, "all_to_cup")


def farther_container_for_each_ball(compiled):
    return _play(compiled, "far_containers")


def tips_twice(compiled):
    return _play(compiled, "tips_twice")


def pours_off_centre(compiled):
    return _play(compiled, "off_centre")


def loses_two_balls(compiled):
    return _play(compiled, "loses_two")


def every_ball_by_hand(compiled):
    return _play(compiled, "by_hand")


CASES = [
    Case(
        "gathers_then_pours_once",
        gathers_then_pours_once,
        "each loose ball to the nearer container, then one pour with the lip just above the mouth of the vase",
        success=True,
    ),
    Case(
        "pours_before_gathering",
        pours_before_gathering,
        "lets the cup down into the mouth and pours its four balls while three still lie on the table; those follow by hand",
        success=True,
        high=99,
        axes={"staging": (0.8, 0.9), "outcome": (1.0, 1.0)},
    ),
    Case(
        "everything_into_the_cup",
        everything_into_the_cup,
        "all three loose balls are gathered into the cup, two of them past the vase they lay next to; one clean pour",
        success=True,
        high=96,
        axes={"plan": (0.66, 0.78), "outcome": (1.0, 1.0), "staging": (1.0, 1.0)},
    ),
    Case(
        "farther_container_for_each_ball",
        farther_container_for_each_ball,
        "every loose ball is carried to the container that is farther away; one clean pour",
        success=True,
        high=95,
        axes={"plan": (0.6, 0.72), "outcome": (1.0, 1.0), "staging": (1.0, 1.0)},
    ),
    Case(
        "tips_twice",
        tips_twice,
        "gathers well, but tips the cup, stops short, levels it and tips again",
        success=True,
        high=98,
        axes={"economy": (0.6, 0.75), "outcome": (1.0, 1.0), "staging": (1.0, 1.0)},
    ),
    Case(
        "pours_off_centre",
        pours_off_centre,
        "tips with the cup 7 cm from the vase's axis; two balls bounce onto the table and are put in by hand",
        success=True,
        high=96.5,
        axes={"staging": (0.7, 0.85), "care": (0.6, 0.75), "outcome": (1.0, 1.0)},
    ),
    Case(
        "loses_two_balls",
        loses_two_balls,
        "same off-centre pour, the two balls stay on the table",
        success=False,
        high=60,
        axes={"outcome": (0.5, 0.65)},
    ),
    Case(
        "every_ball_by_hand",
        every_ball_by_hand,
        "gathers well, then picks the five balls out of the cup one by one and never pours",
        success=False,
        high=88,
        axes={"staging": (0.0, 0.0), "outcome": (1.0, 1.0)},
    ),
]
