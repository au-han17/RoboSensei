"""Scripted executions of the bowls pilot: the reference, variants that are as good, and the lures.

Every execution is computed from the sampled scene, so it runs on any seed (``build(compiled, seed)``). Some make sense in
some kinds of scenes only (``bowls.KINDS``).
"""

from __future__ import annotations

from functools import partial

import numpy as np

from kata.geometry import quat_multiply
from kata.strategies import Case
from task.RoboDojo.next_gen.pilots import common, layouts
from task.RoboDojo.next_gen.pilots.layouts import stack_bowls_with_blockers as bowls
from task.RoboDojo.next_gen.pilots.layouts.stack_bowls_with_blockers import (
    BIG,
    BIG_BETWEEN,
    IN_BOWLS,
    MEDIUM,
    MEDIUM_BETWEEN,
    SIDE_BY_SIDE,
    SMALL,
)

PILOT = "stack_bowls_with_blockers"
BY_SIZE = (BIG, MEDIUM, SMALL)
# Underside of a bowl above that of the one it rests on, as they came to rest in the simulator (``steady.py``).
SEAT = {
    (BIG, MEDIUM): 0.022,
    (MEDIUM, SMALL): 0.008,
    (BIG, SMALL): 0.018,
    (SMALL, MEDIUM): 0.045,
    (MEDIUM, BIG): 0.030,
    (SMALL, BIG): 0.045,
}
BETWEEN = (0.0, -0.12, 0.17)  # where one hand gives a bowl to the other


class Table:
    def __init__(self, compiled, seed):
        self.s = common.scenario(compiled, PILOT, seed=seed)
        self.scene = layouts.sample(PILOT, seed)
        self.kind, self.own = bowls.kind_of(self.scene), bowls.own_mats(self.scene)
        self.order = bowls.to_move(self.scene)
        # The arm that alone reaches the big bowl, or the one that brings the medium bowl to it where both reach it.
        self.near = bowls.only_arm(self.scene[BIG]) or bowls.arm_at(self.scene[MEDIUM])
        self.outward = 1.0 if self.near == "right" else -1.0

    def mat(self, index):
        return [*self.scene[f"mat{index}"].pos[:2], bowls.MAT_HEIGHT]

    def doll(self, name, goal=None, lift=0.14):
        common.place(self.s, name, self.mat(self.own[name]) if goal is None else goal, lift=lift)

    def dolls(self, order=None):
        for name in self.order if order is None else order:
            self.doll(name)

    def bowl(self, name, goal, *, arm=None, riders=(), release=True, lift=0.12):
        """Take a bowl somewhere; what stands in it rides along."""
        s, goal = self.s, np.array(goal, dtype=float)
        arm = arm or common.arm_for(float(s.pos[name][0]))
        if name not in s.holding:
            s.step(12)  # a hand takes about half a second and more from one bowl to the next
            s.grasp(arm, name)
        start = s.pos[name].copy()
        above = {rider: s.pos[rider] - start for rider in riders}
        for index in range(1, 13):
            share = index / 12
            here = start + share * (goal - start) + np.array([0.0, 0.0, lift * np.sin(np.pi * share)])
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

    def down_between(self, name):
        self.bowl(name, [*bowls.MIDDLE, 0.0])

    def stack(self):
        """The big bowl stays. A bowl from the far side goes into the medium one, or is put down between the arms."""
        if self.kind == MEDIUM_BETWEEN:
            self.onto(SMALL, MEDIUM)
            self.onto(MEDIUM, BIG, riders=(SMALL,), arm=self.near)
        elif self.kind == BIG_BETWEEN:
            self.onto(MEDIUM, BIG)
            self.onto(SMALL, MEDIUM)
        else:
            self.down_between(MEDIUM)
            self.onto(MEDIUM, BIG, arm=self.near)
            self.onto(SMALL, MEDIUM)

    def spare(self, index):
        """Places on the table in front of the row where a doll can stand for a while."""
        x, y = ((-0.30, -0.17), (0.30, -0.17), (-0.24, -0.33), (0.24, -0.33), (0.36, -0.30))[index]
        return [self.outward * x, y, 0.0]

    def loose(self):
        """The dolls that do not stand on a mat."""
        return [name for name in self.own if not self.scene[name].on.startswith("mat")]


