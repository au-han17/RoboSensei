"""Scripted episodes for pour_by_language_recipe.

The recipe: all of bottle b into the right bowl first, then bottle a split between the left and the
middle bowl; bottle c stays where it is. A bottle empties in 8 s (dt = 0.05 s).
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
TILTED = np.array([np.cos(0.6), np.sin(0.6), 0.0, 0.0])  # 1.2 rad about x: the mouth swings towards the robot
LEVEL = np.array([1.0, 0.0, 0.0, 0.0])
REACH = 0.11 * np.sin(1.2)  # horizontal distance from the base of a tilted bottle to its mouth
RATE = 1.0 / 160  # share of a bottle that leaves it per step

WHOLE = ("right", "bottle_b", [("bowl2", 1.0)])
SPLIT = ("left", "bottle_a", [("bowl0", 0.5), ("bowl1", 0.5)])
TOPPED_UP = ("left", "bottle_a", [("bowl0", 0.3), ("bowl1", 0.5), ("bowl0", 0.5)])
UNEVEN = ("left", "bottle_a", [("bowl0", 0.65), ("bowl1", 0.35)])
DRIBBLED = ("left", "bottle_a", [("bowl0", 0.5), ("bowl1", 0.4)])  # a tenth of the bottle is lost between the bowls


class Bar(Scenario):
    """A scenario in which liquid leaves a tilted bottle by itself."""

    def __init__(self, compiled):
        self.flow = None  # (channel, level at which the flow stops, rise per step)
        super().__init__(compiled)

    def step(self, count=1, *, contacts=None):
        for _ in range(count):
            if self.flow is not None:
                name, level, rate = self.flow
                self.channels[name] = min(level, self.channels[name] + rate)
            super().step(1, contacts=contacts)

    def use(self, arm, bottle, pours, righted=True):
        """Take ``bottle``, pour it into each (bowl, level to reach) in turn and stand it back in its place."""
        home = self.pos[bottle].copy()
        hold = {(f"{arm}_gripper", bottle): 0.02}
        self.grasp(arm, bottle)
        for index, (bowl, level) in enumerate(pours):
            spot = self.pos[bowl] + [0.0, REACH, 0.12]  # puts the mouth of the tilted bottle over the bowl
            if index and not righted:  # still tilted on the way to the next bowl: this part lands on the table
                self.flow = ("wrong", 1.0, RATE / 3)
            self.move(
                {bottle: spot, f"{arm}_ee": spot + UP}, 30 if righted or not index else 16, lift=0.03, contacts=hold
            )
            self.quat[bottle] = TILTED
            self.flow = (f"fill/{bowl}", level, RATE)
            while self.channels[f"fill/{bowl}"] < level - 1e-9:
                self.step(contacts=hold)
            self.flow = None
            if righted or index == len(pours) - 1:
                self.quat[bottle] = LEVEL
            self.step(4, contacts=hold)
        self.move({bottle: home, f"{arm}_ee": home + UP}, 30, lift=0.03, contacts=hold)
        self.release(bottle)


def _play(compiled, jobs, touch_third=False, righted=True):
    s = Bar(compiled)
    s.step(4)
    if touch_third:  # picks up the bottle the recipe leaves out, then puts it back unused
        home = s.pos["bottle_c"].copy()
        s.carry("right", "bottle_c", home + [0.0, -0.10, 0.0], 20)
        s.carry("right", "bottle_c", home, 20)
    for job in jobs:
        s.use(*job, righted=righted)
    s.go_home()
    s.step(6)
    return s.build()


def recipe_as_told(compiled):
    return _play(compiled, [WHOLE, SPLIT])


def topped_up(compiled):
    return _play(compiled, [WHOLE, TOPPED_UP])


def third_bottle_picked_up(compiled):
    return _play(compiled, [WHOLE, SPLIT], touch_third=True)


def split_before_the_whole(compiled):
    return _play(compiled, [SPLIT, WHOLE])


def uneven_split(compiled):
    return _play(compiled, [WHOLE, UNEVEN])


def bottle_kept_tilted_between_bowls(compiled):
    return _play(compiled, [WHOLE, DRIBBLED], righted=False)


CASES = [
    Case(
        "recipe_as_told",
        recipe_as_told,
        "right bowl first, then one pour of half a bottle into the left and the middle bowl",
        success=True,
    ),
    Case(
        "topped_up",
        topped_up,
        "the first pour of the split stops at 0.3 and the left bowl is topped up after the middle one; identical bowls at the end",
        success=True,
        high=92.8,
        axes={"staging": (0.43, 0.54), "economy": (0.78, 0.88), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "third_bottle_picked_up",
        third_bottle_picked_up,
        "lifts the bottle the recipe leaves out and puts it back unused before serving; identical bowls at the end",
        success=True,
        high=96.3,
        axes={"plan": (0.62, 0.72), "staging": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "split_before_the_whole",
        split_before_the_whole,
        "splits the first bottle before serving the right bowl; identical bowls at the end, but not the recipe",
        success=False,
        high=94,
        axes={"plan": (0.5, 0.61), "outcome": (1.0, 1.0)},
    ),
    Case(
        "uneven_split",
        uneven_split,
        "the first pour of the split runs on to 0.65, so the middle bowl gets only 0.35",
        success=False,
        high=64,
        axes={"staging": (0.58, 0.69), "outcome": (0.65, 0.76), "plan": (1.0, 1.0)},
    ),
    Case(
        "bottle_kept_tilted_between_bowls",
        bottle_kept_tilted_between_bowls,
        "moves on to the middle bowl without righting the bottle; a tenth of it lands on the table",
        success=False,
        high=72.7,
        axes={"care": (0.25, 0.36), "outcome": (0.74, 0.84), "plan": (1.0, 1.0)},
    ),
]
