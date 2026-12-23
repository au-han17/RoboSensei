"""Scripted episodes for play_tic_tac_toe_to_win.

Cells are numbered row by row, cell0 far left and cell8 near right; the robot ("me") opens in the centre.
In the games marked "slip" the opponent leaves the diagonal 2-4-6 open instead of blocking it.
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
ME, THEM = "me", "them"
SLIP = [(ME, 4), (THEM, 0), (ME, 2), (THEM, 1)]  # cell 6 now wins for the robot
WIN_TAKEN = [*SLIP, (ME, 6)]
WIN_MISSED = [*SLIP, (ME, 7), (THEM, 6), (ME, 3), (THEM, 5), (ME, 8)]  # ends in a draw
NOT_BLOCKED = [(ME, 4), (THEM, 0), (ME, 8), (THEM, 6), (ME, 1), (THEM, 3)]  # the opponent completes 0-3-6
LUCKY = [(ME, 4), (THEM, 0), (ME, 8), (THEM, 6), (ME, 2), (THEM, 1), (ME, 5)]  # the opponent overlooks 0-3-6
TWICE = [(ME, 4), (THEM, 0), (ME, 2), (ME, 6)]  # two robot pieces in a row
RESULT = {"win": 1.0, "draw": 0.0, "loss": -1.0}


def _play(compiled, game, result, prepared=True, wait=0, slack=0.0):
    s = Scenario(compiled)
    s.step(4 + wait)  # ``wait``: looks at the empty board before reaching for the first piece
    used = {ME: 0, THEM: 0}

    def arm(piece):
        return "left" if s.pos[piece][0] < 0 else "right"

    def grip(piece, hand):
        return {(f"{hand}_gripper", piece): 0.02}

    for turn, (player, cell) in enumerate(game):
        seat = s.region(f"cell{cell}") + [0.0, 0.0, 0.005]
        if player == THEM:
            piece = f"theirs{used[THEM]}"
            used[THEM] += 1
            ahead = game[turn + 1][0] == ME if turn + 1 < len(game) else False
            mine = f"mine{used[ME]}"
            reach = {"support_ee": s.pos[piece] + UP}
            touch = grip(piece, "support")
            if prepared and ahead:  # the robot takes its next piece while the opponent takes its own
                reach[f"{arm(mine)}_ee"] = s.pos[mine] + UP
                touch.update(grip(mine, arm(mine)))
            s.move(reach, 6)
            s.holding[piece] = "support"
            if prepared and ahead:
                s.holding[mine] = arm(mine)
            s.step(1, contacts=touch)
            s.move({piece: seat, "support_ee": seat + UP}, 12, lift=0.08, contacts=touch)
            s.release(piece, 1)
            s.move({"support_ee": s.home["support_ee"]}, 6)
            continue
        piece = f"mine{used[ME]}"
        used[ME] += 1
        s.carry(arm(piece), piece, seat + [slack, 0.0, 0.0], 12)
    s.step(2)
    s.channel("result", RESULT[result])
    s.mark("game_over")
    s.go_home()
    s.step(6)
    return s.build()


def takes_the_open_win(compiled):
    return _play(compiled, WIN_TAKEN, "win")


def misses_the_open_win(compiled):
    return _play(compiled, WIN_MISSED, "draw")


def fails_to_block(compiled):
    return _play(compiled, NOT_BLOCKED, "loss")


def wins_after_a_missed_block(compiled):
    return _play(compiled, LUCKY, "win")


def plays_twice_in_a_row(compiled):
    return _play(compiled, TWICE, "win")


def fetches_each_piece_late(compiled):
    return _play(compiled, WIN_TAKEN, "win", prepared=False)


def waits_ten_seconds_to_open(compiled):
    return _play(compiled, WIN_TAKEN, "win", wait=200)


def pieces_off_centre(compiled):
    return _play(compiled, WIN_TAKEN, "win", slack=0.02)


CASES = [
    Case(
        "takes_the_open_win",
        takes_the_open_win,
        "opens in the centre, has the next piece in hand whenever the opponent lets go, takes the win left open",
        success=True,
    ),
    Case(
        "misses_the_open_win",
        misses_the_open_win,
        "plays next to the open diagonal instead of completing it; the game is drawn",
        success=False,
        high=98.5,
        axes={"plan": (0.85, 0.95), "outcome": (1.0, 1.0)},
    ),
    Case(
        "fails_to_block",
        fails_to_block,
        "ignores two opponent pieces in a column and loses",
        success=False,
        high=79,
        axes={"plan": (0.78, 0.88), "outcome": (0.45, 0.55)},
    ),
    Case(
        "wins_after_a_missed_block",
        wins_after_a_missed_block,
        "leaves the same column open, the opponent overlooks it and the robot wins: a won game, badly played",
        success=False,
        high=98.5,
        axes={"plan": (0.82, 0.92), "outcome": (1.0, 1.0)},
    ),
    Case(
        "plays_twice_in_a_row",
        plays_twice_in_a_row,
        "completes the diagonal with a second piece before the opponent has moved",
        success=False,
        high=56,
        breaks=("wait_for_your_turn",),
        axes={"plan": (0.6, 0.7), "outcome": (0.0, 0.05)},
    ),
    Case(
        "fetches_each_piece_late",
        fetches_each_piece_late,
        "same game, but only reaches for a piece after the opponent has let go",
        success=True,
        high=94,
        axes={"staging": (0.45, 0.55), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "waits_ten_seconds_to_open",
        waits_ten_seconds_to_open,
        "same game, but stands idle for ten seconds before its first move",
        success=True,
        high=95,
        axes={"economy": (0.4, 0.55), "staging": (1.0, 1.0), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "pieces_off_centre",
        pieces_off_centre,
        "same game, every piece set down 2 cm from the middle of its cell",
        success=True,
        high=96.5,
        axes={"outcome": (0.9, 0.95), "staging": (0.7, 0.85), "plan": (1.0, 1.0)},
    ),
]
