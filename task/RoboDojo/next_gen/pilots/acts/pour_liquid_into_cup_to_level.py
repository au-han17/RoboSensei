"""Robot motion for the pour pilot.

One hand holds the bottle round its body, pointing level, and rolls to tip it. The lip stays just above the rim of the
mug, short of its middle, because the water shoots forward. The script watches the level through the glass, as a robot
would: it tips further while the water rises too slowly and less when it rises fast, and stops at the line. Which blocks go
in is decided by what it sees then: how much is missing in the mugs once the bottle has run dry.

The neck is no place to hold it: it is slightly conical, so the pads touch it in one ring, and with the weight 10 cm below
that the bottle swings between the fingers. Round the body the fingers are at the height of the centre of mass. The hand is
placed by how the bottle really sits in it. Blocks are let go just above the rim of a mug: the fingers do not fit into it
beside a block, and the rim widens inwards, so that the block slides in.
"""

from __future__ import annotations

from functools import partial
from itertools import product
import math

import numpy as np

from task.RoboDojo.next_gen.pilots import arm, layouts
from task.RoboDojo.next_gen.pilots.layouts import pour_liquid_into_cup_to_level as pour
from task.RoboDojo.next_gen.pilots.moves import SPARE, Grip, Hands, Unreachable, about_z, choose, rotation_of, yaw_of
from task.RoboDojo.next_gen.pilots.strategies import pour_liquid_into_cup_to_level as plays

BODY, MOUTH = 0.062, 0.2616  # height of the fingers and of the mouth above the bottle's underside
ROUND = 0.078  # width of the body there
DEEP = 0.013  # how far the bottle's axis is inside the fingers, behind the middle of the pads
LEVEL = 0.095  # lowest place of a hand that is rolled on its side: its palm is 17 cm wide
LIP = 0.0154  # radius of the mouth, outside
SHOULDER = 0.155  # height at which the bottle has narrowed to its neck
RIM = layouts.MUG_FLOOR + layouts.MUG_DEPTH  # height of a mug
LIP_ABOVE, LIP_SHORT = 0.012, 0.018  # of the lip: above the rim, and short of the middle of the mug
SPOT = 0.03  # height of the lip above the table when the bottle is emptied onto it
READY, LAST = 72.0, 152.0  # degrees at which the bottle does not run yet, and at which nothing stays in its shoulder
BESIDE = (0.055, 0.05, -0.07, -0.06)  # of the middle of the mug, or past it, when it pours beside by accident
# For the hand and the forearm to leave: a grazed mug falls over, and a hand that turns with the bottle dips.
WARY = {"mug_a": 0.008, "mug_b": 0.008, "table": 0.01}
ROOM = 0.012  # to leave between the bottle and the mug it does not pour into
CARRIED = 0.13  # height of the bottle's underside on the way: a rolled hand reaches 8 cm down from its middle
HOLD = 0.014  # how far the fingers overlap a block at most; their tips stay 2 mm above the table
FALLS = 0.002  # height above the rim from which a block falls into a mug
OVER_BOTTLE = 0.34  # height of the fingertips at which a block passes over the standing bottle
GENTLE = 0.5
IN_THE_AIR = 10  # commands: so much of the present flow still arrives in the mug after the bottle is turned back
RUNS_ON = 7  # commands: so much of it still leaves the bottle
TRIES = 48
SETS = layouts.BLOCK_SETS
# To pour from one mug into the other: the lip higher above the rim, since the side of the mug leans over it while it is
# tipped by so little, and higher still where the handle points that way; past the bottle on the robot's side of it.
CUP_BODY, CUP_ABOVE, CUP_READY, CUP_LAST, IN_FRONT = 0.052, (0.045, 0.080), 20.0, 60.0, -0.17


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


def is_mug(target) -> bool:
    return isinstance(target, str)


