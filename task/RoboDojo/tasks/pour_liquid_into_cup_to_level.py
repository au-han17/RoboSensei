"""Pilot: two mugs with a line, perhaps not enough water, three solids. Scored by KATA, see docs/pilots."""

import numpy as np

from env.environment.task_env import TaskEnv
from task.RoboDojo.next_gen.pilots import layouts, water
from task.RoboDojo.next_gen.pilots.moves import rotation_of
from task.RoboDojo.next_gen.pilots.pilot_task import PilotTask

MUGS = ("mug_a", "mug_b")
CLOSE = 0.0033  # what a mug may be off the line: the 3 mm of the instruction, and how exactly a level reads
MOUTH = 0.218  # of the bottle, above its underside


class pour_liquid_into_cup_to_level(PilotTask, TaskEnv):
    def __init__(self, config, app, **kwargs):
        self._water, self._strays = {}, {}
        super().__init__(config, app, **kwargs)

    def reset(self, seed=None, options=None):
        self._water, self._strays = {}, {}
        super().reset(seed=seed, options=options)

    def sim_step(self, render=True):
        self._water = {}
        return super().sim_step(render=render)

    def process_channels(self):
        def level(mug):
            return lambda env, env_idx: env.level(env_idx, mug)

        def mouth_to(mug):
            return lambda env, env_idx: env.mouth_to(env_idx, mug)

        return (
            {f"level/{mug}": level(mug) for mug in MUGS}
            | {f"mouth_to/{mug}": mouth_to(mug) for mug in MUGS}
            | {"spilled": lambda env, env_idx: env.spilled(env_idx)}
        )

    def mouth_to(self, env_idx, mug) -> float:
        """From the mouth of the bottle to the middle of a mug, horizontally."""
        position, quaternion = self.recorders[env_idx].pose("bottle")
        middle, turned = self.recorders[env_idx].pose(mug)
        mouth = position + MOUTH * rotation_of(quaternion)[:, 2]
        return float(np.hypot(*(mouth - middle - rotation_of(turned) @ (*layouts.MUG_AXIS, 0.0))[:2]))

    def particles(self, env_idx) -> np.ndarray:
        """Positions of the water in the frame of the pilots, read once per physics step."""
        if env_idx in self._water:
            return self._water[env_idx]
        fluid = next(iter(self.scene_manager._fluid_objects[env_idx].values()))
        points = np.asarray(fluid.get_particle_positions()[0], dtype=float)
        frame = np.asarray(fluid.point_instancer.ComputeLocalToWorldTransform(0), dtype=float)
        world = points @ frame[:3, :3] + frame[3, :3] - (0.0, 0.0, layouts.TABLE_TOP)
        self._water[env_idx] = world
        return world

    def within(self, env_idx, mug, points):
        """Points in the frame of the mug's cavity: its axis is z, the middle of its floor the origin."""
        position, quaternion = self.recorders[env_idx].pose(mug)
        return (points - position) @ rotation_of(quaternion) - (*layouts.MUG_AXIS, layouts.MUG_FLOOR)

    def level(self, env_idx, mug) -> float:
        """Height of the water above the inner floor of a mug, 0 while there are only drops in it."""
        turn, solids = rotation_of(self.recorders[env_idx].pose(mug)[1]), []
        for name, size in zip(layouts.SOLIDS, self.episode_params(env_idx)["solid_sizes"], strict=True):
            position, quaternion = self.recorders[env_idx].pose(name)
            facing = rotation_of(quaternion)
            centre = self.within(env_idx, mug, (position + facing[:, 2] * size[-1] / 2)[None])[0]
            if np.hypot(*centre[:2]) < layouts.MUG_RADIUS and 0 < centre[2] < 0.1:
                solids.append((centre, turn.T @ facing, size))
        local = self.within(env_idx, mug, self.particles(env_idx))
        heights = water.tops(local[water.inside(local)], solids)
        return float(np.median(heights)) if heights.size else 0.0

    def where_the_water_is(self, env_idx) -> dict[str, int]:
        """Number of particles in each vessel and elsewhere, for the record of a rollout."""
        points = self.particles(env_idx)
        found = {mug: water.inside(self.within(env_idx, mug, points)) for mug in MUGS}
        position, quaternion = self.recorders[env_idx].pose("bottle")
        local = (points - position) @ rotation_of(quaternion)
        found["bottle"] = (np.hypot(local[:, 0], local[:, 1]) < 0.045) & (local[:, 2] > -0.005) & (local[:, 2] < MOUTH)
        found["under_the_table"] = points[:, 2] < -0.01
        found["elsewhere"] = ~np.logical_or.reduce(list(found.values()))
        return {name: int(np.count_nonzero(there)) for name, there in found.items()}

    def spilled(self, env_idx) -> float:
        """Share of the water that lies on or under the table, less what lay there at the start."""
        points = self.particles(env_idx)
        low = points[:, 2] < 0.015
        for mug in MUGS:
            low &= ~water.inside(self.within(env_idx, mug, points))
        position, _ = self.recorders[env_idx].pose("bottle")
        low &= np.hypot(points[:, 0] - position[0], points[:, 1] - position[1]) > 0.045
        share = float(low.mean())
        return max(0.0, share - self._strays.setdefault(env_idx, share))

    def run_reward(self):
        """Both mugs at the line, the bottle and the mugs upright. How the level got there does not matter here."""
        rm = self.reward_manager

        def at_the_line(env_idx):
            line = self.episode_params(env_idx)["line"]
            return all(abs(self.level(env_idx, mug) - line) < CLOSE for mug in MUGS)

        upright = [rm.is_axis_up(label=label, axis=[0, 0, 1], threshold=15) for label in ("bottle", *MUGS)]
        rm.check([rm.all_robot_back_to_origin(), *upright, at_the_line])
