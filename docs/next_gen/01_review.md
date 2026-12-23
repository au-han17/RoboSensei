# Review of the 42 base tasks

What RoboDojo scores today, what it cannot see, and what that implies for the next generation
of tasks. Everything here was read from `task/RoboDojo/tasks/*.py`, `task/RoboDojo/config/*.yml`,
`env/reward_manager/` and `src/vlm_rubric/` on the branch `codex/isaacsim-6.1`. The 12 `_random`
variants reuse the reward of their base task and are not listed separately.

## 1. How a task is scored today

Each task supplies up to three pieces of logic, all built from `RewardManager` predicates over
privileged simulator state:

| Mechanism | Call | What it produces |
| :-- | :-- | :-- |
| Success check | `run_reward()` → `rm.check([...])` | A list of predicates, evaluated as ordered stages. The episode succeeds when all hold. |
| Milestone rubric | `get_score()` → `rm.score(stages, points, score_mode)` | A table of points (for example 15, 40, 100) paid when a stage's predicates hold, normally sampled when the grippers open. |
| Violation counter | `rm.query(checks, aim_num)`, `rm.trigger_query(...)` | Counts how often a condition occurred. If the count differs from `aim_num` (usually 0) the episode fails. |

A predicate is a threshold on the state at one instant: `is_stacked(xy_threshold=0.04)`,
`is_in_line(threshold=0.008)`, `is_A_in_B`, `is_axis_up(threshold=7)`, `is_lift(z_threshold=0.1)`,
a joint ratio, a fluid fraction. `_result.json` then reports `success_rate` and the mean `score`.

A second channel, `src/vlm_rubric/`, sends sampled camera frames of an episode to a vision-language
model and asks it to judge process criteria written in prose (for example `allowed_tool_contact`
for `align_blocks`, `sleeves_before_bottom_fold` for `fold_clothes`). 11 of the 42 base tasks have
such a rubric.

## 2. The numbers

| Fact | Count |
| :-- | :-- |
| Base tasks | 42 (12 generalization, 6 memory, 8 precision, 8 long-horizon, 8 open) |
| Tasks whose score is 0 or 100, nothing in between | 16 |
| Tasks with a milestone table | 26, with one to four steps below 100 |
| Tasks whose success requires both arms back at their start pose | 35 |
| Tasks with a fatal violation counter | 10 |
| Tasks with a VLM process rubric | 11 |
| Placement groups in the 42 scene configs | 177: 146 on the table, 3 on the ground, 28 inside the holder an object is taken from |
| Step limits | 200 (`align_blocks`, `general_pickup`) to 1900 (`fasten_screws`) |

The 16 all-or-nothing tasks are `align_blocks`, `general_pickup`, `make_kong`,
`match_and_pick_from_conveyor`, `pick_from_conveyor_by_image`, `play_Xylophone`, `plug_in_charger`,
`pour_balls_into_vase`, `pour_liquid_into_cup`, `press_by_number`, `push_T`, `solve_equation`,
`sort_nesting_dolls_by_size`, `swap_blocks`, `swap_T` and `sweep_blocks`.

## 3. Findings

### F1. The score is a function of the last state

Success is a conjunction of predicates on the final configuration. Two episodes that end in the
same configuration get the same result, whatever happened on the way:

- `align_blocks`: one clean stroke of the set square, or forty nudges until the row happens to be
  within 8 mm.
- `push_T`: two planned pushes, or shoving the block back and forth until the step limit.
- `sort_nesting_dolls_by_size`: moving the two dolls that are out of place, or lifting all five.
- `hang_mugs`: a handle guided onto its hook, or a mug rammed against the tree until it catches.
- `fill_egg_holder`: eggs set down, or dropped from ten centimetres, and a lid closed or slammed.

### F2. Partial credit counts finished sub-goals, not quality

