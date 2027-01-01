"""Pilot: what goes into a box, in which order, so that it is worth most on arrival. Scored by KATA, see docs/pilots."""

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
import math

from env.environment.task_env import TaskEnv
from kata.scorecard import Scorecard
from task.RoboDojo.next_gen.pilots.layouts.pack_objects_into_box_knapsack import (
    BOX_FLOOR,
    BOX_FLOOR_AT,
    BOX_RIM,
    GOODS,
    in_words,
)
from task.RoboDojo.next_gen.pilots.pilot_task import PilotTask


@dataclass
class Card(Scorecard):
    """The scorecard, and in words what lies in the box and what was lost of its worth, why and when."""

    in_words: Callable[[], list[str]] = list

    def to_dict(self) -> dict:
        return super().to_dict() | {"in_words": self.in_words()}

    def format(self, *, detail: bool = True) -> str:
        return "\n".join([super().format(detail=detail), *(f"  {line}" for line in self.in_words())])


class pack_objects_into_box_knapsack(PilotTask, TaskEnv):
    time_limit = 300  # "within 5 minutes"

    def __init__(self, config, app, **kwargs):
        super().__init__(config, app, **kwargs)
        # The things get pushed together in the box. In 2 of 52 recordings the simulator then found toothbrush and power
        # bank overlapping and shot both upwards from one step to the next, the toothbrush at almost 1 m/s and up to 15 cm
        # high. With this limit they come apart at 0.3 m/s at most, which lifts nothing by more than 5 mm.
        overrides = self.scene_manager.physics_overrides
        self.scene_manager.set_physics_overrides(
            overrides | {n: overrides.get(n, {}) | {"max_depenetration_velocity": 0.3} for n in ("box", *GOODS)}
        )

    def packed(self, env_idx) -> int:
        """Items whose centre is inside the box."""
        box, yaw = self.spot(env_idx, "box")
        count = 0
        for item in GOODS:
            (x, y, z), _ = self.spot(env_idx, item)
            dx, dy = x - box[0], y - box[1]
            along = math.cos(yaw) * dx + math.sin(yaw) * dy - BOX_FLOOR_AT[0]
            across = -math.sin(yaw) * dx + math.cos(yaw) * dy - BOX_FLOOR_AT[1]
            count += abs(along) < BOX_FLOOR[0] / 2 and abs(across) < BOX_FLOOR[1] / 2 and -0.01 < z - box[2] < BOX_RIM
        return count

    def run_reward(self):
        """As in pack_objects_into_box, what counts is that four items are in the box, not which, nor how they lie."""
        self.reward_manager.check(
            [lambda env_idx: self.packed(env_idx) >= 4, self.reward_manager.all_robot_back_to_origin()]
        )

    def scorecard(self, env_idx):
        card = super().scorecard(env_idx)
        last = self.recorders[env_idx].finish()
        return Card(**vars(card), in_words=partial(in_words, self.compiled, last))
