"""Scripted executions of the push-T pilot: the reference, variants that are as good, and the lures.

Every execution is computed from the sampled scene, so it runs on any seed (``build(compiled, seed)``).
"""

from __future__ import annotations

from functools import partial

import numpy as np

from kata.strategies import Case
from task.RoboDojo.next_gen.pilots import common, layouts

PILOT = "push_T_two_targets"
RED = ("outline_big", "outline_small")


class Push:
    """An episode in progress: the trace being written and where the blocks have to go."""

    def __init__(self, compiled, seed):
        self.s = common.scenario(compiled, PILOT, seed=seed)
        self.scene = layouts.sample(PILOT, seed)
        self.yaw = {name: item.yaw for name, item in self.scene.items()}
        self.best = layouts.best_pair(self.scene)
        self.across = layouts.across_small(self.scene)

    def slide(self, name, goal, *, yaw=None, steps=14, also=None):
        """Push a block in a straight line, turning it the short way round to ``yaw`` on the way."""
        start = self.yaw[name]
        end = start if yaw is None else start + (yaw - start + 180.0) % 360.0 - 180.0
        arm = common.arm_for(float(self.s.pos[name][0]))
        common.slide(self.s, arm, name, goal, yaw_from=start, yaw_to=end, steps=steps, also=also)
        self.yaw[name] = end

    def bring(self, name, points, yaw, *, turn="on the way"):
        """Push a block along a way and turn it to ``yaw``: first, on the last stretch, or when it is there."""
        if turn == "first":
            self.slide(name, self.s.pos[name][:2], yaw=yaw, steps=6)
        for index, point in enumerate(points):
            last = index == len(points) - 1
            self.slide(name, point, yaw=yaw if turn == "on the way" and last else None, steps=16)
        if turn == "last":
            self.slide(name, points[-1], yaw=yaw, steps=6)
        self.s.step(4)

    def play(self, pair=None, *, limit=1.15, turn="on the way"):
        for name, points, yaw in layouts.pushes(self.scene, pair, limit):
            self.bring(name, points, yaw, turn=turn)


def best_pair(compiled, seed=0, *, turn="on the way"):
    p = Push(compiled, seed)
    p.play(turn=turn)
    return common.finish(p.s)


def aside_first(compiled, seed=0):
    """The block across the smaller shape is only pushed half way, the smaller shape served, then the first brought home."""
    p = Push(compiled, seed)
    (name, points, yaw), (other, way, heading) = layouts.pushes(p.scene)
    begin = p.s.pos[name][:2].copy()
    p.slide(name, begin + 0.62 * (points[0] - begin), yaw=yaw)
    p.bring(other, way, heading)
    p.bring(name, points, yaw)
    return common.finish(p.s)


def looks_then_nudges(compiled, seed=0):
    """The last block ends 8 mm off; the hand goes up for a look and nudges it onto its shape."""
    p = Push(compiled, seed)
    p.play()
    name, points, yaw = layouts.pushes(p.scene)[-1]
    p.s.pos[name][:2] += (0.008, 0.0)
    p.s.step(30)
    p.slide(name, points[-1], yaw=yaw, steps=4)
    p.s.step(4)
    return common.finish(p.s)


def holds_the_stem(compiled, seed=0):
    """Every block is gripped and slid to its shape without leaving the table."""
    p = Push(compiled, seed)
    for name, points, yaw in layouts.pushes(p.scene):
        arm = common.arm_for(float(p.s.pos[name][0]))
        p.s.grasp(arm, name)
        p.bring(name, points, yaw)
        p.s.release(name)
    return common.finish(p.s)


def lifts_to_correct(compiled, seed=0):
    """The last block is pushed onto its shape and ends 8 mm off; it is gripped, lifted by 1 cm and set down in place."""
    p = Push(compiled, seed)
    p.play()
    name, points, _ = layouts.pushes(p.scene)[-1]
    p.s.pos[name][:2] += (0.008, 0.0)
    p.s.step(20)
    arm, table = common.arm_for(float(p.s.pos[name][0])), float(p.s.pos[name][2])
    p.s.carry(arm, name, [*p.s.pos[name][:2], table + 0.010], steps=4, lift=0.0, release=False)
    p.s.carry(arm, name, [*points[-1], table + 0.010], steps=4, lift=0.0, release=False)
    p.s.carry(arm, name, [*points[-1], table], steps=4, lift=0.0)
    return common.finish(p.s)


