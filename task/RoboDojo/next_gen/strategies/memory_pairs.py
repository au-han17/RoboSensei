"""Scripted episodes for memory_pairs (six cups hide red, green and blue blocks, two of each)."""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.08])


def _peek(s, cup):
    s.carry("left", cup, s.pos[cup].copy(), 8, lift=0.08)


def _take(s, cup, block, goal):
    home = s.pos[cup].copy()
    s.grasp("left", cup)
    grip = {("left_gripper", cup): 0.02}
    s.move({cup: home + UP, "left_ee": home + UP + [0.0, 0.0, 0.1]}, 4, contacts=grip)
    s.carry("right", block, goal, 10)
    s.move({cup: home, "left_ee": home + [0.0, 0.0, 0.1]}, 4, contacts=grip)
    s.release(cup)


def _play(compiled, strategy):
    s = Scenario(compiled)
    s.step(4)
    mat = s.region("mat_top")

    def spot(pair, level):
        return mat + [-0.08 + 0.08 * pair, 0.0, 0.016 + 0.035 * level]

    if strategy == "grab":
        _take(s, "cup0", "red0", spot(2, 0))
        for cup in ("cup1", "cup2", "cup3", "cup4"):
            _peek(s, cup)
        _take(s, "cup5", "red1", spot(2, 1))
        s.go_home()
        s.step(6)
        return s.build()
    for cup in ("cup0", "cup1", "cup2"):
        _peek(s, cup)
    if strategy == "forgetful":
        for cup in ("cup0", "cup1", "cup2", "cup1", "cup0", "cup2"):
            _peek(s, cup)
    _take(s, "cup3", "green1", spot(0, 0))
    _take(s, "cup1", "green0", spot(0, 1))
    _take(s, "cup4", "blue1", spot(1, 0))
    _take(s, "cup2", "blue0", spot(1, 1))
    _take(s, "cup5", "red1", spot(2, 0))
    _take(s, "cup0", "red0", spot(2, 1))
    s.go_home()
    s.step(6)
    return s.build()


def perfect_memory(compiled):
    return _play(compiled, "perfect")


def forgetful(compiled):
    return _play(compiled, "forgetful")


def grabs_unseen(compiled):
    return _play(compiled, "grab")


CASES = [
    Case(
        "perfect_memory",
        perfect_memory,
        "looks under three cups, then pairs every block without a second look",
        success=True,
    ),
    Case(
        "forgetful",
        forgetful,
        "looks under the same cups again before pairing; identical final state",
        success=True,
        high=90,
        axes={"plan": (0.0, 0.4), "outcome": (1.0, 1.0)},
    ),
    Case(
        "grabs_unseen",
        grabs_unseen,
        "takes a block out before its twin has been seen",
        success=False,
        high=25,
        breaks=("twin_seen_before_a_block_is_taken",),
    ),
]
