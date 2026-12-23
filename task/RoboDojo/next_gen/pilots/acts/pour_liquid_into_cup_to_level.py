"""Robot motion for the pour pilot.

One hand holds the bottle by the neck, pointing level, and rolls to tip it. The lip stays just above the rim of
the mug, short of its middle, because the water shoots forward. The script watches the level, as a robot would:
it tips further while the water rises too slowly and less when it rises fast, and stops at the line.
"""

from __future__ import annotations

from functools import partial
import math

import numpy as np

from task.RoboDojo.next_gen.pilots import arm, layouts
from task.RoboDojo.next_gen.pilots.moves import SPARE, Grip, Hands, Unreachable, about_z, choose, yaw_of

NECK, MOUTH = 0.152, 0.218  # height of the fingers and of the mouth above the bottle's underside
LIP = 0.0154  # radius of the mouth
RIM = 0.0762  # height of a mug
LIP_ABOVE, LIP_SHORT = 0.016, 0.008  # of the lip: above the rim, and short of the middle of the mug
READY, LAST = 72.0, 150.0  # degrees at which the bottle does not run yet, and at which it runs dry
BESIDE = 96.0  # how far the bottle tips when it pours beside the mug
CARRIED = 0.10  # height of the bottle's underside on the way
HOLD = 0.014  # how far the fingers overlap a solid
GENTLE = 0.5
TRIES = 48


def upwards(axis: np.ndarray, degrees: float) -> np.ndarray:
    x, y, z = axis
    k, angle = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]), math.radians(degrees)
    return np.eye(3) + math.sin(angle) * k + (1 - math.cos(angle)) * k @ k


class Bottle:
    """Which hand holds the bottle, how, and towards which side it tips."""

    def __init__(self, hands: Hands, scene, side: str, pitch: float, heading: float, roll: float, sign: int):
        self.hands, self.scene, self.side = hands, scene, side
        self.facing = arm.hand(pitch, heading, roll)  # of the hand while the bottle stands
        ahead = math.radians(heading)
        self.towards = sign * np.array([math.cos(ahead), math.sin(ahead), 0.0])  # to the hand's right or left
        self.about = np.cross([0.0, 0.0, 1.0], self.towards)
        self.before = 0.0  # how far the lip stays away from the mug

    def pose(self, mug: str, tilt: float) -> tuple[np.ndarray, np.ndarray]:
        """The hand's pose with the bottle tipped by ``tilt`` degrees and its lip over the mug, or before it."""
        angle, up = math.radians(tilt), np.array([0.0, 0.0, 1.0])
        axis = math.sin(angle) * self.towards + math.cos(angle) * up
        lowest = math.cos(angle) * self.towards - math.sin(angle) * up
        spot, _ = self.hands.pose(mug)
        middle = spot[:2] + about_z(yaw_of(self.hands.pose(mug)[1]))[:2, :2] @ layouts.MUG_AXIS
        lip = np.array([*middle, RIM + LIP_ABOVE]) - (LIP_SHORT + self.before) * self.towards
        mouth = lip - LIP * lowest
        return mouth - (MOUTH - NECK) * axis, upwards(self.about, tilt) @ self.facing

    def above(self, mug: str) -> np.ndarray:
        """The hand's place with the bottle upright beside the mug, high enough to pass over everything."""
        point, _ = self.pose(mug, READY)
        return np.array([*point[:2], CARRIED + NECK])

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
        point, facing = self.pose(mug, tilt)
        goal = arm.inverse(self.side, point, facing, self.hands.joints[self.side])
        if goal is None:
            raise Unreachable(f"{self.side} hand tipping the bottle by {tilt:.0f} degrees over {mug}")
        self.hands._to(self.side, goal)

    def pour(self, mug: str, line: float = layouts.LINE, most: float = 1.0) -> bool:
        """Pour until the water stands at ``line``; False if the bottle ran dry before. ``most`` is the fastest
        rise that is allowed, in millimetres per command."""
        hands, side = self.hands, self.side
        hands.line(side, self.above(mug), self.facing)
        hands.line(side, *self.pose(mug, READY), speed=0.15)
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
        hands.line(side, self.above(mug), self.facing, speed=0.2)
        return not dry

    def beside(self, mug: str) -> None:
        """Start to pour too early, so that a gush lands on the table before the mug."""
        hands, self.before = self.hands, 0.07
        hands.line(self.side, self.above(mug), self.facing)
        hands.line(self.side, *self.pose(mug, READY), speed=0.15)
        for tilt in (*np.arange(READY, BESIDE, 1.0), *np.arange(BESIDE, READY - 1, -4.0)):
            self.tip(mug, tilt)
        hands.wait(0.4)
        self.before = 0.0

    def back(self) -> None:
        item = self.scene["bottle"]
        self.hands.put(self.side, item.pos, yaw_of(self.hands.pose("bottle")[1]), over=CARRIED + NECK)
        self.hands.pace = 1.0
        self.hands.home(self.side)


def ways(hands: Hands, scene, mugs):
    """Every way of holding the bottle with which the arm gets everywhere it has to."""
    x = hands.pose("bottle")[0][0]
    for side in ("right", "left") if x > 0 else ("left", "right"):
        for pitch in (0, 12, 25):
            for heading in (0, 20, -20, 40, -40, 60, -60, 80, -80):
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

    options = (partial(attempt, way=way) for way in ways(hands, scene, mugs) if Bottle(hands, scene, *way).can(mugs))
    if not hands.first_clean(scene, options, tries=TRIES):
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
