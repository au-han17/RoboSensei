"""Robot motion for the pack pilot: items are taken across their narrow side and laid into the box side by side.

The box has its flaps in front and behind, higher than the walls on its left and right, and the hand is widest in the
direction in which it closes: 17 cm, 7.4 cm above the fingertips. So items point away from the robot in the box, and
the wide part of the hand passes above the low walls.
"""

from __future__ import annotations

from dataclasses import replace
from functools import partial
from itertools import islice, pairwise, permutations

import numpy as np

from task.RoboDojo.next_gen.pilots import arm, layouts
from task.RoboDojo.next_gen.pilots.moves import Grip, Hands, Paper, Unreachable, around, reaches, yaw_of

OVER = 0.17  # the walls are 8 cm high and items hang up to 5 cm below the fingertips
FLOOR = layouts.BOX_BASE
CLEAR = 0.10  # fingertips above this pass over the walls
BEST = layouts.loads()[0][1]
SPARE_HEIGHT = 0.010  # by which a travelling item has to pass over everything in rehearsal
PACE = {
    "shoe": 0.5,
    "car": 0.6,
    "hammer": 0.6,
}  # what is heavy, or like a shoe has sloping sides, slips out of a fast hand
NEARER = (0.07, 0.12)  # how far an item is first drawn towards the arm that cannot lift it high enough where it lies
WALL = layouts.BOX_RIM - layouts.BOX_BASE  # height of the walls on the left and right, above the floor of the box
CLOSE = 0.002  # between items that lie side by side
OPENED = 0.003  # by which each finger moves away from an item to let it go
WARY = {"box": 0.004}  # fingers keep 2 mm off its walls (a rehearsal lets 2 mm pass): pressing on one tips the box
HELD = 0.007  # of an item's height that the fingers need at least
LETTING_GO = (0.002, 0.008, 0.014)  # height above the floor, the lowest that keeps the fingers clear
# Where an item can be held, in shares of its height. Higher up the sides of shoe and toy car lean inwards, and they slip out.
HOLDS = {"shoe": (0.5,), "car": (0.5, 0.65)}
# A hammer is held by its handle, near its balance point: held in the middle, the head pulls it out of the fingers.
HANDLE, HANDLE_THICK, BALANCE = np.array([0.016, 0.013, 0.015]) * layouts.GOODS["hammer"][2][0]
BRUSH_BALANCE = 0.008  # of the toothbrush, from its middle towards the end of the handle


def across(item, heights, pitches=(90, 80, 70, 60, 50)):
    """Fingers on the long sides of an item, at one of the given fingertip heights above its underside."""
    width, shifts = item.size[1] + 2 * OPENED, (0.0, 0.02, -0.02, 0.04, -0.04)
    if item.name == "toothbrush":  # held in the middle, it hung at up to 38 degrees
        shifts = tuple(BRUSH_BALANCE + shift for shift in (0.0, 0.01, -0.01, 0.02, -0.02))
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
        bring(hands, scene, name, goals, options, drops=drops, wary=wary)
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


def pick_and_place(hands: Hands, scene, name, side, grip, to, drop, nearer=0.0) -> None:
    (goal, turned), position = to, hands.pose(name)[0]
    hands.make_way(side, position, goal)
    hands.take(side, name, grip, above=0.05, over=OVER)
    hands.up(side, OVER)
    over_walls(hands, side, scene, position, f"lifting {name}")
    if nearer:
        (tip, facing), base = hands.tip(side), arm.BASE[side][:2]
        back = (base - tip[:2]) / np.linalg.norm(base - tip[:2])
        hands.swing(side, [*(tip[:2] + nearer * back), OVER], facing, over=OVER)
    box = around(scene, {"box": hands.pose("box")})
    hands.put(side, goal, turned, over=OVER, drop=drop, leave=0.05, among=box if in_box(scene, goal) else ())
    hands.up(side, OVER)
    over_walls(hands, side, scene, goal, f"placing {name}")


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


