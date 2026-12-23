"""Scripted episodes for fasten_screws_thread_by_thread (three nuts, each onto the bolt of its colour).

A thread takes three turns (6 pi rad, 56.5 rad for the three nuts); the gripper turns half a turn per grasp.
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
TIP = np.array([0.0, 0.0, 0.052])  # top of the thread above the bolt origin (frames.tip)
SEAT = np.array([0.0, 0.0, 0.02])  # where a fastened nut sits (frames.seat)
MEET = 0.0095  # nut centre above the tip when its lower face meets the thread (half the nut height)
THREAD = 6 * np.pi  # radians from first contact to the seat
STEP = np.pi / 8  # radians turned per control step
HALF_TURNS = [np.pi] * 6
# Quarter turns, and after one turn down the nut is backed off again before it is run home.
FIDGETY = [np.pi / 2] * 4 + [-np.pi / 2] * 4 + [np.pi / 2] * 12


def _pose(angle, lean=0.0):
    """Nut turned ``angle`` about the bolt axis and tipped ``lean`` away from level."""
    return np.array(
        [
            np.cos(angle / 2) * np.cos(lean / 2),
            np.cos(angle / 2) * np.sin(lean / 2),
            np.sin(angle / 2) * np.sin(lean / 2),
            np.sin(angle / 2) * np.cos(lean / 2),
        ]
    )


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(4)

    def take(arm, nut, steps=6):
        s.grasp(arm, nut, steps)
        s.grip[arm] = 0.3

    def let_go(arm, nut):
        s.grip[arm] = 1.0
        s.release(nut, 1)

    def fasten(nut, bolt, turns, crooked=0.0, force=0.05):
        arm = "left" if s.pos[bolt][0] < 0 else "right"
        tip, seat = s.pos[bolt] + TIP, s.pos[bolt] + SEAT
        hold = {(f"{arm}_gripper", nut): 0.02}
        top, bottom = tip[2] + MEET, seat[2] + 0.001
        take(arm, nut)
        s.carry(arm, nut, tip + [0.0, 0.0, 0.03], 12, release=False)
        s.quat[nut] = _pose(0.0, crooked)
        s.move({nut: tip + [0.0, 0.0, MEET], f"{arm}_ee": tip + UP}, 3, contacts={**hold, (nut, bolt): 0.05})
        angle = net = 0.0
        for index, turn in enumerate(turns):
            if index:
                take(arm, nut, 2)
            for _ in range(int(round(abs(turn) / STEP))):
                angle += STEP
                net += np.sign(turn) * STEP
                done = net / THREAD
                lean = crooked * float(np.clip(2.0 - 3.0 * done, 0.0, 1.0))  # a crooked nut straightens half-way down
                s.pos[nut] = np.array([tip[0], tip[1], top + done * (bottom - top)])
                s.pos[f"{arm}_ee"] = s.pos[nut] + UP
                s.quat[nut] = _pose(angle, lean)
                s.step(1, contacts={**hold, (nut, bolt): force if lean > 0 else 0.05})
            let_go(arm, nut)

    if strategy == "crooked":
        for index in (0, 1, 2):
            fasten(f"nut{index}", f"bolt{index}", HALF_TURNS, crooked=0.25, force=1.5)
    elif strategy == "fidgety":
        for index in (0, 1, 2):
            fasten(f"nut{index}", f"bolt{index}", FIDGETY)
    elif strategy == "swapped":
        for nut, bolt in (("nut0", "bolt0"), ("nut1", "bolt2"), ("nut2", "bolt1")):
            fasten(nut, bolt, HALF_TURNS)
    else:
        for index in (0, 2, 1) if strategy == "zigzag" else (0, 1, 2):
            fasten(f"nut{index}", f"bolt{index}", HALF_TURNS)
    s.go_home()
    s.step(6)
    return s.build()


def level_starts_half_turns(compiled):
    return _play(compiled, "expert")


def crooked_starts_forced_down(compiled):
    return _play(compiled, "crooked")


def quarter_turns_and_backing_off(compiled):
    return _play(compiled, "fidgety")


def far_nut_second(compiled):
    return _play(compiled, "zigzag")


def swaps_two_colours(compiled):
    return _play(compiled, "swapped")


CASES = [
    Case(
        "level_starts_half_turns",
        level_starts_half_turns,
        "takes the nuts left to right, starts each one level, runs it down in six half turns",
        success=True,
    ),
    Case(
        "crooked_starts_forced_down",
        crooked_starts_forced_down,
        "starts every nut a quarter radian off level and forces it until it straightens; same seated nuts",
        success=True,
        high=95,
        axes={"staging": (0.55, 0.8), "care": (0.55, 0.8), "outcome": (1.0, 1.0)},
    ),
    Case(
        "quarter_turns_and_backing_off",
        quarter_turns_and_backing_off,
        "quarter turns per grasp, and backs every nut off a full turn before running it home",
        success=True,
        high=98,
        axes={"economy": (0.55, 0.8), "outcome": (1.0, 1.0), "plan": (1.0, 1.0)},
    ),
    Case(
        "far_nut_second",
        far_nut_second,
        "fetches the left nut, then the right one, then the middle one; same seated nuts",
        success=True,
        high=83,
        axes={"plan": (0.0, 0.1), "outcome": (1.0, 1.0)},
    ),
    Case(
        "swaps_two_colours",
        swaps_two_colours,
        "seats all three nuts, two of them on each other's bolt",
        success=False,
        high=35,
        axes={"outcome": (0.1, 0.4)},
    ),
]
