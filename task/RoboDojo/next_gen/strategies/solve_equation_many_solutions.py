"""Scripted episodes for solve_equation_many_solutions.

The loose tiles read 2 3 4 8 9 1 + - x from left to right and the result is 6. Of the true fillings
"2 + 4" needs the least carrying; "2 x 3" is just as true but fetches the farthest tile on the table.
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

TILE = {
    "2": "digit0",
    "3": "digit1",
    "4": "digit2",
    "8": "digit3",
    "9": "digit4",
    "1": "digit5",
    "+": "plus",
    "-": "minus",
    "x": "times",
    "=": "equals",
    "6": "answer",
}


def _turned(angle):
    """Quaternion of a tile turned by ``angle`` about the vertical."""
    return np.array([np.cos(angle / 2), 0.0, 0.0, np.sin(angle / 2)])


def _play(compiled, moves, sloppy=False):
    """``moves``: (token, pad index) in the order they are made; pad None puts the tile back where it lay."""
    s = Scenario(compiled)
    s.step(4)
    start = {name: s.pos[name].copy() for name in TILE.values()}
    for index, (token, pad) in enumerate(moves):
        tile = TILE[token]
        arm = "left" if s.pos[tile][0] < 0 else "right"
        goal = start[tile] if pad is None else s.region(f"pad{pad}", above=0.02)
        if sloppy and index == 0:  # set down 2 cm off the centre of the pad and turned by half a radian
            s.carry(arm, tile, goal + [0.02, 0.0, 0.0], quat=_turned(0.5))
        else:
            s.carry(arm, tile, goal)
    s.go_home()
    s.step(6)
    return s.build()


def two_plus_four(compiled):
    return _play(compiled, [("2", 0), ("+", 1), ("4", 2)])


def two_times_three(compiled):
    return _play(compiled, [("2", 0), ("x", 1), ("3", 2)])


def three_first_then_corrected(compiled):
    return _play(compiled, [("3", 0), ("+", 1), ("3", None), ("2", 0), ("4", 2)])


def first_tile_askew(compiled):
    return _play(compiled, [("2", 0), ("+", 1), ("4", 2)], sloppy=True)


def two_plus_three(compiled):
    return _play(compiled, [("2", 0), ("+", 1), ("3", 2)])


def two_tiles_only(compiled):
    return _play(compiled, [("2", 0), ("+", 1)])


def given_tiles_rearranged(compiled):
    return _play(compiled, [("6", 0), ("=", 1), ("2", 2), ("+", 3), ("4", 4)])


CASES = [
    Case(
        "two_plus_four",
        two_plus_four,
        "2 + 4: the true equation whose tiles lie nearest, three placements",
        success=True,
    ),
    Case(
        "two_times_three",
        two_times_three,
        "2 x 3: true as well, but the times tile is the farthest one on the table",
        success=True,
        high=98.6,
        axes={"plan": (0.73, 0.83), "outcome": (1.0, 1.0)},
    ),
    Case(
        "three_first_then_corrected",
        three_first_then_corrected,
        "starts with 3 + (a dead end), takes the 3 back and finishes 2 + 4: same pads at the end, five placements",
        success=True,
        high=99.4,
        axes={"economy": (0.72, 0.82), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "first_tile_askew",
        first_tile_askew,
        "2 + 4, but the first tile is set down 2 cm off centre and turned by half a radian",
        success=True,
        high=92.8,
        axes={"staging": (0.47, 0.58), "outcome": (0.87, 0.97), "plan": (1.0, 1.0)},
    ),
    Case(
        "two_plus_three",
        two_plus_three,
        "fills the pads with 2 + 3, which is not 6",
        success=False,
        high=16,
        axes={"plan": (0.0, 0.05), "outcome": (0.18, 0.29)},
    ),
    Case(
        "two_tiles_only",
        two_tiles_only,
        "places 2 and + and stops: still open, not a dead end",
        success=False,
        high=20,
        axes={"plan": (0.6, 0.72), "outcome": (0.05, 0.15)},
    ),
    Case(
        "given_tiles_rearranged",
        given_tiles_rearranged,
        "moves the result and the equals sign to the front and spells 6 = 2 + 4: true to read, but not the task",
        success=False,
        high=28,
        axes={"plan": (0.0, 0.05), "care": (0.0, 0.05)},
    ),
]
