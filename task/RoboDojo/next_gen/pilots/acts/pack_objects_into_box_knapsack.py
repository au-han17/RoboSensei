"""Robot motion for the pack pilot: items are taken across their narrow side and laid into the box side by side.

The box has its flaps in front and behind, higher than the walls on its left and right, and the hand is widest in the
direction in which it closes: 17 cm, 7.4 cm above the fingertips. So items point away from the robot in the box, and
the wide part of the hand passes above the low walls.
"""

from __future__ import annotations

from dataclasses import replace
from functools import partial
from itertools import islice, product

import numpy as np

from task.RoboDojo.next_gen.pilots import arm, layouts, packing
from task.RoboDojo.next_gen.pilots.layouts import pack_objects_into_box_knapsack as pack
from task.RoboDojo.next_gen.pilots.moves import (
    SIDES,
    SLOW,
    Grip,
    Hands,
    Paper,
    Unreachable,
    around,
    reaches,
    rotation_of,
    yaw_of,
)

OVER = 0.17  # the walls are 8 cm high and items hang up to 5 cm below the fingertips
FLOOR = pack.BOX_BASE
CLEAR = 0.10  # fingertips above this pass over the walls
SPARE_HEIGHT = 0.010  # by which a travelling item has to pass over everything in rehearsal
# And how much lower an end of it may hang. The shoe hung 6 to 16 degrees out of level in 19 carries, so its end was up to 2.6 cm
# lower than in rehearsal, and once it caught a flap, which reaches 14.9 cm up, and took the box along.
SAGS = {"toothbrush": 0.010, "shoe": 0.028, "power_bank": 0.020, "car": 0.015, "hammer": 0.015}
# What is heavy, or like a shoe has sloping sides, slips out of a fast hand. Held 6 mm beside its middle, the power bank swung
# by 35 degrees in a fast hand and slipped as well. The toy car slipped out 6 times in 23 carries, always at 0.5 m/s or more or
# while the hand turned fast.
PACE = {"shoe": 0.5, "car": 0.35, "hammer": 0.6, "power_bank": 0.5}
NEARER = (0.07, 0.12)  # how far an item is first drawn towards the arm that cannot lift it high enough where it lies
BESIDE = 0.19  # from the middle of the box to where an item is turned before it goes in over the low wall
ASIDE = (0.06, 0.10)  # how far an item that lies close to a flap is first taken to the side while it turns
OPENED = 0.003  # by which each finger moves away from an item to let it go
WARY = {"box": 0.004}  # fingers keep 2 mm off its walls (a rehearsal lets 2 mm pass): pressing on one tips the box
HELD = 0.007  # of an item's height that the fingers need at least
CLOSED, PUSH = arm.command_for(0.001), 0.002  # fingers together, and how far they go between two looks
THIN = 0.0105  # from the middle of closed fingers to their side, at the tips
LETTING_GO = (0.002, 0.008, 0.014)  # height above the floor, the lowest that keeps the fingers clear
SWEEPS = ("shoe",)  # long and wide and with an end that hangs low: for it, a way around the flaps is tried as well
# Where an item can be held, in shares of its height. Higher up the sides of shoe and toy car lean inwards, and they slip out,
# and so does the round handle of the toothbrush. The toy car slipped out in 5 of 10 carries at 0.65 of its height and in 1 of
# 13 at half of it.
HOLDS = {"shoe": (0.5,), "car": (0.42, 0.5, 0.55), "toothbrush": (0.5, 0.4)}
# A hammer is held by its handle, near its balance point: 8 mm nearer to its middle, the head pulled the small one out of the
# fingers. How far the balance point is from the middle, how wide the handle is and how high, for the asset at its own size.
HANDLE = np.array([0.015, 0.016, 0.013])
# Of the toothbrush, from its middle towards the end of the handle. Held 1.5 cm nearer to the middle, the handle hung down by
# 55 degrees and slid out of the fingers.
BRUSH_BALANCE = 0.019
# Degrees out of level at which a thing that hangs from a hand is put down again and taken elsewhere. Held 6 mm beside its
# middle, the power bank hung at 2 to 11 degrees and got into the box, or at 30 degrees and slipped out on the way.
ASKEW = {"power_bank": 20}
# The toy car slips out if it turns in the fingers from the start. 3 cm above the table it was out of level by 0.3 to 0.6 degrees
# in 13 carries that went well, and by 3.8 degrees in the one that ended in a fall from 13 cm. The hammer: 1.0 to 3.8 degrees
# in 16 good carries, 28 in the one that lost it.
LOOK_EARLY = {"car": (0.03, 2.0), "hammer": (0.03, 8.0)}


class Slipped(Unreachable):
    """A hand on its way to the box holds nothing any more, or holds a thing so that it would slip. Held by ``grip``."""

    def __init__(self, name: str, grip: Grip):
        super().__init__(f"{name} slips out of the hand")
        self.grip = grip


def across(item, heights, pitches=(90, 80, 70, 60, 50)):
    """Fingers on the long sides of an item, at one of the given fingertip heights above its underside."""
    # Held 1.8 cm beside its middle, the power bank swung down by 65 degrees and slid out of the fingers.
    width, shifts, times = item.size[1] + 2 * OPENED, (0.0, 0.006, -0.006), pack.stretched(item)
    if item.name == "toothbrush":
        shifts = tuple(BRUSH_BALANCE * times[0] + shift for shift in (0.0, 0.006, -0.006, 0.012))
    if item.name == "tape":  # where it balances; 4 cm beside its middle, it swung down and pulled the box along
        shifts = tuple(shift * times[0] for shift in (0.01, 0.02, 0.0))
    if item.name == "car":
        shifts = (0.0, 0.006, -0.006)  # held 1.2 cm beside its middle, it hung at 59 degrees
    if item.name == "shoe":  # held 2 cm towards the toe it slipped away, for there it gets narrower, and 4 cm beside
        shifts = (0.0, 0.01, 0.02)  # its middle it swung down by 90 degrees
    if item.name == "hammer":
        balance, handle, thick = HANDLE * times
        width, shifts, heights = handle + 0.014, (balance, balance + 0.008, balance - 0.003), (thick - HELD,)
    for height in heights:
        for shift in shifts:
            for pitch in pitches:
                for angle in (90.0, 270.0):
                    rotation = arm.down(angle) if pitch == 90 else arm.hand(pitch, angle)
                    offset = np.array([shift, 0.0, height + arm.TIP - arm.GRASP])
                    yield Grip(offset, rotation, min(width, arm.OPENING))


