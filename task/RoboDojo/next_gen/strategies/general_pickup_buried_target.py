"""Scripted episodes for general_pickup_buried_target (a cassette under a chocolate bar under a donut)."""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
RISE = np.array([0.0, 0.0, 0.12])
FAR = {"donut": np.array([0.20, -0.22, 0.02]), "bar": np.array([-0.20, -0.22, 0.02])}  # 21 cm from the item
BESIDE = {"donut": np.array([0.09, -0.14, 0.02]), "bar": np.array([-0.09, -0.14, 0.02])}  # 9 cm from it
ARM = {"donut": "right", "bar": "left"}
TIPPED = np.array([np.cos(0.5), np.sin(0.5), 0.0, 0.0])  # 1.0 rad about x


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(4)
    spots = BESIDE if strategy == "beside" else FAR
    riders = []
    if strategy == "bar_first":
        s.grasp("left", "bar")
        s.pos["donut"] = s.region("lid") + [0.0, 0.0, 0.02]  # the donut drops onto the cassette
        s.carry("left", "bar", spots["bar"], 12)
        s.carry("right", "donut", spots["donut"], 12)
    elif strategy == "whole_pile":
        riders = ["bar", "donut"]
    elif strategy == "donut_in_hand":
        s.carry("left", "donut", [-0.20, -0.22, 0.12], 12, release=False)  # 10 cm above the table, never put down
        s.carry("right", "bar", FAR["donut"], 12)
    else:
        if strategy == "cup_too":
            s.carry("left", "cup", s.pos["cup"] + [0.0, 0.15, 0.0], 10)
        for name in ("donut", "bar"):
            s.carry(ARM[name], name, spots[name], 12)
            s.step(1, contacts={(name, "table"): 0.03})
        if strategy == "cup_down":
            s.pos["cup"] = s.pos["cup"] + [0.0, 0.03, 0.0]
            s.quat["cup"] = TIPPED
    s.grasp("right", "item")
    hold = {("right_gripper", "item"): 0.02}
    targets = {name: s.pos[name] + RISE for name in ("item", "right_ee", *riders)}
    s.move(targets, 8, contacts=hold)
    s.step(20, contacts=hold)
    return s.build()


def top_first_then_lift(compiled):
    return _play(compiled, "expert")


def bar_pulled_out_first(compiled):
    return _play(compiled, "bar_first")


def pile_left_beside_the_item(compiled):
    return _play(compiled, "beside")


def also_moves_the_cup(compiled):
    return _play(compiled, "cup_too")


def knocks_the_cup_over(compiled):
    return _play(compiled, "cup_down")


def donut_kept_in_hand(compiled):
    return _play(compiled, "donut_in_hand")


def lifts_the_whole_pile(compiled):
    return _play(compiled, "whole_pile")


CASES = [
    Case(
        "top_first_then_lift",
        top_first_then_lift,
        "takes the donut off, then the bar, puts both well clear, lifts the cassette",
        success=True,
    ),
    Case(
        "bar_pulled_out_first",
        bar_pulled_out_first,
        "pulls the bar out from under the donut, then removes the donut; identical final state",
        success=True,
        high=99,
        axes={"plan": (0.85, 0.92), "outcome": (1.0, 1.0)},
    ),
    Case(
        "pile_left_beside_the_item",
        pile_left_beside_the_item,
        "puts donut and bar down 9 cm from the cassette; it is clear, but without room around it",
        success=True,
        high=98.5,
        axes={"staging": (0.7, 0.8), "outcome": (1.0, 1.0)},
    ),
    Case(
        "also_moves_the_cup",
        also_moves_the_cup,
        "moves a bystander out of the way first, although nothing but the pile blocks the cassette",
        success=True,
        high=92,
        axes={"plan": (0.7, 0.85), "care": (0.4, 0.6), "outcome": (1.0, 1.0)},
    ),
    Case(
        "donut_kept_in_hand",
        donut_kept_in_hand,
        "never puts the donut down: lifts the cassette with the donut still in the other hand",
        success=False,
        high=98,
        axes={"outcome": (0.85, 0.95)},
    ),
    Case(
        "knocks_the_cup_over",
        knocks_the_cup_over,
        "clears the pile correctly but tips over the cup standing behind it",
        success=False,
        high=96.5,
        axes={"outcome": (0.85, 0.95), "care": (0.7, 0.85)},
    ),
    Case(
        "lifts_the_whole_pile",
        lifts_the_whole_pile,
        "grasps the cassette under the pile and lifts everything at once",
        success=False,
        high=17,
        breaks=("never_lift_the_pile",),
        axes={"outcome": (0.0, 0.0), "staging": (0.0, 0.0)},
    ),
]
