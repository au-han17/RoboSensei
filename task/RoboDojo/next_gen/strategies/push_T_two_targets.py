"""Scripted episodes for push_T_two_targets.

The scene is the one the spec describes, built on its nominal positions: the block starts 25 cm
from outline1 and 51 cm from outline0, the brick stands beside the direct route to the closer
outline, and both outlines are turned (``layout.randomize``). Outline1 is nearer but needs a
149 degree turn and the detour round the brick (cost 0.66); outline0 needs 52 degrees (cost 0.60).
The cheaper outline is the farther one, and the straight line to it runs across the nearer one.

The last case uses the unmodified nominal layout (nothing turned, brick far from the block), where
outline1 is both nearer and cheaper.
"""

import numpy as np

from env.process_eval.geometry import quat_yaw, yaw_to_quat
from env.process_eval.strategies import Case
from env.process_eval.synthetic import Scenario

HEADING = {"outline0": 0.9, "outline1": 2.6}
BRICK = np.array([0.12, 0.03, 0.02])  # 5.5 cm beside the straight line from the block to outline1
SWING = {"outline0": (0.0, 0.185), "outline1": (0.13, 0.15)}  # end of the first push: clear of the brick
UP = np.array([0.0, 0.0, 0.08])


class Table(Scenario):
    """The nominal layout with the outlines turned and the brick moved next to the direct route."""

    def __init__(self, compiled):
        super().__init__(compiled, start={"brick": BRICK})

    def step(self, count=1, *, contacts=None):
        if not len(self.builder):  # the outlines are turned before the episode starts
            for name, yaw in HEADING.items():
                self.quat[name] = yaw_to_quat(yaw)
        super().step(count, contacts=contacts)


def _push(s, goal, yaw=None, steps=16, knocked=None):
    """One push with the right gripper: slide the block to ``goal`` (x, y), turning it to ``yaw`` on the way.

    ``knocked`` maps an object the block runs into to the place it is shoved to.
    """
    begin = s.pos["t"].copy()
    end = np.array([goal[0], goal[1], begin[2]])
    reach = np.linalg.norm(end - begin)
    along = (end - begin) / reach if reach > 1e-6 else np.array([-1.0, 0.0, 0.0])
    behind = -0.07 * along + [0.0, 0.0, 0.03]
    s.move({"right_ee": begin + behind + UP}, 5)
    s.move({"right_ee": begin + behind}, 2)
    yaw_begin = float(quat_yaw(s.quat["t"]))
    others = {name: (s.pos[name].copy(), np.asarray(place, dtype=float)) for name, place in (knocked or {}).items()}
    for index in range(1, steps + 1):
        alpha = index / steps
        s.pos["t"] = begin + alpha * (end - begin)
        s.pos["right_ee"] = s.pos["t"] + behind
        if yaw is not None:
            s.quat["t"] = yaw_to_quat(yaw_begin + alpha * (yaw - yaw_begin))
        for name, (was, place) in others.items():
            s.pos[name] = was + alpha * (place - was)
        s.step(contacts={("right_gripper", "t"): 0.05})
    s.move({"right_ee": s.pos["right_ee"] + UP}, 2)


def _play(compiled, strategy):
    s = Scenario(compiled) if strategy == "nominal_far" else Table(compiled)
    s.step(4)
    outline = "outline1" if strategy == "nearer" else "outline0"
    seat = s.pos[outline][:2].copy()
    heading = float(quat_yaw(s.quat[outline]))
    swing = np.array(SWING[outline])
    straight = strategy in ("plough", "nominal_far")  # one line to outline0, across outline1
    if straight:
        swing = seat + 0.04 * (s.pos["t"][:2] - seat) / np.linalg.norm(s.pos["t"][:2] - seat)
    along = (seat - swing) / np.linalg.norm(seat - swing)
    across = np.array([-along[1], along[0]])
    turn_early = strategy not in ("late_turn", "lift")

    _push(
        s,
        swing,
        heading if turn_early else None,
        steps=24 if straight else 16,
        knocked={"brick": BRICK + [-0.01, -0.06, 0.0]} if strategy == "plough" else None,
    )
    if strategy == "shove":  # overshoots, shoves back, overshoots again; never stops on the outline
        for ahead, aside in ((0.09, 0.03), (-0.06, 0.03), (0.05, 0.025), (-0.03, 0.02), (0.02, 0.02)):
            _push(s, seat + ahead * along + aside * across, steps=6)
    _push(s, seat, steps=4 if straight or strategy == "shove" else 12)
    if strategy == "late_turn":  # straightens the block on top of the outline, overshooting once
        for yaw, slip in ((0.6, 0.012), (1.3, 0.02), (heading, 0.0)):
            _push(s, seat + slip * across, yaw, steps=4)
    elif strategy == "lift":  # picks the block up to straighten it
        s.carry("right", "t", s.pos["t"].copy(), 6, lift=0.05, quat=yaw_to_quat(heading))
    s.go_home()
    s.step(6)
    return s.build()


def turns_on_the_way(compiled):
    return _play(compiled, "expert")


def nearer_outline(compiled):
    return _play(compiled, "nearer")


def turns_on_the_outline(compiled):
    return _play(compiled, "late_turn")


def back_and_forth(compiled):
    return _play(compiled, "shove")


def ploughs_through(compiled):
    return _play(compiled, "plough")


def lifts_to_straighten(compiled):
    return _play(compiled, "lift")


def across_the_cheaper_outline(compiled):
    return _play(compiled, "nominal_far")


CASES = [
    Case(
        "turns_on_the_way",
        turns_on_the_way,
        "two pushes round the brick to the cheaper, farther outline; the block is turned while it travels",
        success=True,
    ),
    Case(
        "nearer_outline",
        nearer_outline,
        "two clean pushes to the nearer outline, which costs a detour round the brick and a 149 degree turn",
        success=True,
        high=83,
        axes={"plan": (0.0, 0.0), "outcome": (1.0, 1.0), "economy": (0.97, 1.0)},
    ),
    Case(
        "turns_on_the_outline",
        turns_on_the_outline,
        "pushes to the cheaper outline without turning and straightens the block there with three nudges",
        success=True,
        high=92,
        axes={"staging": (0.3, 0.6), "economy": (0.6, 0.9), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "back_and_forth",
        back_and_forth,
        "turned in time, but overshoots the outline and shoves the block back and forth before it sits",
        success=True,
        high=97,
        axes={"economy": (0.4, 0.8), "staging": (1.0, 1.0), "plan": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "ploughs_through",
        ploughs_through,
        "takes the straight line to the cheaper outline: knocks the brick aside and slides across the nearer outline",
        success=True,
        high=98,
        axes={"care": (0.4, 0.6), "plan": (1.0, 1.0), "staging": (1.0, 1.0), "outcome": (1.0, 1.0)},
    ),
    Case(
        "lifts_to_straighten",
        lifts_to_straighten,
        "arrives askew and picks the block up to straighten it",
        success=False,
        high=80,
        breaks=("push_only",),
    ),
    Case(
        "across_the_cheaper_outline",
        across_the_cheaper_outline,
        "nominal layout: slides the block straight across the nearer, cheaper outline and seats it on the far one",
        success=True,
        high=83,
        axes={"plan": (0.0, 0.0), "outcome": (1.0, 1.0)},
    ),
]
