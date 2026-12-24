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
BLOCKERS = tuple(layouts.IN_BOWLS)


class Table:
    def __init__(self, compiled, seed):
        self.s = common.scenario(compiled, PILOT, seed=seed)
        self.scene = layouts.sample(PILOT, seed)
        self.own, self.shifts = layouts.own_mats(self.scene), layouts.to_shift(self.scene)

    def mat(self, index):
        return [*self.scene[f"mat{index}"].pos[:2], layouts.MAT_HEIGHT]

    def free_mats(self):
        taken = {self.scene[name].on for name in layouts.ON_MATS}
        return [index for index in range(5) if f"mat{index}" not in taken]

    def doll(self, name, goal=None, lift=0.14):
        common.place(self.s, name, self.mat(self.own[name]) if goal is None else goal, lift=lift)

    def dolls(self, order=BLOCKERS):
        """Those of the row that are in the way first, then the two from the bowls."""
        for name in (*self.shifts, *order):
            self.doll(name)

    def bowl(self, name, height, riders=()):
        """Set a bowl into the nest; what stands in it rides along."""
        s, goal = self.s, np.array([*self.s.pos["bowl_big"][:2], height])
        arm = common.arm_for(float(s.pos[name][0]))
        s.grasp(arm, name)
        start = s.pos[name].copy()
        above = {rider: s.pos[rider] - start for rider in riders}
        for index in range(1, 13):
            alpha = index / 12
            here = start + alpha * (goal - start) + np.array([0.0, 0.0, 0.12 * np.sin(np.pi * alpha)])
            s.pos[name] = here
            for rider, offset in above.items():
                s.pos[rider] = here + offset
            s.pos[f"{arm}_ee"] = here + np.array([0.0, 0.0, 0.10])
            s.step(contacts={(f"{arm}_gripper", name): 0.02})
        s.release(name)

    def nest(self):
        self.bowl("bowl_medium", IN_BIG)
        self.bowl("bowl_small", IN_MEDIUM)
        return common.finish(self.s)


def complete(scene) -> bool:
    """The two dolls from the bowls belong on the two free mats."""
    return not layouts.to_shift(scene)


def empties_sorts_nests(compiled, seed=0, *, order=BLOCKERS):
    t = Table(compiled, seed)
    t.dolls(order)
    return t.nest()


def slides_the_doll_up(compiled, seed=0):
    """The doll of the row that is in the way is pushed along, not picked up."""
    t = Table(compiled, seed)
    for name in t.shifts:
        t.doll(name, lift=0.008)
    for name in BLOCKERS:
        t.doll(name)
    return t.nest()


def drags_small_bowl_nearer(compiled, seed=0):
    """No arm has to carry the small bowl all the way: one drags it to the middle, the other nests it."""
    t = Table(compiled, seed)
    t.dolls()
    middle = [0.0, -0.33, 0.0]
    t.bowl("bowl_medium", IN_BIG)
    arm = common.arm_for(float(t.s.pos["bowl_small"][0]))
    t.s.grasp(arm, "bowl_small")
    t.s.carry(arm, "bowl_small", middle, lift=0.0, release=False)
    t.s.release("bowl_small")
    t.s.step(12)
    t.bowl("bowl_small", IN_MEDIUM)
    return common.finish(t.s)


def small_bowl_first(compiled, seed=0):
    """Nests small in medium first, then carries both into the big bowl."""
    t = Table(compiled, seed)
    t.dolls(BLOCKERS[::-1])
    s = t.s
    common.place(s, "bowl_small", [*s.pos["bowl_medium"][:2], IN_MEDIUM - IN_BIG], lift=0.12)
    t.bowl("bowl_medium", IN_BIG, riders=("bowl_small",))
    return common.finish(s)