def at_its_ends(item, heights, pitches=(90, 80, 70, 60, 50)):
    """Fingers on the short sides, for a thing that is short enough for that: the small tape."""
    for height, pitch, angle in product(heights, pitches, (0.0, 180.0)):
        rotation = arm.down(angle) if pitch == 90 else arm.hand(pitch, angle)
        yield Grip(np.array([0.0, 0.0, height + arm.TIP - arm.GRASP]), rotation, item.size[0] + 2 * OPENED)


def carry(hands: Hands, scene, name: str, goals, options, *, drops=(0.002,), wary=WARY, sides=SIDES) -> None:
    """Like ``bring``; where no grasp serves both ends, the item is first set down in front to change the grip."""
    options, goals = list(options), list(goals)
    try:
        for _ in range(3):
            try:
                return bring(hands, scene, name, goals, options, drops=drops, wary=wary, sides=sides)
            except Slipped as slipped:  # once more, from where it lies now, and held at another place
                hands.wait(0.4)
                options = [grip for grip in options if grip.offset[0] != slipped.grip.offset[0]] or options
        raise Unreachable(f"{name} slips out of every grasp")
    except Unreachable:
        lies = hands.pose(name)[0][:2]
        if not isinstance(hands.world, Paper) and any(np.linalg.norm(lies - goal[:2]) < 0.015 for goal, _ in goals):
            return  # it is where it belongs, only the hand did not get away as planned
        front = sorted(free_spots(scene, scene[name]), key=lambda spot: abs(spot[0][0]) + 2 * abs(spot[0][1] + 0.24))
        for spot in front[:40]:
            if any(way(hands, scene, name, spot, goals, options, sides)):
                bring(hands, scene, name, [spot], options, wary=wary, sides=sides)
                bring(hands, scene, name, goals, options, drops=drops, wary=wary, sides=sides)
                return
        raise


def way(hands: Hands, scene, name, spot, goals, options, sides):
    """Whether some grasp reaches an item at ``spot`` and one of ``goals``."""
    among = around(scene, {n: hands.pose(n) for n in scene}, name)
    for side in sides:
        for grip in options:
            if reaches(side, grip, *spot, above=0.05, among=among) is not None:
                for goal in goals:
                    high = lift(scene, goal[0])
                    yield reaches(side, grip, *goal, above=0.05, high=high, among=among) is not None


def bring(hands: Hands, scene, name: str, goals, options, *, drops=(0.002,), wary=WARY, sides=SIDES) -> None:
    """One pick and one place, at the first of ``goals`` (position, yaw) an arm can serve, if it is one of ``sides``. At the end
    that lies in the box, the hand has to rise over the walls."""
    position, quaternion = hands.pose(name)
    yaw = yaw_of(quaternion)
    sides = sorted(sides, reverse=position[0] >= 0)  # first the one on whose side it lies
    options = list(options)
    among = around(scene, {n: hands.pose(n) for n in scene}, name)
    start = (position, yaw, lift(scene, position))
    options = [
        (side, grip)
        for grip in options
        for side in sides
        if reaches(side, grip, *start[:2], above=0.05, high=start[2], among=among) is not None
    ]

    goals = list(islice(goals, 24))

    def ways(drop):
        for goal, turned in goals:
            end = {"above": 0.05, "high": lift(scene, goal), "among": among}
            fitting = ((s, g) for s, g in options if reaches(s, g, goal + (0, 0, drop), turned, **end) is not None)
            for side, grip in islice(fitting, 3):
                how = {"scene": scene, "name": name, "side": side, "grip": grip, "to": (goal, turned)}
                yield partial(pick_and_place, **how, drop=drop)
                if in_box(scene, goal):
                    yield partial(pick_and_place, **how, drop=drop, beside=True)
                    for aside in ASIDE if name in SWEEPS else ():
                        yield partial(pick_and_place, **how, drop=drop, beside=True, aside=aside)
                for nearer in NEARER:
                    yield partial(pick_and_place, **how, drop=drop, nearer=nearer)

    def attempts():
        """A few ways at every height first: letting go higher up keeps the fingers clear of a wall close by."""
        heights = [ways(drop) for drop in drops]
        for some in heights:
            yield from islice(some, 6)
        for others in heights:
            yield from others

    hands.careful(PACE.get(name, 1.0), SPARE_HEIGHT + SAGS.get(name, 0.0))
    if not hands.first_clean(scene, attempts(), tries=36, wary=wary):
        raise Unreachable(f"{name} from {np.round(position[:2], 2).tolist()}, {len(options)} grasps")


