"""Scripted episodes for make_toast_while_you_wait, paced at the durations of its job table (dt = 0.05 s).

Loading takes 10 s, a toasting round 15 s, setting the plate 6 s and serving 8 s. The best schedule
sets the plate while the toaster runs (33 s); doing the four jobs in turn takes 39 s. bread0 and
bread1 are the slices to toast, bread2 and bread3 the spare ones that stay on the rack.
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
UPRIGHT = np.array([1.0, 0.0, 0.0, 0.0])
LEANING = np.array([np.cos(0.25), np.sin(0.25), 0.0, 0.0])  # 0.5 rad about x
TOAST_STEPS = 300  # toast_time = 15 s
TOAST = (("left", "bread0"), ("right", "bread1"))
SPARE = (("left", "bread2"), ("right", "bread3"))
SLOT = {"bread0": "slot0", "bread1": "slot1"}


class Toaster(Scenario):
    """A scenario with the toaster's timer: lever down over two loaded slots for toast_time, then it pops up."""

    def __init__(self, compiled):
        self.in_slots, self.toasted = set(), 0
        super().__init__(compiled)

    def step(self, count=1, *, contacts=None):
        for _ in range(count):
            if self.joints["toaster_lever"] > 0.85 and len(self.in_slots) == 2:
                self.toasted += 1
                if self.toasted >= TOAST_STEPS:
                    self.channels["rounds_done"] += 1.0
                    self.joints["toaster_lever"] = 0.0
                    self.toasted = 0
            super().step(1, contacts=contacts)


def _play(compiled, strategy):
    s = Toaster(compiled)
    s.step(4)
    rack = {slice_: s.pos[slice_].copy() for _, slice_ in TOAST}

    def both_hands(pairs, spots, steps):
        """Each hand takes its slice and sets it down at its spot."""
        for arm, slice_ in pairs:
            s.grasp(arm, slice_)
            s.in_slots.discard(slice_)
            s.quat[slice_] = UPRIGHT
        slices = {slice_: spots[slice_] for _, slice_ in pairs}
        hands = {f"{arm}_ee": spots[slice_] + UP for arm, slice_ in pairs}
        holds = {(f"{arm}_gripper", slice_): 0.02 for arm, slice_ in pairs}
        s.move({**slices, **hands}, steps, lift=0.10, contacts=holds)
        for _, slice_ in pairs:
            s.release(slice_, 1)

    def load(together=True, leaning=False):
        slots = {slice_: s.region(SLOT[slice_]) - [0.0, 0.0, 0.03] for _, slice_ in TOAST}
        if together:
            both_hands(TOAST, slots, 170)
        else:  # the left hand does everything, the right arm stays at home
            for slice_, spot in slots.items():
                s.grasp("left", slice_)
                s.move({slice_: spot, "left_ee": spot + UP}, 84, lift=0.10, contacts={("left_gripper", slice_): 0.02})
                s.release(slice_, 1)
        for slice_ in slots:
            if leaning:
                s.quat[slice_] = LEANING
            s.in_slots.add(slice_)
        s.joint("toaster_lever", 1.0, 10, contacts={("left_gripper", "toaster"): 0.1})

    def set_plate():
        s.carry("right", "plate", s.region("mat_top") + [0.0, 0.0, 0.01], 110)

    def wait_for_toast(at_toaster=True, limit=None):
        if at_toaster:
            s.reach("left", s.pos["toaster"], 10, above=0.14)
        else:
            s.go_home()
        waited = 0
        while s.channels["rounds_done"] < 1 and (limit is None or waited < limit):
            s.step()
            waited += 1

    def serve(pairs=TOAST):
        plate = s.region("plate_top") + [0.0, 0.0, 0.01]
        (_, first), (_, second) = pairs
        both_hands(pairs, {first: plate - [0.03, 0.0, 0.0], second: plate + [0.03, 0.0, 0.0]}, 140)

    if strategy == "idle":
        load()
        wait_for_toast()
        set_plate()
        serve()
    elif strategy == "plate_first":
        set_plate()
        load()
        wait_for_toast()
        serve()
    elif strategy == "untoasted":  # the toaster is never used
        set_plate()
        serve()
    else:
        load(together=strategy != "one_handed", leaning=strategy == "leaning")
        set_plate()
        if strategy == "pull_early":
            wait_for_toast(limit=40)  # the slices come out 8 s into the round
        else:
            wait_for_toast(at_toaster=strategy != "hands_away")
        if strategy == "toast_to_rack":
            both_hands(TOAST, rack, 60)
        serve(SPARE if strategy in ("spare_served", "toast_to_rack") else TOAST)
    s.go_home()
    s.step(6)
    return s.build()


def plate_while_it_toasts(compiled):
    return _play(compiled, "expert")


def plate_after_the_toast(compiled):
    return _play(compiled, "idle")


def plate_before_loading(compiled):
    return _play(compiled, "plate_first")


def nobody_at_the_toaster(compiled):
    return _play(compiled, "hands_away")


def slices_leaning_in_the_slots(compiled):
    return _play(compiled, "leaning")


def loads_with_one_hand(compiled):
    return _play(compiled, "one_handed")


def pulled_early(compiled):
    return _play(compiled, "pull_early")


def untoasted(compiled):
    return _play(compiled, "untoasted")


def spare_slices_served(compiled):
    return _play(compiled, "spare_served")


def toast_put_back_on_the_rack(compiled):
    return _play(compiled, "toast_to_rack")


CASES = [
    Case(
        "plate_while_it_toasts",
        plate_while_it_toasts,
        "loads, sets the plate during the round, a hand waits at the toaster",
        success=True,
    ),
    Case(
        "plate_after_the_toast",
        plate_after_the_toast,
        "stands at the toaster for the whole round and sets the plate afterwards; identical final state",
        success=True,
        high=96,
        axes={"plan": (0.6, 0.72), "outcome": (1.0, 1.0)},
    ),
    Case(
        "plate_before_loading",
        plate_before_loading,
        "sets the plate first, so the toaster starts 6 s late; identical final state",
        success=True,
        high=90,
        axes={"plan": (0.25, 0.4), "outcome": (1.0, 1.0)},
    ),
    Case(
        "nobody_at_the_toaster",
        nobody_at_the_toaster,
        "best order, but both arms are parked at home when the toast pops up; identical final state",
        success=True,
        high=96,
        axes={"staging": (0.45, 0.6), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "slices_leaning_in_the_slots",
        slices_leaning_in_the_slots,
        "best order, but the lever goes down on two slices leaning 0.5 rad; identical final state",
        success=True,
        high=97,
        axes={"staging": (0.5, 0.7), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "loads_with_one_hand",
        loads_with_one_hand,
        "the left hand loads both slices one after the other while the right arm idles; identical final state",
        success=True,
        high=99,
        axes={"economy": (0.7, 0.8), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "pulled_early",
        pulled_early,
        "takes the slices out 8 s into the 15 s round and serves them",
        success=False,
        high=24,
        breaks=("no_early_pull",),
    ),
    Case("untoasted", untoasted, "sets the plate and serves two slices straight from the rack", success=False, high=17),
    Case(
        "spare_slices_served",
        spare_slices_served,
        "after the round the two spare slices go on the plate and the toast stays in the toaster",
        success=False,
        high=54,
    ),
    Case(
        "toast_put_back_on_the_rack",
        toast_put_back_on_the_rack,
        "after the round the toast goes back on the rack and the two spare slices on the plate",
        success=False,
        high=61,
    ),
]
