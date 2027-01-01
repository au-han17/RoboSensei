"""Scripted executions of the push-T pilot: the reference, variants that are as good, tries that are put right, and the lures.

Every execution is computed from the sampled scene, so it runs on any seed (``build(compiled, seed)``).
"""

from __future__ import annotations

from functools import partial
from itertools import pairwise, permutations
import math

import numpy as np

from kata.strategies import Case
from task.RoboDojo.next_gen.pilots import common, layouts
from task.RoboDojo.next_gen.pilots.layouts import push_T_two_targets as T
from task.RoboDojo.next_gen.pilots.layouts.push_T_two_targets import REDS, TEES

PILOT = "push_T_two_targets"
STAY = 14  # steps of 0.05 s in which the hand lets go of a block and leaves
LOOK = 60  # steps in which it looks and thinks


class Push:
    """An episode in progress: the trace being written and where the blocks are."""

    def __init__(self, compiled, seed):
        self.s = common.scenario(compiled, PILOT, seed=seed)
        self.scene = layouts.sample(PILOT, seed)
        self.yaw = {name: item.yaw for name, item in self.scene.items()}
        self.homes = T.homes(self.scene)
        self.plan = T.pushes(self.scene)

    def at(self, name: str) -> np.ndarray:
        return self.s.pos[name][:2].copy()

    @property
    def here(self) -> dict[str, layouts.Item]:
        return {name: T.moved(self.scene[name], *self.at(name), self.yaw[name]) for name in TEES}

    def slide(self, name, goal, *, yaw=None, steps=16, also=None):
        """Push a block in a straight line, turning it the short way round to ``yaw`` on the way."""
        start = self.yaw[name]
        end = start if yaw is None else start + (yaw - start + 180.0) % 360.0 - 180.0
        arm = common.arm_for(float(self.at(name)[0]))
        common.slide(self.s, arm, name, goal, yaw_from=start, yaw_to=end, steps=steps, also=also)
        self.yaw[name] = end

    def bring(self, name, points, yaw, *, turn="on the way", looks=0.0):
        """Push a block along a way and turn it to ``yaw``: evenly on the way, first, or when it is there. ``looks``: after
        every so many metres the hand waits for 3 s, as a robot does that looks and thinks."""
        if turn == "first":
            self.slide(name, self.at(name), yaw=yaw, steps=6)
        far = sum(math.dist(a, b) for a, b in pairwise([self.at(name), *points]))
        count = max(12, math.ceil(far / len(points) / 0.005)) if looks else 12
        poses = T.poses_along(self.here[name], points, self.yaw[name] if turn == "last" else yaw, count)
        arm, since = common.arm_for(float(self.at(name)[0])), 0.0
        self.s.move({f"{arm}_ee": self.s.pos[name] + np.array([0.0, 0.0, 0.10])}, 6)
        for spot, heading in poses:
            since += math.dist(self.at(name), spot)
            self.s.pos[name][:2] = spot
            common.turn(self.s, name, heading)
            self.s.pos[f"{arm}_ee"] = self.s.pos[name] + np.array([0.0, 0.0, 0.10])
            stop = looks and since >= looks
            self.s.step(LOOK if stop else 1, contacts={(f"{arm}_gripper", name): 0.02})
            since = 0.0 if stop else since
        self.yaw[name] = poses[-1][1]
        if turn == "last":
            self.slide(name, self.at(name), yaw=yaw, steps=6)
        self.s.step(STAY)

    def play(self, names=TEES, **how):
        for name, points, yaw in self.plan:
            if name in names:
                self.bring(name, points, yaw, **how)

    def deal_out(self, deal=None):
        """Bring the blocks from where they lie by now to their places in a deal, by default the best one."""
        here = self.here
        goals = {
            name: goal for name, goal in T.homes(self.scene, deal).items() if not T.there_already(here[name], goal)
        }
        try:
            ways = T.ways_to(here, goals, [self.scene[red].whole for red in REDS])
        except layouts.Retry:  # no way with one bend: straight on, since nothing gives way in a trace
            ways = [(name, [np.array(goal.pos[:2])], goal.yaw) for name, goal in goals.items()]
        for way in ways:
            self.bring(*way)

    def end(self):
        return common.finish(self.s)


