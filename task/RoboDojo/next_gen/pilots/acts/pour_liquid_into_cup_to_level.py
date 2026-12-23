"""Robot motion for the pour pilot.

One hand holds the bottle by the neck, pointing level, and rolls to tip it. The lip stays just above the rim of
the mug, short of its middle, because the water shoots forward. The script watches the level, as a robot would:
it tips further while the water rises too slowly and less when it rises fast, and stops at the line. The bottle
hangs from two fingertips and swings a little between them, so the hand is placed by how the bottle really sits
in it and not by how it was grasped.
"""

from __future__ import annotations

from functools import partial
import math

import numpy as np

from task.RoboDojo.next_gen.pilots import arm, layouts, touch
from task.RoboDojo.next_gen.pilots.moves import SPARE, Grip, Hands, Unreachable, about_z, choose, rotation_of, yaw_of

NECK, MOUTH = 0.152, 0.218  # height of the fingers and of the mouth above the bottle's underside
LIP = 0.0154  # radius of the mouth
RIM = 0.0762  # height of a mug
LIP_ABOVE, LIP_SHORT = 0.016, 0.008  # of the lip: above the rim, and short of the middle of the mug
READY, LAST = 72.0, 150.0  # degrees at which the bottle does not run yet, and at which it runs dry
BESIDE = 96.0  # how far the bottle tips when it pours beside the mug
ROOM = 0.012  # to leave between the bottle and the mug it does not pour into
CARRIED = 0.10  # height of the bottle's underside on the way
HOLD = 0.014  # how far the fingers overlap a solid
GENTLE = 0.5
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

    def __init__(self, hands: Hands, scene, side: str, pitch: float, heading: float, roll: float, sign: int):
        self.hands, self.scene, self.side = hands, scene, side
        self.facing = arm.hand(pitch, heading, roll)  # of the hand while the bottle stands
        ahead = math.radians(heading)
        self.towards = sign * np.array([math.cos(ahead), math.sin(ahead), 0.0])  # to the hand's right or left
        self.about = np.cross([0.0, 0.0, 1.0], self.towards)
        self.before = 0.0  # how far the lip stays away from the mug
        # The bottle in the hand: its underside from the fingertips, and the direction it points in.
        self.sits = self.facing.T @ (0.0, 0.0, -NECK), self.facing.T @ (0.0, 0.0, 1.0)

    def look(self, share: float = 1.0) -> None:
        """See how the bottle sits in the hand now; ``share`` is the weight of this look against earlier ones."""
        tip, facing = self.hands.tip(self.side)
        position, quaternion = self.hands.pose("bottle")
        now = facing.T @ (position - tip), facing.T @ rotation_of(quaternion)[:, 2]
        offset, points = (share * new + (1 - share) * old for new, old in zip(now, self.sits, strict=True))
        self.sits = offset, points / np.linalg.norm(points)

    def middle(self, mug: str) -> np.ndarray:
        position, quaternion = self.hands.pose(mug)
        return position[:2] + about_z(yaw_of(quaternion))[:2, :2] @ layouts.MUG_AXIS

    def bottle(self, mug: str, tilt: float) -> tuple[np.ndarray, np.ndarray]:
        """Where the underside of the bottle is and where it points, tipped by ``tilt`` with its lip over the mug."""
        angle, up = math.radians(tilt), np.array([0.0, 0.0, 1.0])
        axis = math.sin(angle) * self.towards + math.cos(angle) * up
        lowest = math.cos(angle) * self.towards - math.sin(angle) * up
        lip = np.array([*self.middle(mug), RIM + LIP_ABOVE]) - (LIP_SHORT + self.before) * self.towards
        return lip - LIP * lowest - MOUTH * axis, axis

    def hand_for(self, underside, axis, tilt: float) -> tuple[np.ndarray, np.ndarray]:
        """The hand's pose that puts the bottle there, given how it sits in the hand."""
        offset, points = self.sits
        facing = upwards(self.about, tilt) @ self.facing
        facing = turning(facing @ points, axis) @ facing
        return underside - facing @ offset, facing

    def pose(self, mug: str, tilt: float) -> tuple[np.ndarray, np.ndarray]:
        return self.hand_for(*self.bottle(mug, tilt), tilt)

    def room(self, mugs) -> float:
        """Between the bottle and the mug it does not pour into, at the narrowest."""
        least, width = math.inf, self.scene["bottle"].size[0] / 2
        for mug in mugs:
            for other in {"mug_a", "mug_b"} - {mug}:
                for tilt in (READY, 80, 90, 100, 110):
                    underside, axis = self.bottle(mug, tilt)
                    for along in np.arange(0, MOUTH, 0.01):
                        radius = width if along < 0.13 else LIP
                        point = underside + along * axis
                        if point[2] - radius * math.sin(math.radians(tilt)) < RIM + 0.005:
                            apart = np.hypot(*(point[:2] - self.middle(other)))
                            least = min(least, apart - radius - touch.MUG["outer"])
        return least

    def above(self, mug: str) -> np.ndarray:
        """The hand's place before and after a pour, high enough to pass over everything."""
        point, _ = self.pose(mug, READY)
        return np.array([*point[:2], CARRIED + NECK])

    def over(self, mug: str) -> None:
        """Bring the bottle over the mug, tip it there as far as it can go without running, and lower it."""
        hands, side = self.hands, self.side
        hands.line(side, self.above(mug), self.hand_for(np.zeros(3), np.array([0.0, 0.0, 1.0]), 0.0)[1])
        self.look()
        hands.line(side, self.above(mug), self.pose(mug, READY)[1], speed=0.15)
        hands.wait(0.3)
        self.look()
        hands.line(side, *self.pose(mug, READY), speed=0.15)
        hands.wait(0.2)
        self.look()

    def away(self, mug: str) -> None:
        """Up from the mug first and upright only then: the bottle's other end may be over the other mug."""
        hands, side = self.hands, self.side
        hands.line(side, self.above(mug), self.pose(mug, READY)[1], speed=0.2)
        hands.line(side, self.above(mug), self.hand_for(np.zeros(3), np.array([0.0, 0.0, 1.0]), 0.0)[1], speed=0.2)

    def can(self, mugs) -> bool:
        joints = arm.inverse(self.side, self.hands.pose("bottle")[0] + (0, 0, NECK), self.facing)
        if joints is None:
            return False
        for mug in mugs:
            near = arm.inverse(self.side, self.above(mug), self.facing, joints)
            for tilt in np.arange(0, LAST + 1, 15):
                point, facing = self.pose(mug, max(tilt, 30))
                if near is None:
                    return False
                near = arm.inverse(self.side, point, facing, near)
            if near is None:
                return False
        return True

    # Motion -------------------------------------------------------------------------------------------------

    def take(self) -> None:
        hands, (_, quaternion) = self.hands, self.hands.pose("bottle")
        grip = Grip(np.array([0, 0, NECK]), about_z(-yaw_of(quaternion)) @ self.facing, 2 * LIP + SPARE)
        hands.make_way(self.side, hands.pose("bottle")[0], *(hands.pose(m)[0] for m in ("mug_a", "mug_b")))
        hands.pace = GENTLE
        hands.take(self.side, "bottle", grip, above=0.08)
        hands.up(self.side, CARRIED + NECK)

    def tip(self, mug: str, tilt: float) -> None:
        self.look(0.15)
        point, facing = self.pose(mug, tilt)
        goal = arm.inverse(self.side, point, facing, self.hands.joints[self.side])
        if goal is None:
            raise Unreachable(f"{self.side} hand tipping the bottle by {tilt:.0f} degrees over {mug}")
        self.hands._to(self.side, goal)

    def pour(self, mug: str, line: float = layouts.LINE, most: float = 1.0) -> bool:
        """Pour until the water stands at ``line``; False if the bottle ran dry before. ``most`` is the fastest
        rise that is allowed, in millimetres per command."""
        hands = self.hands
        self.over(mug)
        tilt, rate, seen = READY, 0.0, 1000 * hands.level(mug)
        aim, idle = 1000 * line, 0
        while True:
            missing = aim - seen
            if missing - 8 * rate < 0.3:  # what is still in the air arrives within about eight commands
                resting = max(READY, tilt - 35)
                while tilt > resting:
                    tilt = max(resting, tilt - 4)
                    self.tip(mug, tilt)
                hands.wait(0.8)
                seen, rate = 1000 * hands.level(mug), 0.0
                if aim - seen < 1.2:
                    dry = False
                    break
                tilt = min(LAST, tilt + 20)
                most = 0.25
            want = float(np.clip(0.08 * missing, 0.12, most))
            tilt = float(np.clip(tilt + np.clip(1.2 * (want - rate), -1.5, 0.8), READY, LAST))
            self.tip(mug, tilt)
            now = 1000 * hands.level(mug)
            rate, seen = 0.8 * rate + 0.2 * (now - seen), now
            idle = idle + 1 if tilt >= LAST - 0.1 and abs(rate) < 0.03 else 0
            if idle > 15:
                dry = True
                break
        while tilt > READY:
            tilt = max(READY, tilt - 4)
            self.tip(mug, tilt)
        self.away(mug)
        return not dry

    def beside(self, mug: str) -> None:
        """Start to pour too early, so that a gush lands on the table before the mug."""
        hands, self.before = self.hands, 0.07
        self.over(mug)
        for tilt in (*np.arange(READY, BESIDE, 1.0), *np.arange(BESIDE, READY - 1, -4.0)):
            self.tip(mug, tilt)
        hands.wait(0.4)
        self.away(mug)
        self.before = 0.0

    def back(self) -> None:
        hands, side, spot = self.hands, self.side, np.array(self.scene["bottle"].pos, dtype=float)
        up = np.array([0.0, 0.0, 1.0])
        self.look()
        hands.swing(side, *self.hand_for(spot + 0.05 * up, up, 0.0), over=CARRIED + NECK)
        hands.wait(0.3)
        self.look()
        hands.line(side, *self.hand_for(spot + 0.002 * up, up, 0.0), speed=0.12)
        hands.wait(0.12)
        hands.release(side)
        hands.pace = 1.0
        hands.home(side)


