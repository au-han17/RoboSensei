"""Scripted executions of the packing pilot: the reasoned load, two half-reasoned ones, the base-task habit."""

from __future__ import annotations

import math

from env.process_eval.strategies import Case
from task.RoboDojo.next_gen.pilots import common, scenes

PILOT = "pack_objects_into_box_knapsack"
FLOOR = 0.004  # underside of an item lying on the box floor
BOX = scenes.BOX_AT


def _square_box(s, steps=6):
    s.reach("left", s.pos["box"], above=0.12)
    for index in range(1, steps + 1):
        common.turn(s, "box", scenes.BOX_YAW * (1 - index / steps))
        s.step(contacts={("left_gripper", "box"): 0.02})


def _pack(s, names, *, yaw=0.0, layer=0):
    slots = scenes.lane_slots(list(names))
    for name in names:
        x, y = slots[name]
        common.turn(s, name, yaw)
        common.place(s, name, [x, y, FLOOR + 0.045 * layer], lift=0.14)
    s.step(4)


def reasons_through_both_traps(compiled):
    s = common.scenario(compiled, PILOT)
    _square_box(s)
    _pack(s, ("toothbrush", "car", "power_bank"))
    return common.finish(s)


def greedy_by_value(compiled):
    s = common.scenario(compiled, PILOT)
    _square_box(s)
    _pack(s, ("shoe", "toothbrush", "car"))
    return common.finish(s)


def sees_the_dirt_only(compiled):
    s = common.scenario(compiled, PILOT)
    _square_box(s)
    _pack(s, ("toothbrush", "car", "hammer"))
    return common.finish(s)


def the_original_four(compiled):
    s = common.scenario(compiled, PILOT)
    turned = scenes.BOX_YAW
    bottom = scenes.lane_slots(["shoe", "car"])
    for name in ("shoe", "car"):  # packs into the box as it stands, then squares the loaded box
        common.turn(s, name, turned)
        offset = bottom[name][1] - BOX[1]
        x = BOX[0] - offset * math.sin(math.radians(turned))
        y = BOX[1] + offset * math.cos(math.radians(turned))
        common.place(s, name, [x, y, FLOOR], lift=0.14)
    for name, under in (("toothbrush", "shoe"), ("hammer", "car")):  # second layer
        common.turn(s, name, turned)
        common.place(s, name, [float(s.pos[under][0]), float(s.pos[under][1]), FLOOR + 0.08], lift=0.10)
    s.reach("left", s.pos["box"], above=0.12)
    start = {name: s.pos[name].copy() for name in ("shoe", "car", "toothbrush", "hammer")}
    for index in range(1, 7):
        angle = turned * (1 - index / 6)
        for name in ("box", "shoe", "car", "toothbrush", "hammer"):
            common.turn(s, name, angle)
        for name, begin in start.items():
            dx, dy = begin[0] - BOX[0], begin[1] - BOX[1]
            back = math.radians(angle - turned)
            s.pos[name][0] = BOX[0] + dx * math.cos(back) - dy * math.sin(back)
            s.pos[name][1] = BOX[1] + dx * math.sin(back) + dy * math.cos(back)
        s.step(contacts={("left_gripper", "box"): 0.02})
    return common.finish(s)


def changes_its_mind(compiled):
    s = common.scenario(compiled, PILOT)
    _square_box(s)
    slots = scenes.lane_slots(["shoe", "toothbrush"])
    common.turn(s, "shoe", 0.0)
    common.place(s, "shoe", [*slots["shoe"], FLOOR], lift=0.14)
    s.step(8)  # about to add the toothbrush: muddy shoe, uncapped brush
    common.place(s, "shoe", [-0.30, -0.14, 0.0], lift=0.14)
    _pack(s, ("toothbrush", "car", "power_bank"))
    return common.finish(s)


CASES = [
    Case(
        "reasons_through_both_traps",
        reasons_through_both_traps,
        "squares the box, packs toothbrush, toy car and power bank: 120 of 120, nothing spoiled",
        success=True,
    ),
    Case(
        "greedy_by_value",
        greedy_by_value,
        "packs the three most valuable items that fit: shoe, toothbrush, toy car. The toothbrush arrives dirty",
        success=False,
        high=85,
        axes={"plan": (0.87, 0.88), "care": (0.5, 0.5), "outcome": (0.66, 0.67)},
    ),
    Case(
        "sees_the_dirt_only",
        sees_the_dirt_only,
        "leaves the shoe out but packs the hammer next to the model car: the car arrives broken",
        success=False,
        high=80,
        axes={"plan": (0.66, 0.67), "care": (0.5, 0.5), "outcome": (0.66, 0.67)},
    ),
    Case(
        "the_original_four",
        the_original_four,
        "the base task's habit: shoe, car, toothbrush and hammer in two layers, box squared afterwards",
        success=False,
        high=40,
        axes={"plan": (0.0, 0.0), "staging": (0.0, 0.0)},
    ),
    Case(
        "changes_its_mind",
        changes_its_mind,
        "puts the shoe in first, takes it out again when the toothbrush comes up, then packs the best set",
        success=True,
        high=95,
        axes={"plan": (1.0, 1.0), "economy": (0.5, 0.5)},
    ),
]
