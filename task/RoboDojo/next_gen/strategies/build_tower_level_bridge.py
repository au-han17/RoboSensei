"""Scripted episodes for build_tower_level_bridge (two tall pillars, a long board, two short pillars, a short board).

Part centres in the finished bridge, from the block sizes (4.6 cm and 3.8 cm pillars, 2 cm boards):
tall pillar 0.023, long board 0.056, short pillar 0.085, short board 0.114 above the table.
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

SITE = np.array([0.0, -0.05, 0.0])  # the bridge is built here: both boards end up centred on this point
TALL_Z, LONG_Z, SHORT_Z, TOP_Z = 0.023, 0.056, 0.085, 0.114
UP = np.array([0.0, 0.0, 0.10])
EVEN = {"tall": (-0.13, 0.13), "short": (-0.08, 0.08)}
LOPSIDED = {"tall": (-0.16, 0.08), "short": (-0.10, 0.04)}  # boards still balance, overhangs differ by 8 and 6 cm
TIPPED = np.array([np.cos(0.25), 0.0, np.sin(0.25), 0.0])  # 0.5 rad about y: one end of the board has dropped


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(4)
    spots = LOPSIDED if strategy == "lopsided" else EVEN

    def stand(pillar, x, z, base=SITE, under=None):
        arm = "left" if x < 0 else "right"
        goal = base + [x, 0.0, z]
        if under is None:
            s.carry(arm, pillar, goal, 12)
            return
        s.carry(arm, pillar, goal + [0.0, 0.0, 0.02], 12, release=False)
        touch = {(f"{arm}_gripper", pillar): 0.02, (pillar, under): 0.05}
        s.move({pillar: goal, f"{arm}_ee": goal + UP}, 3, contacts=touch)
        s.release(pillar)

    def lay(board, z, pillars, base=SITE, shift=0.0):
        goal = base + [shift, 0.0, z]
        s.carry("right", board, goal + [0.0, 0.0, 0.02], 14, release=False)
        touch = {("right_gripper", board): 0.02, **{(board, pillar): 0.05 for pillar in pillars}}
        s.move({board: goal, "right_ee": goal + UP}, 3, contacts=touch)
        s.release(board)

    def first_span():
        lay("long_board", LONG_Z, ["tall0", "tall1"])

    def short_pillars():
        for pillar, x in zip(("short0", "short1"), spots["short"], strict=True):
            stand(pillar, x, SHORT_Z, under="long_board")

    for pillar, x in zip(("tall0", "tall1"), spots["tall"], strict=True):
        stand(pillar, x, TALL_Z)

    if strategy == "top_first":
        # The upper storey is put together on the long board where it lies, then both hands lift the lot.
        base = s.pos["long_board"].copy()
        for pillar, x in zip(("short0", "short1"), spots["short"], strict=True):
            stand(pillar, x, 0.029, base=base, under="long_board")
        lay("short_board", 0.058, ["short0", "short1"], base=base)
        s.grasp("left", "long_board")
        s.grasp("right", "long_board")
        rise = SITE + [0.0, 0.0, LONG_Z] - base
        load = {part: s.pos[part] + rise for part in ("long_board", "short0", "short1", "short_board")}
        hands = {"left_ee": SITE + [-0.15, 0.0, LONG_Z + 0.10], "right_ee": SITE + [0.15, 0.0, LONG_Z + 0.10]}
        both = {("left_gripper", "long_board"): 0.02, ("right_gripper", "long_board"): 0.02}
        s.move({**load, **hands}, 18, lift=0.08, contacts=both)
        s.step(1, contacts={**both, ("long_board", "tall0"): 0.05, ("long_board", "tall1"): 0.05})
        s.release("long_board")
    else:
        first_span()
        if strategy == "rebuild":
            # The first short pillar hits the deck hard and pushes the long board off its pillars.
            over = SITE + [spots["short"][0], 0.0, SHORT_Z + 0.01]
            s.carry("left", "short0", over, 12, release=False)
            knock = {("left_gripper", "short0"): 0.02, ("short0", "long_board"): 0.6}
            s.step(1, contacts=knock)
            s.move({"long_board": SITE + [0.0, -0.10, 0.02]}, 4, contacts={("left_gripper", "short0"): 0.02})
            s.carry("left", "short0", (-0.24, -0.16, 0.02), 8)
            first_span()
        short_pillars()
        if strategy == "missed_pillar":
            # The short board is laid 10 cm off centre: it rests on one pillar only and tips over it.
            lay("short_board", TOP_Z, ["short1"], shift=0.10)
            s.quat["short_board"] = TIPPED
            s.move({"short_board": SITE + [0.13, 0.0, 0.096]}, 3, contacts={("short_board", "long_board"): 0.2})
        else:
            lay("short_board", TOP_Z, ["short0", "short1"])
    s.go_home()
    s.step(6)
    return s.build()


def storey_by_storey(compiled):
    return _play(compiled, "expert")


def lopsided_pillars(compiled):
    return _play(compiled, "lopsided")


def knocks_span_down_and_rebuilds(compiled):
    return _play(compiled, "rebuild")


def upper_storey_first(compiled):
    return _play(compiled, "top_first")


def board_misses_a_pillar(compiled):
    return _play(compiled, "missed_pillar")


CASES = [
    Case(
        "storey_by_storey", storey_by_storey, "spaces each pair of pillars evenly, lays each board once", success=True
    ),
    Case(
        "lopsided_pillars",
        lopsided_pillars,
        "same bridge, but each pair of pillars stands off centre: level boards, unequal overhang",
        success=True,
        high=97,
        axes={"staging": (0.5, 0.75), "outcome": (1.0, 1.0), "plan": (1.0, 1.0)},
    ),
    Case(
        "knocks_span_down_and_rebuilds",
        knocks_span_down_and_rebuilds,
        "pushes the long board off its pillars with a short pillar, lays it again; identical final bridge",
        success=True,
        high=96,
        axes={"economy": (0.7, 0.9), "care": (0.5, 0.75), "outcome": (1.0, 1.0)},
    ),
    Case(
        "upper_storey_first",
        upper_storey_first,
        "assembles the upper storey on the long board on the table, then lifts the loaded board onto the pillars",
        success=True,
        high=90,
        axes={"plan": (0.2, 0.45), "outcome": (1.0, 1.0), "staging": (1.0, 1.0)},
    ),
    Case(
        "board_misses_a_pillar",
        board_misses_a_pillar,
        "lays the short board off centre: it rests on one pillar and tips",
        success=False,
        high=37,
        axes={"outcome": (0.25, 0.5)},
    ),
]
