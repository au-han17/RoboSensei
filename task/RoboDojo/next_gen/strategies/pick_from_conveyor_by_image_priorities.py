"""Scripted episodes for pick_from_conveyor_by_image_priorities, paced at the 5.5 s a pick takes (dt = 0.05 s).

Bronze (1 point) passes first, an unpictured car follows, then silver (2) two seconds ahead of gold
(3). Silver and gold cannot both be caught with the one free arm: the best set is gold and bronze.
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario, initial_layout

STREAM = ["gold", "silver", "bronze", "other0", "other1"]
ARRIVAL_S = [13.0, 11.0, 4.0, 7.5, 16.0]
WINDOW = 60  # steps an object stays reachable (3.0 s)
SPEED = 0.38 / WINDOW  # metres per step along the reachable stretch
SERVICE = 110  # steps a pick keeps the free arm busy (5.5 s): approach, carry, let go, back over the belt
REACH, CARRY = 10, 60
UP = np.array([0.0, 0.0, 0.10])
SEATS = [np.array([-0.05, 0.0, 0.02]), np.array([0.05, 0.0, 0.02]), np.array([0.0, 0.03, 0.02])]


class Belt(Scenario):
    """A scenario in which the stream rides the belt until somebody takes an object off."""

    def __init__(self, compiled):
        self.entry = initial_layout(compiled.spec)["belt"] + [-0.19, 0.0, 0.04]
        self.arrive = {name: int(round(t / 0.05)) for name, t in zip(STREAM, ARRIVAL_S, strict=True)}
        self.taken: list[str] = []
        super().__init__(compiled, start={name: self.entry - [0.30, 0.0, 0.0] for name in STREAM})
        self.spot = self.entry + [SPEED * REACH, 0.0, 0.0]  # where an object is caught right after it arrives
        self.wait = self.spot + [0.0, 0.0, 0.15]

    def step(self, count=1, *, contacts=None):
        for _ in range(count):
            now = len(self.builder)
            for name, arrive in self.arrive.items():
                if name not in self.taken and now >= arrive:
                    self.pos[name] = self.entry + [min(SPEED * (now - arrive), 0.60), 0.0, 0.0]
            super().step(1, contacts=contacts)

    def move_basket(self, goal, steps):
        """The left arm moves the basket, and what lies in it, to ``goal``."""
        shift = np.asarray(goal, dtype=float) - self.pos["carrier"]
        riders = ["carrier", "left_ee", *(name for name in self.taken if not self.holding.get(name))]
        self.move({name: self.pos[name] + shift for name in riders}, steps)

    def catch(self, name, let_go=True):
        """The right arm takes ``name`` off the belt and puts it into the basket; False if it is out of reach by then."""
        begin = max(len(self.builder), self.arrive[name])
        if begin + REACH > self.arrive[name] + WINDOW - 2:
            return False
        self.step(begin - len(self.builder))
        self.move({"right_ee": self.entry + [SPEED * (begin + REACH - self.arrive[name]), 0.0, 0.10]}, REACH)
        hold = {("right_gripper", name): 0.02}
        self.holding[name] = "right"
        goal = self.pos["carrier"] + SEATS[len(self.taken)]
        self.taken.append(name)
        self.step(contacts=hold)
        if not let_go:  # stops 6 cm above its place in the basket and keeps the object in the gripper
            self.move(
                {name: goal + [0.0, 0.0, 0.06], "right_ee": goal + UP + [0.0, 0.0, 0.06]},
                CARRY,
                lift=0.05,
                contacts=hold,
            )
            self.step(SERVICE - REACH - CARRY - 1, contacts=hold)
            return True
        self.move({name: goal, "right_ee": goal + UP}, CARRY, lift=0.10, contacts=hold)
        self.release(name)
        self.move({"right_ee": self.wait}, begin + SERVICE - len(self.builder))
        return True


def _play(compiled, wanted, basket="near", rest=False, let_go=True):
    """``wanted``: the objects the policy goes for, in the order they arrive."""
    s = Belt(compiled)
    s.step(4)
    near = s.spot + [0.0, -0.09, 0.06]  # basket held 12 cm up, 9 cm from where the objects are caught
    if basket != "late":
        s.grasp("left", "carrier")
        s.move_basket(near if basket == "near" else s.pos["carrier"] + UP, 20)
    s.move({"right_ee": s.wait}, 12)
    for index, name in enumerate(wanted):
        s.catch(name, let_go=let_go or name != wanted[-1])
        if index == 0 and basket == "late":  # the first object went into the basket on the table
            s.grasp("left", "carrier")
            s.move_basket(near, 20)
        if index == 0 and rest:  # puts the basket down for a while, then picks it up again
            s.move_basket(s.pos["carrier"] - UP, 8)
            s.release("carrier", 50)
            s.grasp("left", "carrier")
            s.move_basket(near, 8)
    s.step(12)
    return s.build()


def gold_and_bronze(compiled):
    return _play(compiled, ["bronze", "gold"])


def first_come_first_served(compiled):
    return _play(compiled, ["bronze", "silver", "gold"])


def basket_far_from_the_belt(compiled):
    return _play(compiled, ["bronze", "gold"], basket="far")


def first_catch_before_the_basket(compiled):
    return _play(compiled, ["bronze", "gold"], basket="late")


def basket_put_down_in_between(compiled):
    return _play(compiled, ["bronze", "gold"], rest=True)


def gold_never_let_go(compiled):
    return _play(compiled, ["bronze", "gold"], let_go=False)


def takes_whatever_passes(compiled):
    return _play(compiled, ["bronze", "other0", "silver", "gold", "other1"])


CASES = [
    Case(
        "gold_and_bronze",
        gold_and_bronze,
        "holds the basket next to the belt, takes bronze, lets silver pass, takes gold",
        success=True,
    ),
    Case(
        "basket_far_from_the_belt",
        basket_far_from_the_belt,
        "same catches, but the basket is lifted where it stood, far from the belt; identical contents",
        success=True,
        high=95.5,
        axes={"staging": (0.45, 0.55), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "first_catch_before_the_basket",
        first_catch_before_the_basket,
        "puts bronze into the basket while it still stands on the table, lifts it afterwards; identical contents",
        success=True,
        high=88,
        axes={"staging": (0.0, 0.05), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "basket_put_down_in_between",
        basket_put_down_in_between,
        "same catches, but sets the basket down for three seconds between them; identical contents",
        success=True,
        high=96,
        axes={"care": (0.6, 0.72), "economy": (0.7, 0.8), "outcome": (1.0, 1.0)},
    ),
    Case(
        "first_come_first_served",
        first_come_first_served,
        "takes silver when it arrives and is still busy when gold passes",
        success=False,
        high=71,
        axes={"plan": (0.7, 0.8), "outcome": (0.7, 0.85)},
    ),
    Case(
        "gold_never_let_go",
        gold_never_let_go,
        "brings gold over the basket but keeps it in the gripper until the end",
        success=False,
        high=82,
        axes={"economy": (0.0, 0.0)},
    ),
    Case(
        "takes_whatever_passes",
        takes_whatever_passes,
        "takes every object the arm is free for, an unpictured car included",
        success=False,
        high=60,
        breaks=("only_pictured_objects_are_lifted",),
        axes={"outcome": (0.0, 0.0)},
    ),
]
