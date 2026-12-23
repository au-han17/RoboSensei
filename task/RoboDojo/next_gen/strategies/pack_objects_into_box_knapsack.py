"""Scripted episodes for pack_objects_into_box_knapsack, paced at about six seconds per object.

Example scene: six objects of 4.15 l around a box that takes 2.75 l. Everything but the speaker
(2.71 l, priority 13 of 15) is the best set. The box lies with its long side along y; the two flat
items go to the bottom, the shoe beside them, the car and the bear on top.
"""

import numpy as np

from env.process_eval.geometry import yaw_to_quat
from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
SPOT = {  # where an object lies in the box, relative to the middle of its bottom
    "toothbrush": (-0.045, -0.06, 0.02),
    "hammer": (-0.045, 0.06, 0.02),
    "shoe": (0.035, -0.06, 0.05),
    "car": (0.035, 0.07, 0.04),
    "bear": (-0.03, 0.0, 0.10),
    "speaker": (0.0, 0.0, 0.16),  # on top of the others, its middle above the rim line
}
SPEAKER_ALONE = (0.03, 0.06, 0.07)  # where the speaker sits while there is still room for it

FLAT_FIRST = ["toothbrush", "hammer", "shoe", "car", "bear"]
BULKY_FIRST = ["shoe", "bear", "car", "hammer", "toothbrush"]
SMALL_ONES = ["toothbrush", "hammer", "car", "bear"]


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(4)
    table = {name: s.pos[name].copy() for name in SPOT}

    def arm_for(item, goal):
        return "left" if (s.pos[item][0] + goal[0]) / 2 < 0 else "right"

    def put_in(item, spot=None, yaw=0.0, steps=110):
        goal = s.region("box_in") + np.array(spot or SPOT[item])
        arm = arm_for(item, goal)
        s.grasp(arm, item)
        hold = {(f"{arm}_gripper", item): 0.02}
        s.quat[item] = yaw_to_quat(yaw)
        s.move({item: goal, f"{arm}_ee": goal + UP}, steps, lift=0.20, contacts=hold)
        s.step(1, contacts={**hold, tuple(sorted((item, "box"))): 0.05})
        s.release(item)

    def take_out(item, steps=110):
        arm = arm_for(item, table[item])
        s.grasp(arm, item)
        hold = {(f"{arm}_gripper", item): 0.02}
        s.move({item: table[item], f"{arm}_ee": table[item] + UP}, steps, lift=0.20, contacts=hold)
        s.release(item)

    if strategy == "expert":
        for item in FLAT_FIRST:
            put_in(item)
    elif strategy == "bulky_first":
        for item in BULKY_FIRST:
            put_in(item)
    elif strategy == "repack":  # the speaker goes in early, blocks the shoe and the bear and has to come out again
        put_in("toothbrush")
        put_in("hammer")
        put_in("speaker", SPEAKER_ALONE)
        put_in("car")
        put_in("shoe", (0.03, 0.06, 0.16))  # ends on top of the speaker, its middle above the rim line
        take_out("shoe")
        take_out("speaker")
        put_in("shoe")
        put_in("bear")
    elif strategy == "skewed":
        for item in FLAT_FIRST:
            put_in(item, yaw=0.9 if item in ("toothbrush", "hammer", "shoe") else 0.0)
    elif strategy == "everything":
        for item in [*FLAT_FIRST, "speaker"]:
            put_in(item)
    elif strategy == "speaker_for_bear":  # five objects below the rim line, 12 of 13 priority points
        for item in ["toothbrush", "hammer", "shoe", "car"]:
            put_in(item)
        put_in("speaker", SPOT["bear"])
    else:  # small_ones: four objects that fit easily, 9 of 13 priority points
        for item in SMALL_ONES:
            put_in(item)
    s.go_home()
    s.step(6)
    return s.build()


def flat_first_best_set(compiled):
    return _play(compiled, "expert")


def bulky_first(compiled):
    return _play(compiled, "bulky_first")


def speaker_in_and_out_again(compiled):
    return _play(compiled, "repack")


def long_items_across_the_box(compiled):
    return _play(compiled, "skewed")


def everything_piled_in(compiled):
    return _play(compiled, "everything")


def speaker_instead_of_the_bear(compiled):
    return _play(compiled, "speaker_for_bear")


def only_the_small_ones(compiled):
    return _play(compiled, "small_ones")


CASES = [
    Case(
        "flat_first_best_set",
        flat_first_best_set,
        "everything but the speaker, flat items first, long items along the box",
        success=True,
    ),
    Case(
        "bulky_first",
        bulky_first,
        "the same five objects, shoe and bear first and the two flat items last; identical final state",
        success=True,
        high=91,
        axes={"plan": (0.7, 0.8), "staging": (0.45, 0.55), "outcome": (1.0, 1.0)},
    ),
    Case(
        "speaker_in_and_out_again",
        speaker_in_and_out_again,
        "packs the speaker early, finds the shoe sticking out, takes both out and repacks; identical final state",
        success=True,
        high=97,
        axes={"economy": (0.5, 0.7), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "long_items_across_the_box",
        long_items_across_the_box,
        "best set in the best order, but toothbrush, hammer and shoe lie 0.9 rad across the box",
        success=True,
        high=98,
        axes={"staging": (0.6, 0.7), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "everything_piled_in",
        everything_piled_in,
        "all six objects; the speaker ends on top of the pile and sticks out over the rim",
        success=False,
        high=75,
    ),
    Case(
        "speaker_instead_of_the_bear",
        speaker_instead_of_the_bear,
        "five objects below the rim line, but the speaker is among them and the bear is not (3.16 l declared)",
        success=False,
        high=88,
        axes={"plan": (0.2, 0.3)},
    ),
    Case(
        "only_the_small_ones",
        only_the_small_ones,
        "toothbrush, hammer, car and bear: fits easily but leaves the shoe, the most valuable object, out",
        success=False,
        high=50,
    ),
]
