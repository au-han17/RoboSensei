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
from task.RoboDojo.next_gen.pilots.moves import (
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
FLOOR = layouts.BOX_BASE
CLEAR = 0.10  # fingertips above this pass over the walls
SPARE_HEIGHT = 0.010  # by which a travelling item has to pass over everything in rehearsal
# What is heavy, or like a shoe has sloping sides, slips out of a fast hand. Held 6 mm beside its middle, the power bank swung
# by 35 degrees in a fast hand and slipped as well.
PACE = {"shoe": 0.5, "car": 0.6, "hammer": 0.6, "power_bank": 0.6}
NEARER = (0.07, 0.12)  # how far an item is first drawn towards the arm that cannot lift it high enough where it lies
BESIDE = 0.19  # from the middle of the box to where an item is turned before it goes in over the low wall
OPENED = 0.003  # by which each finger moves away from an item to let it go
WARY = {"box": 0.004}  # fingers keep 2 mm off its walls (a rehearsal lets 2 mm pass): pressing on one tips the box
HELD = 0.007  # of an item's height that the fingers need at least
CLOSED, PUSH = arm.command_for(0.001), 0.002  # fingers together, and how far they go between two looks
LETTING_GO = (0.002, 0.008, 0.014)  # height above the floor, the lowest that keeps the fingers clear
# Where an item can be held, in shares of its height. Higher up the sides of shoe and toy car lean inwards, and they slip out,
# and so does the round handle of the toothbrush.
HOLDS = {"shoe": (0.5,), "car": (0.5, 0.65), "toothbrush": (0.5, 0.4)}
# A hammer is held by its handle, near its balance point: held in the middle, the head pulls it out of the fingers.
HANDLE, HANDLE_THICK, BALANCE = np.array([0.016, 0.013, 0.015]) * layouts.GOODS["hammer"][2][0]
# Of the toothbrush, from its middle towards the end of the handle. Held 1.5 cm nearer to the middle, the handle hung down by
# 55 degrees and slid out of the fingers.
BRUSH_BALANCE = 0.019 * layouts.GOODS["toothbrush"][2][0]
# Degrees out of level at which a thing that hangs from a hand is put down again and taken elsewhere. Held 6 mm beside its
# middle, the power bank hung at 2 to 11 degrees and got into the box, or at 30 degrees and slipped out on the way.
ASKEW = {"power_bank": 20}


class Slipped(Unreachable):
    """A hand on its way to the box holds nothing any more, or holds a thing so that it would slip. Held by ``grip``."""

    def __init__(self, name: str, grip: Grip):
        super().__init__(f"{name} slips out of the hand")
        self.grip = grip


def across(item, heights, pitches=(90, 80, 70, 60, 50)):
    """Fingers on the long sides of an item, at one of the given fingertip heights above its underside."""
    # Held 1.8 cm beside its middle, the power bank swung down by 65 degrees and slid out of the fingers.
    width, shifts = item.size[1] + 2 * OPENED, (0.0, 0.006, -0.006)
    if item.name == "toothbrush":
        shifts = tuple(BRUSH_BALANCE + shift for shift in (0.0, 0.006, -0.006, 0.012))
    if item.name == "tape":
        shifts = (0.01, 0.02, 0.0)  # where it balances; 4 cm beside its middle, it swung down and pulled the box along
    if item.name == "car":
        shifts = (0.0, 0.006, -0.006)  # held 1.2 cm beside its middle, it hung at 59 degrees
    if item.name == "shoe":  # held 2 cm towards the toe it slipped away, for there it gets narrower, and 4 cm beside
        shifts = (0.0, 0.01, 0.02)  # its middle it swung down by 90 degrees
    if item.name == "hammer":
        width, shifts, heights = HANDLE + 0.014, (BALANCE, BALANCE + 0.008, BALANCE - 0.008), (HANDLE_THICK - HELD,)
    for height in heights:
        for shift in shifts:
            for pitch in pitches:
                for angle in (90.0, 270.0):
                    rotation = arm.down(angle) if pitch == 90 else arm.hand(pitch, angle)
                    offset = np.array([shift, 0.0, height + arm.TIP - arm.GRASP])
                    yield Grip(offset, rotation, min(width, arm.OPENING))


def carry(hands: Hands, scene, name: str, goals, options, *, drops=(0.002,), wary=WARY) -> None:
    """Like ``bring``; where no grasp serves both ends, the item is first set down in front to change the grip."""
    options, goals = list(options), list(goals)
    try:
        for _ in range(3):
            try:
                return bring(hands, scene, name, goals, options, drops=drops, wary=wary)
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
            if any(way(hands, scene, name, spot, goals, options)):
                bring(hands, scene, name, [spot], options, wary=wary)
                bring(hands, scene, name, goals, options, drops=drops, wary=wary)
                return
        raise


def way(hands: Hands, scene, name, spot, goals, options):
    """Whether some grasp reaches an item at ``spot`` and one of ``goals``."""
    among = around(scene, {n: hands.pose(n) for n in scene}, name)
    for side in ("left", "right"):
        for grip in options:
            if reaches(side, grip, *spot, above=0.05, among=among) is not None:
                for goal in goals:
                    high = lift(scene, goal[0])
                    yield reaches(side, grip, *goal, above=0.05, high=high, among=among) is not None


def bring(hands: Hands, scene, name: str, goals, options, *, drops=(0.002,), wary=WARY) -> None:
    """One pick and one place, at the first of ``goals`` (position, yaw) an arm can serve. At the end that lies in the box, the hand has to rise over the walls."""
    position, quaternion = hands.pose(name)
    yaw = yaw_of(quaternion)
    sides = ("left", "right") if position[0] < 0 else ("right", "left")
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
                for nearer in NEARER:
                    yield partial(pick_and_place, **how, drop=drop, nearer=nearer)

    def attempts():
        """A few ways at every height first: letting go higher up keeps the fingers clear of a wall close by."""
        heights = [ways(drop) for drop in drops]
        for some in heights:
            yield from islice(some, 6)
        for others in heights:
            yield from others

    hands.careful(PACE.get(name, 1.0), SPARE_HEIGHT + (0.01 if name == "toothbrush" else 0.0))  # its ends are far away
    if not hands.first_clean(scene, attempts(), tries=36, wary=wary):
        raise Unreachable(f"{name} from {np.round(position[:2], 2).tolist()}, {len(options)} grasps")


def pick_and_place(hands: Hands, scene, name, side, grip, to, drop, nearer=0.0, beside=False) -> None:
    """``nearer``: draw the item towards the arm first, by so much. ``beside``: turn it on the near side of the box, then
    take it in over the low wall there: a long thing that turns above the box brushes against the flaps."""
    (goal, turned), position = to, hands.pose(name)[0]
    hands.make_way(side, position, goal)
    hands.take(side, name, grip, above=0.05, over=OVER)
    low = hands.tip(side)[0]
    hands.up(side, OVER)
    if out_of_level(hands, name) > ASKEW.get(name, 180):
        hands.line(side, low + (0, 0, 0.05))
        hands.line(side, low, speed=SLOW)  # the table turns it level again
        hands.release(side, 0.05)
        hands.world.note("put back because it hung askew", side, name)
        hands.up(side, OVER)
        raise Slipped(name, grip)
    over_walls(hands, side, scene, position, f"lifting {name}")
    if nearer:
        (tip, facing), base = hands.tip(side), arm.BASE[side][:2]
        back = (base - tip[:2]) / np.linalg.norm(base - tip[:2])
        hands.swing(side, [*(tip[:2] + nearer * back), OVER], facing, over=OVER)
    point, facing = hands.hand_for(side, goal, turned)
    if beside:
        out = scene["box"].rotation @ (0.0, BESIDE if side == "left" else -BESIDE)
        hands.swing(side, [*(np.array(scene["box"].pos[:2]) + out), OVER], facing, over=OVER)
    hands.swing(side, point + (0, 0, drop + 0.05), facing, over=OVER)
    if hands.world.missed(side, name):
        hands.holding.pop(side)
        hands.world.note("lost on the way", side, name)
        hands.up(side, OVER)
        raise Slipped(name, grip)
    box = around(scene, {"box": hands.pose("box")})
    hands.put(side, goal, turned, over=OVER, drop=drop, leave=0.05, among=box if in_box(scene, goal) else ())
    hands.up(side, OVER)
    over_walls(hands, side, scene, goal, f"placing {name}")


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
    for other in layouts.GOODS:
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
    hands: Hands, scene, name: str, places, *, above=0.0, drops=LETTING_GO, pitches=(90, 75, 60, 82, 68, 52)
) -> None:
    """Lay one item at the first of ``places`` in the box, (x, y, turned), where the hand touches nothing: on the floor, or so
    far ``above`` it."""
    box, item = scene["box"], scene[name]
    goals = [(np.array([*packing.spot(box, x, y), FLOOR + above]), box.yaw + turned) for x, y, turned in places]
    carry(hands, scene, name, goals, across(item, heights_of(item, name), pitches), drops=drops)


