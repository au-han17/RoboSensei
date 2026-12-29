"""Scripted executions of the bowls pilot: the reference, variants that are as good, and the lures.

Every execution is computed from the sampled scene, so it runs on any seed (``build(compiled, seed)``).
"""

from __future__ import annotations

from functools import partial

import numpy as np

from kata.strategies import Case
from task.RoboDojo.next_gen.pilots import common, layouts

PILOT = "stack_bowls_with_blockers"
BY_SIZE = ("bowl_big", "bowl_medium", "bowl_small")
# Underside of a bowl above that of the one it rests on, as they came to rest in the simulator (``steady.py``).
SEAT = {
    ("bowl_big", "bowl_medium"): 0.022,
    ("bowl_medium", "bowl_small"): 0.008,
    ("bowl_big", "bowl_small"): 0.018,
    ("bowl_small", "bowl_medium"): 0.045,
    ("bowl_medium", "bowl_big"): 0.030,
    ("bowl_small", "bowl_big"): 0.045,
}
BLOCKERS = tuple(layouts.IN_BOWLS)
BETWEEN = (0.0, -0.12, 0.17)  # where one hand gives a bowl to the other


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

    def bowl(self, name, goal, *, arm=None, riders=(), release=True):
        """Take a bowl somewhere; what stands in it rides along."""
        s, goal = self.s, np.array(goal, dtype=float)
        arm = arm or common.arm_for(float(s.pos[name][0]))
        if name not in s.holding:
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
        if release:
            s.release(name)

    def onto(self, name, below, **how):
        """Set a bowl down on another one."""
        self.bowl(name, self.s.pos[below] + (0.0, 0.0, SEAT[below, name]), **how)

    def big_to_the_middle(self):
        """Unless it is there already, the big bowl goes next to the one that both arms reach."""
        if layouts.middle_bowl(self.scene) != "bowl_big":
            self.bowl("bowl_big", [*layouts.beside(self.scene, "bowl_big"), 0.0])

    def stack(self):
        """By size, where both arms reach."""
        self.big_to_the_middle()
        self.onto("bowl_medium", "bowl_big")
        self.onto("bowl_small", "bowl_medium")
        return common.finish(self.s)

    def fill_free_mats(self):
        """The taller doll from the bowls on the free mat nearer to the tall end, the other one on the other."""
        for name, mat in zip(sorted(BLOCKERS, key=lambda n: self.own[n]), self.free_mats(), strict=True):
            self.doll(name, self.mat(mat))


def complete(scene) -> bool:
    """The two dolls from the bowls belong on the two free mats."""
    return not layouts.to_shift(scene)


def big_outside(scene) -> bool:
    """The big bowl is one of the two that only one arm reaches."""
    return layouts.middle_bowl(scene) != "bowl_big"


def empties_sorts_stacks(compiled, seed=0, *, order=BLOCKERS):
    t = Table(compiled, seed)
    t.dolls(order)
    return t.stack()


def slides_the_doll_up(compiled, seed=0):
    """The doll of the row that is in the way is pushed along, not picked up."""
    t = Table(compiled, seed)
    for name in t.shifts:
        t.doll(name, lift=0.008)
    for name in BLOCKERS:
        t.doll(name)
    return t.stack()


def onto_the_middle_one(compiled, seed=0):
    """Each arm sets its bowl on the one in the middle, whatever the sizes: in the simulator such stacks stand, too."""
    t = Table(compiled, seed)
    t.dolls()
    below = layouts.middle_bowl(t.scene)
    for name in (n for n in BY_SIZE if n != layouts.middle_bowl(t.scene)):
        t.onto(name, below)
        below = name
    return common.finish(t.s)


def passes_it_over(compiled, seed=0, *, in_the_air=True):
    """The big bowl stays where it stands, and the arm that reaches it gets the far bowl from the other one."""
    t = Table(compiled, seed)
    t.dolls()
    near = common.arm_for(float(t.s.pos["bowl_big"][0]))
    middle = layouts.middle_bowl(t.scene)
    for name in ("bowl_medium", "bowl_small"):
        below = "bowl_big" if name == "bowl_medium" else "bowl_medium"
        if name != middle:
            if in_the_air:
                t.bowl(name, BETWEEN, release=False)
                t.s.grasp(near, name)
                t.s.step(6)
                t.s.holding[name] = near
            else:
                t.bowl(name, [*layouts.beside(t.scene, name), 0.0])
        t.onto(name, below, arm=near)
    return common.finish(t.s)


