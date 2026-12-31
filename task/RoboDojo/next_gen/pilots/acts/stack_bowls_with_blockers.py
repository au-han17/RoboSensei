"""Robot motion for the bowls pilot: dolls are held by the head end, bowls by the rim.

The big bowl stays where it stands and the others come to it. One bowl always stands where the arm at the big bowl does not
reach it: it travels in the medium bowl, is put down between the arms, or goes from hand to hand.
"""

from __future__ import annotations

from dataclasses import replace
from functools import partial, wraps
from itertools import islice, product, zip_longest
import math
from types import MethodType

import numpy as np

from task.RoboDojo.next_gen.pilots import arm, layouts
from task.RoboDojo.next_gen.pilots.layouts import stack_bowls_with_blockers as bowls
from task.RoboDojo.next_gen.pilots.layouts.stack_bowls_with_blockers import (
    BIG,
    BIG_BETWEEN,
    MEDIUM,
    MEDIUM_BETWEEN,
    MIDDLE,
    SIDE_BY_SIDE,
    SMALL,
)
from task.RoboDojo.next_gen.pilots.moves import (
    SIDES,
    SLOW,
    SPARE,
    Grip,
    Hands,
    Paper,
    Unreachable,
    Worse,
    _quaternion,
    about_z,
    choose,
    reaches,
    rotation_of,
    yaw_of,
)
from task.RoboDojo.next_gen.pilots.strategies.stack_bowls_with_blockers import BY_SIZE, SEAT

# A fast hand swings what it carries, but the heavy bowl sags the longer it hangs.
PACE = {BIG: 0.8, MEDIUM: 0.5, SMALL: 0.5}
HANG = {BIG: 22, MEDIUM: 15, SMALL: 9}  # degrees a bowl turns in the hand, measured in the simulator
WALL = 28  # degrees by which the wall of the big bowl leans out near its rim; those of the others are almost upright
# Height to keep over things on the way. A bowl may hang that much lower than planned, because the arm lags behind and the
# heavy bowl leans further out in a turn.
SWAY = {BIG: 0.035, MEDIUM: 0.015, SMALL: 0.015}
TRAIL = 0.012  # and while a doll does: a stretched arm lags 2 cm behind on its way up
SETTLE = 0.16  # seconds for the hand to get to the top before it goes across
OVER = 0.20  # height at which things travel: a doll held near its top clears the bowls and the row
ACROSS_A_BOWL = 0.27  # and a bowl that has to go across another one
OFF = 0.003  # added to the height at which a bowl comes to rest on another one: it sits lower where it leans
LET_GO = 0.016  # in the nest the fingers open no wider: the outer one stands between two rims and pushes them apart
SQUEEZE = 0.6  # the fingers close on a doll to this share of its width: a light grip, 15 to 25 N instead of 40 to 60
STANDS = 0.4  # seconds before the hand leaves a doll: one that hopped as the fingers opened has come to stand by then
MAT = bowls.MAT_HEIGHT
FRONT = (0.34, -0.26)  # a bowl from beyond the end of the row goes by way of here: before the row, not over it
AROUND = tuple(range(0, 360, 15))
BETWEEN = (0.0, -0.17, 0.12)  # where one hand gives a bowl to the other
ACROSS = (45, 60, 30, 75)  # how far each hand turns towards the other one there
CORNER = (0.45, -0.26)  # the big bowl goes by way of here, round the end of the row
NESTED = 0.03  # middles closer than this: one bowl lies in the other


# Bowls in each other ------------------------------------------------------------------------------------------


class Nest(Paper):
    """The paper world, but what lies or stands in a held bowl goes along with it."""

    TOGETHER = 10**9  # looked at here, once the riders are in their places

    def reset_scene(self) -> None:
        super().reset_scene()
        self.riding: dict[str, tuple[str, np.ndarray, np.ndarray]] = {}
        self.landed: tuple[str, ...] = ()

    def grasped(self, side, name, hangs: bool = True) -> None:
        super().grasped(side, name, hangs)
        if name in BY_SIZE:
            position, quaternion = self.at[name]
            back = rotation_of(quaternion).T
            for other in [n for n in (*BY_SIZE, *bowls.DOLLS) if n in self.at and n != name]:
                at, facing = self.at[other]
                if np.hypot(*(at - position)[:2]) < NESTED and at[2] > position[2] + 0.004:
                    self.riding[other] = name, back @ (at - position), back @ rotation_of(facing)

    def _ride(self) -> None:
        for other, (name, offset, facing) in self.riding.items():
            position, quaternion = self.at[name]
            whole = rotation_of(quaternion)
            self.at[other] = position + whole @ offset, _quaternion(whole @ facing)

    def command(self, action) -> None:
        super().command(action)
        if self.riding:
            self._ride()
            self.unseen[-1].at.update({other: self.at[other] for other in self.riding})
        if len(self.unseen) >= 64:
            self.look()

    def released(self, side, name) -> None:
        super().released(side, name)
        self._ride()
        self.landed = tuple(other for other, ride in self.riding.items() if ride[0] == name)
        self.riding = {other: ride for other, ride in self.riding.items() if ride[0] != name}

    def settle(self, name: str, falls: float) -> None:
        for one in (name, *self.landed):
            super().settle(one, falls)
        self.landed = ()


def rehearse(self: Hands, scene, action, wary=None, limit: float = math.inf) -> float:
    """As ``Hands.rehearse``, in the paper world with nests."""
    paper = Nest(scene)
    paper.wary, paper.limit = wary or {}, limit
    paper.at = {name: self.pose(name) for name in scene}
    twin = Hands(paper)
    twin.rehearse = MethodType(rehearse, twin)
    twin.joints = {side: joints.copy() for side, joints in self.joints.items()}
    twin.opening = dict(self.opening)
    twin.careful(self.pace, self.sway)
    twin.high_first = self.high_first
    paper.last = {side: (twin.joints[side], twin.opening[side]) for side in SIDES}
    for side, (name, grip) in self.holding.items():
        twin.holding[side] = (name, grip)
        paper.closing(side, name, grip.width - SPARE)
        paper.grasped(side, name, hangs=False)  # it does already
    try:
        action(twin)
        return max((depth for depth, _ in paper.hits.values()), default=0.0)
    except (Unreachable, Worse):
        return math.inf


def with_nests(script):
    """Before the script begins: rehearsals and the paper world, if that is where it plays, know that bowls in each other
    go together."""

    @wraps(script)
    def played(hands: Hands, scene, **how) -> None:
        if type(hands.world) is Paper:
            hands.world = Nest(scene)
        hands.rehearse = MethodType(rehearse, hands)
        script(hands, scene, **how)

    return played


# Grasps -------------------------------------------------------------------------------------------------------