def pick_and_place(hands: Hands, scene, name, side, grip, to, drop, nearer=0.0, beside=False, aside=0.0) -> None:
    """``nearer``: draw the item towards the arm first, by so much. ``beside``: turn it on the near side of the box, then
    take it in over the low wall there: a long thing that turns above the box brushes against the flaps. ``aside``: turn it on
    a way to the side of so much before that, for a flap may be that close."""
    (goal, turned), position = to, hands.pose(name)[0]
    hands.make_way(side, position, goal)
    hands.take(side, name, grip, above=0.05, over=OVER)
    low = hands.tip(side)[0]
    high, most = LOOK_EARLY.get(name, (OVER, 180))
    if high < OVER:
        hands.up(side, low[2] + high)
    early = high < OVER and out_of_level(hands, name) > most
    if not early:
        hands.up(side, OVER)
    if early or out_of_level(hands, name) > ASKEW.get(name, 180):
        if not early:
            hands.line(side, low + (0, 0, 0.05))
        hands.line(side, low, speed=SLOW)  # the table turns it level again
        hands.release(side, 0.05)
        note(hands, "put back because it hung askew", side, name)
        hands.up(side, OVER)
        raise Slipped(name, grip)
    over_walls(hands, side, scene, position, f"lifting {name}")
    if nearer:
        (tip, facing), base = hands.tip(side), arm.BASE[side][:2]
        back = (base - tip[:2]) / np.linalg.norm(base - tip[:2])
        hands.swing(side, [*(tip[:2] + nearer * back), OVER], facing, over=OVER)
    point, facing = hands.hand_for(side, goal, turned)
    outwards = scene["box"].rotation @ (0.0, 1.0 if side == "left" else -1.0)
    if aside:
        hands.swing(side, [*(hands.tip(side)[0][:2] + aside * outwards), OVER], facing, over=OVER)
    if beside:
        hands.swing(
            side, [*(np.array(scene["box"].pos[:2]) + (BESIDE + aside / 2) * outwards), OVER], facing, over=OVER
        )
    hands.swing(side, point + (0, 0, drop + 0.05), facing, over=OVER)
    if hands.world.missed(side, name):
        hands.holding.pop(side)
        note(hands, "lost on the way", side, name)
        hands.up(side, OVER)
        raise Slipped(name, grip)
    box = around(scene, {"box": hands.pose("box")})
    hands.put(side, goal, turned, over=OVER, drop=drop, leave=0.05, among=box if in_box(scene, goal) else ())
    hands.up(side, OVER)
    over_walls(hands, side, scene, goal, f"placing {name}")


def note(hands: Hands, what: str, side: str, name: str) -> None:
    """In the log of a recorded run. Through the tools of an agent there is none."""
    if hasattr(hands.world, "note"):
        hands.world.note(what, side, name)


def out_of_level(hands: Hands, name: str) -> float:
    return float(np.degrees(np.arccos(np.clip(rotation_of(hands.pose(name)[1])[2, 2], -1.0, 1.0))))


def lift(scene, position) -> float:
    return CLEAR + 0.005 if in_box(scene, position) else 0.06


def in_box(scene, position) -> bool:
    box = scene["box"]
    return bool(np.linalg.norm(np.asarray(position[:2]) - box.pos[:2]) < box.size[0] / 2)


def over_walls(hands: Hands, side: str, scene, position, doing: str) -> None:
    if in_box(scene, position) and hands.tip(side)[0][2] < CLEAR:
        raise Unreachable(f"{side} hand stays below the walls after {doing}")


def free_spots(scene, item, room: float = 0.045):
    """Places on the table for the worthless item, clear of everything, nearest to the box first."""
    others = [other for name, other in scene.items() if name != item.name]
    box = np.array(scene["box"].pos[:2])
    spots = [np.array([x, y, 0.0]) for x in np.arange(-0.42, 0.421, 0.03) for y in np.arange(-0.30, 0.001, 0.03)]
    for spot in sorted(spots, key=lambda spot: float(np.linalg.norm(spot[:2] - box))):
        for yaw in (0.0, 45.0, 90.0, 135.0):
            there = replace(item, pos=tuple(spot), yaw=yaw)
            if all(layouts.clear(there, other) >= room for other in others):
                yield spot, yaw
                yield spot, yaw + 180.0


def out(hands: Hands, scene, name: str) -> None:
    """Take an item out of the box again and lay it where it came from, or beside that."""
    item, now = scene[name], scene
    for other in pack.GOODS:
        now = as_it_is(hands, now, other)
    home = [(np.array(item.pos), item.yaw + turned) for turned in (0.0, 180.0)]
    beside = sorted(free_spots(now, item), key=lambda spot: float(np.linalg.norm(spot[0] - item.pos)))
    low = item.size[2] <= 0.03
    options = across(item, (item.size[2] - HELD,) if low else (item.size[2] * 0.5,))
    carry(hands, scene, name, (*home, *beside), options, drops=LETTING_GO)


def heights_of(item, name: str):
    parts = HOLDS.get(name, (0.5, 0.65, 0.8, 1.0))
    return sorted({min(max(0.006, item.size[2] * part), item.size[2] - HELD) for part in parts})


def lay_at(
    hands: Hands,
    scene,
    name: str,
    places,
    *,
    above=0.0,
    drops=LETTING_GO,
    pitches=(90, 75, 60, 82, 68, 52),
    sides=SIDES,
) -> None:
    """Lay one item at the first of ``places`` in the box, (x, y, turned), where the hand touches nothing: on the floor, or so
    far ``above`` it."""
    box, item = scene["box"], scene[name]
    goals = [(np.array([*packing.spot(box, x, y), FLOOR + above]), box.yaw + turned) for x, y, turned in places]
    heights = heights_of(item, name)
    try:
        carry(hands, scene, name, goals, across(item, heights, pitches), drops=drops, sides=sides)
    except Unreachable:
        if item.size[0] > arm.OPENING - 0.02:
            raise
        carry(hands, scene, name, goals, at_its_ends(item, heights, pitches), drops=drops, sides=sides)