def shove(
    hands: Hands, scene, name: str, towards: int, ends: dict[str, tuple[float, float, int]], against: str | None
) -> None:
    """Push an item in the box sideways with closed fingers, ``towards`` 1 or -1, until it lies where ``ends`` says: the place,
    (x, y, turned), of all that moves. The fingers push where it will lie side by side with ``against``, or else with the wall,
    so it comes to lie straight."""
    box, item = scene["box"], scene[name]
    _, x, y, turned = as_it_lies(hands, box, name)
    parts = packing.slabs(name, turned)
    long = parts[parts[:, 3] - parts[:, 2] < 0.6 * item.size[1]] if name == "hammer" else parts  # its handle
    meet = (x + long[:, 0].min(), x + long[:, 1].max())
    if against:
        other = ends[against][0] + packing.slabs(against, ends[against][2])[:, :2]
        meet = (max(meet[0], other.min()), min(meet[1], other.max()))

    def ways():
        for off, tip in product((0.0, 0.012, -0.012, 0.025, -0.025), (0.005, 0.009)):
            at = sum(meet) / 2 + off
            beside = parts[(x + parts[:, 0] < at + 0.015) & (x + parts[:, 1] > at - 0.015)]
            face = -float((-towards * beside[:, 2:4]).max()) * towards  # the side that is pushed, there
            thick = 0.0105 + 0.55 * max(0.0, item.size[2] - 0.02)
            start = packing.spot(box, at, y + face - towards * (thick + 0.004))
            above = np.array([*start, FLOOR + tip + arm.TIP - arm.GRASP])
            for pitch, side, closing in product((90, 75, 60), ("left", "right"), (0.0, 180.0, 90.0, 270.0)):
                facing = arm.down(box.yaw + closing) if pitch == 90 else arm.hand(pitch, box.yaw + closing)
                if (
                    arm.inverse(side, [*start, CLEAR + 0.005], facing) is not None
                    and arm.inverse(side, above, facing) is not None
                ):
                    yield partial(
                        push, name=name, side=side, facing=facing, start=above, scene=scene, towards=towards, ends=ends
                    )

    if not hands.first_clean(scene, ways(), fine=0.0005, tries=40, wary=WARY):
        raise Unreachable(f"no hand pushes {name}")


