"""Scripted episodes for store_laptop_and_headphones_blocked.

The scene is the nominal layout plus what the layout notes leave to the episode: the laptop starts
open with the mouse on its deck, the keyboard lies across the front of the rack (the example
parameters name it as a blocker) and the rack is turned a quarter turn against the laptop, as it is
in store_laptop_and_headphones. The alarm clock blocks nothing.
"""

import numpy as np

from env.process_eval.geometry import yaw_to_quat
from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
RACK_YAW = np.pi / 2
KEYBOARD = (-0.095, -0.02, 0.02)  # in front of the rack
PARKED = {"mouse": (-0.285, -0.145, 0.02), "keyboard": (0.10, -0.17, 0.02), "alarm": (0.27, -0.17, 0.02)}
TABLE = np.array([-0.19, -0.14, 0.02])  # free spot in front of the riser


def _on_edge(yaw):
    """Orientation of the laptop stood on its long edge (a quarter turn about its own x axis), heading ``yaw``."""
    half = 0.5 * yaw
    return np.sqrt(0.5) * np.array([np.cos(half), np.cos(half), np.sin(half), np.sin(half)])


class Desk(Scenario):
    """The nominal layout with the lid open, the rack turned and the keyboard in front of it."""

    def __init__(self, compiled):
        super().__init__(compiled, start={"keyboard": KEYBOARD})

    def step(self, count=1, *, contacts=None):
        if not len(self.builder):  # how the desk looks before the episode starts
            self.joints["laptop_hinge"] = 1.0
            self.quat["rack"] = yaw_to_quat(RACK_YAW)
        super().step(count, contacts=contacts)


def _shut(s, arm, value=0.0, steps=24):
    """Push the lid down with one gripper; 24 steps for the full travel is a gentle close."""
    s.reach(arm, s.pos["laptop"], 5, above=0.12)
    s.joint("laptop_hinge", value, steps, contacts={(f"{arm}_gripper", "laptop"): 0.05})


def _lift(s, goal, steps=6):
    hold = {("left_gripper", "laptop"): 0.02}
    goal = np.asarray(goal, dtype=float)
    s.move({"laptop": goal, "left_ee": goal + UP}, steps, contacts=hold)
    return hold


def _rack(s, turn_on_the_way=True):
    """Stand the laptop in the rack with the left arm: up, across (turning or not), down."""
    s.grasp("left", "laptop")
    hold = _lift(s, s.pos["laptop"] + [0.0, 0.0, 0.14], 4)
    s.quat["laptop"] = _on_edge(RACK_YAW if turn_on_the_way else 0.0)
    _lift(s, s.pos["rack"] + [0.0, 0.0, 0.24], 8)
    if not turn_on_the_way:  # hovers over the rack and turns the laptop there
        s.step(3, contacts=hold)
        s.quat["laptop"] = _on_edge(RACK_YAW)
        s.step(3, contacts=hold)
    _lift(s, s.pos["rack"] + [0.0, 0.0, 0.09], 5)
    s.release("laptop")


def _play(compiled, strategy):
    s = Desk(compiled)
    s.step(4)
    if strategy == "crush":  # brings the lid down on the mouse, then pulls the mouse out from under it
        _shut(s, "left", 0.3, 16)
        s.step(4)
    s.carry("left", "mouse", PARKED["mouse"], 10)
    s.carry("right", "keyboard", PARKED["keyboard"], 10)
    if strategy == "alarm":
        s.carry("right", "alarm", PARKED["alarm"], 10)

    if strategy == "open_lift":  # takes the open laptop off the riser and closes it on the table
        s.grasp("left", "laptop")
        _lift(s, s.pos["laptop"] + [0.0, 0.0, 0.10], 4)
        _lift(s, TABLE + [0.0, 0.0, 0.02], 8)
        s.release("laptop")
        _shut(s, "right")
    elif strategy == "slam":
        _shut(s, "left", steps=4)
    elif strategy == "ajar":
        _shut(s, "left", 0.15, 20)
    else:
        _shut(s, "left", steps=8 if strategy == "crush" else 24)
    _rack(s, turn_on_the_way=strategy != "late_turn")

    s.carry("right", "headset", s.pos["hanger"] + [0.0, 0.0, 0.16], 12, lift=0.12)
    s.go_home()
    s.step(6)
    return s.build()


def clears_closes_stores(compiled):
    return _play(compiled, "expert")


def moves_the_alarm_too(compiled):
    return _play(compiled, "alarm")


def lifts_the_open_laptop(compiled):
    return _play(compiled, "open_lift")


def turns_over_the_rack(compiled):
    return _play(compiled, "late_turn")


def slams_the_lid(compiled):
    return _play(compiled, "slam")


def closes_on_the_mouse(compiled):
    return _play(compiled, "crush")


def lid_left_ajar(compiled):
    return _play(compiled, "ajar")


CASES = [
    Case(
        "clears_closes_stores",
        clears_closes_stores,
        "mouse and keyboard aside, lid closed gently, laptop turned on the way and stood in the rack, headphones hung",
        success=True,
    ),
    Case(
        "moves_the_alarm_too",
        moves_the_alarm_too,
        "same, but also carries the alarm clock away although it blocks nothing",
        success=True,
        high=91,
        axes={"plan": (0.45, 0.55), "economy": (0.85, 0.95), "staging": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "lifts_the_open_laptop",
        lifts_the_open_laptop,
        "takes the laptop off the riser while it is still open and closes it on the table before storing it",
        success=True,
        high=91,
        axes={"plan": (0.78, 0.88), "staging": (0.45, 0.55), "outcome": (1.0, 1.0)},
    ),
    Case(
        "turns_over_the_rack",
        turns_over_the_rack,
        "brings the laptop to the rack crosswise and turns it there before lowering it",
        success=True,
        high=95,
        axes={"staging": (0.45, 0.55), "plan": (1.0, 1.0), "economy": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "slams_the_lid",
        slams_the_lid,
        "same order, but the lid is shut in a fifth of a second",
        success=True,
        high=99.5,
        axes={"care": (0.75, 0.85), "plan": (1.0, 1.0), "staging": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "closes_on_the_mouse",
        closes_on_the_mouse,
        "pushes the lid down onto the mouse, pulls the mouse out afterwards and finishes the job",
        success=False,
        high=67,
        breaks=("lid_never_closes_on_an_object",),
        axes={"outcome": (0.0, 0.2)},
    ),
    Case(
        "lid_left_ajar",
        lid_left_ajar,
        "everything in place, but the laptop stands in the rack with the lid not quite shut",
        success=False,
        high=55,
    ),
]
