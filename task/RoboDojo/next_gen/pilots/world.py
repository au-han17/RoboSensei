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

    Several episodes can go on side by side: ``index`` is the environment of this one. Each then has a thread, and what
    it wants from the simulator goes through ``floor`` (see ``src/agent_eval/floor.py``), which also takes the films.
    """

    def __init__(self, env, film: int = 0, index: int = 0, floor=None):
        self.env, self.index, self.recorder, self.film, self.floor = env, index, env.recorders[index], film, floor
        self.actions, self.log = 0, []
        self.along = None  # what goes along with this episode, see variants
        self.most = None  # commands that this episode may take in all; None: as many as the task allows

    def ask(self, what):
        """``what()``, called by the only thread that may touch the simulator."""
        return what() if self.floor is None else self.floor.ask(what)

    def command(self, action) -> None:
        most = self.env.step_lim if self.most is None else self.most
        if self.env.end_flag[self.index] or self.env.take_action_cnt[self.index] >= most:
            raise Over
        message = {}
        for side, (joints, opening) in action.items():
            message[f"{side}_arm_joint_state"] = [float(x) for x in joints]
            message[f"{side}_ee_joint_state"] = [float(opening)]
        if self.floor is not None:
            self.floor.command(self.index, message)
        else:
            if self.film and self.actions % self.film == 0:
                self.env.get_obs()
            self.env.take_action(message)
        self.actions += 1
        if self.along:
            self.along.moved_on()

    def pose(self, name):
        """Where a thing is. A cube, or a long thing as thick as it is wide, is taken to lie on whichever side is down: the
        hands need not care which."""
        position, quaternion = self.ask(lambda: self.recorder.pose(name))
        edge = self.recorder.compiled.spec.cubes.get(name, layouts.THICK_AS_WIDE.get(name))
        edge = self.recorder.params[edge[1:]] if isinstance(edge, str) else edge
        return (position, quaternion) if edge is None else stand_cube(position, quaternion, edge)

    def level(self, mug):
        return self.ask(lambda: self.env.level(self.index, mug))

    def left(self) -> float:
        return self.ask(lambda: self.env.in_bottle(self.index))

    def spilled(self) -> float:
        return self.ask(lambda: self.env.spilled(self.index))

    def reset_scene(self) -> None:
        if not self.ask(lambda: self.env.reset_scene(self.index)):
            raise RuntimeError("the scene cannot be reset any more")
        if self.along:
            self.along.again()
        self.log.append({"action": self.actions, "what": "reset the scene"})

    def closing(self, side, name, width) -> None:
        pass

    def fingers(self, side) -> float:
        """How far the fingers are open now, 1 as at the start of the episode."""
        return self.ask(lambda: self.recorder.opening(side))

    def missed(self, side, name) -> bool:
        """Whether the closed fingers hold nothing, as a robot can tell from how far they closed."""
        monitor = self.env.placement_monitor
        return name in monitor.item_supports and f"{side}_arm" not in monitor.holders(self.index, name)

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
        holders = self.env.placement_monitor.holders(self.index, name)
        position, _ = self.pose(name)
        self.log.append(
            {"action": self.actions, "what": what, "arm": side, "object": name, "in_fingers_of": list(holders)}
            | {"position": np.round(position, 4).tolist()}
        )


def together(env, film: int = 0):
    """The step of a ``Floor``: moves the robots of some scenes by one command each. ``film`` = 3 takes a video frame of
    those that move at every third step."""
    moved = 0

    def step(commands: dict[int, dict]) -> None:
        nonlocal moved
        scenes = sorted(commands)
        if film and moved % film == 0:
            env.get_obs_batch(env_idx_list=scenes, copied=False)
        env.take_action_batch([commands[scene] for scene in scenes], env_idx_list=scenes)
        moved += 1

    return step


def judge(env, world: Simulator, folder: Path) -> tuple[dict, object]:
    """The verdict of KATA and of RoboDojo's own check on what has happened, and the scorecard.

    ``trace.npz`` and ``scorecard.json`` in ``folder`` are of the last attempt. Where the scene was reset, the traces of
    the attempts before are beside them, as ``trace_attempt1.npz`` and so on, and their scores in the scorecard.
    """
    own = world.index
    env.reward_manager.step([own], always=True)
    parts = conditions(env, own)
    final = env.reward_manager.get_reward(final_check=True, env_idx_list=[own])[own]
    success = bool(env.success[own]) and bool(env.end_flag[own]) or final > 1 - 1e-3
    original = 100.0 if success else 0.0
    if hasattr(env, "get_score"):  # the base tasks without one have no partial score
        reached = [1.0 if success else float(final) if idx == own else 0.0 for idx in range(env.num_envs)]
        original = env.reward_manager.get_score(reward_lst=reached)[own]
    card = env.scorecard(own)
    folder.mkdir(parents=True, exist_ok=True)
    env.recorders[own].finish().save(folder / "trace.npz")
    for number, trace in enumerate(env.attempts[own], 1):
        trace.save(folder / f"trace_attempt{number}.npz")
    (folder / "scorecard.json").write_text(json.dumps(card.to_dict(), indent=1))
    return {
        "actions": world.actions,
        "resets": len(env.attempts[own]),
        "kata_success": bool(card.success),
        "total": round(float(card.total), 2),
        "axes": {name: round(float(value), 4) for name, value in card.axes.items()},
        "original_success": success,
        "original_score": round(float(original), 2),
        "original_conditions_open": parts,
    }, card


def conditions(env, own: int = 0) -> dict[str, float]:
    """Each condition RoboDojo's own check still waits for, evaluated on its own: 1 where it holds now."""
    manager, found = env.reward_manager, {}
    waiting = [entry for entries in (manager.check_list[own], manager.final_check_list[own]) for entry in entries]
    with manager._contact_eval_context([own], reuse_if_unchanged=True):
        for name, args in (condition for entry in waiting for condition in entry if isinstance(condition, tuple)):
            about = [value for key, value in args.items() if key.startswith("label")]
            found[f"{name} {about}"] = round(float(getattr(manager.func_parser, name)({**args, "env_idx": own})), 3)
            if name == "is_A_contacted_B_and_moved":  # which half is missing
                monitor, block = env.contact_monitor, args["label_A"]
                found[f"  {block} ready"] = float(monitor.is_env_ready(own))
                found[f"  {block} touched"] = float(monitor.has_contacted(own, block, args["label_B"]))
                instance = env.scene_manager.layout_manager.get_instance_name(env_idx=own, label=block)
                found[f"  {block} has a start pose"] = float(
                    "pose" in manager.func_parser.pre_state[own].get(instance, {})
                )
    return found
