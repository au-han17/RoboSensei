"""Pilot: three T blocks and two red shapes that none of them fits exactly. Scored by KATA, see docs/pilots."""

from env.environment.task_env import TaskEnv
from task.RoboDojo.next_gen.pilots.layouts import TEES
from task.RoboDojo.next_gen.pilots.pilot_task import PilotTask


class push_T_two_targets(PilotTask, TaskEnv):
    def run_reward(self):
        """The check of push_T on both red shapes. It does not ask which block lies on which."""
        rm = self.reward_manager
        rm.check(
            [
                lambda env_idx: any(self.fits(env_idx, block, "outline_big") for block in TEES),
                lambda env_idx: any(self.fits(env_idx, block, "outline_small") for block in TEES),
                rm.all_robot_back_to_origin(),
            ]
        )
        for block in TEES:
            rm.query([rm.is_lift(label=block, z_threshold=0.01)], 0)
