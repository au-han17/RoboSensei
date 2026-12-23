# Next-generation RoboDojo tasks and evaluation

A design and an executable draft. It upgrades each of the 42 base tasks so that its *process*
can be measured, adds 14 composite tasks that need reasoning and planning, and defines the
evaluation framework, SCOPE, that scores them and turns the score into a per-step reward.

Nothing here was run in Isaac Sim and nothing changes the existing benchmark: all files are new,
and the inventory of 54 runnable tasks is untouched.

## Pilot tasks

Five of the upgrades were tightened into pilot tasks for the first presentation: each hides a
tempting plan that is cheaper and wrong, and is scored with one measurement per axis, next to
what the original final-state check would have awarded. The brief, the slides and the renders
are in [pilots/](pilots/README.md).

## What was asked, and where it is

| Request | Deliverable |
| :-- | :-- |
| Review the original tasks | [01_review.md](01_review.md): how the 42 tasks are scored today, eleven findings, a task-by-task table |
| Upgrade each task so that its process can be measured | 42 specifications in `task/RoboDojo/next_gen/specs/upgrade/`, described in [03_task_catalog.md](03_task_catalog.md) |
| Combine elements of the tasks into tasks that need reasoning and planning | 14 specifications in `task/RoboDojo/next_gen/specs/composite/`, same catalog |
| Formulate the evaluation framework, with a stronger signal for RL | [02_scope_framework.md](02_scope_framework.md) and the package `env/process_eval/` |
| Reuse existing assets | Every asset reference is checked against a snapshot of `Assets/`; the count of new assets is 0 |
| Do nothing in Isaac Sim; make it compilable | Specifications compile to an evaluator that runs on recorded or scripted episodes without a simulator |

## Reading order

1. [01_review.md](01_review.md), sections 2 and 3: what the present scores cannot see.
2. [02_scope_framework.md](02_scope_framework.md), sections 1, 3 and 7: the claim, the five axes
   and the three-blocks example worked through.
3. [03_task_catalog.md](03_task_catalog.md): the overview tables, then any task of interest.
4. [04_strategy_results.md](04_strategy_results.md): for every task, the score of a correct
   execution and of typical mistakes.

## The idea in five lines

- A task specifies its goal *and* its process: stages, decisions, constraints, effort bounds.
- Each decision has an oracle that computes the best answer exactly, so quality is regret, not
  opinion. Hard for the agent to find, easy for the benchmark to verify.
- Every task is scored on the same five axes: **S**taging, **C**are, **O**utcome, **P**lan,
  **E**conomy. The total is 0 to 100; doing nothing scores 0.
- The score is defined at every step, and its increments are the reward. Their sum is the
  evaluation score.
- Two executions that end in the same state get different scores when they got there
  differently.

## Try it

From the repository root, with Python 3.11 or newer, NumPy and PyYAML (run here on 3.11 and
3.12). Isaac Sim is not needed:

```bash
python -m env.process_eval demo --detail
```

```bash
python -m env.process_eval strategies
```

```bash
python -m env.process_eval selfcheck
```

## What is verified, and what is not

Verified, by the commands above (36 built-in checks, 320 scripted episodes):

- All 56 specifications compile; every asset they name exists; every base task has an upgrade.
- An episode in which the robot does nothing scores 0 on every task.
- Every task has a scripted reference execution that succeeds with at least 99 points, and at
  least two scripted mistakes that lose points on the intended axis. 156 of the flawed
  executions still reach the goal; they score between 68 and 99, where a check of the final
  state would pass them all alike.
- Three tasks also have a second, different execution that is just as good, and it gets full
  marks too.
- Rewards sum to the score, and the reward of a step does not depend on later steps.
- No scripted episode sits on a threshold: moving every body by a nanometre changes no score.
- Reference executions keep their score when only every other frame is recorded.
- The recorder that would feed the evaluator from a running environment reproduces all 320
  scripted episodes when driven through a stand-in for the environment whose contact monitor
  reports the table top and the gripper fingers. With the monitor as it is today, 35
  specifications can be recorded and the recorder refuses the other 21, naming the contact it
  cannot read.

Not verified:

- Anything in simulation. Region sizes, offsets, impulse limits and time bounds are first values,
  and so are the frame, quaternion and joint conventions the recorder assumes.
- That the hardware can perform each task within its step limit.
- That the reward is dense enough to train on. Its density is measured on the scripted episodes
  (a median of 12 paid steps per episode, the largest single payment 35 points in the median);
  no policy was trained.
- The scripted partner arm of six tasks (demonstrations, an opponent, a shuffle) and the fluid
  and cloth channels: the specifications say what they need, the task code does not exist.

## Decisions left open

- The axis weights (0.40 outcome, 0.20 plan, 0.15 staging, 0.15 economy, 0.10 care).
- Whether sSCOPE (score counted only on success) or SCOPE is the headline number.
- Which tasks to bring into simulation first. `align_blocks_tri_plane` has a draft integration in
  `task/RoboDojo/next_gen/reference/`. The 35 tasks that read only contacts between objects need
  no change to the contact monitor.
- Whether to extend the contact monitor (table top and gripper fingers as contact bodies, and
  which arm holds an object). Section 9 of the framework document says what each addition buys.
