"""Scripted episodes for play_Xylophone_melody (melody 0 2 4 7 5 4 2 0 with one mallet in each hand).

The least hand travel has the left hand play bars 0, 2 and 4 on the way up and down, and the right hand the two
high notes 7 and 5 (0.525 m between notes; everything with one hand is 0.736 m).
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

HEAD = np.array([0.0, 0.10, 0.0])  # mallet head ahead of the handle
OVER = np.array([0.0, 0.0, 0.10])  # hand above the handle it holds
BAR_X = (-0.184, -0.131, -0.079, -0.026, 0.026, 0.079, 0.131, 0.184)
MELODY = [0, 2, 4, 7, 5, 4, 2, 0]
BEST = "LLLRRLLL"
HANDS = {"L": ("left", "mallet0"), "R": ("right", "mallet1")}
BEAT = 8  # steps from one note to the next
HESITANT = (0, 0, 6, 16, 0, 10, 0, 4)  # extra steps of hovering before each note


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(4)
    bars = [s.pos["xylophone"] + np.array([x, 0.0, 0.02]) for x in BAR_X]
    rests = {mallet: s.pos[mallet].copy() for _, mallet in HANDS.values()}
    notes = [0, 2, 3, 7, 5, 4, 2, 0] if strategy == "wrong_note" else MELODY
    sticking = "LLLLLLLL" if strategy in ("one_hand", "one_mallet") else BEST
    strike = 1.4 if strategy == "hammer" else 0.1
    grip = {}

    def pose(hand, note, height):
        arm, mallet = HANDS[hand]
        spot = bars[note] - HEAD + [0.0, 0.0, height]
        return {mallet: spot, f"{arm}_ee": spot + OVER}

    def take(hand):
        arm, mallet = HANDS[hand]
        s.grasp(arm, mallet)
        grip[(f"{arm}_gripper", mallet)] = 0.02

    def play(hand, note, wait=0, also=None):
        """One beat: over the bar, down, up again. ``also`` is where other things get to during the beat."""
        mallet = HANDS[hand][1]
        also = also or {}
        begin = {name: s.pos[name].copy() for name in also}

        def targets(height, share):
            return {
                **pose(hand, note, height),
                **{name: begin[name] + share * (goal - begin[name]) for name, goal in also.items()},
            }

        s.move(targets(0.05, 0.5), BEAT - 4, contacts=grip)
        s.step(wait, contacts=grip)
        s.move(targets(0.005, 0.75), 2, contacts={**grip, (mallet, "xylophone"): strike})
        s.move(targets(0.05, 1.0), 2, contacts=grip)

    def fetch(beat):
        """The right hand's errand during the first three beats: reach its mallet, lift it, bring it over bar 7."""
        goal = pose("R", 7, 0.05)["mallet1"]
        if beat == 0:
            return {"right_ee": rests["mallet1"] + OVER}
        s.holding["mallet1"] = "right"
        grip[("right_gripper", "mallet1")] = 0.02
        spot = (rests["mallet1"] + goal) / 2 + [0.0, 0.0, 0.04] if beat == 1 else goal
        return {"mallet1": spot, "right_ee": spot + OVER}

    take("L")
    ready = pose("L", notes[0], 0.05)
    if strategy not in ("late_mallet", "one_mallet"):
        take("R")
        if strategy == "one_hand":  # the right mallet is held clear of the bars and never used
            ready.update({"mallet1": rests["mallet1"] + OVER, "right_ee": rests["mallet1"] + 2 * OVER})
        else:
            ready.update(pose("R", 7, 0.05))  # each mallet waits over its first note
    s.move(ready, 8, lift=0.05, contacts=grip)
    for beat, (hand, note) in enumerate(zip(sticking, notes, strict=True)):
        wait = HESITANT[beat] if strategy == "hesitant" else 0
        play(hand, note, wait, fetch(beat) if strategy == "late_mallet" and beat < 3 else None)
    back = {}
    for arm, mallet in HANDS.values():
        if mallet in s.holding:
            back.update({mallet: rests[mallet], f"{arm}_ee": rests[mallet] + OVER})
    s.move(back, 10, lift=0.05, contacts=grip)
    for mallet in list(s.holding):
        s.release(mallet, 1)
    s.go_home()
    s.step(6)
    return s.build()


def best_sticking(compiled):
    return _play(compiled, "expert")


def one_hand(compiled):
    return _play(compiled, "one_hand")


def hesitates_before_jumps(compiled):
    return _play(compiled, "hesitant")


def hammers_the_bars(compiled):
    return _play(compiled, "hammer")


def starts_with_one_mallet(compiled):
    return _play(compiled, "late_mallet")


def wrong_note(compiled):
    return _play(compiled, "wrong_note")


def one_mallet_only(compiled):
    return _play(compiled, "one_mallet")


CASES = [
    Case(
        "best_sticking",
        best_sticking,
        "even tempo, left hand on bars 0 to 4, right hand on the two high notes",
        success=True,
    ),
    Case(
        "one_hand",
        one_hand,
        "both mallets in hand, the right tune in the same tempo, every note with the left mallet",
        success=True,
        high=96,
        axes={"plan": (0.6, 0.7), "economy": (0.9, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "hesitates_before_jumps",
        hesitates_before_jumps,
        "right notes and hands, but hovers before the jumps: the gaps between notes are uneven",
        success=True,
        high=99,
        axes={"outcome": (0.85, 0.95), "plan": (1.0, 1.0)},
    ),
    Case(
        "hammers_the_bars",
        hammers_the_bars,
        "right notes, hands and tempo, every strike far too hard",
        success=True,
        high=99,
        axes={"care": (0.6, 0.75), "outcome": (1.0, 1.0), "plan": (1.0, 1.0)},
    ),
    Case(
        "starts_with_one_mallet",
        starts_with_one_mallet,
        "starts the tune while the right hand is still fetching its mallet; tempo and notes are right",
        success=True,
        high=87,
        axes={"staging": (0.0, 0.0), "outcome": (1.0, 1.0), "plan": (1.0, 1.0)},
    ),
    Case(
        "wrong_note",
        wrong_note,
        "third note one bar off",
        success=False,
        high=99,
        axes={"outcome": (0.9, 0.97), "plan": (0.85, 0.95)},
    ),
    Case(
        "one_mallet_only",
        one_mallet_only,
        "never picks up the second mallet and plays the whole tune with the left one",
        success=False,
        high=33,
        axes={"staging": (0.0, 0.0)},
    ),
]