def finger_room(scene, names) -> list[float]:
    """How wide the gaps have to be, from wall to wall, for items that lie side by side in this order."""

    def finger(name: str, height: float) -> float:
        item = scene[name]
        held = item.size[2] * max(HOLDS[name]) if name in HOLDS else max(item.size[2] * 0.5, item.size[2] - HELD)
        below = height - held
        return CLOSE if below <= 0 else OPENED + CLOSE + 0.002 + below / 2

    gaps = [finger(names[0], WALL)]
    for first, second in pairwise(names):
        later, earlier = sorted((first, second), key=lambda n: -scene[n].size[2])
        gaps.append(finger(later, scene[earlier].size[2]))
    return [*gaps, finger(names[-1], WALL)]


def lanes(scene, names) -> dict[str, float]:
    """Middles of the items, front to back, when they lie side by side and go in from the lowest to the highest.

    A gap is as wide as the finger that goes into it last: the further it reaches down behind its neighbour or
    the wall, the thicker it is there. What room is left goes to the two walls.
    """

    gaps, spare = finger_room(scene, names), layouts.BOX_FLOOR[1] - sum(scene[n].size[1] for n in names)
    extra = max(0.0, spare - sum(gaps)) / 2
    gaps = [gap * min(1.0, spare / sum(gaps)) for gap in gaps]
    edge, found = layouts.BOX_FLOOR_AT[1] - layouts.BOX_FLOOR[1] / 2 + extra, {}
    for name, gap in zip(names, gaps, strict=False):
        found[name] = edge + gap + scene[name].size[1] / 2
        edge += gap + scene[name].size[1]
    return found


def apart(scene, names, name: str) -> dict[str, float]:
    """As :func:`lanes`, with all the room that is left on both sides of ``name``, for it has to come out again: next
    to a wall the fingers go down behind it, but above a neighbour as low as the toothbrush or the hammer they pass."""
    width = {n: scene[n].size[1] for n in names}
    spare = layouts.BOX_FLOOR[1] - sum(width.values()) - CLOSE * (len(names) - 1)
    at, edge = names.index(name), layouts.BOX_FLOOR_AT[1] - layouts.BOX_FLOOR[1] / 2
    ahead = {0: spare - CLOSE, len(names) - 1: CLOSE}.get(at, spare / 2)
    found, edge = {}, edge + ahead
    for n in names:
        found[n] = edge + width[n] / 2
        edge += width[n] + CLOSE
    return found


def upwards(scene, spots: dict[str, float]):
    """The items from the lowest to the highest: the fingers pass above what lies there already."""
    return sorted(spots.items(), key=lambda pair: scene[pair[0]].size[2])


def lay(hands: Hands, scene, name: str, middle: float, *, floor: float = FLOOR, fall: float = 0.0) -> None:
    """Lay one item into the box from left to right; it ends anywhere along its lane."""
    box, item = scene["box"], scene[name]
    room = (layouts.BOX_FLOOR[0] - item.size[0]) / 2 - 0.004
    along = layouts.BOX_FLOOR_AT[0]
    parts = HOLDS.get(name, (0.5, 0.65, 0.8, 1.0))
    heights = sorted({min(max(0.006, item.size[2] * part), item.size[2] - HELD) for part in parts})
    goals = [
        (np.array([*(box.rotation @ (along + share * room, middle) + np.array(box.pos[:2])), floor]), box.yaw + turned)
        for share in (0.0, -0.6, 0.6)
        for turned in (0, 180)
    ]
    carry(hands, scene, name, goals, across(item, heights), drops=(fall,) if fall else LETTING_GO)


def finish(hands: Hands) -> None:
    for side in ("left", "right"):
        hands.home(side)


def in_a_row(hands: Hands, scene, names, build, *, last=None) -> None:
    """``build(hands, names)`` with an order from left to right that the arms can reach, ``names`` first. ``last`` is
    what has to come out again: it lies at one end."""
    spare = layouts.BOX_FLOOR[1] - sum(scene[n].size[1] for n in names)
    lacking = {o: max(0.0, sum(finger_room(scene, o)) - spare) for o in permutations(names)}
    orders = [
        o for o in sorted(lacking, key=lambda o: (round(lacking[o], 3), o != names)) if last in (None, o[0], o[-1])
    ]
    fine = 0.001 if len(names) < 4 else 0.003  # four of them may touch as they go in
    if not hands.first_clean(scene, (partial(build, names=o) for o in orders), fine=fine, tries=10, wary=WARY):
        raise Unreachable("no order in which the items can be laid side by side")