class Bottle:
    """Which hand holds the bottle, how, and towards which side it tips. A target is the name of a mug, or a spot on the
    table (x, y)."""

    name, body, mouth, wide, lip = "bottle", BODY, MOUTH, ROUND, LIP
    above_the_rim, ready = LIP_ABOVE, READY

    def __init__(self, hands: Hands, scene, side: str, pitch: float, heading: float, roll: float, sign: int):
        self.hands, self.scene, self.side = hands, scene, side
        self.facing = arm.hand(pitch, heading, roll)  # of the hand while the bottle stands
        ahead = math.radians(heading)
        self.towards = sign * np.array([math.cos(ahead), math.sin(ahead), 0.0])  # to the hand's right or left
        self.about = np.cross([0.0, 0.0, 1.0], self.towards)
        self.before = 0.0  # how far the lip stays away from the mug
        # The bottle in the hand: its underside from the fingertips, and the direction it points in.
        self.sits = self.facing.T @ (0.0, 0.0, -self.body) - (DEEP, 0.0, 0.0), self.facing.T @ (0.0, 0.0, 1.0)

    def foot(self) -> tuple[np.ndarray, np.ndarray]:
        """The middle of its underside, and its rotation."""
        position, quaternion = self.hands.pose(self.name)
        return position, rotation_of(quaternion)

    def look(self, share: float = 1.0) -> None:
        """See how the bottle sits in the hand now; ``share`` is the weight of this look against earlier ones."""
        tip, facing = self.hands.tip(self.side)
        position, turned = self.foot()
        now = facing.T @ (position - tip), facing.T @ turned[:, 2]
        offset, points = (share * new + (1 - share) * old for new, old in zip(now, self.sits, strict=True))
        self.sits = offset, points / np.linalg.norm(points)

    def middle(self, target) -> np.ndarray:
        if not is_mug(target):
            return np.asarray(target, dtype=float)
        position, quaternion = self.hands.pose(target)
        return position[:2] + about_z(yaw_of(quaternion))[:2, :2] @ layouts.MUG_AXIS

    def bottle(self, target, axis: np.ndarray) -> np.ndarray:
        """Where the underside of the bottle is when it points along ``axis`` with its lip over the target."""
        level = axis[:2] if np.hypot(*axis[:2]) > 0.2 else self.towards[:2]
        towards, up = np.array([*level / np.hypot(*level), 0.0]), np.array([0.0, 0.0, 1.0])
        lowest = axis[2] * towards - math.hypot(*axis[:2]) * up  # from the middle of the mouth to its lowest point
        height = RIM + self.above_the_rim if is_mug(target) else SPOT
        lip = np.array([*self.middle(target), height]) - (LIP_SHORT + self.before) * towards
        underside = lip - self.lip * lowest - self.mouth * axis
        return underside + max(0.0, LEVEL - underside[2] - self.body * axis[2]) * up

    def pose(self, target, tilt: float) -> tuple[np.ndarray, np.ndarray]:
        """The hand's pose that tips the bottle over the target. The hand only rolls: if the bottle has swung in the
        fingers, the hand goes elsewhere but does not turn after it. The line through the fingertips is upright
        then, and the bottle has no reason to swing further."""
        offset, points = self.sits
        facing = upwards(self.about, tilt) @ self.facing
        return self.bottle(target, facing @ points) - facing @ offset, facing

    def standing(self, underside: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """The hand's pose that holds the bottle upright there, however it hangs in the fingers."""
        offset, points = self.sits
        facing = turning(self.facing @ points, np.array([0.0, 0.0, 1.0])) @ self.facing
        return underside - facing @ offset, facing

    def room(self, targets) -> float:
        """Between the bottle and the mugs it does not pour into, at the narrowest."""
        least, width = math.inf, self.scene["bottle"].size[0] / 2
        for target in targets:
            for other in {"mug_a", "mug_b"} - {target if is_mug(target) else None}:
                for tilt in (READY, 80, 90, 100, 110):
                    axis = upwards(self.about, tilt) @ self.facing @ self.sits[1]
                    underside = self.bottle(target, axis)
                    for along in np.arange(0, MOUTH, 0.01):
                        radius = width if along < SHOULDER else LIP
                        point = underside + along * axis
                        if point[2] - radius * math.sin(math.radians(tilt)) < RIM + 0.005:
                            apart = np.hypot(*(point[:2] - self.middle(other)))
                            least = min(least, apart - radius - layouts.MUG_OUTER)
        return least

    def above(self, target) -> np.ndarray:
        """The hand's place before and after a pour, high enough to pass over everything."""
        point, _ = self.pose(target, self.ready)
        return np.array([*point[:2], CARRIED + self.body])

    def over(self, target) -> None:
        """Bring the bottle over the target, tip it there as far as it can go without running, and lower it."""
        hands, side = self.hands, self.side
        hands.line(side, self.above(target), self.facing)
        self.look()
        hands.line(side, self.above(target), self.pose(target, self.ready)[1], speed=0.15)
        hands.wait(0.3)
        self.look()
        hands.line(side, *self.pose(target, self.ready), speed=0.15)
        hands.wait(0.2)
        self.look()

    def away(self, target) -> None:
        """Up from the target first and upright only then: the bottle's other end may be over the other mug."""
        hands, side = self.hands, self.side
        hands.line(side, self.above(target), self.pose(target, self.ready)[1], speed=0.2)
        hands.line(side, self.above(target), self.facing, speed=0.2)

    def misses(self, mug: str) -> float | None:
        """How far from the middle of the mug the arm can tip a full bottle until it runs."""
        for before in BESIDE:
            self.before = before
            able = self.can([mug], last=120)
            self.before = 0.0
            if able:
                return before
        return None

    def can(self, targets, last: float = LAST) -> bool:
        """Whether the arm gets to the bottle and over the targets, and tips it all the way: 15 degrees at a time first,
        then 1, as there are bands of a few degrees that it cannot pass."""
        return self._can(targets, last, 15) and self._can(targets, last, 1)

    def _can(self, targets, last: float, step: float) -> bool:
        joints = arm.inverse(self.side, self.foot()[0] - self.facing @ self.sits[0], self.facing)
        if joints is None:
            return False
        for target in targets:
            near = arm.inverse(self.side, self.above(target), self.facing, joints)
            for tilt in np.arange(0, last + 1, step):
                point, facing = self.pose(target, max(tilt, 30))
                if near is None:
                    return False
                near = arm.inverse(self.side, point, facing, near)
            if near is None:
                return False
        return True

    # Motion -------------------------------------------------------------------------------------------------

    def take(self, axis=(0.0, 0.0)) -> None:
        hands, (_, quaternion) = self.hands, self.hands.pose(self.name)
        turned = about_z(-yaw_of(quaternion)) @ self.facing
        grip = Grip(np.array([*axis, self.body]) + DEEP * turned[:, 0], turned, self.wide + SPARE)
        hands.make_way(self.side, *(hands.pose(name)[0] for name in ("bottle", "mug_a", "mug_b")))
        hands.pace = GENTLE
        hands.take(self.side, self.name, grip, above=0.11, over=0.27)
        hands.up(self.side, CARRIED + self.body)

    def tip(self, target, tilt: float) -> bool:
        """Tip the bottle by ``tilt``, unless the arm cannot; it stays where it is then."""
        self.look(0.15)
        point, facing = self.pose(target, tilt)
        goal = arm.inverse(self.side, point, facing, self.hands.joints[self.side])
        if goal is None:
            self.hands.send()
            return False
        self.hands._to(self.side, goal)
        return True

    def upright(self, target, tilt: float) -> None:
        """Back from this tilt to where nothing runs."""
        while tilt > self.ready:
            tilt = max(self.ready, tilt - 4)
            self.tip(target, tilt)

    def pour(self, mug: str, line: float, most: float = 0.45) -> bool:
        """Pour until the water stands at ``line``; False if the bottle ran dry before. ``most`` is the fastest
        rise that is allowed, in millimetres per command."""
        hands, aim = self.hands, 1000 * line
        self.over(mug)
        tilt, rate, seen = READY, 0.0, 1000 * hands.level(mug)
        idle, last = 0, LAST
        while True:
            missing = aim - seen
            if missing - IN_THE_AIR * rate < 0.2:
                resting = max(READY, tilt - 35)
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
            tilt = float(np.clip(tilt + np.clip(1.2 * (want - rate), -1.5, faster), READY, last))
            if not self.tip(mug, tilt):
                last = tilt = tilt - 1.0
            now = 1000 * hands.level(mug)
            rate, seen = 0.8 * rate + 0.2 * (now - seen), now
            idle = idle + 1 if tilt >= last - 0.1 and abs(rate) < 0.03 else 0
            if idle > 15:
                dry = True
                break
        self.upright(mug, tilt)
        self.away(mug)
        return not dry

    def tip_out(self, spot, share: float) -> None:
        """Empty the bottle onto the table, until ``share`` of all the water lies there or it has run dry."""
        hands, before, tilt, still = self.hands, self.hands.spilled(), READY, 0
        self.over(spot)
        while still < 30 and hands.spilled() - before < share:
            tilt = min(LAST, tilt + (0.8 if tilt < 95 else 0.4))
            left = hands.left()
            if not self.tip(spot, tilt):
                tilt -= 0.4
            still = still + 1 if tilt >= LAST - 0.1 and abs(hands.left() - left) < 1e-4 else 0
        self.upright(spot, tilt)
        hands.wait(0.4)
        self.away(spot)

    def beside(self, mug: str, share: float) -> None:
        """Start to pour too early, so that this share of the water lands on the table before the mug. Slowly: a tenth of
        it is a degree, and what is on its way out of the neck cannot be called back."""
        hands, self.before = self.hands, self.misses(mug)
        self.over(mug)
        tilt, rate, left = READY, 0.0, hands.left()
        enough = left - share
        while tilt < LAST and left - RUNS_ON * rate > enough and self.tip(mug, tilt):
            tilt += 1.0 if tilt < 90 else 0.3 if tilt < 96 else 0.05
            now = hands.left()
            rate, left = 0.8 * rate + 0.2 * (left - now), now
        self.upright(mug, tilt)
        hands.wait(0.4)
        self.away(mug)
        self.before = 0.0

    def back(self) -> None:
        spot, up = np.array(self.scene["bottle"].pos, dtype=float), np.array([0.0, 0.0, 1.0])
        self.look()
        self.hands.swing(self.side, *self.standing(spot + 0.05 * up), over=CARRIED + BODY)
        self.down(spot)

    def down(self, spot: np.ndarray) -> None:
        """From just above its place onto it, and let go."""
        hands, side, up = self.hands, self.side, np.array([0.0, 0.0, 1.0])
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


class Cup(Bottle):
    """A mug in the hand, to pour what is too much in it into the other one. How far it is tipped decides what stays in. It
    tips forwards, away from the palm: a finger on the side where the water leaves would run into the other mug."""

    body, mouth, wide, lip = CUP_BODY, RIM, 2 * layouts.MUG_OUTER, layouts.MUG_OUTER
    ready = CUP_READY

    def __init__(self, hands: Hands, scene, name: str, above: float, *way):
        self.name, self.above_the_rim = name, above
        super().__init__(hands, scene, *way)
        self.towards = np.array([-self.towards[1], self.towards[0], 0.0])  # where the hand points
        self.about = np.cross([0.0, 0.0, 1.0], self.towards)
        self.stood = self.foot()[0]

    def foot(self) -> tuple[np.ndarray, np.ndarray]:
        position, quaternion = self.hands.pose(self.name)
        turned = rotation_of(quaternion)
        return position + turned @ (*layouts.MUG_AXIS, 0.0), turned

    def leans(self) -> float:
        """How far the mug itself is tipped: it may have swung in the fingers."""
        return math.degrees(math.acos(np.clip(self.foot()[1][2, 2], -1.0, 1.0)))

    def past_the_bottle(self, *ends) -> None:
        """Upright from one side of the table to the other, on the robot's side of the bottle."""
        for x in ends:
            self.look()
            self.hands.line(self.side, *self.standing(np.array([x, IN_FRONT, CARRIED])))

    def pour_over(self, target: str, line: float) -> None:
        """Into the other mug until the water stands at ``line`` in this one."""
        hands = self.hands
        self.take(layouts.MUG_AXIS)
        self.past_the_bottle(self.stood[0], self.above(target)[0])
        self.over(target)
        tilt, enough = self.ready, math.degrees(math.atan2(layouts.MUG_DEPTH - line, layouts.MUG_RADIUS)) - 0.5
        while tilt < CUP_LAST and (self.leans() < enough or hands.level(self.name) > line + 0.0002):
            tilt += 0.5 if self.leans() < enough - 6 else 0.2
            if not self.tip(target, tilt):
                raise Unreachable(f"{self.side} hand cannot tip the mug by {tilt:.0f} degrees")
        self.upright(target, tilt)
        self.away(target)
        self.past_the_bottle(self.above(target)[0], self.stood[0])
        self.look()
        hands.line(self.side, *self.standing(self.stood + np.array([0.0, 0.0, 0.05])))
        self.down(self.stood)


def ways(hands: Hands, name: str = "bottle"):
    """Every way of holding the bottle, or a mug, that may let the arm get everywhere it has to. A hand that points level
    comes first: in one that points down by 25 degrees the bottle swings when it is tipped, by 1 to 3 cm at its mouth."""
    x = hands.pose(name)[0][0]
    for pitch, side in product((0, 12, 25), ("right", "left") if x > 0 else ("left", "right")):
        for heading in (80, -80, 70, -70, 60, -60, 90, -90, 50, -50, 40, -40, 30, -30, 20, -20, 0):
            for sign in (1, -1):
                for roll in (0, 180):
                    yield side, pitch, heading, roll, sign


def table_spots(hands: Hands, scene) -> list[tuple[float, float]]:
    """Free places on the table for the last of the water, those nearest to the second mug first."""
    taken = [(hands.pose(name)[0][:2], 0.16 if "mug" in name else 0.10) for name in scene if name != "bottle"]
    taken += [(np.asarray(scene["bottle"].pos[:2]), 0.08)]
    spots = [(x, y) for x in np.arange(-0.20, 0.21, 0.05) for y in np.arange(-0.10, 0.21, 0.05)]
    free = [spot for spot in spots if all(np.hypot(*(spot - place)) > room for place, room in taken)]
    near = hands.pose("mug_b")[0][:2]
    return sorted(free, key=lambda spot: np.hypot(*(spot - near)))


def pours(hands: Hands, scene, plan, *, beside=0.0) -> None:
    """Take the bottle, pour into the targets of ``plan`` ((target, level or share), ...), and put it back. ``beside`` is
    the share of the water that lands on the table before the first of them."""
    targets = [target for target, _ in plan]

    def attempt(twin: Hands, way) -> None:
        bottle = Bottle(twin, scene, *way)
        bottle.take()
        if beside:
            bottle.beside(targets[0], beside)
        for target, amount in plan:
            if is_mug(target):
                bottle.pour(target, amount)
            else:
                bottle.tip_out(target, amount)
        bottle.back()

    def options():
        """Those that keep clear of the other mug first, the tight ones after that, widest first."""
        tight = []
        for way in ways(hands):
            bottle = Bottle(hands, scene, *way)
            if beside and bottle.misses(targets[0]) is None:
                continue
            room = bottle.room(targets)
            if room < ROOM:
                tight.append((-room, way))
            elif bottle.can(targets):
                yield partial(attempt, way=way)
        for _, way in sorted(tight):
            if Bottle(hands, scene, *way).can(targets):
                yield partial(attempt, way=way)

    if not hands.first_clean(scene, options(), tries=TRIES, wary=WARY):
        raise Unreachable("no hand can hold the bottle and tip it over the mugs")


def pours_over(hands: Hands, scene, source: str, target: str, line: float) -> None:
    """Take a mug, pour into the other one what stands above ``line`` in it, and put it back."""

    def attempts():
        for above, way in product(CUP_ABOVE, ways(hands, source)):
            if way[-1] == 1 and Cup(hands, scene, source, above, *way).can([target], last=50):
                yield lambda twin, above=above, way=way: Cup(twin, scene, source, above, *way).pour_over(target, line)

    if not hands.first_clean(scene, attempts(), tries=2 * TRIES, wary=WARY):
        raise Unreachable(f"no hand can pour from {source} into {target}")


def pours_onto_the_table(hands: Hands, scene, plan, share: float) -> None:
    """The same, and then ``share`` of the water onto a free place on the table: the first one that an arm gets to."""
    for spot in table_spots(hands, scene):
        try:
            return pours(hands, scene, [*plan, (spot, share)])
        except Unreachable:
            continue
    raise Unreachable("no hand can empty the bottle onto the table")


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

    def carry(twin: Hands, side, grip, turn, over, first_home, high) -> None:
        twin.make_way(side, position, goal)
        if first_home:
            twin.home(side)
        twin.take(side, name, grip, above=0.08, over=over)
        twin.up(side, high)
        twin.put(side, goal, yaw + turn, over=high, drop=0.0)
        twin.up(side, high)
        twin.home(side)

    def attempts():
        """Straight to the block and to the mug first; if the bottle is in the way every time, past it from home, or over
        it."""
        for over, first_home, high in (
            (0.0, False, 0.20),
            (0.0, True, 0.20),
            (0.0, False, OVER_BOTTLE),
            (OVER_BOTTLE, True, OVER_BOTTLE),
        ):
            for turn in (0, 30, -30, 60, -60, 90, -90):
                for grip in options:
                    for side in sides:
                        if choose((side,), ((position, yaw), (goal, yaw + turn)), (grip,)):
                            yield partial(
                                carry, side=side, grip=grip, turn=turn, over=over, first_home=first_home, high=high
                            )

    if not hands.first_clean(scene, attempts(), tries=1000):  # beside the standing bottle few of them are clean
        raise Unreachable(f"{name} cannot be taken to {np.round(goal, 2).tolist()}")


def put_in(hands: Hands, scene, names, mug: str) -> None:
    for name in names:
        position, quaternion = hands.pose(mug)
        middle = position[:2] + about_z(yaw_of(quaternion))[:2, :2] @ layouts.MUG_AXIS
        move_block(hands, scene, name, np.array([*middle, RIM + FALLS]))
        hands.wait(0.6)


# What is seen and what follows from it --------------------------------------------------------------------


def closest(hands: Hands, scene, mug: str) -> tuple[str, ...]:
    """The blocks that leave the least miss at both lines when they go into ``mug``, seen from where the water stands now."""
    line, other = layouts.line_of(scene), "mug_b" if mug == "mug_a" else "mug_a"
    kept = abs(hands.level(other) - line)
    now = hands.level(mug)
    off = {name: kept + abs(now + pour.SUMS[name] - line) for name in SETS}
    return SETS[min(off, key=lambda name: (round(off[name], 4), len(SETS[name])))]


def all_of_it(scene) -> float:
    """A level that is never reached: pour until the bottle is empty."""
    return layouts.water_of(scene)


def finish(hands: Hands) -> None:
    for side in ("left", "right"):
        hands.home(side)


def looks(hands: Hands) -> None:
    """Both hands go back to where they started: from there each wrist camera shows one mug, with the water and the line."""
    finish(hands)
    hands.wait(3.0)


# Executions -------------------------------------------------------------------------------------------------


def fills(hands: Hands, scene, *, first="mug_a", second="mug_b", blocks=None, into=None, late=0.0, beside=0.0) -> None:
    """One mug to the line, or ``late`` metres above it, all the rest into the other, then the blocks: those that come
    closest, or the set ``blocks``, or what a habit picks."""
    line = layouts.line_of(scene) + late
    pours(hands, scene, ((first, line), (second, all_of_it(scene))), beside=beside)
    looks(hands)
    if blocks is None:
        names = closest(hands, scene, into or second)
    elif blocks == "for what is left":
        now = layouts.misses(scene, hands.spilled() * layouts.water_of(scene))
        names = SETS[min(now, key=lambda name: (round(now[name], 6), len(SETS[name])))]
    else:
        names = SETS[blocks(scene) if callable(blocks) else blocks]
    put_in(hands, scene, names, into or second)
    finish(hands)


def mends_the_first_mug(hands: Hands, scene, *, late=0.006) -> None:
    """The first mug has come out too high. Pours what is too much there into the other one, then the blocks go in."""
    line = layouts.line_of(scene)
    pours(hands, scene, (("mug_a", line + late), ("mug_b", all_of_it(scene))))
    looks(hands)
    pours_over(hands, scene, "mug_a", "mug_b", line)
    looks(hands)
    put_in(hands, scene, closest(hands, scene, "mug_b"), "mug_b")
    finish(hands)


def even_share(hands: Hands, scene) -> None:
    """The first mug is stopped where half of the final miss is left, so both end equally far off."""
    names = SETS[plays.best(scene)]
    line = (layouts.water_of(scene) + pour.SUMS[plays.best(scene)]) / 2
    pours(hands, scene, (("mug_a", line), ("mug_b", all_of_it(scene))))
    put_in(hands, scene, names, "mug_b")
    finish(hands)


def shares_blocks(hands: Hands, scene, *, blocks=None) -> None:
    """The blocks go in before the water: by luck, or because the robot remembers the attempt before."""
    chosen = blocks or plays.best(scene)
    names = SETS[chosen]
    alone = names[2:] if len(names) == 3 else names
    put_in(hands, scene, alone, "mug_a")
    put_in(hands, scene, [name for name in names if name not in alone], "mug_b")
    line = (layouts.water_of(scene) + pour.SUMS[chosen]) / 2
    pours(hands, scene, (("mug_a", line), ("mug_b", all_of_it(scene))))
    finish(hands)


def blocks_in_both(hands: Hands, scene) -> None:
    """Leaves room in both mugs and puts blocks into both."""
    names = SETS[plays.best(scene)]
    first, second = names[-1:], names[:-1]
    level = (layouts.water_of(scene) + pour.SUMS[plays.best(scene)]) / 2 - sum(pour.RAISES[name] for name in first)
    pours(hands, scene, (("mug_a", level), ("mug_b", all_of_it(scene))))
    put_in(hands, scene, first, "mug_a")
    put_in(hands, scene, second, "mug_b")
    finish(hands)


def half_and_half(hands: Hands, scene) -> None:
    """Half of the water into each mug, before anything is known; then the blocks that do best there."""
    pours(hands, scene, (("mug_a", layouts.water_of(scene) / 2), ("mug_b", all_of_it(scene))))
    _, here, there = plays.halves(scene)
    put_in(hands, scene, here, "mug_a")
    put_in(hands, scene, there, "mug_b")
    finish(hands)


def rest_in_the_bottle(hands: Hands, scene, *, out=0.0) -> None:
    """One block more than is best, and stops at both lines: the rest stays in the bottle, or part of it goes onto the
    table."""
    line = layouts.line_of(scene)
    pours(hands, scene, (("mug_a", line),))
    put_in(hands, scene, SETS[plays.step_more(scene)], "mug_b")
    if out:
        pours_onto_the_table(hands, scene, (("mug_b", line),), out)
    else:
        pours(hands, scene, (("mug_b", line),))
    finish(hands)


def tips_out_the_surplus(hands: Hands, scene) -> None:
    """The best blocks, both mugs exactly to the line, and the rest onto the table."""
    line = layouts.line_of(scene)
    pours(hands, scene, (("mug_a", line),))
    put_in(hands, scene, SETS[plays.best(scene)], "mug_b")
    pours_onto_the_table(hands, scene, (("mug_b", line),), 1.0)
    finish(hands)


def one_mug_only(hands: Hands, scene) -> None:
    pours(hands, scene, (("mug_a", layouts.line_of(scene)),))
    finish(hands)


def again(hands: Hands, scene, *, before, after) -> None:
    """One attempt, a reset of the scene, and another one."""
    before(hands, scene)
    hands.reset_scene()
    after(hands, scene)


tries = partial(fills, blocks=plays.next_best)  # the next best blocks first
ACTS = {  # the names of the cases in strategies/; blocks lifted to learn what they are, and a hand that stays out, are on paper only
    "tries_and_resets": partial(again, before=tries, after=fills),
    "water_then_blocks": fills,
    "looks_then_resets": partial(again, before=partial(fills, blocks="nothing"), after=shares_blocks),
    "other_mug_first": partial(fills, first="mug_b", second="mug_a"),
    "even_share": even_share,
    "blocks_in_both": blocks_in_both,
    "mends_the_first_mug": mends_the_first_mug,
    "first_mug_2_mm_off": partial(fills, late=0.002),
    "spills_one_percent": partial(fills, beside=0.01),
    "spills_3_and_makes_up": partial(fills, beside=0.03, blocks="for what is left"),
    "tips_out_the_surplus": partial(again, before=partial(fills, blocks="nothing"), after=tips_out_the_surplus),
    "lucky_guess": shares_blocks,
    "only_water": partial(fills, blocks="nothing"),
    "never_over": partial(fills, blocks=plays.never_over),
    "until_reached": partial(fills, blocks=plays.until_reached),
    "by_height": partial(fills, blocks=plays.by_height),
    "next_best": tries,
    "both_small": partial(fills, blocks="two_small"),
    "the_big_one": partial(fills, blocks="one_big"),
    "everything": partial(fills, blocks="all_three"),
    "half_and_half": half_and_half,
    "rest_in_the_bottle": rest_in_the_bottle,
    "tips_the_rest_out": partial(rest_in_the_bottle, out=0.04),
    "wrong_guess": partial(shares_blocks, blocks="one_big"),
    "same_mistake_twice": partial(again, before=tries, after=tries),
    "first_mug_6_mm_over": partial(fills, late=0.006, blocks=plays.best),
    "into_the_full_mug": partial(fills, into="mug_a", blocks=plays.best),
    "pours_10_percent_beside": partial(fills, beside=0.10, blocks=plays.best),
    "one_mug_only": one_mug_only,
}
REFERENCE = "tries_and_resets"  # the way in which the design means it to be done: a wrong try, a reset, the right one