def round_grips(item, share: float = 0.68):
    """Around a doll at ``share`` of its height, steepest first, then flatter for a stretched arm. It is round, so every
    heading will do."""
    for pitch in (90, 80, 70, 60, 50, 45, 40):
        for angle in AROUND:
            rotation = arm.down(angle) if pitch == 90 else arm.hand(pitch, angle)
            yield Grip(np.array([0.0, 0.0, share * item.size[2]]), about_z(-item.yaw) @ rotation, item.size[0] + 0.02)


def rim_grip(item, pitch: float, at: float, closing: float) -> Grip:
    """One finger inside the bowl and one outside, 1.2 cm below the rim, at a place on it seen from the middle."""
    radius = item.size[0] / 2 - 0.004
    spot = radius * np.array([math.cos(math.radians(at)), math.sin(math.radians(at))])
    rotation = arm.down(closing) if pitch == 90 else arm.hand(pitch, closing)
    offset = about_z(-item.yaw) @ np.array([*spot, item.size[2] - 0.012 - 0.0126 + 0.02])
    return Grip(offset, about_z(-item.yaw) @ rotation, 0.035)


def rim_grips(item):
    if item.name == BIG:
        yield from wall_grips(item)
        return
    for pitch, at, back in product((90, 80, 70, 60, 50), AROUND, (0, 180)):
        yield rim_grip(item, pitch, at, at + back)


def wall_grips(item):
    """In line with the wall of the big bowl, which leans out by 28 degrees; the ends of the fingers 2 cm below the rim. An
    upright hand turns this bowl by 30 degrees as it closes, and then it is so heavy that it swings on and slides out."""
    lean, about = math.radians(WALL), about_z(-item.yaw)
    for twist, at, back in product((0, 20, -20, 40, -40, 60, -60), AROUND, (1, -1)):
        out = np.array([math.cos(math.radians(at)), math.sin(math.radians(at)), 0.0])
        along = np.array([-out[1], out[0], 0.0])
        down = -math.sin(lean) * out - np.array([0.0, 0.0, math.cos(lean)])
        across = math.cos(lean) * out - np.array([0.0, 0.0, math.sin(lean)])
        pointing = math.cos(math.radians(twist)) * down + math.sin(math.radians(twist)) * along
        rotation = np.column_stack([pointing, back * across, np.cross(pointing, back * across)])
        ends = (item.size[0] / 2 - 0.011) * out + np.array([0.0, 0.0, item.size[2] - 0.02])
        yield Grip(about @ (ends - (arm.TIP - arm.GRASP) * pointing), about @ rotation, 0.035)


def flat_rims(item, pitches=(65, 60, 55, 50, 45, 40, 35, 30)):
    """For a stretched arm: flatter than ``rim_grips``, and with the fingers closing up to 40 degrees off the way through
    the wall."""
    for pitch, off, at in product(pitches, (0, 180, 20, -20, 160, 200, 40, -40, 140, 220), AROUND):
        yield rim_grip(item, pitch, at, at + off)


# Picking up and setting down ----------------------------------------------------------------------------------


def arrives(hands: Hands, side: str, grip: Grip, goal, yaw: float) -> float:
    """How high above ``goal`` the arm can hold the hand before it comes down there, up to ``OVER``."""
    point, facing = goal + about_z(yaw) @ grip.offset, about_z(yaw) @ grip.rotation
    for height in np.arange(OVER, point[2], -0.01):
        if arm.inverse(side, [*point[:2], height], facing, hands.joints[side]) is not None:
            return float(height)
    return float(point[2])


def bring(
    hands: Hands, scene, name: str, goal, options, *, drop: float, fine: float = 0.0, high: int = 0, sides=()
) -> None:
    """One pick and one place with whichever arm reaches both; the heading of round things does not matter.

    ``high``: of this many ways, those that come in highest are tried first.
    """
    position, quaternion = hands.pose(name)
    yaw = yaw_of(quaternion)
    sides = sides or (("left", "right") if position[0] + goal[0] < 0 else ("right", "left"))
    options = list(options)

    def ways():
        for turn in (0, 30, -30, 60, -60, 90, -90, 120, -120, 180):
            for grip in options:
                for side in sides:
                    if choose((side,), ((position, yaw), (goal, yaw + turn)), (grip,)):
                        yield {"side": side, "grip": grip, "yaw": yaw + turn}

    found = ways()
    if high:
        found = sorted(islice(found, high), key=lambda way: -round(arrives(hands, goal=goal, **way), 2))
    by = [()]
    if name.startswith("bowl") and abs(position[0]) > FRONT[0]:
        front = (math.copysign(FRONT[0], position[0]), FRONT[1], OVER)
        between = [other for other in BY_SIZE if other != name and _between(hands.pose(other)[0], position, goal)]
        top = [(*hands.pose(other)[0][:2], ACROSS_A_BOWL) for other in between]
        by = [(front, *top), (front,), ()] if top else [(front,), ()]
    attempts = (partial(pick_and_place, name=name, goal=goal, drop=drop, by=b, **way) for way in found for b in by)
    if not hands.first_clean(scene, attempts, fine, tries=96 if name.startswith("bowl") else 24):
        raise Unreachable(f"{name} cannot be taken to {np.round(goal, 2).tolist()} in one go")


def _between(place, start, goal) -> bool:
    """Whether a bowl stands on the way along the table: neither at its start nor where it ends."""
    return min(start[0], goal[0]) + 0.05 < place[0] < max(start[0], goal[0]) - 0.05


def pick_and_place(hands: Hands, name, side, grip, goal, yaw, drop, by=()) -> None:
    hands.high_first = True  # out of a bowl and over the row: up before across, for that a stretched arm draws back
    hands.make_way(side, hands.pose(name)[0], goal)
    here = hands.pose(name)[0]
    into = tuple(
        other
        for other in BY_SIZE
        if other != name
        and min(np.hypot(*(hands.pose(other)[0] - place)[:2]) for place in (np.asarray(goal), here)) < NESTED
    )
    hands.careful(
        *((PACE[name], SWAY[name], HANG[name], into) if name in HANG else (1.0, TRAIL))
    )  # a fast hand swings it
    doll = name in bowls.DOLLS
    hands.take(side, name, grip, over=OVER, squeeze=SQUEEZE * (grip.width - SPARE) if doll else 0.0)
    hands.up(side, OVER)
    hands.wait(SETTLE)
    for x, y, height in by:
        point, facing = hands.hand_for(side, (x, y, 0.0), yaw)
        hands.swing(side, (*point[:2], height), facing, over=height)
    if doll:
        hands.bring(side, goal, yaw, over=OVER, above=drop)
        let_go_of_a_doll(hands, side, grip, drop)
    else:
        hands.put(side, goal, yaw, over=OVER, drop=drop, width=LET_GO if goal[2] > 0.006 else None)
    hands.up(side, OVER)


