"""SCOPE scorecard: the per-episode result of scoring a trace against a compiled spec."""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Any

import numpy as np

from kata.spec import AXES


def in_points(total: float) -> str:
    """Points for people: whole ones, but never more than was reached where it matters. 99.85 is not 100, and 59.6 is not 60,
    the least that a run with a pass can have; both get one decimal."""
    whole = round(total)
    if whole in (60, 100) and total < whole - 0.005:
        return f"{math.floor(10 * total) / 10:.1f}"
    return f"{whole}"


AXIS_LETTER = {"staging": "S", "care": "C", "outcome": "O", "plan": "P", "economy": "E"}
SCOPE_ORDER = ("staging", "care", "outcome", "plan", "economy")


@dataclass
class MetricScore:
    id: str
    axis: str
    use: str
    weight: float
    value: float
    doc: str = ""


@dataclass
class RuleScore:
    id: str
    compliance: float  # 1 = never violated, 0 = violated for the whole budget
    violated_s: float
    broken: bool  # violated for longer than the grace period: the episode cannot succeed


@dataclass
class StageScore:
    id: str
    started_at: int | None
    done_at: int | None


@dataclass
class Scorecard:
    """Five axis scores in [0, 1], their weighted total in [0, 100], and the success bit."""

    task: str
    success: bool
    total: float  # SCOPE: process score in [0, 100], defined for every episode (dense)
    axes: dict[str, float]
    weights: dict[str, float]
    metrics: list[MetricScore] = field(default_factory=list)
    decisions: list[dict[str, Any]] = field(default_factory=list)
    rules: list[RuleScore] = field(default_factory=list)
    stages: list[StageScore] = field(default_factory=list)
    steps: int = 0
    seconds: float = 0.0
    critical: tuple[str, ...] = ()  # the axes that decide the verdict; () = the spec has a separate success condition
    earlier: list[Scorecard] = field(default_factory=list)  # attempts before the robot reset the scene

    def points(self, axis: str) -> float:
        """What an axis adds to the total: one that is not critical adds nothing to a failed run."""
        counts = not self.critical or axis in self.critical or self.success
        return 100.0 * self.weights[axis] * self.axes[axis] if counts else 0.0

    @property
    def success_weighted(self) -> float:
        """sSCOPE: the score counted only when the task succeeded (the ranking number, cf. SPL)."""
        return self.total if self.success else 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "task": self.task,
            "success": self.success,
            "total": round(self.total, 3),
            "success_weighted": round(self.success_weighted, 3),
            "axes": {axis: round(self.axes[axis], 4) for axis in AXES},
            "weights": {axis: round(self.weights[axis], 4) for axis in AXES},
            **({"critical": list(self.critical)} if self.critical else {}),
            "metrics": [
                {
                    "id": m.id,
                    "axis": m.axis,
                    "use": m.use,
                    "weight": round(m.weight, 4),
                    "value": round(m.value, 4),
                }
                for m in self.metrics
            ],
            "decisions": self.decisions,
            "rules": [
                {
                    "id": r.id,
                    "compliance": round(r.compliance, 4),
                    "violated_s": round(r.violated_s, 3),
                    "broken": r.broken,
                }
                for r in self.rules
            ],
            "stages": [{"id": s.id, "started_at": s.started_at, "done_at": s.done_at} for s in self.stages],
            "steps": self.steps,
            "seconds": round(self.seconds, 3),
            **({"earlier_attempts": [card.to_dict() for card in self.earlier]} if self.earlier else {}),
        }

    def format(self, *, detail: bool = True) -> str:
        profile = "  ".join(f"{AXIS_LETTER[axis]}={self.axes[axis]:.2f}" for axis in SCOPE_ORDER)
        lines = [
            f"{self.task}: SCOPE {self.total:5.1f}/100   success={'yes' if self.success else 'no'}   [{profile}]",
        ]
        lines += [f"  attempt {i}: {card.total:5.1f}/100, then a reset" for i, card in enumerate(self.earlier, start=1)]
        if detail:
            for axis in SCOPE_ORDER:
                note = ""
                if self.critical:
                    note = ", critical" if axis in self.critical else "" if self.success else ", not counted: no pass"
                lines.append(f"  {axis:<8} {self.axes[axis]:.3f}  (weight {self.weights[axis]:.2f}{note})")
                for m in self.metrics:
                    if m.axis == axis:
                        lines.append(f"      {m.id:<34} {m.value:.3f}  w={m.weight:.2f}  [{m.use}]")
            for rule in self.rules:
                state = "broken" if rule.broken else "kept"
                lines.append(
                    f"  rule {rule.id}: {state}, violated {rule.violated_s:.2f} s, outcome factor {rule.compliance:.2f}"
                )
            for decision in self.decisions:
                lines.append(
                    f"  decision {decision['id']}: chose {decision['choice']!r}, optimal {decision['optimal_choice']!r}, "
                    f"regret {decision['regret']:.2f}, progress {decision['progress']:.2f}"
                )
            done = [s.id for s in self.stages if s.done_at is not None]
            lines.append(f"  stages done: {len(done)}/{len(self.stages)} {done}")
        return "\n".join(lines)


@dataclass
class Evaluation:
    """A scorecard plus the running series it was derived from (for dense rewards and plots)."""

    scorecard: Scorecard
    score: np.ndarray  # running total score in [0, 1], one value per step
    axis_series: dict[str, np.ndarray]
    metric_series: dict[str, np.ndarray]
    potential: np.ndarray
    done_fraction: np.ndarray
    dt: float


@dataclass
class DenseReward:
    """Per-step reward derived from an evaluation.

    ``reward[t]`` is paid on arriving at step ``t`` (``reward[0]`` is 0).  It is the sum of

    * ``score_increment`` -- the change of the running SCOPE score; these telescope, so their
      sum is exactly ``final score - initial score``;
    * ``shaping`` -- potential-based shaping over the stage graph, ``gamma * phi[t] - phi[t-1]``,
      which leaves the optimal policy of the score objective unchanged.
    """

    reward: np.ndarray
    score_increment: np.ndarray
    shaping: np.ndarray
    potential: np.ndarray
    score: np.ndarray


def dense_reward(
    evaluation: Evaluation, *, gamma: float = 1.0, scale: float = 1.0, terminal: str = "zero"
) -> DenseReward:
    """Turn an evaluation into a reward stream.

    ``terminal="zero"`` sets the potential of the final state to 0, the condition under which
    potential-based shaping is policy-invariant in episodic tasks.  Use ``terminal="keep"``
    for time-limit truncations that are bootstrapped rather than treated as terminal.
    """
    if terminal not in ("zero", "keep"):
        raise ValueError("terminal must be 'zero' or 'keep'")
    score = np.asarray(evaluation.score, dtype=float)
    increment = np.diff(score, prepend=score[0])
    potential = np.array(evaluation.potential, dtype=float, copy=True)
    if terminal == "zero":
        potential[-1] = 0.0
    shaping = np.zeros_like(potential)
    shaping[1:] = gamma * potential[1:] - potential[:-1]
    return DenseReward(
        reward=increment + scale * shaping,
        score_increment=increment,
        shaping=scale * shaping,
        potential=potential,
        score=score,
    )
