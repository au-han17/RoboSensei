"""Tasks whose episodes are scored by KATA while they run.

``ProcessTask`` is a mixin for a ``TaskEnv`` task. It compiles the task's KATA spec, switches on the monitors
the spec needs, and records a trace from the first action on::

    class my_task(ProcessTask, TaskEnv):
        process_spec = "path/to/spec.yml"

        def run_reward(self): ...  # the final-state check, as in every other task


    env.scorecards()[0]  # the five SCOPE scores of the episode in environment 0
    env.recorders[0].finish().save(path)  # its trace
    env.reset_scene(0)  # where the instruction allows it: everything back to the start, the policy keeps its memory
    env.restart(0)  # the same scene again for a new episode, while the other environments go on with theirs

The verdict and score of ``run_reward`` and ``get_score`` are computed as before. Only the end of the episode differs:
other tasks end when ``run_reward`` is satisfied, these go on until KATA passes the episode as well and both hands
have rested for ``PatientRewardManager.REST`` seconds, or to the step limit. ``run_reward`` may accept a scene that is
not finished yet, and nobody should be stopped before a last correction.
"""

from contextlib import contextmanager
from copy import copy
from pathlib import Path

import numpy as np

from env.reward_manager.reward_manager import RewardManager
from kata.cli import load_inventory
from kata.compiler import compile_spec
from kata.recorder import TraceRecorder

# From the commanded link (link6) of the X5 arm to the middle of its finger pads, along the link's x axis.
FINGERTIP = 0.145


def unscaled_rotation(env, env_idx, label):
    """Rotation of static geometry with its scale taken out; None for everything else, which reports its own.

    ``GeometryObject.get_state`` extracts the quaternion from a matrix that still holds the scale. For an asset
    that is scaled by 1.2 and 1.13 along its two sides, that turns it by up to ten degrees.
    """
    layout = env.scene_manager.layout_manager
    name = layout.get_instance_name(env_idx, label)
    if layout.instance_type_by_env[env_idx].get(name) != "geometry":
        return None
    import omni.usd

    matrix = omni.usd.get_world_transform_matrix(layout.get_scene_object(env_idx, name).prim)
    rotation = matrix.RemoveScaleShear().ExtractRotationQuat()
    return [rotation.GetReal(), *rotation.GetImaginary()]


class PatientRewardManager(RewardManager):
    """Holds the reward back while the task's own check is satisfied but the KATA spec is not, or a hand still moves."""

    EVERY = 5  # actions between two looks: each scores the whole episode so far
    REST, STILL = 3.0, 0.01  # seconds that both hands have to stay within so many metres once the episode passes

    def __init__(self, num_envs):
        super().__init__(num_envs)
        self._looked, self._rested = {}, {}

    def reset(self, *args, **kwargs):
        self._looked, self._rested = {}, {}
        return super().reset(*args, **kwargs)

    def restart(self, env_idx):
        """The checks of one environment as at the start of an episode. The others keep what they have seen so far."""
        kept = [
            (part, {name: [copy(one) for one in own] for name, own in vars(part).items() if self._per_env(own)})
            for part in (self, self.func_parser)
        ]
        looked, rested = dict(self._looked), dict(self._rested)
        self.reset()
        self.init_state()
        self.env.run_reward()
        if hasattr(self.env, "get_score"):
            self.env.get_score()
        for part, lists in kept:
            for name, own in lists.items():
                now = getattr(part, name)
                if not self._per_env(now):  # a cache that is filled later
                    own[env_idx] = 0.0
                    setattr(part, name, own)
                    continue
                now[:] = [now[idx] if idx == env_idx else own[idx] for idx in range(self.num_envs)]
        self._looked = {idx: value for idx, value in looked.items() if idx != env_idx}
        self._rested = {idx: value for idx, value in rested.items() if idx != env_idx}

    def _per_env(self, value) -> bool:
        return isinstance(value, list) and len(value) == self.num_envs

    def step(self, env_idx_list=None, always=False):
        """The task's own check looks at the scene as often as KATA does: often enough for it, and it takes time."""
        every = range(self.num_envs) if env_idx_list is None else env_idx_list
        due = [idx for idx in every if always or self.env.take_action_cnt[idx] % self.EVERY == 0]
        if due:
            super().step(due)

    def get_reward(self, final_check=True, env_idx_list=None):
        rewards = super().get_reward(final_check, env_idx_list)
        if not final_check:
            rewards = [reward if reward <= 0 or self._passed(idx) else 0.0 for idx, reward in enumerate(rewards)]
        return rewards

    def _passed(self, env_idx) -> bool:
        now = self.env.take_action_cnt[env_idx]
        if now - self._looked.get(env_idx, -self.EVERY) < self.EVERY:
            return False
        self._looked[env_idx] = now
        recorder = self.env.recorders[env_idx]
        if not self.env.scorecard(env_idx).success:
            self._rested.pop(env_idx, None)
            return False
        hands, seconds = self._hands(env_idx), recorder.seconds
        since, place = self._rested.setdefault(env_idx, (seconds, hands))
        if np.linalg.norm(hands - place, axis=1).max() > self.STILL:
            self._rested[env_idx] = (seconds, hands)
            return False
        return seconds - since >= self.REST

    def _hands(self, env_idx) -> np.ndarray:
        manager = self.env.robot_manager
        poses = [manager.get_delta_endpose(robot, [env_idx])[env_idx] for robot in manager.robot_list]
        return np.array([np.asarray(pose, dtype=float)[:3] for pose in poses])