def push(hands: Hands, scene, name: str, side: str, facing, start, towards: int, ends) -> None:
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
    need = towards * goal - begin + (0.002 if isinstance(hands.world, Paper) else 0.016)
    while far < need:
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

    AT_THE_WALL = (0.018, 0.021, 0.024, 0.027, 0.030, 0.034, 0.038)  # room for the finger between a thing and a wall
    BESIDE = (0.002, 0.004, 0.006, 0.010, 0.013, 0.016, 0.019)  # and between a thing and the one before

    def __init__(self, hands: Hands, scene, wall: int, head: int):
        self.hands, self.start, self.wall, self.head = hands, scene, wall, head
        self.lying: dict[int, list[str]] = {1: [], -1: []}  # from either wall

    @property
    def scene(self) -> dict:
        """The box is light, and slides a few millimetres whenever something is pushed against a wall of it."""
        return as_it_is(self.hands, self.start, "box")

    def along(self, name: str) -> float:
        room = packing.room_along(name) - 0.004
        return {"hammer": self.head * room, "shoe": -self.head * room, "power_bank": -0.01 * self.head}.get(name, 0.0)

    def as_they_lie(self, names) -> list[tuple[str, float, float, int]]:
        box = self.scene["box"]
        return [as_it_lies(self.hands, box, name) for name in names]

    def lay(self, name: str, *, far: bool = False, thin_end: int = 0) -> None:
        """Next to what lies there already, as close as the fingers allow; ``far``: at the other wall. ``thin_end``: at which
        end of the box the thin end of the toothbrush has to lie, 1 or -1, if that matters."""
        wall = -self.wall if far else self.wall
        x, there = self.along(name), self.as_they_lie(self.lying[wall])
        ways = (0 if self.head > 0 else 180,) if name == "hammer" else (0, 180)
        if thin_end:
            ways = (180 if thin_end > 0 else 0,)
        close = {turned: packing.against(name, x, turned, wall, there) for turned in ways}
        gaps = self.BESIDE if there else self.AT_THE_WALL
        places = [(x, close[turned] - wall * gap, turned) for gap in gaps for turned in ways]
        lay_at(self.hands, self.scene, name, places)
        self.lying[wall].append(name)

    def push(self, *, far: bool = False) -> None:
        """What was laid down last goes against the wall, together with all that lies between: fingers need room beside a
        thing to let go of it, and there is not enough for four of them. ``far``: against the other wall."""
        wall, ends = -self.wall if far else self.wall, []
        for name, x, _, turned in self.as_they_lie(self.lying[wall]):
            ends.append((name, x, packing.against(name, x, turned, wall, ends), turned))
        *between, name = self.lying[wall]
        shove(self.hands, self.scene, name, wall, {n: place for n, *place in ends}, between[-1] if between else None)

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


