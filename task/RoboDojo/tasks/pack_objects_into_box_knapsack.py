"""Pilot: six items of different value and room for three. Scored by KATA, see docs/pilots."""

import math

from env.environment.task_env import TaskEnv
from task.RoboDojo.next_gen.pilots.pilot_task import PilotTask

ITEMS = ("shoe", "toothbrush", "car", "hammer", "power_bank", "tape")
FLOOR = (0.180, 0.176)  # inner floor of the scaled box, its centre 5 mm towards -x
WALLS = 0.035


class pack_objects_into_box_knapsack(PilotTask, TaskEnv):
    def packed(self, env_idx) -> int:
        """Items whose centre is inside the box."""
        box, yaw = self.spot(env_idx, "box")
        count = 0
        for item in ITEMS:
            (x, y, z), _ = self.spot(env_idx, item)
            dx, dy = x - box[0], y - box[1]
            along = math.cos(yaw) * dx + math.sin(yaw) * dy + 0.005
            across = -math.sin(yaw) * dx + math.cos(yaw) * dy
            count += abs(along) < FLOOR[0] / 2 and abs(across) < FLOOR[1] / 2 and -0.01 < z - box[2] < WALLS
        return count

    def run_reward(self):
        """As in pack_objects_into_box, what counts is how many items are in the box, not which."""
        self.reward_manager.check(
            [
                lambda env_idx: self.packed(env_idx) >= self.episode_params(env_idx)["n_best"],
                self.reward_manager.all_robot_back_to_origin(),
            ]
        )
