"""Scripted episodes for sweep_blocks_two_zone.

Marks, dustpan and brush stand where the nominal layout puts them. The cubes are laid out as the
layout note says, in two patches of unequal size: five cubes far left and three nearer the middle.
The cheapest site is then the left mark (spot0); the mark next to where the dustpan lies (spot2) is
the worst. The left hand sets the pan down and keeps hold of it until every cube is in, the right
hand works the brush.
"""

import numpy as np

from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
LARGE = ["crumb0", "crumb1", "crumb2", "crumb3", "crumb4"]
SMALL = ["crumb5", "crumb6", "crumb7"]
CRUMBS = LARGE + SMALL
START = {
    "crumb0": (-0.39, -0.08, 0.02),
    "crumb1": (-0.35, -0.07, 0.02),
    "crumb2": (-0.32, -0.10, 0.02),
    "crumb3": (-0.37, -0.12, 0.02),
    "crumb4": (-0.34, -0.13, 0.02),
    "crumb5": (-0.12, -0.13, 0.02),
    "crumb6": (-0.08, -0.12, 0.02),
    "crumb7": (-0.10, -0.16, 0.02),
}
GRIP = {("right_gripper", "brush"): 0.02}
BRACE = {("left_gripper", "pan"): 0.02}


def _unit(vector):
    return np.asarray(vector[:2], dtype=float) / np.linalg.norm(vector[:2])


def _centre(s, cubes):
    return np.mean([s.pos[cube] for cube in cubes], axis=0)


