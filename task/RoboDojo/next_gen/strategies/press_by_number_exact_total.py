"""Scripted episodes for press_by_number_exact_total (red0 adds 1, red1 adds 4, red2 adds 5; the total to reach is 8).

The left hand works the red buttons at one press every 0.6 s, the right hand confirms on blue.
"""

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario


def _down(s, arm, button, steps=3):
    s.joint(f"{button}_press", 1.0, steps, contacts={(f"{arm}_gripper", button): 0.1})


def _up(s, button, steps=3):
    s.joint(f"{button}_press", 0.0, steps)


def _play(compiled, buttons, confirm=True, keep_down=False, pause=0, early=False):
    """``keep_down``: the last red button is still held when blue goes down. ``pause``: steps lost before the
    last press. ``early``: blue is also pressed after the first red press, before the total is there."""
    s = Scenario(compiled)
    s.step(4)
    s.reach("right", s.pos["blue"], 6)  # the right hand waits over the confirm button
    for index, button in enumerate(buttons):
        last = index == len(buttons) - 1
        s.reach("left", s.pos[f"red{button}"], 4)
        s.step(pause if last else 0)
        _down(s, "left", f"red{button}")
        if not (last and keep_down):
            _up(s, f"red{button}")
            s.step(2)
        if early and index == 0:
            _down(s, "right", "blue")
            _up(s, "blue")
    if confirm:
        _down(s, "right", "blue")
        _up(s, "blue")
    if keep_down:
        _up(s, f"red{buttons[-1]}")
    s.go_home()
    s.step(6)
    return s.build()


def four_plus_four(compiled):
    return _play(compiled, [1, 1])


def greedy_five_first(compiled):
    return _play(compiled, [2, 0, 0, 0])


def greedy_loses_the_beat(compiled):
    return _play(compiled, [2, 0, 0, 0], pause=30)


def confirms_with_a_button_down(compiled):
    return _play(compiled, [1, 1], keep_down=True)


def confirms_at_four(compiled):
    return _play(compiled, [1, 1], early=True)


def over_the_total(compiled):
    return _play(compiled, [2, 1])


def no_confirm(compiled):
    return _play(compiled, [1, 1], confirm=False)


CASES = [
    Case(
        "four_plus_four",
        four_plus_four,
        "reaches 8 as 4 + 4 (two presses, the minimum), releases, confirms",
        success=True,
    ),
    Case(
        "greedy_five_first",
        greedy_five_first,
        "reaches 8 as 5 + 1 + 1 + 1: the greedy choice, four presses at a steady beat",
        success=True,
        high=91,
        axes={"plan": (0.6, 0.72), "economy": (0.6, 0.72), "care": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "greedy_loses_the_beat",
        greedy_loses_the_beat,
        "the same four presses, with a second and a half of recounting before the last one",
        success=True,
        high=89,
        axes={"plan": (0.6, 0.72), "care": (0.7, 0.9), "outcome": (1.0, 1.0)},
    ),
    Case(
        "confirms_with_a_button_down",
        confirms_with_a_button_down,
        "4 + 4, but the second red button is still held down when blue is pressed",
        success=True,
        high=88,
        axes={"staging": (0.0, 0.1), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "confirms_at_four",
        confirms_at_four,
        "presses blue after the first 4 as well, then finishes 4 + 4 and confirms properly",
        success=False,
        high=91,
        breaks=("confirm_only_when_exact",),
        axes={"outcome": (0.6, 0.8), "plan": (1.0, 1.0), "economy": (1.0, 1.0)},
    ),
    Case(
        "over_the_total",
        over_the_total,
        "presses 5 + 4 = 9 and confirms",
        success=False,
        high=18,
        breaks=("never_over_the_total", "confirm_only_when_exact"),
        axes={"outcome": (0.0, 0.0), "plan": (0.0, 0.0)},
    ),
    Case(
        "no_confirm",
        no_confirm,
        "reaches 8 as 4 + 4 but never presses blue",
        success=False,
        high=58.5,
        axes={"outcome": (0.5, 0.6), "plan": (1.0, 1.0)},
    ),
]