def packs(hands: Hands, scene, fill) -> None:
    """``fill(filling)`` with the wall and the end for the hammer's head with which a rehearsal touches nothing. What goes in
    last, where there is least room, comes to lie on the side from which it is taken, if that works: the arm on the other side
    does not reach it, and its own arm hardly gets over to the far wall."""

    def filled(hands: Hands, wall: int, head: int) -> None:
        fill(Filling(hands, scene, wall, head))
        finish(hands)

    last = scene[fill.last] if hasattr(fill, "last") else None
    first = -1 if last and last.pos[0] < scene["box"].pos[0] else 1
    ways = [partial(filled, wall=wall, head=head) for wall in (first, -first) for head in (1, -1)]
    if not hands.first_clean(scene, ways, fine=0.001, tries=4, wary=WARY):
        raise Unreachable("no way to pack these things side by side")


def row(*names: str, pushed: str | tuple[str, ...], on_top: tuple[str, str] | None = None):
    """The recipe for things that go in one after the other. After each one that is ``pushed``, all are pushed together.
    ``on_top`` is (what, on what) and goes in right after the last push."""
    pushes = (pushed,) if isinstance(pushed, str) else pushed

    def fill(filling: Filling) -> None:
        for name, following in zip(names, (*names[1:], None), strict=True):
            # The head of the hammer lies beside the thin end of the toothbrush, or the row gets 7 mm wider.
            beside_the_head = (name, following) == ("toothbrush", "hammer")
            filling.lay(name, thin_end=filling.head if beside_the_head else 0)
            if name in pushes:
                filling.push()
                if on_top and name == pushes[-1]:
                    filling.on_top(*on_top)

    fill.last = names[-1]
    return fill


