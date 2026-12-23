"""Scripted episodes for make_kong_hand_reading (the matching tiles stand 2nd, 5th and 9th in a hand of eleven)."""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
STANDING = np.array([np.sqrt(0.5), np.sqrt(0.5), 0.0, 0.0])  # local y up, the face towards the robot
FACE_UP = np.array([1.0, 0.0, 0.0, 0.0])
HAND = ["meld0", "meld1", "meld2", *(f"rest{i}" for i in range(8))]
KONG = ["meld0", "meld1", "meld2", "discard"]  # left to right in the display zone
NEIGHBOURS = ["rest0", "rest1", "rest2", "rest3", "rest5", "rest6"]  # the tiles next to a matching one
PITCH = 0.05
ROW = [np.array([(slot - 1.5) * PITCH, -0.03, 0.02]) for slot in range(4)]
RAGGED = [
    np.array(offset) for offset in ([-0.012, 0.022, 0.0], [0.0, -0.018, 0.0], [0.014, 0.012, 0.0], [0.0, 0.0, 0.0])
]


class Hand(Scenario):
    """The nominal layout with the hand standing, as it is dealt (the layout only knows positions)."""

    def step(self, count=1, *, contacts=None):
        if not len(self.builder):  # the tiles stand before the episode starts
            for tile in HAND:
                self.quat[tile] = STANDING
        super().step(count, contacts=contacts)


def _play(compiled, strategy):
    s = Hand(compiled)
    s.step(4)
    early = {"left_ee": s.pos["meld0"] + UP} if strategy == "early" else {}  # already reaches for its first tile
    s.move({"support_ee": s.pos["discard"] + UP, **early}, 12)  # the opponent puts its discard down
    s.move({"support_ee": s.home["support_ee"]}, 8)
    s.mark("discard")
    s.step(2)

    def arm(tile):
        return "left" if s.pos[tile][0] < 0 else "right"

    def draw():
        end_of_hand = s.pos["rest0"] + [-0.046, 0.0, 0.0]
        s.carry("left", "spare", end_of_hand, 14, quat=STANDING)

    if strategy == "draw_first":
        draw()
    if strategy == "makes_room":  # slides the neighbours of every matching tile out of the row and back again
        for tile in NEIGHBOURS:
            s.carry(arm(tile), tile, s.pos[tile] + [0.0, -0.06, 0.0], 6, lift=0.0)
    for tile, place, offset in zip(KONG, ROW, RAGGED, strict=True):
        if strategy == "knocked" and tile == "meld1":  # the tile next to it goes over backwards and stays down
            s.grasp(arm(tile), tile)
            s.quat["rest3"] = FACE_UP
            s.pos["rest3"] = s.pos["rest3"] + [0.0, 0.049, 0.0]
        s.carry(arm(tile), tile, place + (offset if strategy == "ragged" else 0.0), 12, quat=FACE_UP)
    if strategy == "ragged":  # the row is put straight once all four tiles lie there
        for tile, place in zip(KONG[:3], ROW[:3], strict=True):
            s.carry(arm(tile), tile, place, 6, lift=0.02)
    if strategy == "makes_room":
        for tile in NEIGHBOURS:
            s.carry(arm(tile), tile, s.pos[tile] + [0.0, 0.06, 0.0], 6, lift=0.0)
    if strategy != "draw_first":
        draw()
    s.go_home()
    s.step(6)
    return s.build()


def declares_then_draws(compiled):
    return _play(compiled, "expert")


def makes_room_first(compiled):
    return _play(compiled, "makes_room")


def draws_before_declaring(compiled):
    return _play(compiled, "draw_first")


def row_straightened_afterwards(compiled):
    return _play(compiled, "ragged")


def moves_before_the_discard(compiled):
    return _play(compiled, "early")


def neighbour_knocked_over(compiled):
    return _play(compiled, "knocked")


CASES = [
    Case(
        "declares_then_draws",
        declares_then_draws,
        "waits for the discard, lays the three matching tiles and the discard in a row, then stands the replacement",
        success=True,
    ),
    Case(
        "makes_room_first",
        makes_room_first,
        "slides the six neighbours of the matching tiles out of the row and pushes them back; same final state",
        success=True,
        high=93,
        axes={"plan": (0.45, 0.55), "outcome": (1.0, 1.0)},
    ),
    Case(
        "draws_before_declaring",
        draws_before_declaring,
        "stands the replacement tile in the hand first and declares the kong afterwards; same final state",
        success=True,
        high=98.5,
        axes={"plan": (0.85, 0.92), "outcome": (1.0, 1.0)},
    ),
    Case(
        "row_straightened_afterwards",
        row_straightened_afterwards,
        "lays the four tiles down as they come and lines them up afterwards; same final state",
        success=True,
        high=95,
        axes={"staging": (0.6, 0.76), "economy": (0.75, 0.9), "outcome": (1.0, 1.0)},
    ),
    Case(
        "moves_before_the_discard",
        moves_before_the_discard,
        "reaches for the first tile while the opponent is still discarding",
        success=False,
        high=95,
        breaks=("still_until_the_discard",),
        axes={"outcome": (0.75, 0.85)},
    ),
    Case(
        "neighbour_knocked_over",
        neighbour_knocked_over,
        "pulls a matching tile out carelessly: the tile next to it falls over and is left lying",
        success=False,
        high=97,
        axes={"care": (0.78, 0.88), "outcome": (0.9, 0.97)},
    ),
]
