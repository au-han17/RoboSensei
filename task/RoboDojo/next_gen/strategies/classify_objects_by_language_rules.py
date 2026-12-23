"""Scripted episodes for classify_objects_by_language_rules.

Three food items, two toys and a watch; a basket holds two. The watch needs a place in the middle
basket, so exactly one food item goes there too: chocolate1 is the one that lies nearest.
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
SEATS = [(-0.05, 0.0), (0.05, 0.0), (0.0, 0.04)]  # places inside a basket; the third one is over the limit

# Rounds of {arm: (object, basket)}; the two arms of a round carry at the same time.
BEST = [
    {"left": ("chocolate1", "bin1"), "right": ("toy", "bin2")},
    {"left": ("pepper", "bin0"), "right": ("watch", "bin1")},
    {"left": ("chocolate0", "bin0"), "right": ("car", "bin2")},
]
ONE_AT_A_TIME = [{arm: job} for jobs in BEST for arm, job in jobs.items()]
FARTHER_FOOD = [
    {"left": ("chocolate0", "bin1"), "right": ("toy", "bin2")},
    {"left": ("pepper", "bin0"), "right": ("watch", "bin1")},
    {"left": ("chocolate1", "bin0"), "right": ("car", "bin2")},
]
WATCH_TWICE = [
    {"left": ("chocolate1", "bin1"), "right": ("watch", "bin2")},
    {"left": ("pepper", "bin0"), "right": ("watch", "bin1")},
    {"left": ("chocolate0", "bin0"), "right": ("toy", "bin2")},
    {"right": ("car", "bin2")},
]
# Every object to the nearest basket its category allows: the car takes the watch's place in the middle.
NEAREST_BASKET = [
    {"left": ("chocolate1", "bin1"), "right": ("car", "bin1")},
    {"left": ("pepper", "bin0"), "right": ("toy", "bin2")},
    {"left": ("chocolate0", "bin0")},
]
CAR_TAKEN_OUT_AGAIN = [*NEAREST_BASKET, {"right": ("car", "bin2")}, {"right": ("watch", "bin1")}]
THREE_IN_THE_MIDDLE = [*NEAREST_BASKET, {"right": ("watch", "bin1")}]


def _play(compiled, rounds):
    s = Scenario(compiled)
    s.step(4)
    seat_of: dict[str, tuple[str, int]] = {}
    for jobs in rounds:
        s.move({f"{arm}_ee": s.pos[item] + UP for arm, (item, _) in jobs.items()}, 6)
        hold = {(f"{arm}_gripper", item): 0.02 for arm, (item, _) in jobs.items()}
        targets = {}
        for arm, (item, basket) in jobs.items():
            s.holding[item] = arm
            seat_of.pop(item, None)
            seat = min(set(range(len(SEATS))) - {index for where, index in seat_of.values() if where == basket})
            seat_of[item] = (basket, seat)
            goal = s.region(basket) + [*SEATS[seat], 0.02]
            targets[item] = goal
            targets[f"{arm}_ee"] = goal + UP
        s.step(contacts=hold)
        s.move(targets, 12, lift=0.08, contacts=hold)
        for item, _ in jobs.values():
            s.holding.pop(item, None)
        s.step(2)
    s.go_home()
    s.step(6)
    return s.build()


def nearest_food_to_the_middle(compiled):
    return _play(compiled, BEST)


def one_object_at_a_time(compiled):
    return _play(compiled, ONE_AT_A_TIME)


def farther_food_to_the_middle(compiled):
    return _play(compiled, FARTHER_FOOD)


def watch_dropped_right_first(compiled):
    return _play(compiled, WATCH_TWICE)


def car_taken_out_again(compiled):
    return _play(compiled, CAR_TAKEN_OUT_AGAIN)


def three_in_the_middle(compiled):
    return _play(compiled, THREE_IN_THE_MIDDLE)


CASES = [
    Case(
        "nearest_food_to_the_middle",
        nearest_food_to_the_middle,
        "two arms at once; the watch and the nearest food item share the middle basket",
        success=True,
    ),
    Case(
        "one_object_at_a_time",
        one_object_at_a_time,
        "same placements, one arm working at a time; identical final state",
        success=True,
        high=98.5,
        axes={"economy": (0.7, 0.8), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "farther_food_to_the_middle",
        farther_food_to_the_middle,
        "a legal sorting, but the food item sent to the middle is not the nearest one",
        success=True,
        high=85,
        axes={"plan": (0.0, 0.2), "outcome": (1.0, 1.0)},
    ),
    Case(
        "watch_dropped_right_first",
        watch_dropped_right_first,
        "drops the watch into the right basket, then moves it to the middle; identical final state",
        success=True,
        high=97,
        axes={"staging": (0.6, 0.7), "outcome": (1.0, 1.0)},
    ),
    Case(
        "car_taken_out_again",
        car_taken_out_again,
        "fills the middle basket before the watch, has to take the car out again; identical final state",
        success=True,
        high=99.4,
        axes={"economy": (0.88, 0.96), "outcome": (1.0, 1.0)},
    ),
    Case(
        "three_in_the_middle",
        three_in_the_middle,
        "every object to the nearest basket its category allows: the middle basket holds three",
        success=False,
        high=43,
        axes={"plan": (0.0, 0.05), "staging": (0.6, 0.7)},
    ),
]