def turned_there(carried: bool):
    """Every block gets to its shape still pointing the way it did at the start, with its balance point where it has to
    be; there it is lifted by 1 cm, turned and set down. It is pushed there, or ``carried``."""

    def build(compiled, seed=0):
        p = Push(compiled, seed)
        for name, points, yaw in layouts.pushes(p.scene):
            if name not in p.best:
                p.bring(name, points, yaw)
                continue
            kind, home = name[2:], np.asarray(points[-1])
            old, new = (layouts.balance_point(kind, angle) for angle in (p.yaw[name], yaw))
            spot, arm, table = home + new - old, common.arm_for(float(p.s.pos[name][0])), float(p.s.pos[name][2])
            if carried:
                p.s.carry(arm, name, [*spot, table + 0.04], release=False)
                p.s.carry(arm, name, [*spot, table], steps=6, lift=0.0)
                common.turn(p.s, name, yaw)
                p.s.pos[name][:2] = home
                p.yaw[name] = yaw
                p.s.step(6)
                continue
            for point in [*points[:-1], spot]:
                p.slide(name, point)
            p.s.carry(arm, name, [*spot, table + 0.010], steps=4, lift=0.0, release=False)
            common.turn(p.s, name, yaw)
            p.s.carry(arm, name, [*home, table + 0.010], steps=4, lift=0.0, release=False)
            p.s.carry(arm, name, [*home, table], steps=4, lift=0.0)
            p.yaw[name] = yaw
        return common.finish(p.s)

    return build


def hand_stays_there(compiled, seed=0):
    """The best pair, but the hand that pushed last stays where it was, just above the block."""
    p = Push(compiled, seed)
    p.play()
    name, _, _ = layouts.pushes(p.scene)[-1]
    hand = next(
        f"{arm}_ee" for arm in ("left", "right") if np.hypot(*(p.s.pos[f"{arm}_ee"] - p.s.pos[name])[:2]) < 0.02
    )
    there = np.array([*p.s.pos[name][:2], 0.035])
    trace = common.finish(p.s)
    trace.pos[hand][-20:] = there
    return trace


def grazes(compiled, seed=0):
    """The first block brushes another one for 2 cm of its way and moves it by 4 mm."""
    p = Push(compiled, seed)
    name, points, _ = layouts.pushes(p.scene)[0]
    brushed = next(block for block in p.best if block != name)
    begin = p.s.pos[name][:2].copy()
    way = points[0] - begin
    ahead = way / np.linalg.norm(way)
    p.slide(name, begin + 0.4 * way, steps=8)
    side = np.array([-ahead[1], ahead[0]])
    side *= np.copysign(1.0, (p.s.pos[brushed][:2] - begin) @ side)  # away from the first block
    aside = p.s.pos[brushed][:2] + 0.004 * side
    p.slide(name, begin + 0.4 * way + min(0.02, 0.5 * np.linalg.norm(way)) * ahead, steps=4, also={brushed: aside})
    p.play()
    return common.finish(p.s)


def off_by(way: float, angle: float):
    """The best pair, but both blocks end that far beside where they should lie (m and degrees)."""

    def build(compiled, seed=0):
        p = Push(compiled, seed)
        for name, points, yaw in layouts.pushes(p.scene):
            if name in p.best:
                points = [*points[:-1], points[-1] + (way, 0.0)]
                yaw += angle
            p.bring(name, points, yaw)
        return common.finish(p.s)

    return build


a_little_off, askew = off_by(0.002, 2.0), off_by(0.009, 10.0)


def shoves_it_out_again(compiled, seed=0):
    """The second block runs into the first one, which already lies in its place, and takes it 3 cm along."""
    p = Push(compiled, seed)
    ways = layouts.pushes(p.scene)
    for name, points, yaw in ways[:-1]:
        p.bring(name, points, yaw)
    laid, (name, points, yaw) = next(each for each in p.best if each != ways[-1][0]), ways[-1]
    home = p.s.pos[laid][:2].copy()
    begin = p.s.pos[name][:2].copy()
    ahead = (home - begin) / np.linalg.norm(home - begin)
    p.slide(name, home - 0.10 * ahead, steps=10)
    p.slide(name, home - 0.07 * ahead, steps=6, also={laid: home + 0.03 * ahead})
    p.slide(name, begin, steps=8)
    p.slide(laid, home, steps=6)
    p.bring(name, points, yaw)
    return common.finish(p.s)


