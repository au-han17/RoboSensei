"""Robot motion for the pour pilot.

One hand holds the bottle round its body, pointing level, and rolls to tip it. The lip stays just above the rim of
the mug, short of its middle, because the water shoots forward. The script watches the level, as a robot would:
it tips further while the water rises too slowly and less when it rises fast, and stops at the line. Which blocks go in
is decided by what it sees then: how much is missing in the second mug once the bottle is empty.

The neck is no place to hold it: it is slightly conical, so the pads touch it in one ring, and with the weight 10 cm
below that the bottle swings between the fingers (by 30 degrees in the simulator). Round the body the fingers are at
the height of the centre of mass. The hand is placed by how the bottle really sits in it.
"""

from __future__ import annotations

from functools import partial
import math

import numpy as np

from task.RoboDojo.next_gen.pilots import arm, layouts, touch
from task.RoboDojo.next_gen.pilots.moves import SPARE, Grip, Hands, Unreachable, about_z, choose, rotation_of, yaw_of
from task.RoboDojo.next_gen.pilots.strategies.pour_liquid_into_cup_to_level import (
    alike_to_the_eye,
    best_for_halves,
    into_which,
    never_over,
    one_too_many,
    too_much,
)

BODY, MOUTH = 0.055, 0.218  # height of the fingers and of the mouth above the bottle's underside
ROUND = 0.078  # width of the body there
DEEP = 0.013  # how far the bottle's axis is inside the fingers, behind the middle of the pads
LEVEL = 0.095  # lowest place of a hand that is rolled on its side: its palm is 17 cm wide
LIP = 0.0154  # radius of the mouth
RIM = layouts.MUG_FLOOR + layouts.MUG_DEPTH  # height of a mug
MUG_WIDE = layouts.MUG_SCALE[0] * touch.MUG["outer"]  # its radius outside
LIP_ABOVE, LIP_SHORT = 0.016, 0.008  # of the lip: above the rim, and short of the middle of the mug
READY, LAST = 72.0, 150.0  # degrees at which the bottle does not run yet, and at which it runs dry
A_LITTLE = 0.98  # share of the water left in the bottle at which it has run long enough to tell how full it was
BESIDE = 0.025  # share of the water on the table at which the bottle that pours beside a mug is tipped back
SHORT = (0.07, 0.06, -0.07, -0.06)  # of the middle of the mug, or past it, when it pours beside
# For the hand and the forearm to leave: a grazed mug falls over, and a hand that turns with the bottle dips.
WARY = {"mug_a": 0.008, "mug_b": 0.008, "table": 0.01}
ROOM = 0.012  # to leave between the bottle and the mug it does not pour into
CARRIED = 0.12  # height of the bottle's underside on the way: a rolled hand reaches 8 cm down from its middle
HOLD = 0.014  # how far the fingers overlap a block at most; their tips stay 2 mm above the table
FALLS = 0.002  # height above the rim from which a block falls into a mug
GENTLE = 0.5
IN_THE_AIR = 6  # commands until what has left the bottle is counted in the mug
TRIES = 48


def upwards(axis: np.ndarray, degrees: float) -> np.ndarray:
    x, y, z = axis
    k, angle = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]), math.radians(degrees)
    return np.eye(3) + math.sin(angle) * k + (1 - math.cos(angle)) * k @ k


def turning(start: np.ndarray, end: np.ndarray) -> np.ndarray:
    """The smallest rotation that turns one unit vector into the other."""
    axis = np.cross(start, end)
    sine = np.linalg.norm(axis)
    if sine < 1e-9:
        return np.eye(3)
    return upwards(axis / sine, math.degrees(math.atan2(sine, start @ end)))


