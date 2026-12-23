"""Scripted episodes for align_blocks_tri_plane, the worked example of the framework.

The episodes themselves live in ``env/process_eval/demo.py`` (``python -m env.process_eval demo``
prints them next to what a terminal-state check sees); this file states what each must score.
"""

from env.process_eval import demo
from env.process_eval.strategies import Case


def gather_on_the_cheapest_plane(compiled):
    return demo.expert()


def gather_on_the_stand(compiled):
    return demo.wrong_plane()


def straighten_by_hand(compiled):
    return demo.shortcut()


CASES = [
    Case(
        "gather_on_the_cheapest_plane",
        gather_on_the_cheapest_plane,
        "moves two blocks down to the table, roughly in line, and squares the row with one push",
        success=True,
    ),
    Case(
        "gather_on_the_stand",
        gather_on_the_stand,
        "gathers the blocks on the stand instead: more travel, three pushes, the same final line",
        success=True,
        high=75,
        axes={"plan": (0.0, 0.1), "outcome": (1.0, 1.0), "economy": (0.3, 0.7)},
    ),
    Case(
        "straighten_by_hand",
        straighten_by_hand,
        "lines the blocks up by hand after the first push and only taps them with the set square",
        success=False,
        high=55,
        breaks=("hands_off_after_engage",),
        axes={"outcome": (0.0, 0.05)},
    ),
]