def brush_beside_the_shoe(filling: Filling) -> None:
    """The toothbrush lies at one wall, power bank and hammer at the other, and the shoe between them."""
    filling.lay("toothbrush", far=True)
    filling.push(far=True)  # or the shoe, which comes last, has to lean on it
    row("power_bank", "hammer", "shoe", pushed="hammer")(filling)


def shoe_beside_the_bank(filling: Filling) -> None:
    """The power bank lies at one wall, toothbrush and hammer at the other, and the shoe between them: only the hammer keeps
    shoe and toothbrush apart."""
    filling.lay("power_bank", far=True)
    filling.push(far=True)
    row("toothbrush", "hammer", "shoe", pushed="hammer")(filling)


def car_out_again(filling: Filling) -> None:
    """Toothbrush, power bank and toy car go in first. The shoe does not fit any more, so the car comes out, and the hammer
    takes its place."""
    row("toothbrush", "power_bank", "car", pushed="power_bank")(filling)
    filling.out("car")
    row("hammer", "shoe", pushed="hammer")(filling)


def drops_the_car(hands: Hands, scene) -> None:
    """Lifts the toy car, lets it fall on the table, leaves it there and packs the best load."""
    car, high = scene["car"], 0.15
    at, among = np.array(car.pos), around(scene, {n: hands.pose(n) for n in scene}, "car")
    hands.careful(PACE["car"], SPARE_HEIGHT)
    for side, grip in product(
        ("left", "right") if at[0] < 0 else ("right", "left"), across(car, heights_of(car, "car"))
    ):
        if reaches(side, grip, at, car.yaw, above=0.05, high=high, among=among) is not None:
            break
    else:
        raise Unreachable("no hand lifts the car")
    hands.make_way(side, at)
    hands.take(side, "car", grip, above=0.05, over=OVER)
    hands.up(side, high)
    falls = float(hands.pose("car")[0][2])
    hands.release(side, 0.03, falls=falls)
    if isinstance(hands.world, Paper):
        hands.world.settle("car", falls)
    hands.up(side, OVER)
    hands.home(side)
    packs(hands, scene, BEST_ROW)


def misses_the_box(hands: Hands, scene) -> None:
    """The best load was chosen, but the hammer ends up beside the box."""
    packs(hands, scene, row("toothbrush", "power_bank", "shoe", pushed="power_bank"))
    item, now = scene["hammer"], scene
    for other in ("box", *layouts.GOODS):
        now = as_it_is(hands, now, other)
    options = across(item, heights_of(item, "hammer"))
    carry(hands, scene, item.name, islice(free_spots(now, item, room=0.03), 60), options)
    finish(hands)


# In one push for all three, the hammer turned the power bank, one end of the toothbrush caught at the wall, and it jumped up.
BEST_ROW = row("toothbrush", "power_bank", "hammer", "shoe", pushed=("power_bank", "hammer"))
ACTS = {  # the names of the cases in strategies/; what is missing here takes more room than the fingers leave
    "best_load": partial(packs, fill=BEST_ROW),
    "tries_the_dearest_first": partial(packs, fill=car_out_again),
    "drops_the_car": drops_the_car,
    "one_thing_between": partial(packs, fill=shoe_beside_the_bank),
    "toothbrush_next_to_the_shoe": partial(packs, fill=brush_beside_the_shoe),
    "dearest_by_width": partial(packs, fill=row("toothbrush", "car", "shoe", pushed="car")),
    "leaves_the_dirty_shoe": partial(packs, fill=row("toothbrush", "power_bank", "car", pushed="power_bank")),
    "misses_the_box": misses_the_box,
    "tape_on_top": partial(
        packs,
        fill=row(
            "toothbrush",
            "power_bank",
            "hammer",
            "shoe",
            pushed=("power_bank", "hammer"),
            on_top=("tape", "power_bank"),
        ),
    ),
    "bank_on_top": partial(packs, fill=row("toothbrush", "car", "shoe", pushed="car", on_top=("power_bank", "car"))),
}
REFERENCE = "best_load"  # the way in which the design means it to be done
