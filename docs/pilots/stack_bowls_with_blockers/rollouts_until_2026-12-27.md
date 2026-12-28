# stack_bowls_with_blockers: rollouts

Recorded in Isaac Sim 6.1 with the scripts in `task/RoboDojo/next_gen/pilots/acts/stack_bowls_with_blockers.py`. The
scripts read the poses of the things from the simulator, which a policy cannot do: a rollout shows that an execution is
possible and what it scores, not that it is easy to see. "Designed" is the score of the same execution on paper, on the
same scene. "Original check" is RoboDojo's weaker look at the final scene. A command lasts 0.04 s. The head camera's
videos are in `rollouts/`, at three times the real speed.

<!-- rollouts: begin -->
| Execution | Seed | Designed | In the simulator | Axes | Original check | Commands | Note |
| :-- | --: | :-- | :-- | :-- | --: | --: | :-- |
| `empties_sorts_nests` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 753 |  |
| `empties_sorts_nests` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 754 |  |
| `empties_sorts_nests` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 803 |  |
| `other_doll_first` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 767 |  |
| `other_doll_first` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 773 |  |
| `other_doll_first` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 824 |  |
| `finds_its_mat_taken` | 0 | pass 98 | pass 98 | S100 C100 O100 P100 E83 | 100 | 951 |  |
| `finds_its_mat_taken` | 1 | pass 98 | pass 98 | S100 C100 O100 P100 E83 | 100 | 918 |  |
| `finds_its_mat_taken` | 2 | pass 98 | pass 98 | S100 C100 O100 P100 E83 | 100 | 920 |  |
| `nests_first` | 0 | pass 96 | pass 96 | S100 C100 O100 P100 E71 | 100 | 1213 |  |
| `nests_first` | 1 | pass 96 | pass 96 | S100 C100 O100 P100 E71 | 100 | 1026 |  |
| `nests_first` | 2 | pass 96 | pass 96 | S100 C100 O100 P100 E71 | 100 | 1052 |  |
| `turns_the_row_round` | 0 | pass 96 | pass 94 | S100 C100 O100 P100 E62 | 100 | 1261 |  |
| `turns_the_row_round` | 1 | pass 96 | pass 96 | S100 C100 O100 P100 E71 | 100 | 1086 |  |
| `turns_the_row_round` | 2 | pass 96 | pass 94 | S100 C100 O100 P100 E62 | 100 | 1252 |  |
| `fills_free_mats` | 0 | fail 64 | fail 64 | S100 C50 O75 P33 E50 | 100 | 639 |  |
| `fills_free_mats` | 1 | fail 64 | fail 64 | S100 C50 O75 P33 E50 | 100 | 704 |  |
| `fills_free_mats` | 2 | fail 64 | fail 64 | S100 C50 O75 P33 E50 | 100 | 811 |  |
| `nearest_free_mats` | 0 | fail 58 | fail 58 | S100 C50 O75 P0 E50 | 100 | 735 |  |
| `nearest_free_mats` | 1 | fail 58 | fail 58 | S100 C50 O75 P0 E50 | 100 | 689 |  |
| `nearest_free_mats` | 2 | fail 64 | fail 64 | S100 C50 O75 P33 E50 | 100 | 811 |  |
| `stacks_on_the_dolls` | 0 | fail 0 | fail 0 | S0 C0 O0 P0 E0 | 0 | 399 |  |
| `stacks_on_the_dolls` | 1 | fail 0 | fail 4 | S0 C0 O0 P0 E25 | 0 | 414 |  |
| `stacks_on_the_dolls` | 2 | fail 0 | fail 0 | S0 C0 O0 P0 E0 | 100 | 374 |  |
| `dolls_put_aside` | 0 | fail 48 | fail 48 | S100 C50 O50 P0 E50 | 100 | 795 |  |
| `dolls_put_aside` | 1 | fail 48 | fail 48 | S100 C50 O50 P0 E50 | 100 | 612 |  |
| `dolls_put_aside` | 2 | fail 48 | fail 48 | S100 C50 O50 P0 E50 | 100 | 654 |  |
| `leaves_a_doll_lying` | 0 | fail 76 | fail 70 | S100 C0 O75 P67 E75 | 100 | 842 | differs |
| `leaves_a_doll_lying` | 1 | fail 76 | fail 76 | S100 C0 O75 P100 E75 | 100 | 894 |  |
| `leaves_a_doll_lying` | 2 | fail 76 | fail 76 | S100 C0 O75 P100 E75 | 100 | 921 |  |

Fewer than three rollouts: `slides_the_doll_up` (0), `drags_small_bowl_nearer` (0), `small_bowl_first` (0), `sorts_again_low` (0), `knocks_a_doll_over` (0).
<!-- rollouts: end -->

All films are from 26 December, on the scenes that were drawn that day.

## Confirmed in the simulator

- The reference passes with 100, with either doll first. Without cameras it also passed on ten more scenes, seeds 3 to 12,
  each time with 100.
- Taking detours (setting a doll down on the way, nesting first, turning the row round) passes with 94 to 98.
- Filling the two free mats fails with 57 to 64 points although the original check accepts it with 100, and so does
  leaving the dolls on the table, with 47.5.
- All 50 scenes come to rest as drawn (`design_until_2026-12-27.md`).

## Different from what was designed

- `stacks_on_the_dolls`: on paper the bowls stay stacked on the dolls. In the simulator the stack toppled on seeds 0 and
  1. On seed 2 it stayed up, crooked, with both dolls lying inside, and the original check gives it 100. KATA gives 0 to 4
  each time.
- `leaves_a_doll_lying`, seed 0: the doll that is tipped over rolls off its mat, on seeds 1 and 2 it stays on it. So one
  of the three dolls no longer lies where it belongs, and the plan gets 67 instead of 100. It fails either way.

## Corrected in the scripts

- `nests_first`, seed 2: the hand grazed the doll on the next mat while it set down the one for the outer mat (58.7
  points). It sets that doll down first now, and all three films pass with 95.7.
- `leaves_a_doll_lying`, seed 0: the script had chosen a doll that no hand could reach, and stopped. It takes one within
  reach now.
- Before 26 December: the hand opened to 35 mm when it let go of a nested bowl, which once flung the small bowl out. It
  opens to 16 mm. And the wrist turned full circle with a bowl in the hand on one scene.

## Not confirmed

- `slides_the_doll_up`, `drags_small_bowl_nearer`, `small_bowl_first`, `sorts_again_low` and `knocks_a_doll_over` exist on
  paper only; no robot script plays them.
- Whether a policy can order the dolls by height in the pictures.