The 26 milestone tables all have the same shape: *k of n sub-goals are finished*. `hang_mugs`
pays 15, 40 and 100 for one, two and three mugs; `organize_table` pays 25 per object;
`fill_egg_holder` pays 10, 25, 40, 90 and 100. A sub-goal is finished or not; how well, how
directly and in what order relative to the others is not part of the number. Six tables have a
single step below 100 (`deposit_coin`, `fold_clothes`, `insert_key`, `stack_blocks`,
`stack_blocks_by_language`, `stack_bowls`), and two of those pay it for lifting the object.

### F3. Thresholds make the signal flat

Every predicate is a step function. A row of blocks 7.9 mm off a line scores like one 0.1 mm off;
8.1 mm scores like 80 mm. Inside and outside the tolerance the score carries no information about
distance to the goal, so it cannot rank two failing policies or two succeeding ones.

### F4. Nothing has to be decided

This is the central gap. In every base task the plan is fixed by the scene or by the instruction,
up to the order of independent steps:

- one object per target, one target per object (`deposit_coin`, `plug_in_charger`, `solve_equation`);
- *n* independent placements in any order (`organize_table`, `store_tools_in_toolbox`,
  `put_bottles_into_dustbin`, `pack_objects_into_box`);
- a sequence that is read off and executed (`press_by_number`, `stack_blocks_by_language`,
  `pour_by_language`, `play_Xylophone`, `swap_blocks`).

Where a choice exists, it is free: `classify_objects` accepts any basket for any category,
`insert_tubes` any hole, `hang_mugs` any hook, and `play_tic_tac_toe` any legal sequence of moves
as long as the board fills up. No task contains a choice with a better and a worse answer, so
there is no optimum to compare against. The benchmark is "easy to verify", but apart from motor
execution there is nothing in it that is "hard to find".

### F5. Process constraints exist only as fatal counters

Ten tasks constrain the process: a block must not be lifted (`align_blocks`, `push_T`), the robot
must not move while the other arm demonstrates or plays (`imitate_sorting_sequence`, `make_kong`,
`play_tic_tac_toe`), a button must be pressed an exact number of times (`press_by_number`,
`swap_blocks`), covered blocks must not move (`cover_blocks`), pours must happen in order
(`pour_by_language`), and an arm must not go home on an unfinished fold (`fold_clothes`). All are
counters compared with a target. One frame over the threshold costs the whole episode, and an
episode that violates for one frame is indistinguishable from one that ignores the constraint
throughout.

### F6. Every scene is one plane

146 of 177 placement groups sit on the table top. The 28 exceptions put an object into the holder
it is taken from: the coin on its stand, bread on its shelf, eggs in their basket, objects on the
belt, liquid in its bottle, tiles on flat mats, the laptop on its stand. No task offers a second
surface to work on, so "where should this be done?" never comes up. The assets for it exist: the
laptop stand, the checkerboard, shelves, racks, mats and trays are already in the scenes.

### F7. Two arms, never measured as two

All tasks run on a dual-arm robot, and three add a third arm as demonstrator or opponent. Whether
the arms worked at the same time, whether the right hand took the object that was nearer to it,
whether a handover was needed or wasted: none of it enters a score. A policy that parks one arm
for the whole episode loses nothing unless an object is out of reach.

### F8. Effort is never measured

Path length, number of grasps, strokes, regrasps and elapsed time are invisible below the step
limit. The step limit itself acts as a second pass/fail threshold.

### F9. The home pose gates everything

35 tasks require `all_robot_back_to_origin()` for success, and most milestone tables reserve the
final step for it. Returning the arms is a reasonable requirement, but as a gate it turns a
perfectly executed task with one arm 16 cm from its start pose (the tolerance is 15 cm) into a
failure, with the same success bit as an episode that never touched an object.

### F10. Process is already wanted, and judged from pixels