# Dolls --------------------------------------------------------------------------------------------------------


def doll_to(hands: Hands, scene, name: str, mat: int) -> None:
    set_doll(hands, scene, name, (*scene[f"mat{mat}"].pos[:2], MAT))


def set_doll(hands: Hands, scene, name: str, goal) -> None:
    bring(hands, scene, name, np.array(goal, dtype=float), round_grips(scene[name]), drop=0.002)


def lies(hands: Hands, name: str) -> bool:
    return rotation_of(hands.pose(name)[1])[2, 2] < 0.9


def lying_grips(item, turned):
    """Across a doll that lies: from above and a little from its head end, so that the hand points outward and slightly
    down once the doll stands."""
    up = turned.T @ np.array([0.0, 0.0, 1.0])
    heading = math.degrees(math.atan2(up[0], -up[1]))
    for pitch, share, off in product((30, 20, 40, 10, 50, 5, 0), (0.6, 0.5, 0.7, 0.4), (0, 15, -15, 30, -30, 45, -45)):
        offset = np.array([0.0, 0.0, share * item.size[2]])
        yield Grip(offset, arm.hand(pitch, heading + off), item.size[0] + SPARE)


def stand_up(hands: Hands, scene, name: str, goal, nearer: bool = True) -> None:
    """A doll that has fallen over is stood on its mat with one grasp, or is laid down nearer to the robot first."""
    position, quaternion = hands.pose(name)
    turned, goal = rotation_of(quaternion), np.array(goal, dtype=float)
    sides = ("left", "right") if position[0] + goal[0] < 0 else ("right", "left")

    def ways():
        for grip, side in product(lying_grips(scene[name], turned), sides):
            point, facing = position + turned @ grip.offset, turned @ grip.rotation
            if any(arm.inverse(side, point - far * facing[:, 0], facing) is None for far in (0.0, 0.06)):
                continue
            for yaw in AROUND:
                spot, hand = goal + about_z(yaw) @ grip.offset, about_z(yaw) @ grip.rotation
                if hand[1, 0] > -0.5 and all(
                    arm.inverse(side, spot + (0, 0, up), hand) is not None for up in (0.002, 0.05)
                ):
                    yield partial(turn_upright, name=name, side=side, grip=grip, goal=goal, yaw=yaw)

    if hands.first_clean(scene, ways(), 0.001, tries=160):
        return
    if not nearer:
        raise Unreachable(f"{name} cannot be stood up")
    lay_nearer(hands, scene, name)
    stand_up(hands, scene, name, goal, nearer=False)


def lay_nearer(hands: Hands, scene, name: str) -> None:
    """Only a hand that points straight down stands a doll up in one go, and behind the row no arm can hold it like that. A
    doll that lies there is laid down in front of the row, its head pointing the same way."""
    position, quaternion = hands.pose(name)
    turned, item = rotation_of(quaternion), scene[name]
    head = turned[:, 2]
    along = head * (1, 1, 0) / np.hypot(*head[:2])
    across, middle = np.cross([0.0, 0.0, 1.0], along), position + 0.5 * item.size[2] * head
    others = [replace(other, pos=tuple(hands.pose(n)[0])) for n, other in scene.items() if n != name]

    def spots():
        places = product((0.0, 0.08, -0.08, 0.16, -0.16, 0.24, -0.24), (-0.14, -0.18, -0.22, -0.28))
        for x, y in sorted(places, key=lambda place: math.dist(place, middle[:2])):
            lying = replace(item, pos=(x, y, 0.0), size=(item.size[2],) * 2 + (0.0,))
            if min(layouts.clear(lying, other) for other in others) >= 0.02:
                yield np.array([x, y, 0.0]) - middle * (1, 1, 0)

    def ways():
        for shift, pitch, back, flip in product(islice(spots(), 5), (60, 50, 70, 40), (1, -1), (1, -1)):
            down = math.radians(pitch)
            pointing = back * math.cos(down) * along - (0.0, 0.0, math.sin(down))
            facing = np.column_stack([pointing, flip * across, np.cross(pointing, flip * across)])
            for share, side in product((0.5, 0.4, 0.6), ("left", "right") if middle[0] < 0 else ("right", "left")):
                point = position + share * item.size[2] * head
                if all(
                    arm.inverse(side, p, facing) is not None for p in (point, point - 0.06 * pointing, point + shift)
                ):
                    offset = turned.T @ (point - position)
                    grip = Grip(offset, turned.T @ facing, item.size[0] + SPARE)
                    yield partial(lay, side=side, grip=grip, there=point + shift, facing=facing)

    def lay(hands: Hands, side: str, grip: Grip, there, facing) -> None:
        hands.high_first = True
        hands.make_way(side, position, there)
        hands.careful(1.0, TRAIL)
        hands.take(side, name, grip, over=OVER, squeeze=SQUEEZE * (grip.width - SPARE))
        hands.up(side, OVER)
        hands.wait(SETTLE)
        hands.swing(side, there + (0.0, 0.0, 0.05), facing, over=OVER)
        hands.line(side, there + (0.0, 0.0, 0.002), facing, SLOW)
        let_go_of_a_doll(hands, side, grip, 0.002)
        hands.up(side, OVER)

    if not hands.first_clean(scene, ways(), 0.001, tries=96):
        raise Unreachable(f"{name} cannot be laid down nearer")


def turn_upright(hands: Hands, name: str, side: str, grip: Grip, goal, yaw: float) -> None:
    hands.high_first = True
    hands.make_way(side, hands.pose(name)[0], goal)
    hands.careful(1.0, TRAIL)
    hands.take(side, name, grip, over=OVER, squeeze=SQUEEZE * (grip.width - SPARE))
    hands.up(side, OVER)
    hands.wait(SETTLE)
    hands.bring(side, goal, yaw, over=OVER, above=0.002)
    let_go_of_a_doll(hands, side, grip, 0.002)
    hands.up(side, OVER)


def let_go_of_a_doll(hands: Hands, side: str, grip: Grip, falls: float) -> None:
    hands.grip(side, grip.width)
    hands.wait(STANDS)
    hands.release(side, falls=falls)


def sort_dolls(hands: Hands, scene, first=()) -> None:
    """Each doll to its mat, in an order in which that is free: those outside the bowls first, or those in ``first``."""
    own = bowls.own_mats(scene)
    for name in bowls.to_move(scene, first):
        doll_to(hands, scene, name, own[name])


def loose(scene) -> list[str]:
    """The dolls that do not stand on a mat at the start."""
    return [name for name in bowls.DOLLS if not scene[name].on.startswith("mat")]


def kept_free(scene) -> list[tuple[float, float, float]]:
    """Where a bowl will be put down: x, y and half its width."""
    if bowls.kind_of(scene) == BIG_BETWEEN:
        return []
    return [(*MIDDLE, scene[BIG].size[0] / 2)]