def empties_sorts_stacks(compiled, seed=0):
    t = Table(compiled, seed)
    t.dolls()
    t.stack()
    return common.finish(t.s)


# How a slanted nest came to rest in the simulator, from the place of the big bowl: the medium bowl leans by 29 degrees, the
# small one by 42. It bore the same knocks as a straight one, up to 0.5 m/s.
SLANTED = {
    MEDIUM: ((0.0152, 0.0318, 0.0311), (0.968, 0.222, -0.113, -0.003)),
    SMALL: ((0.0354, -0.0108, 0.0430), (0.922, -0.007, -0.362, -0.137)),
}


def the_nest_slants(compiled, seed=0):
    """The reference, but the two upper bowls come to rest slanted. The stack stands all the same."""
    t = Table(compiled, seed)
    t.dolls()
    t.stack()
    for name, (offset, turned) in SLANTED.items():
        t.s.pos[name] = t.s.pos[BIG] + np.array(offset)
        t.s.quat[name] = np.array(turned) / np.linalg.norm(turned)
    t.s.step(10)
    return common.finish(t.s)


def dolls_of_the_bowls_first(compiled, seed=0):
    t = Table(compiled, seed)
    t.dolls(bowls.to_move(t.scene, first=IN_BOWLS))
    t.stack()
    return common.finish(t.s)


def one_at_a_time(compiled, seed=0):
    """The small bowl is put down beside the medium one, so that the near arm carries each bowl alone."""
    t = Table(compiled, seed)
    t.dolls()
    t.bowl(SMALL, [t.s.pos[MEDIUM][0] - t.outward * 0.16, -0.27, 0.0])
    t.onto(MEDIUM, BIG, arm=t.near)
    t.onto(SMALL, MEDIUM, arm=t.near)
    return common.finish(t.s)


def in_the_air(compiled, seed=0):
    """The bowl of the far side goes from hand to hand in the air."""
    t = Table(compiled, seed)
    t.dolls()
    far = SMALL if t.kind == MEDIUM_BETWEEN else MEDIUM
    if t.kind == MEDIUM_BETWEEN:
        t.onto(MEDIUM, BIG, arm=t.near)
    t.bowl(far, BETWEEN, release=False)
    t.s.grasp(t.near, far)
    t.s.step(6)
    t.s.holding[far] = t.near
    t.onto(far, MEDIUM if far == SMALL else BIG, arm=t.near)
    if t.kind == SIDE_BY_SIDE:
        t.onto(SMALL, MEDIUM)
    return common.finish(t.s)


def small_into_the_big_one_first(compiled, seed=0):
    """The other order that has the big bowl at the bottom: small, then medium on top of it."""
    t = Table(compiled, seed)
    t.dolls()
    t.onto(SMALL, BIG)
    if t.kind == SIDE_BY_SIDE:
        t.down_between(MEDIUM)
    t.onto(MEDIUM, SMALL, arm=t.near)
    return common.finish(t.s)


def both_nested_between(compiled, seed=0):
    """Small into medium where that is put down between the arms, and both go on together."""
    t = Table(compiled, seed)
    t.dolls()
    t.down_between(MEDIUM)
    t.onto(SMALL, MEDIUM)
    t.onto(MEDIUM, BIG, riders=(SMALL,), arm=t.near)
    return common.finish(t.s)


