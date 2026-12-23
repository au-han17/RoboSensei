"""Scripted episodes for deposit_coin_flat_start (a flat coin is stood up in the holder, regrasped and deposited)."""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
SLOT = np.array([0.0, 0.0, 0.115])  # slot opening above the bank origin (frames.slot.nominal)


def _upright(yaw=0.0, lean=np.pi / 2):
    """Coin turned ``lean`` away from flat (pi/2 = on edge), its plane at heading ``yaw``."""
    return np.array(
        [
            np.cos(yaw / 2) * np.cos(lean / 2),
            np.cos(yaw / 2) * np.sin(lean / 2),
            np.sin(yaw / 2) * np.sin(lean / 2),
            np.sin(yaw / 2) * np.cos(lean / 2),
        ]
    )


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(4)
    hold = {("right_gripper", "coin"): 0.02}
    slot = s.pos["bank"] + SLOT
    seat = s.region("holder_slot") + [0.0, 0.0, 0.02]

    def stand_in_holder(lean=np.pi / 2):
        s.carry("right", "coin", seat + [0.0, 0.0, 0.03], 10, lift=0.04, release=False)
        s.quat["coin"] = _upright(lean=lean)  # the wrist turns the coin on edge over the holder
        s.move({"coin": seat, "right_ee": seat + UP}, 3, contacts=hold)
        s.release("coin")

    def to_slot(yaw=0.0):
        s.quat["coin"] = _upright(yaw)
        s.carry("right", "coin", slot + [0.0, 0.0, 0.025], 12, lift=0.04, release=False)

    def insert(steps=4):
        touch = {**hold, ("coin", "bank"): 0.02}
        s.move({"coin": slot - [0.0, 0.0, 0.02], "right_ee": slot + [0.0, 0.0, 0.08]}, steps, contacts=touch)
        s.release("coin", 1)
        s.move({"coin": s.pos["bank"] + [0.0, 0.0, 0.015]}, 3)  # the coin drops to the bottom of the bank,
        s.step(1, contacts={("coin", "bank"): 0.07})
        s.quat["coin"] = _upright(lean=0.0)  # topples and comes to rest flat, 3 cm from the slot axis
        s.move({"coin": s.pos["bank"] + [0.0, 0.03, 0.003]}, 2, contacts={("coin", "bank"): 0.02})

    if strategy == "expert":
        stand_in_holder()
        to_slot()
        insert()
    elif strategy == "askew":
        # Arrives half a radian off the slot, spends 2 s squaring the coin up there and 1.5 s easing it in.
        stand_in_holder()
        to_slot(yaw=0.5)
        for index in range(40):
            s.quat["coin"] = _upright(0.5 * (1.0 - (index + 1) / 40))
            s.step(1, contacts=hold)
        insert(steps=30)
    elif strategy == "fumble":
        # The coin is left leaning in the holder; the rim grasp slips on the way and the coin lies on the table
        # for a second before it is picked up, stood in the holder again and retaken.
        stand_in_holder(lean=1.25)
        s.quat["coin"] = _upright()
        s.carry("right", "coin", (-0.12, -0.03, 0.14), 6, lift=0.02, release=False)
        s.release("coin", 1)
        s.quat["coin"] = _upright(lean=0.0)
        s.move({"coin": (-0.12, -0.03, 0.02)}, 2)
        s.step(10)
        stand_in_holder()
        to_slot()
        insert()
    elif strategy == "no_holder":
        # One grasp: the wrist turns the coin on edge and takes it straight to the slot.
        s.grasp("right", "coin")
        to_slot()
        insert()
    else:
        # Pushes the coin down while it is still askew: it jams, tips over and stays on top of the bank.
        stand_in_holder()
        to_slot(yaw=0.5)
        s.step(2, contacts={**hold, ("coin", "bank"): 0.3})
        s.quat["coin"] = _upright(0.5, lean=0.0)
        s.move({"coin": slot + [0.02, 0.0, 0.002]}, 2, contacts={("coin", "bank"): 0.05})
        s.release("coin")
    s.go_home()
    s.step(6)
    return s.build()


def holder_then_slot(compiled):
    return _play(compiled, "expert")


def askew_at_the_slot(compiled):
    return _play(compiled, "askew")


def leans_slips_and_retakes(compiled):
    return _play(compiled, "fumble")


def skips_the_holder(compiled):
    return _play(compiled, "no_holder")


def jams_on_top_of_the_bank(compiled):
    return _play(compiled, "jam")


CASES = [
    Case(
        "holder_then_slot",
        holder_then_slot,
        "stands the coin in the holder, retakes it by the rim, inserts it squarely",
        success=True,
    ),
    Case(
        "askew_at_the_slot",
        askew_at_the_slot,
        "arrives half a radian off the slot and squares the coin up there before easing it in",
        success=True,
        high=94,
        axes={"staging": (0.3, 0.6), "economy": (0.85, 0.99), "outcome": (1.0, 1.0)},
    ),
    Case(
        "leans_slips_and_retakes",
        leans_slips_and_retakes,
        "leaves the coin leaning in the holder, loses it on the way and needs four grasps; coin still deposited",
        success=True,
        high=94,
        axes={"staging": (0.6, 0.85), "economy": (0.6, 0.85), "care": (0.7, 0.9), "outcome": (1.0, 1.0)},
    ),
    Case(
        "skips_the_holder",
        skips_the_holder,
        "turns the coin in the first grasp and goes straight to the slot: the holder is never used",
        success=True,
        high=78,
        axes={"plan": (0.0, 0.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "jams_on_top_of_the_bank",
        jams_on_top_of_the_bank,
        "pushes the coin down while still askew: it jams and is left lying on the bank",
        success=False,
        high=43,
        axes={"outcome": (0.1, 0.4)},
    ),
]