def _packed(centre, along, count):
    """``count`` cubes packed four wide in front of a brush that pushes ``along``; ``centre`` is the front row."""
    across = np.array([-along[1], along[0]])
    side = (-0.045, -0.015, 0.015, 0.045)
    spots = [centre[:2] + side[i % 4] * across - 0.03 * (i // 4) * along for i in range(count)]
    return [np.array([x, y, 0.02]) for x, y in spots]


def _brush_to(s, point, steps, touch):
    """Carry the brush (clear of the table) to ``point``."""
    point = np.array([point[0], point[1], 0.02])
    s.move({"brush": point, "right_ee": point + UP}, steps, lift=0.04, contacts={**GRIP, **touch})


def _stroke(s, cubes, goals, touch, steps=10, pan_to=None):
    """One stroke: the brush pushes ``cubes`` to ``goals`` and ends 4 cm behind the hindmost of them.

    ``pan_to`` is where the stroke shoves the dustpan when nothing holds it.
    """
    goals = [np.asarray(goal, dtype=float) for goal in goals]
    along = _unit(np.mean(goals, axis=0) - _centre(s, cubes))
    back = min(float(goal[:2] @ along) for goal in goals) - 0.04
    centre = np.mean(goals, axis=0)[:2]
    end = centre + (back - float(centre @ along)) * along
    targets = dict(zip(cubes, goals, strict=True))
    targets.update({"brush": [*end, 0.02], "right_ee": np.array([*end, 0.02]) + UP})
    if pan_to is not None:
        targets["pan"] = pan_to
    pushing = {("brush", cube): 0.02 for cube in cubes}
    s.move(targets, steps, contacts={**GRIP, **touch, **pushing})


def _sweep_in(s, cubes, pan, touch, depth=0.03, slip=0.0):
    """Final stroke: pack ``cubes`` in front of the brush, then push the pack ``depth`` short of the pan centre."""
    here = _centre(s, cubes)
    along = _unit(pan - here)
    _brush_to(s, here[:2] - 0.09 * along, 5, touch)
    _stroke(s, cubes, _packed(here[:2] + 0.03 * along, along, len(cubes)), touch, steps=4)
    shove = np.array([*(slip * along), 0.0])
    goals = [goal + shove for goal in _packed(pan[:2] - depth * along, along, len(cubes))]
    _stroke(s, cubes, goals, touch, steps=10, pan_to=s.pos["pan"] + shove if slip else None)
    s.step(1, contacts={**GRIP, **touch})


def _scoop(s):
    """Slide the dustpan, mouth first, over both patches by hand and back to where it stood."""
    spot = s.pos["pan"].copy()
    large, small = _centre(s, LARGE), _centre(s, SMALL)
    s.grasp("left", "pan")
    riding = []
    for goal, steps, scooped in (
        ([large[0], large[1] - 0.04, 0.02], 10, LARGE),
        ([small[0], small[1] + 0.20, 0.02], 8, []),
        ([small[0], small[1] + 0.05, 0.02], 6, SMALL),
        (spot, 12, []),
    ):
        shift = np.asarray(goal) - s.pos["pan"]
        targets = {"pan": goal, "left_ee": np.asarray(goal) + UP}
        targets.update({cube: s.pos[cube] + shift for cube in riding})
        s.move(targets, steps, contacts=BRACE)
        s.step(2, contacts=BRACE)
        riding += scooped


def _deliver(s, goal):
    """Carry the loaded dustpan, cubes and all, to ``goal``."""
    shift = goal - s.pos["pan"]
    targets = {"pan": goal, "left_ee": goal + UP}
    targets.update({cube: s.pos[cube] + shift for cube in CRUMBS})
    s.move(targets, 12, lift=0.05, contacts={**GRIP, **BRACE})


def _play(compiled, strategy):
    s = Scenario(compiled, start=START)
    s.step(4)
    # the first stroke pushes one patch to the other: towards whichever lies in front of the pan
    first, second = (LARGE, SMALL) if strategy == "near_mark" else (SMALL, LARGE)
    toward = _unit(_centre(s, second) - _centre(s, first))
    site = s.region("spot2" if strategy == "near_mark" else "spot0")
    if strategy == "to_the_cubes":
        site = _centre(s, LARGE) + [0.0, -0.17, 0.0]  # right behind the large patch, on no marked spot
    keeps_hold = strategy not in ("unbraced", "scoop", "hand_on_pan")
    touch = {} if strategy in ("unbraced", "scoop") else BRACE

    if strategy in ("patch_by_patch", "one_by_one"):
        s.grasp("right", "brush")
        _brush_to(s, _centre(s, LARGE)[:2] + [0.0, -0.09], 8, {})
    elif strategy not in ("by_hand", "scoop"):
        s.grasp("right", "brush")
        _brush_to(s, _centre(s, first)[:2] - 0.08 * toward, 8, {})
    s.carry("left", "pan", site, 12, release=not keeps_hold)
    pan = s.pos["pan"].copy()

    if strategy == "scoop":  # the brush is never picked up
        s.step(6)
        _scoop(s)
    elif strategy == "patch_by_patch":  # each patch straight into the pan, never one pile
        _sweep_in(s, LARGE, pan, touch, depth=0.0)
        _sweep_in(s, SMALL, pan, touch, depth=0.06)
    elif strategy == "one_by_one":
        for index, cube in enumerate(CRUMBS):
            row = pan[:2] + [0.03 * (index % 4) - 0.045, 0.03 * (index // 4) - 0.04]
            _brush_to(s, s.pos[cube][:2] - 0.05 * _unit(row - s.pos[cube][:2]), 4, touch)
            _stroke(s, [cube], [[*row, 0.02]], touch, steps=6)
            s.step(1, contacts={**GRIP, **touch})
    elif strategy == "by_hand":  # carries the small patch to the pan in the gripper, sweeps the rest
        for index, cube in enumerate(SMALL):
            s.carry("right", cube, pan + [0.03 * index - 0.03, 0.06, 0.0], 8)
        s.grasp("right", "brush")
        _sweep_in(s, LARGE, pan, touch)
    else:
        if strategy == "unbraced":
            s.move({"left_ee": s.home["left_ee"]}, 6, contacts=GRIP)
        shift = _centre(s, second) - _centre(s, first) - 0.09 * np.array([*toward, 0.0])
        _stroke(s, first, [s.pos[cube] + shift for cube in first], touch)
        s.step(1, contacts={**GRIP, **touch})
        swept = CRUMBS[:-2] if strategy == "left_behind" else CRUMBS
        _sweep_in(s, swept, pan, touch, slip=0.04 if strategy == "unbraced" else 0.0)
        if strategy == "to_the_cubes":
            _deliver(s, s.region("spot0"))

    if strategy != "scoop":
        _brush_to(s, s.pos["brush"][:2] + [0.12, -0.10], 6, touch)
        s.holding.pop("brush", None)
    s.release("pan")
    s.go_home()
    s.step(6)
    return s.build()


def gather_then_one_stroke(compiled):
    return _play(compiled, "expert")


def lets_go_and_rests_a_hand_on_it(compiled):
    return _play(compiled, "hand_on_pan")


def pan_on_the_nearest_mark(compiled):
    return _play(compiled, "near_mark")


def patch_by_patch(compiled):
    return _play(compiled, "patch_by_patch")


def one_cube_at_a_time(compiled):
    return _play(compiled, "one_by_one")


def nobody_holds_the_pan(compiled):
    return _play(compiled, "unbraced")


def small_patch_by_hand(compiled):
    return _play(compiled, "by_hand")


def pan_taken_to_the_cubes(compiled):
    return _play(compiled, "to_the_cubes")


def pan_used_as_a_scoop(compiled):
    return _play(compiled, "scoop")


def two_cubes_left_behind(compiled):
    return _play(compiled, "left_behind")


CASES = [
    Case(
        "gather_then_one_stroke",
        gather_then_one_stroke,
        "pan on the left mark, held there throughout; small patch pushed to the large one, one stroke into the pan",
        success=True,
    ),
    Case(
        "lets_go_and_rests_a_hand_on_it",
        lets_go_and_rests_a_hand_on_it,
        "same sweep; the left hand lets go of the pan once it is down and only presses on it",
        success=True,
        equal=True,
    ),
    Case(
        "pan_on_the_nearest_mark",
        pan_on_the_nearest_mark,
        "puts the pan on the mark next to where it lay, far from the large patch; sweeps just as tidily",
        success=True,
        high=83,
        axes={"plan": (0.0, 0.0), "staging": (0.95, 1.0), "economy": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "patch_by_patch",
        patch_by_patch,
        "right site, but each patch is swept straight into the pan; the cubes never form one pile",
        success=True,
        high=96,
        axes={"staging": (0.5, 0.62), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "one_cube_at_a_time",
        one_cube_at_a_time,
        "right site, eight strokes: every cube is pushed into the pan on its own",
        success=True,
        high=88,
        axes={"staging": (0.44, 0.56), "economy": (0.45, 0.56), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "nobody_holds_the_pan",
        nobody_holds_the_pan,
        "same sweep with the left hand idle; the final stroke shoves the pan 4 cm along",
        success=True,
        high=97,
        axes={
            "economy": (0.7, 0.8),
            "care": (0.78, 0.88),
            "staging": (1.0, 1.0),
            "plan": (1.0, 1.0),
            "outcome": (1.0, 1.0),
        },
    ),
    Case(
        "small_patch_by_hand",
        small_patch_by_hand,
        "carries the three cubes of the small patch to the pan in the gripper and sweeps only the large patch",
        success=False,
        high=59,
        breaks=("sweep_not_pick",),
        axes={"outcome": (0.0, 0.2)},
    ),
    Case(
        "pan_taken_to_the_cubes",
        pan_taken_to_the_cubes,
        "sets the pan down behind the large patch, sweeps everything in there, then carries the full pan to the left mark",
        success=False,
        high=75,
        axes={"outcome": (0.8, 0.87), "economy": (0.0, 0.0), "plan": (1.0, 1.0)},
    ),
    Case(
        "pan_used_as_a_scoop",
        pan_used_as_a_scoop,
        "never picks up the brush: slides the pan over both patches by hand and back onto its mark",
        success=False,
        high=68,
        axes={"outcome": (0.8, 0.87), "economy": (0.0, 0.0)},
    ),
    Case(
        "two_cubes_left_behind",
        two_cubes_left_behind,
        "two cubes slip past the brush on the final stroke and stay on the table",
        success=False,
        high=66,
    ),
]