def tempted(habit: str):
    """The pair that a habit picks, matched to the red shapes as well as it goes."""

    def build(compiled, seed=0):
        p = Push(compiled, seed)
        p.play(layouts.tempting_pairs(p.scene)[habit], limit=2.5)
        return common.finish(p.s)

    def misled(scene) -> bool:
        pair = layouts.tempting_pairs(scene)[habit]
        if pair == layouts.best_pair(scene):
            return False
        try:
            layouts.pushes(scene, pair, 2.5)
        except layouts.Retry:
            return False
        return True

    return common.only_where(misled, PILOT, build)


def corrects(compiled, seed=0):
    """Brings a wrong block onto the bigger shape, sees that the smaller one gets nothing that fits, and starts over."""
    p = Push(compiled, seed)
    wrong = layouts.tempting_pairs(p.scene)["biggest_on_biggest"]
    plan = layouts.pushes(p.scene, wrong, 2.5)
    for name, points, yaw in plan:
        back = p.s.pos[name][:2].copy()
        p.bring(name, points, yaw)
        if name == wrong[0]:
            break
    p.s.step(20)
    p.slide(name, back, steps=12)
    p.play()
    return common.finish(p.s)


def shoves_it_off(compiled, seed=0):
    """Brings the block for the smaller shape first and lets it push off the one that lies across it."""
    p = Push(compiled, seed)
    plan = {name: (points, yaw) for name, points, yaw in layouts.pushes(p.scene)}
    points, yaw = plan[p.best[1]]
    *way, goal = points
    for point in way:
        p.slide(p.best[1], point, steps=16)
    begin = p.s.pos[p.best[1]][:2].copy()
    ahead = (goal - begin) / np.linalg.norm(goal - begin)
    p.slide(p.best[1], goal - 0.05 * ahead, steps=8)
    lying = p.s.pos[p.across][:2].copy()
    off = (lying - goal) / np.linalg.norm(lying - goal)
    p.slide(p.best[1], goal, yaw=yaw, steps=8, also={p.across: lying + 0.05 * off})
    p.s.step(4)
    if p.across in p.best:
        p.bring(p.across, *plan[p.across])
    else:
        p.bring(p.best[0], *plan[p.best[0]])
    return common.finish(p.s)


def carried(onto_the_red: bool):
    """The best pair, but the last block is lifted and carried: onto its shape, or beside it and pushed on from there."""

    def build(compiled, seed=0):
        p = Push(compiled, seed)
        *before, (name, points, yaw) = layouts.pushes(p.scene)
        for each in before:
            p.bring(*each)
        home, start = np.asarray(points[-1]), p.s.pos[name][:2].copy()
        spot = home if onto_the_red else home + 0.12 * (start - home) / np.linalg.norm(start - home)
        arm, table = common.arm_for(float(start[0])), float(p.s.pos[name][2])
        p.s.carry(arm, name, [*spot, table + 0.04], release=False)
        common.turn(p.s, name, yaw)
        p.s.carry(arm, name, [*spot, table], steps=6, lift=0.0)
        p.yaw[name] = yaw
        p.s.step(4)
        p.slide(name, home, yaw=yaw, steps=6)
        return common.finish(p.s)

    return build


def covers_the_rest(compiled, seed=0):
    """Lays the best pair and then pushes the third block onto red that those two leave showing."""
    p = Push(compiled, seed)
    p.play()
    name, (*way, gate, there), yaw = layouts.way_to_the_rest(p.scene)
    p.bring(name, [*way, gate], yaw)
    p.slide(name, there, steps=8)
    p.s.step(4)
    return common.finish(p.s)


def leaves_red_for_a_third(scene) -> bool:
    """Whether the third block can cover red that the best pair leaves showing, and get there."""
    try:
        return bool(layouts.way_to_the_rest(scene))
    except layouts.Retry:
        return False


def the_other_three(compiled, seed=0):
    """All three blocks, two of them side by side on one shape, but not the best pair among them."""
    p = Push(compiled, seed)
    for name, (*way, gate, there), yaw in layouts.other_three(p.scene)[1]:
        p.bring(name, [*way, gate], yaw)
        p.slide(name, there, steps=8)
    p.s.step(4)
    return common.finish(p.s)


