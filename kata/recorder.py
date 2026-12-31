"""Record a :class:`~kata.trace.Trace` from a running RoboDojo ``TaskEnv``.

STATUS: used in Isaac Sim 6.1 through ``env/environment/process_task.py``, on ``push_T`` and on the pilots. On
``push_T`` recorded poses lie within 0.005 mm of the simulator's, and KATA and RoboDojo's own check agree in all six test
episodes (``task/RoboDojo/next_gen/pilots/recorder_test.py``). Joints of articulated objects have not been read in the
simulator yet, because no pilot has any. The module never imports Isaac Sim itself: it only calls methods on the
environment it is handed (``scene_manager.layout_manager``, ``robot_manager``, ``contact_monitor``,
``placement_monitor``).

Typical use inside a task (one environment of the batch)::

    compiled = compile_spec(spec_path)
    recorder = TraceRecorder(env, compiled, period=0.05, joints={"toaster_lever": ("toaster", "lever_joint")})
    wiring = recorder.wiring()  # what to pass to enable_contact_monitor(...) etc.
    ...
    recorder.reset()  # after env.reset()
    ...
    recorder.capture()  # after every physics step, e.g. from TaskEnv.sim_step
    ...
    card = recorder.scorecard()  # SCOPE scorecard of the episode
    reward = recorder.dense_reward()  # one reward per recorded frame, relabelled at episode end

``period`` is the time between two recorded frames. RoboDojo steps physics at 250 Hz
(``sim_config.dt`` = 0.004 s); the scripted episodes of this repository are written at one frame
every 0.05 s, and their reference executions keep their score when only every other frame is
recorded. Contact impulses are summed over the physics steps between two frames, so a contact
shorter than a frame is not lost. Poses, holds and joints are read at the frame: a pose that is
reached and left again within one period is not seen, which is why a specification detects brief
interactions (a strike, a tap) through contacts.

The impulse a spec reads is the impulse of one frame. For an impact that does not depend on the
period, for a sustained push it grows with it, so the impulse limits in the specs hold for the
0.05 s frame they were written for. That is the default period.

JOINTS

A spec reads a joint as a quantity with a direction of its own, and the mapping from the scene's
joint has to produce that. Read off the base tasks, which test the same joints as a share of the
joint range (``is_joint_position_above_ratio`` / ``below_ratio``), and not yet confirmed in
simulation:

==================  ==================================================  ===============================  =============
spec joint          what the spec expects                               base task                        mode
==================  ==================================================  ===============================  =============
``toaster_lever``   0 up .. 1 pressed down                              down = share above 0.85          ``ratio``
``carton_lid``      0 open .. 1 closed                                  closed = share above 0.9         ``ratio``
``laptop_hinge``    lid opening, 0 closed .. 1 open                     closed = share above 0.85        ``inverse``
                    (store_laptop_and_headphones_blocked)
``laptop_hinge``    lid opening in radians, 0 closed                    closed = share above 0.85        ``below_upper``
                    (power_up_workstation)
``*_press``         0 released .. 1 pressed (all buttons)               pressed = share below 0.5        ``inverse``
==================  ==================================================  ===============================  =============

ASSUMPTIONS

* Frame: env-local coordinates have z up and their x/y axes parallel to the table edges, with
  +x to the robot's right and +y away from it. ``table_yaw`` rotates them if that is not so. The
  trace origin is the centre of the table top (``layout_manager.table_info``), or the point of the table
  top at ``origin`` (env-local x and y) for a spec whose positions are given from there.
* Quaternions returned by the layout and robot managers are ``w, x, y, z``.
* A spec speaks of the centre of an object's footprint at the height of its underside, and of a heading that
  is 0 when the object lies as the spec draws it. The scene reports the asset's own origin and axes, which can
  be anywhere. ``rests`` gives, per object, how the asset is turned when it lies that way and where its origin
  is then, seen from the footprint centre; without an entry the scene's pose is taken as it is.
* The robot manager reports the last arm link. ``tool`` is the distance from there to the fingertips along the
  link's x axis.
* ``placement_monitor.is_held`` says *that* an object is pinched, not by which arm. The arm is
  guessed: every arm whose tool centre is within ``hold_radius`` of the object (the nearest one
  if none is), then narrowed down, since a hand pinches one thing at a time and not with open
  fingers. The guess is wrong when two hands work close together on different objects. The
  monitor already knows the robot of each fingertip contact; once it exposes that as
  ``holders(env_idx, label)`` the recorder uses it and the guess goes away.
* Gripper opening is normalised by the opening measured at ``reset()`` (grippers start open).
* Contacts come from ``contact_monitor``, which today only knows labelled scene objects.
  Object <-> object pairs are read from it, with impulses. It does not report the gripper
  fingers or the table top, so by default a spec that reads a contact with either, or "contact
  with anything", is refused: scoring stops with a message that names the pair. Of the 56 draft
  specs, 35 read no contact or object <-> object contacts only and are not affected.

  Both gaps close when the monitor registers the table top and the gripper fingers as contact
  bodies (``PlacementContactMonitor.bind_scene`` already resolves their prim paths). Map them
  with ``labels={"table": ..., "left_gripper": ..., "right_gripper": ...}`` and every pair then
  comes from the monitor.

  Whose fingers touch an object is also known when the placement monitor watches that object and has
  ``touchers``; these contacts are then recorded without an impulse.

  Until then ``approximate=True`` fills in what it can: a gripper touches an object when that
  arm holds it or when its tool centre is within ``touch_radius`` of the object's origin (no
  impulse; a push with the side of a finger, a hand on a long object or on cloth is missed), and
  "contact with anything" leaves out the table. A pair that a spec names with the table is
  refused either way. :meth:`TraceRecorder.wiring` lists what is approximated and what is left out.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

import numpy as np

from kata.compiler import CompiledSpec
from kata.errors import TraceError
from kata.geometry import quat_multiply, quat_rotate
from kata.scorecard import DenseReward, Scorecard
from kata.trace import EE_ENTITIES, GRIPPER_BODIES, STATIC_BODIES, WILDCARD, Trace, TraceBuilder, pair_key

ARM_OF_ROBOT = {"left_arm": "left", "right_arm": "right", "support_arm0": "support"}
FRAME_PERIOD = 0.05  # seconds between two recorded frames; the frame the specs' impulse limits were written for
NEVER_HELD = ("fixture", "support", "cue")  # roles that are never picked up: no grasp tracking needed
JOINT_MODES = {
    "ratio": "ratio",
    True: "ratio",
    "inverse": "inverse",
    "raw": "raw",
    False: "raw",
    "below_upper": "below_upper",
}
Reader = Callable[[Any, int], float]


class TraceRecorder:
    """Samples what a compiled spec needs, once per control step, into a trace.

    Parameters
    ----------
    env:
        A ``TaskEnv`` (or anything with the same managers).
    compiled:
        The compiled process spec; its requirements decide what is read.
    env_idx:
        Which environment of the batch to record.
    labels:
        Spec object name -> scene label, where they differ (default: identical). A gripper
        (``left_gripper``) or ``table`` listed here is read from ``contact_monitor`` under that label.
    joints:
        Spec joint name -> ``(scene label, dof name)`` or ``(scene label, dof name, mode)``, or a
        ``reader(env, env_idx) -> float``. Modes: ``"ratio"`` (default) is the position between
        the joint limits, 0 at the lower and 1 at the upper one; ``"inverse"`` is 1 minus that;
        ``"raw"`` is the joint position; ``"below_upper"`` is the upper limit minus the position.
        ``True`` and ``False`` stand for ``"ratio"`` and ``"raw"``. See JOINTS above.
    channels:
        Spec channel name -> ``reader(env, env_idx) -> float`` (fluid levels, power state, ...).
    keypoints:
        Spec keypoint-frame name -> ``reader(env, env_idx) -> position`` in env-local coordinates.
    params:
        Episode parameters (``$name`` in the spec) that are known up front.
    period:
        Seconds between two recorded frames, 0.05 by default (``None``: every call of
        :meth:`capture` records, which changes what an impulse limit means).
    rests:
        Spec object name -> ``(rotation, origin)``: quaternion of the asset at rest and position of its origin
        relative to the centre of the footprint at the underside (see ASSUMPTIONS above).
    rotations:
        ``reader(env, env_idx, scene label) -> quaternion or None``, asked for every object whose pose is read.
        None keeps the rotation that the layout manager reports. For static geometry that one is wrong once the
        asset is scaled: RoboDojo reads it off a matrix that still holds the scale.
    tool:
        Distance from the reported arm link to the fingertips, along the link's x axis.
    approximate:
        Accept gripper contacts read from holds and tool-centre distance, and "contact with
        anything" without the bodies that are not reported (see ASSUMPTIONS above).
    """

    def __init__(
        self,
        env: Any,
        compiled: CompiledSpec,
        *,
        env_idx: int = 0,
        labels: Mapping[str, str] | None = None,
        joints: Mapping[str, tuple] | None = None,
        channels: Mapping[str, Reader] | None = None,
        keypoints: Mapping[str, Callable[[Any, int], Any]] | None = None,
        params: Mapping[str, Any] | None = None,
        period: float | None = FRAME_PERIOD,
        rests: Mapping[str, tuple[Any, Any]] | None = None,
        rotations: Callable[[Any, int, str], Any] | None = None,
        tool: float = 0.0,
        approximate: bool = False,
        table_yaw: float = 0.0,
        origin: tuple[float, float] | None = None,
        hold_radius: float = 0.12,
        touch_radius: float = 0.04,
        closed_below: float = 0.6,
    ):
        self.env = env
        self.compiled = compiled
        self.env_idx = int(env_idx)
        self.labels = dict(labels or {})
        self.joint_map = dict(joints or {})
        self.channel_readers = dict(channels or {})
        self.keypoint_readers = dict(keypoints or {})
        self.params = dict(params or {})
        if period is not None and not period > 0:
            raise TraceError("period is a positive number of seconds")
        self.period = period
        self.rests = dict(rests or {})
        self.rotations = rotations
        self.tool = float(tool)
        self.approximate = bool(approximate)
        self.table_yaw = float(table_yaw)
        self.table_origin = None if origin is None else (float(origin[0]), float(origin[1]))
        self.hold_radius = float(hold_radius)
        self.touch_radius = float(touch_radius)
        self.closed_below = float(closed_below)

        spec, req = compiled.spec, compiled.requirements
        self._arms = sorted({EE_ENTITIES[name] for name in spec.ee_entities()})
        self._pairs = self._plan_contacts()
        touched = {body for pair, source in self._pairs.items() if source == "derived" for body in pair}
        self._objects = sorted(name for name in req.poses | req.held | touched if name in spec.objects)
        # A finger contact that is derived is first of all a hold, so those objects need their holds too.
        self._held_names = sorted(
            name for name in req.held | (touched if self.approximate else set()) if name in spec.objects
        )
        self._tag_frames = sorted(name for name in req.frames if spec.frames[name].tag is not None)
        self._keypoint_frames = sorted(name for name in req.frames if spec.frames[name].keypoint is not None)
        missing = [f"joint {name!r}" for name in sorted(req.joints) if name not in self.joint_map]
        missing += [f"channel {name!r}" for name in sorted(req.channels) if name not in self.channel_readers]
        missing += [f"keypoint frame {name!r}" for name in self._keypoint_frames if name not in self.keypoint_readers]
        if missing:
            raise TraceError(f"{spec.id}: the recorder needs a source for " + ", ".join(missing))

        self._builder: TraceBuilder | None = None
        self._origin = np.zeros(3)
        self._open: dict[str, float] = {}
        self._contact_cursor = -1
        self._online_score = 0.0
        self._every = 1
        self._calls = 0
        self._watched: set[frozenset[str]] | None = None

    # -- wiring -------------------------------------------------------------------------
    def label(self, name: str) -> str:
        return self.labels.get(name, name)

    def wiring(self) -> dict[str, Any]:
        """What the task has to switch on for this spec, in terms of the existing ``TaskEnv`` API.

        ``contact_labels`` / ``contact_pairs`` go to ``TaskEnv.enable_contact_monitor``;
        ``held_items`` are the items for ``TaskEnv.enable_placement_monitor``; every label in
        ``contact_report`` needs ``SceneManager.set_physics_overrides({label: {"contact_report": True}})``.
        ``derived_pairs`` can only be read from holds and tool-centre distance, without impulse:
        they are recorded with ``approximate=True`` and refused without. ``unrecorded_pairs`` have
        no source in the scene at all.
        """
        spec = self.compiled.spec
        monitored = sorted(pair for pair, source in self._pairs.items() if source == "monitor")
        pairs = sorted((self.label(a), self.label(b)) for a, b in monitored)
        contact_labels = sorted({label for pair in pairs for label in pair})
        held = sorted(self.label(name) for name in self._held_names if spec.role_of(name) not in NEVER_HELD)
        objects = {self.label(name) for pair in monitored for name in pair if name in spec.objects}
        return {
            "contact_labels": contact_labels,
            "contact_pairs": pairs,
            "held_items": held,
            "contact_report": sorted(objects | set(held)),
            "derived_pairs": sorted(pair for pair, source in self._pairs.items() if source == "derived"),
            "unrecorded_pairs": sorted(pair for pair, source in self._pairs.items() if source is None),
        }

    def _is_scene_body(self, body: str) -> bool:
        """Known to ``contact_monitor``: a scene object, or the table / a gripper once ``labels`` maps it."""
        if body in self.labels:
            return True
        return body not in GRIPPER_BODIES and body not in STATIC_BODIES and body != WILDCARD

    def _plan_contacts(self) -> dict[tuple[str, str], str | None]:
        """Every concrete contact pair the spec reads, and where it comes from.

        ``"monitor"``: both bodies are known to ``contact_monitor``. ``"derived"``: a gripper and an
        object, which can only be read from holds and tool-centre distance. ``None``: nothing in the
        scene reports it. "Contact with anything" becomes one pair per other object, per gripper in
        use and the table.
        """
        spec = self.compiled.spec
        grippers = [f"{arm}_gripper" for arm in self._arms]
        mapped = [body for body in STATIC_BODIES if body != "table" and body in self.labels]
        plan: dict[tuple[str, str], str | None] = {}
        for a, b in sorted(self.compiled.requirements.contacts):
            if WILDCARD in (a, b):
                body = b if a == WILDCARD else a
                others = [other for other in (*sorted(spec.objects), "table", *grippers, *mapped) if other != body]
            else:
                body, others = a, [b]
            for other in others:
                plan[pair_key(body, other)] = self._source(body, other)
        return plan

    def _source(self, a: str, b: str) -> str | None:
        if self._is_scene_body(a) and self._is_scene_body(b):
            return "monitor"
        gripper, other = (a, b) if a in GRIPPER_BODIES else (b, a)
        if gripper in GRIPPER_BODIES and other in self.compiled.spec.objects:
            return "derived"
        return None

    def _watches(self, a: str, b: str) -> bool:
        """Whether ``contact_monitor`` was switched on for this pair."""
        monitor = getattr(self.env, "contact_monitor", None)
        if monitor is None:
            return False
        if self._watched is None:
            pairs = getattr(monitor, "contact_pairs", None)
            if pairs is None:
                return True  # a monitor that does not list its pairs is taken at its word
            self._watched = {frozenset(pair) for pair in pairs}
        return frozenset((self.label(a), self.label(b))) in self._watched

    def _covered_pairs(self) -> list[tuple[str, str]]:
        """The contact pairs this recording vouches for; a spec that needs another one fails loudly at scoring."""
        self._watched = None
        recorded = {
            pair
            for pair, source in self._pairs.items()
            if (source == "derived" and (self.approximate or self._exact_touch(pair)))
            or (source == "monitor" and self._watches(*pair))
        }
        covered = set(recorded)
        for a, b in self.compiled.requirements.contacts:
            if WILDCARD not in (a, b):
                continue
            body = b if a == WILDCARD else a
            if self.approximate or all(pair in recorded for pair in self._pairs if body in pair):
                covered.add(pair_key(a, b))
        return sorted(covered)

    # -- episode ------------------------------------------------------------------------
    def reset(self) -> None:
        """Start a new episode: call after ``env.reset()`` and before the first action."""
        self.locate_table()
        step = float(self.env.dt)
        self._every = 1 if self.period is None else max(1, int(round(self.period / step)))
        self._builder = TraceBuilder(step * self._every, monitored=self._covered_pairs())
        self._open = {}
        self._contact_cursor = -1
        self._online_score = 0.0
        self._calls = 0
        self._record_frame()

    def locate_table(self) -> None:
        """Take the centre of the table top, or its point at ``origin``, as the origin of every position."""
        table = self.env.scene_manager.layout_manager.table_info[self.env_idx]
        position = np.asarray(table["pos"], dtype=float).reshape(-1)
        x, y = position[:2] if self.table_origin is None else self.table_origin
        self._origin = np.array([x, y, float(table["height"])])

    @property
    def seconds(self) -> float:
        """Simulated time since the episode started."""
        return self._calls * float(self.env.dt)

    def mark(self, name: str) -> None:
        """An external event happened at the latest frame (demonstration over, opponent moved)."""
        self._require_builder().mark(name)

    def capture(self) -> bool:
        """Call after every physics step. Records a frame every ``period`` seconds; True when it did."""
        self._require_builder()
        self._calls += 1
        if self._calls % self._every:
            return False
        self._record_frame()
        return True

    def skip(self) -> None:
        """Leave out what has touched since the last frame: this environment stood still while others moved."""
        step = getattr(getattr(self.env, "contact_monitor", None), "current_step", None)
        if step is not None:
            self._contact_cursor = max(self._contact_cursor, int(step))

    def pose(self, name: str) -> tuple[np.ndarray, np.ndarray]:
        """Where a spec object is now, as a trace would record it: position in the table frame and quaternion."""
        layout = self.env.scene_manager.layout_manager
        position, quaternion = layout.get_instance_pose(self.env_idx, label=self.label(name), relative=True)
        if position is None:
            raise TraceError(f"{self.compiled.id}: no scene instance labelled {self.label(name)!r} for {name!r}")
        if self.rotations and (own := self.rotations(self.env, self.env_idx, self.label(name))) is not None:
            quaternion = own
        position, quaternion = self._at_rest(name, position, quaternion)
        return self._to_table(position), self._rotate_quat(quaternion)

    def _record_frame(self) -> None:
        builder = self._require_builder()
        spec, req = self.compiled.spec, self.compiled.requirements

        poses: dict[str, tuple[np.ndarray, np.ndarray | None]] = {}
        for name in self._objects:
            poses[name] = self.pose(name)

        grip: dict[str, float] = {}
        for robot in self.env.robot_manager.robot_list:
            arm = ARM_OF_ROBOT.get(getattr(robot, "arm_name", ""))
            if arm not in self._arms:
                continue
            poses[f"{arm}_ee"] = self._hand(robot)
            grip[arm] = self._opening(arm, robot)

        for name in self._tag_frames:
            poses[name] = (self._functional_point(spec.frames[name].parent, spec.frames[name].tag), None)
        for name in self._keypoint_frames:
            poses[name] = (self._to_table(self.keypoint_readers[name](self.env, self.env_idx)), None)

        held = {name: self._holders(name, poses, grip) for name in self._held_names}
        if not self._exact_holders():
            held = self._one_object_per_hand(held, poses, grip)
        contacts = self._contacts(poses, held)
        joints = {name: self._joint(name) for name in sorted(req.joints)}
        channels = {name: float(self.channel_readers[name](self.env, self.env_idx)) for name in sorted(req.channels)}
        builder.add_frame(poses, contacts=contacts, held=held, joints=joints, channels=channels, grip=grip)

    def _robot(self, arm: str):
        robots = self.env.robot_manager.robot_list
        return next(r for r in robots if ARM_OF_ROBOT.get(getattr(r, "arm_name", "")) == arm)

    def hand(self, arm: str) -> tuple[np.ndarray, np.ndarray]:
        """Where the point between the fingertips of an arm is now, measured, and the rotation of the hand."""
        return self._hand(self._robot(arm))

    def _hand(self, robot) -> tuple[np.ndarray, np.ndarray]:
        pose = np.asarray(self.env.robot_manager.get_delta_endpose(robot, [self.env_idx])[self.env_idx], dtype=float)
        tip = pose[:3] + quat_rotate(pose[3:7], (self.tool, 0.0, 0.0))
        return self._to_table(tip), self._rotate_quat(pose[3:7])

    def opening(self, arm: str) -> float:
        """How far the fingers of an arm are open now, 1 as at the start of the episode."""
        return self._opening(arm, self._robot(arm))

    def _opening(self, arm: str, robot) -> float:
        measured = self.env.robot_manager.get_end_effector_real_val(robot, [self.env_idx])[self.env_idx]
        opening = float(np.mean(np.abs(measured)))
        self._open.setdefault(arm, max(opening, 1e-6))
        return float(np.clip(opening / self._open[arm], 0.0, 1.0))

    def finish(self, params: Mapping[str, Any] | None = None) -> Trace:
        """The episode so far as a trace (at least two frames)."""
        merged = {**self.params, **dict(params or {})}
        return self._require_builder().build(merged)

    # -- results ------------------------------------------------------------------------
    def scorecard(self, params: Mapping[str, Any] | None = None) -> Scorecard:
        return self.compiled.evaluate(self.finish(params))

    def dense_reward(self, params: Mapping[str, Any] | None = None, **kwargs: Any) -> DenseReward:
        """Per-step rewards for the finished episode (relabel the stored transitions with them)."""
        return self.compiled.dense_reward(self.finish(params), **kwargs)

    def online_reward(self, params: Mapping[str, Any] | None = None) -> float:
        """Reward for the frame just recorded: the change of the SCOPE score of the episode so far.

        Causal by construction (it only ever sees the prefix), at the price of re-scoring the
        prefix on every call: fine for evaluation and for short episodes; for training prefer
        :meth:`dense_reward` at the end of the episode.
        """
        if len(self._require_builder()) < 2:
            return 0.0
        score = float(self.compiled.run(self.finish(params)).score[-1])
        reward, self._online_score = score - self._online_score, score
        return reward

    # -- readers ------------------------------------------------------------------------
    def _require_builder(self) -> TraceBuilder:
        if self._builder is None:
            raise TraceError("call reset() before recording")
        return self._builder

    def _to_table(self, position: Any) -> np.ndarray:
        local = np.asarray(position, dtype=float).reshape(-1)[:3] - self._origin
        cos, sin = np.cos(-self.table_yaw), np.sin(-self.table_yaw)
        return np.array([cos * local[0] - sin * local[1], sin * local[0] + cos * local[1], local[2]])

    def _at_rest(self, name: str, position: Any, quaternion: Any) -> tuple[Any, Any]:
        """The object's own reference point and heading, from the pose of the asset's origin."""
        if name not in self.rests or quaternion is None:
            return position, quaternion
        rotation, origin = (np.asarray(value, dtype=float) for value in self.rests[name])
        turned = quat_multiply(np.asarray(quaternion, dtype=float).reshape(-1)[:4], rotation * (1, -1, -1, -1))
        return np.asarray(position, dtype=float).reshape(-1)[:3] - quat_rotate(turned, origin), turned

    def _rotate_quat(self, quaternion: Any) -> np.ndarray | None:
        if quaternion is None:
            return None
        w, x, y, z = (float(v) for v in np.asarray(quaternion, dtype=float).reshape(-1)[:4])
        half = -0.5 * self.table_yaw
        cw, cz = np.cos(half), np.sin(half)  # rotation about z by -table_yaw, applied on the left
        return np.array([cw * w - cz * z, cw * x - cz * y, cw * y + cz * x, cw * z + cz * w])

    def _functional_point(self, parent: str, tag: str | None) -> np.ndarray:
        layout = self.env.scene_manager.layout_manager
        instance = layout.get_instance_name(env_idx=self.env_idx, label=self.label(parent))
        metadata = layout.get_instance_metadata(inst_name=instance, env_idx=self.env_idx)
        for point_type in ("passive", "active"):
            points = layout.get_functional_points(
                tag=tag, type=point_type, config=metadata, ret="list", obj_name=instance, env_idx=self.env_idx
            )
            if points:
                return self._to_table(np.mean(np.asarray(points, dtype=float).reshape(-1, 7)[:, :3], axis=0))
        raise TraceError(f"{self.compiled.id}: {parent!r} has no functional point {tag!r}")

    def _exact_holders(self) -> bool:
        return callable(getattr(getattr(self.env, "placement_monitor", None), "holders", None))

    def _touching_arms(self, name: str) -> list[str] | None:
        """The arms whose fingers touch the object, if the placement monitor reports that; None if it does not."""
        monitor = getattr(self.env, "placement_monitor", None)
        if not callable(getattr(monitor, "touchers", None)):
            return None
        if self.label(name) not in getattr(monitor, "item_supports", {}):
            return None
        return [ARM_OF_ROBOT.get(robot, robot) for robot in monitor.touchers(self.env_idx, self.label(name))]

    def _exact_touch(self, pair: tuple[str, str]) -> bool:
        return self._touching_arms(pair[1] if pair[0] in GRIPPER_BODIES else pair[0]) is not None

    def _one_object_per_hand(
        self, held: Mapping[str, list[str] | None], poses: Mapping[str, tuple], grip: Mapping[str, float]
    ) -> dict[str, list[str] | None]:
        """Sharpen the guess of who holds what: a hand pinches the held object nearest to it, and not with open fingers.

        Without this a hand that brings a pen to a holder the other hand is holding counts as a second
        hand on the holder. An object the monitor reports as held always keeps at least one arm.
        """

        def gap(arm: str, name: str) -> float:
            return float(np.linalg.norm(poses[f"{arm}_ee"][0] - poses[name][0]))

        claim: dict[str, str] = {}
        for arm in self._arms:
            mine = [name for name, arms in held.items() if arms and arm in arms]
            if mine:
                claim[arm] = min(mine, key=lambda name: gap(arm, name))
        settled: dict[str, list[str] | None] = {}
        for name, arms in held.items():
            if not arms:
                settled[name] = arms
                continue
            closed = [arm for arm in arms if grip.get(arm, 0.0) < self.closed_below] or list(arms)
            settled[name] = [arm for arm in closed if claim.get(arm) == name] or [
                min(closed, key=lambda arm: gap(arm, name))
            ]
        return settled

    def _holders(self, name: str, poses: Mapping[str, tuple], grip: Mapping[str, float]) -> list[str] | None:
        monitor = getattr(self.env, "placement_monitor", None)
        reach = {
            arm: float(np.linalg.norm(poses[f"{arm}_ee"][0] - poses[name][0]))
            for arm in self._arms
            if f"{arm}_ee" in poses
        }
        near = [arm for arm, distance in reach.items() if distance <= self.hold_radius]
        if monitor is not None and self.label(name) in getattr(monitor, "item_supports", {}):
            if callable(getattr(monitor, "holders", None)):  # exact, once the monitor reports the robot
                arms = [ARM_OF_ROBOT.get(robot, robot) for robot in monitor.holders(self.env_idx, self.label(name))]
                return [arm for arm in arms if arm in self._arms] or None
            if not monitor.is_held(self.env_idx, self.label(name)) or not reach:
                return None
            return near or [min(reach, key=reach.get)]
        if monitor is not None and self.compiled.spec.role_of(name) in NEVER_HELD:
            return None  # not watched because wiring() leaves it out: a closed hand nearby is no hold
        closed = [arm for arm in near if grip.get(arm, 1.0) < self.closed_below]  # fallback without a monitor
        return closed or None

    def _contacts(
        self, poses: Mapping[str, tuple], held: Mapping[str, list[str] | None]
    ) -> dict[tuple[str, str], float]:
        monitor = getattr(self.env, "contact_monitor", None)
        step = float(getattr(monitor, "dt", None) or self.env.dt)  # the monitor reports impulse / dt
        found: dict[tuple[str, str], float] = {}
        newest = self._contact_cursor
        for (a, b), source in self._pairs.items():
            if source == "monitor" and monitor is not None:
                samples = monitor.get_contact_samples(
                    self.env_idx, self.label(a), self.label(b), after_step=self._contact_cursor
                )
                impulse = 0.0
                for sample in samples:
                    newest = max(newest, int(sample["step"]))
                    forces = np.asarray(sample.get("forces", ()), dtype=float)
                    if forces.size:
                        impulse += float(np.sum(np.linalg.norm(forces.reshape(len(forces), -1), axis=1))) * step
                if samples:
                    found[(a, b)] = impulse
            elif source == "derived" and self._exact_touch((a, b)):
                gripper, other = (a, b) if a in GRIPPER_BODIES else (b, a)
                if gripper.removesuffix("_gripper") in self._touching_arms(other):
                    found[(a, b)] = 0.0
            elif source == "derived" and self.approximate:  # a hold, or the tool centre at the object
                gripper, other = (a, b) if a in GRIPPER_BODIES else (b, a)
                arm = gripper.removesuffix("_gripper")
                tool = poses.get(f"{arm}_ee")
                touching = arm in (held.get(other) or [])
                if not touching and tool is not None and other in poses:
                    touching = bool(np.linalg.norm(tool[0] - poses[other][0]) <= self.touch_radius)
                if touching:
                    found[(a, b)] = 0.0
        self._contact_cursor = newest
        return found

    def _joint(self, name: str) -> float:
        source = self.joint_map[name]
        if callable(source):
            return float(source(self.env, self.env_idx))
        label, dof, *rest = source
        mode = JOINT_MODES.get(rest[0] if rest else "ratio")
        if mode is None:
            raise TraceError(
                f"{self.compiled.id}: joint {name!r} has mode {rest[0]!r}, expected one of {sorted(map(str, JOINT_MODES))}"
            )
        layout = self.env.scene_manager.layout_manager
        instance = layout.get_instance_name(env_idx=self.env_idx, label=label)
        info = layout.get_scene_object(self.env_idx, instance).get_joint_info(dof)
        position, lower, upper = float(info["position"]), float(info["lower"]), float(info["upper"])
        if mode == "raw":
            return position
        if mode == "below_upper":
            return upper - position
        ratio = float(np.clip((position - lower) / (upper - lower), 0.0, 1.0)) if upper - lower > 1e-9 else 0.0
        return 1.0 - ratio if mode == "inverse" else ratio
