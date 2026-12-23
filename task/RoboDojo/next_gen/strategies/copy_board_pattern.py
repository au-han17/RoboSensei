"""Scripted episodes for copy_board_pattern (black on cells 0, 4, 8; white on cells 2, 6)."""

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

NEAREST = {"black1": "cell0", "white1": "cell6", "black0": "cell4", "white0": "cell2", "black2": "cell8"}
CROSSED = {"black1": "cell8", "white1": "cell2", "black0": "cell4", "white0": "cell6", "black2": "cell0"}
WRONG_COLOURS = {"black1": "cell0", "white1": "cell4", "black0": "cell6", "white0": "cell2", "black2": "cell8"}


def _play(compiled, plan, early=False):
    s = Scenario(compiled)
    s.step(3)
    if early:
        s.reach("left", s.pos["black0"], 8)
    s.step(10)
    s.mark("demo_done")
    s.step(2)
    arms = ["left", "right"]
    queue = list(plan.items())
    s.grasp(arms[0], queue[0][0])
    for index, (piece, cell) in enumerate(queue):
        if index + 1 < len(queue):
            s.grasp(arms[(index + 1) % 2], queue[index + 1][0])  # the free arm fetches the next piece
        s.carry(arms[index % 2], piece, s.region(cell) + [0.0, 0.0, 0.005], 10)
    s.go_home()
    s.step(6)
    return s.build()


def nearest_pieces(compiled):
    return _play(compiled, NEAREST)


def crossed_pieces(compiled):
    return _play(compiled, CROSSED)


def wrong_colours(compiled):
    return _play(compiled, WRONG_COLOURS)


def moves_during_demo(compiled):
    return _play(compiled, NEAREST, early=True)


CASES = [
    Case(
        "nearest_pieces",
        nearest_pieces,
        "rebuilds the pattern, each cell from the nearest piece of its colour",
        success=True,
    ),
    Case(
        "crossed_pieces",
        crossed_pieces,
        "same pattern, pieces carried across the board; identical final pattern",
        success=True,
        high=85,
        axes={"plan": (0.0, 0.2), "outcome": (1.0, 1.0)},
    ),
    Case("wrong_colours", wrong_colours, "fills the right cells but swaps two colours", success=False, high=60),
    Case(
        "moves_during_demo",
        moves_during_demo,
        "reaches for a piece while the pattern is still being shown",
        success=False,
        high=97,
        breaks=("still_during_the_demonstration",),
    ),
]