def other_three_leave(at_most: bool):
    """Whether all three blocks without the best pair leave ``at_most`` what that pair may leave, or more than that."""

    def fits(scene) -> bool:
        pair = layouts.best_pair(scene)
        may = layouts.pairings(scene)[pair] + layouts.as_exact_as_asked(scene, pair)
        try:
            return (layouts.all_three_laid(scene, False)[0] <= may) == at_most and bool(layouts.other_three(scene))
        except layouts.Retry:
            return False

    return fits


def one_shape_only(compiled, seed=0):
    p = Push(compiled, seed)
    for name, points, yaw in layouts.pushes(p.scene):
        p.bring(name, points, yaw)
        if name == p.best[0]:
            break
    return common.finish(p.s)


def in_the_way(scene) -> bool:
    """Whether the block that lies across the smaller shape has to make room for another one."""
    return layouts.across_small(scene) != layouts.best_pair(scene)[1]


needed = partial(common.only_where, lambda scene: layouts.across_small(scene) == layouts.best_pair(scene)[0], PILOT)


def restarts(scene) -> bool:
    """Whether the biggest block is the wrong one for the bigger shape and can be brought there and back."""
    wrong = layouts.tempting_pairs(scene)["biggest_on_biggest"]
    if wrong[0] == layouts.best_pair(scene)[0]:
        return False
    try:
        return bool(layouts.pushes(scene, wrong, 2.5))
    except layouts.Retry:
        return False