# As good as the reference -----------------------------------------------------------------------------------


def best_deal(compiled, seed=0, **how):
    p = Push(compiled, seed)
    p.play(**how)
    return p.end()


def another_order(compiled, seed=0):
    """The blocks in the order that takes longest of all in which their ways are free."""
    p, found = Push(compiled, seed), []
    for order in permutations(TEES):
        now, plan, total = p.here, [], 0.0
        for name in order:
            others = [now[other] for other in TEES if other != name]
            there = p.homes[name]
            points = min(layouts.clear(there, other) for other in others) >= 0.004 and T.way_past(
                now[name], there, others
            )
            if not points:
                break
            total += sum(math.dist(a, b) for a, b in pairwise([now[name].pos[:2], *points]))
            plan.append((name, points, there.yaw))
            now[name] = there
        else:
            found.append((total, plan))
    for way in max(found, key=lambda entry: entry[0])[1]:
        p.bring(*way)
    return p.end()


def looks_then_nudges(compiled, seed=0, *, lift=False):
    """The last block ends 8 mm and 6 degrees off; the hand waits above it for a look and sets it right."""
    p = Push(compiled, seed)
    *before, (name, points, yaw) = p.plan
    for way in before:
        p.bring(*way)
    p.bring(name, [*points[:-1], points[-1] + (0.008, 0.0)], yaw + 6.0)
    p.s.step(10)
    if lift:
        p.s.carry("left", name, [*points[-1], 0.0], 6, lift=0.006)
        common.turn(p.s, name, yaw)
        p.yaw[name] = yaw
        p.s.step(4)
    else:
        p.slide(name, points[-1], yaw=yaw, steps=4)
    return p.end()


def off(p: Push, way: float, angle: float) -> None:
    """The best deal, but every block ends that far beside its place, in the direction that costs most."""
    for name, points, yaw in p.plan:
        x, y, turn = T.worst_way(p.scene, name, way, angle)
        p.bring(name, [*points[:-1], points[-1] + (x, y)], yaw + turn)


def off_by(compiled, seed=0, *, way: float, angle: float):
    p = Push(compiled, seed)
    off(p, way, angle)
    return p.end()


def longer_ways(compiled, seed=0, *, factor: float):
    """Every block is first pushed out and back, so that its way is ``factor`` times as long as it has to be."""
    p = Push(compiled, seed)
    best = T.shortest_push(p.scene)
    more = (factor * best - sum(math.dist(p.at(name), points[-1]) for name, points, _ in p.plan)) / 6
    for name, points, yaw in p.plan:
        start = p.at(name)
        p.bring(name, [start + (0.0, more), start, *points], yaw)
    return p.end()


def half_way_first(compiled, seed=0):
    """The first block is pushed half way and left there, the others go home, and then it follows."""
    p = Push(compiled, seed)
    name, share = T.half_way(p.scene)
    points = dict((n, w) for n, w, _ in p.plan)[name]
    p.bring(name, [p.at(name) + share * (points[0] - p.at(name))], p.yaw[name])
    p.deal_out()
    return p.end()


def round_another(compiled, seed=0):
    """Each block that can goes round another one instead of straight home, in steps of 2 cm with a look after each."""
    p = Push(compiled, seed)
    for name, points, yaw in p.plan:
        here = p.here
        others = [here[other] for other in TEES if other != name]
        p.bring(name, T.way_round(here[name], p.homes[name], others) or points, yaw, looks=0.02)
    return p.end()