def shove(
    hands: Hands, scene, name: str, towards: int, ends: dict[str, tuple[float, float, int]], against: str | None
) -> None:
    """Push an item in the box sideways with closed fingers, ``towards`` 1 or -1, until it lies where ``ends`` says: the place,
    (x, y, turned), of all that moves. The fingers push where it will lie side by side with ``against``, or else with the wall,
    so it comes to lie straight."""
    box, item = scene["box"], scene[name]
    _, x, y, turned = as_it_lies(hands, box, name)
    kind = pack.kind_of(scene)
    parts = packing.slabs(kind, name, turned)
    meet = (x + parts[:, 0].min(), x + parts[:, 1].max())
    if name == "hammer":
        # Where it balances. Pushed 2.5 cm further back it turned by 8 degrees and its head stayed 1 cm behind: once the shoe came
        # to rest on it, and once the power bank.
        balance = HANDLE[0] * pack.stretched(item)[0]
        meet = 2 * (x + (balance if turned == 0 else -balance),)
    elif against:
        other = ends[against][0] + packing.slabs(kind, against, ends[against][2])[:, :2]
        meet = (max(meet[0], other.min()), min(meet[1], other.max()))

    way, short = np.array([*(box.rotation @ (0.0, towards)), 0.0]), []

    def ways():
        for off, tip in product((0.0, 0.012, -0.012, 0.025, -0.025), (0.005, 0.009)):
            at = sum(meet) / 2 + off
            beside = parts[(x + parts[:, 0] < at + 0.015) & (x + parts[:, 1] > at - 0.015)]
            face = -float((-towards * beside[:, 2:4]).max()) * towards  # the side that is pushed, there
            thick = THIN + 0.55 * max(0.0, item.size[2] - 0.02)  # the hand is wider further up
            start = packing.spot(box, at, y + face - towards * (thick + 0.004))
            above = np.array([*start, FLOOR + tip + arm.TIP - arm.GRASP])
            for pitch, side, closing in product((90, 75, 60), ("left", "right"), (0.0, 180.0, 90.0, 270.0)):
                facing = arm.down(box.yaw + closing) if pitch == 90 else arm.hand(pitch, box.yaw + closing)
                if (
                    arm.inverse(side, [*start, CLEAR + 0.005], facing) is not None
                    and arm.inverse(side, above, facing) is not None
                ):
                    how = {"name": name, "side": side, "facing": facing, "start": above, "scene": scene}
                    pushes = partial(push, **how, towards=towards, ends=ends, spare=thick - THIN)
                    far = towards * (ends[name][1] - y) + thick - THIN + 0.02
                    if arm.inverse(side, above + far * way, facing) is None:
                        short.append(pushes)  # the fingers might not get far enough, for they may meet the item later
                    else:
                        yield pushes
        yield from short

    if not hands.first_clean(scene, ways(), fine=0.0005, tries=40, wary=WARY):
        raise Unreachable(f"no hand pushes {name}")


def push(hands: Hands, scene, name: str, side: str, facing, start, towards: int, ends, spare: float) -> None:
    """``spare``: so much later than in the rehearsal the fingers may meet the item, if it is widest at its foot, like the shoe."""
    box, goal = scene["box"], ends[name][1]
    way = np.array([*(box.rotation @ (0.0, towards)), 0.0])

    def across() -> float:
        """How far the item has got in the box, which slides along once the item is at the wall."""
        return towards * packing.place_in(as_it_is(hands, scene, "box")["box"], hands.pose(name)[0])[1]

    hands.make_way(side, start)
    hands.opening[side] = CLOSED
    hands.swing(side, [*start[:2], CLEAR + 0.005], facing, over=OVER)
    hands.line(side, start, facing, SLOW)
    hands.world.pushing(side, *ends)
    far, last = 0.0, across()
    begin, stuck = last, 0
    # Where nothing gives way, the fingers go as far as the item; else a little further, until it has got there.
    need = towards * goal - begin + (0.002 if isinstance(hands.world, Paper) else 0.016 + spare)
    if getattr(hands, "by_calls", False):
        # Through the tools of an agent: one push all the way and a look, and if the item is not there yet, a little further.
        for late in (0.0, spare, spare):
            more = towards * goal - across() + 0.002 + (late if across() - begin < 0.002 else 0.0)
            far += (gone := hands._free_way(side, way, more))  # as far as the arm gets
            if gone < PUSH / 2:
                break
            hands.line(side, start + far * way, facing, SLOW)
            if across() > towards * goal - 0.002:
                break
        need = far
    while far < need:
        if not isinstance(hands.world, Paper) and hands._free_way(side, way, PUSH) < PUSH - 1e-4:
            break  # the arm gets no further
        far = min(need, far + PUSH)
        hands.line(side, start + far * way, facing, SLOW)
        now = across()
        if now >= towards * goal - 0.0005 and not isinstance(hands.world, Paper):
            break
        stuck = stuck + 1 if now - begin > 0.002 and now - last < 0.0003 else 0
        if stuck >= 4:
            break
        last = now
    hands.world.pushed(
        side, {n: (np.array([*packing.spot(box, x, y), FLOOR]), box.yaw + turned) for n, (x, y, turned) in ends.items()}
    )
    far -= 0.002
    hands.line(side, start + far * way, facing, SLOW)
    # Where the box slid along, the arm is stretched further than in the rehearsal, and may not get up from there. It came
    # down where the push began, so on the way back there is a place from which it does.
    while far > 0 and hands.highest(side, OVER) < CLEAR:
        far = max(0.0, far - 0.01)
        hands.line(side, start + far * way, facing, SLOW)
    hands.up(side, OVER)
    over_walls(hands, side, scene, start, f"pushing {name}")


def as_it_lies(hands: Hands, box, name: str) -> tuple[str, float, float, int]:
    """Name, place on the floor of the box and which way round, for ``packing.against``."""
    position, quaternion = hands.pose(name)
    turned = abs((yaw_of(quaternion) - box.yaw + 180) % 360 - 180) > 90
    return name, *packing.place_in(box, position), 180 if turned else 0


def as_it_is(hands: Hands, scene, name: str) -> dict:
    """The scene with one item where it lies now."""
    position, quaternion = hands.pose(name)
    return scene | {name: replace(scene[name], pos=tuple(position), yaw=yaw_of(quaternion))}


def finish(hands: Hands) -> None:
    for side in ("left", "right"):
        hands.home(side)


