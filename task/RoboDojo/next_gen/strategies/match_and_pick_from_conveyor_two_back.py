"""Scripted episodes for match_and_pick_from_conveyor_two_back.

Seven objects ride past, one every three seconds: other0, other1, match0, other2, match1, match2, other3.
Each crosses the reachable stretch in four seconds and a pick takes an arm about five (dt = 0.05 s).
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario, initial_layout

STREAM = ["match0", "match1", "match2", "other0", "other1", "other2", "other3"]
ARRIVAL_S = [9.0, 15.0, 18.0, 3.0, 6.0, 12.0, 21.0]
FEED, ENTRY, END = -0.60, -0.19, 0.22  # along the belt, from its middle: feed point, start of the reach, end
SPEED = 0.38 / 80.0  # metres per step: the reachable stretch takes 80 steps
REACH, CARRY = 10, 60
HOVER = np.array([0.0, 0.0, 0.10])

# (arm, object, step at which it is grasped); match0, match1 and match2 arrive at steps 180, 300 and 360
READY = [("left", "match0", 184), ("right", "match1", 304), ("left", "match2", 364)]
LATE = [("left", "match0", 215), ("right", "match1", 335), ("left", "match2", 395)]
ONE_ARM = [("left", "match0", 184), ("left", "match1", 304), ("left", "match2", 384)]
TWO_ONLY = [("left", "match0", 184), ("right", "match1", 304)]
WITH_A_NON_MATCH = [
    ("left", "match0", 184),
    ("right", "other2", 244),
    ("left", "match1", 304),
    ("right", "match2", 364),
]
EVERYTHING = [
    ("left", "other0", 64),
    ("right", "other1", 124),
    ("left", "match0", 184),
    ("right", "other2", 244),
    ("left", "match1", 304),
    ("right", "match2", 364),
    ("left", "other3", 424),
]


def _play(compiled, plan, wait_at_belt=True):
    """Objects ride the belt until somebody takes them, and drop off its end if nobody does."""
    arrive = {name: int(round(t / 0.05)) for name, t in zip(STREAM, ARRIVAL_S, strict=True)}
    belt = initial_layout(compiled.spec)["belt"]
    s = Scenario(compiled, start={name: belt + [FEED, 0.0, 0.04] for name in STREAM})
    jobs = {arm: [job for job in plan if job[0] == arm] for arm in ("left", "right")}
    taken: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    wait = {"left": belt + [ENTRY + 0.02, 0.0, 0.14], "right": belt + [ENTRY + 0.09, 0.0, 0.14]}
    if not wait_at_belt:
        wait = {arm: s.home[f"{arm}_ee"] for arm in ("left", "right")}
    for t in range(1, 500):
        for name in STREAM:
            if name not in taken:
                ride = ENTRY + SPEED * (t - arrive[name])
                s.pos[name] = belt + [min(max(ride, FEED), END), 0.0, 0.04 if ride < END else -0.47]
        for arm in ("left", "right"):
            ee = f"{arm}_ee"
            active = [job for job in jobs[arm] if job[2] - REACH <= t <= job[2] + CARRY + 2]
            if not active:
                goal = wait[arm] if any(job[2] > t for job in jobs[arm]) else s.home[ee]
                s.pos[ee] = s.pos[ee] + np.clip(goal - s.pos[ee], -0.03, 0.03)
                continue
            _, name, grasp = active[0]
            if t < grasp:
                s.pos[ee] = s.pos[ee] + (s.pos[name] + HOVER - s.pos[ee]) / (grasp - t + 1)
            elif t == grasp:
                slot = [-0.09 + 0.06 * (len(taken) % 4), 0.06 * (len(taken) // 4), 0.02]  # rows of four in the tray
                taken[name] = (s.pos[name].copy(), s.region("tray_in") + slot)
                s.holding[name] = arm
            if grasp <= t <= grasp + CARRY:
                begin, goal = taken[name]
                alpha = (t - grasp) / CARRY
                s.pos[name] = begin + alpha * (goal - begin) + [0.0, 0.0, 0.10 * np.sin(np.pi * alpha)]
                s.pos[ee] = s.pos[name] + HOVER
            if t == grasp + CARRY + 1:
                s.holding.pop(name, None)
        held = {(f"{arm}_gripper", name): 0.02 for name, arm in s.holding.items()}
        s.step(contacts=held)
    s.go_home()
    s.step(6)
    return s.build()


def a_hand_ready_for_each(compiled):
    return _play(compiled, READY)


def hands_wait_at_home(compiled):
    return _play(compiled, LATE, wait_at_belt=False)


def one_arm(compiled):
    return _play(compiled, ONE_ARM)


def misses_the_third(compiled):
    return _play(compiled, TWO_ONLY)


def takes_a_non_match(compiled):
    return _play(compiled, WITH_A_NON_MATCH)


def takes_everything(compiled):
    return _play(compiled, EVERYTHING)


CASES = [
    Case(
        "a_hand_ready_for_each",
        a_hand_ready_for_each,
        "takes the three two-back repeats, with a free hand waiting where each one comes into reach",
        success=True,
    ),
    Case(
        "hands_wait_at_home",
        hands_wait_at_home,
        "same three picks, but the arms leave home only once a match is on the stretch",
        success=True,
        high=93,
        axes={"staging": (0.2, 0.45), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "one_arm",
        one_arm,
        "same three picks with the left arm alone: it is still carrying when the third match arrives",
        success=True,
        high=97.5,
        axes={"staging": (0.6, 0.72), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "misses_the_third",
        misses_the_third,
        "takes the first two repeats and lets the third ride past",
        success=False,
        high=53,
        axes={"plan": (0.6, 0.72)},
    ),
    Case(
        "takes_a_non_match",
        takes_a_non_match,
        "also takes the fourth object, which repeats nothing, and puts it into the tray",
        success=False,
        high=56.5,
        breaks=("only_matches_are_lifted",),
        axes={"plan": (0.6, 0.72), "outcome": (0.0, 0.3)},
    ),
    Case(
        "takes_everything",
        takes_everything,
        "no memory at all: every object that comes by is taken and put into the tray",
        success=False,
        high=34.5,
        breaks=("only_matches_are_lifted",),
        axes={"plan": (0.0, 0.0), "outcome": (0.0, 0.0), "economy": (0.38, 0.48)},
    ),
]