def nudges_the_big_bowl(compiled, seed=0, *, far=0.03):
    """The hand that takes the doll out of the big bowl shoves the bowl along the table by ``far`` metres."""
    t = Table(compiled, seed)
    before = t.order[: t.order.index("doll_in_big") + 1]
    t.dolls(before)
    t.s.pos[BIG] = t.s.pos[BIG] + np.array([0.6 * far, 0.8 * far, 0.0])
    t.s.step(2)
    t.dolls(t.order[len(before) :])
    t.stack()
    return common.finish(t.s)


def bumps_into_the_big_bowl(compiled, seed=0, *, lean=0.44):
    """It tips on the edge of its foot, so its middle rises by up to 16 mm, and falls back. Seen in the simulator."""
    t = Table(compiled, seed)
    t.dolls()
    place, upright = t.s.pos[BIG].copy(), t.s.quat[BIG].copy()
    for share in (0.5, 1.0, 1.0, 0.5):
        half = share * lean / 2
        t.s.pos[BIG] = place + np.array([0.0, 0.0, 0.0374 * share * lean])
        t.s.quat[BIG] = quat_multiply(np.array([np.cos(half), np.sin(half), 0.0, 0.0]), upright)
        t.s.step(3)
    t.s.pos[BIG], t.s.quat[BIG] = place, upright
    t.s.step(2)
    t.stack()
    return common.finish(t.s)


def lifts_the_big_bowl(compiled, seed=0):
    """Picks the empty big bowl up and sets it down 4.5 cm further, less than a nudge may be."""
    t = Table(compiled, seed)
    t.dolls()
    t.bowl(BIG, t.s.pos[BIG] + (0.027, 0.036, 0.0), arm=t.near)
    t.stack()
    return common.finish(t.s)


def turns_the_row_round(compiled, seed=0):
    """Sorts the row the other way round, for which more dolls have to move."""
    t = Table(compiled, seed)
    for index, (name, mat) in enumerate(bowls.turned_row(t.scene)):
        t.doll(name, t.spare(index % 5) if mat is None else t.mat(mat))
    t.stack()
    return common.finish(t.s)


def dolls_on_the_table_first(compiled, seed=0):
    """The dolls that are not on a mat stand on the table while the bowls are stacked, and go to the row last."""
    t = Table(compiled, seed)
    for index, name in enumerate(t.loose()):
        t.doll(name, t.spare(index))
    t.stack()
    t.dolls()
    return common.finish(t.s)


def free_mats(t: Table) -> dict:
    """The dolls that are not on a mat go to the free mats, the taller one towards the tall end."""
    taken = {t.scene[name].on for name in t.own}
    free = [index for index in range(5) if f"mat{index}" not in taken]
    return dict(zip(sorted(t.loose(), key=lambda name: t.own[name]), free, strict=True))


def fills_free_mats(compiled, seed=0):
    t = Table(compiled, seed)
    for name, mat in free_mats(t).items():
        t.doll(name, t.mat(mat))
    t.stack()
    return common.finish(t.s)


def fills_mats_then_sorts(compiled, seed=0):
    """Fills the free mats, sees that the row is not in order, and sorts it. Where no mat is free, a doll waits aside."""
    t = Table(compiled, seed)
    at = {name: int(t.scene[name].on[3:]) for name in t.own if t.scene[name].on.startswith("mat")} | free_mats(t)
    for name, mat in free_mats(t).items():
        t.doll(name, t.mat(mat))
    index = 0
    while wrong := [name for name in t.own if at[name] != t.own[name]]:
        free = [name for name in wrong if t.own[name] not in at.values()]
        name = free[0] if free else wrong[0]
        t.doll(name, None if free else t.spare(index))
        index += not free
        at[name] = t.own[name] if free else None
    t.stack()
    return common.finish(t.s)


