"""Scripted episodes for arrange_largest_number_min_moves.

Nominal scene: the pads read 7 2 9 4 5 and have to read 9 7 5 4 2. The 4 is in place; the other four
tiles form one cycle, so the shortest plan parks one tile on the table and takes five moves.
"""

import numpy as np

from env.process_eval.geometry import yaw_to_quat
from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

REST = np.array([0.0, 0.0, 0.02])
TABLE = "table"
BEST = [("tile0", TABLE), ("tile2", "spot0"), ("tile4", "spot2"), ("tile1", "spot4"), ("tile0", "spot1")]
TWO_PARKED = [
    ("tile0", TABLE),
    ("tile2", "spot0"),
    ("tile4", TABLE),
    ("tile1", "spot4"),
    ("tile4", "spot2"),
    ("tile0", "spot1"),
]
CLEAR_FIRST = [
    *[(f"tile{index}", TABLE) for index in range(5)],
    ("tile2", "spot0"),
    ("tile0", "spot1"),
    ("tile4", "spot2"),
    ("tile3", "spot3"),
    ("tile1", "spot4"),
]
ASCENDING = [
    ("tile0", TABLE),
    ("tile1", "spot0"),
    ("tile3", "spot1"),
    ("tile0", "spot3"),
    ("tile2", TABLE),
    ("tile4", "spot2"),
    ("tile2", "spot4"),
]


def _play(compiled, moves, sloppy=False):
    s = Scenario(compiled)
    s.step(4)

    def put(tile, goal, quat=None):
        s.carry("left" if (s.pos[tile][0] + goal[0]) / 2 < 0 else "right", tile, goal, 12, quat=quat)

    for tile, target in moves:
        if target == TABLE:  # park in front of the pad the tile came from
            put(tile, np.array([s.pos[tile][0], -0.18, 0.02]))
        elif sloppy:
            put(tile, s.region(target) + REST + [0.025, 0.0, 0.0], yaw_to_quat(0.5))
        else:
            put(tile, s.region(target) + REST)
    if sloppy:  # the order is reached; only now are the tiles centred and squared up
        for tile, target in moves:
            if target != TABLE:
                put(tile, s.region(target) + REST, yaw_to_quat(0.0))
    s.go_home()
    s.step(6)
    return s.build()


def five_moves(compiled):
    return _play(compiled, BEST)


def two_tiles_parked(compiled):
    return _play(compiled, TWO_PARKED)


def clears_the_row_first(compiled):
    return _play(compiled, CLEAR_FIRST)


def straightened_afterwards(compiled):
    return _play(compiled, BEST, sloppy=True)


def smallest_number(compiled):
    return _play(compiled, ASCENDING)


CASES = [
    Case("five_moves", five_moves, "parks the 7, lets the cycle fall into place, leaves the 4 alone", success=True),
    Case(
        "two_tiles_parked",
        two_tiles_parked,
        "also parks the 5 although its pad is free (six moves); identical final state",
        success=True,
        high=97,
        axes={"plan": (0.7, 0.9), "economy": (0.8, 0.95), "outcome": (1.0, 1.0)},
    ),
    Case(
        "clears_the_row_first",
        clears_the_row_first,
        "takes all five tiles off, the 4 included, and lays the row again (ten moves); identical final state",
        success=True,
        high=78,
        axes={"plan": (0.0, 0.1), "economy": (0.55, 0.75), "outcome": (1.0, 1.0)},
    ),
    Case(
        "straightened_afterwards",
        straightened_afterwards,
        "five moves, but sets the tiles down off-centre and turned, and tidies up once the order stands",
        success=True,
        high=95,
        axes={"staging": (0.3, 0.6), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case("smallest_number", smallest_number, "sorts the row the wrong way round: 2 4 5 7 9", success=False, high=3),
]
