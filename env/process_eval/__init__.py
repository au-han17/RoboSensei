"""Process evaluation for RoboDojo tasks: SCOPE scorecards and dense rewards from process specs.

A process spec (``task/RoboDojo/next_gen/specs/**/<id>.yml``) says what to measure about *how*
a task is carried out. It compiles into an evaluator that turns a recorded episode (a
:class:`Trace`) into a :class:`Scorecard` with five axes -- Staging, Care, Outcome, Plan,
Economy -- and into a per-step reward.

    from env.process_eval import compile_spec

    compiled = compile_spec("task/RoboDojo/next_gen/specs/upgrade/align_blocks_tri_plane.yml")
    card = compiled.evaluate(trace)
    reward = compiled.dense_reward(trace).reward

The package is pure Python and numpy. Importing it never starts Isaac Sim; only
``env.process_eval.recorder`` touches a running environment, and only when it is handed one.
Command line: ``python -m env.process_eval --help``.
"""

from env.process_eval.compiler import CompiledSpec, compile_spec
from env.process_eval.errors import SpecError, TraceError
from env.process_eval.scorecard import DenseReward, Evaluation, Scorecard, dense_reward
from env.process_eval.spec import ProcessSpec, load_spec
from env.process_eval.trace import Trace, TraceBuilder

__all__ = [
    "CompiledSpec",
    "DenseReward",
    "Evaluation",
    "ProcessSpec",
    "Scorecard",
    "SpecError",
    "Trace",
    "TraceBuilder",
    "TraceError",
    "compile_spec",
    "dense_reward",
    "load_spec",
]