def as_it_is(hands: Hands, scene, name: str) -> dict:
    """The scene with one item where it lies now."""
    position, quaternion = hands.pose(name)
    return scene | {name: replace(scene[name], pos=tuple(position), yaw=yaw_of(quaternion))}


def fill_box(hands: Hands, names, scene) -> None:
    for name, middle in upwards(scene, lanes(scene, names)):
        lay(hands, scene, name, middle)


def packs(hands: Hands, scene, names=BEST) -> None:
    in_a_row(hands, scene, names, partial(fill_box, scene=scene))
    finish(hands)


def tape_on_top(hands: Hands, scene) -> None:
    """The tape goes in as well, on top of the power bank."""

    bank, tape = scene["power_bank"], scene["tape"]
    both = replace(bank, size=(*bank.size[:2], bank.size[2] + tape.size[2]))

    def fill(hands: Hands, names) -> None:
        spots = lanes(scene | {"power_bank": both}, names)  # the fingers with the car go down beside the two
        for name in sorted(names, key=lambda n: scene[n].size[2]):
            lay(hands, scene, name, spots[name])
            if name == "power_bank":
                lay(hands, scene, "tape", spots[name], floor=FLOOR + bank.size[2])

    in_a_row(hands, scene, BEST, fill)
    finish(hands)


def changes_its_mind(hands: Hands, scene, *, first, taken_out, then=()) -> None:
    """Packs ``first``, takes one item out of the box again and adds ``then`` in its place."""

    def fill(hands: Hands, names) -> None:
        spots = apart(scene, names, taken_out)
        for name, middle in upwards(scene, spots):
            lay(hands, scene, name, middle)
        out(hands, scene, taken_out)
        for name in then:
            lay(hands, scene, name, spots[taken_out])

    in_a_row(hands, scene, first, fill, last=taken_out)
    finish(hands)


def lets_go(hands: Hands, scene, *, last: str) -> None:
    """One item, the last of all, is let go above the rim of the box."""

    def fill(hands: Hands, names) -> None:
        spots = lanes(scene, names)
        for name in sorted(names, key=lambda n: (n == last, scene[n].size[2])):
            lay(hands, scene, name, spots[name], fall=0.09 if name == last else 0.0)

    in_a_row(hands, scene, BEST, fill)
    finish(hands)


def misses_the_box(hands: Hands, scene) -> None:
    """The power bank ends up beside the box."""
    in_a_row(hands, scene, BEST[:-1], partial(fill_box, scene=scene))
    item, now = scene["power_bank"], scene
    for other in layouts.GOODS:
        now = as_it_is(hands, now, other)
    carry(hands, scene, item.name, islice(free_spots(now, item, room=0.03), 60), across(item, (item.size[2] - HELD,)))
    finish(hands)


ACTS = {  # the names of the cases in strategies/; the toothbrush cannot be taken out from between three other items
    "best_load": packs,
    "other_order": partial(packs, names=BEST[::-1]),
    "tape_on_top": tape_on_top,
    "hammer_out_before_the_car": partial(
        changes_its_mind, first=("shoe", "power_bank", "hammer"), taken_out="hammer", then=("car",)
    ),
    "lets_go_at_the_rim": partial(lets_go, last="power_bank"),
    "drops_the_car": partial(lets_go, last="car"),
    "hammer_for_the_car": partial(packs, names=("shoe", "hammer", "power_bank")),
    "leaves_the_dirty_shoe": partial(packs, names=("toothbrush", "car", "power_bank")),
    "leaves_shoe_and_car": partial(packs, names=("toothbrush", "hammer", "power_bank")),
    "shoe_and_power_bank": partial(packs, names=("shoe", "power_bank")),
    "adds_the_toothbrush": partial(packs, names=("shoe", "car", "toothbrush", "power_bank")),
    "misses_the_box": misses_the_box,
    "four_dearest": partial(packs, names=("shoe", "toothbrush", "car", "hammer")),
}