class Bottle:
    """Which hand holds the bottle, how, and towards which side it tips."""

    name, hold, deep, wide = "bottle", BODY, DEEP, ROUND
    mouth, lip, above_rim = MOUTH, LIP, LIP_ABOVE
    ready, last = READY, LAST
    off_axis = np.zeros(3)  # of its axis, from the middle of its outline

    def __init__(self, hands: Hands, scene, side: str, pitch: float, heading: float, roll: float, sign: int):
        self.hands, self.scene, self.side = hands, scene, side
        self.facing = arm.hand(pitch, heading, roll)  # of the hand while the bottle stands
        ahead = math.radians(heading)
        self.towards = sign * np.array([math.cos(ahead), math.sin(ahead), 0.0])  # to the hand's right or left
        self.about = np.cross([0.0, 0.0, 1.0], self.towards)
        self.before = 0.0  # how far the lip stays away from the mug
        # The bottle in the hand: its underside from the fingertips, and the direction it points in.
        self.sits = self.facing.T @ (0.0, 0.0, -self.hold) - (self.deep, 0.0, 0.0), self.facing.T @ (0.0, 0.0, 1.0)

    def foot(self) -> tuple[np.ndarray, np.ndarray]:
        """The middle of its underside, and its rotation."""
        position, quaternion = self.hands.pose(self.name)
        facing = rotation_of(quaternion)
        return position + facing @ self.off_axis, facing

    def look(self, share: float = 1.0) -> None:
        """See how the bottle sits in the hand now; ``share`` is the weight of this look against earlier ones."""
        tip, facing = self.hands.tip(self.side)
        position, turned = self.foot()
        now = facing.T @ (position - tip), facing.T @ turned[:, 2]
        offset, points = (share * new + (1 - share) * old for new, old in zip(now, self.sits, strict=True))
        self.sits = offset, points / np.linalg.norm(points)

    def middle(self, mug: str) -> np.ndarray:
        position, quaternion = self.hands.pose(mug)
        return position[:2] + about_z(yaw_of(quaternion))[:2, :2] @ layouts.MUG_AXIS

    def bottle(self, mug: str, axis: np.ndarray) -> np.ndarray:
        """Where the underside of the bottle is when it points along ``axis`` with its lip over the mug."""
        level = axis[:2] if np.hypot(*axis[:2]) > 0.2 else self.towards[:2]
        towards, up = np.array([*level / np.hypot(*level), 0.0]), np.array([0.0, 0.0, 1.0])
        lowest = axis[2] * towards - math.hypot(*axis[:2]) * up  # from the middle of the mouth to its lowest point
        lip = np.array([*self.middle(mug), RIM + self.above_rim]) - (LIP_SHORT + self.before) * towards
        underside = lip - self.lip * lowest - self.mouth * axis
        return underside + max(0.0, LEVEL - underside[2] - self.hold * axis[2]) * up

    def pose(self, mug: str, tilt: float) -> tuple[np.ndarray, np.ndarray]:
        """The hand's pose that tips the bottle over the mug. The hand only rolls: if the bottle has swung in the
        fingers, the hand goes elsewhere but does not turn after it. The line through the fingertips is upright
        then, and the bottle has no reason to swing further."""
        offset, points = self.sits
        facing = upwards(self.about, tilt) @ self.facing
        return self.bottle(mug, facing @ points) - facing @ offset, facing

    def standing(self, underside: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """The hand's pose that holds the bottle upright there, however it hangs in the fingers."""
        offset, points = self.sits
        facing = turning(self.facing @ points, np.array([0.0, 0.0, 1.0])) @ self.facing
        return underside - facing @ offset, facing

    def room(self, mugs) -> float:
        """Between the bottle and the mug it does not pour into, at the narrowest."""
        least, width = math.inf, self.scene["bottle"].size[0] / 2
        for mug in mugs:
            for other in {"mug_a", "mug_b"} - {mug, self.name}:
                for tilt in (READY, 80, 90, 100, 110):
                    axis = upwards(self.about, tilt) @ self.facing @ self.sits[1]
                    underside = self.bottle(mug, axis)
                    for along in np.arange(0, MOUTH, 0.01):
                        radius = width if along < 0.13 else LIP
                        point = underside + along * axis
                        if point[2] - radius * math.sin(math.radians(tilt)) < RIM + 0.005:
                            apart = np.hypot(*(point[:2] - self.middle(other)))
                            least = min(least, apart - radius - MUG_WIDE)
        return least

    def above(self, mug: str) -> np.ndarray:
        """The hand's place before and after a pour, high enough to pass over everything."""
        point, _ = self.pose(mug, self.ready)
        return np.array([*point[:2], CARRIED + self.hold])

    def over(self, mug: str) -> None:
        """Bring the bottle over the mug, tip it there as far as it can go without running, and lower it."""
        hands, side = self.hands, self.side
        hands.line(side, self.above(mug), self.facing)
        self.look()
        hands.line(side, self.above(mug), self.pose(mug, self.ready)[1], speed=0.15)
        hands.wait(0.3)
        self.look()
        hands.line(side, *self.pose(mug, self.ready), speed=0.15)
        hands.wait(0.2)
        self.look()

    def away(self, mug: str) -> None:
        """Up from the mug first and upright only then: the bottle's other end may be over the other mug."""
        hands, side = self.hands, self.side
        hands.line(side, self.above(mug), self.pose(mug, self.ready)[1], speed=0.2)
        hands.line(side, self.above(mug), self.facing, speed=0.2)

    def misses(self, mug: str) -> float | None:
        """How far from the middle of the mug the arm can tip a full bottle until it runs."""
        for before in SHORT:
            self.before = before
            able = self.can([mug], last=120)
            self.before = 0.0
            if able:
                return before
        return None

    def can(self, mugs, last: float | None = None) -> bool:
        """Whether the arm gets to the bottle and over the mugs, and tips it all the way: 15 degrees at a time first,
        then 1, as there are bands of a few degrees that it cannot pass."""
        last = last or self.last
        return self._can(mugs, last, 15) and self._can(mugs, last, 1)

    def _can(self, mugs, last: float, step: float) -> bool:
        joints = arm.inverse(self.side, self.foot()[0] - self.facing @ self.sits[0], self.facing)
        if joints is None:
            return False
        for mug in mugs:
            near = arm.inverse(self.side, self.above(mug), self.facing, joints)
            for tilt in np.arange(0, last + 1, step):
                point, facing = self.pose(mug, max(tilt, 30))
                if near is None:
                    return False
                near = arm.inverse(self.side, point, facing, near)
            if near is None:
                return False
        return True

    # Motion -------------------------------------------------------------------------------------------------

    def take(self) -> None:
        hands, (_, quaternion) = self.hands, self.hands.pose(self.name)
        turned = about_z(-yaw_of(quaternion)) @ self.facing
        middle = self.off_axis + (0.0, 0.0, self.hold)
        grip = Grip(middle + self.deep * turned[:, 0], turned, self.wide + SPARE)
        hands.make_way(self.side, *(hands.pose(name)[0] for name in dict.fromkeys((self.name, "mug_a", "mug_b"))))
        hands.pace = GENTLE
        hands.take(self.side, self.name, grip, above=0.11, over=0.22)
        hands.up(self.side, CARRIED + self.hold)

    def tip(self, mug: str, tilt: float) -> bool:
        """Tip the bottle by ``tilt``, unless the arm cannot; it stays where it is then."""
        self.look(0.15)
        point, facing = self.pose(mug, tilt)
        goal = arm.inverse(self.side, point, facing, self.hands.joints[self.side])
        if goal is None:
            self.hands.send()
            return False
        self.hands._to(self.side, goal)
        return True

    def pour(self, mug: str, line: float, most: float = 0.45) -> bool:
        """Pour until the water stands at ``line``; False if the bottle ran dry before. ``most`` is the fastest
        rise that is allowed, in millimetres per command: at 1.0 up to 2.5% of the water splashed out of a dry mug."""
        hands, aim = self.hands, 1000 * line
        self.over(mug)
        tilt, rate, seen = self.ready, 0.0, 1000 * hands.level(mug)
        idle, last = 0, self.last
        while True:
            missing = aim - seen
            if missing - IN_THE_AIR * rate < 0.2:
                resting = max(self.ready, tilt - 35)
                while tilt > resting:
                    tilt = max(resting, tilt - 4)
                    self.tip(mug, tilt)
                hands.wait(0.8)
                seen, rate = 1000 * hands.level(mug), 0.0
                if aim - seen < 0.5:
                    dry = False
                    break
                tilt, most = min(last, tilt + 20), 0.15
            want = float(np.clip(0.08 * missing, 0.10, most))
            faster = 0.8 if tilt < 95 and most > 0.2 else 0.3  # near the point where it runs, a little at a time
            tilt = float(np.clip(tilt + np.clip(1.2 * (want - rate), -1.5, faster), self.ready, last))
            if not self.tip(mug, tilt):
                last = tilt = tilt - 1.0
            now = 1000 * hands.level(mug)
            rate, seen = 0.8 * rate + 0.2 * (now - seen), now
            idle = idle + 1 if tilt >= last - 0.1 and abs(rate) < 0.03 else 0
            if idle > 15:
                dry = True
                break
        while tilt > self.ready:
            tilt = max(self.ready, tilt - 4)
            self.tip(mug, tilt)
        self.away(mug)
        return not dry

    def sound(self, mug: str) -> None:
        """Tip the bottle over the mug only until a little has run out: how far that is tells how full it is."""
        hands = self.hands
        self.over(mug)
        tilt = READY
        while tilt < LAST and hands.left() > A_LITTLE and self.tip(mug, tilt):
            tilt += 0.4
        while tilt > READY:
            tilt = max(READY, tilt - 4)
            self.tip(mug, tilt)
        self.away(mug)

    def beside(self, mug: str) -> None:
        """Start to pour too early, so that a gush lands on the table before the mug."""
        hands, self.before = self.hands, self.misses(mug)
        self.over(mug)
        tilt = READY
        while tilt < LAST and hands.spilled() < BESIDE and self.tip(mug, tilt):
            tilt += 1.0 if tilt < 95 else 0.4
        while tilt > READY:
            tilt = max(READY, tilt - 4)
            self.tip(mug, tilt)
        hands.wait(0.4)
        self.away(mug)
        self.before = 0.0

    def back(self) -> None:
        hands, side, item = self.hands, self.side, self.scene[self.name]
        spot = np.array(item.pos, dtype=float) + about_z(item.yaw) @ self.off_axis
        up = np.array([0.0, 0.0, 1.0])
        self.look()
        hands.swing(side, *self.standing(spot + 0.05 * up), over=CARRIED + self.hold)
        hands.wait(0.3)
        self.look()
        for _ in range(3):  # until it really stands there
            hands.line(side, *self.standing(spot + 0.002 * up), speed=0.12)
            hands.wait(0.12)
            if hands.pose(self.name)[0][2] < 0.004:
                break
            self.look()
        hands.release(side, leave=0.11)
        hands.pace = 1.0
        hands.home(side)


class Mug(Bottle):
    """The same for a mug: it is held round its body, too, and tips over its side."""

    hold, deep, wide = 0.047, 0.005, 2 * MUG_WIDE
    mouth, lip, above_rim = RIM, layouts.MUG_RADIUS, 0.056  # tipped, one finger is under it
    ready, last = 34.0, 85.0
    off_axis = np.array([*layouts.MUG_AXIS, 0.0])

    def __init__(self, hands: Hands, scene, name: str, *way):
        self.name = name
        super().__init__(hands, scene, *way)


def pour_over(hands: Hands, scene, source: str, mug: str, level: float) -> None:
    """Take one mug and pour from it into the other, until the water stands at ``level`` there."""

    def attempt(twin: Hands, way) -> None:
        held = Mug(twin, scene, source, *way)
        held.take()
        held.pour(mug, level, most=0.2)
        held.back()

    able = (way for way in ways(hands, source) if Mug(hands, scene, source, *way).can([mug]))
    wary = {name: room for name, room in WARY.items() if name != source}
    if not hands.first_clean(scene, (partial(attempt, way=way) for way in able), tries=TRIES, wary=wary):
        raise Unreachable("no hand can take the mug and tip it over the other one")


def ways(hands: Hands, name: str = "bottle"):
    """Every way of holding the bottle, or a mug, that may let the arm get everywhere it has to."""
    x = hands.pose(name)[0][0]
    for side in ("right", "left") if x > 0 else ("left", "right"):
        for heading in (80, -80, 70, -70, 60, -60, 90, -90, 50, -50, 40, -40, 30, -30, 20, -20, 0):
            for pitch in (0, 12, 25):
                for sign in (1, -1):
                    for roll in (0, 180):
                        yield side, pitch, heading, roll, sign


def pours(hands: Hands, scene, plan, *, beside=False) -> None:
    """Take the bottle, pour into the mugs of ``plan`` ((mug, level), ...), and put it back. Level None: only a little,
    to see how far the bottle has to be tipped for it."""
    mugs = [mug for mug, _ in plan]

    def attempt(twin: Hands, way) -> None:
        bottle = Bottle(twin, scene, *way)
        bottle.take()
        if beside:
            bottle.beside(mugs[0])
        for mug, line in plan:
            if line is None:
                bottle.sound(mug)
            else:
                bottle.pour(mug, line)
        bottle.back()

    def options():
        """Those that keep clear of the other mug first, the tight ones after that, widest first."""
        tight = []
        for way in ways(hands):
            bottle = Bottle(hands, scene, *way)
            if beside and bottle.misses(mugs[0]) is None:
                continue
            room = bottle.room(mugs)
            if room < ROOM:
                tight.append((-room, way))
            elif bottle.can(mugs):
                yield partial(attempt, way=way)
        for _, way in sorted(tight):
            if Bottle(hands, scene, *way).can(mugs):
                yield partial(attempt, way=way)

    if not hands.first_clean(scene, options(), tries=TRIES, wary=WARY):
        raise Unreachable("no hand can hold the bottle and tip it over the mugs")


# Blocks -----------------------------------------------------------------------------------------------------


def from_above(item):
    hold = min(HOLD, item.size[2] - 0.002)
    for pitch in (90, 80, 70):
        for closing in (0, 90, 180, 270):
            rotation = arm.down(item.yaw + closing) if pitch == 90 else arm.hand(pitch, item.yaw + closing)
            offset = np.array([0.0, 0.0, item.size[2] - hold + arm.TIP - arm.GRASP])
            yield Grip(offset, about_z(-item.yaw) @ rotation, item.size[0] + SPARE)


def move_block(hands: Hands, scene, name: str, goal) -> None:
    """Pick a block up, let go of it at ``goal`` (underside) and go home, past the bottle if it stands on the way."""
    position, quaternion = hands.pose(name)
    yaw, options = yaw_of(quaternion), list(from_above(scene[name]))
    sides = ("left", "right") if position[0] + goal[0] < 0 else ("right", "left")

    def carry(twin: Hands, side, grip, turn, over, first_home) -> None:
        twin.make_way(side, position, goal)
        if first_home:
            twin.home(side)
        twin.take(side, name, grip, above=0.08, over=over)
        twin.up(side, 0.20)
        twin.put(side, goal, yaw + turn, over=0.20, drop=0.0)
        twin.up(side, 0.20)
        twin.home(side)

    def attempts():
        """Straight to the block first; if the bottle is in the way every time, past it from home or above it."""
        for over, first_home in ((0.0, False), (0.0, True), (0.26, False), (0.26, True)):
            for turn in (0, 30, -30, 60, -60, 90, -90):
                for grip in options:
                    for side in sides:
                        if choose((side,), ((position, yaw), (goal, yaw + turn)), (grip,)):
                            yield partial(carry, side=side, grip=grip, turn=turn, over=over, first_home=first_home)

    if not hands.first_clean(scene, attempts(), tries=1000):  # beside the standing bottle few of them are clean
        raise Unreachable(f"{name} cannot be taken to {np.round(goal, 2).tolist()}")


def put_in(hands: Hands, scene, names, mug: str) -> None:
    """The fingers do not fit into the mug beside a block: they let go of it above the rim."""
    for name in names:
        position, quaternion = hands.pose(mug)
        middle = position[:2] + about_z(yaw_of(quaternion))[:2, :2] @ layouts.MUG_AXIS
        move_block(hands, scene, name, np.array([*middle, RIM + FALLS]))
        hands.wait(0.6)


# What is seen and what follows from it --------------------------------------------------------------------


def rises(scene, names) -> float:
    return sum(layouts.raises_by(scene[name].size) for name in names)


def closest(hands: Hands, scene, mug: str) -> tuple[str, ...]:
    """The blocks that bring the water in ``mug`` closest to the line, seen from where it stands now."""
    missing = layouts.line_of(scene) - hands.level(mug)
    return min(
        layouts.BLOCK_SETS.values(), key=lambda names: (round(abs(rises(scene, names) - missing), 3), len(names))
    )


def all_of_it(scene) -> float:
    """A level that is never reached: pour until the bottle is empty."""
    return layouts.water_of(scene)


def finish(hands: Hands) -> None:
    for side in ("left", "right"):
        hands.home(side)


# Executions -------------------------------------------------------------------------------------------------


def water_then_blocks(
    hands: Hands, scene, *, first="mug_a", second="mug_b", blocks=None, into=None, looks=False, late=0.0
) -> None:
    """One mug to the line, or ``late`` metres above it, all the rest into the other, then the blocks: those that come
    closest, or the set ``blocks``."""
    line, half = layouts.line_of(scene) + late, (0.5,) if looks else ()
    rest = layouts.water_of(scene) - line
    plan = [(first, share * line) for share in half] + [(first, line)]
    plan += [(second, share * rest) for share in half] + [(second, all_of_it(scene))]
    pours(hands, scene, plan)
    names = closest(hands, scene, second) if blocks is None else layouts.BLOCK_SETS[blocks]
    put_in(hands, scene, names, into or second)
    finish(hands)


def by_habit(hands: Hands, scene, *, habit, into=None, late=0.0) -> None:
    water_then_blocks(hands, scene, blocks=habit(scene), into=into, late=late)


def final_miss(scene, names) -> float:
    """How far the water ends above both lines with these blocks, added up; negative if it ends below them."""
    return layouts.water_of(scene) + rises(scene, names) - 2 * layouts.line_of(scene)


def even_share(hands: Hands, scene) -> None:
    """The first mug is stopped where half of the final miss is left, so both end equally far off."""
    names = layouts.BLOCK_SETS[layouts.best_blocks(scene)]
    line = layouts.line_of(scene)
    pours(hands, scene, (("mug_a", line + final_miss(scene, names) / 2), ("mug_b", all_of_it(scene))))
    put_in(hands, scene, names, "mug_b")
    finish(hands)


def share_out(hands: Hands, scene, names) -> None:
    """All blocks into one mug; three of them into two."""
    alone = names if len(names) < 3 else names[2:]
    put_in(hands, scene, alone, "mug_a")
    put_in(hands, scene, [name for name in names if name not in alone], "mug_b")


def blocks_first(hands: Hands, scene, *, blocks=None, sounds=False) -> None:
    """The blocks go in before the water: by luck, or because the robot remembers the attempt before."""
    names = layouts.BLOCK_SETS[blocks or layouts.best_blocks(scene)]
    if sounds:
        pours(hands, scene, (("mug_a", None),))
    share_out(hands, scene, names)
    line = layouts.line_of(scene)
    pours(hands, scene, (("mug_a", line + final_miss(scene, names) / 2), ("mug_b", all_of_it(scene))))
    finish(hands)


def blocks_in_both(hands: Hands, scene) -> None:
    names = layouts.BLOCK_SETS[layouts.best_blocks(scene)]
    first, second = names[-1:], names[:-1]  # the big one alone
    level = layouts.line_of(scene) + final_miss(scene, names) / 2 - rises(scene, first)
    pours(hands, scene, (("mug_a", level), ("mug_b", all_of_it(scene))))
    put_in(hands, scene, first, "mug_a")
    put_in(hands, scene, second, "mug_b")
    finish(hands)


def half_and_half(hands: Hands, scene) -> None:
    """Half of the water into each mug, before anything is known; then the blocks that do best there."""
    pours(hands, scene, (("mug_a", layouts.water_of(scene) / 2), ("mug_b", all_of_it(scene))))
    for mug, names in best_for_halves(scene)[1].items():
        put_in(hands, scene, names, mug)
    finish(hands)


def evens_out(hands: Hands, scene) -> None:
    """Half of the water into each mug, then from mug to mug until there is room for the best blocks, then the blocks."""
    pours(hands, scene, (("mug_a", layouts.water_of(scene) / 2), ("mug_b", all_of_it(scene))))
    names = layouts.BLOCK_SETS[layouts.best_blocks(scene)]
    inside = {"mug_a": names[2:], "mug_b": names[:2]} if len(names) > 2 else {"mug_a": (), "mug_b": names}
    more = layouts.line_of(scene) + final_miss(scene, names) / 2 - rises(scene, inside["mug_a"]) - hands.level("mug_a")
    source, mug = ("mug_b", "mug_a") if more > 0 else ("mug_a", "mug_b")
    if abs(more) > 0.001:
        pour_over(hands, scene, source, mug, hands.level(mug) + abs(more))
    for mug, blocks in inside.items():
        put_in(hands, scene, blocks, mug)
    finish(hands)


def again(hands: Hands, scene, *, before, after) -> None:
    """One attempt, a reset of the scene, and another one."""
    before(hands, scene)
    hands.reset_scene()
    after(hands, scene)


def overdoes_it(hands: Hands, scene) -> None:
    """All the water first, then one small block's worth too much. Only a reset mends that."""
    pours(hands, scene, (("mug_a", layouts.line_of(scene)), ("mug_b", all_of_it(scene))))
    second, first = into_which(one_too_many(scene))
    put_in(hands, scene, second, "mug_b")
    put_in(hands, scene, first, "mug_a")
    finish(hands)


def one_more_by_eye(hands: Hands, scene) -> None:
    """All three blocks, and the water shared so that both mugs look equally high once they are in."""
    second, first = into_which(layouts.BLOCKS)
    pours(hands, scene, (("mug_a", alike_to_the_eye(scene, first, second)), ("mug_b", all_of_it(scene))))
    put_in(hands, scene, second, "mug_b")
    put_in(hands, scene, first, "mug_a")
    finish(hands)


def exact_with_a_rest(hands: Hands, scene) -> None:
    """One block more than is best, and stops at both lines: the rest stays in the bottle."""
    line = layouts.line_of(scene)
    pours(hands, scene, (("mug_a", line),))
    put_in(hands, scene, layouts.BLOCK_SETS[too_much(scene)], "mug_b")
    pours(hands, scene, (("mug_b", line),))
    finish(hands)


def all_blocks_to_the_line(hands: Hands, scene) -> None:
    """All three blocks first, shared between the mugs, then both mugs to the line: the rest stays in the bottle."""
    share_out(hands, scene, layouts.BLOCKS)
    line = layouts.line_of(scene)
    pours(hands, scene, (("mug_a", line), ("mug_b", line)))
    finish(hands)


def pours_beside(hands: Hands, scene) -> None:
    pours(hands, scene, (("mug_a", layouts.line_of(scene)), ("mug_b", all_of_it(scene))), beside=True)
    put_in(hands, scene, layouts.BLOCK_SETS[layouts.best_blocks(scene)], "mug_b")
    finish(hands)


def one_mug_only(hands: Hands, scene) -> None:
    pours(hands, scene, (("mug_a", layouts.line_of(scene)),))
    finish(hands)


ACTS = {  # the names of the cases in strategies/; a block cannot be taken out of a mug with this hand ("swaps")
    "water_then_blocks": water_then_blocks,
    "other_mug_first": partial(water_then_blocks, first="mug_b", second="mug_a"),
    "even_share": even_share,
    "stops_to_look": partial(water_then_blocks, looks=True),
    "two_small_for_the_big_one": partial(water_then_blocks, blocks="two_small"),
    "looks_then_resets": partial(again, before=partial(water_then_blocks, blocks="nothing"), after=blocks_first),
    "learns_from_the_first": partial(again, before=overdoes_it, after=blocks_first),
    "blocks_in_both": blocks_in_both,
    "reads_the_tilt": partial(blocks_first, sounds=True),
    "lucky_guess": blocks_first,
    "only_water": partial(water_then_blocks, blocks="nothing"),
    "never_over_the_line": partial(by_habit, habit=never_over),
    "until_it_is_enough": partial(by_habit, habit=too_much),
    "always_the_big_one": partial(water_then_blocks, blocks="one_big"),
    "all_blocks": partial(water_then_blocks, blocks="all_three"),
    "exact_with_a_rest": exact_with_a_rest,
    "all_blocks_to_the_line": all_blocks_to_the_line,
    "stops_too_late": partial(by_habit, habit=layouts.best_blocks, late=0.006),
    "into_the_full_mug": partial(by_habit, habit=layouts.best_blocks, into="mug_a"),
    "all_piled_up": partial(water_then_blocks, blocks="all_three"),
    "half_and_half": half_and_half,
    "evens_out": evens_out,
    "wrong_guess": partial(blocks_first, blocks="one_big"),
    "repeats_the_failure": partial(again, before=overdoes_it, after=overdoes_it),
    "trusts_its_eyes": partial(again, before=water_then_blocks, after=one_more_by_eye),
    "pours_beside": pours_beside,
    "one_mug_only": one_mug_only,
}
REFERENCE = "looks_then_resets"  # the way in which the design means it to be done
