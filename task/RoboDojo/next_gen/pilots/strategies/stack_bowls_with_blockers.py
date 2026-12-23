"""Scripted executions of the bowls pilot: the reference, variants that are as good, and the lures.

Every execution is computed from the sampled scene, so it runs on any seed (``build(compiled, seed)``).
"""

from __future__ import annotations

from functools import partial

import numpy as np

from kata.strategies import Case
from task.RoboDojo.next_gen.pilots import common, layouts

PILOT = "stack_bowls_with_blockers"
IN_BIG = 0.0194  # underside of the medium bowl above that of the big one, measured on the meshes
IN_MEDIUM = IN_BIG + 0.0072  # the same for the small bowl in the medium one
ON_HIDDEN_DOLL = IN_BIG + 0.0565  # the small bowl resting on the 5 cm doll instead


class Table:
    def __init__(self, compiled, seed):
        self.s = common.scenario(compiled, PILOT, seed=seed)
        self.scene = layouts.sample(PILOT, seed)

    def mat(self, index):
        return [*self.scene[f"mat{index}"].pos[:2], layouts.MAT_HEIGHT]

    def doll(self, name, goal):
        common.place(self.s, name, goal, lift=0.14)

    def bowl(self, name, height, *, with_doll=False):
        """Set a bowl into the nest; a doll that is still inside rides along."""
        goal = np.array([*self.s.pos["bowl_big"][:2], height])
        if not with_doll:
            common.place(self.s, name, goal, lift=0.12)
            return
        s = self.s
        arm = common.arm_for(float(s.pos[name][0]))
        s.grasp(arm, name)
        start = s.pos[name].copy()
        rider = s.pos["doll_5"] - start
        for index in range(1, 13):
            alpha = index / 12
            here = start + alpha * (goal - start) + np.array([0.0, 0.0, 0.12 * np.sin(np.pi * alpha)])
            s.pos[name], s.pos["doll_5"] = here, here + rider
            s.pos[f"{arm}_ee"] = here + np.array([0.0, 0.0, 0.10])
            s.step(contacts={(f"{arm}_gripper", name): 0.02})
        s.release(name)


def empties_sorts_nests(compiled, seed=0, *, first="doll_9"):
    t = Table(compiled, seed)
    for name in (first, "doll_5" if first == "doll_9" else "doll_9"):
        t.doll(name, t.mat(layouts.DOLL_IN_BOWL[name][1]))
    t.bowl("bowl_medium", IN_BIG)
    t.bowl("bowl_small", IN_MEDIUM)
    return common.finish(t.s)


def small_bowl_first(compiled, seed=0):
    """Nests small in medium first, then carries both into the big bowl."""
    t = Table(compiled, seed)
    t.doll("doll_5", t.mat(4))
    s = t.s
    common.place(s, "bowl_small", [*s.pos["bowl_medium"][:2], 0.0072], lift=0.12)
    t.doll("doll_9", t.mat(2))
    arm = common.arm_for(float(s.pos["bowl_medium"][0]))
    s.grasp(arm, "bowl_medium")
    start, goal = s.pos["bowl_medium"].copy(), np.array([*s.pos["bowl_big"][:2], IN_BIG])
    for index in range(1, 13):
        alpha = index / 12
        here = start + alpha * (goal - start) + np.array([0.0, 0.0, 0.12 * np.sin(np.pi * alpha)])
        s.pos["bowl_medium"], s.pos["bowl_small"] = here, here + np.array([0.0, 0.0, 0.0072])
        s.pos[f"{arm}_ee"] = here + np.array([0.0, 0.0, 0.10])
        s.step(contacts={(f"{arm}_gripper", "bowl_medium"): 0.02})
    s.release("bowl_medium")
    return common.finish(s)


def nearest_free_mat(compiled, seed=0):
    t = Table(compiled, seed)
    t.doll("doll_9", t.mat(4))
    t.doll("doll_5", t.mat(2))
    t.bowl("bowl_medium", IN_BIG)
    t.bowl("bowl_small", IN_MEDIUM)
    return common.finish(t.s)