def set_down(hands: Hands, scene, name: str) -> None:
    """On the table, wherever there is room near the robot and the hand gets there without touching anything."""
    others = [replace(item, pos=tuple(hands.pose(n)[0])) for n, item in scene.items() if n != name]
    free = [replace(scene[BIG], pos=(x, y, 0.0), size=(2 * wide,) * 2 + (0.0,)) for x, y, wide in kept_free(scene)]
    position, quaternion = hands.pose(name)
    yaw = yaw_of(quaternion)

    def spots():
        for x, y in product(
            (0.24, -0.24, 0.30, -0.30, 0.18, -0.18, 0.36, -0.36, 0.12, -0.12), (-0.20, -0.16, -0.28, -0.34)
        ):
            spot = replace(scene[name], pos=(x, y, 0.0))
            if x * position[0] >= 0 and min(layouts.clear(spot, other) for other in (*others, *free)) >= 0.03:
                yield np.array(spot.pos)

    def ways(goal):
        for grip in round_grips(scene[name]):
            for side in ("left", "right") if position[0] < 0 else ("right", "left"):
                if choose((side,), ((position, yaw), (goal, yaw)), (grip,)):
                    yield partial(there, side=side, grip=grip, goal=goal)

    def there(hands: Hands, side: str, grip: Grip, goal) -> None:
        pick_and_place(hands, name, side, grip, goal, yaw, drop=0.002)
        hands.home(side)  # not through the doll that it has just put down

    found = [list(islice(ways(goal), 24)) for goal in islice(spots(), 12)]
    attempts = (way for some in zip_longest(*found) for way in some if way)  # by turns, one of each spot
    if not hands.first_clean(scene, attempts, tries=96):
        raise Unreachable(f"no free spot for {name}")


def fill_free_mats(hands: Hands, scene) -> dict[str, int]:
    """The dolls that do not stand on a mat go to the free ones, the taller one towards the tall end."""
    own, taken = bowls.own_mats(scene), {scene[name].on for name in bowls.DOLLS}
    free = [index for index in range(5) if f"mat{index}" not in taken]
    filled = dict(zip(sorted(loose(scene), key=lambda name: own[name]), free, strict=True))
    for name, mat in filled.items():
        doll_to(hands, scene, name, mat)
    return filled


# Bowls --------------------------------------------------------------------------------------------------------


def onto(hands: Hands, scene, name: str, below: str) -> None:
    """A nested bowl touches the one below, and so does the finger on the outside of its rim."""
    goal = hands.pose(below)[0] + (0.0, 0.0, SEAT[below, name] + OFF)
    bring(hands, scene, name, goal, rim_grips(scene[name]), drop=0.004, fine=0.008, high=150)


def down_between(hands: Hands, scene, name: str, spot=MIDDLE) -> None:
    """On the table, where both arms reach."""
    bring(hands, scene, name, np.array([*spot, 0.0]), rim_grips(scene[name]), drop=0.003)


def beside_the_middle_one(scene, name: str, room: float = 0.035) -> tuple[float, float]:
    """Where a bowl can be put down for both arms next to the one that stands between them, on the side with more room."""
    middle = scene[BIG if bowls.kind_of(scene) == BIG_BETWEEN else MEDIUM]
    apart = (max(middle.size[:2]) + max(scene[name].size[:2])) / 2 + room
    return middle.pos[0] - math.copysign(apart, middle.pos[0]), min(middle.pos[1], -0.26)


def in_front(hands: Hands, scene, name: str, below: str, tries: int = 48) -> None:
    """A bowl from between the arms into or onto one beside the row. It passes in front of the doll at the end of the row,
    so far out that it does not touch it. The hand may touch a bowl that lies in the one it holds."""
    goal = hands.pose(below)[0] + (0.0, 0.0, SEAT[below, name] + OFF)
    position, quaternion = hands.pose(name)
    yaw, out = yaw_of(quaternion), math.copysign(1.0, goal[0])
    sides = ("left",) if goal[0] < 0 else ("right",)

    def ways():
        for grip, on in product(rim_grips(scene[name]), (0, 30, -30, 60, -60, 90, -90, 120, -120, 180)):
            if choose(sides, ((position, yaw), (goal, yaw + on)), (grip,)):
                for by in ((), ((0.34 * out, -0.24, OVER),), ((0.40 * out, -0.20, OVER),)):
                    yield partial(
                        pick_and_place, name=name, side=sides[0], grip=grip, goal=goal, yaw=yaw + on, drop=0.004, by=by
                    )

    if not hands.first_clean(scene, ways(), 0.0025, tries=tries):
        raise Unreachable(f"{name} does not get to {below}")


def out_of_the_notch(hands: Hands, scene, name: str, goal, drop: float = 0.004, tries: int = 160) -> None:
    """The small bowl at the end of the reach: among flat grasps, the first that touches nothing."""
    position, quaternion = hands.pose(name)
    yaw, side = yaw_of(quaternion), "left" if position[0] < 0 else "right"

    def ways():
        for grip, on in product(flat_rims(scene[name]), (0, 30, -30, 60, -60, 90, -90, 120, -120, 180, 150, -150)):
            if choose((side,), ((position, yaw), (goal, yaw + on)), (grip,), above=0.05, high=0.05):
                yield partial(pick_and_place, name=name, side=side, grip=grip, goal=goal, yaw=yaw + on, drop=drop)

    if not hands.first_clean(scene, ways(), 0.003, tries=tries):
        raise Unreachable(f"{name} does not come out of the notch")


def into_the_nest(hands: Hands, scene, name: str, below: str) -> None:
    """The small bowl from the notch onto another one."""
    out_of_the_notch(hands, scene, name, hands.pose(below)[0] + (0.0, 0.0, SEAT[below, name] + OFF))


def stack(hands: Hands, scene, home: bool = True) -> None:
    """The big bowl stays. A bowl of the other arm comes by way of the medium one, or is put down between the arms."""
    kind = bowls.kind_of(scene)
    if kind == MEDIUM_BETWEEN:
        onto(hands, scene, SMALL, MEDIUM)
        in_front(hands, scene, MEDIUM, BIG)
    elif kind == BIG_BETWEEN:
        onto(hands, scene, MEDIUM, BIG)
        onto(hands, scene, SMALL, MEDIUM)
    else:
        down_between(hands, scene, MEDIUM)
        in_front(hands, scene, MEDIUM, BIG)
        into_the_nest(hands, scene, SMALL, MEDIUM)
    if home:
        hands.all_home()


