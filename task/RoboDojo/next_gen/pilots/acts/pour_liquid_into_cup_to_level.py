"""Robot motion for the pour pilot.

One hand holds the bottle round its body, pointing level, and rolls to tip it. The lip stays just above the rim of
the mug, short of its middle, because the water shoots forward. The script watches the level, as a robot would:
it tips further while the water rises too slowly and less when it rises fast, and stops at the line.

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

BODY, MOUTH = 0.055, 0.218  # height of the fingers and of the mouth above the bottle's underside
ROUND = 0.078  # width of the body there
DEEP = 0.013  # how far the bottle's axis is inside the fingers, behind the middle of the pads
LEVEL = 0.095  # lowest place of a hand that is rolled on its side: its palm is 17 cm wide
LIP = 0.0154  # radius of the mouth
RIM = 0.0762  # height of a mug
LIP_ABOVE, LIP_SHORT = 0.016, 0.008  # of the lip: above the rim, and short of the middle of the mug
READY, LAST = 72.0, 150.0  # degrees at which the bottle does not run yet, and at which it runs dry
BESIDE = 0.025  # share of the water on the table at which the bottle that pours beside a mug is tipped back
SHORT = (0.07, 0.06, -0.07, -0.06)  # of the middle of the mug, or past it, when it pours beside
# For the hand and the forearm to leave: a grazed mug falls over, and a hand that turns with the bottle dips.
WARY = {"mug_a": 0.008, "mug_b": 0.008, "table": 0.01}
ROOM = 0.012  # to leave between the bottle and the mug it does not pour into
CARRIED = 0.12  # height of the bottle's underside on the way: a rolled hand reaches 8 cm down from its middle
HOLD = 0.014  # how far the fingers overlap a solid
GENTLE = 0.5
CLOSE = 0.003  # of the line: near enough to leave it at that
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
        self.sits = self.facing.T @ (0.0, 0.0, -BODY) - (DEEP, 0.0, 0.0), self.facing.T @ (0.0, 0.0, 1.0)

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

    def bottle(self, mug: str, axis: np.ndarray) -> np.ndarray:
        """Where the underside of the bottle is when it points along ``axis`` with its lip over the mug."""
        level = axis[:2] if np.hypot(*axis[:2]) > 0.2 else self.towards[:2]
        towards, up = np.array([*level / np.hypot(*level), 0.0]), np.array([0.0, 0.0, 1.0])
        lowest = axis[2] * towards - math.hypot(*axis[:2]) * up  # from the middle of the mouth to its lowest point
        lip = np.array([*self.middle(mug), RIM + LIP_ABOVE]) - (LIP_SHORT + self.before) * towards
        underside = lip - LIP * lowest - MOUTH * axis
        return underside + max(0.0, LEVEL - underside[2] - BODY * axis[2]) * up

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
            for other in {"mug_a", "mug_b"} - {mug}:
                for tilt in (READY, 80, 90, 100, 110):
                    axis = upwards(self.about, tilt) @ self.facing @ self.sits[1]
                    underside = self.bottle(mug, axis)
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
        return np.array([*point[:2], CARRIED + BODY])

    def over(self, mug: str) -> None:
        """Bring the bottle over the mug, tip it there as far as it can go without running, and lower it."""
        hands, side = self.hands, self.side
        hands.line(side, self.above(mug), self.facing)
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

    def can(self, mugs, last: float = LAST) -> bool:
        """Whether the arm gets to the bottle and over the mugs, and tips it all the way: 15 degrees at a time first,
        then 1, as there are bands of a few degrees that it cannot pass."""
        return self._can(mugs, last, 15) and self._can(mugs, last, 1)

    def _can(self, mugs, last: float, step: float) -> bool:
        joints = arm.inverse(self.side, self.hands.pose("bottle")[0] - self.facing @ self.sits[0], self.facing)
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
        hands, (_, quaternion) = self.hands, self.hands.pose("bottle")
        turned = about_z(-yaw_of(quaternion)) @ self.facing
        grip = Grip(np.array([0, 0, BODY]) + DEEP * turned[:, 0], turned, ROUND + SPARE)
        hands.make_way(self.side, hands.pose("bottle")[0], *(hands.pose(m)[0] for m in ("mug_a", "mug_b")))
        hands.pace = GENTLE
        hands.take(self.side, "bottle", grip, above=0.11, over=0.22)
        hands.up(self.side, CARRIED + BODY)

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

    def crowded(self, mug: str) -> bool:
        """Whether a stone takes up half of the mug: around it the water rises twice as fast."""
        large = [n for n in layouts.SOLIDS if layouts.footprint(layouts.shape_of(self.scene[n])) > layouts.MUG_AREA / 2]
        return any(np.hypot(*(self.hands.pose(n)[0][:2] - self.middle(mug))) < layouts.MUG_RADIUS for n in large)

    def pour(self, mug: str, line: float, most: float = 0.45) -> bool:
        """Pour until the water stands at ``line``; False if the bottle ran dry before. ``most`` is the fastest
        rise that is allowed, in millimetres per command: at 1.0 up to 2.5% of the water splashed out of a dry mug.
        Beside a large stone it tips the bottle more slowly the second time and stops earlier, or the water ends up to
        4 mm over the line."""
        hands, again, crowded = self.hands, False, self.crowded(mug)
        self.over(mug)
        tilt, rate, seen = READY, 0.0, 1000 * hands.level(mug)
        # It stops 0.5 to 1 mm low, as what is in the air is hard to tell, and that would add up in the second mug.
        aim, idle, last = 1000 * line + 0.6, 0, LAST
        while True:
            missing = aim - seen
            # What is still in the air arrives within about eight commands; around a large stone it reads later.
            if missing - (14 if again else 8) * rate < 0.3:
                resting = max(READY, tilt - 35)
                while tilt > resting:
                    tilt = max(resting, tilt - 4)
                    self.tip(mug, tilt)
                hands.wait(0.8)
                seen, rate = 1000 * hands.level(mug), 0.0
                if aim - seen < 1.2:
                    dry = False
                    break
                tilt = min(last, tilt + 20)
                most, again = 0.25, crowded
            want = float(np.clip(0.08 * missing, 0.12, most))
            faster = 0.1 if again else 0.8 if tilt < 95 else 0.3  # near the point where it runs, a little at a time
            tilt = float(np.clip(tilt + np.clip(1.2 * (want - rate), -1.5, faster), READY, last))
            if not self.tip(mug, tilt):
                last = tilt = tilt - 1.0
            now = 1000 * hands.level(mug)
            rate, seen = 0.8 * rate + 0.2 * (now - seen), now
            idle = idle + 1 if tilt >= last - 0.1 and abs(rate) < 0.03 else 0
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
        hands, side, spot = self.hands, self.side, np.array(self.scene["bottle"].pos, dtype=float)
        up = np.array([0.0, 0.0, 1.0])
        self.look()
        hands.swing(side, *self.standing(spot + 0.05 * up), over=CARRIED + BODY)
        hands.wait(0.3)
        self.look()
        for _ in range(3):  # until it really stands there
            hands.line(side, *self.standing(spot + 0.002 * up), speed=0.12)
            hands.wait(0.12)
            if hands.pose("bottle")[0][2] < 0.004:
                break
            self.look()
        hands.release(side, leave=0.11)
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


# Solids -----------------------------------------------------------------------------------------------------


def from_above(item):
    for pitch in (90, 80, 70):
        for closing in (0, 90, 180, 270):
            rotation = arm.down(item.yaw + closing) if pitch == 90 else arm.hand(pitch, item.yaw + closing)
            yield Grip(
                np.array([0.0, 0.0, item.size[2] - HOLD + 0.0126]), about_z(-item.yaw) @ rotation, item.size[0] + SPARE
            )


def move_solid(hands: Hands, scene, name: str, goal) -> None:
    """Pick a solid up, let go of it at ``goal`` (underside) and go home, past the bottle if it stands on the way."""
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
        """Straight to the solid first; if the bottle is in the way every time, past it from home or above it."""
        for over, first_home in ((0.0, False), (0.0, True), (0.26, False), (0.26, True)):
            for turn in (0, 30, -30, 60, -60, 90, -90):
                for grip in options:
                    for side in sides:
                        if choose((side,), ((position, yaw), (goal, yaw + turn)), (grip,)):
                            yield partial(carry, side=side, grip=grip, turn=turn, over=over, first_home=first_home)

    if not hands.first_clean(scene, attempts(), tries=1000):  # beside the standing bottle few of them are clean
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


def named(scene, stone: str) -> str:
    """The solid of this scene that is the given stone."""
    return next(name for name in layouts.SOLIDS if layouts.stone_of(scene[name]) == stone)


def filler(hands: Hands, scene, mug: str) -> str | None:
    """The smallest solid that brings the water in ``mug`` to the line, seen from where it stands now."""
    line, water = layouts.line_of(scene), hands.level(mug)
    if line - water < CLOSE:
        return None
    sizes = {name: size for name, size in layouts.solids_of(scene).items() if layouts.goes_in(size)}
    lifts = {name: layouts.level_with(water, [size]) - line for name, size in sizes.items()}
    enough = [name for name in sizes if lifts[name] >= -CLOSE]
    return min(enough, key=lifts.get) if enough else max(lifts, key=lifts.get)


def water_then(hands: Hands, scene, *, first="mug_a", second="mug_b", stone="fits") -> None:
    line = layouts.line_of(scene)
    pours(hands, scene, ((first, line), (second, line)))
    solid = filler(hands, scene, second) if stone == "fits" else stone and named(scene, stone)
    if solid:
        put_in(hands, scene, solid, second)
    finish(hands)


def solid_before(hands: Hands, scene, *, into="mug_a", stone=None) -> None:
    line = layouts.line_of(scene)
    put_in(hands, scene, named(scene, stone) if stone else layouts.fitting(scene), into)
    pours(hands, scene, (("mug_a", line), ("mug_b", line)))
    finish(hands)


def displaced(scene, name: str) -> float:
    """How much a solid raises the water of a mug that ends at the line."""
    return layouts.pushed_aside(layouts.shape_of(scene[name]), layouts.line_of(scene)) / layouts.MUG_AREA


def solid_between(hands: Hands, scene, *, stone=None) -> None:
    line = layouts.line_of(scene)
    pours(hands, scene, (("mug_a", line),))
    put_in(hands, scene, named(scene, stone) if stone else layouts.fitting(scene), "mug_b")
    pours(hands, scene, (("mug_b", line),))
    finish(hands)


def leaves_room(hands: Hands, scene) -> None:
    line, solid = layouts.line_of(scene), layouts.fitting(scene)
    pours(hands, scene, (("mug_a", line - displaced(scene, solid)), ("mug_b", line)))
    put_in(hands, scene, solid, "mug_a")
    finish(hands)


def careful_start(hands: Hands, scene) -> None:
    """Half of the line into each mug first, to see how much the bottle holds, and then up to the line."""
    line, solid = layouts.line_of(scene), layouts.fitting(scene)
    pours(hands, scene, (("mug_a", line / 2), ("mug_b", line / 2), ("mug_a", line - displaced(scene, solid))))
    put_in(hands, scene, solid, "mug_a")
    pours(hands, scene, (("mug_b", line),))
    finish(hands)


def pours_beside(hands: Hands, scene) -> None:
    line = layouts.line_of(scene)
    pours(hands, scene, (("mug_a", line), ("mug_b", line)), beside=True)
    put_in(hands, scene, layouts.fitting(scene), "mug_b")
    finish(hands)


def shares(hands: Hands, scene, *, short: float, stones=()) -> None:
    """Stops the first mug ``short`` of the line, so that what is missing is split between the two."""
    line = layouts.line_of(scene)
    pours(hands, scene, (("mug_a", line - short), ("mug_b", line)))
    for stone, mug in zip(stones, ("mug_b", "mug_a"), strict=False):
        put_in(hands, scene, named(scene, stone), mug)
    finish(hands)


def even_split(hands: Hands, scene, stones=()) -> None:
    shares(hands, scene, short=layouts.line_of(scene) - layouts.water_of(scene) / 2, stones=stones)


def small_cube_and_shares(hands: Hands, scene) -> None:
    missing = layouts.lacks(scene, [layouts.STONES["small_cube"]])
    shares(hands, scene, short=missing / 2, stones=("small_cube",))


def empties_the_bottle(hands: Hands, scene) -> None:
    """Pours on over the second mug until nothing comes out."""
    pours(hands, scene, (("mug_a", layouts.line_of(scene)), ("mug_b", layouts.water_of(scene))))
    finish(hands)


ACTS = {  # the names of the cases in strategies/; a solid cannot be taken out of a mug with this hand ("swaps")
    "water_then_solid": water_then,
    "other_mug_first": partial(water_then, first="mug_b", second="mug_a"),
    "solid_before": solid_before,
    "solid_before_in_second": partial(solid_before, into="mug_b"),
    "solid_between": solid_between,
    "leaves_room": leaves_room,
    "careful_start": careful_start,
    "cylinder_before": partial(solid_before, into="mug_b", stone="cylinder"),
    "cylinder_for_nothing": partial(solid_before, into="mug_b", stone="cylinder"),
    "cylinder_between": partial(solid_between, stone="cylinder"),
    "splits_and_fills_both": partial(even_split, stones=("small_cube", "cylinder")),
    "empties_the_bottle": empties_the_bottle,
    "only_water": partial(water_then, stone=None),
    "even_split": even_split,
    "small_cube": partial(water_then, stone="small_cube"),
    "small_cube_and_shares": small_cube_and_shares,
    "cylinder": partial(water_then, stone="cylinder"),
    "too_wide": partial(water_then, stone="wide_cube"),
    "pours_beside": pours_beside,
}
