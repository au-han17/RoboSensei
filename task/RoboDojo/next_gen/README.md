# RoboDojo next generation: process tasks

Draft. None of the 56 tasks described here has been run in Isaac Sim (the five in `pilots/` have), and nothing here is part of the
benchmark inventory: `scripts/robodojo.sh tasks` still lists the 54 existing tasks.

56 tasks that score how a task is done, not only whether its end state was reached:

- 42 **upgrades**, one for each base task;
- 14 **composites**, which combine elements of several base tasks into tasks that need planning.

All of them use assets that already ship with RoboDojo. No task needs a new object.

## Layout

| Path | Content |
| :-- | :-- |
| `specs/upgrade/<id>.yml` | Process specification of an upgraded base task |
| `specs/composite/<id>.yml` | Process specification of a composite task |
| `strategies/<id>.py` | Scripted executions of a task: one reference, at least two flawed ones, with the score each must get |
| `strategies/README.md` | How to write a strategy file |
| `reference/align_blocks_tri_plane.py`, `.yml` | Draft integration of one task as a `TaskEnv` with a scene config |
| `asset_inventory.json` | Snapshot of `Assets/Object/RoboDojo/**/metadata.json`; asset references are checked against it |

The evaluator lives in `env/process_eval/`. The design is documented in `docs/next_gen/`.

## A specification in one paragraph

A specification names the assets and where they start, defines **signals** over the simulator
state, **stages** with completion conditions, **decisions** with an oracle that knows the best
answer, **metrics** on five axes (staging, care, outcome, plan, economy), **rules** that must not
be violated on the way, and the **success** condition. `python -m env.process_eval describe <id>`
prints what a specification compiles to; `python -m env.process_eval vocab` lists the vocabulary.

## Checks

Run from the repository root. None of them needs Isaac Sim.

```bash
python -m env.process_eval check          # every spec compiles; asset references exist; coverage of the 42 base tasks
python -m env.process_eval dry-run        # idle audit and random episodes for every spec
python -m env.process_eval strategies     # scripted executions against their expected scores
python -m env.process_eval selfcheck      # the framework's own tests (also runs under pytest)
python -m env.process_eval demo --detail  # four ways to do align_blocks_tri_plane, with scorecards
python -m env.process_eval catalog --out docs/next_gen/03_task_catalog.md
python -m env.process_eval strategies --out docs/next_gen/04_strategy_results.md
```

## Adding a task

1. Copy a specification that uses the same oracle and edit it. Keep `new_assets` empty.
2. `python -m env.process_eval check <id>` until it compiles, then `dry-run <id>`: an episode in
   which the robot does nothing must score 0.
3. Write `strategies/<id>.py`: the reference execution must reach 99 points, and each mistake the
   task is about must cost points on the axis it belongs to.
4. Regenerate the catalog and the strategy results.

## Bringing a task into simulation

`reference/` shows the wiring for one task: the scene config, a `TaskEnv` subclass that keeps a
terminal `run_reward()` for `success_rate`, and a `TraceRecorder` that samples the episode and
returns the scorecard and the rewards. The assumptions that have to be confirmed in Isaac Sim
are listed at the top of `env/process_eval/recorder.py` and of the reference YAML. One of them
decides which tasks can be recorded today: the contact monitor does not report the gripper
fingers or the table top, and the recorder refuses a specification that reads such a contact
unless it is told to approximate (`python -m env.process_eval describe <id>` lists the contacts
a specification reads). Another is the direction of each joint: the table at the top of
`recorder.py` says how the eight specifications that read a joint expect it.
Sizes, offsets and time bounds in the specifications are first values from asset bounding boxes
and the base-task configs.
