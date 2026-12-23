"""Scripted episodes for tower_of_hanoi_bowls."""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

BEST = [(0, 2), (0, 1), (2, 1), (0, 2), (1, 0), (1, 2), (0, 2)]
DETOUR = [(0, 1), (1, 2), *BEST[1:]]  # the small bowl reaches the far mat in two moves instead of one


def _play(compiled, moves):
    s = Scenario(compiled)
    stacks = {0: ["bowl_l", "bowl_m", "bowl_s"], 1: [], 2: []}
    s.step(4)
    for source, target in moves:
        bowl = stacks[source].pop()
        goal = s.region(f"site{target}") + np.array([0.0, 0.0, 0.02 + 0.035 * len(stacks[target])])
        arm = "left" if (s.pos[bowl][0] + goal[0]) / 2 < 0 else "right"
        s.carry(arm, bowl, goal, 12)
        stacks[target].append(bowl)
    s.go_home()
    s.step(6)
    return s.build()


def seven_moves(compiled):
    return _play(compiled, BEST)


def eight_moves(compiled):
    return _play(compiled, DETOUR)


def medium_into_small(compiled):
    s = Scenario(compiled)
    s.step(4)
    s.carry("right", "bowl_s", s.region("site2") + [0.0, 0.0, 0.02], 12)
    s.carry("right", "bowl_m", s.region("site2") + [0.0, 0.0, 0.055], 12)
    s.go_home()
    s.step(30)
    return s.build()


CASES = [
    Case("seven_moves", seven_moves, "moves the tower in the minimum of seven moves", success=True),
    Case(
        "eight_moves",
        eight_moves,
        "same tower, but the small bowl takes a detour (eight moves)",
        success=True,
        high=97,
        axes={"plan": (0.7, 0.95), "outcome": (1.0, 1.0)},
    ),
    Case(
        "medium_into_small",
        medium_into_small,
        "puts the medium bowl into the small one and stops",
        success=False,
        high=10,
        breaks=("never_larger_into_smaller",),
    ),
]