def small_bowl_first(compiled, seed=0, *, across_the_row=False):
    """Small into medium first, then both into the big bowl. The hand has hold of the medium one only."""
    t = Table(compiled, seed)
    t.dolls(BLOCKERS[::-1])
    t.onto("bowl_small", "bowl_medium")
    nest, inside = ("bowl_medium", "bowl_small"), {"riders": ("bowl_small",)}
    if across_the_row:  # a bowl held by its rim hangs at a slant, and the way leads over a doll of the row
        t.s.grasp(common.arm_for(float(t.s.pos["bowl_medium"][0])), "bowl_medium")
        for name in nest:
            t.s.quat[name] = np.array([np.cos(0.35), np.sin(0.35), 0.0, 0.0])
        t.bowl("bowl_medium", t.s.pos["doll_row0"] + (0.0, 0.0, 0.15), release=False, **inside)
        t.s.step(8)
        for name in nest:
            t.s.quat[name] = np.array([1.0, 0.0, 0.0, 0.0])
    t.onto("bowl_medium", "bowl_big", **inside)
    return common.finish(t.s)


def upside_down(compiled, seed=0):
    """A nest of bowls that stand on their rims, the smallest inside."""
    t = Table(compiled, seed)
    t.dolls()
    spot = t.s.pos[layouts.middle_bowl(t.scene)][:2].copy()
    for name, height in zip(BY_SIZE[::-1], (0.060, 0.072, 0.095), strict=True):
        t.bowl(name, [*spot, height], release=False)
        t.s.quat[name] = np.array([0.0, 1.0, 0.0, 0.0])
        t.s.release(name)
    return common.finish(t.s)


def dolls_on_the_table_first(compiled, seed=0):
    """Both dolls stand on the table while the bowls are stacked, and go to the row last."""
    t = Table(compiled, seed)
    for name, x in zip(BLOCKERS, (0.30, -0.30), strict=True):
        t.doll(name, [np.sign(t.s.pos[name][0]) * abs(x), -0.20, 0.0])
    t.big_to_the_middle()
    t.onto("bowl_medium", "bowl_big")
    t.onto("bowl_small", "bowl_medium")
    t.dolls()
    return common.finish(t.s)


def sorts_again(compiled, seed=0):
    """Fills the free mats, sees that the row is not in order, and sorts it."""
    t = Table(compiled, seed)
    t.fill_free_mats()
    wrong = [n for n in t.own if np.hypot(*(np.array(t.mat(t.own[n])[:2]) - t.s.pos[n][:2])) > 0.02]
    for index, name in enumerate(wrong[1:]):
        t.doll(name, [-0.10 + 0.10 * index, -0.13, 0.0])
    for name in wrong:
        t.doll(name)
    return t.stack()


def turns_the_row_round(compiled, seed=0):
    """Sorts the row the other way round: in order, but more dolls have to move."""
    t = Table(compiled, seed)
    for index, (name, mat) in enumerate(layouts.turned_row(t.scene)):
        t.doll(name, [-0.12 + 0.04 * index, -0.13, 0.0] if mat is None else t.mat(mat))
    return t.stack()


def sees_the_doll_too_late(compiled, seed=0):
    """Sets a bowl on the doll that stands in the bowl below, takes it off again and does it properly."""
    t = Table(compiled, seed)
    below, name = "bowl_medium", "bowl_small"
    doll = t.scene["doll_in_medium"]
    back = t.s.pos[name].copy()
    t.bowl(name, [*t.s.pos[below][:2], t.s.pos["doll_in_medium"][2] + doll.size[2] - layouts.BOWL_FLOOR[name]])
    t.s.step(6)
    t.bowl(name, back)
    t.dolls()
    return t.stack()


def fills_free_mats(compiled, seed=0):
    t = Table(compiled, seed)
    t.fill_free_mats()
    return t.stack()


