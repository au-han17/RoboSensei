"""Scripted episodes for hang_mugs_assigned_hooks.

Nominal scene: the tree stands at the left, mug0 (large, lower hooks only) in the middle, mug1 (any
hook) at the far right, mug2 (upper hooks only) in front of the tree. The shortest matching that
respects the fit puts mug0 on hook0, mug1 on hook2 and mug2 on hook3. A mug is brought to a point
10 cm outside its hook and pushed straight in, handle first; detours keep clear of the other hooks.
"""

import numpy as np

from env.process_eval.geometry import yaw_to_quat
from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

UP = np.array([0.0, 0.0, 0.10])
REACH = 0.045  # handle_reach: from the centre of a mug to its handle
OUT = {"hook0": (1.0, 0.0), "hook1": (-1.0, 0.0), "hook2": (0.0, 1.0), "hook3": (0.0, -1.0)}  # where a hook points
LEFT_OF_TREE = [(-0.47, 0.085, 0.26), (-0.40, 0.30, 0.26)]  # the way round to the far side of the tree

BEST = [("mug0", "hook0", ()), ("mug2", "hook3", ()), ("mug1", "hook2", ())]
NEAR_HOOK_TO_THE_FAR_MUG = [("mug1", "hook0", ()), ("mug0", "hook1", [(-0.45, -0.10, 0.14)]), ("mug2", "hook3", ())]
HOOK_SOMEONE_NEEDS = [("mug0", "hook0", ()), ("mug1", "hook3", ()), ("mug2", "hook2", LEFT_OF_TREE)]
DOES_NOT_FIT = [("mug0", "hook2", [(-0.05, 0.30, 0.26)]), ("mug1", "hook0", ()), ("mug2", "hook3", ())]


def _play(compiled, plan, body_first=False):
    s = Scenario(compiled)
    s.step(4)
    for mug, hook, via in plan:
        tip = s.pos["tree"] + np.array(compiled.spec.frames[hook].offset)
        out = np.array([*OUT[hook], 0.0])
        arm = "left" if (s.pos[mug][0] + tip[0]) / 2 < 0 else "right"
        hold = {(f"{arm}_gripper", mug): 0.02}
        handle_in = yaw_to_quat(np.arctan2(-out[1], -out[0]))
        handle_out = yaw_to_quat(np.arctan2(out[1], out[0]))

        def go(point, steps, contacts=None, mug=mug, arm=arm, hold=hold):
            s.move({mug: point, f"{arm}_ee": point + UP}, steps, contacts={**hold, **(contacts or {})})

        s.grasp(arm, mug)
        s.quat[mug] = handle_out if body_first else handle_in
        for point in via:
            go(np.array(point), 10)
        go(tip + (REACH + 0.10) * out, 12)
        if body_first:  # the body meets the hook with the handle on the far side; back out and turn round
            go(tip + 0.03 * out, 6)
            s.step(2, contacts={**hold, (mug, "tree"): 0.6})
            go(tip + (REACH + 0.10) * out, 6)
            s.quat[mug] = handle_in
        go(tip + REACH * out, 8)
        s.step(1, contacts={**hold, (mug, "tree"): 0.05})
        s.release(mug)
    s.go_home()
    s.step(6)
    return s.build()


def best_hooks_handle_first(compiled):
    return _play(compiled, BEST)


def far_mug_takes_near_hook(compiled):
    return _play(compiled, NEAR_HOOK_TO_THE_FAR_MUG)


def takes_a_hook_mug2_needs(compiled):
    return _play(compiled, HOOK_SOMEONE_NEEDS)


def body_first_then_turned(compiled):
    return _play(compiled, BEST, body_first=True)


def large_mug_on_upper_hook(compiled):
    return _play(compiled, DOES_NOT_FIT)


CASES = [
    Case(
        "best_hooks_handle_first",
        best_hooks_handle_first,
        "mug0 on hook0, mug2 on hook3, mug1 on hook2, each pushed straight in with the handle leading",
        success=True,
    ),
    Case(
        "far_mug_takes_near_hook",
        far_mug_takes_near_hook,
        "hangs the far mug on hook0 first, so the large mug has to go round to hook1; all three hang",
        success=True,
        high=93,
        axes={"plan": (0.4, 0.65), "outcome": (1.0, 1.0)},
    ),
    Case(
        "takes_a_hook_mug2_needs",
        takes_a_hook_mug2_needs,
        "puts mug1 on hook3, the near hook that fits mug2, which then goes round to hook2; all three hang",
        success=True,
        high=81,
        axes={"plan": (0.0, 0.1), "outcome": (1.0, 1.0)},
    ),
    Case(
        "body_first_then_turned",
        body_first_then_turned,
        "best hooks, but every mug bumps in body first and is turned round at the tree; identical final state",
        success=True,
        high=85,
        axes={"staging": (0.0, 0.1), "care": (0.8, 0.95), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "large_mug_on_upper_hook",
        large_mug_on_upper_hook,
        "hangs the large mug on hook2, which it does not fit; it travels no further than the best matching",
        success=False,
        high=83,
        axes={"plan": (0.0, 0.05)},
    ),
]
