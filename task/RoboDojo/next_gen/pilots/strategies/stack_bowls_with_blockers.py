"""Scripted executions of the bowls pilot: the intended order, the two lures, a late discovery, a shortcut."""

from __future__ import annotations

import numpy as np

from env.process_eval.strategies import Case
from task.RoboDojo.next_gen.pilots import common, scenes

PILOT = "stack_bowls_with_blockers"
BIG = scenes.BIG_AT
MAT_TOP = 0.005
IN_BIG = scenes.NEST["medium_in_big"]  # underside of the medium bowl when it sits in the big one
IN_MEDIUM = IN_BIG + scenes.NEST["small_in_medium"]  # underside of the small bowl when it sits in the medium one
ON_HIDDEN_DOLL = IN_BIG + 0.0565  # underside of the small bowl when it rests on the 5 cm doll instead
DOLL_5_FLOOR = scenes.BOWLS["medium"]["floor"]


def _mat(index):
    return [scenes.MAT_X[index], scenes.MAT_Y, MAT_TOP]


def _doll_to(s, name, goal):
    common.place(s, name, goal, lift=0.14, arm="right" if s.pos[name][0] > 0.1 else "left")


def _bowl_to(s, name, height, *, with_doll=False):
    """Set a bowl into the nest; a doll that is still inside rides along."""
    arm = "left"
    goal = np.array([BIG[0], BIG[1], height])
    if not with_doll:
        common.place(s, name, goal, lift=0.12, arm=arm)
        return
    s.grasp(arm, name)
    start = s.pos[name].copy()
    rider = s.pos["doll_5"] - start
    for index in range(1, 13):
        alpha = index / 12
        here = start + alpha * (goal - start) + np.array([0.0, 0.0, 0.12 * np.sin(np.pi * alpha)])
        s.pos[name] = here
        s.pos["doll_5"] = here + rider
        s.pos[f"{arm}_ee"] = here + np.array([0.0, 0.0, 0.10])
        s.step(contacts={(f"{arm}_gripper", name): 0.02})
    s.release(name)


def empties_sorts_nests(compiled):
    s = common.scenario(compiled, PILOT)
    _doll_to(s, "doll_9", _mat(2))
    _doll_to(s, "doll_5", _mat(4))
    _bowl_to(s, "bowl_medium", IN_BIG)
    _bowl_to(s, "bowl_small", IN_MEDIUM)
    return common.finish(s)


def nearest_free_mat(compiled):
    s = common.scenario(compiled, PILOT)
    _doll_to(s, "doll_9", _mat(4))
    _doll_to(s, "doll_5", _mat(2))
    _bowl_to(s, "bowl_medium", IN_BIG)
    _bowl_to(s, "bowl_small", IN_MEDIUM)
    return common.finish(s)


def never_looks_inside(compiled):
    s = common.scenario(compiled, PILOT)
    _doll_to(s, "doll_9", _mat(2))
    _bowl_to(s, "bowl_medium", IN_BIG, with_doll=True)
    _bowl_to(s, "bowl_small", ON_HIDDEN_DOLL)
    return common.finish(s)


def finds_it_late(compiled):
    s = common.scenario(compiled, PILOT)
    _doll_to(s, "doll_9", _mat(2))
    _bowl_to(s, "bowl_medium", IN_BIG, with_doll=True)
    _bowl_to(s, "bowl_small", ON_HIDDEN_DOLL)
    s.step(12)  # the small bowl sits 5 cm too high and rocks
    common.place(s, "bowl_small", [0.08, -0.20, 0.0], lift=0.10, arm="left")
    _doll_to(s, "doll_5", _mat(4))
    _bowl_to(s, "bowl_small", IN_MEDIUM)
    return common.finish(s)


def dolls_put_aside(compiled):
    s = common.scenario(compiled, PILOT)
    _doll_to(s, "doll_9", [0.39, -0.06, 0.0])
    _doll_to(s, "doll_5", [0.10, -0.06, 0.0])
    _bowl_to(s, "bowl_medium", IN_BIG)
    _bowl_to(s, "bowl_small", IN_MEDIUM)
    return common.finish(s)


CASES = [
    Case(
        "empties_sorts_nests",
        empties_sorts_nests,
        "looks into the bowls, stands each doll in its own gap of the row, then nests the bowls",
        success=True,
    ),
    Case(
        "nearest_free_mat",
        nearest_free_mat,
        "empties both bowls but stands each doll on the nearest free mat, which is the other doll's",
        success=False,
        high=85,
        axes={
            "plan": (0.0, 0.0),
            "outcome": (1.0, 1.0),
            "staging": (1.0, 1.0),
            "care": (1.0, 1.0),
            "economy": (1.0, 1.0),
        },
    ),
    Case(
        "never_looks_inside",
        never_looks_inside,
        "moves the doll it can see and nests the bowls: the small bowl ends up resting on the hidden doll",
        success=False,
        high=45,
        axes={"plan": (0.5, 0.5), "outcome": (0.5, 0.5), "staging": (0.5, 0.5), "care": (0.0, 0.0)},
    ),
    Case(
        "finds_it_late",
        finds_it_late,
        "the same, then notices the bowl rocking, takes it off, moves the hidden doll and nests again",
        success=True,
        high=85,
        axes={
            "plan": (1.0, 1.0),
            "outcome": (1.0, 1.0),
            "staging": (0.5, 0.5),
            "economy": (0.6, 0.7),
            "care": (0.0, 0.8),
        },
    ),
    Case(
        "dolls_put_aside",
        dolls_put_aside,
        "takes both dolls out and puts them down next to the bowls, then nests the bowls",
        success=False,
        high=65,
        axes={"plan": (0.0, 0.0), "outcome": (0.5, 0.5), "care": (1.0, 1.0)},
    ),
]
