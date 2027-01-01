"""Episode trace: the privileged, simulator-verified record a process spec is scored on.

A trace is everything the evaluator may look at.  It is deliberately plain data (numpy
arrays keyed by label) so that scoring is deterministic, replayable offline, and
independent of Isaac Sim.

Frame convention: positions are expressed in the *table frame* -- origin at the centre of
the table top, x to the robot's right, y away from the robot, z up (z = 0 on the table
top).  Quaternions are ``(w, x, y, z)``.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
import json
from pathlib import Path
from typing import Any

import numpy as np

from kata.errors import TraceError

# One bit per arm, so an object held by both hands (a handover) reads 3.
ARM_CODES = {"left": 1, "right": 2, "support": 4}
EE_ENTITIES = {"left_ee": "left", "right_ee": "right", "support_ee": "support"}
GRIPPER_BODIES = ("left_gripper", "right_gripper", "support_gripper")
STATIC_BODIES = ("table", "ground")
WILDCARD = "any"
IDENTITY_QUAT = (1.0, 0.0, 0.0, 0.0)


def pair_key(a: str, b: str) -> tuple[str, str]:
    """Order-independent key of a contact pair."""
    return (a, b) if a <= b else (b, a)


@dataclass
class Trace:
    """One episode of privileged state, sampled every control step."""

    dt: float
    pos: dict[str, np.ndarray] = field(default_factory=dict)
    quat: dict[str, np.ndarray] = field(default_factory=dict)
    contacts: dict[tuple[str, str], np.ndarray] = field(default_factory=dict)
    impulses: dict[tuple[str, str], np.ndarray] = field(default_factory=dict)
    held: dict[str, np.ndarray] = field(default_factory=dict)
    joints: dict[str, np.ndarray] = field(default_factory=dict)
    channels: dict[str, np.ndarray] = field(default_factory=dict)
    grip: dict[str, np.ndarray] = field(default_factory=dict)
    marks: dict[str, list[int]] = field(default_factory=dict)
    params: dict[str, Any] = field(default_factory=dict)
    monitored: set[tuple[str, str]] | None = None

    @property
    def steps(self) -> int:
        for table in (self.pos, self.joints, self.channels, self.grip, self.held, self.contacts):
            for value in table.values():
                return int(len(value))
        return 0

    def validate(self) -> None:
        """Check that every series has the same length and poses are well formed."""
        steps = self.steps
        if steps < 2:
            raise TraceError("a trace needs at least two steps")
        if not self.dt > 0:
            raise TraceError("trace dt must be positive")
        for name, table in (
            ("pos", self.pos),
            ("quat", self.quat),
            ("contacts", self.contacts),
            ("impulses", self.impulses),
            ("held", self.held),
            ("joints", self.joints),
            ("channels", self.channels),
            ("grip", self.grip),
        ):
            for key, value in table.items():
                if len(value) != steps:
                    raise TraceError(f"{name}[{key!r}] has {len(value)} steps, expected {steps}")
        for label, value in self.pos.items():
            if np.asarray(value).shape != (steps, 3) or not np.all(np.isfinite(value)):
                raise TraceError(f"pos[{label!r}] must be a finite [T, 3] array")
        for label, value in self.quat.items():
            if np.asarray(value).shape != (steps, 4) or not np.all(np.isfinite(value)):
                raise TraceError(f"quat[{label!r}] must be a finite [T, 4] array")
        for name, indices in self.marks.items():
            if any(index < 0 or index >= steps for index in indices):
                raise TraceError(f"mark {name!r} lies outside the trace")

    def _tables(self) -> dict[str, dict]:
        return {
            "pos": self.pos,
            "quat": self.quat,
            "contacts": self.contacts,
            "impulses": self.impulses,
            "held": self.held,
            "joints": self.joints,
            "channels": self.channels,
            "grip": self.grip,
        }

    def head(self, steps: int) -> Trace:
        """The first ``steps`` steps as an episode of their own (an episode cut short)."""
        if not 2 <= steps <= self.steps:
            raise TraceError(f"cannot keep {steps} of {self.steps} steps")
        tables = {
            name: {key: np.array(np.asarray(value)[:steps]) for key, value in table.items()}
            for name, table in self._tables().items()
        }
        return Trace(
            dt=self.dt,
            **tables,
            marks={name: [index for index in indices if index < steps] for name, indices in self.marks.items()},
            params=dict(self.params),
            monitored=None if self.monitored is None else set(self.monitored),
        )

    def held_still(self, extra: int) -> Trace:
        """The episode followed by ``extra`` steps in which nothing moves and no impulse is exchanged."""
        if extra < 1:
            raise TraceError("held_still needs at least one extra step")

        def pad(name: str, value: np.ndarray) -> np.ndarray:
            value = np.asarray(value)
            tail = np.repeat(value[-1:], extra, axis=0)
            return np.concatenate([value, np.zeros_like(tail) if name == "impulses" else tail])

        tables = {
            name: {key: pad(name, value) for key, value in table.items()} for name, table in self._tables().items()
        }
        return Trace(
            dt=self.dt,
            **tables,
            marks={name: list(indices) for name, indices in self.marks.items()},
            params=dict(self.params),
            monitored=None if self.monitored is None else set(self.monitored),
        )

    def save(self, path: str | Path) -> None:
        """Write the trace to a ``.npz`` file for offline scoring or reward relabelling."""
        arrays: dict[str, np.ndarray] = {}
        for prefix, table in (
            ("pos", self.pos),
            ("quat", self.quat),
            ("held", self.held),
            ("joint", self.joints),
            ("channel", self.channels),
            ("grip", self.grip),
        ):
            for key, value in table.items():
                arrays[f"{prefix}::{key}"] = np.asarray(value)
        for prefix, table in (("contact", self.contacts), ("impulse", self.impulses)):
            for (a, b), value in table.items():
                arrays[f"{prefix}::{a}::{b}"] = np.asarray(value)
        header = {
            "dt": self.dt,
            "marks": self.marks,
            "params": self.params,
            "monitored": None if self.monitored is None else sorted(self.monitored),
        }
        arrays["__header__"] = np.array(json.dumps(header))
        np.savez_compressed(Path(path), **arrays)

    @classmethod
    def load(cls, path: str | Path) -> Trace:
        """Read a trace written by :meth:`save`."""
        with np.load(Path(path), allow_pickle=False) as data:
            header = json.loads(str(data["__header__"]))
            monitored = header.get("monitored")
            trace = cls(
                dt=float(header["dt"]),
                marks={key: [int(i) for i in value] for key, value in header.get("marks", {}).items()},
                params=header.get("params", {}),
                monitored=None if monitored is None else {(a, b) for a, b in monitored},
            )
            tables = {
                "pos": trace.pos,
                "quat": trace.quat,
                "held": trace.held,
                "joint": trace.joints,
                "channel": trace.channels,
                "grip": trace.grip,
            }
            for name in data.files:
                if name == "__header__":
                    continue
                parts = name.split("::")
                if parts[0] in tables:
                    tables[parts[0]][parts[1]] = data[name]
                elif parts[0] == "contact":
                    trace.contacts[(parts[1], parts[2])] = data[name]
                elif parts[0] == "impulse":
                    trace.impulses[(parts[1], parts[2])] = data[name]
        for codes in trace.held.values():
            forget_the_scene_before(codes)
        return trace


def forget_the_scene_before(codes: np.ndarray) -> None:
    """Right after a reset the contact sensors still show the end of the scene before, so a hand can seem to hold something at
    the very first step. That is no grasp: what the second step does not show as well is taken out."""
    if len(codes) > 1:
        codes[0] &= codes[1]


class TraceBuilder:
    """Accumulate frames during an episode and freeze them into a :class:`Trace`.

    Poses are forward-filled when a label is missing from a frame; contacts, impulses and
    holds default to "nothing happened" for frames that do not mention them.
    """

    def __init__(self, dt: float, monitored: Iterable[tuple[str, str]] | None = None):
        self.dt = float(dt)
        self.monitored = None if monitored is None else {pair_key(a, b) for a, b in monitored}
        self._frames: list[dict[str, Any]] = []
        self._marks: dict[str, list[int]] = {}

    def __len__(self) -> int:
        return len(self._frames)

    def add_frame(
        self,
        poses: Mapping[str, Any],
        *,
        contacts: Mapping[tuple[str, str], float] | Iterable[tuple[str, str]] | None = None,
        held: Mapping[str, str | Sequence[str] | None] | None = None,
        joints: Mapping[str, float] | None = None,
        channels: Mapping[str, float] | None = None,
        grip: Mapping[str, float] | None = None,
    ) -> None:
        """Append one control step.

        ``poses`` maps a label to ``(position, quaternion)``. The quaternion may be ``None``: a label
        that never gets one has no orientation of its own, and a frame then turns with its parent.
        ``contacts`` is either an iterable of pairs or a mapping pair -> impulse (N*s).
        ``held`` maps an object label to the arm holding it (``"left"``/``"right"``/``"support"``), to a
        list of arms during a handover, or to ``None``.
        """
        frame_contacts: dict[tuple[str, str], float] = {}
        if contacts is not None:
            if isinstance(contacts, Mapping):
                for (a, b), impulse in contacts.items():
                    frame_contacts[pair_key(a, b)] = float(impulse)
            else:
                for a, b in contacts:
                    frame_contacts[pair_key(a, b)] = float("nan")
        frame_poses = {}
        for label, pose in poses.items():
            position, quaternion = pose
            frame_poses[label] = (
                np.asarray(position, dtype=float).reshape(3),
                None if quaternion is None else np.asarray(quaternion, dtype=float).reshape(4),
            )
        self._frames.append(
            {
                "poses": frame_poses,
                "contacts": frame_contacts,
                "held": dict(held or {}),
                "joints": dict(joints or {}),
                "channels": dict(channels or {}),
                "grip": dict(grip or {}),
            }
        )

    def mark(self, name: str) -> None:
        """Record an external event (e.g. "opponent finished its move") at the latest frame."""
        if not self._frames:
            raise TraceError("cannot mark before the first frame")
        self._marks.setdefault(name, []).append(len(self._frames) - 1)

    def build(self, params: Mapping[str, Any] | None = None) -> Trace:
        steps = len(self._frames)
        if steps < 2:
            raise TraceError("a trace needs at least two frames")
        trace = Trace(dt=self.dt, params=dict(params or {}), monitored=self.monitored)
        trace.marks = {name: list(indices) for name, indices in self._marks.items()}

        labels = sorted({label for frame in self._frames for label in frame["poses"]})
        for label in labels:
            pos = np.full((steps, 3), np.nan)
            quat = np.full((steps, 4), np.nan)
            oriented = False
            for index, frame in enumerate(self._frames):
                if label in frame["poses"]:
                    pos[index], quaternion = frame["poses"][label]
                    if quaternion is not None:
                        quat[index], oriented = quaternion, True
            trace.pos[label] = _fill(pos)
            if oriented:
                trace.quat[label] = _fill(quat)

        pairs = sorted({pair for frame in self._frames for pair in frame["contacts"]})
        for pair in pairs:
            touching = np.zeros(steps, dtype=bool)
            impulse = np.zeros(steps)
            for index, frame in enumerate(self._frames):
                if pair in frame["contacts"]:
                    touching[index] = True
                    value = frame["contacts"][pair]
                    impulse[index] = 0.0 if np.isnan(value) else value
            trace.contacts[pair] = touching
            trace.impulses[pair] = impulse

        for label in sorted({label for frame in self._frames for label in frame["held"]}):
            codes = np.zeros(steps, dtype=np.int8)
            for index, frame in enumerate(self._frames):
                arms = frame["held"].get(label)
                if arms is not None:
                    for arm in (arms,) if isinstance(arms, str) else arms:
                        codes[index] |= ARM_CODES[arm]
            forget_the_scene_before(codes)
            trace.held[label] = codes

        for key, table in (("joints", trace.joints), ("channels", trace.channels), ("grip", trace.grip)):
            for name in sorted({name for frame in self._frames for name in frame[key]}):
                series = np.full(steps, np.nan)
                for index, frame in enumerate(self._frames):
                    if name in frame[key]:
                        series[index] = float(frame[key][name])
                table[name] = _fill(series)
        trace.validate()
        return trace


def _fill(values: np.ndarray) -> np.ndarray:
    """Forward-fill NaN rows, then back-fill a leading gap."""
    values = np.array(values, dtype=float, copy=True)
    flat = values.reshape(len(values), -1)
    known = ~np.isnan(flat).any(axis=1)
    if not known.any():
        raise TraceError("a recorded series has no valid sample")
    index = np.where(known, np.arange(len(flat)), 0)
    np.maximum.accumulate(index, out=index)
    index[: int(np.argmax(known))] = int(np.argmax(known))
    return flat[index].reshape(values.shape)
