"""Scripted episodes for pack_by_photo_list (three listed objects among five on the table)."""

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(4)
    floor = s.region("box_in") + [0.0, 0.0, 0.02]
    spots = {"big": floor + [0.0, 0.07, 0.0], "medium": floor + [0.0, -0.03, 0.0], "small": floor + [0.0, -0.10, 0.0]}
    order = ["small", "medium", "big"] if strategy == "small_first" else ["big", "medium", "small"]
    if strategy == "extras_too":
        s.carry("right", "extra0", s.pos["extra0"] + [0.0, 0.10, 0.0], 8)
    for item in order:
        s.carry("left" if s.pos[item][0] < 0 else "right", item, spots[item], 10)
    if strategy == "extras_too":
        s.carry("right", "extra1", floor + [0.05, 0.0, 0.03], 10)
    s.go_home()
    s.step(6)
    return s.build()


def listed_largest_first(compiled):
    return _play(compiled, "expert")


def small_first(compiled):
    return _play(compiled, "small_first")


def extras_too(compiled):
    return _play(compiled, "extras_too")


CASES = [
    Case(
        "listed_largest_first",
        listed_largest_first,
        "packs only the three listed objects, the largest first",
        success=True,
    ),
    Case(
        "small_first",
        small_first,
        "packs the listed objects smallest first; identical final state",
        success=True,
        high=95,
        axes={"plan": (0.0, 0.6), "outcome": (1.0, 1.0)},
    ),
    Case("extras_too", extras_too, "also moves an unlisted object aside and packs another one", success=False, high=85),
]
