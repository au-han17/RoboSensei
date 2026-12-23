"""The running simulator as the world of :class:`~task.RoboDojo.next_gen.pilots.moves.Hands`."""

import numpy as np


class Over(Exception):
    """The episode ended: the task succeeded or the step limit was reached."""


class Simulator:
    """The world of :class:`Hands` that is not made of paper."""

    def __init__(self, env):
        self.env, self.recorder = env, env.recorders[0]
        self.actions, self.log = 0, []

    def command(self, action) -> None:
        if self.env.end_flag[0] or self.env.take_action_cnt[0] >= self.env.step_lim:
            raise Over
        message = {}
        for side, (joints, opening) in action.items():
            message[f"{side}_arm_joint_state"] = [float(x) for x in joints]
            message[f"{side}_ee_joint_state"] = [float(opening)]
        self.env.take_action(message)
        self.actions += 1

    def pose(self, name):
        return self.recorder.pose(name)

    def closing(self, side, name, width) -> None:
        pass

    def grasped(self, side, name) -> None:
        self.note("grasped", side, name)

    def released(self, side, name) -> None:
        self.note("released", side, name)

    def note(self, what, side, name) -> None:
        holders = self.env.placement_monitor.holders(0, name)
        position, _ = self.pose(name)
        self.log.append(
            {"action": self.actions, "what": what, "arm": side, "object": name, "in_fingers_of": list(holders)}
            | {"position": np.round(position, 4).tolist()}
        )


def conditions(env) -> dict[str, float]:
    """Each condition RoboDojo's own check still waits for, evaluated on its own: 1 where it holds now."""
    manager, found = env.reward_manager, {}
    waiting = [entry for entries in (manager.check_list[0], manager.final_check_list[0]) for entry in entries]
    with manager._contact_eval_context([0], reuse_if_unchanged=True):
        for name, args in (condition for entry in waiting for condition in entry if isinstance(condition, tuple)):
            about = [value for key, value in args.items() if key.startswith("label")]
            found[f"{name} {about}"] = round(float(getattr(manager.func_parser, name)(args)), 3)
    return found