def ways(hands: Hands, scene, mugs):
    """Every way of holding the bottle with which the arm gets everywhere it has to."""
    x = hands.pose("bottle")[0][0]
    for side in ("right", "left") if x > 0 else ("left", "right"):
        for heading in (80, -80, 70, -70, 60, -60, 90, -90, 50, -50, 40, -40, 30, -30, 20, -20, 0):
            for pitch in (0, 12, 25):
                for sign in (1, -1):
                    for roll in (0, 180):
                        yield side, pitch, heading, roll, sign


def pours(hands: Hands, scene, plan, *, beside=False) -> None:
    """Take the bottle, pour into the mugs of ``plan`` ((mug, level), ...), and put it back."""
    mugs = [mug for mug, _ in plan]

    def attempt(twin: Hands, way) -> None:
        bottle = Bottle(twin, scene, *way)
        bottle.take()
        if beside:
            bottle.beside(mugs[0])
        for mug, line in plan:
            bottle.pour(mug, line)
        bottle.back()

    def options():
        """Those that keep clear of the other mug first, the tight ones after that, widest first."""
        tight = []
        for way in ways(hands, scene, mugs):
            bottle = Bottle(hands, scene, *way)
            room = bottle.room(mugs)
            if room < ROOM:
                tight.append((-room, way))
            elif bottle.can(mugs):
                yield partial(attempt, way=way)
        for _, way in sorted(tight):
            if Bottle(hands, scene, *way).can(mugs):
                yield partial(attempt, way=way)

    if not hands.first_clean(scene, options(), tries=TRIES):
        raise Unreachable("no hand can hold the bottle and tip it over the mugs")