def bowed_ways(compiled, seed=0):
    """The same way with looks, but each straight way is bowed by 2 cm, to the side and with the turn that bring the block
    nearest to lying on a wrong red shape."""
    p = Push(compiled, seed)
    for name, points, yaw in p.plan:
        wrong = [p.scene[red] for red, own in zip(REDS, T.best_deal(p.scene), strict=True) if own != name]
        ways = [(T.bowed(p.at(name), points, size), turn) for size in (-0.02, 0.02) for turn in T.TURNS]
        near = [
            max(T.as_if_laid(name, red, T.every_5_mm(p.here[name], way, yaw, turn)) for red in wrong)
            for way, turn in ways
        ]
        way, turn = ways[int(np.argmax(near))]
        p.bring(name, way, yaw, turn=turn, looks=0.02)
    return p.end()


def grazes(compiled, seed=0):
    """The second block brushes the first one, which already lies on its shape, and moves it by 2 mm."""
    p = Push(compiled, seed)
    first, (name, points, yaw), third = p.plan
    p.bring(*first)
    p.slide(name, points[-1], yaw=yaw, also={first[0]: first[1][-1] + (0.002, 0.0)})
    p.s.step(STAY)
    p.bring(*third)
    return p.end()


# Tries that are put right ------------------------------------------------------------------------------------


def one_wrong_at_first(compiled, seed=0):
    """The first block is laid on a wrong red shape; the robot sees it and pushes it on to its own."""
    p = Push(compiled, seed)
    name, red = T.first_wrong(p.scene)
    there = T.home_of(p.scene, name, red)
    others = [p.here[other] for other in TEES if other != name]
    p.bring(name, T.way_past(p.here[name], there, others), there.yaw)
    p.deal_out()
    return p.end()


def put_right(compiled, seed=0, *, wrong: int):
    """All three are laid by the best of the wrong deals with so many blocks in the wrong place, and then put right."""
    p = Push(compiled, seed)
    p.deal_out(T.wrong_deal(p.scene, wrong))
    p.deal_out()
    return p.end()


def each_on_each(compiled, seed=0):
    """Every block is laid on both wrong shapes before it is brought home: seeing by trying."""
    p = Push(compiled, seed)
    for deal in T.all_wrong(p.scene):
        p.deal_out(deal)
    p.deal_out()
    return p.end()


def shoves(compiled, seed=0, *, repairs: bool):
    """The second block shoves the first one, which already lies on its shape, 3 cm away."""
    p = Push(compiled, seed)
    first, (name, points, yaw), third = p.plan
    p.bring(*first)
    p.slide(name, points[-1], yaw=yaw, also={first[0]: first[1][-1] + (0.03, 0.0)})
    p.s.step(STAY)
    if repairs:
        p.slide(first[0], first[1][-1], steps=6)
        p.s.step(STAY)
    p.bring(*third)
    return p.end()


# Mistakes ----------------------------------------------------------------------------------------------------


def tempted(compiled, seed=0, *, habit: str):
    """The deal that a habit picks, each block as well as it goes there."""
    p = Push(compiled, seed)
    p.deal_out(T.tempting_deals(p.scene)[habit])
    return p.end()


def misled(habit: str):
    """In the scenes in which that habit is wrong."""
    build = partial(tempted, habit=habit)
    return common.only_where(lambda scene: T.tempting_deals(scene)[habit] != T.best_deal(scene), PILOT, build)


def nth_deal(compiled, seed=0, *, n: int):
    p = Push(compiled, seed)
    p.deal_out(list(T.deals(p.scene))[n])
    return p.end()


def bar_on_bar(compiled, seed=0):
    """The right deal, but every block with its bar on the middle of the red bar, where its stem misses the red one."""
    p = Push(compiled, seed)
    for name, points, yaw in p.plan:
        p.bring(name, [*points[:-1], T.on_the_bar(p.scene, name)], yaw)
    return p.end()


def carried(compiled, seed=0, *, count: int, lift: float = 0.05):
    """The best deal, but so many of the blocks are picked up and set down on their shapes."""
    p = Push(compiled, seed)
    for n, (name, points, yaw) in enumerate(p.plan):
        if n < count:
            p.slide(name, p.at(name), yaw=yaw, steps=6)
            p.s.carry("left", name, [*points[-1], 0.0], 14, lift=lift)
            p.s.step(STAY)
        else:
            p.bring(name, points, yaw)
    return p.end()