`src/vlm_rubric/` exists because the terminal score was felt to be too coarse. Its criteria are
process criteria: tool-only contact, fold order, uninterrupted pours, strike order. But they are
judged by a language model from sampled frames. That judgment is expensive, not reproducible to
the last digit, blind between samples, and available only after the episode, so it cannot be a
reward. Every one of these criteria is a statement about quantities the simulator knows exactly:
contacts, poses, joint angles, fluid fractions.

### F11. What a learner gets

For reinforcement learning the present score is a sparse terminal reward. The milestone tables
help little: they pay at a handful of gripper-open instants, in steps of 10 to 60 points, and say
nothing about approach, grasp choice, staging or anything between two sub-goals.

## 4. Task by task

"Points" lists what the milestone table pays below 100 (the full score always includes the
success check). "Counter" names the fatal violation counter, if any. The last column is the
upgraded task that replaces the base task in the next generation; all of them are specified in
`task/RoboDojo/next_gen/specs/upgrade/`.

### Generalization

| Task | Success requires | Points | Counter | What the score cannot tell apart | Upgrade |
| :-- | :-- | :-- | :-- | :-- | :-- |
| `arrange_largest_number` | Tiles on their pads in descending order, flat, readable; home | 5, 15, 30 (4 tiles) or 5, 15, 25, 40 (5 tiles) | – | Tiles start loose, so every tile is carried exactly once: no plan is better than another | `arrange_largest_number_min_moves` |
| `fold_clothes` | Sleeve and hem keypoints inside their ranges, hem line within 45° of the shoulder line; home | 20 (sleeves in) | Arm returns home on an unfinished fold | A crooked first fold rescued later, and a clean one | `fold_clothes_staged` |
| `hang_mugs` | Three handles within 4.5 cm of a hook point, mugs raised; home | 15, 40 | – | Which mug went on which hook; a guided hang and a rammed one | `hang_mugs_assigned_hooks` |
| `make_toast` | A slice upright in each slot, two left on the shelf, lever at least 85 % down; home | 25, 50 | – | The episode ends where the waiting starts | `make_toast_while_you_wait` |
| `pack_objects_into_box` | Four objects in the box, facing left, box aligned; home | 10, 25, 50 | – | Everything always fits, so nothing is chosen and order is free | `pack_objects_into_box_knapsack` |
| `pour_liquid_into_cup` | At least 97 % of the liquid in the cup, at most 3 % spilled, bottle upright | – | – | How much to pour is never a question | `pour_liquid_into_cup_to_level` |
| `push_T` | Block within 7 mm and 7° of the outline; home | – | Block lifted over 1 cm | Two pushes, or a whole episode of shoving | `push_T_two_targets` |
| `sort_nesting_dolls_by_size` | Five dolls ascending left to right, 3 cm apart, row depth within 3.5 cm, upright; home | – | – | Moving two dolls, or all five | `sort_nesting_dolls_min_moves` |
| `stack_blocks` | Three blocks stacked; home | 15 (any two) | – | Which block is the base, how accurately each was placed | `stack_blocks_equal_towers` |
| `stack_bowls` | Three bowls nested upright, bottom bowl flat on the table; home | 15 (any two) | – | Which bowl is the base, where the stack is built | `stack_bowls_tri_plane` |
| `store_laptop_and_headphones` | Headphones on their stand, laptop closed and seated in the rack; home | 20, 60, 80 | – | The steps never interact; nothing is in the way | `store_laptop_and_headphones_blocked` |
| `sweep_blocks` | All cubes in the dustpan, pan level on the table and 10 cm left of the brush; home | – | – | Where the pan stood, how many strokes, whether the pan was held | `sweep_blocks_two_zone` |

### Memory