def nearest_free_mats(compiled, seed=0):
    """The doll of the big bowl goes on the free mat nearest to it, the other doll on the one that is left."""
    t = Table(compiled, seed)
    near, far = sorted(t.free_mats(), key=lambda m: np.hypot(*(np.array(t.mat(m)[:2]) - t.s.pos["bowl_big"][:2])))
    t.doll("doll_in_big", t.mat(near))
    t.doll("doll_in_medium", t.mat(far))
    return t.stack()


def stacks_on_the_dolls(compiled, seed=0):
    """Leaves the dolls where they are: the upper bowls rest on them. In the simulator that topples at once."""
    t = Table(compiled, seed)
    if layouts.middle_bowl(t.scene) != "bowl_big":
        t.bowl("bowl_big", [*layouts.beside(t.scene, "bowl_big"), 0.0], riders=("doll_in_big",))
    for name, below, riders in (
        ("bowl_medium", "doll_in_big", ("doll_in_medium",)),
        ("bowl_small", "doll_in_medium", ()),
    ):
        top = t.s.pos[below] + (0.0, 0.0, t.scene[below].size[2] - layouts.BOWL_FLOOR[name])
        t.bowl(name, top, riders=riders)
    return common.finish(t.s)


def falls_short(compiled, seed=0):
    """Builds the stack where the big bowl stands. The arm with the last bowl does not get there and lets go of it."""
    t = Table(compiled, seed)
    t.dolls()
    far = next(n for n in BY_SIZE if n not in ("bowl_big", layouts.middle_bowl(t.scene)))
    t.onto(layouts.middle_bowl(t.scene), "bowl_big", arm=common.arm_for(float(t.s.pos["bowl_big"][0])))
    t.bowl(far, [0.24 * np.sign(t.s.pos["bowl_big"][0]), -0.24, 0.0])
    return common.finish(t.s)


def leaves_dolls_on_the_table(compiled, seed=0):
    t = Table(compiled, seed)
    for name in BLOCKERS:
        t.doll(name, [0.30 * np.sign(t.s.pos[name][0] or 1.0), -0.20, 0.0])
    return t.stack()


def leaves_the_bowls(compiled, seed=0):
    t = Table(compiled, seed)
    t.dolls()
    return common.finish(t.s)


def leaves_a_doll_lying(compiled, seed=0):
    """A doll of the row falls over behind its mat, its middle still over it, as it did in the simulator."""
    t = Table(compiled, seed)
    victim = next(name for name in layouts.ON_MATS if name not in t.shifts)
    t.dolls()
    t.s.quat[victim] = np.array([np.cos(0.8), np.sin(0.8), 0.0, 0.0])
    t.s.pos[victim] = t.s.pos[victim] + (0.0, 0.03, 0.02)
    t.s.step(6)
    return t.stack()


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
    return t.stack()


gap, outside = (partial(common.only_where, there, PILOT) for there in (lambda scene: not complete(scene), big_outside))