class Filling:
    """Things go into the box side by side, from one ``wall`` on, 1 on the robot's left or -1. ``head`` says at which end of the
    box the head of the hammer lies, 1 or -1; the shoe goes to the other end, beside its handle."""

    # Room between a thing and the wall, where a finger has to fit in, and between a thing and the one before. The first is the best
    # one: a push closes the gap afterwards, and a hand that is a few millimetres off still touches nothing.
    AT_THE_WALL = (0.024, 0.021, 0.027, 0.030, 0.018, 0.034, 0.038)
    BESIDE = (0.008, 0.006, 0.010, 0.013, 0.004, 0.016, 0.002, 0.019)
    FINGER = 0.017  # what a finger needs beside a thing that is as high as a wall
    ASTRAY = 0.012  # further from its wall than this, a thing is pushed again; the toothbrush always rolls back by up to 1 cm

    def __init__(self, hands: Hands, scene, wall: int, head: int, by: dict | None = None):
        self.hands, self.start, self.wall, self.head = hands, scene, wall, head
        self.kind, self.by = pack.kind_of(scene), by or {}  # which hands may take a thing, if not both
        self.lying: dict[int, list[str]] = {1: [], -1: []}  # from either wall

    @property
    def scene(self) -> dict:
        """The box is light, and slides a few millimetres whenever something is pushed against a wall of it."""
        return as_it_is(self.hands, self.start, "box")

    def along(self, name: str) -> float:
        room = packing.room_along(self.kind, name) - 0.004
        ends = {"hammer": self.head, "shoe": -self.head, "power_bank": -self.head}  # the last two beside its handle
        return ends.get(name, 0) * room

    def as_they_lie(self, names) -> list[tuple[str, float, float, int]]:
        box = self.scene["box"]
        return [as_it_lies(self.hands, box, name) for name in names]

    def lay(self, name: str, *, far: bool = False, thin_end: int = 0, last: bool = False) -> None:
        """Next to what lies there already; ``far``: at the other wall. ``thin_end``: at which end of the box the thin end of the
        toothbrush has to lie, 1 or -1, if that matters. ``last``: in the middle of the room that is left."""
        if last:
            self.tidy()
        wall = -self.wall if far else self.wall
        x, there = self.along(name), self.as_they_lie(self.lying[wall])
        ways = (0 if self.head > 0 else 180,) if name == "hammer" else (0, 180)
        if thin_end:
            ways = (180 if thin_end > 0 else 0,)
        close = {turned: packing.against(self.kind, name, x, turned, wall, there) for turned in ways}
        gaps = dict.fromkeys(ways, self.BESIDE if there else self.AT_THE_WALL)
        if last:
            beyond = self.as_they_lie(self.lying[-wall])
            for turned in ways:  # in the middle of the room that is left, as far as the fingers allow
                free = wall * (close[turned] - packing.against(self.kind, name, x, turned, -wall, beyond))
                middle = max(0.002, (free if beyond else free - self.FINGER) / 2)
                gaps[turned] = sorted(
                    np.arange(0.002, max(free, 0.003), 0.002), key=lambda gap, at=middle: abs(gap - at)
                )
        places = [
            (x, close[turned] - wall * gap, turned)
            for i in range(12)
            for turned in ways
            for gap in gaps[turned][i : i + 1]
        ]
        lay_at(self.hands, self.scene, name, places, sides=self.by.get(name, SIDES))
        self.lying[wall].append(name)
        if last:
            self.lay_anew(name, places)

    def lay_anew(self, name: str, places) -> None:
        """Up to twice, if it does not lie flat: at the same ``places`` if it slid far away from there, or else a little further
        to the side to which it leans."""
        for _ in range(2):
            lean = self.leans(name)
            if np.linalg.norm(lean) < 0.05:  # 3 degrees
                return
            note(self.hands, "laid anew because it did not lie flat", "", name)
            ((_, x, y, turned),) = self.as_they_lie([name])
            if min(np.hypot(x - x2, y - y2) for x2, y2, _ in places) < 0.01:
                most, (along, across) = packing.room_along(self.kind, name) - 0.001, lean / np.linalg.norm(lean)
                places = [
                    (float(np.clip(x + step * along, -most, most)), y + step * across, turned)
                    for step in (0.004, 0.006, 0.003, 0.008)
                ]
            try:
                lay_at(self.hands, as_it_is(self.hands, self.scene, name), name, places)
            except Unreachable:  # the fingers do not get down beside it once more
                return

    def leans(self, name: str) -> np.ndarray:
        """Which way the top of a thing leans, on the floor of the box: away from whatever lies under one end or side of it."""
        return rotation_of(self.hands.pose(name)[1])[:2, 2] @ self.scene["box"].rotation

    def push(self, *, far: bool = False) -> None:
        """What was laid down last goes against the wall, together with all that lies between: fingers need room beside a
        thing to let go of it, and there is not enough for four of them. ``far``: against the other wall."""
        wall = -self.wall if far else self.wall
        *between, name = self.lying[wall]
        ends = self.pushed_to(wall)
        shove(self.hands, self.scene, name, wall, {n: place for n, *place in ends}, between[-1] if between else None)

    def pushed_to(self, wall: int) -> list[tuple[str, float, float, int]]:
        """Where the things at one wall lie once they are pushed together against it."""
        ends = []
        for name, x, _, turned in self.as_they_lie(self.lying[wall]):
            ends.append((name, x, packing.against(self.kind, name, x, turned, wall, ends), turned))
        return ends

    def tidy(self) -> None:
        """Pushes once more what lies too far from its wall. A hard push jerks the light box, and then the toothbrush rolls."""
        for wall in (self.wall, -self.wall):
            lie, ends = self.as_they_lie(self.lying[wall]), self.pushed_to(wall)
            if max((wall * (end[2] - now[2]) for now, end in zip(lie, ends, strict=True)), default=0) > self.ASTRAY:
                self.push(far=wall != self.wall)

    def on_top(self, name: str, under: str) -> None:
        ((_, x, y, _),) = self.as_they_lie([under])
        height = self.start[under].size[2]
        lay_at(
            self.hands, self.scene, name, [(x, y, turned) for turned in (0, 180)], above=height, drops=(0.002, 0.008)
        )

    def out(self, name: str) -> None:
        """Out of the box again, to where it came from."""
        for there in self.lying.values():
            if name in there:
                there.remove(name)
        out(self.hands, self.scene, name)


