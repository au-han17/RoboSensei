"""Scripted episodes for breakfast_service, paced at the durations of its job table (dt = 0.05 s)."""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
TILTED = np.array([np.cos(0.6), np.sin(0.6), 0.0, 0.0])  # 1.2 rad about x
LEVEL = np.array([1.0, 0.0, 0.0, 0.0])
TOAST_STEPS = 400  # toast_time = 20 s


class Kitchen(Scenario):
    """A scenario with the two things the kitchen does by itself: the toaster timer and the filling mug."""

    def __init__(self, compiled):
        self.clock, self.loaded_at, self.filling = 0, None, False
        super().__init__(compiled)

    def step(self, count=1, *, contacts=None):
        for _ in range(count):
            self.clock += 1
            if self.loaded_at is not None and self.clock - self.loaded_at >= TOAST_STEPS:
                self.channels["rounds_done"] = 1.0
            if self.filling:
                self.channels["mug_fill"] = min(0.7, self.channels["mug_fill"] + 0.007)
            super().step(1, contacts=contacts)


def _play(compiled, strategy):
    s = Kitchen(compiled)
    s.step(4)

    def load():
        s.grasp("left", "bread0")
        s.grasp("right", "bread1")
        hold = {("left_gripper", "bread0"): 0.02, ("right_gripper", "bread1"): 0.02}
        a, b = s.region("slot0") - [0.0, 0.0, 0.03], s.region("slot1") - [0.0, 0.0, 0.03]
        s.move({"bread0": a, "left_ee": a + UP, "bread1": b, "right_ee": b + UP}, 170, lift=0.10, contacts=hold)
        s.release("bread0", 1)
        s.release("bread1", 1)
        s.joint("toaster_lever", 1.0, 10)
        s.loaded_at = s.clock

    def drink_and_plate(together=True):
        rest = s.pos["bottle"].copy()
        s.grasp("right", "bottle")
        hold = {("right_gripper", "bottle"): 0.02}
        spot = s.pos["mug"] + [0.0, 0.11 * np.sin(1.2), 0.12]  # puts the tilted spout over the mug
        s.move({"bottle": spot, "right_ee": spot + UP}, 40, lift=0.05, contacts=hold)
        s.quat["bottle"] = TILTED
        s.filling = True
        mat = s.region("mat_top") + [0.0, 0.0, 0.01]
        if together:
            s.carry("left", "plate", mat, 110)
        while s.channels["mug_fill"] < 0.7 - 1e-9:
            s.step(contacts=hold)
        s.filling = False
        s.quat["bottle"] = LEVEL
        s.move({"bottle": rest, "right_ee": rest + UP}, 40, lift=0.05, contacts=hold)
        s.release("bottle")
        if not together:
            s.carry("left", "plate", mat, 110)

    def wait_for_toast():
        s.reach("left", s.pos["toaster"], 10, above=0.14)
        while s.channels["rounds_done"] < 1:
            s.step()

    def serve():
        plate = s.region("plate_top")
        s.carry("left", "bread0", plate + [-0.03, 0.0, 0.01], 70)
        s.carry("right", "bread1", plate + [0.03, 0.0, 0.01], 70)

    if strategy == "expert":
        load()
        drink_and_plate()
        wait_for_toast()
        serve()
    elif strategy == "idle":
        load()
        wait_for_toast()
        drink_and_plate(together=False)
        serve()
    elif strategy == "pour_first":
        drink_and_plate()
        load()
        wait_for_toast()
        serve()
    elif strategy == "pull_early":
        load()
        drink_and_plate()
        s.loaded_at = None  # the round is never completed
        serve()
    else:
        drink_and_plate()
        serve()
    s.go_home()
    s.step(6)
    return s.build()


def work_while_it_toasts(compiled):
    return _play(compiled, "expert")


def idle_while_it_toasts(compiled):
    return _play(compiled, "idle")


def pour_first(compiled):
    return _play(compiled, "pour_first")


def pull_early(compiled):
    return _play(compiled, "pull_early")


def untoasted(compiled):
    return _play(compiled, "untoasted")


CASES = [
    Case(
        "work_while_it_toasts",
        work_while_it_toasts,
        "loads the toaster first, pours and sets the plate while it runs",
        success=True,
    ),
    Case(
        "idle_while_it_toasts",
        idle_while_it_toasts,
        "stands at the toaster, pours and sets the plate afterwards; identical final state",
        success=True,
        high=92,
        axes={"plan": (0.5, 0.8), "economy": (0.4, 0.8), "outcome": (1.0, 1.0)},
    ),
    Case(
        "pour_first",
        pour_first,
        "pours and sets the plate before starting the toaster; identical final state",
        success=True,
        high=92,
        axes={"plan": (0.3, 0.7), "outcome": (1.0, 1.0)},
    ),
    Case(
        "pull_early",
        pull_early,
        "takes the bread out before the round is over",
        success=False,
        high=30,
        breaks=("no_early_pull",),
    ),
    Case("untoasted", untoasted, "serves the bread straight from the rack", success=False, high=40),
]