# Solids -----------------------------------------------------------------------------------------------------


def from_above(item):
    for pitch in (90, 80, 70):
        for closing in (0, 90, 180, 270):
            rotation = arm.down(item.yaw + closing) if pitch == 90 else arm.hand(pitch, item.yaw + closing)
            yield Grip(
                np.array([0.0, 0.0, item.size[2] - HOLD + 0.0126]), about_z(-item.yaw) @ rotation, item.size[0] + SPARE
            )


def move_solid(hands: Hands, scene, name: str, goal) -> None:
    """Pick a solid up and let go of it at ``goal`` (underside)."""
    position, quaternion = hands.pose(name)
    yaw, options = yaw_of(quaternion), list(from_above(scene[name]))
    sides = ("left", "right") if position[0] + goal[0] < 0 else ("right", "left")

    def carry(twin: Hands, side, grip, turn) -> None:
        twin.make_way(side, position, goal)
        twin.take(side, name, grip, above=0.08)
        twin.up(side, 0.20)
        twin.put(side, goal, yaw + turn, over=0.20, drop=0.0)
        twin.up(side, 0.20)

    def attempts():
        for turn in (0, 30, -30, 60, -60, 90, -90):
            for grip in options:
                for side in sides:
                    if choose((side,), ((position, yaw), (goal, yaw + turn)), (grip,)):
                        yield partial(carry, side=side, grip=grip, turn=turn)

    if not hands.first_clean(scene, attempts(), tries=TRIES):
        raise Unreachable(f"{name} cannot be taken to {np.round(goal, 2).tolist()}")


