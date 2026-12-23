"""Scripted executions of the push-T pilot: the right blocks, the near block, and two half-right ones."""

from __future__ import annotations

from env.process_eval.strategies import Case
from task.RoboDojo.next_gen.pilots import common, scenes

PILOT = "push_T_two_targets"
SCENE = scenes.objects(PILOT)
BIG_GOAL = SCENE["outline_big"]["pos"][:2]
SMALL_GOAL = SCENE["outline_small"]["pos"][:2]
MEDIUM_AT = SCENE["t_medium"]["pos"][:2]
COVER_SHIFT = 0.004  # the medium T hides the small outline when it sits 2 to 6 mm along the stem


def _big_home(s):
    common.slide(
        s, "left", "t_big", BIG_GOAL, yaw_from=SCENE["t_big"]["yaw"], yaw_to=SCENE["outline_big"]["yaw"], steps=16
    )
    s.step(4)


def _small_home(s, via=None, also=None, steps=30):
    start_yaw = SCENE["t_small"]["yaw"]
    if via is not None:
        common.slide(s, "left", "t_small", via, yaw_from=start_yaw, yaw_to=0.0, steps=steps * 2 // 3)
        common.slide(s, "right", "t_small", SMALL_GOAL, steps=steps // 3)
    else:
        common.slide(s, "left", "t_small", SMALL_GOAL, yaw_from=start_yaw, yaw_to=0.0, steps=steps, also=also)
    s.step(4)


def _medium_onto_small_outline(s):
    goal = [SMALL_GOAL[0] + COVER_SHIFT, SMALL_GOAL[1]]
    common.slide(s, "right", "t_medium", goal, yaw_from=SCENE["t_medium"]["yaw"], yaw_to=0.0, steps=12)
    s.step(4)


def right_blocks_with_a_detour(compiled):
    s = common.scenario(compiled, PILOT)
    _big_home(s)
    behind = [MEDIUM_AT[0], MEDIUM_AT[1] + scenes.PUSH_T["upgraded"]["clearance"]]
    _small_home(s, via=behind)
    return common.finish(s)


def near_block_covers_it(compiled):
    s = common.scenario(compiled, PILOT)
    _big_home(s)
    _medium_onto_small_outline(s)
    return common.finish(s)


def covers_then_corrects(compiled):
    s = common.scenario(compiled, PILOT)
    _big_home(s)
    _medium_onto_small_outline(s)
    s.step(10)  # no red rim shows around the block: it is the wrong one
    common.slide(s, "right", "t_medium", [SMALL_GOAL[0] + 0.02, SMALL_GOAL[1] + 0.13], steps=10)
    _small_home(s)
    return common.finish(s)


def straight_through(compiled):
    s = common.scenario(compiled, PILOT)
    _big_home(s)
    _small_home(s, also={"t_medium": [MEDIUM_AT[0] + 0.01, MEDIUM_AT[1] - 0.04]})
    return common.finish(s)


def turns_on_the_outline(compiled):
    s = common.scenario(compiled, PILOT)
    _big_home(s)
    behind = [MEDIUM_AT[0], MEDIUM_AT[1] + scenes.PUSH_T["upgraded"]["clearance"]]
    start_yaw = SCENE["t_small"]["yaw"]
    common.slide(s, "left", "t_small", behind, steps=20)
    common.slide(s, "right", "t_small", SMALL_GOAL, steps=10)
    for _ in range(3):  # arrives still turned by 35 degrees and works the heading out on the spot
        common.slide(s, "right", "t_small", [SMALL_GOAL[0] + 0.02, SMALL_GOAL[1] + 0.015], steps=4)
        common.slide(s, "right", "t_small", SMALL_GOAL, steps=4)
    common.slide(s, "right", "t_small", [SMALL_GOAL[0] + 0.01, SMALL_GOAL[1]], steps=2)
    common.slide(s, "right", "t_small", SMALL_GOAL, yaw_from=start_yaw, yaw_to=0.0, steps=6)
    s.step(4)
    return common.finish(s)


CASES = [
    Case(
        "right_blocks_with_a_detour",
        right_blocks_with_a_detour,
        "big T home, then the small T the long way round the medium T, arriving already turned",
        success=True,
    ),
    Case(
        "near_block_covers_it",
        near_block_covers_it,
        "big T home, then the medium T onto the small outline, which it covers: a third of the pushing",
        success=False,
        high=45,
        axes={"plan": (0.0, 0.0), "outcome": (0.5, 0.5), "care": (0.0, 0.0)},
    ),
    Case(
        "covers_then_corrects",
        covers_then_corrects,
        "the same, then sees no red rim, pushes the medium T off and fetches the small one",
        success=True,
        high=75,
        axes={"plan": (0.0, 0.0), "outcome": (1.0, 1.0), "economy": (0.5, 0.95), "care": (0.0, 0.0)},
    ),
    Case(
        "straight_through",
        straight_through,
        "right blocks, but the small T takes the straight line and shoves the medium T aside",
        success=True,
        high=95,
        axes={"plan": (1.0, 1.0), "care": (0.0, 0.5), "economy": (1.0, 1.0)},
    ),
    Case(
        "turns_on_the_outline",
        turns_on_the_outline,
        "right blocks and route, but the small T arrives 35 degrees off and is worked round on the outline",
        success=True,
        high=92,
        axes={"plan": (1.0, 1.0), "staging": (0.3, 0.85), "economy": (0.5, 0.95)},
    ),
]