class ProcessTask:
    process_spec: str | Path
    process_params: dict = {}
    process_origin: tuple[float, float] | None = None  # where the spec counts x and y from; None: table centre
    resets = 0  # how often the scene may be reset during an episode, as the instruction says
    time_limit = None  # seconds for thinking and moving together, if the instruction sets any

    def __init__(self, config, app, **kwargs):
        super().__init__(config, app, **kwargs)
        self.attempts = [[] for _ in range(self.num_envs)]  # traces of an episode from before a reset of its scene
        self.reward_manager = PatientRewardManager(self.num_envs)
        self.compiled = compile_spec(self.process_spec, inventory=load_inventory())
        self.prepare(self.compiled)
        self.step_lim = self.compiled.spec.step_lim
        self.recorders = [
            TraceRecorder(
                self,
                self.compiled,
                env_idx=idx,
                tool=FINGERTIP,
                params=self.process_params,
                channels=self.process_channels(),
                origin=self.process_origin,
                rotations=unscaled_rotation,
            )
            for idx in range(self.num_envs)
        ]
        self._recording = [False] * self.num_envs  # from the first action of an episode on
        self._acting: tuple[int, ...] = ()  # environments that carry out an action now; the others stand still
        self._steps, self._seen = 0, [0] * self.num_envs  # physics steps in all, and up to the last one of an episode
        wiring = self.recorders[0].wiring()
        self.scene_manager.set_physics_overrides(
            {label: {"contact_report": True} for label in wiring["contact_report"]}
        )
        if wiring["contact_pairs"]:
            own = self.contact_monitor  # a task may watch contacts for its own checks
            self.enable_contact_monitor(
                labels=(*wiring["contact_labels"], *(own.labels if own else ())),
                velocity_labels=own.velocity_labels if own else (),
                contact_pairs=dict.fromkeys((*wiring["contact_pairs"], *(own.contact_pairs if own else ()))),
            )
        own = self.placement_monitor.item_supports if self.placement_monitor is not None else {}
        monitor = self.enable_placement_monitor(item_supports=dict.fromkeys(wiring["held_items"], "table") | own)
        # The monitor stores poses over those that the checks of a task take for the start of the episode. Contacts with
        # the support are read by such checks only, and reading them takes longer than the physics.
        monitor.remembered = monitor.supported = tuple(own)

    def prepare(self, compiled) -> None:
        """For conditions beyond those of the spec: whatever is compiled here is recorded as well."""

    def companion(self, env_idx: int, variant: str, ask=lambda what: what()):
        """What goes along with an episode in this scene, see ``pilots/variants``; None if there is nothing."""
        if variant:
            raise ValueError(f"{type(self).__name__} has no variant {variant!r}")

    def process_channels(self) -> dict:
        """Readers for what the spec takes from the task itself, like a liquid level: name -> f(env, env_idx)."""
        return {}

    def episode_params(self, env_idx) -> dict:
        """Parameters of the spec that differ from scene to scene; they win over ``process_params``."""
        return {}

    def object_rests(self, env_idx) -> dict:
        """How each asset is turned at rest and where its origin is then, see ``TraceRecorder``."""
        return {}

    def _post_setup_scene(self, sim):
        super()._post_setup_scene(sim)
        self.reward_manager.initialize(self)

    def reset(self, seed=None, options=None):
        self._recording, self.attempts = [False] * self.num_envs, [[] for _ in range(self.num_envs)]
        for recorder in self.recorders:
            recorder.rests = {}
        super().reset(seed=seed, options=options)
        self.reward_manager.reset()

    def reset_scene(self, env_idx=0) -> bool:
        """Put everything back to where it was at the start and go on, as often as ``resets`` allows; True if it did.

        For the policy it is not a new episode: nobody resets its model, so it can remember what happened. KATA scores the
        last attempt and keeps the ones before beside it. The steps taken so far are given back.
        """
        if self.end_flag[env_idx] or not self._recording[env_idx] or len(self.attempts[env_idx]) >= self.resets:
            return False
        self.attempts[env_idx].append(self.recorders[env_idx].finish())
        self._put_back(env_idx)
        return True

    def restart(self, env_idx) -> None:
        """The same scene once more, for a new episode. Other environments stand still until it has settled."""
        self.attempts[env_idx] = []
        self._put_back(env_idx)

    def _put_back(self, env_idx) -> None:
        self._recording[env_idx] = False
        self.robot_manager.restart(env_idx)
        self.scene_manager.apply_saved_poses([env_idx])
        for _ in range(500):  # as many steps as after the first reset
            self.sim_step(render=False)
        self.robot_manager.set_robot_init_state([env_idx])
        if self.contact_monitor is not None:
            self.contact_monitor.clear_env(env_idx)
        self.take_action_cnt[env_idx], self.success[env_idx], self.end_flag[env_idx] = 0, True, False
        self.reward_manager.restart(env_idx)

    def sim_step(self, render: bool = True):
        result = super().sim_step(render=render)
        self._steps += 1
        for idx in self._acting:
            if not self.end_flag[idx]:
                self.recorders[idx].capture()
                self._seen[idx] = self._steps
        return result

    def locate(self, env_idx):
        """The recorder of an environment, ready to give object poses in the table frame of the current scene."""
        recorder = self.recorders[env_idx]
        recorder.rests = self.object_rests(env_idx)
        recorder.params = {**self.process_params, **self.episode_params(env_idx)}
        recorder.locate_table()
        return recorder

    @contextmanager
    def reward_action_context(self, env_idx_list):
        for idx in env_idx_list:
            if not self._recording[idx]:  # the first action of the episode: the scene has settled
                self.locate(idx).reset()
                self._recording[idx] = True
            elif self._seen[idx] != self._steps:
                self.recorders[idx].skip()
        self._acting = tuple(env_idx_list)
        try:
            with super().reward_action_context(env_idx_list):
                yield
        finally:
            self._acting = ()

    def scorecard(self, env_idx):
        """The SCOPE scorecard of the episode so far. After a reset of the scene the last attempt counts."""
        return self.compiled.evaluate([*self.attempts[env_idx], self.recorders[env_idx].finish()])

    def scorecards(self) -> list:
        return [self.scorecard(env_idx) for env_idx in range(self.num_envs)]
