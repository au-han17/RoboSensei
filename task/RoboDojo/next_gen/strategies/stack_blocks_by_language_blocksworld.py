"""Scripted episodes for stack_blocks_by_language_blocksworld.

The left pad starts with cube0, cube1, cube2 (bottom to top), cube3 lies on the table, and the stack
asked for is cube2, cube0, cube3, cube1. All three stacked cubes have to come off before cube2 can
go to the bottom, so seven moves are the minimum.
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
PARK = {"a": (0.0, -0.27, 0.02), "b": (-0.24, -0.22, 0.02)}  # two free spots on the table
REBUILD = [("cube2", "site0"), ("cube0", "site0"), ("cube3", "site0"), ("cube1", "site0")]
BEST = [("cube2", "site1"), ("cube1", "a"), ("cube0", "b"), *REBUILD]
# cube1 is parked on top of cube2, which is needed first: it has to be moved once more
BURIED = [("cube2", "site1"), ("cube1", "site1"), ("cube0", "b"), ("cube1", "a"), *REBUILD]
# the whole stack is moved over to the right pad before the rebuilding starts
MOVED_OVER = [("cube2", "site1"), ("cube1", "site1"), ("cube0", "site1"), ("cube0", "b"), ("cube1", "a"), *REBUILD]
# cube1 is lifted with cube2 still on it: six grasps
PAIR = [("cube1", "site1", "cube2"), ("cube0", "b"), *REBUILD]
# cube0 leaves the pad in one hand while the other brings cube2 back
TWO_ARMS = [("cube2", "site1"), ("cube1", "a"), [("cube0", "b"), ("cube2", "site0")], *REBUILD[1:]]
ON_THE_RIGHT_PAD = [("cube2", "site1"), ("cube1", "a"), ("cube0", "site1"), ("cube3", "site1"), ("cube1", "site1")]


def _play(compiled, moves, last_offset=0.0, first_carry=12):
    """``moves``: (cube, where to) one after the other; a list of them is carried out at the same time.

    A third entry names a cube that lies on the one being moved and rides along. ``last_offset``
    lets the last cube land that far off the centre before it is pushed straight; ``first_carry``
    is the number of steps the first move takes.
    """
    s = Scenario(compiled)
    height = {"site0": 3, "site1": 0}
    seat = {"cube0": "site0", "cube1": "site0", "cube2": "site0"}
    s.step(4)
    for index, move in enumerate(moves):
        jobs = move if isinstance(move, list) else [move]
        targets, hold = {}, {}
        for cube, where, *riders in jobs:
            for name in (cube, *riders):
                if seat.get(name) in height:
                    height[seat[name]] -= 1
            goal = (
                np.array(PARK[where]) if where in PARK else s.region(where) + [0.0, 0.0, 0.02 + 0.035 * height[where]]
            )
            if index == len(moves) - 1:
                goal = goal + [last_offset, 0.0, 0.0]
            arm = "left" if (s.pos[cube][0] + goal[0]) / 2 < 0 else "right"
            s.grasp(arm, cube)
            hold[(f"{arm}_gripper", cube)] = 0.02
            targets[f"{arm}_ee"] = goal + UP
            for level, name in enumerate((cube, *riders)):  # a rider is not held: it stays on the cube below
                targets[name] = goal + [0.0, 0.0, 0.035 * level]
                seat[name] = where
                if where in height:
                    height[where] += 1
        s.move(targets, first_carry if index == 0 else 12, lift=0.08, contacts=hold)
        for cube, *_ in jobs:
            s.release(cube)
    if last_offset:  # pushes the top cube straight after it has landed
        top = moves[-1][0]
        s.carry("left", top, s.pos[top] - [last_offset, 0.0, 0.0], 4, lift=0.0)
    s.go_home()
    s.step(6)
    return s.build()


def seven_moves(compiled):
    return _play(compiled, BEST)


def cube_parked_on_the_one_needed_first(compiled):
    return _play(compiled, BURIED)


def stack_moved_over_first(compiled):
    return _play(compiled, MOVED_OVER)


def last_cube_lands_off_centre(compiled):
    return _play(compiled, BEST, last_offset=0.015)


def two_cubes_in_one_grasp(compiled):
    return _play(compiled, PAIR)


def two_cubes_carried_slowly(compiled):
    return _play(compiled, PAIR, first_carry=400)


def two_arms_at_once(compiled):
    return _play(compiled, TWO_ARMS)


def built_on_the_right_pad(compiled):
    return _play(compiled, ON_THE_RIGHT_PAD)


CASES = [
    Case(
        "seven_moves",
        seven_moves,
        "parks cube2 on the right pad and the other two on the table, then rebuilds: seven moves",
        success=True,
    ),
    Case(
        "cube_parked_on_the_one_needed_first",
        cube_parked_on_the_one_needed_first,
        "parks cube1 on cube2 and has to move it again: same stack, eight moves",
        success=True,
        high=98.9,
        axes={"plan": (0.81, 0.9), "economy": (0.87, 0.96), "outcome": (1.0, 1.0)},
    ),
    Case(
        "stack_moved_over_first",
        stack_moved_over_first,
        "moves the whole stack to the right pad, then takes it apart again to rebuild: same stack, nine moves",
        success=True,
        high=95.1,
        axes={"plan": (0.66, 0.76), "economy": (0.8, 0.9), "outcome": (1.0, 1.0)},
    ),
    Case(
        "last_cube_lands_off_centre",
        last_cube_lands_off_centre,
        "seven moves, but the top cube lands 1.5 cm off and is pushed straight afterwards: same stack",
        success=True,
        high=97.4,
        axes={"staging": (0.57, 0.68), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "two_cubes_in_one_grasp",
        two_cubes_in_one_grasp,
        "lifts cube1 with cube2 still on it and finishes in six grasps",
        success=False,
        high=76,
        breaks=("only_a_clear_cube_is_moved",),
        axes={"outcome": (0.35, 0.45)},
    ),
    Case(
        "two_cubes_carried_slowly",
        two_cubes_carried_slowly,
        "the same two cubes in one grasp, carried over at less than 2 cm/s for twenty seconds",
        success=False,
        high=60,
        breaks=("only_a_clear_cube_is_moved",),
        axes={"outcome": (0.0, 0.05)},
    ),
    Case(
        "two_arms_at_once",
        two_arms_at_once,
        "seven moves, but cube0 and cube2 are in the air at the same time, one in each hand",
        success=False,
        high=90,
        breaks=("one_cube_at_a_time",),
        axes={"outcome": (0.62, 0.73), "plan": (1.0, 1.0)},
    ),
    Case(
        "built_on_the_right_pad",
        built_on_the_right_pad,
        "the right order, but on the right pad, which takes only five moves",
        success=False,
        high=17.5,
        axes={"plan": (0.0, 0.05), "outcome": (0.22, 0.33)},
    ),
]
