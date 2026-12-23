"""Pilot: three T blocks and two pads, one of them covered by the wrong block. Scored by KATA, see docs/pilots."""

from env.environment.task_env import TaskEnv
from task.RoboDojo.next_gen.pilots.pilot_task import PilotTask


class push_T_two_targets(PilotTask, TaskEnv):
    def run_reward(self):
        """The check of push_T on both pads. It does not ask which of the two smaller blocks lies on the small pad."""
        rm = self.reward_manager
        rm.check(
            [
                lambda env_idx: self.fits(env_idx, "t_big", "outline_big"),
                lambda env_idx: any(self.fits(env_idx, t, "outline_small") for t in ("t_small", "t_medium")),
                rm.all_robot_back_to_origin(),
            ]
        )
        for block in ("t_big", "t_medium", "t_small"):
            rm.query([rm.is_lift(label=block, z_threshold=0.01)], 0)
