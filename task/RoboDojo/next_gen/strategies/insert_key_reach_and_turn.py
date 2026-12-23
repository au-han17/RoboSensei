"""Scripted episodes for insert_key_reach_and_turn.

Nominal scene: the key lies on the right, the lock stands on the left, so the right hand picks the key up and has
to pass it on. One more scene puts the lock near the middle, where the right hand can do everything.
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
KEYHOLE = np.array([0.0, 0.0, 0.055])  # frames.keyhole.nominal
CENTRE = np.array([0.0, -0.10, 0.20])  # points.centre: where the key changes hands
HEADING = 2.6  # heading of the lock (randomised by the task); a 60 degree turn from here crosses +-pi
TURN = 1.047
LOCK_IN_REACH = (0.05, 0.05, 0.02)  # a lock the right hand reaches as well


def _pose(yaw, lean=0.0):
    """Key at heading ``yaw``, its blade ``lean`` away from vertical."""
    return np.array(
        [
            np.cos(yaw / 2) * np.cos(lean / 2),
            np.cos(yaw / 2) * np.sin(lean / 2),
            np.sin(yaw / 2) * np.sin(lean / 2),
            np.sin(yaw / 2) * np.cos(lean / 2),
        ]
    )


class Bench(Scenario):
    """The spec's layout with the lock standing at HEADING instead of heading zero."""

    def step(self, count=1, *, contacts=None):
        if not len(self.builder):  # the lock is turned before the episode starts
            self.quat["lock"] = _pose(HEADING)
        super().step(count, contacts=contacts)


def _play(compiled, strategy):
    s = Bench(compiled, start={"lock": LOCK_IN_REACH} if strategy == "needless" else None)
    s.step(4)
    hole = s.pos["lock"] + KEYHOLE

    def grip(arm):
        return {(f"{arm}_gripper", "key"): 0.02}

    def hand_over(giver, taker):
        side = -0.05 if taker == "left" else 0.05
        s.carry(giver, "key", CENTRE, 10, release=False)
        s.move({f"{taker}_ee": CENTRE + [side, 0.0, 0.05]}, 8, contacts=grip(giver))
        s.holding["key"] = [giver, taker]  # both hands on the key: it is never loose
        s.step(2, contacts={**grip(giver), **grip(taker)})
        s.holding["key"] = taker
        s.move({f"{giver}_ee": s.home[f"{giver}_ee"]}, 8, contacts=grip(taker))

    def insert(arm, miss=0.0, lean=0.0, force=0.05):
        s.quat["key"] = _pose(HEADING, lean)  # blade lined up with the keyhole
        s.carry(arm, "key", hole + [miss, 0.0, 0.02], 12, release=False)
        s.step(1, contacts={**grip(arm), ("key", "lock"): force})  # first contact

    def push_home(arm, steps=5):
        touch = {**grip(arm), ("key", "lock"): 0.05}
        s.quat["key"] = _pose(HEADING)
        s.move({"key": hole - [0.0, 0.0, 0.025], f"{arm}_ee": hole + [0.0, 0.0, 0.075]}, steps, contacts=touch)

    def turn(arm, angle=TURN, steps=6):
        touch = {**grip(arm), ("key", "lock"): 0.05}
        for index in range(steps):
            s.quat["key"] = _pose(HEADING + angle * (index + 1) / steps)
            s.step(1, contacts=touch)
        s.release("key")

    if strategy == "across":
        insert("right")
        push_home("right")
        turn("right")
    elif strategy == "jam":
        # Meets the lock 1.5 cm off the keyhole, tilted and hard; lets go and takes the key again twice while
        # working it in. Paced in real time: 5 s of wiggling, 1 s to push home, 1 s to turn.
        hand_over("right", "left")
        insert("left", miss=0.015, lean=0.2, force=1.5)
        for attempt in (1, 2):
            s.release("key")
            s.grasp("left", "key")
            spot = hole + [0.015 - 0.0075 * attempt, 0.0, 0.02]
            s.quat["key"] = _pose(HEADING, 0.2 - 0.1 * attempt)
            s.move({"key": spot, "left_ee": spot + UP}, 40, contacts={**grip("left"), ("key", "lock"): 0.2})
        push_home("left", steps=20)
        turn("left", steps=20)
    else:
        hand_over("right", "left")
        insert("left")
        push_home("left")
        # The short turn still carries the key's heading across +-pi (2.6 -> 3.2 rad).
        turn("left", angle=0.6 if strategy == "short_turn" else TURN)
    s.go_home()
    s.step(6)
    return s.build()


def hands_over_then_turns(compiled):
    return _play(compiled, "expert")


def reaches_across(compiled):
    return _play(compiled, "across")


def needless_handover(compiled):
    return _play(compiled, "needless")


def jams_off_centre(compiled):
    return _play(compiled, "jam")


def stops_short_of_the_turn(compiled):
    return _play(compiled, "short_turn")


CASES = [
    Case(
        "hands_over_then_turns",
        hands_over_then_turns,
        "right hand passes the key to the left, which inserts and turns it",
        success=True,
    ),
    Case(
        "reaches_across",
        reaches_across,
        "the right hand carries the key across the table to the lock on the far side; same final state",
        success=True,
        high=83,
        axes={"plan": (0.0, 0.1), "outcome": (1.0, 1.0)},
    ),
    Case(
        "needless_handover",
        needless_handover,
        "lock within reach of the hand that holds the key, which is handed over all the same",
        success=True,
        high=90,
        axes={"plan": (0.2, 0.5), "outcome": (1.0, 1.0)},
    ),
    Case(
        "jams_off_centre",
        jams_off_centre,
        "right handover, but the key meets the lock off centre, tilted and hard, and takes three grasps to go in",
        success=True,
        high=90,
        axes={
            "staging": (0.4, 0.7),
            "care": (0.55, 0.85),
            "economy": (0.55, 0.85),
            "plan": (1.0, 1.0),
            "outcome": (1.0, 1.0),
        },
    ),
    Case(
        "stops_short_of_the_turn",
        stops_short_of_the_turn,
        "inserts the key squarely but turns it 0.6 rad instead of 1.05, across the +-pi heading",
        success=False,
        high=77,
        axes={"outcome": (0.7, 0.85)},
    ),
]