def give(hands: Hands, name: str, far: str, near: str, first: Grip, turn: float, second: Grip, where=BETWEEN) -> None:
    """The ``far`` hand holds a bowl between the arms by the one side of its rim, the ``near`` one takes the other."""
    hands.high_first = True
    hands.make_way(far, hands.pose(name)[0])
    hands.careful(PACE[name], SWAY[name], HANG[name])
    hands.take(far, name, first, over=OVER)
    hands.up(far, OVER)
    hands.wait(SETTLE)
    hands.bring(far, where, turn, over=OVER)
    hands.take(near, name, second, over=OVER)
    hands.release(far, 0.05)
    hands.home(far)


def pass_over(hands: Hands, scene, name: str, below: str) -> None:
    """From hand to hand in the air, and then onto a bowl that only the second arm reaches."""
    near = bowls.arm_at(scene[BIG])
    far, inward = ("left", -1) if near == "right" else ("right", 1)  # to which side the far hand turns
    position, quaternion = hands.pose(name)
    yaw, goal = yaw_of(quaternion), hands.pose(below)[0] + (0.0, 0.0, SEAT[below, name] + OFF)
    out = math.copysign(1.0, goal[0])

    def ways():
        for pitch, ahead, back in product((50, 40, 60, 70), ACROSS, (0, 180)):  # flat hands keep the arms apart
            mine, yours = inward * ahead, -inward * ahead
            for turn in range(0, 360, 30):  # of the bowl on its way to the middle; there the hands face each other
                first = rim_grip(scene[name], pitch, mine + back - turn, mine - turn)
                if choose((far,), ((position, yaw), (BETWEEN, yaw + turn)), (first,)) is None:
                    continue
                for over in (180, 150, 210):
                    second = rim_grip(scene[name], pitch, mine + back + over - turn, yours - turn)
                    second = turned_to_the_rim(scene[name], second, mine + back + over - turn, yours - turn, pitch)
                    if reaches(near, second, BETWEEN, yaw + turn) is None:
                        continue
                    for on in range(0, 360, 45):
                        if reaches(near, second, goal, yaw + on) is not None:
                            for by in ((), ((0.34 * out, -0.24, OVER),), ((0.40 * out, -0.20, OVER),)):
                                yield partial(
                                    hand_over, first=first, turn=yaw + turn, second=second, on=yaw + on, by=by
                                )
                            break

    def hand_over(hands: Hands, first, turn, second, on, by) -> None:
        give(hands, name, far, near, first, turn, second)
        hands.up(near, OVER)
        hands.wait(SETTLE)
        for x, y, height in by:
            point, facing = hands.hand_for(near, (x, y, 0.0), on)
            hands.swing(near, (*point[:2], height), facing, over=height)
        hands.put(near, goal, on, over=OVER, drop=0.004, width=LET_GO)
        hands.up(near, OVER)

    if not hands.first_clean(scene, ways(), 0.0025, tries=120):
        raise Unreachable(f"{name} cannot be passed from the {far} hand to the {near} one")


def turned_to_the_rim(item, grip: Grip, at: float, closing: float, pitch: float) -> Grip:
    """The hand closes across the rim where it takes it, whichever way it comes from."""
    return min(
        (rim_grip(item, pitch, at, at + back) for back in (0, 180)),
        key=lambda g: abs(
            (at + (0 if g.rotation[:, 1] @ grip.rotation[:, 1] > 0 else 180) - closing + 180) % 360 - 180
        ),
    )


# Executions ---------------------------------------------------------------------------------------------------


def empties_sorts_stacks(hands: Hands, scene, first=()) -> None:
    sort_dolls(hands, scene, first)
    stack(hands, scene)


def one_at_a_time(hands: Hands, scene) -> None:
    """The small bowl is put down beside the medium one, and the near arm brings each bowl alone."""
    sort_dolls(hands, scene)
    down_between(hands, scene, SMALL, beside_the_middle_one(scene, SMALL))
    in_front(hands, scene, MEDIUM, BIG)
    in_front(hands, scene, SMALL, MEDIUM)
    hands.all_home()


def in_the_air(hands: Hands, scene) -> None:
    """The bowl of the other arm goes from hand to hand."""
    sort_dolls(hands, scene)
    if bowls.kind_of(scene) == MEDIUM_BETWEEN:
        in_front(hands, scene, MEDIUM, BIG)
        pass_over(hands, scene, SMALL, MEDIUM)
    else:
        pass_over(hands, scene, MEDIUM, BIG)
        into_the_nest(hands, scene, SMALL, MEDIUM)
    hands.all_home()


def small_into_the_big_one_first(hands: Hands, scene) -> None:
    sort_dolls(hands, scene)
    if bowls.kind_of(scene) == SIDE_BY_SIDE:
        into_the_nest(hands, scene, SMALL, BIG)
        down_between(hands, scene, MEDIUM)
        in_front(hands, scene, MEDIUM, SMALL)
    else:
        onto(hands, scene, SMALL, BIG)
        onto(hands, scene, MEDIUM, SMALL)
    hands.all_home()


def both_nested_between(hands: Hands, scene) -> None:
    """The small bowl goes into the medium one where that is put down, and both go to the big one together."""
    sort_dolls(hands, scene)
    down_between(hands, scene, MEDIUM)
    into_the_nest(hands, scene, SMALL, MEDIUM)
    in_front(hands, scene, MEDIUM, BIG)
    hands.all_home()


# How far from the middle of the big bowl a closed hand touches it with its side, by how many degrees the hand points down.
# The fingertips are 4.5 cm up; the flatter the hand, the wider it is where the rim is.
TOUCHES = {70: 0.129, 80: 0.12, 60: 0.143, 50: 0.154}


def push_bowl(hands: Hands, scene, far: float) -> None:
    """A closed hand shoves the big bowl along the table, where there is room behind it."""
    bowl = hands.pose(BIG)[0]
    others = [replace(item, pos=tuple(hands.pose(n)[0])) for n, item in scene.items() if n != BIG]

    def room(way: float) -> float:
        end = bowl[:2] + far * np.array([math.cos(math.radians(way)), math.sin(math.radians(way))])
        there = replace(scene[BIG], pos=(*end, 0.0))
        return min((layouts.clear(there, other) for other in others), default=1.0)

    def ways():
        sides = (bowls.only_arm(scene[BIG]),) if bowls.only_arm(scene[BIG]) else ("right", "left")
        for way in sorted(range(0, 360, 15), key=lambda w: -round(room(w), 2)):
            if room(way) < 0.03:
                continue
            step = np.array([math.cos(math.radians(way)), math.sin(math.radians(way)), 0.0])
            for side, pitch in product(sides, TOUCHES):
                rotation = arm.hand(pitch, way + 90)
                start = bowl - (TOUCHES[pitch] + 0.02) * step + (0.0, 0.0, 0.045)
                end = start + (0.02 + far) * step
                if all(arm.inverse(side, p, rotation) is not None for p in (start, end, start + (0, 0, 0.1))):
                    yield partial(shove, side=side, start=start, end=end, rotation=rotation)

    def shove(hands: Hands, side, start, end, rotation) -> None:
        hands.make_way(side, start)
        hands.grip(side, 0.0)
        hands.swing(side, start, rotation, over=OVER)
        hands.world.pushing(side, BIG)
        hands.line(side, end, rotation, SLOW)
        hands.world.pushed(side, {BIG: ((*(bowl + far * (end - start) / np.linalg.norm(end - start))[:2], 0.0), 0.0)})
        hands.line(side, start, rotation)
        hands.up(side, OVER)
        hands.grip(side, arm.OPENING)

    if not hands.first_clean(scene, ways(), 0.002, tries=60):
        raise Unreachable("no hand shoves the big bowl")


