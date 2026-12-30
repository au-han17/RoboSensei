"""The running simulator as the world of :class:`~task.RoboDojo.next_gen.pilots.moves.Hands`."""

import json
from pathlib import Path

import numpy as np

from kata.geometry import stand_cube
from task.RoboDojo.next_gen.pilots import layouts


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
        """Where a thing is. A cube, or a long thing as thick as it is wide, is taken to lie on whichever side is down: the
        hands need not care which."""
        position, quaternion = self.recorder.pose(name)
        edge = self.recorder.compiled.spec.cubes.get(name, layouts.THICK_AS_WIDE.get(name))
        return (position, quaternion) if edge is None else stand_cube(position, quaternion, edge)

    def level(self, mug):
        return self.env.level(0, mug)

    def left(self) -> float:
        return self.env.in_bottle(0)

    def spilled(self) -> float:
        return self.env.spilled(0)

    def reset_scene(self) -> None:
        if not self.env.reset_scene():
            raise RuntimeError("the scene cannot be reset any more")
        self.log.append({"action": self.actions, "what": "reset the scene"})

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

    def pushing(self, side, *names) -> None:
        for name in names:
            self.note("starts to push", side, name)

    def pushed(self, side, ends) -> None:
        for name in ends:
            self.note("pushed", side, name)

    def note(self, what, side, name) -> None:
        holders = self.env.placement_monitor.holders(0, name)
        position, _ = self.pose(name)
        self.log.append(
            {"action": self.actions, "what": what, "arm": side, "object": name, "in_fingers_of": list(holders)}
            | {"position": np.round(position, 4).tolist()}
        )


def judge(env, world: Simulator, folder: Path) -> tuple[dict, object]:
    """The verdict of KATA and of RoboDojo's own check on what has happened, and the scorecard.

    ``trace.npz`` and ``scorecard.json`` in ``folder`` are of the last attempt. Where the scene was reset, the traces of
    the attempts before are beside them, as ``trace_attempt1.npz`` and so on, and their scores in the scorecard.
    """
    parts = conditions(env)
    final = env.reward_manager.get_reward(final_check=True, env_idx_list=[0])[0]
    success = bool(env.success[0]) and bool(env.end_flag[0]) or final > 1 - 1e-3
    original = 100.0 if success else 0.0
    if hasattr(env, "get_score"):  # the base tasks without one have no partial score
        original = env.reward_manager.get_score(reward_lst=[1.0 if success else float(final)])[0]
    card = env.scorecard(0)
    folder.mkdir(parents=True, exist_ok=True)
    env.recorders[0].finish().save(folder / "trace.npz")
    for number, trace in enumerate(env.attempts, 1):
        trace.save(folder / f"trace_attempt{number}.npz")
    (folder / "scorecard.json").write_text(json.dumps(card.to_dict(), indent=1))
    return {
        "actions": world.actions,
        "resets": len(env.attempts),
        "kata_success": bool(card.success),
        "total": round(float(card.total), 2),
        "axes": {name: round(float(value), 4) for name, value in card.axes.items()},
        "original_success": success,
        "original_score": round(float(original), 2),
        "original_conditions_open": parts,
    }, card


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