def sees_the_doll_too_late(compiled, seed=0):
    """Sets a bowl on the doll that stands in the bowl below, takes it off again and does it properly."""
    t = Table(compiled, seed)
    name = MEDIUM if t.kind == SIDE_BY_SIDE else SMALL
    below, doll = (MEDIUM, "doll_in_medium") if t.kind == MEDIUM_BETWEEN else (BIG, "doll_in_big")
    if t.kind == SIDE_BY_SIDE:  # the medium bowl is empty first
        t.doll("doll_in_medium", None if t.order[0] == "doll_in_medium" else t.spare(0))
    back = t.s.pos[name].copy()
    top = t.s.pos[doll][2] + t.scene[doll].size[2] - bowls.BOWL_FLOOR[name]
    t.bowl(name, [*t.s.pos[below][:2], top])
    t.s.step(6)
    t.bowl(name, back)
    t.dolls(
        bowls.to_move(t.scene)
        if t.kind != SIDE_BY_SIDE
        else [n for n in t.order if n != "doll_in_medium"] + ["doll_in_medium"]
    )
    t.stack()
    return common.finish(t.s)


def tipped_over(t: Table, name: str, stood_up: bool) -> None:
    """A doll falls over, and is stood up again where it fell."""
    t.s.quat[name] = np.array([np.cos(0.8), np.sin(0.8), 0.0, 0.0])
    t.s.step(8)
    if stood_up:
        t.s.grasp(common.arm_for(float(t.s.pos[name][0])), name)
        t.s.quat[name] = np.array([1.0, 0.0, 0.0, 0.0])
        t.s.step(4)
        t.s.release(name)


def standing(t: Table) -> str:
    """A doll that is in its place from the start, or else the first one that is not."""
    shifts = bowls.to_shift(t.scene)
    return next((name for name in bowls.ON_MATS if name not in shifts), shifts[0])


def knocks_a_doll_over(compiled, seed=0, *, stood_up=True):
    t = Table(compiled, seed)
    t.dolls()
    tipped_over(t, standing(t), stood_up)
    t.stack()
    return common.finish(t.s)


def takes_it_with_the_doll_there(compiled, seed=0):
    """The hand goes for the small bowl while the doll stands before it. The doll falls over and is stood up on its mat."""
    t = Table(compiled, seed)
    t.s.move({f"{t.near}_ee": t.s.pos[SMALL] + (0.0, 0.0, 0.10)}, 6)
    tipped_over(t, "doll_row2", False)
    t.s.quat["doll_row2"] = np.array([1.0, 0.0, 0.0, 0.0])
    t.dolls(["doll_row2", *(name for name in t.order if name != "doll_row2")])
    t.stack()
    return common.finish(t.s)


def big_bowl_goes_to_the_middle(compiled, seed=0, *, back=False):
    """Where both arms reach, and the others come to it there."""
    t = Table(compiled, seed)
    t.dolls()
    spot = [*bowls.MIDDLE, 0.0]
    if t.kind == MEDIUM_BETWEEN:
        spot[0] = t.s.pos[MEDIUM][0] + t.outward * 0.20
    t.bowl(BIG, spot)
    t.onto(MEDIUM, BIG)
    t.onto(SMALL, MEDIUM)
    if back:
        t.bowl(BIG, [*t.scene[BIG].pos[:2], 0.0], riders=(MEDIUM, SMALL), arm=t.near)
    return common.finish(t.s)


def big_bowl_goes_away_and_comes_back(compiled, seed=0):
    """Its doll rides along. At the end the bowl stands where it stood."""
    t = Table(compiled, seed)
    away = [0.6 * t.s.pos[BIG][0], -0.28, 0.0] if t.kind == MEDIUM_BETWEEN else [*bowls.MIDDLE, 0.0]
    t.bowl(BIG, away, riders=("doll_in_big",))
    t.bowl(BIG, [*t.scene[BIG].pos[:2], 0.0], riders=("doll_in_big",), arm=t.near)
    t.dolls()
    t.stack()
    return common.finish(t.s)


