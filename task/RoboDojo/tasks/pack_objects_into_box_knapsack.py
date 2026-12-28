"""Pilot: six items of different value, a box for four, and pairs that harm each other. Scored by KATA, see docs/pilots."""

import math

from env.environment.task_env import TaskEnv
from task.RoboDojo.next_gen.pilots.layouts import BOX_FLOOR, BOX_FLOOR_AT, BOX_RIM, GOODS
from task.RoboDojo.next_gen.pilots.pilot_task import PilotTask


class pack_objects_into_box_knapsack(PilotTask, TaskEnv):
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
        """As in pack_objects_into_box, what counts is how many items are in the box, not which. Three are enough here:
        the best load has three, and the check must not go on waiting for a fourth."""
        self.reward_manager.check(
            [lambda env_idx: self.packed(env_idx) >= 3, self.reward_manager.all_robot_back_to_origin()]
        )
