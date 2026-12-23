"""Scripted episodes for put_bottles_into_dustbin_relay.

Bottles 0 and 1 stand within the left arm's reach, bottles 2 to 4 have to come over the middle of the
table. Each arm is a routine that advances one control step at a time, so which arm waits for which is
what the strategy says and not a side effect of the order of the helper calls.

The spec scores how the two arms overlap in time, so the episodes are paced like its own relay model:
every arm move at 0.25 m/s whether the hand is full or empty, 0.75 s to close or open a gripper.
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

SPEED = 0.25  # m/s
CLOSE = OPEN = 15  # steps a gripper takes on a bottle
BOTH = 5  # steps both hands are on a bottle that is passed
GRIP = {"left": np.array([-0.03, 0.0, 0.10]), "right": np.array([0.03, 0.0, 0.10])}  # tool centre on a held bottle
NEAR, FAR = ["bottle0", "bottle1"], ["bottle2", "bottle3", "bottle4"]
LANDING = [(-0.06, -0.04), (0.05, -0.05), (0.0, 0.06), (-0.05, 0.05), (0.06, 0.02)]  # where they come to lie in the bin
SHORT = np.array([0.30, 0.0, 0.0])  # this far from the middle of the bin, on the table side
DONE = object()


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(4)
    middle = np.array(compiled.spec.points["handover"], dtype=float)
    if strategy == "off_the_middle":  # the left arm reaches across to the right half of the table
        middle = middle + [0.20, 0.0, 0.0]
    over_the_bin = s.pos["bin"] + [0.0, 0.0, 0.75]
    offered, asked, routines = set(), [], []

    def hands(bottle):
        return s.holding.get(bottle, [])

    def hold(arm, bottle):
        s.holding[bottle] = [*hands(bottle), arm]

    def let_go(arm, bottle):
        s.holding[bottle] = [hand for hand in hands(bottle) if hand != arm]
        if not s.holding[bottle]:
            del s.holding[bottle]

    def pause(steps):
        for _ in range(steps):
            yield

    def travel(arm, goal, bottle=None, lift=0.0):
        begin, end = s.pos[f"{arm}_ee"].copy(), np.asarray(goal, dtype=float) + GRIP[arm]
        steps = max(1, int(round(np.linalg.norm(end - begin) / (SPEED * s.dt))))
        for index in range(1, steps + 1):
            alpha = index / steps
            s.pos[f"{arm}_ee"] = begin + alpha * (end - begin) + [0.0, 0.0, lift * np.sin(np.pi * alpha)]
            if bottle:
                s.pos[bottle] = s.pos[f"{arm}_ee"] - GRIP[arm]
            yield

    def pick(arm, bottle):
        yield from travel(arm, s.pos[bottle])
        yield from pause(CLOSE)
        hold(arm, bottle)

    def fall(bottle, landing):
        begin = s.pos[bottle].copy()
        for index in range(1, 5):
            s.pos[bottle] = begin + (landing - begin) * index / 4
            yield

    def left_arm(order):
        for count, bottle in enumerate(order):
            if bottle in NEAR:
                yield from pick("left", bottle)
            else:
                yield from travel("left", middle)
                asked.append(bottle)
                while bottle not in offered:  # stands at the middle with an empty hand
                    yield
                if strategy == "on_the_table":
                    yield from pick("left", bottle)
                else:
                    yield from pause(CLOSE - BOTH)
                    hold("left", bottle)
                    while "right" in hands(bottle):
                        yield
            short = strategy == "tossed" or (strategy == "one_missed" and count == 3)
            landing = s.pos["bin"] + [*LANDING[count], 0.03]
            if strategy == "one_missed" and count == 3:  # hits the rim and ends on the floor
                landing = s.pos["bin"] + [0.32, -0.12, 0.03]
            yield from travel("left", over_the_bin + short * SHORT, bottle, lift=0.05)
            yield from pause(OPEN)
            let_go("left", bottle)
            routines.append(fall(bottle, landing))
            yield
        yield from travel("left", s.home["left_ee"] - GRIP["left"])

    def right_arm(order):
        for count, bottle in enumerate(order):
            while strategy == "one_at_a_time" and bottle not in asked:  # only starts when the left arm is waiting
                yield
            yield from pick("right", bottle)
            if strategy == "on_the_table":  # set down in a row across the middle
                yield from travel("right", [middle[0], middle[1] + 0.09 * (count - 1), 0.02], bottle, lift=0.05)
                yield from pause(OPEN)
                let_go("right", bottle)
                offered.add(bottle)
                continue
            yield from travel("right", middle, bottle, lift=0.03)
            offered.add(bottle)
            while "left" not in hands(bottle):  # holds it out at the middle
                yield
            yield from pause(BOTH)
            let_go("right", bottle)
        yield from travel("right", s.home["right_ee"] - GRIP["right"])

    far = FAR[::-1] if strategy == "far_first" else FAR
    near = [*NEAR]
    if strategy == "other_order":  # as quick as the reference; the right hand is the first to move a bottle
        near, far = ["bottle1", "bottle0"], ["bottle3", "bottle2", "bottle4"]
    routines += [left_arm([*far, *near] if strategy == "far_first" else [*near, *far]), right_arm(far)]
    while routines:
        for routine in list(routines):
            if next(routine, DONE) is DONE:
                routines.remove(routine)
        s.step()
    s.step(6)
    return s.build()


def near_bottles_first(compiled):
    return _play(compiled, "expert")


def far_bottles_first(compiled):
    return _play(compiled, "far_first")


def second_bottle_first(compiled):
    return _play(compiled, "other_order")


def one_arm_at_a_time(compiled):
    return _play(compiled, "one_at_a_time")


def handed_over_on_the_table(compiled):
    return _play(compiled, "on_the_table")


def passed_off_the_middle(compiled):
    return _play(compiled, "off_the_middle")


def tossed_from_the_table_edge(compiled):
    return _play(compiled, "tossed")


def one_bottle_beside_the_bin(compiled):
    return _play(compiled, "one_missed")


CASES = [
    Case(
        "near_bottles_first",
        near_bottles_first,
        "the left arm starts on the two bottles it reaches while the right arm brings the others to the middle",
        success=True,
    ),
    Case(
        "far_bottles_first",
        far_bottles_first,
        "same hand-overs, but the left arm first stands waiting for the farthest bottle",
        success=True,
        high=82,
        axes={"plan": (0.0, 0.05), "staging": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "second_bottle_first",
        second_bottle_first,
        "another order that is just as quick: the left arm starts with its other near bottle, and the right "
        "hand, fetching a far one, is the first to move a bottle",
        success=True,
        equal=True,
        axes={"plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "one_arm_at_a_time",
        one_arm_at_a_time,
        "the right arm only fetches a bottle once the left arm stands waiting for it",
        success=True,
        high=98.5,
        axes={"economy": (0.73, 0.83), "plan": (1.0, 1.0), "staging": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "handed_over_on_the_table",
        handed_over_on_the_table,
        "the right arm sets the far bottles down at the middle and the left arm picks them up there",
        success=True,
        high=89.5,
        axes={"staging": (0.15, 0.25), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "passed_off_the_middle",
        passed_off_the_middle,
        "the bottles change hands 20 cm to the right of the hand-over point",
        success=True,
        high=98,
        axes={"staging": (0.65, 0.76), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "tossed_from_the_table_edge",
        tossed_from_the_table_edge,
        "every bottle is let go 30 cm short of the bin and flies in",
        success=True,
        high=98,
        axes={"staging": (0.62, 0.72), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "one_bottle_beside_the_bin",
        one_bottle_beside_the_bin,
        "the fourth bottle is let go short, hits the rim and ends on the floor",
        success=False,
        high=63,
        axes={"outcome": (0.53, 0.63), "care": (0.17, 0.27)},
    ),
]