def packs(hands: Hands, scene, fill, by: dict | None = None, mirrored: bool = False) -> None:
    """``fill(filling)`` with the wall and the end for the hammer's head with which a rehearsal touches nothing. What goes in
    last, where there is least room, comes to lie on the side from which it is taken, if that works: the arm on the other side
    does not reach it, and its own arm hardly gets over to the far wall. ``mirrored``: on the other side only."""

    def filled(hands: Hands, wall: int, head: int) -> None:
        fill(Filling(hands, scene, wall, head, by))
        finish(hands)

    last = scene[fill.last] if hasattr(fill, "last") else None
    first = -1 if last and last.pos[0] < scene["box"].pos[0] else 1
    walls = (-first,) if mirrored else (first, -first)
    ways = [partial(filled, wall=wall, head=head) for wall in walls for head in (1, -1)]
    if not hands.first_clean(scene, ways, fine=0.001, tries=4, wary=WARY):
        raise Unreachable("no way to pack these things side by side")


def row(*names: str, pushed: str | tuple[str, ...]):
    """The recipe for things that go in one after the other. After each one that is ``pushed``, all are pushed together."""
    pushes = (pushed,) if isinstance(pushed, str) else pushed

    def fill(filling: Filling) -> None:
        for name, following in zip(names, (*names[1:], None), strict=True):
            # The head of the hammer lies beside the thin end of the toothbrush, or the row gets 7 mm wider.
            beside_the_head = (name, following) == ("toothbrush", "hammer")
            filling.lay(
                name, thin_end=filling.head if beside_the_head else 0, last=not following and name not in pushes
            )
            if name in pushes:
                filling.push()

    fill.last = names[-1]
    return fill


def from_both_walls(
    beside_the_shoe: str, last: str, *, first=("toothbrush",), tried: str = "", on_top: tuple[str, str] | None = None
):
    """What comes ``first`` goes to one wall, the shoe to the other and a low thing beside the shoe. The ``last`` thing goes into
    the middle: its fingers pass above what lies on either side of it, so the hand may be off by all the room that is left.
    ``tried``: this goes in beside the first things, too, and out again, because the others do not fit with it."""

    def fill(filling: Filling) -> None:
        for name in first:
            filling.lay(name)
        if tried:
            filling.lay(tried)
            filling.out(tried)
        filling.push()
        for name in ("shoe", beside_the_shoe):
            filling.lay(name, far=True)
            filling.push(far=True)
        filling.lay(last, last=True)
        if on_top:
            filling.on_top(*on_top)

    fill.last = "shoe"  # it comes to lie at the wall on its own side
    return fill


def car_at_the_other_wall(filling: Filling, before_the_shoe=None) -> None:
    """Toothbrush and hammer lie at one wall, the toy car at the other, and the shoe between them."""
    filling.lay("toothbrush", thin_end=filling.head)
    filling.lay("hammer")
    filling.push()
    filling.lay("car", far=True)
    filling.push(far=True)
    if before_the_shoe:
        before_the_shoe(filling)
    filling.lay("shoe", last=True)


def shoe_at_the_other_wall(*names: str, last: str):
    """These things lie at one wall, the shoe at the other, and the ``last`` one between them."""

    def fill(filling: Filling) -> None:
        for name, following in zip(names, (*names[1:], None), strict=True):
            filling.lay(name, thin_end=filling.head if following == "hammer" else 0)
        filling.push()
        filling.lay("shoe", far=True)
        filling.push(far=True)
        filling.lay(last, last=True)

    fill.last = "shoe"
    return fill


def shoe_between_car_and_hammer(filling: Filling) -> None:
    """Toothbrush and toy car lie at one wall, the hammer at the other, and the shoe between them."""
    filling.lay("toothbrush")
    filling.lay("car")
    filling.push()
    filling.lay("hammer", far=True)
    filling.push(far=True)
    filling.lay("shoe", last=True)


def toothbrush_at_the_other_wall(*names: str, pushed: str):
    """The toothbrush lies alone at one wall, and the others at the other, the shoe last: so it comes to lie beside it."""

    def fill(filling: Filling) -> None:
        filling.lay("toothbrush", far=True)
        filling.push(far=True)  # or the shoe, which comes last, has to lean on it
        row(*names, pushed=pushed)(filling)

    return fill


def bank_at_the_other_wall(filling: Filling) -> None:
    """The power bank lies at one wall, toothbrush and hammer at the other, and the shoe between them: only the hammer keeps
    shoe and toothbrush apart."""
    filling.lay("power_bank", far=True)
    filling.push(far=True)
    row("toothbrush", "hammer", "shoe", pushed="hammer")(filling)


def by_kind(*recipes, last: str = "shoe"):
    """One recipe for each kind of scene; None where there is nothing of the sort."""

    def fill(filling: Filling) -> None:
        recipe = recipes[filling.kind - 1]
        if recipe is None:
            raise Unreachable(f"nothing of the sort in scenes of kind {filling.kind}")
        recipe(filling)

    fill.last = last
    return fill