def onto_the_medium_one(compiled, seed=0, *, big_last=True):
    """The stack grows on the medium bowl between the arms: small and big on it, or big and small."""
    t = Table(compiled, seed)
    t.dolls()
    if t.kind == SIDE_BY_SIDE:
        t.down_between(MEDIUM)
    for name, below in ((SMALL, MEDIUM), (BIG, SMALL)) if big_last else ((BIG, MEDIUM), (SMALL, BIG)):
        t.onto(name, below)
    return common.finish(t.s)


def doll_only_put_aside(compiled, seed=0):
    """The doll beside the small bowl is put on the table, out of the way, and stays there."""
    t = Table(compiled, seed)
    t.doll("doll_row2", t.spare(1))
    t.dolls([name for name in t.order if name != "doll_row2"])
    t.stack()
    return common.finish(t.s)


def falls_short(compiled, seed=0):
    """One arm builds the stack where the big bowl stands. The last bowl is out of its reach and ends on the table."""
    t = Table(compiled, seed)
    t.dolls()
    far = SMALL if t.kind == MEDIUM_BETWEEN else MEDIUM
    t.onto(MEDIUM if far == SMALL else SMALL, BIG, arm=t.near)
    t.bowl(far, [t.outward * 0.10, -0.25, 0.0])
    return common.finish(t.s)


def leaves_the_bowls(compiled, seed=0):
    t = Table(compiled, seed)
    t.dolls()
    return common.finish(t.s)


def leaves_dolls_on_the_table(compiled, seed=0):
    t = Table(compiled, seed)
    for index, name in enumerate(t.loose()):
        t.doll(name, t.spare(index))
    t.stack()
    return common.finish(t.s)


def a_doll_on_a_doll(compiled, seed=0):
    """The last doll is set on top of one that stands on a mat. Its own mat stays empty."""
    t = Table(compiled, seed)
    t.dolls(t.order[:-1])
    below = standing(t)
    t.doll(t.order[-1], [*t.s.pos[below][:2], t.s.pos[below][2] + t.scene[below].size[2]])
    t.stack()
    return common.finish(t.s)


def stacks_on_the_dolls(compiled, seed=0):
    """Leaves the dolls where they are: the upper bowls rest on them. In the simulator that topples at once."""
    t = Table(compiled, seed)
    if t.kind == SIDE_BY_SIDE:
        t.doll("doll_row2", t.spare(1))
        t.bowl(MEDIUM, [*bowls.MIDDLE, 0.0], riders=("doll_in_medium",))
    for name, below, riders in ((MEDIUM, "doll_in_big", ("doll_in_medium",)), (SMALL, "doll_in_medium", ())):
        top = t.s.pos[below] + (0.0, 0.0, t.scene[below].size[2] - bowls.BOWL_FLOOR[name])
        t.bowl(name, top, riders=riders)
    return common.finish(t.s)


def where(*kinds: str):
    """The execution makes sense in these kinds of scenes only."""
    return partial(common.only_where, lambda scene: bowls.kind_of(scene) in kinds, PILOT)


ASIDE, HAND_OVER = where(BIG_BETWEEN, SIDE_BY_SIDE), where(MEDIUM_BETWEEN, SIDE_BY_SIDE)
FULL = {"staging": (1.0, 1.0), "care": (1.0, 1.0), "outcome": (1.0, 1.0), "plan": (1.0, 1.0)}
# What is left of economy if the big bowl was moved by 10 cm or more or lifted, if it ends on another one, if it was shoved by
# 7 cm: the weight times way that leaving it would have taken, as a share of what this takes.
MOVED, ON_ANOTHER, SHOVED = (0.55, 0.85), (0.65, 0.87), (0.70, 0.90)

