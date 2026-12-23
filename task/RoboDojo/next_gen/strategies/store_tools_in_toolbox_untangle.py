"""Scripted episodes for store_tools_in_toolbox_untangle, paced at about 6 s per tool (dt = 0.05 s).

The hammer lies across the wrench on the left, the tape measure across the pliers on the right. With
one arm on each pair the four jobs take 12 s; one after the other they take twice as long.
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
SLOT = {"hammer": -0.09, "wrench": -0.03, "tape": 0.03, "pliers": 0.09}  # where the slots are along the toolbox
ACROSS = np.array([np.cos(np.pi / 4), 0.0, 0.0, np.sin(np.pi / 4)])  # at a right angle to the slots
REACH, CARRY, SEAT = 30, 80, 7  # steps; with the grasp and the two steps after letting go one job is 120 steps

BOTH_PAIRS = [{"left": "hammer", "right": "tape"}, {"left": "wrench", "right": "pliers"}]
PAIR_BY_PAIR = [{"left": "hammer"}, {"left": "wrench"}, {"right": "tape"}, {"right": "pliers"}]
TAKING_TURNS = [{"left": "hammer"}, {"right": "tape"}, {"left": "wrench"}, {"right": "pliers"}]
LOWER_FIRST = [{"left": "wrench", "right": "tape"}, {"left": "hammer", "right": "pliers"}]


def _turned(angle):
    """Quaternion of a tool turned by ``angle`` about the vertical."""
    return np.array([np.cos(angle / 2), 0.0, 0.0, np.sin(angle / 2)])


class Bench(Scenario):
    """The nominal scene with the upper tool of each pair lying across the lower one."""

    def __init__(self, compiled):
        self.crossed = False
        super().__init__(compiled)

    def step(self, count=1, *, contacts=None):
        if not self.crossed:
            self.crossed = True
            self.quat["hammer"], self.quat["tape"] = ACROSS.copy(), ACROSS.copy()
        super().step(count, contacts=contacts)

    def store(self, jobs, turn="on_the_way", askew=None):
        """Every arm in ``jobs`` (arm -> tool) fetches its tool and seats it in its slot, all at the same time.

        ``turn`` says where a tool is brought in line with its slot: on the way, or only inside the
        box; ``askew`` (tool -> rad) names tools that are left at an angle to their slot.
        """
        heading = {tool: _turned((askew or {}).get(tool, 0.0)) for tool in jobs.values()}
        self.move({f"{arm}_ee": self.pos[tool] + UP for arm, tool in jobs.items()}, REACH)
        hold, targets = {}, {}
        for arm, tool in jobs.items():
            self.holding[tool] = arm
            hold[(f"{arm}_gripper", tool)] = 0.02
            seat = self.pos["toolbox"] + [SLOT[tool], 0.0, -0.01]
            targets.update({tool: seat, f"{arm}_ee": seat + UP})
        self.step(contacts=hold)
        if turn == "on_the_way":
            self.quat.update(heading)
        self.move(targets, CARRY, lift=0.10, contacts=hold)
        self.step(SEAT - 3, contacts=hold)
        self.quat.update(heading)
        self.step(3, contacts=hold)
        for tool in jobs.values():
            self.holding.pop(tool)
        self.step(2)

    def pull_wrench_out(self, steps):
        """The left arm drags the wrench 7 cm out from under the hammer in ``steps`` steps; the hammer tips onto the table."""
        self.grasp("left", "wrench", REACH)
        hold = {("left_gripper", "wrench"): 0.02}
        out = self.pos["wrench"] + [0.07, 0.0, 0.0]
        self.move({"wrench": out, "left_ee": out + UP}, steps, contacts=hold)
        self.pos["hammer"] = self.pos["hammer"] + [0.02, 0.0, -0.04]
        self.step(2, contacts=hold)


def _play(compiled, rounds, turn="on_the_way", askew=None, pull=0):
    """``pull``: steps over which the wrench is first dragged out from under the hammer (0: it is not)."""
    s = Bench(compiled)
    s.step(4)
    if pull:
        s.pull_wrench_out(pull)
    for jobs in rounds:
        s.store(jobs, turn=turn, askew=askew)
    s.go_home()
    s.step(6)
    return s.build()


def both_pairs_at_once(compiled):
    return _play(compiled, BOTH_PAIRS)


def one_pair_after_the_other(compiled):
    return _play(compiled, PAIR_BY_PAIR)


def arms_take_turns(compiled):
    return _play(compiled, TAKING_TURNS)


def turned_inside_the_box(compiled):
    return _play(compiled, BOTH_PAIRS, turn="in_the_box")


def wrench_pulled_from_under(compiled):
    return _play(compiled, LOWER_FIRST, pull=20)


def wrench_eased_out_from_under(compiled):
    return _play(compiled, LOWER_FIRST, pull=80)


def hammer_left_askew(compiled):
    return _play(compiled, BOTH_PAIRS, askew={"hammer": 0.4})


CASES = [
    Case(
        "both_pairs_at_once",
        both_pairs_at_once,
        "one arm per pair, upper tool first, every tool turned on the way to its slot",
        success=True,
    ),
    Case(
        "one_pair_after_the_other",
        one_pair_after_the_other,
        "the left pair is stored first, then the right one, one arm working at a time; identical toolbox",
        success=True,
        high=93.9,
        axes={"plan": (0.8, 0.9), "economy": (0.55, 0.65), "outcome": (1.0, 1.0)},
    ),
    Case(
        "arms_take_turns",
        arms_take_turns,
        "the best order, but one arm waits while the other works; identical toolbox",
        success=True,
        high=97,
        axes={"economy": (0.55, 0.65), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "turned_inside_the_box",
        turned_inside_the_box,
        "the hammer and the tape measure arrive lying across their slots and are turned inside the box; identical toolbox",
        success=True,
        high=95.5,
        axes={"staging": (0.45, 0.55), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "wrench_pulled_from_under",
        wrench_pulled_from_under,
        "drags the wrench out from under the hammer and stores it first; identical toolbox",
        success=False,
        high=56,
        breaks=("never_pull_from_under",),
        axes={"plan": (0.28, 0.39), "outcome": (0.1, 0.2)},
    ),
    Case(
        "wrench_eased_out_from_under",
        wrench_eased_out_from_under,
        "the same pull, but over four seconds: slower than 2 cm/s the whole way; identical toolbox",
        success=False,
        high=49.2,
        breaks=("never_pull_from_under",),
        axes={"plan": (0.28, 0.39), "outcome": (0.0, 0.05)},
    ),
    Case(
        "hammer_left_askew",
        hammer_left_askew,
        "everything as in the reference, but the hammer is left 0.4 rad off its slot",
        success=False,
        high=97.8,
        axes={"outcome": (0.86, 0.96), "staging": (0.84, 0.94), "plan": (1.0, 1.0)},
    ),
]