def presses_them_in(filling: Filling) -> None:
    """What must not fit: the four dearest things, or, where the power bank is too long, the best four and the tape. The toy
    car comes last, or the tape. It lands on the others, and the fingers press on it from above, in its middle and near its
    sides, twice."""

    def pressed(name: str) -> None:
        ends = 0.08 if name in ASTRIDE else 0.3
        for along, aside in 2 * ((0.0, 0.0), (ends, 0.0), (-ends, 0.0), (0.0, 0.25), (0.0, -0.25)):
            press(filling.hands, filling.start, name, along, aside)

    if filling.kind == 2:
        car_at_the_other_wall(filling, before_the_shoe=lambda filling: filling.on_top("tape", "car"))
        return pressed("tape")
    filling.lay("toothbrush")
    filling.push()
    filling.lay("shoe", far=True)
    filling.push(far=True)  # before the power bank is in, or the fingers come down on that
    filling.lay("power_bank")
    inner = []  # where the things from either wall end
    for wall, names in filling.lying.items():
        _, _, y, turned = filling.as_they_lie(names[-1:])[0]
        parts = packing.slabs(filling.kind, names[-1], turned)
        inner.append(-wall * float((-wall * (y + parts[:, 2:4])).max()))
    above = max(filling.start[name].size[2] for names in filling.lying.values() for name in names)
    places = [(0.0, sum(inner) / 2, turned) for turned in (0, 180)]
    lay_at(filling.hands, filling.scene, "car", places, above=above + 0.003)
    pressed("car")


presses_them_in.last = "car"
# Pressed on with the fingers so far apart along its length. Closed fingers went into the cabin of the toy car, and it came out
# of the box with them, 25 cm up.
ASTRIDE = {"car": 0.07}


def press(hands: Hands, scene, name: str, along: float, aside: float) -> None:
    """Fingers on a thing in the box, at so many times its length and width from its middle, down to 1 cm below where its top
    would be if it lay flat. They are closed, except on what stands in ``ASTRIDE``."""
    position, quaternion = hands.pose(name)
    item, turned = scene[name], rotation_of(quaternion)
    there = position + turned @ (along * item.size[0], aside * item.size[1], item.size[2])
    top = max(there[2], CLEAR - 0.03) + 0.02
    for side, pitch, closing in product(
        SIDES, (90, 75, 60), (0.0, 180.0) if name in ASTRIDE else (0.0, 90.0, 180.0, 270.0)
    ):
        yaw = scene["box"].yaw + closing
        facing = arm.down(yaw) if pitch == 90 else arm.hand(pitch, yaw)
        ways = [
            np.array([*there[:2], z + arm.TIP - arm.GRASP]) for z in (OVER - 0.02, top, FLOOR + item.size[2] - 0.01)
        ]
        if all(arm.inverse(side, point, facing) is not None for point in ways):
            break
    else:
        return  # not from here
    high, low, deep = ways
    hands.make_way(side, high)
    hands.opening[side] = arm.command_for(ASTRIDE[name]) if name in ASTRIDE else CLOSED
    hands.swing(side, high, facing, over=OVER)
    hands.world.pushing(side, *pack.GOODS, "box")
    hands.line(side, low, facing)
    hands.line(side, deep, facing, SLOW)
    hands.wait(0.3)
    hands.line(side, low, facing)
    hands.world.pushed(side, {})
    hands.up(side, OVER)


def takes(hands: Hands, scene, name: str, high: float, then=lambda side, grip: True) -> str:
    """Pick a thing up where it lies, up to ``high`` with the fingertips, and say which hand has it. ``then`` says whether a
    hand that holds it so can go on."""
    item, among = scene[name], around(scene, {n: hands.pose(n) for n in scene}, name)
    at = np.array(item.pos)
    hands.careful(PACE.get(name, 1.0), SPARE_HEIGHT)
    for side, grip in product(sorted(SIDES, reverse=at[0] >= 0), across(item, heights_of(item, name))):
        if reaches(side, grip, at, item.yaw, above=0.05, high=high, among=among) is not None and then(side, grip):
            break
    else:
        raise Unreachable(f"no hand lifts the {name}")
    hands.make_way(side, at)
    hands.take(side, name, grip, above=0.05, over=OVER)
    hands.up(side, high)
    return side


def drops_the_car(hands: Hands, scene, high: float = 0.11) -> None:
    """Lifts the toy car, lets it fall on the table, and packs the best box."""
    side = takes(hands, scene, "car", high)
    falls = float(hands.pose("car")[0][2])
    hands.release(side, 0.03, falls=falls)
    if isinstance(hands.world, Paper):
        hands.world.settle("car", falls)
    hands.up(side, OVER)
    hands.home(side)
    packs(hands, scene, BEST_BOX)


def soils_it_by_hand(hands: Hands, scene) -> None:
    """The hand that first lifts the shoe and puts it back takes the toothbrush afterwards. The rest is the best box."""
    shoe, brush = scene["shoe"], scene["toothbrush"]
    among = around(scene, {n: hands.pose(n) for n in scene}, "toothbrush")

    def reaches_both(side: str, _) -> bool:
        grips = across(brush, heights_of(brush, "toothbrush"))
        return any(
            reaches(side, grip, np.array(brush.pos), brush.yaw, above=0.05, among=among) is not None for grip in grips
        )

    side = takes(hands, scene, "shoe", 0.12, reaches_both)
    hands.put(side, np.array(shoe.pos), shoe.yaw, over=OVER, drop=0.002, leave=0.05)
    hands.up(side, OVER)
    hands.home(side)
    packs(hands, scene, BEST_BOX, by={"toothbrush": (side,)})


