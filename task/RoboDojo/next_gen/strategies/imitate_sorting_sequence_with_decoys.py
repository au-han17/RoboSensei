"""Scripted episodes for imitate_sorting_sequence_with_decoys (demonstrated order: item2, item0, item3, item1).

The arms take turns, the right one first: while one carries its object to the basket, the other has
already picked up the next one.
"""

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

SHOWN = ["item2", "item0", "item3", "item1"]
SLIP = ["item3", "item0", "item2", "item1"]  # the two objects on the right exchanged
EVERYTHING = [*SHOWN, "decoy1", "decoy0"]
ARMS = ("right", "left")


def _play(compiled, queue=SHOWN, prefetch=True, pause=0, early=False):
    s = Scenario(compiled)
    s.step(4)
    for slot, index in enumerate((2, 0, 3, 1)):  # the demonstration: the third arm fills its own basket
        s.carry("support", f"shown{index}", s.pos["demo_basket"] + [-0.09 + 0.06 * slot, 0.0, 0.02], 10)
        if early and slot == 1:
            s.reach("right", s.pos[queue[0]], 12)  # does not wait for the end: already goes for its first object
    s.move({"support_ee": s.home["support_ee"]}, 8)
    s.mark("demo_done")
    s.step(2)
    basket = s.region("basket_in")
    s.grasp(ARMS[0], queue[0])
    for slot, piece in enumerate(queue):
        if prefetch and slot + 1 < len(queue):
            s.grasp(ARMS[(slot + 1) % 2], queue[slot + 1])  # the free arm fetches the next object
        s.step(pause)
        s.carry(ARMS[slot % 2], piece, basket + [-0.10 + 0.04 * slot, 0.0, 0.02], 12)
        if not prefetch and slot + 1 < len(queue):
            s.grasp(ARMS[(slot + 1) % 2], queue[slot + 1])
    s.go_home()
    s.step(6)
    return s.build()


def pipelined_replay(compiled):
    return _play(compiled)


def fetches_after_placing(compiled):
    return _play(compiled, prefetch=False)


def hesitates(compiled):
    return _play(compiled, pause=180)


def swaps_two(compiled):
    return _play(compiled, queue=SLIP)


def sorts_the_decoys_too(compiled):
    return _play(compiled, queue=EVERYTHING)


def moves_during_demo(compiled):
    return _play(compiled, early=True)


CASES = [
    Case(
        "pipelined_replay",
        pipelined_replay,
        "waits for the demonstration, then replays it; the free arm always holds the next object",
        success=True,
    ),
    Case(
        "fetches_after_placing",
        fetches_after_placing,
        "same order, but each object is fetched only after the one before is in the basket",
        success=True,
        high=88,
        axes={"staging": (0.0, 0.1), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "hesitates",
        hesitates,
        "same order, with a nine-second pause before every placement",
        success=True,
        high=97.5,
        axes={"economy": (0.55, 0.75), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "swaps_two",
        swaps_two,
        "right objects, but the first and the third change places in the order",
        success=False,
        high=93,
        axes={"plan": (0.4, 0.6), "outcome": (1.0, 1.0)},
    ),
    Case(
        "sorts_the_decoys_too",
        sorts_the_decoys_too,
        "replays the order, then puts the two objects that were never shown into the basket as well",
        success=False,
        high=88,
        axes={"outcome": (0.7, 0.8), "care": (0.45, 0.55), "plan": (1.0, 1.0)},
    ),
    Case(
        "moves_during_demo",
        moves_during_demo,
        "reaches for its first object while the demonstration is still running",
        success=False,
        high=95,
        breaks=("still_during_the_demonstration",),
        axes={"outcome": (0.7, 0.9), "plan": (1.0, 1.0)},
    ),
]
