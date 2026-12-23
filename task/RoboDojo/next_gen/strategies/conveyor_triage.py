"""Scripted episodes for conveyor_triage (seven objects ride past; toy cars are worth most, pens nothing)."""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

STREAM = ["car0", "car1", "car2", "watch0", "watch1", "pen0", "pen1"]
ARRIVAL_S = [3.0, 6.5, 7.0, 4.0, 7.5, 5.0, 10.0]
BELT = np.array([0.0, 0.14, 0.02])
SPEED = 0.38 / 70.0  # metres per step: the reachable stretch takes 70 steps
CARRY, REACH = 36, 10

BEST = [("left", "car0", 62), ("right", "watch0", 82), ("left", "car1", 134), ("right", "car2", 146)]
LATE = [("left", "car0", 120), ("right", "watch0", 140), ("left", "car1", 190), ("right", "car2", 200)]
ONE_ARM = [("left", "car0", 62), ("left", "car1", 134), ("left", "car2", 180)]
WITH_A_PEN = [
    ("left", "car0", 62),
    ("right", "watch0", 82),
    ("left", "pen0", 104),
    ("right", "car1", 134),
    ("left", "watch1", 160),
]


def _play(compiled, plan, wait_at_belt=True):
    """``plan``: (arm, object, step at which it is grasped). Objects ride the belt until somebody takes them."""
    arrive = {name: int(round(t / 0.05)) for name, t in zip(STREAM, ARRIVAL_S, strict=True)}
    s = Scenario(compiled, start={name: BELT + [-0.60, 0.0, 0.02] for name in STREAM})
    trays = {"car": "bin0", "watch": "bin1", "pen": "bin1"}
    jobs = {arm: [job for job in plan if job[0] == arm] for arm in ("left", "right")}
    taken: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    count = {"bin0": 0, "bin1": 0}
    wait = {"left": BELT + [-0.17, 0.0, 0.14], "right": BELT + [-0.10, 0.0, 0.14]}
    if not wait_at_belt:
        wait = {arm: s.home[f"{arm}_ee"] for arm in ("left", "right")}
    for t in range(1, 330):
        for name in STREAM:
            if name not in taken and t >= arrive[name]:
                s.pos[name] = BELT + [-0.19 + SPEED * (t - arrive[name]), 0.0, 0.02]
        for arm in ("left", "right"):
            ee = f"{arm}_ee"
            active = [job for job in jobs[arm] if job[2] - REACH <= t <= job[2] + CARRY + 2]
            if not active:
                goal = wait[arm] if any(job[2] > t for job in jobs[arm]) else s.home[ee]
                s.pos[ee] = s.pos[ee] + np.clip(goal - s.pos[ee], -0.03, 0.03)
                continue
            _, name, grasp = active[0]
            if t < grasp:
                s.pos[ee] = s.pos[ee] + (s.pos[name] + [0.0, 0.0, 0.10] - s.pos[ee]) / (grasp - t + 1)
            elif t == grasp:
                tray = trays[name.rstrip("0123456789")]
                taken[name] = (s.pos[name].copy(), s.region(tray) + [-0.06 + 0.06 * count[tray], 0.0, 0.02])
                count[tray] += 1
                s.holding[name] = arm
            if grasp <= t <= grasp + CARRY:
                begin, goal = taken[name]
                alpha = (t - grasp) / CARRY
                s.pos[name] = begin + alpha * (goal - begin) + [0.0, 0.0, 0.10 * np.sin(np.pi * alpha)]
                s.pos[ee] = s.pos[name] + [0.0, 0.0, 0.10]
            if t == grasp + CARRY + 1:
                s.holding.pop(name, None)
        s.step()
    s.go_home()
    s.step(6)
    return s.build()


def best_set_two_arms(compiled):
    return _play(compiled, BEST)


def late_catches(compiled):
    return _play(compiled, LATE, wait_at_belt=False)


def one_arm(compiled):
    return _play(compiled, ONE_ARM)


def takes_a_pen(compiled):
    return _play(compiled, WITH_A_PEN)


CASES = [
    Case(
        "best_set_two_arms",
        best_set_two_arms,
        "waits at the belt and catches the most valuable catchable set early",
        success=True,
    ),
    Case(
        "late_catches",
        late_catches,
        "same catches, each at the last moment, hands starting from home",
        success=True,
        high=92,
        axes={"staging": (0.0, 0.4), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case("one_arm", one_arm, "works the belt with one arm and misses the watch", success=False, high=70),
    Case(
        "takes_a_pen",
        takes_a_pen,
        "grabs whatever arrives, a worthless pen included, and loses a car for it",
        success=False,
        high=60,
        breaks=("pens_stay_on_the_belt",),
    ),
]
