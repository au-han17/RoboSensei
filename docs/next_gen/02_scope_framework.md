# SCOPE: scoring the process of a manipulation task

The evaluation framework of the next-generation RoboDojo tasks. It is implemented in
`env/process_eval/` (Python with NumPy and PyYAML, no simulator needed) and every task in
`task/RoboDojo/next_gen/specs/` is written in it.

Status: design and executable draft. All numbers in this document come from running the
framework on scripted, kinematic episodes. Nothing has been run in Isaac Sim.

## 1. The claim

A benchmark task is most informative when the right behaviour is **hard to find and easy to
verify**. A benchmark that scores a goal check gets the second half right and leaves the first
half nearly empty: it verifies a goal state with a handful of predicates, and the only thing that
is hard is motor execution. The review in [01_review.md](01_review.md) shows this for all 42 base
tasks.

A goal predicate answers *whether*. Three questions it cannot answer:

1. **How well?** A row of blocks 0.1 mm off a line and one 7.9 mm off are the same "true".
2. **Compared with what?** Whether the robot gathered the blocks on the surface that needed the
   least carrying, or on the worst one, is not a property of the final state.
3. **By what route?** Whether the row was prepared so that one stroke finishes it, whether a
   forbidden shortcut was taken on the way, whether both arms worked or one idled.

SCOPE makes those three questions part of the task definition. A task is a *process
specification*: the goal, the intermediate configurations a competent agent passes through, the
decisions it has to take and an oracle that knows the best answer to each, the constraints that
hold on the way, and the lower bounds on effort. The simulator knows every quantity involved, so
the whole specification is checked by arithmetic on a recorded episode: no judge model, no
sampled frames.

The same arithmetic, evaluated on every prefix of the episode, is a reward signal.

### Where this sits relative to existing formalisms

| | Final state only | Graded, not boolean | Refers to an optimum | Constraints over time | Usable as reward | Same scale across tasks |
| :-- | :-: | :-: | :-: | :-: | :-: | :-: |
| Goal predicates (RoboDojo `check`, BDDL goal conditions) | yes | no | no | no | sparse | success rate |
| Milestone tables (RoboDojo `score`) | mostly | steps | no | no | a few steps | 0 to 100, task-specific steps |
| PDDL plans | no | no | plan length | preconditions | no | no |
| Temporal logic with robustness (STL) | no | yes | no | yes | yes | no |
| Reward machines | no | no | no | yes | yes | no |
| VLM process rubric (`src/vlm_rubric`) | no | coarse | no | yes, judged | no | per-criterion |
| **SCOPE** | no | yes | yes | yes, graded | yes | five fixed axes, 0 to 100 |

BDDL (BEHAVIOR, Srivastava et al. 2021; also the task files of BEHAVIOR-1K and LIBERO) defines
an activity by logical conditions on the initial and the final state, and credits the share of
goal conditions that hold. PDDL (McDermott et al. 1998) describes actions by symbolic
preconditions and effects; a plan is valid or not, and its cost is its length. Both abstract away
the continuous geometry that decides which of two valid plans is better: which surface is closer,
which hand is nearer, whether a row is straight enough for one stroke. For a manipulation
benchmark that geometry is the substance of the task.

The closest prior art is on the specification side. Signal temporal logic gives trajectory
properties a real-valued robustness (Fainekos & Pappas 2009; Donzé & Maler 2010), and reward
machines expose a task's stage structure to the learner (Toro Icarte et al. 2018, 2022; Camacho
et al. 2019). SCOPE takes the stage graph from the second and continuous residuals from the
first, and adds what neither has: decisions scored against a verifiable optimum, effort scored
against a lower bound, and one fixed scorecard so that tasks can be compared.

## 2. Vocabulary

