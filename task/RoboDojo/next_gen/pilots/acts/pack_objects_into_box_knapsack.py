"""Robot motion for the pack pilot: items are taken across their narrow side and laid into the box in a row."""

from __future__ import annotations

from functools import partial

import numpy as np

from task.RoboDojo.next_gen.pilots import arm, layouts
from task.RoboDojo.next_gen.pilots.moves import Grip, Hands, Unreachable, reaches, yaw_of

OVER = 0.20  # the walls are 10 cm high and items hang up to 5 cm below the fingertips
FLOOR = layouts.BOX_BASE
RIM = 0.104 - 0.0735  # fingertips this high keep the wide part of the hand above the walls
CLEAR = 0.115  # fingertips above this pass over the walls
BEST = ("car", "power_bank", "toothbrush")


def across(item, heights, pitches=(90, 80, 70, 60, 50)):
    """Fingers on the long sides of an item, at one of the given fingertip heights above its underside."""
    for height in heights:
        for shift in (0.0, 0.02, -0.02, 0.04, -0.04):
            for pitch in pitches:
                for angle in (90.0, 270.0):
                    rotation = arm.down(angle) if pitch == 90 else arm.hand(pitch, angle)
                    offset = np.array([shift, 0.0, height + arm.TIP - arm.GRASP])
                    yield Grip(offset, rotation, min(item.size[1] + 0.012, arm.OPENING))


def carry(hands: Hands, scene, name: str, goals, options, *, drop: float) -> None:
    """Like ``bring``; where no grasp serves both ends, the item is first set down in front to change the grip."""
    options, goals = list(options), list(goals)
    try:
        bring(hands, scene, name, goals, options, drop=drop)
    except Unreachable:
        front = sorted(free_spots(scene, scene[name]), key=lambda spot: abs(spot[0][0]) + 2 * abs(spot[0][1] + 0.24))
        for spot in front[:40]:
            if any(way(scene, name, spot, goals, options)):
                bring(hands, scene, name, [spot], options, drop=0.002)
                bring(hands, scene, name, goals, options, drop=drop)
                return
        raise


def way(scene, name, spot, goals, options):
    """Whether some grasp reaches an item at ``spot`` and one of ``goals``."""
    for side in ("left", "right"):
        for grip in options:
            if reaches(side, grip, *spot, above=0.05) is not None:
                for goal in goals:
                    yield reaches(side, grip, *goal, above=0.05, high=lift(scene, goal[0])) is not None


def bring(hands: Hands, scene, name: str, goals, options, *, drop: float) -> None:
    """One pick and one place, at the first of ``goals`` (position, yaw) an arm can serve. At the end that lies in the box, the hand has to rise over the walls."""
    position, quaternion = hands.pose(name)
    yaw = yaw_of(quaternion)
    sides = ("left", "right") if position[0] < 0 else ("right", "left")
    options = list(options)
    start = (position, yaw, lift(scene, position))
    options = [
        (side, grip)
        for grip in options
        for side in sides
        if reaches(side, grip, *start[:2], above=0.05, high=start[2]) is not None
    ]
    for goal, turned in goals:
        end = (goal, turned, lift(scene, goal))
        if picked := next((o for o in options if reaches(*o, *end[:2], above=0.05, high=end[2]) is not None), None):
            break
    else:
        raise Unreachable(f"{name} from {np.round(position[:2], 2).tolist()}, {len(options)} grasps")
    side, grip = picked
    other = "left" if side == "right" else "right"
    if np.abs(hands.joints[other]).max() > 0.01:
        hands.home(other)
    hands.take(side, name, grip, above=0.05, over=OVER)
    hands.up(side, OVER)
    over_walls(hands, side, scene, position, f"lifting {name}")
    hands.put(side, goal, turned, over=OVER, drop=drop, leave=0.05)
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


def free_spots(scene, item, room: float = 0.03):
    """Places on the table for the worthless item, clear of everything, nearest to the box first."""
    others = [other for name, other in scene.items() if name != item.name]
    box = np.array(scene["box"].pos[:2])
    spots = [np.array([x, y, 0.0]) for x in np.arange(-0.42, 0.421, 0.03) for y in np.arange(-0.30, 0.001, 0.03)]
    for spot in sorted(spots, key=lambda spot: float(np.linalg.norm(spot[:2] - box))):
        for yaw in (0.0, 45.0, 90.0, 135.0):
            there = layouts.lying(item.name, item.asset, spot[:2], yaw)
            if all(layouts.clear(there, other) >= room for other in others):
                yield spot, yaw
                yield spot, yaw + 180.0


def tape_out(hands: Hands, scene) -> None:
    tape = scene["tape"]
    # The tape lies across the corners, and so does the hand: it fits between the walls down to the floor.
    carry(hands, scene, "tape", free_spots(scene, tape), across(tape, (0.004, 0.010)), drop=0.002)


