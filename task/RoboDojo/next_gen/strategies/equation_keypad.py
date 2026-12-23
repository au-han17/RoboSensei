"""Scripted episodes for equation_keypad (button values 1, 3, 4; the answer is 6)."""

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario


def _play(compiled, buttons, confirm=True):
    s = Scenario(compiled)
    s.step(4)
    for button in buttons:
        s.reach("left", s.pos[f"red{button}"], 4)
        s.press(f"red{button}_press")
        s.step(2)
    if confirm:
        s.reach("right", s.pos["blue"], 4)
        s.press("blue_press")
    s.go_home()
    s.step(6)
    return s.build()


def three_plus_three(compiled):
    return _play(compiled, [1, 1])


def four_one_one(compiled):
    return _play(compiled, [2, 0, 0])


def over_the_result(compiled):
    return _play(compiled, [2, 1])


def no_confirm(compiled):
    return _play(compiled, [1, 1], confirm=False)


CASES = [
    Case(
        "three_plus_three", three_plus_three, "enters 6 as 3 + 3 (two presses, the minimum) and confirms", success=True
    ),
    Case(
        "four_one_one",
        four_one_one,
        "enters 6 as 4 + 1 + 1: the greedy choice, three presses",
        success=True,
        high=95,
        axes={"plan": (0.5, 0.9), "outcome": (1.0, 1.0)},
    ),
    Case(
        "over_the_result",
        over_the_result,
        "enters 4 + 3 = 7 and confirms",
        success=False,
        high=25,
        breaks=("never_over_the_result", "confirm_only_when_exact"),
    ),
    Case("no_confirm", no_confirm, "enters 3 + 3 but never presses confirm", success=False, high=70),
]