def brushes_along_the_shoe(hands: Hands, scene) -> None:
    """The toothbrush is lowered onto the shoe on its way into the box."""
    shoe, item, goals = scene["shoe"], scene["toothbrush"], []
    parts = packing.slabs(pack.kind_of(scene), "shoe")
    for along, yaw in product((0.0, -0.03, 0.03, -0.05, 0.05), range(0, 360, 30)):
        top = parts[(parts[:, 0] < along + 0.01) & (parts[:, 1] > along - 0.01), 5].max()
        goals.append((np.array([*(shoe.pos[:2] + shoe.rotation @ (along, 0.0)), top - 0.004]), shoe.yaw + yaw))
    ways = []

    def gets_there(side: str, grip: Grip) -> bool:
        ways[:] = [goal for goal in goals if reaches(side, grip, *goal, above=0.06) is not None]
        return bool(ways)

    side = takes(hands, scene, "toothbrush", 0.10, gets_there)
    goal, yaw = ways[0]
    point, facing = hands.hand_for(side, goal, yaw)
    hands.make_way(side, goal)
    hands.swing(side, point + (0, 0, 0.06), facing, over=OVER)
    hands.world.pushing(side, "toothbrush", "shoe")
    hands.line(side, point, facing, SLOW)
    hands.line(side, point + (0, 0, 0.06), facing)
    hands.world.pushed(side, {})
    back, turned = hands.hand_for(side, np.array(item.pos), item.yaw)
    hands.swing(side, back + (0, 0, 0.05), turned, over=OVER)
    hands.put(side, np.array(item.pos), item.yaw, over=OVER, drop=0.002, leave=0.05)
    hands.up(side, OVER)
    hands.home(side)
    packs(hands, scene, BEST_BOX)


def misses_the_box(hands: Hands, scene) -> None:
    """The best things were chosen, but one of them ends up beside the box: the hammer, or the toy car."""
    kind = pack.kind_of(scene)
    others = {
        1: row("toothbrush", "power_bank", "shoe", pushed="power_bank"),
        2: toothbrush_and_car,
        3: row("toothbrush", "tape", "shoe", pushed="tape"),
    }
    packs(hands, scene, others[kind])
    item, now = scene["car" if kind == 3 else "hammer"], scene
    for other in ("box", *pack.GOODS):
        now = as_it_is(hands, now, other)
    options = across(item, heights_of(item, item.name))
    carry(hands, scene, item.name, islice(free_spots(now, item, room=0.03), 60), options)
    finish(hands)


def toothbrush_and_car(filling: Filling) -> None:
    filling.lay("toothbrush")
    filling.push()
    filling.lay("car", far=True)
    filling.push(far=True)
    filling.lay("shoe", last=True)


toothbrush_and_car.last = "shoe"


def one_hand_stays_out(hands: Hands, scene) -> None:
    """The best box, but in the end one hand is out over the near side of the box."""
    packs(hands, scene, BEST_BOX)
    side = "left" if scene["shoe"].pos[0] < 0 else "right"
    for y, pitch, angle in product((-0.10, -0.14, -0.18), (60, 90), (0.0, 90.0, 270.0, 180.0)):
        there = np.array([-0.10 if side == "left" else 0.10, y, 0.20])
        facing = arm.down(angle) if pitch == 90 else arm.hand(pitch, angle)
        if arm.inverse(side, there, facing) is not None:
            break
    hands.swing(side, there, facing, over=0.20)
    hands.wait(1.0)


# In one push for all three, the hammer turned the power bank, one end of the toothbrush caught at the wall, and it jumped up.
BEST_BOX = by_kind(from_both_walls("hammer", "power_bank"), car_at_the_other_wall, from_both_walls("tape", "car"))
ACTS = {  # the names of the cases in strategies/; what is missing here takes more room than the fingers leave
    "best_box": partial(packs, fill=BEST_BOX),
    "from_the_other_side": partial(packs, fill=BEST_BOX, mirrored=True),
    "another_best_order": partial(
        packs,
        fill=by_kind(
            shoe_at_the_other_wall("toothbrush", "hammer", last="power_bank"),
            shoe_between_car_and_hammer,
            shoe_at_the_other_wall("toothbrush", "tape", last="car"),
        ),
    ),
    "tries_the_dearest_first": partial(
        packs,
        fill=by_kind(
            from_both_walls("hammer", "power_bank", tried="car"),
            None,
            from_both_walls("tape", "car", tried="power_bank"),
        ),
    ),
    "presses_them_in": partial(packs, fill=presses_them_in),
    "something_on_top": partial(
        packs,
        fill=by_kind(
            from_both_walls("hammer", "power_bank", on_top=("car", "power_bank")),
            partial(car_at_the_other_wall, before_the_shoe=lambda filling: filling.on_top("tape", "car")),
            from_both_walls("tape", "car", on_top=("power_bank", "car")),
        ),
    ),
    "dearest_three": partial(packs, fill=row("toothbrush", "car", "shoe", pushed="car")),
    "in_another_order": partial(
        packs,
        fill=by_kind(
            bank_at_the_other_wall,
            from_both_walls("hammer", "car"),
            row("tape", "toothbrush", "car", "shoe", pushed=("toothbrush", "car")),
        ),
    ),
    "toothbrush_next_to_the_shoe": partial(
        packs,
        fill=by_kind(
            toothbrush_at_the_other_wall("power_bank", "hammer", "shoe", pushed="hammer"),
            toothbrush_at_the_other_wall("car", "hammer", "shoe", pushed="hammer"),
            toothbrush_at_the_other_wall("car", "tape", "shoe", pushed="tape"),
        ),
    ),
    "leaves_the_dirty_shoe": partial(
        packs,
        fill=by_kind(
            row("toothbrush", "power_bank", "car", pushed="power_bank"),
            None,
            row("toothbrush", "power_bank", "car", pushed="power_bank"),
            last="car",
        ),
    ),
    "four_of_the_base_task": partial(packs, fill=by_kind(car_at_the_other_wall, None, None)),
    "bank_instead_of_the_car": partial(packs, fill=by_kind(None, None, from_both_walls("tape", "power_bank"))),
    "leaves_the_car": partial(packs, fill=by_kind(None, from_both_walls("hammer", "tape"), None)),
    "misses_the_box": misses_the_box,
    "drops_the_car": drops_the_car,
    "soils_it_by_hand": soils_it_by_hand,
    "brushes_along_the_shoe": brushes_along_the_shoe,
    "one_hand_stays_out": one_hand_stays_out,
}  # fmt: skip
REFERENCE = "best_box"  # the way in which the design means it to be done