| Task | Success requires | Points | Counter | What the score cannot tell apart | Upgrade |
| :-- | :-- | :-- | :-- | :-- | :-- |
| `cover_blocks` | Cover three blocks left to right, then uncover red, green, blue in that order; home | 5, 15, 30 | Block moved over 5 cm; a block uncovered out of turn | Positions never change, so one fixed order of positions can replace memory of colours | `cover_blocks_shuffle` |
| `imitate_sorting_sequence` | Five objects into the basket in the demonstrated order, demonstration objects untouched; home | 5, 15, 30, 50 | Moving during the demonstration | Every object on the table belongs to the sequence | `imitate_sorting_sequence_with_decoys` |
| `match_and_pick_from_conveyor` | The later object that matches the first one is lifted 10 cm, nothing else is lifted | – | – | One item to remember, one moment to act | `match_and_pick_from_conveyor_two_back` |
| `press_by_number` | Left button pressed as often as card 0 says, confirm, middle button as often as card 1 says, confirm; home | – | Exact press count per button | Numbers are read and executed; nothing is decided | `press_by_number_exact_total` |
| `swap_T` | Each T at the other's start pose within 2 cm and 3°; home | – | – | How many moves and how much path the exchange took | `swap_T_three_cycle` |
| `swap_blocks` | Blocks on each other's mats via the empty mat, confirm button after each of three moves; home | – | Button pressed exactly three times | The move sequence is forced | `swap_blocks_three_cycle` |

### Precision

| Task | Success requires | Points | Counter | What the score cannot tell apart | Upgrade |
| :-- | :-- | :-- | :-- | :-- | :-- |
| `build_tower` | Eight parts in three layers, upright, each layer centred on the one below; home | 10, 30 | – | A layer knocked down and rebuilt; pillars badly spaced under a board | `build_tower_level_bridge` |
| `deposit_coin` | Coin inside the bank; home | 20 (coin lifted 8 cm) | – | The coin starts on its stand, already in an insertable pose | `deposit_coin_flat_start` |
| `fasten_screws` | Three nuts on bolts of their colour, upright, within 1 mm, at least 9 mm down; home | 20, 50 | – | A nut forced down crooked and one started cleanly; regrasps | `fasten_screws_thread_by_thread` |
| `insert_key` | Key 2.5 cm deep, within 7 mm of the keyhole axis, upright, turned about 60° | 15 (key lifted 5 cm) | – | Which hand took the key, how many attempts the insertion needed | `insert_key_reach_and_turn` |
| `insert_tubes` | Three tubes at least 4.5 cm deep and upright, in any holes; home | 20, 40 | – | Every hole is as good as any other | `insert_tubes_balanced` |
| `play_Xylophone` | Eight bars struck left to right, mallet raised 2.5 cm between strikes | – | – | Fixed order, one hand, no timing | `play_Xylophone_melody` |
| `plug_in_charger` | Charger 15 mm deep and upright in the strip; home | – | – | Which outlet; whether the loose strip was shoved across the table | `plug_in_charger_two_outlets` |
| `pour_balls_into_vase` | Seven balls in the vase, cup upright on the table; home | – | – | One pour with nothing to prepare | `pour_balls_into_vase_gather_first` |

### Long-horizon

| Task | Success requires | Points | Counter | What the score cannot tell apart | Upgrade |
| :-- | :-- | :-- | :-- | :-- | :-- |
| `classify_objects` | Each category alone in a basket of its own, objects settled; home | 15, 40 | – | Which basket was chosen for which category, and the carrying it caused | `classify_objects_nearest_bins` |
| `fill_egg_holder` | Four eggs seated in the carton, lid at least 90 % closed; home | 10, 25, 40, 90 | – | An egg dropped and a lid slammed, and careful work | `fill_egg_holder_fragile` |
| `fill_pen_holder` | Four pens in the upright holder, each with the prescribed end down; home | 10, 25, 40, 90 | – | The layout fixes which hand holds and which inserts | `fill_pen_holder_which_hand` |
| `make_kong` | Matching triplet face up, other tiles standing, replacement tile stood at the right end | – | Moving during the opponent's turn | The hand is sorted, so the triplet is always adjacent | `make_kong_hand_reading` |
| `organize_table` | Clock on the cabinet, figurine on its base, mouse on its pad, keyboard in its frame; home | 25, 50, 75 | – | Four independent placements onto four free spots | `organize_table_dependency` |
| `play_stacking_toy` | Four groups of pieces on the pegs that match their size; home | 10, 30, 60 | – | Pieces start loose: each is carried once, in any order | `play_stacking_toy_restack` |
| `play_tic_tac_toe` | All nine cells filled, five by the robot's pieces, each within 1.5 cm of a cell centre; turns alternated; home | 10, 30, 50, 75 | Moving during the opponent's turn | The game: any legal sequence that fills the board passes | `play_tic_tac_toe_to_win` |
| `put_bottles_into_dustbin` | Four bottles in the bin; home | 10, 25, 40 | – | The order of the bottles and how the two arms shared the work | `put_bottles_into_dustbin_relay` |