| Term | Meaning |
| :-- | :-- |
| **Trace** | One episode of privileged state, sampled at a fixed period (0.05 s in the scripted episodes): poses, who holds what, contacts and impulses, joint positions, gripper openings, and task channels such as fluid fractions. Positions are in the table frame (origin at the centre of the table top, x to the robot's right, y away from it, z up). |
| **Signal** | A pure function of the trace that yields one number per step. 79 operators: geometry (`dist`, `tilt`, `line_residual`, `anchor_offset`), topology (`on`, `in`, `n_common`), interaction (`contact`, `impulse`, `held_by`), arithmetic and logic, and temporal operators (`latch`, `hold`, `rises`, `duration`, `after`, `at`). |
| **Event** | A step at which something happens: a boolean signal turning true for the first time or switching for the n-th time, a stage starting or finishing, a mark set by the task, the end of the episode. Every event can be recognised at the step it happens. "The last time" is not an event and does not compile. |
| **Stage** | A sub-goal with a `done` condition and, optionally, a `progress` signal in [0, 1]. Stages are ordered and form the task's stage graph. |
| **Decision** | A choice the agent makes and an **oracle** that scores it. The oracle reads the choice off the trace, computes the cost of what was chosen, and solves the same instance exactly to obtain the optimum. 19 oracles. |
| **Metric** | A functional of the trace with a value in [0, 1], built from one of 14 primitives and assigned to one axis. |
| **Rule** | Something that must never be the case, with a time budget and a grace period. |
| **Scorecard** | Five axis scores, their weighted total (SCOPE, 0 to 100), the success bit, and the detail behind them. |

`python -m env.process_eval vocab` prints every operator, oracle and primitive with its arguments.

## 3. The five axes

Every task is scored on the same five axes. A specification must put at least one metric on each.

| Axis | Question | Typical metrics | Weight |
| :-- | :-- | :-- | :-: |
| **S**taging | Were the intermediate configurations good at the moment they were used? | Residual of a pre-grasp, a pre-insertion alignment, a row before the stroke, sampled at the event that uses it | 0.15 |
| **C**are | What did the execution cost the scene? | Peak impulses, tilt of carried containers, displacement of fixtures, time an object spent off the table | 0.10 |
| **O**utcome | How close is the result to the goal? | Continuous residuals of the goal state, the share of items done | 0.40 |
| **P**lan | Were the decisions the best available? | Regret of each decision against its oracle; order and precedence of steps | 0.20 |
| **E**conomy | How much effort was spent, relative to the least possible? | Path, moves, strokes, presses, time, each divided into a lower bound | 0.15 |

The weights are a default and can be set per task. The total is one number for ranking; the
profile `[S, C, O, P, E]` is the result that says what a policy is good and bad at.

## 4. Scoring

### 4.1 Metrics and axes

Each metric *k* has a **running value** *m_k(t)* in [0, 1]: what the metric would be worth if the
episode ended at step *t*. With weights *w_k* inside an axis *x*:

```
A_x(t)  = sum_k w_k m_k(t) / sum_k w_k           axis score, in [0, 1]
SCOPE(t) = 100 * sum_x W_x A_x(t)                 W = (S 0.15, C 0.10, O 0.40, P 0.20, E 0.15)
```

The scorecard reports the values at the last step.

The 14 primitives:

| Primitive | Value |
| :-- | :-- |
| `residual` | 1 at or below a tolerance, falling linearly to 0 at a scale. With `at:`, sampled when an event fires. |
| `target` | Closeness of a signal to a target value. |
| `level` | A signal that is already a quality in [0, 1]. |
| `regret` | Quality of a decision: progress × (1 − regret). |
| `order`, `precedence` | Share of event pairs, or of "a before b" constraints, that were respected. |
| `path_ratio` | Shortest admissible travel divided by the travel used. |
| `time_ratio`, `count_ratio` | Reference duration or fewest possible actions, divided by what was used. |
| `excess` | 1 while a count stays at its minimum, falling to 0 as it exceeds it (regrasps, retries, drops). |
| `overlap` | Time both arms were busy divided by time either was, relative to a target share. |
| `exposure` | 1 with no violation, 0 once a condition has held for a budget of seconds. An optional allowance covers time that cannot be avoided, such as the first reach. |
| `peak` | Worst value so far, mapped from a soft to a hard limit (impulse, tilt, displacement). |
| `integral` | Accumulated cost against a budget. |

### 4.2 Decisions and regret

A decision's oracle returns three costs: *J\** of the optimal choice, *J_obs* of the choice that
was made, and *J_ref* of a reference choice (the worst admissible one, a random one, or "one
thing after another", depending on the oracle). The regret is

```
regret = clip( (J_obs - J*) / (J_ref - J*), 0, 1 )
```

When the reference is within 2 % of the optimum nothing is at stake: the regret is 0 if the
observed cost is within that band and 1 otherwise. A choice that is not admissible (a surface too
small for the blocks, an overfull box) has regret 1.

The optimum is found by exact search on the privileged state: enumeration of assignments,
Held-Karp for visiting orders, breadth-first search for stacking puzzles, dynamic programming for
change-making and for two-hand sticking, minimax for tic-tac-toe, exhaustive scheduling for
two-arm job lists and for objects passing on a belt. Instances are small (a handful of objects),
so this takes milliseconds. This is the "easy to verify" half. The "hard to find" half is the
agent's: it must reach the same answer from images and an instruction.

A decision that is one commitment (which surface, which outlet) is scored when it is committed.
A decision that unfolds (a move sequence, a game, a packing) is re-scored at every step on the
state reached so far, so its quality is paid as it is earned.

### 4.3 Rules

A rule names a condition that must never hold, for example "a block is grasped after the set
square has touched the row". The seconds *v_r* for which it has held scale the outcome axis:

```
A_outcome(t)  <-  A_outcome(t) * prod_r ( 1 - clip(v_r(t) / B_r, 0, 1) )
```

with *B_r* the rule's budget (1 s by default). A rule also has a grace period; once
*v_r* exceeds it, the rule is **broken** and the episode cannot succeed. This replaces the fatal
counters of the base tasks: a brush against the limit costs a little, a sustained violation
costs the outcome, and both are distinguishable.

### 4.4 Success

An episode succeeds when all of the following hold:

- every signal listed under `success.all` is true at the last step;
- every event under `success.events` has fired (the toast was actually toasted);
- every decision under `success.decisions` reached its required quality;
- no rule is broken.

Of the 56 specifications, 40 tie success to the process in at least one of these ways: 31 have
rules, 11 a decision bar, 7 a required event. In the other 16 the goal state is the whole of
success, and the process moves only the score.

The scorecard reports `success` and **sSCOPE** = SCOPE if the episode succeeded, else 0. sSCOPE is
the proposed ranking number, in the spirit of SPL (Anderson et al. 2018): it cannot be raised by
elegant failure. SCOPE itself is defined for every episode, which is what makes it a training
signal.

### 4.5 No credit without commitment

A policy that does nothing must score 0. A naive process score fails this test: nothing was
spilled, nothing was knocked over, no path was wasted. Five anchoring rules, applied by the
compiler, prevent it:

1. A metric sampled `at:` an event is 0 until the event fires.
2. An outcome metric without `at:` measures the share of the *initial gap* that has been closed.
   If the quality is already perfect at the start (arms at home, nothing spilled) it counts in
   proportion to the stages completed.
3. An economy metric over an interval is 0 until the interval closes.
4. Any other economy or care metric is multiplied by the share of stages completed.
5. A decision's quality is its progress × (1 − regret); with no progress it is 0.

The **idle audit** scores a do-nothing episode against every specification. All 56 score 0.0 and
none succeeds; `python -m env.process_eval dry-run` enforces a ceiling of 1 point.

## 5. From score to reward

### 5.1 The score is its own reward

Let *S_t* = SCOPE(*t*) / 100 be the running score. The reward on arriving at step *t* is

```
r_t = S_t - S_{t-1}          so that          sum_t r_t = S_T - S_0
```

*S_0* is 0 by the anchoring rules of 4.5, so the undiscounted return of an episode is its
evaluation score. Nothing has to be designed twice, and nothing can be optimised in training that
the evaluation does not count.

Two properties are asserted by the built-in checks (`python -m env.process_eval selfcheck`):

- **It adds up.** The increments sum to the final score to within 1e-9, for the idle and the
  random episodes of every specification.
- **It is causal.** If an episode is cut at step *t* and the scene stands still from there on,
  the running score up to *t* is unchanged. The reward of a step is a function of the episode up
  to that step, not of what follows. Two properties of the language make this hold. No event
  needs hindsight: an event is the first or the n-th time something happens, a stage starting or
  finishing, a mark, or the end of the episode, and a value sampled at an event reads 0 until
  the event has fired. And a decision that unfolds over time is evaluated again at every step.
  The built-in check cuts the reference and the first flawed execution of every task at four
  points and two random episodes of every specification at three. A wider scan, kept outside the
  test suite because it takes minutes, cut all 320 scripted episodes at seven points and three
  random episodes of every specification at nine: 3752 cuts, and no score before a cut changed.
  The one exception is by design: a metric anchored at the end of the episode is paid on the
  last step.

### 5.2 What the signal looks like

Three layers, from coarse to fine:

1. **Event-local credit.** Staging, plan and economy metrics pay at the event they describe: the
   staging quality when the tool engages, the decision quality when it is committed, the path
   ratio when the interval closes. The amount is graded, not a fixed bonus.
2. **Continuous outcome.** Outcome residuals are measured relative to the initial gap, so they
   move whenever the scene moves towards or away from the goal. Rule violations and care metrics
   subtract while the violation lasts: the reward is negative when quality is lost.
3. **Stage potential.** Each stage may declare a `progress` signal. The potential

   ```
   phi(t) = ( weight of completed stages + sum over active stages of weight * progress ) / total weight
   ```

   adds `gamma * phi(t) - phi(t-1)` to the reward. With the potential of the final state set to
   0 this is potential-based shaping, which leaves the optimal policy unchanged (Ng, Harada &
   Russell 1999; Grześ 2017 for the episodic case). Over an episode it sums to `-phi(0)`, a
   constant.

On the scripted expert episode of the reference task, 18 of 119 steps carry reward, against one
step for a terminal check. The largest single payments are 20.0 points for the surface decision
when it is committed, 18.7 when the set square engages (15.0 of it staging) and 18.2 when all
blocks are on one surface (8.3 outcome, 7.4 travel economy, 2.5 care).

How dense the signal is depends on the task. Over the 56 reference executions the score changes
on a median of 12 steps per episode (between 4 and 308), which is 9 % of the steps, and on 16
with the stage potential; 94 of the 190 stages declare a progress signal. The first payment
comes after a median of 17 % of the episode. The largest single payment is 35 points in the
median and 72 at most (`solve_equation_many_solutions`, where the last tile makes the equation
true and closes the staging and economy intervals with it); it exceeds 40 points in 14 tasks and
stays below 25 in 10.

Scripted episodes move objects in a few coarse steps, so the step counts are a lower bound for
layer 2. The size of the largest payment is not an artefact. It is large where the outcome is
all or nothing by nature (an equation is false until the last tile is down) and where several
interval metrics close with the same stage. Two things in a specification reduce it: staging
metrics sampled per object when it is let go instead of once at the end, and a continuous stage
`progress` signal, which feeds layer 3. More than half of the progress signals in the draft are
counts (objects placed out of n), which change on the same steps as the score; the others are
continuous (a distance closed, a lid angle, an insertion depth). That is why the potential adds
only a few paid steps.

What the signal does not contain: it describes objects, not free arm motion. Reaching and
approach are not shaped unless a stage's `progress` is written to do so.

### 5.3 Using it in training

- `TraceRecorder.dense_reward()` returns the per-step rewards of a finished episode, for
  relabelling a replay buffer. `TraceRecorder.online_reward()` returns the reward of the step
  just taken; it re-scores the episode so far, which is exact but costs time proportional to the
  episode length on every call.
- The reward depends on history: which events have fired, which stage is active. As with reward
  machines, the stage index and the latched events belong in the critic's observation, otherwise
  the reward is not Markov in the state the agent sees.
- The five axis series are available separately (`Evaluation.axis_series`), for multi-objective
  training or for re-weighting a stored buffer without re-simulating.
- A reward written by hand or by a language model (for example Eureka, Ma et al. 2024) needs its
  own validation against the evaluation metric. Here the two are one object, and the scripted
  strategies of section 8 are that validation.

## 6. Upgrade operators

Six operators turn a base task into a process task. Each of the 42 upgrades applies two or three.

| Operator | What it adds | Example | Upgrades | Composites |
| :-- | :-- | :-- | :-: | :-: |
| **lift** | The scene leaves the single table plane: stands, boards, racks, trays | Blocks on three surfaces (`align_blocks_tri_plane`) | 9 | 1 |
| **choice** | Several ways lead to the goal and an oracle knows the cheapest | Which basket for which category (`classify_objects_nearest_bins`) | 32 | 9 |
| **staging** | An intermediate configuration is measured at the moment it is used | The row when the set square engages; the nut when it first threads | 26 | 9 |
| **coupling** | Two arms, a tool or a machine have to be coordinated in time | Setting the plate while the toaster runs (`make_toast_while_you_wait`) | 14 | 8 |
| **budget** | A scarce quantity is counted against a bound: moves, looks, presses, seconds | Sort five dolls with the fewest moves (`sort_nesting_dolls_min_moves`) | 26 | 8 |
| **information** | Something has to be watched, remembered, read or worked out | Cups are swapped after covering (`cover_blocks_shuffle`) | 11 | 6 |

Recipe for a base task: find the step a human would think about before acting, turn it into a
decision with a computable optimum, put the quantity a human would check before the critical
motion on the staging axis, and replace every fatal counter by a rule with a budget.

## 7. Worked example: three blocks, three surfaces

`align_blocks` checks that three cubes end within 8 mm of a line, that each was moved by the set
square, and that the arms are home. `align_blocks_tri_plane` starts the cubes on three different
surfaces: the table, a laptop stand and a low board, with a plate as a fourth surface that is too
small. A human first brings the blocks onto one surface, roughly in a line, then finishes with one
short stroke of the set square.

The specification scores exactly that (an excerpt; weights and comments are left out):

```yaml
decisions:
  plane:
    oracle: support_choice            # which surface receives all three blocks
    objects: cube
    candidates: [table, stand_top, board_top, plate_top]
    need: {span: 0.14, depth: 0.09}   # room for three blocks and the stroke: rules out the plate

metrics:
  plan:
    - {id: surface_choice, use: regret, decision: plane}
  staging:
    - {id: third_block_offset, use: residual, signal: third_off, at: stage_row.done, tol: 0.005, scale: 0.06}
    - {id: one_surface_before_stroke, use: level, signal: coplanar, at: stage_row.done}
  economy:
    - {id: block_travel, use: path_ratio, of: cube, best: {decision: plane}, slack: 1.4, to: gather.done}
    - {id: stroke_length, use: residual, signal: stroke, at: sweep.done, tol: 0.02, scale: 0.20}
    - {id: single_stroke, use: count_ratio, signal: ruler_touch, best: 1, to: sweep.done}

rules:
  - {id: hands_off_after_engage, never: hand_after_engage, budget: 1.0, grace: 0.1}
```

- The **surface** decision costs each candidate by the total travel of the blocks not yet on it.
  In the nominal scene: table 0.255 m, board 0.469 m, stand 0.498 m; the plate is infeasible.
- `third_off` is the distance of the third block from the line through the other two. Two points
  always define a line, so this one number says how well the row was prepared. It is sampled at
  the instant the set square first touches a block.
- The **stroke** a well-prepared row needs is short; its length and the number of separate
  strokes are economy metrics.
- The original's fatal "never lift a block" would forbid gathering. It becomes a rule that
  starts when the set square engages.

Four scripted strategies (`python -m env.process_eval demo`):

| Strategy | Goal state | Success | SCOPE | S | C | O | P | E |
| :-- | :-: | :-: | --: | --: | --: | --: | --: | --: |
| Gather on the table, line up, one stroke | reached | yes | 99.9 | 1.00 | 1.00 | 1.00 | 1.00 | 0.99 |
| Gather on the stand (the worst feasible surface), two strokes | reached | yes | 68.3 | 0.73 | 1.00 | 1.00 | 0.00 | 0.49 |
| Gather on the table, then straighten the row by hand | reached | no | 49.8 | 0.76 | 1.00 | 0.00 | 1.00 | 0.57 |
| Do nothing | no | no | 0.0 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |

The first three end in the same goal state, so a check of the final state cannot tell them
apart. Here they are 99.9, 68.3 and a failure.

## 8. Evidence that a specification measures what it says

A specification can be wrong in two ways: nobody can reach a full score, or mistakes do not cost
anything. Mechanical checks cover both, without a simulator.

| Check | Command | What it proves |
| :-- | :-- | :-- |
| Compile | `python -m env.process_eval check` | Schema, signal types, every asset exists in the frozen asset snapshot (0 new assets), every object is placed, every axis has a metric, every decision is scored |
| Idle audit | `python -m env.process_eval dry-run` | Doing nothing scores at most 1 point and does not succeed; rewards add up; random episodes do not crash the evaluator |
| Attainable | `python -m env.process_eval strategies` | A scripted reference execution reaches at least 99 points and succeeds |
| Discriminating | same | Each scripted flawed execution loses points on the intended axis, breaks exactly the rules it should, and fails or succeeds as declared |
| Stable | `python -m env.process_eval selfcheck` | No scripted episode sits on a threshold: moving every body by a nanometre changes no score by more than 0.05 points and no verdict |
| Sampling | same | Every reference execution still succeeds, within 2 points, when only every other frame is recorded |
| Causal | same | The running score up to a step does not change with what happens afterwards (section 5.1) |

A scripted strategy is a short kinematic program: it moves objects and hands in the trace
directly, with no physics. It answers "is the specification consistent?", not "can a robot do
it?". Each task has one in `task/RoboDojo/next_gen/strategies/`, with a reference execution and at
least two flawed ones. Results for all tasks are in
[04_strategy_results.md](04_strategy_results.md).

A third kind of episode guards the other direction: an execution that differs from the reference
and is **just as good** must also get full marks, otherwise the score rewards imitation of one
solution and not the quality of the plan. A case marked `equal=True` has to succeed and reach 99
points. Three tasks have one so far. In `put_bottles_into_dustbin_relay`, 48 of the 120 orders
in which the five bottles can be taken are optimal, and a second one of them scores 100.0 like
the reference; writing it showed that the oracle read the order from the first bottle to move
and misjudged 8 of the 48, which is fixed. `play_stacking_toy_restack` has four optimal
sequences of ten moves, two of them scripted. In `sweep_blocks_two_zone` the hand that sets the
dustpan down may keep hold of it or let go and rest on it.

Random scene motion is the remaining baseline. In a random episode the loose objects are carried
between the places of other objects and held at random, contacts and joints are noise, and task
channels replay their declared example. Fifty such episodes per specification, 160 to 400 steps
long, score a median of 9 points (90th percentile 27, at most 67), and none of the 2800
succeeds. An earlier round had one success: a coin that ended inside the bank without ever
having been held on edge, that is, through the wall. `deposit_coin_flat_start` now requires the
rim grasp for a deposit to count, which also covers a thin body that tunnels in simulation.

These episodes test the evaluator (it does not crash, rewards add up, the score is causal). They
are not a model of a random policy: objects move without a hand and land exactly where they are
sent. The highest averages, 43 points in `play_tic_tac_toe_to_win` and 34 in
`pour_by_language_recipe`, come from tasks in which a channel carries part of the outcome (the
result of the game, the fluid levels) and replays the values of a played game or a poured
recipe.

Pairs with the **same final state and a different score** are the direct evidence for the claim
of section 1:

| Task | Execution | Final state | Success | SCOPE |
| :-- | :-- | :-: | :-: | --: |
| `power_up_workstation` | Strip switched off, plug in, switch on | goal | yes | 100.0 |
| | Plugged in with the strip live | goal | no | 62.2 |
| `breakfast_service` | Pours and sets the table while the toaster runs | goal | yes | 100.0 |
| | Waits at the toaster, then pours | goal | yes | 87.2 |
| `key_under_cups` | Lifts the right cup first | goal | yes | 100.0 |
| | Lifts every cup until the key shows | goal | yes | 70.0 |
| `sweep_minority_sort` | Picks the few by hand, sweeps the many | goal | yes | 100.0 |
| | Picks the many by hand, sweeps the few | goal | yes | 76.5 |
| `tower_of_hanoi_bowls` | Seven moves | goal | yes | 100.0 |
| | Eight moves | goal | yes | 95.9 |

## 9. Integration with RoboDojo

Draft, compile-checked and replay-tested against a stand-in environment only.

- `env/process_eval/recorder.py`: `TraceRecorder(env, compiled)` reads what a specification
  needs from the existing managers. It is called after every physics step (4 ms in the current
  configuration) and keeps one frame every 0.05 s; contact impulses are summed over the physics
  steps in between, so a contact shorter than a frame is not lost. `wiring()` returns the
  arguments for `enable_contact_monitor`, `enable_placement_monitor` and
  `set_physics_overrides`.
- `task/RoboDojo/next_gen/reference/align_blocks_tri_plane.py` and `.yml`: the reference task as a
  `TaskEnv` subclass with a scene config. `run_reward()` keeps a terminal check so that
  `success_rate` keeps working; `process_scorecards()` and `process_rewards()` add the rest.
- The files sit outside `task/RoboDojo/tasks` and `task/RoboDojo/config`, so the inventory of 54
  runnable tasks is unchanged.

| Trace field | Source in the current code |
| :-- | :-- |
| Object and frame poses | `layout_manager.get_instance_pose`, `get_functional_points` |
| End-effector poses, gripper opening | `robot_manager.get_delta_endpose`, `get_end_effector_real_val` |
| Contacts and impulses between two objects | `contact_monitor.get_contact_samples` |
| Contacts with the gripper fingers or the table top | Not reported today, see below |
| Who holds what | `placement_monitor.is_held`, and a guess at the arm |
| Joints | `articulation.get_joint_info`, mapped to the direction the specification expects |
| Channels (fluid fractions, counters, turn flags) | Task code, one callable per channel |

Three things have to be settled before a recording can be trusted. The first two are small
additions to the existing monitors, the third is a convention.

1. **Table top and fingers as contact bodies.** `ContactMonitor` resolves labelled scene objects
   only. Of the 56 specifications, 35 read no contacts or contacts between objects only and can
   be recorded with the monitor as it is. The other 21 read at least one contact it does not
   report: 15 with the gripper fingers, 4 with the table top and 4 of an object with anything
   (two read two of these).
   The recorder does not guess silently. By default it refuses a specification whose contacts
   it cannot read, and scoring stops with a message that names the missing pair. With
   `approximate=True` it reads finger contacts from holds and from the distance between tool
   centre and object, without impulse, and leaves the table out of "contact with anything"; a
   contact with the table that a specification names stays refused. `PlacementContactMonitor`
   already resolves the prim paths of the table and of the finger links, so registering them in
   `ContactMonitor` is a small change; the recorder then takes every pair from physics
   (`labels={"table": ..., "left_gripper": ..., "right_gripper": ...}`).
2. **Which arm holds.** `PlacementContactMonitor` knows which robot's fingertips touch an object,
   but `is_held` returns only a boolean. A method `holders(env_idx, label)` returning the arms
   would make hand attribution exact, and the recorder uses it if it exists. Without it the
   recorder guesses: every arm whose tool centre is within reach of the object, narrowed down
   by two facts, that a hand pinches one object at a time and not with open fingers.
3. **Joint directions.** A specification reads a joint as a quantity of its own: how far a lid
   is open, how far a button is pressed. The base tasks read the same joints as a share of the
   joint range, and for the laptop hinge and the buttons that share runs the other way (the
   laptop counts as closed above 0.85, a button as pressed below 0.5). The recorder's joint map
   therefore takes a mode per joint (`ratio`, `inverse`, `raw`, `below_upper`) or a reader. The
   table for the eight specifications that read joints is at the top of `recorder.py`; it is
   read off the code of the base tasks and not confirmed in simulation.

What the stand-in test shows, and no more than that. The stand-in answers the recorder's queries
from a scripted episode through the manager methods a `TaskEnv` offers, with the table away from
the origin. All 320 scripted episodes were replayed through it:

| Stand-in | Result |
| :-- | :-- |
| Monitor reports table, fingers and the holding arm | All 320 scores reproduced |
| The same, the holding arm guessed | All 320 reproduced. Before the guess was narrowed down, 17 differed, a reference execution by 20 points |
| The same, a frame every 0.1 s instead of 0.05 s | No verdict changes. Reference executions move by at most 0.3 points. 56 episodes move by more than 0.05, the most by 12.0 |
| Monitor as it is today | 127 episodes of 21 specifications refused, with the missing pair named; the other 193 reproduced |
| Monitor as it is today, `approximate=True` | 28 episodes of the 4 specifications that name the table still refused. 16 episodes of 6 specifications differ, by up to 23.4 points: one failed episode reads as a perfect success, and three reference executions lose points, one of them 12.5 |

The last row is why approximation is off by default: a push with the side of a finger and a hand
on cloth are not seen, and a failed episode can read as perfect. The frame-rate row shows the
two quantities that depend on the frame length: the time of a brief violation, which is counted
in whole frames, and the impulse of a sustained push (section 11).

In the stand-in, fingers close exactly when a hand holds something, which is what makes the
guess of the holding arm come out right there; real finger openings will be less clean. And the
whole test shows only that the recorder asks the managers for the right things and assembles the
answers correctly. It does not show that the managers return what the recorder assumes: frame
conventions, quaternion order, functional-point lookups and the timing of the monitors are
listed at the top of `recorder.py` and need a first run in Isaac Sim.

A proposal for `_result.json`: keep `success_rate` and `score`, and add `scope` (mean SCOPE),
`sscope` (mean sSCOPE) and `axes` (mean of each axis).

## 10. Writing a specification

Lessons from writing 56 of them and scripting each:

1. Put at least one metric on every axis, and make every decision cost points on the plan axis.
2. Sample staging metrics `at:` the event that uses the configuration, never at the end.
3. Compute the oracle's optimum and its reference on the nominal scene before trusting a
   decision: if they coincide, nothing but admissibility is being decided. Of the 49 decisions
   in the draft, 48 have at least 8 % between the two on their nominal scene. The 49th is
   `plug_in_charger_two_outlets`: strip and chargers start in one row, both ways of using the
   outer outlets cost the same, and the decision is only that the middle outlet stays free.
4. Success must require the process. If the goal state can be reached by the forbidden route,
   add a rule, a `success.events` entry or a `success.decisions` bar.
5. An outcome metric must not count a wrong result as a result (a wrong note is not a note
   played, untoasted bread is not toast served).
6. "Busy" for a two-arm overlap metric means moving *or* holding; an arm that holds the workpiece
   still is working.
7. Every boolean used in a rule or an `exposure` metric must be false in the idle episode.
8. Write the reference execution first. If it cannot reach 99 points, the specification is
   asking for something impossible.
9. Something still in a hand has not been put anywhere. The counting operators (`n_in`,
   `weighted_in`, `n_allowed`) leave out what a gripper holds; a predicate written with `in` or
   `on` needs `{not: {held: ...}}` beside it wherever "placed" is meant.
10. Detect a brief interaction (a strike, a tap, a press) through contacts, which are summed
    between two recorded frames, and not through a pose that is reached and left within one frame.
11. Read a decision from the event that commits it: the grasp of the arm that finishes a job, the
    release onto a surface. The first object to move says little when two arms work at once.
12. Script a second optimal execution where one exists and mark it `equal=True`. If it loses
    points, the oracle reads the episode too narrowly.
13. Write a completion condition so that passing through does not complete it. A block that
    slides across an outline has not arrived, a pan carried over a mark has not been set down:
    ask for rest (`speed` below a bound) or for release as well as for position.
14. A lower bound must be one a robot can reach. Straight-line travel through a piece of
    furniture is not: bound the travel in the table plane (`horizontal: true`) when something
    stands in between.

## 11. Limits

- **Not validated in simulation.** Region sizes, hook and slot offsets, keypoint positions, the
  toppling pitch of tiles, impulse limits and all time bounds are first values taken from asset
  bounding boxes and from the base tasks. They need a pass in Isaac Sim.
- **Impulse limits and violation times belong to a frame length.** An impulse is read per
  recorded frame. For an impact that does not depend on the frame; for a sustained push it grows
  with it. A violation seen in a frame counts for the whole frame, so six taps cost 0.3 s of
  violation at 0.05 s frames and 0.6 s at 0.1 s. The limits and budgets in the specifications
  are written for 0.05 s frames, the recorder's default. A recorder that also kept the largest
  impulse of a single physics step and the contact time inside each frame would remove both
  dependences.
- **Counted contacts are not debounced.** Strokes, pushes and strikes are counted as switch-ons
  of a contact. Contact in physics chatters, and every flicker would count. `rises` takes a
  `gap` in seconds that a contact must have been off before it counts again; no specification
  sets it yet, because the value has to come from simulation.
- **Oracles are exact for their cost model, and the model is simple.** Travel is straight-line
  distance; reachability, collisions and arm kinematics are not modelled. A policy that beats the
  model is clipped at zero regret, and the 2 % indifference band absorbs ties. Where kinematics
  matter, the cost table should come from a motion planner.
- **Oracles read the episode from poses and holds, which is coarse in places.** `min_moved_set`
  counts an object as moved once it is displaced by 3 cm, whether it was carried, pushed or
  knocked. `assignment` reads where the items rest: an item put in the wrong slot and corrected
  costs economy (travel, grasps), not plan. `stack_plan` counts changes of resting place, and
  the rules of the puzzle (one piece at a time, nothing larger on smaller, the capacity of a
  pole) are enforced by the rules of the specification, not by the oracle. `sequence` compares
  with one required order, so it fits a melody or a demonstrated order and not a task with
  several valid orders. The reference of `equation` is the costliest filling, true or not.
- **A full score is shown to be attainable on the nominal scene only.** A specification says in
  words how its scene is randomised. The evaluator scores any instance, but only the nominal one
  is generated and has scripted executions. On another instance a metric can be out of reach. In
  `sort_nesting_dolls_min_moves`, a row that needs a single move cannot be sorted with both arms
  at work and cannot end evenly spaced, and the best execution scores 94.7. Policies run on the
  same instances remain comparable, but 100 is not the ceiling of every instance. Two remedies,
  neither implemented: a metric states when it applies and its weight is dropped otherwise, or
  the score is divided by the best score the instance allows, which needs a scene generator
  that can be executed.
- **Weights are a convention.** The total depends on them; the profile does not. Report both.
- **The reward is event-local, not smooth.** Economy metrics over an interval pay when the
  interval closes, and a decision pays when it is committed. That is what keeps a do-nothing
  episode at 0, and it concentrates reward at stage boundaries (section 5.2 gives the measured
  distribution). Whether this is dense enough to train on has not been tested: no policy was
  trained with it.
- **Privileged state.** Everything is computed from simulator state. On a real robot, poses can
  come from tracking, but contacts and impulses need instrumentation or a substitute. The
  sim-to-real comparison of SCOPE profiles is open.
- **Fluids, cloth and scripted partners** enter through channels and keypoints that task code
  must supply; the specifications state what they expect, the code is not written.
- **Scripted strategies are not policies.** They prove that the arithmetic is consistent, not
  that the tasks are feasible for the hardware within the step limit.

## References

- Anderson et al. 2018. On Evaluation of Embodied Navigation Agents (SPL).
- Camacho et al. 2019. LTL and Beyond: Formal Languages for Reward Function Specification in RL.
- Donzé and Maler 2010. Robust Satisfaction of Temporal Logic over Real-Valued Signals.
- Fainekos and Pappas 2009. Robustness of Temporal Logic Specifications for Continuous-Time Signals.
- Grześ 2017. Reward Shaping in Episodic Reinforcement Learning.
- Li et al. 2022. BEHAVIOR-1K.
- Liu et al. 2023. LIBERO.
- Ma et al. 2024. Eureka: Human-Level Reward Design via Coding Large Language Models.
- McDermott et al. 1998. PDDL: The Planning Domain Definition Language.
- Ng, Harada and Russell 1999. Policy Invariance under Reward Transformations.
- Srivastava et al. 2021. BEHAVIOR: Benchmark for Everyday Household Activities.
- Toro Icarte et al. 2018, 2022. Reward Machines.