def put_in(hands: Hands, scene, name: str, mug: str) -> None:
    """The fingers do not fit into the mug beside a solid: let go with their tips at the rim."""
    position, quaternion = hands.pose(mug)
    middle = position[:2] + about_z(yaw_of(quaternion))[:2, :2] @ layouts.MUG_AXIS
    move_solid(hands, scene, name, np.array([*middle, RIM + 0.004 + HOLD - scene[name].size[2]]))
    hands.wait(0.6)


def finish(hands: Hands) -> None:
    for side in ("left", "right"):
        hands.home(side)


# Executions -------------------------------------------------------------------------------------------------

LINE = layouts.LINE


def water_then(hands: Hands, scene, *, first="mug_a", second="mug_b", solid="cube") -> None:
    pours(hands, scene, ((first, LINE), (second, LINE)))
    if solid:
        put_in(hands, scene, solid, second)
    finish(hands)


def cube_before(hands: Hands, scene, *, into="mug_a") -> None:
    put_in(hands, scene, "cube", into)
    pours(hands, scene, (("mug_a", LINE), ("mug_b", LINE)))
    finish(hands)


def levels_out(hands: Hands, scene) -> None:
    """A little into each mug in turn, then two solids, then the last drops into both."""
    pours(hands, scene, (("mug_a", 0.018), ("mug_b", 0.018), ("mug_a", 0.025)))
    put_in(hands, scene, "small_cube", "mug_a")
    put_in(hands, scene, "cube", "mug_b")
    pours(hands, scene, (("mug_a", LINE), ("mug_b", LINE)))
    finish(hands)


def pours_beside(hands: Hands, scene) -> None:
    pours(hands, scene, (("mug_a", LINE), ("mug_b", LINE)), beside=True)
    put_in(hands, scene, "cube", "mug_b")
    finish(hands)


def even_split(hands: Hands, scene) -> None:
    pours(hands, scene, (("mug_a", layouts.LIQUID_LEVEL / 2), ("mug_b", LINE)))
    finish(hands)


ACTS = {
    "water_then_cube": water_then,
    "other_mug_first": partial(water_then, first="mug_b", second="mug_a"),
    "cube_before": cube_before,
    "cube_before_in_second": partial(cube_before, into="mug_b"),
    "only_water": partial(water_then, solid=None),
    "even_split": even_split,
    "small_cube": partial(water_then, solid="small_cube"),
    "post": partial(water_then, solid="post"),
    "levels_out": levels_out,
    "pours_beside": pours_beside,
}