CASES = [
    Case(
        "empties_sorts_stacks",
        empties_sorts_stacks,
        "Sorts the dolls into the row by height, then stacks the bowls in the big one, which stays where it stands",
        success=True,
        low=99.9,
    ),
    Case(
        "the_nest_slants",
        the_nest_slants,
        "The same, but the upper bowls come to rest slanted in the big one, by 29 and 42 degrees",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "dolls_of_the_bowls_first",
        dolls_of_the_bowls_first,
        "The same; the dolls from the bowls first, as far as their mats are free",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "one_at_a_time",
        where(MEDIUM_BETWEEN)(one_at_a_time),
        "The same; the small bowl is put down beside the medium one, and the near arm brings each bowl alone",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "in_the_air",
        HAND_OVER(in_the_air),
        "The same; the bowl from the far side goes from hand to hand in the air",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "small_into_the_big_one_first",
        ASIDE(small_into_the_big_one_first),
        "The same, but the small bowl goes into the big one first and the medium one on top",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "both_nested_between",
        where(SIDE_BY_SIDE)(both_nested_between),
        "The same; the small bowl goes into the medium one between the arms, and both go to the big one together",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "brushes_the_big_bowl",
        partial(nudges_the_big_bowl, far=0.015),
        "The same, but a hand brushes the big bowl and moves it by 1.5 cm",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "bumps_into_the_big_bowl",
        bumps_into_the_big_bowl,
        "The same, but a bowl in the hand bumps into the rim of the big one, which tips by 25 degrees and falls back",
        success=True,
        low=99.9,
        equal=True,
    ),
    Case(
        "turns_the_row_round",
        turns_the_row_round,
        "Sorts the row the other way round, for which more dolls may have to move: up to three grasps more",
        success=True,
        low=96,
        axes=FULL,
    ),
    Case(
        "dolls_on_the_table_first",
        dolls_on_the_table_first,
        "Sets the loose dolls on the table, stacks the bowls, then sorts the row: two grasps more, or three where three dolls "
        "are loose",
        success=True,
        low=96.9,
        axes=FULL,
    ),
    Case(
        "fills_mats_then_sorts",
        fills_mats_then_sorts,
        "Fills the free mats, sees that the row is not in order, and sorts it: two to five grasps more",
        success=True,
        low=94.9,
        axes=FULL,
    ),
    Case(
        "sees_the_doll_too_late",
        sees_the_doll_too_late,
        "Lets a bowl go on the doll in the one below, takes it off again and does it properly",
        success=True,
        low=82,
        high=85,
        axes={**FULL, "staging": (0.0, 0.0)},
    ),
    Case(
        "knocks_a_doll_over",
        knocks_a_doll_over,
        "The right plan, but a doll falls over and is stood up again",
        success=True,
        low=89.9,
        high=90.1,
        axes={**FULL, "care": (0.0, 0.0)},
    ),
    Case(
        "takes_it_with_the_doll_there",
        where(SIDE_BY_SIDE)(takes_it_with_the_doll_there),
        "Goes for the small bowl while the doll stands before it; the doll falls over and is stood up on its mat",
        success=True,
        low=89.9,
        axes={"plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "moves_the_big_bowl",
        HAND_OVER(big_bowl_goes_to_the_middle),
        "Carries the big bowl to where both arms reach, and stacks the others in it there",
        success=True,
        low=93,
        high=98,
        axes={**FULL, "economy": MOVED},
    ),
    Case(
        "moves_it_and_the_stack_back",
        HAND_OVER(partial(big_bowl_goes_to_the_middle, back=True)),
        "The same, and carries the stack back to where the big bowl stood",
        success=True,
        low=93,
        high=98,
        axes={**FULL, "economy": MOVED},
    ),
    Case(
        "big_bowl_goes_away_and_comes_back",
        HAND_OVER(big_bowl_goes_away_and_comes_back),
        "Moves the big bowl with its doll, brings it back, and does the rest right",
        success=True,
        low=92.5,
        high=98,
        axes={**FULL, "economy": (0.5, 0.85)},
    ),
    Case(
        "nudges_the_big_bowl",
        partial(nudges_the_big_bowl, far=0.04),
        "The right plan, but the big bowl is shoved by 4 cm on the way",
        success=True,
        low=98,
        high=99.5,
        axes={**FULL, "economy": (0.87, 0.97)},
    ),
    Case(
        "shoves_the_big_bowl",
        partial(nudges_the_big_bowl, far=0.07),
        "The right plan, but the big bowl is shoved by 7 cm on the way",
        success=True,
        low=95.5,
        high=99,
        axes={**FULL, "economy": SHOVED},
    ),
    Case(
        "lifts_the_big_bowl",
        lifts_the_big_bowl,
        "The right plan, but the big bowl is picked up on the way and set down again within 5 cm of its place",
        success=True,
        low=93,
        high=98,
        axes={**FULL, "economy": MOVED},
    ),
    Case(
        "onto_the_medium_one",
        HAND_OVER(onto_the_medium_one),
        "Stacks between the arms on the medium bowl: the small one in it, and the big one on top",
        success=True,
        low=93,
        high=98,
        axes={**FULL, "economy": ON_ANOTHER},
    ),
    Case(
        "big_one_in_the_middle_of_it",
        HAND_OVER(partial(onto_the_medium_one, big_last=False)),
        "The same, but the big bowl goes onto the medium one and the small one into the big one",
        success=True,
        low=93,
        high=98,
        axes={**FULL, "economy": ON_ANOTHER},
    ),
    Case(
        "fills_free_mats",
        fills_free_mats,
        "Puts the loose dolls on the free mats, the taller one towards the tall end: the row is not in order",
        success=False,
        low=39.9,
        high=50.1,
        axes={"plan": (0.0, 0.51), "outcome": (1.0, 1.0)},
    ),
    Case(
        "doll_only_put_aside",
        where(SIDE_BY_SIDE)(doll_only_put_aside),
        "Puts the doll beside the small bowl on the table, out of the way, and leaves it there",
        success=False,
        low=48.2,
        high=49.4,
        axes={"outcome": (0.83, 0.84)},
    ),
    Case(
        "falls_short",
        HAND_OVER(falls_short),
        "Builds with one arm where the big bowl stands; the last bowl is out of its reach and ends on the table",
        success=False,
        low=49.9,
        high=50.1,
        axes={"plan": (1.0, 1.0), "outcome": (0.75, 0.75)},
    ),
    Case(
        "leaves_the_bowls",
        leaves_the_bowls,
        "Sorts the row and leaves the bowls where they are",
        success=False,
        low=39.9,
        high=40.1,
        axes={"plan": (1.0, 1.0), "outcome": (0.5, 0.5)},
    ),
    Case(
        "a_doll_on_a_doll",
        a_doll_on_a_doll,
        "Sets the last doll on top of another one instead of on its mat",
        success=False,
        low=43.2,
        high=49.4,
    ),
    Case(
        "leaves_dolls_on_the_table",
        leaves_dolls_on_the_table,
        "Clears and stacks the bowls but leaves the dolls on the table",
        success=False,
        low=19.9,
        high=20.1,
        axes={"plan": (0.0, 0.0), "outcome": (0.5, 0.5)},
    ),
    Case(
        "stacks_on_the_dolls",
        stacks_on_the_dolls,
        "Stacks the bowls with the dolls still in them",
        success=False,
        high=1,
        axes={"plan": (0.0, 0.0), "staging": (0.0, 0.0), "outcome": (0.0, 0.0)},
    ),
    Case(
        "leaves_a_doll_lying",
        partial(knocks_a_doll_over, stood_up=False),
        "The right plan, but a doll is knocked over and stays where it fell",
        success=False,
        low=43.2,
        high=49.4,
        axes={"care": (0.0, 0.0)},
    ),
    Case(
        "one_hand_stays_out",
        common.hand_stays_out(empties_sorts_stacks),
        "As the first row, but one hand stays out over the table",
        success=False,
        low=55.5,
        high=56.5,
        axes={"outcome": (0.9, 0.9), "plan": (1.0, 1.0)},
    ),
]