CASES = [
    Case(
        "empties_sorts_stacks",
        empties_sorts_stacks,
        "moves the doll of the row that is in the way, puts each doll in its place, brings the big bowl to where both "
        "arms reach and stacks the others in it by size",
        success=True,
        low=99.9,
    ),
    Case(
        "other_doll_first",
        partial(empties_sorts_stacks, order=BLOCKERS[::-1]),
        "the same, starting with the doll of the medium bowl",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "slides_the_doll_up",
        gap(slides_the_doll_up),
        "the same, but the doll of the row is slid to the next mat and not picked up",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "passes_it_over",
        outside(passes_it_over),
        "leaves the big bowl where it stands; the far bowl goes from hand to hand in the air",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "puts_it_down_between",
        outside(partial(passes_it_over, in_the_air=False)),
        "leaves the big bowl where it stands; one arm puts the far bowl down where the other can take it",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "onto_the_middle_one",
        onto_the_middle_one,
        "each arm sets its bowl on the one in the middle, whatever the sizes",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "small_bowl_first",
        partial(common.only_where, lambda scene: layouts.middle_bowl(scene) == "bowl_medium", PILOT)(small_bowl_first),
        "small bowl into the medium one, then both into the big one",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "carries_two_across_the_row",
        partial(common.only_where, lambda scene: layouts.middle_bowl(scene) == "bowl_medium", PILOT)(
            partial(small_bowl_first, across_the_row=True)
        ),
        "the same; the medium bowl is held by its rim, and the way leads across the row of dolls",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "upside_down",
        upside_down,
        "turns the bowls over and nests them on their rims, the biggest outside",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "dolls_on_the_table_first",
        dolls_on_the_table_first,
        "sets both dolls on the table, stacks the bowls, then sorts the row: two grasps more",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "sorts_again",
        gap(sorts_again),
        "fills the free mats, sees that the row is not in order, and sorts it then",
        success=True,
        low=96,
        equal=True,
        axes={"plan": (1.0, 1.0), "economy": (0.8, 1.0)},
    ),
    Case(
        "turns_the_row_round",
        turns_the_row_round,
        "sorts the row in the other direction, for which more dolls have to move",
        success=True,
        low=96,
        equal=True,
        axes={"plan": (1.0, 1.0), "outcome": (1.0, 1.0), "economy": (0.75, 1.0)},
    ),
    Case(
        "sees_the_doll_too_late",
        partial(common.only_where, lambda scene: layouts.middle_bowl(scene) != "bowl_big", PILOT)(
            sees_the_doll_too_late
        ),
        "sets the small bowl on the doll in the medium one, takes it off again and does it properly",
        success=True,
        low=80,
        high=85,
        axes={"staging": (0.0, 0.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "knocks_a_doll_over",
        knocks_a_doll_over,
        "the right plan, but a doll of the row falls over and is stood up again",
        success=True,
        low=87,
        high=91,
        axes={"care": (0.0, 0.0), "plan": (1.0, 1.0)},
    ),
    Case(
        "leaves_a_doll_lying",
        leaves_a_doll_lying,
        "the right plan, but a doll of the row is knocked over and stays where it fell, across its mat",
        success=False,
        low=35,
        high=45,
        axes={"care": (0.0, 0.0), "plan": (0.3, 0.7), "outcome": (0.74, 0.76)},
    ),
    Case(
        "fills_free_mats",
        gap(fills_free_mats),
        "puts the two dolls on the two free mats, the taller one towards the tall end: the row is not in order",
        success=False,
        low=40,
        high=47,
        axes={"plan": (0.0, 0.34), "outcome": (1.0, 1.0)},
    ),
    Case(
        "nearest_free_mats",
        gap(nearest_free_mats),
        "puts each doll on the nearest free mat",
        success=False,
        low=40,
        high=51,
        axes={"plan": (0.0, 0.5), "outcome": (1.0, 1.0)},
    ),
    Case(
        "falls_short",
        outside(falls_short),
        "builds the stack where the big bowl stands; the last bowl is out of the reach of that arm and ends on the table",
        success=False,
        low=49,
        high=51,
        axes={"plan": (1.0, 1.0), "outcome": (0.74, 0.76)},
    ),
    Case(
        "leaves_the_bowls",
        leaves_the_bowls,
        "sorts the row and leaves the bowls where they are",
        success=False,
        low=39,
        high=41,
        axes={"plan": (1.0, 1.0), "outcome": (0.5, 0.5)},
    ),
    Case(
        "leaves_dolls_on_the_table",
        leaves_dolls_on_the_table,
        "clears and stacks the bowls but leaves the dolls on the table",
        success=False,
        low=19,
        high=21,
        axes={"plan": (0.0, 0.0), "outcome": (0.5, 0.5)},
    ),
    Case(
        "stacks_on_the_dolls",
        stacks_on_the_dolls,
        "stacks the bowls with the dolls still in them",
        success=False,
        high=1,
        axes={"plan": (0.0, 0.0), "staging": (0.0, 0.0), "outcome": (0.0, 0.0)},
    ),
    Case(
        "one_hand_stays_out",
        common.hand_stays_out(empties_sorts_stacks),
        "as the first row, but one hand stays out over the table",
        success=False,
        low=55.5,
        high=56.5,
        axes={"outcome": (0.9, 0.9)},
    ),
]
