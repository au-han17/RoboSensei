"""Scripted executions of the align pilot: the intended plan, the two lures, two ways to spoil the push."""

from __future__ import annotations

from env.process_eval.strategies import Case
from task.RoboDojo.next_gen.pilots import common, scenes

PILOT = "align_blocks_tri_plane"
H = scenes.STAND_H
FRONT = scenes.FRONT_EDGE
ROW = scenes.ALIGN["upgraded"]["row"]
EDGE = {"big0": 0.04, "small0": 0.03, "small1": 0.03, "big1": 0.04}
RULER_HALF = 0.0135  # half the depth of the set square
GRIP = {("right_gripper", "ruler"): 0.02}


def _sweep(s, start_face, end_face, height, *, steps=14, shove=None, release=True):
    """Push from the robot's side: the far face of the set square goes from ``start_face`` to ``end_face`` (y).

    A block is caught when the face reaches it and then rides in front of it. ``shove`` drags a
    stand along by that many metres over the stroke.
    """
    if s.holding.get("ruler") != "right":
        s.grasp("right", "ruler")
    x = scenes.LONG_STAND["center"][0]
    here = [x, start_face - RULER_HALF, height]
    s.move({"ruler": here, "right_ee": [here[0], here[1], height + 0.10]}, 10, lift=0.04, contacts=GRIP)
    stand_start = None if shove is None else s.pos["long_stand"].copy()
    for index in range(1, steps + 1):
        alpha = index / steps
        face = start_face + (end_face - start_face) * alpha
        touching = dict(GRIP)
        for name, edge in EDGE.items():
            if face >= s.pos[name][1] - edge / 2 - 1e-9:
                s.pos[name][1] = face + edge / 2
                touching[("ruler", name)] = 0.02
        s.pos["ruler"][1] = face - RULER_HALF
        s.pos["right_ee"][1] = face - RULER_HALF
        if shove is not None:
            s.pos["long_stand"][1] = stand_start[1] + alpha * shove
        s.step(contacts=touching)
    if release:
        s.release("ruler")


def _to_long_stand(s, names, row=None):
    for name in names:
        x, y = (row or ROW)[name]
        common.place(s, name, [x, y, H], lift=0.04)
    s.step(6)


def long_stand_one_push(compiled):
    s = common.scenario(compiled, PILOT)
    _to_long_stand(s, ("big0", "small0", "small1"))
    _sweep(s, FRONT - 0.01, FRONT + 0.015, H)
    return common.finish(s)


def table_has_most_room(compiled):
    s = common.scenario(compiled, PILOT)
    row = {"big1": (0.165, -0.125), "big0": (0.035, -0.125), "small0": (0.125, -0.130)}
    for name, (x, y) in row.items():
        common.place(s, name, [x, y, 0.0], lift=0.04)
    s.step(6)
    _sweep(s, -0.155, -0.135, 0.0)
    return common.finish(s)


def joins_the_two_first(compiled):
    s = common.scenario(compiled, PILOT)
    over_short_stand = [*scenes.SHORT_STAND["center"], H + 0.05]
    s.carry("right", "small1", over_short_stand, lift=0.03, release=False)
    s.step(10)  # no free spot to set it down
    s.carry("right", "small1", [*ROW["small1"], H], lift=0.02)
    _to_long_stand(s, ("big0", "small0"))
    _sweep(s, FRONT - 0.01, FRONT + 0.015, H)
    return common.finish(s)


SCATTERED = {"big0": (-0.047, FRONT + 0.060), "small0": (-0.008, FRONT + 0.030), "small1": (0.085, FRONT + 0.075)}


def scattered_then_long_push(compiled):
    s = common.scenario(compiled, PILOT)
    _to_long_stand(s, ("big0", "small0", "small1"), SCATTERED)
    _sweep(s, FRONT - 0.01, FRONT + 0.064, H, steps=24, shove=0.03)
    return common.finish(s)


def straightens_by_hand(compiled):
    s = common.scenario(compiled, PILOT)
    _to_long_stand(s, ("big0", "small0", "small1"), SCATTERED)
    _sweep(s, FRONT - 0.01, FRONT + 0.005, H, steps=6)  # a tap: only the front block is touched
    line = float(s.pos["big1"][1])
    for name in ("big0", "small0", "small1"):
        common.place(s, name, [SCATTERED[name][0], line - (0.04 - EDGE[name]) / 2, H], lift=0.03, arm="left")
    _sweep(s, FRONT - 0.005, FRONT + 0.012, H, steps=6)  # a second tap so that every block was touched
    return common.finish(s)


CASES = [
    Case(
        "long_stand_one_push",
        long_stand_one_push,
        "carries the two blocks across the gap and the light block up, sets them in a rough row, pushes once",
        success=True,
    ),
    Case(
        "table_has_most_room",
        table_has_most_room,
        "gathers on the table because it has the most room: both heavy blocks come down 7.8 cm",
        success=True,
        high=80,
        axes={"plan": (0.0, 0.05), "outcome": (1.0, 1.0), "economy": (0.3, 0.75)},
    ),
    Case(
        "joins_the_two_first",
        joins_the_two_first,
        "takes the table block to the stand that already holds two, finds no room, then uses the long stand",
        success=True,
        high=98,
        axes={"plan": (1.0, 1.0), "economy": (0.4, 0.9)},
    ),
    Case(
        "scattered_then_long_push",
        scattered_then_long_push,
        "right surface, but the blocks are dropped anywhere on it: a long push that also shoves the stand",
        success=True,
        high=92,
        axes={"plan": (1.0, 1.0), "staging": (0.0, 0.6), "care": (0.2, 0.8)},
    ),
    Case(
        "straightens_by_hand",
        straightens_by_hand,
        "taps the row once, then lines the blocks up by hand and taps again",
        success=False,
        high=70,
        breaks=("hands_off_after_the_push_starts",),
    ),
]
