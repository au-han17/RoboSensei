"""Helpers shared by the scripted executions of the pilot tasks.

A scripted execution is a hand-written episode: it moves objects along straight lines and arcs
and declares contacts. It exercises the evaluator, not the physics. Positions are the centre of
an object's footprint at the height of its underside, exactly as in ``scenes.py``.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
import math

import numpy as np

from kata.compiler import CompiledSpec
from kata.geometry import yaw_to_quat
from kata.synthetic import Scenario
from task.RoboDojo.next_gen.pilots import layouts, scenes


def scenario(compiled: CompiledSpec, pilot_id: str, *, params: Mapping | None = None, seed: int = 0) -> Scenario:
    """A scripted episode that starts from the pilot's scene (for ``seed``, once its layout is sampled)."""
    spec = compiled.spec
    known = set(spec.objects)
    if pilot_id in layouts.PILOTS:
        sampled = layouts.sample(pilot_id, seed)
        params, items = {**layouts.episode_params(sampled), **(params or {})}, sampled.values()
        scene = {item.name: {"pos": list(item.pos), "yaw": item.yaw} for item in items if item.name in known}
    else:
        scene = {name: entry for name, entry in scenes.objects(pilot_id).items() if name in known}
    fluids = {m for entry in spec.assets.values() if entry.ref.startswith("Fluid/") for m in entry.members}
    missing = sorted(known - set(scene) - fluids)  # a fluid has no pose of its own: it is read through channels
    if missing:
        raise KeyError(f"{pilot_id}: scenes.py does not place {missing}")
    start = {name: entry["pos"] for name, entry in scene.items()}
    yaw = {name: math.radians(entry["yaw"]) for name, entry in scene.items() if entry["yaw"]}
    return Scenario(compiled, params=params, start=start, yaw=yaw)


def only_where(there: Callable[[dict], bool], pilot_id: str, build: Callable) -> Callable:
    """An execution that makes sense in some scenes only: ``build.applies(seed)`` tells in which.

    Without a seed it is played in the first scene of that kind.
    """

    def applies(seed: int) -> bool:
        return bool(there(layouts.sample(pilot_id, seed)))

    def played(compiled, seed: int | None = None):
        return build(compiled, seed=next(filter(applies, range(100))) if seed is None else seed)

    played.applies = applies
    return played


def hand_stays_out(build: Callable, **options) -> Callable:
    """The same execution, but the hand that worked last stays where it was over the table."""

    def played(compiled, **where):
        trace = build(compiled, **where, **options)
        out = {}
        for hand in ("left_ee", "right_ee"):
            way = np.linalg.norm(trace.pos[hand] - trace.pos[hand][0], axis=1)
            out[hand] = int(np.flatnonzero(way >= 0.8 * way.max())[-1]) if way.max() > 0.2 else -1
        hand = max(out, key=out.__getitem__)
        assert out[hand] >= 0, "no hand ever left its place"
        trace.pos[hand][out[hand] :] = trace.pos[hand][out[hand]]
        return trace

    if hasattr(build, "applies"):
        played.applies = build.applies
    return played


def arm_for(x: float) -> str:
    return "left" if x < 0.0 else "right"


def place(
    s: Scenario, name: str, goal: Sequence[float], *, lift: float = 0.06, steps: int = 12, arm: str | None = None
) -> None:
    """Pick an object up and set it down at ``goal`` (x, y, underside height)."""
    arm = arm or arm_for(float(s.pos[name][0]))
    s.carry(arm, name, list(goal), steps, lift=lift)


def turn(s: Scenario, name: str, yaw_deg: float) -> None:
    """Set the heading of an object (applied over the next recorded steps)."""
    s.quat[name] = np.asarray(yaw_to_quat(math.radians(yaw_deg)), dtype=float)


def slide(
    s: Scenario,
    arm: str,
    name: str,
    goal_xy: Sequence[float],
    *,
    yaw_from: float | None = None,
    yaw_to: float | None = None,
    steps: int = 14,
    also: Mapping[str, Sequence[float]] | None = None,
) -> None:
    """Push an object across its surface with the gripper, turning it on the way if asked.

    ``also`` moves other objects along (what gets shoved by the pushed one).
    """
    start = {key: s.pos[key].copy() for key in [name, *(also or {})]}
    goals = {name: np.array([goal_xy[0], goal_xy[1], start[name][2]])}
    for key, value in (also or {}).items():
        goals[key] = np.array([value[0], value[1], start[key][2]])
    touching = {(f"{arm}_gripper", name): 0.02}
    touching.update({(name, key): 0.02 for key in also or {}})
    s.move({f"{arm}_ee": start[name] + np.array([0.0, 0.0, 0.10])}, 6)
    for index in range(1, steps + 1):
        alpha = index / steps
        for key, goal in goals.items():
            s.pos[key] = start[key] + alpha * (goal - start[key])
        if yaw_from is not None and yaw_to is not None:
            turn(s, name, yaw_from + alpha * (yaw_to - yaw_from))
        s.pos[f"{arm}_ee"] = s.pos[name] + np.array([0.0, 0.0, 0.10])
        s.step(contacts=touching)


def finish(s: Scenario, settle: int = 6):
    """Let go of everything, bring both arms home and return the trace."""
    for name in list(s.holding):
        s.release(name)
    s.go_home()
    s.step(settle)
    return s.build()