def lanes(scene, names) -> dict[str, float]:
    """Middles of the items along the box when they lie side by side with equal gaps."""
    slack = (layouts.BOX_FLOOR[0] - sum(scene[n].size[1] for n in names)) / (len(names) + 1)
    edge, found = layouts.BOX_FLOOR_AT[0] - layouts.BOX_FLOOR[0] / 2 + slack, {}
    for name in names:
        found[name] = edge + scene[name].size[1] / 2
        edge += scene[name].size[1] + slack
    return found


def lay(hands: Hands, scene, name: str, middle: float, *, floor: float = FLOOR, fall: float = 0.0) -> None:
    """Lay one item into the box, pointing away from the robot like the hand; it ends anywhere along its lane."""
    box, item = scene["box"], scene[name]
    room = (layouts.BOX_FLOOR[1] - item.size[0]) / 2 - 0.004
    height = min(max(0.006, item.size[2] * 0.5, RIM - 0.002), item.size[2] - 0.008)
    goals = [
        (np.array([*(box.rotation @ (middle, share * room) + np.array(box.pos[:2])), floor]), box.yaw + turned)
        for share in (0.0, -0.5, 0.5, -1.0, 1.0)
        for turned in (90, -90)
    ]
    carry(hands, scene, name, goals, across(item, (height,)), drop=fall or max(0.002, RIM - floor - height))


def finish(hands: Hands) -> None:
    for side in ("left", "right"):
        hands.home(side)


def packs(hands: Hands, scene, names=BEST) -> None:
    tape_out(hands, scene)
    for name, middle in lanes(scene, names).items():
        lay(hands, scene, name, middle)
    finish(hands)


def leaves_the_tape(hands: Hands, scene) -> None:
    """The tape goes to the side of the box instead of out of it, and the power bank has no room."""
    tape = scene["tape"]
    spots = lanes(scene, ("tape", "toothbrush", "car"))
    for name, middle in spots.items():
        if name == "tape":
            box = scene["box"]
            goals = [
                (np.array([*(box.rotation @ (middle, y) + np.array(box.pos[:2])), FLOOR]), box.yaw + turned)
                for y in (0.0, -0.03, 0.03)
                for turned in (90, -90)
            ]
            carry(hands, scene, name, goals, across(tape, (0.004, 0.010)), drop=0.03)
        else:
            lay(hands, scene, name, middle)
    finish(hands)


def packs_on_top_of_the_tape(hands: Hands, scene) -> None:
    for name, middle in lanes(scene, BEST).items():
        lay(hands, scene, name, middle, floor=FLOOR + scene["tape"].size[2])
    finish(hands)


def clears_the_tape_late(hands: Hands, scene) -> None:
    spots = lanes(scene, BEST)
    lay(hands, scene, "power_bank", spots["power_bank"], floor=FLOOR + scene["tape"].size[2])
    bank = scene["power_bank"]
    carry(hands, scene, "power_bank", free_spots(scene, bank), across(bank, (bank.size[2] * 0.5,)), drop=0.002)
    packs(hands, scene)


def swaps_the_hammer_late(hands: Hands, scene) -> None:
    tape_out(hands, scene)
    for name, middle in lanes(scene, ("car", "hammer", "toothbrush")).items():
        lay(hands, scene, name, middle)
    hammer = scene["hammer"]
    carry(hands, scene, "hammer", free_spots(scene, hammer), across(hammer, (hammer.size[2] * 0.5,)), drop=0.002)
    lay(hands, scene, "power_bank", lanes(scene, ("car", "hammer", "toothbrush"))["hammer"])
    finish(hands)


def drops_the_car(hands: Hands, scene) -> None:
    tape_out(hands, scene)
    spots = lanes(scene, BEST)
    for name in ("power_bank", "toothbrush"):
        lay(hands, scene, name, spots[name])
    lay(hands, scene, "car", spots["car"], fall=0.09)
    finish(hands)


ACTS = {
    "best_set": packs,
    "best_set_crosswise": partial(packs, names=("toothbrush", "car", "power_bank")),
    "most_expensive_set": partial(packs, names=("car", "shoe", "toothbrush")),
    "hammer_beside_the_car": partial(packs, names=("car", "hammer", "toothbrush")),
    "shoe_and_car": partial(packs, names=("car", "shoe")),
    "leaves_the_tape": leaves_the_tape,
    "packs_on_top_of_the_tape": packs_on_top_of_the_tape,
    "clears_the_tape_late": clears_the_tape_late,
    "swaps_the_hammer_late": swaps_the_hammer_late,
    "drops_the_car": drops_the_car,
}