### Open

| Task | Success requires | Points | Counter | What the score cannot tell apart | Upgrade |
| :-- | :-- | :-- | :-- | :-- | :-- |
| `align_blocks` | Three cubes in a line within 8 mm, each touched and moved by the set square; home | – | Cube lifted over 7 mm | One prepared stroke, or many corrections | `align_blocks_tri_plane` |
| `classify_objects_by_language` | Three named categories in the left, middle and right basket; home | 10, 40 | – | The sentence is a lookup table: one basket per object | `classify_objects_by_language_rules` |
| `general_pickup` | The named object lifted 10 cm, nothing else lifted | – | – | The target is always free to grasp | `general_pickup_buried_target` |
| `pick_from_conveyor_by_image` | The pictured object inside the basket, basket raised 8 cm | – | – | One photo, one matching object | `pick_from_conveyor_by_image_priorities` |
| `pour_by_language` | Three bottles poured into their bowls in the spoken order; home | 20, 50 | A later bowl filled before an earlier one | Every bottle is emptied: quantity is never a question | `pour_by_language_recipe` |
| `solve_equation` | The missing tile on the answer pad within 1.8 cm and 45°; home | – | – | One blank, one correct tile | `solve_equation_many_solutions` |
| `stack_blocks_by_language` | Three blocks stacked in the spoken order within 1.75 cm; home | 20 (first two) | – | The sentence is the plan | `stack_blocks_by_language_blocksworld` |
| `store_tools_in_toolbox` | Four tools seated in their recesses, below the rim; home | 25, 50, 75 | – | Four independent placements of tools that lie apart | `store_tools_in_toolbox_untangle` |

## 5. What the review asks of the next generation

Each finding maps to a property the new tasks and their evaluation must have.

| Finding | Requirement | Where it is met |
| :-- | :-- | :-- |
| F1, F2 | Score the trajectory, not only its end | Staging metrics sampled at events; the five SCOPE axes |
| F3 | Continuous residuals instead of thresholds | `residual`, `target` and `level` metrics with a tolerance and a scale |
| F4 | Every task contains a decision with a computable optimum | 19 decision oracles; regret against the optimum on the plan axis |
| F5 | Violations cost in proportion to how long they last | Process rules with a time budget and a grace period |
| F6 | Scenes with more than one work surface | The *lift* operator: stands, boards, trays and shelves already in the asset set |
| F7 | Two-arm coordination is measured | `overlap` metrics, hand-choice oracles, relay and schedule oracles |
| F8 | Effort is measured against a lower bound | `path_ratio`, `count_ratio`, `time_ratio`, `excess` |
| F9 | Returning home is one graded component | `arms_home` as an outcome metric and a success condition, no longer the only gate |
| F10 | Process criteria are computed, not judged from frames | Signals over poses, contacts, joints and task channels |
| F11 | The score is also a reward | Running metric series whose increments sum to the final score |

The framework is described in [02_scope_framework.md](02_scope_framework.md), the tasks in
[03_task_catalog.md](03_task_catalog.md).