def nests_first(compiled, seed=0):
    """Both dolls stand on the table while the bowls are nested, and go to the row last."""
    t = Table(compiled, seed)
    side = np.sign(t.s.pos["bowl_big"][0]) or 1.0
    for name, x in zip(BLOCKERS, (0.12, -0.12), strict=True):
        t.doll(name, [side * x, -0.34, 0.0])
    t.bowl("bowl_medium", IN_BIG)
    t.bowl("bowl_small", IN_MEDIUM)
    t.dolls()
    return common.finish(t.s)


def fills_free_mats(compiled, seed=0):
    """The taller doll from the bowls goes on the free mat nearer to the tall end, the other one on the other."""
    t = Table(compiled, seed)
    for name, mat in zip(sorted(BLOCKERS, key=lambda n: t.own[n]), t.free_mats(), strict=True):
        t.doll(name, t.mat(mat))
    return t.nest()


def sorts_again_low(compiled, seed=0):
    """Fills the free mats, sees that the row is not in order, and sorts it carrying the dolls just over the mats."""
    t = Table(compiled, seed)
    for name, mat in zip(sorted(BLOCKERS, key=lambda n: t.own[n]), t.free_mats(), strict=True):
        t.doll(name, t.mat(mat))
    wrong = [n for n in t.own if np.hypot(*(np.array(t.mat(t.own[n])[:2]) - t.s.pos[n][:2])) > 0.02]
    for index, name in enumerate(wrong[1:]):
        t.doll(name, [-0.10 + 0.10 * index, -0.36, 0.0], lift=0.025)
    for name in wrong:
        t.doll(name, lift=0.025)
    return t.nest()


def nearest_free_mats(compiled, seed=0):
    """The doll of the big bowl goes on the free mat nearest to it, the other doll on the one that is left."""
    t = Table(compiled, seed)
    near, far = sorted(t.free_mats(), key=lambda m: np.hypot(*(np.array(t.mat(m)[:2]) - t.s.pos["bowl_big"][:2])))
    t.doll("doll_in_big", t.mat(near))
    t.doll("doll_in_medium", t.mat(far))
    return t.nest()


def finds_its_mat_taken(compiled, seed=0):
    """Fetches the doll whose mat is taken, has to set it down on the table, and moves the other one up then."""
    t = Table(compiled, seed)
    taken = next(name for name in BLOCKERS if any(t.scene[d].on == f"mat{t.own[name]}" for d in t.shifts))
    t.doll(taken, [0.0, -0.36, 0.0])
    t.dolls((taken, *(name for name in BLOCKERS if name != taken)))
    return t.nest()


def turns_the_row_round(compiled, seed=0):
    """Sorts the row the other way round: in order, but more dolls have to move."""
    t = Table(compiled, seed)
    for index, (name, mat) in enumerate(layouts.turned_row(t.scene)):
        t.doll(name, [-0.12 + 0.04 * index, -0.36, 0.0] if mat is None else t.mat(mat))
    return t.nest()


def stacks_on_the_dolls(compiled, seed=0):
    """Leaves the dolls where they are: every bowl rests on a doll. The check of stack_bowls sees a stack."""
    t = Table(compiled, seed)
    on_big = t.s.pos["doll_in_big"][2] + t.scene["doll_in_big"].size[2]
    t.bowl("bowl_medium", on_big, riders=("doll_in_medium",))
    top = t.s.pos["doll_in_medium"][2] + t.scene["doll_in_medium"].size[2] - layouts.BOWL_FLOOR["bowl_small"]
    t.bowl("bowl_small", top)
    return common.finish(t.s)


def dolls_put_aside(compiled, seed=0):
    t = Table(compiled, seed)
    t.doll("doll_in_big", [0.12, -0.36, 0.0])
    t.doll("doll_in_medium", [-0.12, -0.36, 0.0])
    return t.nest()


def leaves_a_doll_lying(compiled, seed=0):
    """A doll of the row falls over behind its mat, its middle still over it, as it did in the simulator."""
    t = Table(compiled, seed)
    victim = next(name for name in layouts.ON_MATS if name not in t.shifts)
    t.dolls()
    t.s.quat[victim] = np.array([np.cos(0.8), np.sin(0.8), 0.0, 0.0])
    t.s.pos[victim] = t.s.pos[victim] + (0.0, 0.03, 0.02)
    t.s.step(6)
    return t.nest()


