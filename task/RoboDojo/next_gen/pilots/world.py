"""The running simulator as the world of :class:`~task.RoboDojo.next_gen.pilots.moves.Hands`."""

import numpy as np

from kata.geometry import stand_cube


class Over(Exception):
    """The episode ended: the task succeeded, one of its own rules was broken or the step limit was reached."""


class Simulator:
    """The world of :class:`Hands` that is not made of paper.

    ``film`` = 3 takes a video frame at every third command (a frame is stored whenever the cameras are read).
    """

    def __init__(self, env, film: int = 0):
        self.env, self.recorder, self.film = env, env.recorders[0], film
        self.actions, self.log = 0, []

    def command(self, action) -> None:
        if self.env.end_flag[0] or self.env.take_action_cnt[0] >= self.env.step_lim:
            raise Over
        message = {}
        for side, (joints, opening) in action.items():
            message[f"{side}_arm_joint_state"] = [float(x) for x in joints]
            message[f"{side}_ee_joint_state"] = [float(opening)]
        if self.film and self.actions % self.film == 0:
            self.env.get_obs()
        self.env.take_action(message)
        self.actions += 1

    def pose(self, name):
        """Where a thing is. A cube is taken to stand on whichever side is down: the hands need not care which."""
        position, quaternion = self.recorder.pose(name)
        edge = self.recorder.compiled.spec.cubes.get(name)
        return (position, quaternion) if edge is None else stand_cube(position, quaternion, edge)

    def level(self, mug):
        return self.env.level(0, mug)

    def spilled(self) -> float:
        return self.env.spilled(0)

    def closing(self, side, name, width) -> None:
        pass

    def fingers(self, side) -> float:
        """How far the fingers are open now, 1 as at the start of the episode."""
        return self.recorder.opening(side)

    def missed(self, side, name) -> bool:
        """Whether the closed fingers hold nothing, as a robot can tell from how far they closed."""
        monitor = self.env.placement_monitor
        return name in monitor.item_supports and f"{side}_arm" not in monitor.holders(0, name)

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
            found[f"{name} {about}"] = round(float(getattr(manager.func_parser, name)({**args, "env_idx": 0})), 3)
            if name == "is_A_contacted_B_and_moved":  # which half is missing
                monitor, block = env.contact_monitor, args["label_A"]
                found[f"  {block} ready"] = float(monitor.is_env_ready(0))
                found[f"  {block} touched"] = float(monitor.has_contacted(0, block, args["label_B"]))
                instance = env.scene_manager.layout_manager.get_instance_name(env_idx=0, label=block)
                found[f"  {block} has a start pose"] = float(
                    "pose" in manager.func_parser.pre_state[0].get(instance, {})
                )
    return found
