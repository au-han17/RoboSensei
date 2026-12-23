"""Scripted episodes for echo_melody (repeat a six-note tune with two mallets)."""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

HEAD = np.array([0.0, 0.10, 0.0])  # mallet head ahead of the handle
BAR_X = (-0.184, -0.131, -0.079, -0.026, 0.026, 0.079, 0.131, 0.184)
TUNE = [2, 2, 5, 3, 0, 7]
HANDS = {"left": "mallet0", "right": "mallet1"}


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(3)
    if strategy == "fidget":
        s.reach("left", s.pos["mallet0"], 8)
    s.step(12)
    s.mark("demo_done")
    s.step(2)
    bars = [s.pos["xylophone"] + np.array([x, 0.0, 0.02]) for x in BAR_X]
    notes = [2, 2, 4, 3, 0, 7] if strategy == "wrong_note" else TUNE
    rests = {mallet: s.pos[mallet].copy() for mallet in HANDS.values()}
    s.grasp("left", "mallet0")
    s.grasp("right", "mallet1")
    grip = {("left_gripper", "mallet0"): 0.02, ("right_gripper", "mallet1"): 0.02}

    def pose(arm, note, height):
        spot = bars[note] - HEAD + [0.0, 0.0, height]
        return {HANDS[arm]: spot, f"{arm}_ee": spot + [0.0, 0.0, 0.10]}

    def side(note):
        return "left" if (note <= 3 or strategy == "one_hand") else "right"

    first: dict[str, int] = {}
    for note in notes:
        first.setdefault(side(note), note)
    hover: dict[str, np.ndarray] = {}
    for arm, note in first.items():
        hover.update(pose(arm, note, 0.05))
    if "right" not in first:
        hover.update(pose("right", 6, 0.05))
    s.move(hover, 8, lift=0.05, contacts=grip)
    for note in notes:
        arm = side(note)
        s.move(pose(arm, note, 0.05), 4, contacts=grip)
        s.move(pose(arm, note, 0.005), 2, contacts={**grip, (HANDS[arm], "xylophone"): 0.1})
        s.move(pose(arm, note, 0.05), 2, contacts=grip)
    back = {}
    for arm, mallet in HANDS.items():
        back.update({mallet: rests[mallet], f"{arm}_ee": rests[mallet] + [0.0, 0.0, 0.1]})
    s.move(back, 10, lift=0.05, contacts=grip)
    s.release("mallet0", 1)
    s.release("mallet1", 1)
    s.go_home()
    s.step(6)
    return s.build()


def two_hands(compiled):
    return _play(compiled, "expert")


def one_hand(compiled):
    return _play(compiled, "one_hand")


def wrong_note(compiled):
    return _play(compiled, "wrong_note")


def moves_while_listening(compiled):
    return _play(compiled, "fidget")


CASES = [
    Case("two_hands", two_hands, "repeats the tune, each note with the hand on its side", success=True),
    Case(
        "one_hand",
        one_hand,
        "plays the right tune with the left mallet only",
        success=True,
        high=95,
        axes={"plan": (0.6, 0.8), "outcome": (1.0, 1.0)},
    ),
    Case("wrong_note", wrong_note, "third note one bar off", success=False, high=98.5, axes={"plan": (0.7, 0.95)}),
    Case(
        "moves_while_listening",
        moves_while_listening,
        "reaches for a mallet while the tune is still being played",
        success=False,
        high=97,
        breaks=("still_while_listening",),
    ),
]