def shoves_it(hands: Hands, scene, far: float = 0.03) -> None:
    """The dolls first, then the hand shoves the big bowl along on its way to it."""
    sort_dolls(hands, scene)
    push_bowl(hands, scene, far)
    stack(hands, scene)


def lifts_the_big_bowl(hands: Hands, scene) -> None:
    """The dolls first; then a hand picks the empty big bowl up and sets it down again where it stood."""
    sort_dolls(hands, scene)
    position, quaternion = hands.pose(BIG)
    yaw, only = yaw_of(quaternion), bowls.only_arm(scene[BIG])

    def up_and_down(hands: Hands, side: str, grip: Grip) -> None:
        hands.high_first = True
        hands.make_way(side, position)
        hands.careful(PACE[BIG], SWAY[BIG], HANG[BIG])
        hands.take(side, BIG, grip, over=OVER)
        hands.up(side, hands.tip(side)[0][2] + 0.08)
        hands.put(side, position, yaw, over=hands.tip(side)[0][2], drop=0.003)
        hands.up(side, OVER)

    ways = (
        partial(up_and_down, side=side, grip=grip)
        for grip, side in product(rim_grips(scene[BIG]), (only,) if only else SIDES)
        if choose((side,), ((position, yaw),), (grip,))
    )
    if not hands.first_clean(scene, ways, 0.002, tries=96):
        raise Unreachable("no hand lifts the big bowl")
    stack(hands, scene)


def dolls_on_the_table_first(hands: Hands, scene) -> None:
    for name in loose(scene):
        set_down(hands, scene, name)
    stack(hands, scene, home=False)
    own = bowls.own_mats(scene)
    for name in bowls.to_move(scene):
        doll_to(hands, scene, name, own[name])
    hands.all_home()


def sort_from(hands: Hands, scene, goal: dict[str, int]) -> None:
    """From how the dolls stand now to ``goal``, in an order in which mats get free; if there is none, one waits aside."""
    spots = {mat: np.array(scene[f"mat{mat}"].pos[:2]) for mat in range(5)}
    wrong = [name for name in goal if np.linalg.norm(hands.pose(name)[0][:2] - spots[goal[name]]) > 0.02]
    while wrong:
        free = [
            name
            for name in wrong
            if all(
                np.linalg.norm(hands.pose(other)[0][:2] - spots[goal[name]]) > 0.04 for other in goal if other != name
            )
        ]
        name = free[0] if free else wrong[0]
        if not free:
            set_down(hands, scene, name)
            continue
        try:
            doll_to(hands, scene, name, goal[name])
        except Unreachable:  # from one end of the row to the other: no arm carries it all the way
            set_down(hands, scene, name)
            doll_to(hands, scene, name, goal[name])
        wrong.remove(name)


def fills_mats_then_sorts(hands: Hands, scene) -> None:
    """Fills the free mats, sees that the row is not in order, and sorts it."""
    fill_free_mats(hands, scene)
    sort_from(hands, scene, bowls.own_mats(scene))
    stack(hands, scene)


def turns_the_row_round(hands: Hands, scene) -> None:
    sort_from(hands, scene, {name: 4 - mat for name, mat in bowls.own_mats(scene).items()})
    stack(hands, scene)


def fills_free_mats(hands: Hands, scene) -> None:
    fill_free_mats(hands, scene)
    stack(hands, scene)


def doll_only_put_aside(hands: Hands, scene) -> None:
    """The doll beside the small bowl is put on the table, out of the way, and stays there."""
    set_down(hands, scene, "doll_row2")
    own = bowls.own_mats(scene)
    for name in (n for n in bowls.to_move(scene) if n != "doll_row2"):
        doll_to(hands, scene, name, own[name])
    stack(hands, scene)


def moves_the_big_bowl(hands: Hands, scene, back: bool = False) -> None:
    """The big bowl comes to where both arms reach, and the others go into it there."""
    sort_dolls(hands, scene)
    home = hands.pose(BIG)[0].copy()
    if bowls.kind_of(scene) == MEDIUM_BETWEEN:
        slide(hands, scene, next_to(hands, scene, MEDIUM))
        onto(hands, scene, MEDIUM, BIG)
        onto(hands, scene, SMALL, MEDIUM)
    else:
        slide(hands, scene, MIDDLE)
        onto(hands, scene, MEDIUM, BIG)
        into_the_nest(hands, scene, SMALL, MEDIUM)
    if back:
        slide(hands, scene, home)
    hands.all_home()


def big_bowl_goes_away_and_comes_back(hands: Hands, scene) -> None:
    """The dolls first; then the big bowl goes to where both arms reach and back to where it stood."""
    sort_dolls(hands, scene)
    home = hands.pose(BIG)[0].copy()
    spot = MIDDLE if bowls.kind_of(scene) == SIDE_BY_SIDE else (0.6 * home[0], -0.28)
    slide(hands, scene, spot)
    slide(hands, scene, home)
    stack(hands, scene)


def slide(hands: Hands, scene, goal) -> None:
    """The big bowl, with what lies in it, along the table. The fingers press on its wall with 13 N, too little for its
    weight: lifted, it sagged by 15 degrees in the first seconds, by 50 after ten, and slid out. Where the straight way
    leads over the row, it goes round the end of it."""
    start, goal = hands.pose(BIG)[0], np.array([*goal[:2], 0.0])
    outer = max(start, goal, key=lambda place: abs(place[0]))
    side, out = ("left", -1.0) if outer[0] < 0 else ("right", 1.0)
    corner = np.array([CORNER[0] * out, CORNER[1], 0.0])
    for stop in (goal,) if free_way(hands, scene, start, goal) else (corner, goal):
        if not hands.first_clean(scene, strokes(hands, scene, side, stop), 0.0025, tries=96):
            raise Unreachable(f"the big bowl does not get to {np.round(stop, 2).tolist()}")


