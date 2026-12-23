"""Scripted episodes for domino_chain (seven tiles stood in a row, toppled with one push)."""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

STANDING = np.array([np.sqrt(0.5), np.sqrt(0.5), 0.0, 0.0])
FLAT = np.array([1.0, 0.0, 0.0, 0.0])
TILES = [f"tile{i}" for i in range(7)]
EVEN = [-0.17 + 0.055 * i for i in range(7)]
UNEVEN = [-0.17, -0.13, -0.06, -0.02, 0.05, 0.10, 0.16]


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(4)
    xs = UNEVEN if strategy == "uneven" else EVEN
    for index, (tile, x) in enumerate(zip(TILES, xs, strict=True)):
        y = -0.02 + (0.012 if strategy == "uneven" and index % 2 else 0.0)
        s.carry("left" if x < 0 else "right", tile, (x, y, 0.0325), 10, quat=STANDING)
    s.go_home(6)

    def fall(tile):
        s.quat[tile] = FLAT
        s.pos[tile] = s.pos[tile] + [0.03, 0.0, -0.016]

    if strategy == "by_hand":
        for tile in TILES:
            s.reach("left", s.pos[tile], 4)
            s.step(1, contacts={("left_gripper", tile): 0.05})
            fall(tile)
            s.step(3)
    else:
        s.reach("left", s.pos["tile0"], 5)
        s.step(1, contacts={("left_gripper", "tile0"): 0.05})
        for tile in TILES:
            fall(tile)
            s.step(2)
    s.go_home()
    s.step(6)
    return s.build()


def one_push(compiled):
    return _play(compiled, "push")


def uneven_row(compiled):
    return _play(compiled, "uneven")


def pushed_one_by_one(compiled):
    return _play(compiled, "by_hand")


CASES = [
    Case("one_push", one_push, "stands an even, straight row and topples it with one push", success=True),
    Case(
        "uneven_row",
        uneven_row,
        "row with uneven gaps and a zigzag that still happens to topple",
        success=True,
        high=98.5,
        axes={"staging": (0.5, 0.9), "outcome": (1.0, 1.0)},
    ),
    Case(
        "pushed_one_by_one",
        pushed_one_by_one,
        "knocks every tile over by hand; all tiles end up down",
        success=False,
        high=80,
        breaks=("one_push_only",),
        axes={"plan": (0.0, 0.5)},
    ),
]
