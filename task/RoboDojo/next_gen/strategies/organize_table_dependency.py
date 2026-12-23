"""Scripted episodes for organize_table_dependency (figurine on the drawer, mouse on the stand, alarm on the pad)."""

import numpy as np

from env.process_eval.geometry import yaw_to_quat
from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
REST = np.array([0.0, 0.0, 0.02])
SPOT = {"alarm": "drawer_top", "figurine": "pedestal", "mouse": "pad"}
# free table next to each object's goal
BESIDE = {"alarm": (-0.35, -0.07, 0.02), "figurine": (-0.15, -0.01, 0.02), "mouse": (0.33, -0.20, 0.02)}
FAR_CORNER = (0.25, -0.28, 0.02)


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(4)

    def goal(item):
        return s.region(SPOT[item]) + REST

    def together(first, second):
        """Both arms carry at once; a job is (arm, object, destination). One-armed, ``first`` is done first."""
        if strategy == "one_arm":
            for arm, item, place in (first, second):
                s.carry(arm, item, place, 12, lift=0.10)
            return
        targets, hold = {}, {}
        for arm, item, place in (first, second):
            s.grasp(arm, item)
            targets.update({item: np.asarray(place), f"{arm}_ee": np.asarray(place) + UP})
            hold[(f"{arm}_gripper", item)] = 0.02
        s.move(targets, 12, lift=0.10, contacts=hold)
        for _, item, _ in (first, second):
            s.release(item, 1)

    if strategy == "clears_first":  # every spot is emptied onto the table before anything is put in place
        together(("left", "figurine", BESIDE["figurine"]), ("right", "alarm", BESIDE["alarm"]))
        together(("right", "mouse", BESIDE["mouse"]), ("left", "alarm", goal("alarm")))
        together(("right", "mouse", goal("mouse")), ("left", "figurine", goal("figurine")))
    elif strategy == "shares_a_spot":  # no buffer: the alarm is put on the drawer while the figurine still stands there
        s.carry("right", "alarm", goal("alarm") + [0.0, -0.10, 0.0], 12, lift=0.10)
        together(("right", "mouse", goal("mouse")), ("left", "figurine", goal("figurine")))
    else:
        parking = FAR_CORNER if strategy == "parked_far" else BESIDE["figurine"]
        together(("left", "figurine", parking), ("right", "alarm", goal("alarm")))  # one leaves as the other arrives
        if strategy == "gives_up":  # the mouse goes home, the figurine stays where it was parked
            s.carry("right", "mouse", goal("mouse"), 12)
        else:
            together(("right", "mouse", goal("mouse")), ("left", "figurine", goal("figurine")))

    frame = s.pos["frame"].copy()
    if strategy == "lifted":
        s.carry("right", "keyboard", frame, 12, lift=0.08)
    elif strategy == "askew":  # arrives turned and is squared up inside the frame
        s.carry("right", "keyboard", frame + [-0.04, -0.02, 0.0], 12, lift=0.0, quat=yaw_to_quat(0.4), release=False)
        s.carry("right", "keyboard", frame, 4, lift=0.0, quat=yaw_to_quat(0.0))
    else:
        s.carry("right", "keyboard", frame, 12, lift=0.0)
    s.go_home()
    s.step(6)
    return s.build()


def table_as_buffer(compiled):
    return _play(compiled, "expert")


def clears_every_spot_first(compiled):
    return _play(compiled, "clears_first")


def one_arm_at_a_time(compiled):
    return _play(compiled, "one_arm")


def parked_across_the_table(compiled):
    return _play(compiled, "parked_far")


def keyboard_squared_in_the_frame(compiled):
    return _play(compiled, "askew")


def keyboard_lifted(compiled):
    return _play(compiled, "lifted")


def two_objects_on_one_spot(compiled):
    return _play(compiled, "shares_a_spot")


def figurine_left_parked(compiled):
    return _play(compiled, "gives_up")


CASES = [
    Case(
        "table_as_buffer",
        table_as_buffer,
        "parks the figurine beside the stand, then fills the three spots round the cycle and slides the keyboard in",
        success=True,
    ),
    Case(
        "clears_every_spot_first",
        clears_every_spot_first,
        "empties all three spots onto the table before placing anything: six placements, same final state",
        success=True,
        high=90,
        axes={"plan": (0.45, 0.55), "outcome": (1.0, 1.0)},
    ),
    Case(
        "one_arm_at_a_time",
        one_arm_at_a_time,
        "the same four placements, but the arms never carry at the same time",
        success=True,
        high=98.5,
        axes={"economy": (0.7, 0.8), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "parked_across_the_table",
        parked_across_the_table,
        "parks the figurine in the far corner instead of beside the stand; same final state",
        success=True,
        high=98.5,
        axes={"staging": (0.78, 0.88), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "keyboard_squared_in_the_frame",
        keyboard_squared_in_the_frame,
        "slides the keyboard in turned by 0.4 rad and squares it up afterwards; same final state",
        success=True,
        high=97,
        axes={"staging": (0.55, 0.68), "outcome": (1.0, 1.0)},
    ),
    Case(
        "keyboard_lifted",
        keyboard_lifted,
        "picks the keyboard up and sets it into the frame instead of sliding it",
        success=False,
        high=81,
        breaks=("keyboard_is_slid_not_lifted",),
        axes={"outcome": (0.4, 0.5)},
    ),
    Case(
        "two_objects_on_one_spot",
        two_objects_on_one_spot,
        "puts the alarm on the drawer next to the figurine, so nothing ever needs the table",
        success=False,
        high=73,
        breaks=("one_object_per_spot",),
        axes={"outcome": (0.15, 0.35), "plan": (1.0, 1.0)},
    ),
    Case(
        "figurine_left_parked",
        figurine_left_parked,
        "resolves two spots and leaves the figurine standing beside the stand",
        success=False,
        high=61,
        axes={"outcome": (0.55, 0.68)},
    ),
]