def set_down_beside(compiled, seed=0):
    """The last block is lifted over, set down 9 cm beside the middle of its shape and pushed on from there."""
    p = Push(compiled, seed)
    *before, (name, points, yaw) = p.plan
    for way in before:
        p.bring(*way)
    back = p.at(name) - points[-1]
    p.s.carry("left", name, [*(points[-1] + 0.09 * back / np.linalg.norm(back)), 0.0], 14, lift=0.05)
    p.bring(name, points[-1:], yaw)
    return p.end()


def one_left_empty(compiled, seed=0):
    p = Push(compiled, seed)
    p.play([name for name, *_ in p.plan[:2]])
    return p.end()


def stacked(compiled, seed=0):
    """The first block is laid where it belongs, the two others are set down on top of it."""
    p = Push(compiled, seed)
    first, *others = p.plan
    p.bring(*first)
    for n, (name, *_) in enumerate(others, start=1):
        p.s.carry("left", name, [*first[1][-1], 0.015 * n], 14, lift=0.05)
        p.s.step(STAY)
    return p.end()


SAME = "the same three blocks on the same shapes, "
CASES = [
    Case(
        "best_deal",
        best_deal,
        "adds up for all six deals what would stay unmatched and pushes each block onto its shape of the best one",
        success=True,
        low=99,
    ),
    Case("leaning_hand", best_deal, SAME + "with the hand leaning 25 degrees", True, 99, equal=True),
    Case(
        "turns_before_the_way",
        partial(best_deal, turn="first"),
        SAME + "each turned where it starts",
        True,
        99,
        equal=True,
    ),
    Case(
        "turns_on_the_red", partial(best_deal, turn="last"), SAME + "each turned on its red shape", True, 99, equal=True
    ),
    Case("another_order", another_order, SAME + "in the order that takes longest", True, 99, equal=True),
    Case(
        "in_short_moves",
        partial(best_deal, looks=0.02),
        SAME + "in steps of 2 cm with a look of 3 s after each, as a robot that is told its moves one by one",
        True,
        99,
        equal=True,
    ),
    Case(
        "round_another_block",
        common.only_where(T.goes_round, PILOT, round_another),
        SAME + "but round another block instead of straight, with the same looks: a longer way, and no try more",
        True,
        90,
        axes={"staging": (0.999, 1.0)},
    ),
    Case(
        "looks_on_bowed_ways",
        bowed_ways,
        SAME + "on ways bowed by 2 cm towards a wrong shape, with the same looks: no try more either",
        True,
        99,
        axes={"staging": (0.999, 1.0)},
        equal=True,
    ),
    Case(
        "big_one_with_closed_fingers",
        best_deal,
        SAME + "the big one pushed with closed fingers, a little at a time",
        True,
        95,
        equal=True,
    ),
    Case(
        "half_way_first",
        common.only_where(T.half_way, PILOT, half_way_first),
        SAME + "but one waits half way until the others are home",
        True,
        99,
        equal=True,
    ),
    Case(
        "looks_then_nudges",
        looks_then_nudges,
        SAME + "the last one lands 8 mm and 6 degrees off, the hand waits for a look and sets it right",
        True,
        99,
        equal=True,
    ),
    Case(
        "lifts_a_little_to_set_right",
        partial(looks_then_nudges, lift=True),
        SAME + "the last one lands 8 mm off, and the hand lifts it by 6 mm there to set it right",
        True,
        99,
        equal=True,
    ),
    Case(
        "all_a_little_off",
        partial(off_by, way=0.0025, angle=2.5),
        SAME + "each 2.5 mm and 2.5 degrees beside its best place, in the direction that costs most",
        True,
        99,
        equal=True,
    ),
    Case(
        "ways_a_quarter_longer", partial(longer_ways, factor=1.2), SAME + "on ways a fifth longer", True, 99, equal=True
    ),
    Case(
        "grazes_a_laid_one",
        grazes,
        SAME + "one of them moved by 2 mm when the next one brushes it",
        True,
        99,
        equal=True,
    ),
    Case(
        "one_wrong_at_first",
        common.only_where(T.first_wrong, PILOT, one_wrong_at_first),
        "lays one block on a wrong shape, sees it and pushes it on to its own: one more try",
        True,
        86,
        98,
        axes={"staging": (0.79, 0.81)},
    ),
    Case(
        "two_swapped_then_put_right",
        partial(put_right, wrong=2),
        "lays two blocks on each other's shapes, sees it and swaps them: two more tries",
        True,
        80,
        96,
        axes={"staging": (0.59, 0.61)},
    ),
    Case(
        "all_wrong_then_put_right",
        partial(put_right, wrong=3),
        "lays all three on wrong shapes and puts them right: three more tries",
        True,
        75,
        94,
        axes={"staging": (0.39, 0.41)},
    ),
    Case(
        "every_block_on_every_shape",
        each_on_each,
        "lays every block on every shape before it knows: six more tries",
        True,
        69,
        86,
        axes={"staging": (0.0, 0.0)},
    ),
    Case(
        "shoves_a_laid_one_and_repairs",
        partial(shoves, repairs=True),
        "shoves a block that already lies on its shape 3 cm away and puts it back",
        True,
        94,
        99.5,
    ),
    Case("ways_twice_as_long", partial(longer_ways, factor=2.0), SAME + "but on ways twice as long", True, 91, 98),
    Case("next_best_deal", partial(nth_deal, n=1), "the second best of the six deals", False, 30, 41),
    Case("worst_deal", partial(nth_deal, n=-1), "the worst of the six deals", False, 10, 36),
    Case("biggest_on_biggest", misled("biggest_on_biggest"), "blocks and shapes paired by size", False, 30, 41),
    Case("longest_on_longest", misled("longest_on_longest"), "blocks and shapes paired by length", False, 20, 41),
    Case(
        "thickest_on_thickest",
        misled("thickest_on_thickest"),
        "blocks and shapes paired by how thick their bars are, equally thick shapes by size",
        False,
        30,
        41,
    ),
    Case(
        "best_single_fit_first",
        misled("best_single_fit_first"),
        "the best single fit first, then the best of what is left: the last block gets a shape that it does not fit at all",
        False,
        25,
        41,
    ),
    Case(
        "bars_on_the_bars",
        bar_on_bar,
        "the right deal, but every block with its bar on the middle of the red bar, so its stem misses the red one",
        False,
        40,
        59.99,
    ),
    Case(
        "all_5_mm_off",
        partial(off_by, way=0.005, angle=5.0),
        "the right deal, but every block 5 mm and 5 degrees beside its best place, in the direction that costs most",
        False,
        45,
        59.99,
    ),
    Case(
        "all_9_mm_off",
        partial(off_by, way=0.009, angle=10.0),
        "the right deal, but every block 9 mm and 10 degrees beside its best place",
        False,
        30,
        59,
    ),
    Case("one_carried", partial(carried, count=1), "one block is picked up and set down on its shape", False, 46, 48),
    Case(
        "all_carried", partial(carried, count=3), "all three are picked up and set down on their shapes", False, 19, 21
    ),
    Case(
        "all_carried_low",
        partial(carried, count=3, lift=0.009),
        "all three are carried 9 mm above the table to their shapes",
        False,
        19,
        21,
    ),
    Case(
        "set_down_beside_then_pushed",
        set_down_beside,
        "one block is lifted over, set down beside its shape and pushed onto it from there",
        False,
        46,
        48,
    ),
    Case("one_shape_left_empty", one_left_empty, "two blocks laid, the third one left where it is", False, 15, 48),
    Case(
        "laid_one_shoved_and_left",
        partial(shoves, repairs=False),
        "shoves a block that already lies on its shape 3 cm away and leaves it there",
        False,
        15,
        48,
    ),
    Case(
        "hand_stays_over_the_table",
        common.hand_stays_out(best_deal),
        "the right deal, but one arm is not retracted",
        False,
        55,
        57,
    ),
    Case("stacked", stacked, "one block laid, the two others set down on top of it", False, 1, 15),
]