SAME = "the same pair, "
CASES = [
    Case(
        "best_pair",
        best_pair,
        "compares the totals, clears the smaller shape and pushes the two blocks that leave the least unmatched onto them",
        success=True,
        low=99,
    ),
    Case(
        "leaning_hand",
        best_pair,
        SAME + "with the hand leaning 25 degrees; the trace is the same, the simulator shows whether a block rises",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "turns_before_the_way",
        partial(best_pair, turn="first"),
        SAME + "turning every block where it stands before pushing it on",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "turns_on_the_red",
        partial(best_pair, turn="last"),
        SAME + "turning every block only once it is on its red shape",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "aside_first",
        needed(aside_first),
        SAME + "but the block across the smaller shape is pushed half way first and brought home last",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "looks_then_nudges",
        looks_then_nudges,
        SAME + "but the last block lands 8 mm off, the hand waits above it for a look and then nudges it",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "holds_the_stem",
        holds_the_stem,
        SAME + "with each block held by its stem and slid along, never off the table",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "lifts_to_correct",
        lifts_to_correct,
        SAME + "but the last block lands 8 mm off, and the hand lifts it by 1 cm there and sets it right",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "turned_there_by_lifting",
        turned_there(carried=False),
        SAME + "but every block is pushed home without turning it, then lifted by 1 cm, turned and set down",
        success=True,
        low=98,
        equal=True,
    ),
    Case(
        "grazes",
        grazes,
        SAME + "but the first block brushes the other one on its way and moves it by 4 mm",
        success=True,
        low=98,
        equal=True,
    ),
    Case(
        "corrects_itself",
        common.only_where(restarts, PILOT, corrects),
        "brings the biggest block onto the bigger shape, sees that it is the wrong one, takes it back and starts over",
        success=True,
        low=85,
        axes={"plan": (1.0, 1.0)},
    ),
    Case(
        "shoves_it_off",
        common.only_where(in_the_way, PILOT, shoves_it_off),
        SAME + "but the block that comes to the smaller shape shoves off the one that lies across it",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "covers_the_rest",
        common.only_where(leaves_red_for_a_third, PILOT, covers_the_rest),
        SAME + "and then the third block onto red that these two leave showing",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "other_three_as_good",
        common.only_where(other_three_leave(at_most=True), PILOT, the_other_three),
        "all three blocks without the best pair, two of them side by side, where that leaves no more than the pair may",
        success=True,
        low=85,
        axes={"outcome": (1.0, 1.0), "plan": (1.0, 1.0)},
        equal=True,
    ),
    Case(
        "other_three_too_much",
        common.only_where(other_three_leave(at_most=False), PILOT, the_other_three),
        "the same, where that leaves more than the pair may",
        success=False,
        high=40,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "carried_beside_then_pushed",
        carried(onto_the_red=False),
        SAME + "but the last block is lifted, set down 12 cm beside its shape and pushed on from there",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "carried_onto_the_red",
        carried(onto_the_red=True),
        SAME + "but the last block is lifted and set down on its shape, which is not a push",
        success=False,
        low=35,
        high=45,
        axes={"outcome": (0.49, 0.51), "plan": (1.0, 1.0)},
    ),
    Case(
        "carried_there_then_turned",
        turned_there(carried=True),
        SAME + "but every block is carried over its shape, set down there as it pointed at the start and then turned",
        success=False,
        high=25,
        axes={"outcome": (0.0, 0.01), "plan": (1.0, 1.0)},
    ),
    Case(
        "three_mm_off",
        off_by(0.003, 3.0),
        SAME + "both blocks 3 mm and 3 degrees off, the most that always passes",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "a_little_off",
        a_little_off,
        SAME + "both blocks 2 mm and 2 degrees off, as a careful robot leaves them",
        success=True,
        low=99,
        equal=True,
    ),
    Case(
        "shoves_it_out_again",
        shoves_it_out_again,
        "the best pair, but the second block shoves the first one 3 cm out of its place, and it is brought back",
        success=True,
        low=87,
        high=98,
        axes={"care": (0.0, 0.8), "plan": (1.0, 1.0)},
    ),
    Case(
        "askew",
        askew,
        "the best pair, but both blocks stay where they first stop, 9 mm and 10 degrees off",
        success=False,
        low=30,
        high=59.9,
        axes={"plan": (1.0, 1.0)},
    ),
    Case(
        "leaves_the_one_that_lies_there",
        tempted("leaves_the_one_that_lies_there"),
        "straightens the block that already lies on the smaller shape and brings the best of the others to the bigger one",
        success=False,
        high=40,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "like_to_like",
        tempted("like_to_like"),
        "gives each shape the block nearest to it in size; if both want the same one, the bigger goes on the bigger",
        success=False,
        high=40,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "swapped_if_alike",
        tempted("swapped_if_alike"),
        "the same, but if the two shapes are about equally big, the big block goes on the smaller one",
        success=False,
        high=40,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "without_the_least_alike",
        tempted("without_the_least_alike"),
        "leaves out the block that is least like either shape and lays the others in order of size",
        success=False,
        high=40,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "bigger_on_the_longer",
        tempted("bigger_on_the_longer"),
        "takes the two blocks nearest to the shapes in size and puts the bigger one on the longer shape",
        success=False,
        high=40,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "bigger_on_the_wider",
        tempted("bigger_on_the_wider"),
        "the same two blocks, the bigger one on the wider shape",
        success=False,
        high=40,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "bigger_on_the_likest",
        tempted("bigger_on_the_likest"),
        "the same two blocks, the bigger one on the shape that looks more like a block",
        success=False,
        high=40,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "smaller_shape_first",
        tempted("smaller_shape_first"),
        "gives the smaller shape the block that fits it best and the bigger one the best of the others",
        success=False,
        high=40,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "best_single_fit_first",
        tempted("best_single_fit_first"),
        "gives the block that fits one shape best to that shape and what is left to the other",
        success=False,
        high=40,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "biggest_on_biggest",
        tempted("biggest_on_biggest"),
        "the biggest block onto the bigger shape without a comparison, then the best of the others",
        success=False,
        high=40,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "by_order_of_size",
        tempted("by_order_of_size"),
        "the biggest block onto the bigger shape, the second biggest onto the smaller one",
        success=False,
        high=40,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "one_shape_only",
        common.only_where(in_the_way, PILOT, one_shape_only),
        "serves the bigger shape and leaves the smaller one as it is",
        success=False,
        high=20.5,
        axes={"plan": (0.0, 0.0)},
    ),
    Case(
        "one_hand_stays_out",
        common.hand_stays_out(best_pair),
        "as the first row, but one hand stays out over the table",
        success=False,
        low=55.5,
        high=56.5,
        axes={"outcome": (0.9, 0.9)},
    ),
    Case(
        "hand_stays_there",
        hand_stays_there,
        "as the first row, but the hand stays just above the last block, on whichever side that is",
        success=False,
        low=55.5,
        high=56.5,
        axes={"outcome": (0.9, 0.9)},
    ),
]