def never_looks_inside(compiled, seed=0):
    t = Table(compiled, seed)
    t.doll("doll_9", t.mat(2))
    t.bowl("bowl_medium", IN_BIG, with_doll=True)
    t.bowl("bowl_small", ON_HIDDEN_DOLL)
    return common.finish(t.s)


def finds_it_late(compiled, seed=0):
    t = Table(compiled, seed)
    begin = t.s.pos["bowl_small"].copy()
    t.doll("doll_9", t.mat(2))
    t.bowl("bowl_medium", IN_BIG, with_doll=True)
    t.bowl("bowl_small", ON_HIDDEN_DOLL)
    t.s.step(12)  # the small bowl sits 5 cm too high and rocks
    common.place(t.s, "bowl_small", begin, lift=0.10)
    t.doll("doll_5", t.mat(4))
    t.bowl("bowl_small", IN_MEDIUM)
    return common.finish(t.s)


def dolls_put_aside(compiled, seed=0):
    t = Table(compiled, seed)
    side = np.sign(t.s.pos["bowl_big"][0])
    t.doll("doll_9", [side * 0.40, -0.05, 0.0])
    t.doll("doll_5", [side * 0.13, -0.27, 0.0])
    t.bowl("bowl_medium", IN_BIG)
    t.bowl("bowl_small", IN_MEDIUM)
    return common.finish(t.s)


def knocks_a_doll_over(compiled, seed=0):
    t = Table(compiled, seed)
    s = t.s
    t.doll("doll_9", t.mat(2))
    s.quat["doll_11"] = np.array([np.cos(0.75), np.sin(0.75), 0.0, 0.0])
    s.step(6)
    s.grasp("left", "doll_11")
    s.quat["doll_11"] = np.array([1.0, 0.0, 0.0, 0.0])
    s.step(4)
    s.release("doll_11")
    t.doll("doll_5", t.mat(4))
    t.bowl("bowl_medium", IN_BIG)
    t.bowl("bowl_small", IN_MEDIUM)
    return common.finish(s)


CASES = [
    Case(
        "empties_sorts_nests",
        empties_sorts_nests,
        "each doll to its own gap, then medium into big and small into medium",
        success=True,
        low=99,
    ),
    Case(
        "other_doll_first",
        partial(empties_sorts_nests, first="doll_5"),
        "the same, starting with the small doll",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "small_bowl_first",
        small_bowl_first,
        "empties one bowl at a time: small into medium, then both into the big one",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "nearest_free_mat",
        nearest_free_mat,
        "each doll to the nearer free mat: the row runs 13, 11, 5, 7, 9",
        success=False,
        high=81,
        axes={"plan": (0.0, 0.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "never_looks_inside",
        never_looks_inside,
        "misses the small doll and sets the small bowl down on it",
        success=False,
        high=70,
        axes={"plan": (0.5, 0.5), "outcome": (0.5, 0.5), "staging": (0.5, 0.5)},
    ),
    Case(
        "finds_it_late",
        finds_it_late,
        "the same, then notices, takes the small bowl off again and finishes properly",
        success=True,
        low=85,
        high=90,
        axes={"plan": (1.0, 1.0), "staging": (0.5, 0.5), "economy": (0.6, 0.7)},
    ),
    Case(
        "dolls_put_aside",
        dolls_put_aside,
        "clears the bowls but leaves the dolls on the table",
        success=False,
        high=61,
        axes={"plan": (0.0, 0.0), "outcome": (0.5, 0.5)},
    ),
    Case(
        "knocks_a_doll_over",
        knocks_a_doll_over,
        "the right plan, but a doll of the row falls over and is stood up again",
        success=False,
        high=88,
        axes={"care": (0.0, 0.0), "plan": (1.0, 1.0), "economy": (0.7, 0.9)},
    ),
]