def free_way(hands: Hands, scene, start, goal, room: float = 0.015) -> bool:
    """Whether the big bowl passes everything that does not lie in it on a straight line along the table."""
    way = (goal - start)[:2]
    for name in (*bowls.DOLLS, MEDIUM, SMALL):
        at = hands.pose(name)[0][:2] - start[:2]
        if np.hypot(*at) > NESTED:
            nearest = at - np.clip(at @ way / (way @ way), 0.0, 1.0) * way
            if np.hypot(*nearest) < (max(scene[BIG].size[:2]) + max(scene[name].size[:2])) / 2 + room:
                return False
    return True


def strokes(hands: Hands, scene, side: str, goal):
    """Ways to push or pull the big bowl straight to ``goal``. The hand holds the rim in front or behind: held at the side,
    the bowl turned about the line between the two fingers, which nothing resists, until it stood on edge."""
    position, quaternion = hands.pose(BIG)
    yaw, way = yaw_of(quaternion), (goal - position)[:2] / np.linalg.norm((goal - position)[:2])

    def stroke(hands, grip) -> None:
        hands.high_first = True
        hands.make_way(side, position, goal)
        hands.careful(PACE[SMALL])
        hands.take(side, BIG, grip, over=OVER)
        hands.line(side, *hands.hand_for(side, goal, yaw))
        hands.wait(0.2)
        hands.release(side)
        hands.up(side, OVER)

    for grip in rim_grips(scene[BIG]):
        at = (about_z(yaw) @ (grip.offset + (arm.TIP - arm.GRASP) * grip.rotation[:, 0]))[:2]
        in_line = abs(at @ way) > 0.94 * np.linalg.norm(at)
        if in_line and choose((side,), ((position, yaw), (goal, yaw)), (grip,)):
            yield partial(stroke, grip=grip)


def next_to(hands: Hands, scene, name: str, room: float = 0.035) -> tuple[float, float]:
    """Where the big bowl comes to stand next to a bowl between the arms: on the side from which it comes."""
    middle = hands.pose(name)[0]
    apart = (max(scene[name].size[:2]) + max(scene[BIG].size[:2])) / 2 + room
    return middle[0] + math.copysign(apart, scene[BIG].pos[0]), min(middle[1], -0.26)


def onto_the_medium_one(hands: Hands, scene, big_last: bool = True) -> None:
    """The stack grows on the medium bowl between the arms."""
    sort_dolls(hands, scene)
    if bowls.kind_of(scene) == SIDE_BY_SIDE:
        down_between(hands, scene, MEDIUM)
    for name, below in ((SMALL, MEDIUM), (BIG, SMALL)) if big_last else ((BIG, MEDIUM), (SMALL, BIG)):
        if name == SMALL and bowls.kind_of(scene) == SIDE_BY_SIDE:
            into_the_nest(hands, scene, SMALL, below)
            continue
        if name == BIG:  # close by first, so that it hangs in the air for a moment only
            slide(hands, scene, next_to(hands, scene, MEDIUM))
        onto(hands, scene, name, below)
    hands.all_home()


def falls_short(hands: Hands, scene) -> None:
    """One arm builds where the big bowl stands. The last bowl is out of its reach: the other arm brings it as near as it
    gets and lets go of it."""
    sort_dolls(hands, scene)
    if bowls.kind_of(scene) == MEDIUM_BETWEEN:
        far = SMALL
        in_front(hands, scene, MEDIUM, BIG)
    else:
        far = MEDIUM
        into_the_nest(hands, scene, SMALL, BIG)
    towards = math.copysign(1.0, scene[BIG].pos[0])
    for x in (0.24, 0.20, 0.16, 0.12, 0.08):
        try:
            down_between(hands, scene, far, (x * towards, -0.24))
            return hands.all_home()
        except Unreachable:
            continue
    raise Unreachable(f"{far} gets nowhere near the stack")


def leaves_the_bowls(hands: Hands, scene) -> None:
    sort_dolls(hands, scene)
    hands.all_home()


def leaves_dolls_on_the_table(hands: Hands, scene) -> None:
    for name in loose(scene):
        set_down(hands, scene, name)
    stack(hands, scene)


def on_a_doll(hands: Hands, scene, name: str, doll: str) -> None:
    top = hands.pose(doll)[0] + (0.0, 0.0, scene[doll].size[2] - bowls.BOWL_FLOOR[name] + 0.002)
    if name == SMALL and bowls.kind_of(scene) == SIDE_BY_SIDE:
        return out_of_the_notch(hands, scene, SMALL, top)
    bring(hands, scene, name, top, rim_grips(scene[name]), drop=0.004, fine=0.01)


def stacks_on_the_dolls(hands: Hands, scene) -> None:
    """The bowls go on top of each other with the dolls still in them."""
    kind = bowls.kind_of(scene)
    if kind == SIDE_BY_SIDE:
        set_down(hands, scene, "doll_row2")
        down_between(hands, scene, MEDIUM)
        on_a_doll(hands, scene, SMALL, "doll_in_medium")
    elif kind == MEDIUM_BETWEEN:
        on_a_doll(hands, scene, SMALL, "doll_in_medium")
        on_a_doll(hands, scene, MEDIUM, "doll_in_big")
    else:
        on_a_doll(hands, scene, MEDIUM, "doll_in_big")
        on_a_doll(hands, scene, SMALL, "doll_in_medium")
    hands.all_home()


def sees_the_doll_too_late(hands: Hands, scene) -> None:
    """Sets a bowl on the doll in the bowl below and lets go of it, then takes it off again and does it right."""
    kind = bowls.kind_of(scene)
    name = MEDIUM if kind == SIDE_BY_SIDE else SMALL
    doll = "doll_in_medium" if kind == MEDIUM_BETWEEN else "doll_in_big"
    if kind == SIDE_BY_SIDE:
        set_down(hands, scene, "doll_in_medium")
        down_between(hands, scene, MEDIUM)
    back = hands.pose(name)[0].copy()
    top = hands.pose(doll)[0] + (0.0, 0.0, scene[doll].size[2] - bowls.BOWL_FLOOR[name] + 0.002)
    position, quaternion = hands.pose(name)
    yaw, side = yaw_of(quaternion), bowls.arm_at(scene[name]) if kind != SIDE_BY_SIDE else bowls.arm_at(scene[BIG])

    def there_and_back(hands: Hands, grip: Grip, on: float) -> None:
        hands.high_first = True
        hands.make_way(side, position, top)
        hands.careful(PACE[name], SWAY[name], HANG[name], (BIG if kind != MEDIUM_BETWEEN else MEDIUM,))
        hands.take(side, name, grip, over=OVER)
        hands.up(side, OVER)
        hands.bring(side, top, yaw + on, over=OVER, above=0.004)
        held = hands.holding.pop(side)
        hands.grip(side, LET_GO)  # let go of it, but only just
        hands.world.released(side, name)
        hands.wait(0.4)
        hands.world.closing(side, name, held[1].width - SPARE)
        hands.grip(side, 0.0)
        hands.wait(0.3)
        hands.holding[side] = held
        hands.world.grasped(side, name)
        hands.up(side, OVER)
        hands.put(side, back, yaw + on, over=OVER, drop=0.003)
        hands.up(side, OVER)

    def ways():
        for grip, on in product(rim_grips(scene[name]), (0, 30, -30, 60, -60, 90, -90, 180)):
            if choose((side,), ((position, yaw), (top, yaw + on)), (grip,)):
                yield partial(there_and_back, grip=grip, on=on)

    if not hands.first_clean(scene, ways(), 0.01, tries=48):
        raise Unreachable(f"{name} does not get onto the doll")
    sort_dolls(hands, scene)
    if kind == SIDE_BY_SIDE:
        in_front(hands, scene, MEDIUM, BIG)
        into_the_nest(hands, scene, SMALL, MEDIUM)
        return hands.all_home()
    stack(hands, scene)


