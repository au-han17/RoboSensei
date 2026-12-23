"""Worked example: four scripted strategies for ``align_blocks_tri_plane``.

Three blocks start on the table, a laptop stand and a low board.  All four strategies below
are scripted (no simulator); three of them end in exactly the same goal state -- a straight,
squared row with both arms home -- so a terminal-state check cannot tell them apart:

* ``expert``      gathers on the cheapest admissible surface (the table), sets the blocks
                  down already almost on one line, and finishes with one short stroke;
* ``wrong_plane`` carries two blocks up onto the stand, leaves the middle block 3 cm off the
                  line and needs two long strokes;
* ``shortcut``    stages sloppily, taps the row with the set square and then straightens it
                  by picking blocks up again;
* ``idle``        does nothing.

Run ``python -m env.process_eval demo`` to print their scorecards.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from env.process_eval.compiler import CompiledSpec, compile_spec
from env.process_eval.inventory import REPO_ROOT
from env.process_eval.scorecard import Scorecard
from env.process_eval.synthetic import Script
from env.process_eval.trace import WILDCARD, Trace

SPEC_PATH = REPO_ROOT / "task" / "RoboDojo" / "next_gen" / "specs" / "upgrade" / "align_blocks_tri_plane.yml"
DT = 0.05
CUBES = ("cube0", "cube1", "cube2")
CUBE_HALF = 0.0175
RULER_HALF_DEPTH = 0.0135
STAND_TOP = 0.039 + 0.03
BOARD_TOP = 0.008 + 0.008
START = {
    "stand": (-0.22, 0.02, 0.039),
    "board": (0.20, -0.02, 0.008),
    "plate": (0.02, 0.16, 0.0),
    "cube0": (0.00, -0.12, CUBE_HALF),
    "cube1": (-0.22, 0.02, STAND_TOP + CUBE_HALF),
    "cube2": (0.20, -0.02, BOARD_TOP + CUBE_HALF),
    "ruler": (0.0, -0.27, 0.010),
}


def _script() -> Script:
    script = Script(DT, START)
    script.monitor(("ruler", cube) for cube in CUBES)
    script.monitor((gripper, cube) for gripper in ("left_gripper", "right_gripper") for cube in CUBES)
    script.monitor((cube, WILDCARD) for cube in CUBES)  # a script knows every contact of its blocks
    script.wait(4)
    return script


def _sweep(
    script: Script, arm: str, theta: float, begin: float, stops: list[float], *, height: float, steps: int = 14
) -> None:
    """Hold the set square at heading ``theta`` and push along its normal.

    ``begin`` and ``stops`` are positions of the set square along that normal; a block is
    pushed as soon as the front face reaches it, exactly like a rigid straightedge would.
    """
    along = np.array([np.cos(theta), np.sin(theta)])
    normal = np.array([-np.sin(theta), np.cos(theta)])
    centre = np.mean([script.pos[cube][:2] for cube in CUBES], axis=0)
    lateral = float(centre @ along)
    ee = f"{arm}_ee"

    def ruler_at(offset: float) -> np.ndarray:
        return np.array([*(lateral * along + offset * normal), height])

    script.move({ee: script.pos["ruler"] + np.array([0.0, 0.0, 0.10])}, 8)
    grip = {"ruler": arm}
    script.move(
        {"ruler": ruler_at(begin), ee: ruler_at(begin) + np.array([0, 0, 0.10])},
        16,
        lift=0.05,
        yaw={"ruler": theta},
        held=grip,
    )
    current = begin
    for stop in stops:
        for index in range(1, steps + 1):
            offset = current + (stop - current) * index / steps
            script.pos["ruler"] = ruler_at(offset)
            script.pos[ee] = ruler_at(offset) + np.array([0, 0, 0.10])
            contacts = {}
            for cube in CUBES:
                reach = offset + RULER_HALF_DEPTH + CUBE_HALF
                position = float(script.pos[cube][:2] @ normal)
                if stop > current and reach >= position:
                    script.pos[cube][:2] += (reach - position) * normal
                    script.yaw[cube] = theta
                    contacts[("ruler", cube)] = 0.01
            script._frame(contacts=contacts, held=grip)
        current = stop
    script.wait(2, held=grip)
    script.wait(2)


def expert() -> Trace:
    script = _script()
    script.carry("left", "cube1", (-0.22, -0.075, CUBE_HALF), 16)
    script.carry("right", "cube2", (0.20, -0.165, CUBE_HALF), 16)
    script.go_home(8)
    theta = float(np.arctan2(-0.165 + 0.075, 0.42))
    normal = np.array([-np.sin(theta), np.cos(theta)])
    front = max(float(script.pos[cube][:2] @ normal) for cube in CUBES)
    _sweep(script, "right", theta, front - 0.11, [front + 0.004 - RULER_HALF_DEPTH - CUBE_HALF], height=0.010)
    script.go_home()
    script.wait(6)
    return script.build()


def wrong_plane() -> Trace:
    script = _script()
    height = STAND_TOP + CUBE_HALF
    script.carry("right", "cube0", (-0.31, 0.05, height), 24)
    script.carry("right", "cube2", (-0.13, 0.05, height), 24)
    script.go_home(8)
    reach = RULER_HALF_DEPTH + CUBE_HALF
    _sweep(script, "left", 0.0, -0.06, [0.0, -0.04, 0.055 - reach], height=STAND_TOP + 0.010)
    script.go_home()
    script.wait(6)
    return script.build()


def shortcut() -> Trace:
    script = _script()
    script.carry("left", "cube1", (-0.20, -0.07, CUBE_HALF), 16)
    script.carry("right", "cube2", (0.18, -0.22, CUBE_HALF), 16)
    script.go_home(8)
    reach = RULER_HALF_DEPTH + CUBE_HALF
    _sweep(script, "right", 0.0, -0.33, [-0.22 + 0.004 - reach, -0.30], height=0.010)
    # Straighten the row by hand instead of with the set square.
    script.carry("left", "cube1", (-0.07, -0.12, CUBE_HALF), 14)
    script.carry("right", "cube2", (0.06, -0.12, CUBE_HALF), 14, yaw=0.0)
    script.go_home(8)
    _sweep(script, "right", 0.0, -0.20, [-0.117 - reach], height=0.010)
    script.go_home()
    script.wait(6)
    return script.build()


def idle() -> Trace:
    script = _script()
    script.wait(80)
    return script.build()


STRATEGIES = {"expert": expert, "wrong_plane": wrong_plane, "shortcut": shortcut, "idle": idle}


def goal_reached(compiled: CompiledSpec, trace: Trace) -> bool:
    """What a terminal-state (BDDL-style) check sees: the final arrangement only."""
    values = compiled.probe(trace, ["aligned", "coplanar", "all_swept", "arms_home"])
    return all(value > 0.5 for value in values.values())


def run(spec_path: str | Path | None = None) -> dict[str, tuple[Scorecard, bool]]:
    """Score every strategy; returns ``name -> (scorecard, goal-state reached)``."""
    compiled = compile_spec(spec_path or SPEC_PATH)
    results = {}
    for name, build in STRATEGIES.items():
        trace = build()
        results[name] = (compiled.evaluate(trace), goal_reached(compiled, trace))
    return results


def format_table(results: dict[str, tuple[Scorecard, bool]]) -> str:
    header = f"{'strategy':<12} {'goal state':<10} {'success':<8} {'SCOPE':>6}   " + "  ".join(
        f"{axis[:7]:>7}" for axis in ("staging", "care", "outcome", "plan", "economy")
    )
    lines = [header, "-" * len(header)]
    for name, (card, goal) in results.items():
        axes = "  ".join(f"{card.axes[axis]:7.2f}" for axis in ("staging", "care", "outcome", "plan", "economy"))
        lines.append(
            f"{name:<12} {'reached' if goal else 'no':<10} {'yes' if card.success else 'no':<8} {card.total:6.1f}   {axes}"
        )
    return "\n".join(lines)
