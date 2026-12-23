"""Scripted episodes for play_stacking_toy_restack.

Start: pole0 holds disc0 under ring0, pole1 star0 under disc1, pole2 ring1 under star1, pole3 is free.
The poles hold four, three, two and one piece. The shortest sort has ten moves; four sequences reach
it, and they begin with one of two of the seven possible first moves.
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

START = {0: ["disc0", "ring0"], 1: ["star0", "disc1"], 2: ["ring1", "star1"], 3: []}
BEST = [(0, 1), (0, 3), (1, 0), (2, 1), (2, 0), (1, 2), (1, 0), (1, 2), (0, 1), (3, 1)]
OTHER_BEST = [(2, 1), (0, 2), (0, 3), (2, 0), (2, 0), (1, 2), (1, 0), (1, 2), (0, 1), (3, 1)]  # the other good opening
# stars first, then discs, then rings; a finished pole is not touched again
POLE_BY_POLE = [(1, 0), (2, 0), (2, 3), (0, 2), (1, 2), (0, 1), (0, 1), (0, 1), (3, 0), (1, 0), (1, 3), (0, 1), (3, 0)]
TABLE = {
    "ring0": (-0.20, -0.24, 0.02),
    "disc1": (0.0, -0.24, 0.02),
    "star1": (0.20, -0.24, 0.02),
}  # in front of the toy
BOTTOMS = [(0, 3), (2, 0), (1, 2), (3, 1)]  # the three buried pieces round the cycle, through the free pole
PIECE = 0.013  # thickness of a piece (Rigid/stackingblocks in the asset inventory)
TILTED = np.array([np.cos(0.175), np.sin(0.175), 0.0, 0.0])  # 0.35 rad off level
LEVEL = np.array([1.0, 0.0, 0.0, 0.0])


def _play(compiled, strategy):
    s = Scenario(compiled)
    stacks = {pole: list(pieces) for pole, pieces in START.items()}
    s.step(4)

    def arm(piece, goal):
        return "left" if (s.pos[piece][0] + goal[0]) / 2 < 0 else "right"

    def put(piece, pole, askew=False):
        below = stacks[pole]
        goal = s.pos[below[-1]] + [0.0, 0.0, PIECE] if below else s.region(f"pole{pole}") + [0.0, 0.0, 0.02]
        if askew:  # caught on the tip of the pole: off the axis and tilted
            s.carry(arm(piece, goal), piece, goal + [0.012, 0.0, 0.02], 12, quat=TILTED)
        else:
            s.carry(arm(piece, goal), piece, goal, 12)
        below.append(piece)

    def move(source, target, askew=False):
        put(stacks[source].pop(), target, askew)

    if strategy == "table":  # the three top pieces are parked on the table instead of on poles
        for pole in (0, 1, 2):
            piece = stacks[pole].pop()
            s.carry(arm(piece, TABLE[piece]), piece, TABLE[piece], 12)
        for source, target in BOTTOMS:
            move(source, target)
        for piece, pole in (("ring0", 0), ("disc1", 1), ("star1", 2)):
            put(piece, pole)
    else:
        moves = {"pole_by_pole": POLE_BY_POLE, "other_best": OTHER_BEST}.get(strategy, BEST)
        if strategy == "unfinished":
            moves = BEST[:8]  # one disc stays on top of the rings, the other on the spare pole
        for index, (source, target) in enumerate(moves):
            move(source, target, askew=strategy == "askew" and index in (7, 9))
        if strategy == "askew":  # pushed down and levelled once everything is sorted
            for piece in ("star0", "disc0"):
                seat = s.pos[piece] - [0.012, 0.0, 0.02]
                s.carry(arm(piece, seat), piece, seat, 4, lift=0.0, quat=LEVEL)
    s.go_home()
    s.step(6)
    return s.build()


def ten_moves(compiled):
    return _play(compiled, "expert")


def ten_moves_the_other_way(compiled):
    return _play(compiled, "other_best")


def one_pole_after_the_other(compiled):
    return _play(compiled, "pole_by_pole")


def pieces_pushed_down_afterwards(compiled):
    return _play(compiled, "askew")


def tops_parked_on_the_table(compiled):
    return _play(compiled, "table")


def stops_two_moves_early(compiled):
    return _play(compiled, "unfinished")


CASES = [
    Case(
        "ten_moves",
        ten_moves,
        "sorts the toy in the minimum of ten moves, every piece pushed down and level",
        success=True,
    ),
    Case(
        "ten_moves_the_other_way",
        ten_moves_the_other_way,
        "a different ten-move solution that opens with the star instead of the ring",
        success=True,
        equal=True,
        axes={"plan": (1.0, 1.0)},
    ),
    Case(
        "one_pole_after_the_other",
        one_pole_after_the_other,
        "finishes the poles one at a time, which takes thirteen moves; same final state",
        success=True,
        high=95,
        axes={"plan": (0.65, 0.75), "economy": (0.8, 0.9), "outcome": (1.0, 1.0)},
    ),
    Case(
        "pieces_pushed_down_afterwards",
        pieces_pushed_down_afterwards,
        "leaves two pieces caught on the pole tips, the last one among them, and seats them afterwards; same final state",
        success=True,
        high=93,
        axes={"staging": (0.2, 0.45), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "tops_parked_on_the_table",
        tops_parked_on_the_table,
        "puts the three top pieces on the table, sorts the buried ones, then puts the tops back",
        success=False,
        high=63,
        breaks=("pieces_rest_only_on_poles",),
        axes={"outcome": (0.0, 0.05)},
    ),
    Case(
        "stops_two_moves_early",
        stops_two_moves_early,
        "stops two moves early: rings and stars are sorted, one disc lies on the rings and one on the spare pole",
        success=False,
        high=60,
    ),
]
