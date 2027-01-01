"""What the task classes of the pilots share: the spec, the asset frames and a few pose helpers."""

import math
from pathlib import Path

from env.environment.process_task import ProcessTask
from kata.geometry import best_shift
from kata.spec import load_yaml
from task.RoboDojo.next_gen.pilots.layouts import PROCESS, rests

SPECS = Path(__file__).parent / "specs"


class PilotTask(ProcessTask):
    process_origin = (0.0, 0.0)  # pilots are laid out like the saved RoboDojo scenes, see layouts.py

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if hasattr(cls, "process_spec"):  # the evaluation client subclasses the pilot under another name
            return
        cls.process_spec = SPECS / f"{cls.__name__}.yml"
        params = load_yaml(cls.process_spec).get("params") or {}
        cls.process_params = {name: value["example"] for name, value in params.items()}

    def episode_params(self, env_idx):
        return self.scene_manager.layout_manager.saved_layouts[env_idx].get(PROCESS) or {}

    def object_rests(self, env_idx):
        return rests(self.scene_manager.layout_manager.saved_layouts[env_idx])

    def remarks_now(self, env_idx) -> list[str]:
        """Facts that every answer of the agents' tools tells besides where the hands are."""
        return []

    def gen_instruction(self, env_idx):
        return [self.compiled.spec.instruction]

    def gen_detailed_instruction(self, env_idx):
        return self.gen_instruction(env_idx)[0]

    def reads_stage(self):
        return False  # KATA and the checks below ask PhysX for poses

    # Final-state checks read the same reference points as KATA: footprint centre at the underside.

    def spot(self, env_idx, name):
        """Position in the frame of the pilots and heading in radians."""
        recorder = self.recorders[env_idx]
        if not recorder.rests:
            self.locate(env_idx)
        position, quaternion = recorder.pose(name)
        w, x, y, z = quaternion
        return position, math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))

    def fits(self, env_idx, block, pad, distance=0.007, degrees=7.0):
        """``block`` lies on ``pad`` as well as it can, within what push_T allows."""
        (p, a), (q, b) = self.spot(env_idx, block), self.spot(env_idx, pad)
        shapes = self.episode_params(env_idx)["shapes"]
        shift, _ = best_shift(shapes[block], shapes[pad])
        turn = abs((a - b + math.pi) % (2 * math.pi) - math.pi)
        there = q[0] + shift * math.cos(b), q[1] + shift * math.sin(b)
        return math.dist(p[:2], there) < distance and turn < math.radians(degrees)
