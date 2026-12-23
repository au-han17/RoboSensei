"""Scripted episodes for plug_in_charger_two_outlets.

Nominal scene: the strip lies on the left, both chargers to its right. The left hand presses on the middle of the
strip while the right hand plugs charger0 into the far outlet and charger1 into the near one. A contact that lasts
in the simulator lasts here too: the bracing hand on the strip, a seated charger in its outlet.
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
PRONG = 0.015  # prong tips below the charger's centre (frames.prong.nominal)
DEPTH = 0.015  # a seated plug: tips this far below the top of the outlet
BRACE = ("left_gripper", "strip")


def _leaning(lean):
    return np.array([np.cos(lean / 2), np.sin(lean / 2), 0.0, 0.0])


class Bench(Scenario):
    """Contacts that last are recorded on every step: the hand on the strip, a charger sitting in its outlet."""

    def __init__(self, compiled):
        self.lasting = {}
        super().__init__(compiled)

    def step(self, count=1, *, contacts=None):
        super().step(count, contacts={**self.lasting, **(contacts or {})})


def _play(compiled, strategy):
    s = Bench(compiled)
    s.step(4)
    seated = []  # chargers that sit in the strip and move with it

    def centre(outlet, depth=0.0, lean=0.0, miss=0.0):
        """Centre of a charger whose prong tips are ``depth`` below the top of the outlet and ``miss`` off its axis."""
        tips = s.region(f"outlet{outlet}") + [miss, 0.0, -depth]
        return tips + PRONG * np.array([0.0, -np.sin(lean), np.cos(lean)])

    def bring(charger, outlet, lean=0.0, miss=0.0, brace=False):
        """The right hand brings a charger over an outlet; the left hand comes to the strip on the way."""
        s.grasp("right", charger)
        s.quat[charger] = _leaning(lean)
        spot = centre(outlet, -0.03, lean, miss)
        targets = {charger: spot, "right_ee": spot + UP}
        if brace:
            targets["left_ee"] = s.pos["strip"] + [0.0, -0.03, 0.08]
        s.move(targets, 12, lift=0.05, contacts={("right_gripper", charger): 0.02})
        if brace:
            s.lasting[BRACE] = 0.05

    def plug(charger, outlet, lean=0.0, miss=0.0, force=0.05, steps=4, depth=DEPTH, slide=0.0, stuck=False):
        """Down to first contact as it is held, then pushed in and straightened; ``slide`` shoves the strip along.

        A ``stuck`` plug stays as crooked as it arrived.
        """
        hold = {("right_gripper", charger): 0.02}
        spot = centre(outlet, 0.0, lean, miss)
        s.move({charger: spot, "right_ee": spot + UP}, 3, contacts=hold)
        s.step(1, contacts={**hold, (charger, "strip"): force})  # first contact
        for index in range(1, steps + 1):
            share = index / steps
            left = 1.0 if stuck else 1 - share
            for name in ("strip", *seated):
                s.pos[name] = s.pos[name] + [0.0, slide / steps, 0.0]
            s.quat[charger] = _leaning(lean * left)
            spot = centre(outlet, depth * share, lean * left, miss * left)
            s.move({charger: spot, "right_ee": spot + UP}, 1, contacts={**hold, (charger, "strip"): min(force, 0.2)})
        s.lasting[(charger, "strip")] = 0.02
        seated.append(charger)
        s.release(charger)

    def pull_out(charger, outlet):
        s.grasp("right", charger)
        del s.lasting[(charger, "strip")]
        seated.remove(charger)
        spot = centre(outlet, -0.03)
        s.move(
            {charger: spot, "right_ee": spot + UP},
            6,
            contacts={("right_gripper", charger): 0.02, (charger, "strip"): 0.1},
        )

    if strategy == "unbraced":
        bring("charger0", 0)
        plug("charger0", 0, slide=0.02)
        bring("charger1", 2)
        plug("charger1", 2, slide=0.015)
    elif strategy == "crooked":
        # Each plug meets the strip 8 mm off and leaning, is pressed hard and takes 4 s of wiggling to go in.
        bring("charger0", 0, lean=0.25, miss=0.008, brace=True)
        plug("charger0", 0, lean=0.25, miss=0.008, force=1.2, steps=80)
        bring("charger1", 2, lean=0.25, miss=0.008)
        plug("charger1", 2, lean=0.25, miss=0.008, force=1.2, steps=80)
    elif strategy == "middle_first":
        bring("charger0", 1, brace=True)
        plug("charger0", 1)
        bring("charger1", 2)
        s.step(20, contacts={("right_gripper", "charger1"): 0.02})  # no room beside the charger in the middle
        s.carry("right", "charger1", s.pos["strip"] + [0.05, -0.10, 0.0], 10)
        pull_out("charger0", 1)
        plug("charger0", 0)
        bring("charger1", 2)
        plug("charger1", 2)
    elif strategy == "neighbours":
        # The second charger is forced in beside the one in the middle and is left leaning, 5 mm deep.
        bring("charger0", 1, brace=True)
        plug("charger0", 1)
        bring("charger1", 2, lean=0.3, miss=0.006)
        plug("charger1", 2, lean=0.3, miss=0.006, force=1.5, steps=20, depth=0.005, stuck=True)
    else:
        bring("charger0", 0, brace=True)
        plug("charger0", 0)
        bring("charger1", 2)
        plug("charger1", 2)
    s.lasting.pop(BRACE, None)
    s.go_home()
    s.step(6)
    return s.build()


def braced_and_straight(compiled):
    return _play(compiled, "expert")


def unbraced_strip_slides(compiled):
    return _play(compiled, "unbraced")


def comes_in_crooked(compiled):
    return _play(compiled, "crooked")


def middle_outlet_first(compiled):
    return _play(compiled, "middle_first")


def neighbouring_outlets(compiled):
    return _play(compiled, "neighbours")


CASES = [
    Case(
        "braced_and_straight",
        braced_and_straight,
        "left hand on the strip, right hand plugs the outer outlets, each plug straight in",
        success=True,
    ),
    Case(
        "unbraced_strip_slides",
        unbraced_strip_slides,
        "same outlets and straight plugs, but nothing holds the strip and it is shoved 3.5 cm",
        success=True,
        high=97,
        axes={"care": (0.3, 0.55), "outcome": (1.0, 1.0), "staging": (1.0, 1.0)},
    ),
    Case(
        "comes_in_crooked",
        comes_in_crooked,
        "braced, right outlets, but each plug arrives off centre and leaning and is forced and wiggled in",
        success=True,
        high=95,
        axes={"staging": (0.45, 0.65), "care": (0.85, 0.97), "outcome": (1.0, 1.0)},
    ),
    Case(
        "middle_outlet_first",
        middle_outlet_first,
        "first charger into the middle outlet, pulled out again once the second finds no room; ends right",
        success=True,
        high=99,
        axes={"economy": (0.65, 0.85), "outcome": (1.0, 1.0), "staging": (1.0, 1.0)},
    ),
    Case(
        "neighbouring_outlets",
        neighbouring_outlets,
        "first charger left in the middle outlet, the second forced in beside it and left crooked",
        success=False,
        high=40,
        axes={"plan": (0.0, 0.1), "outcome": (0.4, 0.65)},
    ),
]