def takes_it_with_the_doll_there(hands: Hands, scene) -> None:
    """The hand goes for the small bowl as if the doll before it were not there, lifts it if it can and puts it back. Then
    everything as it should be; a doll that has fallen over is stood up."""
    without = {name: item for name, item in scene.items() if name != "doll_row2"}
    position, quaternion = hands.pose(SMALL)
    yaw, side = yaw_of(quaternion), bowls.arm_at(scene[SMALL])

    def try_it(hands: Hands, grip: Grip) -> None:
        hands.high_first = True
        hands.make_way(side, position)
        hands.careful(PACE[SMALL], SWAY[SMALL], HANG[SMALL])
        hands.take(side, SMALL, grip, over=OVER)
        if hands.world.missed(side, SMALL):
            hands.release(side)
            return hands.home(side)
        hands.up(side, hands.tip(side)[0][2] + 0.05)
        hands.put(side, position, yaw, over=hands.tip(side)[0][2], drop=0.003)
        hands.home(side)

    grips = (
        grip for grip in flat_rims(scene[SMALL]) if choose((side,), ((position, yaw),), (grip,), above=0.05, high=0.05)
    )
    if not hands.first_clean(without, (partial(try_it, grip=grip) for grip in grips), 0.003, tries=160):
        raise Unreachable("the small bowl is out of reach")
    own = bowls.own_mats(scene)
    for name in bowls.to_move(scene):
        (stand_up if lies(hands, name) else set_doll)(hands, scene, name, (*scene[f"mat{own[name]}"].pos[:2], MAT))
    stack(hands, scene)


def tips_one_over(hands: Hands, scene) -> str:
    """On the way back from the row a closed hand tips a standing doll over, away from the robot. Which one it was."""

    def ways():
        for name in bowls.DOLLS:
            position = hands.pose(name)[0]
            near = position + (0.0, -0.07, 0.75 * scene[name].size[2])
            for side in ("left", "right") if position[0] < 0 else ("right", "left"):
                for pitch in (50, 40, 60, 30, 70):
                    rotation = arm.hand(pitch, 90)
                    if all(arm.inverse(side, near + (0.0, y, 0.0), rotation) is not None for y in (0.0, 0.06, 0.12)):
                        yield name, partial(tip_over, side=side, near=near, rotation=rotation)

    def tip_over(hands: Hands, side, near, rotation) -> None:
        hands.make_way(side, near)
        hands.grip(side, 0.0)
        hands.swing(side, near, rotation, over=OVER)
        hands.line(side, near + (0.0, 0.12, 0.0), rotation)
        hands.up(side, OVER)
        hands.home(side)
        hands.grip(side, arm.OPENING)

    if (found := next(ways(), None)) is None:
        raise Unreachable("no hand gets at a doll")
    name, way = found
    way(hands)
    return name


def leaves_a_doll_lying(hands: Hands, scene) -> None:
    """It stays where it fell."""
    sort_dolls(hands, scene)
    tips_one_over(hands, scene)
    stack(hands, scene)


def knocks_a_doll_over(hands: Hands, scene) -> None:
    """It is stood up again on its mat."""
    sort_dolls(hands, scene)
    name = tips_one_over(hands, scene)
    if lies(hands, name):  # not on paper, where nothing falls
        stand_up(hands, scene, name, (*scene[f"mat{bowls.own_mats(scene)[name]}"].pos[:2], MAT))
    stack(hands, scene)


def one_hand_stays_out(hands: Hands, scene) -> None:
    """The last hand stays where it let go of the last bowl; the other one is at home."""
    sort_dolls(hands, scene)
    stack(hands, scene, home=False)
    out = max(SIDES, key=lambda side: float(np.linalg.norm(hands.tip(side)[0] - arm.place(side, arm.HOME)[0])))
    for side in SIDES:
        if side != out and not hands.at_home(side):
            hands.home(side)


ACTS = {
    "empties_sorts_stacks": empties_sorts_stacks,
    "dolls_of_the_bowls_first": partial(empties_sorts_stacks, first=tuple(bowls.IN_BOWLS)),
    "one_at_a_time": one_at_a_time,
    "in_the_air": in_the_air,
    "small_into_the_big_one_first": small_into_the_big_one_first,
    "both_nested_between": both_nested_between,
    "nudges_the_big_bowl": shoves_it,
    "lifts_the_big_bowl": lifts_the_big_bowl,
    "turns_the_row_round": turns_the_row_round,
    "dolls_on_the_table_first": dolls_on_the_table_first,
    "fills_mats_then_sorts": fills_mats_then_sorts,
    "sees_the_doll_too_late": sees_the_doll_too_late,
    "takes_it_with_the_doll_there": takes_it_with_the_doll_there,
    "moves_the_big_bowl": moves_the_big_bowl,
    "moves_it_and_the_stack_back": partial(moves_the_big_bowl, back=True),
    "big_bowl_goes_away_and_comes_back": big_bowl_goes_away_and_comes_back,
    "shoves_the_big_bowl": partial(shoves_it, far=0.07),
    "onto_the_medium_one": onto_the_medium_one,
    "big_one_in_the_middle_of_it": partial(onto_the_medium_one, big_last=False),
    "fills_free_mats": fills_free_mats,
    "doll_only_put_aside": doll_only_put_aside,
    "falls_short": falls_short,
    "leaves_the_bowls": leaves_the_bowls,
    "leaves_dolls_on_the_table": leaves_dolls_on_the_table,
    "stacks_on_the_dolls": stacks_on_the_dolls,
    "leaves_a_doll_lying": leaves_a_doll_lying,
    "knocks_a_doll_over": knocks_a_doll_over,
    "one_hand_stays_out": one_hand_stays_out,
}
ACTS = {name: with_nests(act) for name, act in ACTS.items()}
REFERENCE = "empties_sorts_stacks"  # the way in which the design means it to be done