def knocks_a_doll_over(compiled, seed=0):
    t = Table(compiled, seed)
    s, victim = t.s, next(name for name in layouts.ON_MATS if name not in t.shifts)
    s.quat[victim] = np.array([np.cos(0.75), np.sin(0.75), 0.0, 0.0])
    s.step(6)
    s.grasp("left", victim)
    s.quat[victim] = np.array([1.0, 0.0, 0.0, 0.0])
    s.step(4)
    s.release(victim)
    t.dolls()
    return t.nest()


full, gap = (partial(common.only_where, there, PILOT) for there in (complete, lambda scene: not complete(scene)))

CASES = [
    Case(
        "empties_sorts_nests",
        empties_sorts_nests,
        "moves the doll of the row that is in the way, puts each doll in its place, then nests the bowls",
        success=True,
        low=99,
    ),
    Case(
        "other_doll_first",
        partial(empties_sorts_nests, order=BLOCKERS[::-1]),
        "the same, starting with the doll of the medium bowl",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "slides_the_doll_up",
        gap(slides_the_doll_up),
        "the same, but the doll of the row is slid to the next mat and not picked up",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "drags_small_bowl_nearer",
        drags_small_bowl_nearer,
        "the same, but one arm drags the small bowl to the middle, where the other can take it",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "small_bowl_first",
        small_bowl_first,
        "small bowl into the medium one, then both into the big one",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "finds_its_mat_taken",
        gap(finds_its_mat_taken),
        "fetches a doll before its mat is free and has to set it down on the way",
        success=True,
        low=97,
        high=98,
        axes={"plan": (1.0, 1.0), "economy": (0.8, 0.85)},
    ),
    Case(
        "nests_first",
        nests_first,
        "sets both dolls on the table, nests the bowls, then sorts the row: two pick-ups more",
        success=True,
        low=94,
        high=96,
        axes={"plan": (1.0, 1.0), "economy": (0.65, 0.72)},
    ),
    Case(
        "turns_the_row_round",
        turns_the_row_round,
        "sorts the row in the other direction, for which more dolls have to move",
        success=True,
        low=91,
        high=98,
        axes={"plan": (1.0, 1.0), "outcome": (1.0, 1.0), "economy": (0.45, 0.85)},
    ),
    Case(
        "sorts_again_low",
        gap(sorts_again_low),
        "fills the free mats, then sorts the row again with the dolls carried 2.5 cm high: these are lifts as well",
        success=True,
        low=90,
        high=96,
        axes={"plan": (1.0, 1.0), "economy": (0.4, 0.72)},
    ),
    Case(
        "fills_free_mats",
        gap(fills_free_mats),
        "puts the two dolls on the two free mats, the taller one towards the tall end: the row is not in order",
        success=False,
        high=70,
        axes={"plan": (0.0, 0.34), "outcome": (0.75, 0.75)},
    ),
    Case(
        "nearest_free_mats",
        gap(nearest_free_mats),
        "puts each doll on the nearest free mat",
        success=False,
        high=70,
        axes={"plan": (0.0, 0.5), "outcome": (0.75, 0.75)},
    ),
    Case(
        "stacks_on_the_dolls",
        stacks_on_the_dolls,
        "stacks the bowls with the dolls still in them",
        success=False,
        high=30,
        axes={"plan": (0.0, 0.0), "staging": (0.0, 0.0), "outcome": (0.0, 0.0)},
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
        high=90,
        axes={"care": (0.0, 0.0), "plan": (1.0, 1.0), "economy": (0.7, 1.0)},
    ),
    Case(
        "leaves_a_doll_lying",
        leaves_a_doll_lying,
        "the right plan, but a doll of the row is knocked over and stays where it fell, across its mat",
        success=False,
        high=80,
        axes={"care": (0.0, 0.0), "plan": (1.0, 1.0), "outcome": (0.75, 0.75)},
    ),
]
