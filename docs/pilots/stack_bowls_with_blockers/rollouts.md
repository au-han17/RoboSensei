# stack_bowls_with_blockers: rollouts

**Out of date:** recorded before 26 December, when the scenes were drawn again. New rollouts are being recorded.

Recorded in Isaac Sim 6.1 with the scripts in `task/RoboDojo/next_gen/pilots/acts/stack_bowls_with_blockers.py`. The
scripts read the poses of the things from the simulator, which a policy cannot do: a rollout shows that an execution is
possible and what it scores, not that it is easy to see. "Designed" is the score of the same execution on paper, on the
same scene. "Original check" is RoboDojo's weaker look at the final scene. A command lasts 0.04 s. The head camera's
videos are in `rollouts/`, at three times the real speed.

<!-- rollouts: begin -->
| Execution | Seed | Designed | In the simulator | Axes | Original check | Commands | Note |
| :-- | --: | :-- | :-- | :-- | --: | --: | :-- |
| `empties_sorts_nests` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 784 |  |
| `empties_sorts_nests` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 977 |  |
| `empties_sorts_nests` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 755 |  |
| `other_doll_first` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 808 |  |
| `other_doll_first` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 967 |  |
| `other_doll_first` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 891 |  |
| `finds_its_mat_taken` | 0 | pass 98 | pass 98 | S100 C100 O100 P100 E83 | 100 | 944 |  |
| `finds_its_mat_taken` | 1 | pass 98 | pass 98 | S100 C100 O100 P100 E83 | 100 | 1107 |  |
| `finds_its_mat_taken` | 2 | pass 98 | pass 98 | S100 C100 O100 P100 E83 | 100 | 1025 |  |
| `nests_first` | 0 | pass 96 | pass 96 | S100 C100 O100 P100 E71 | 100 | 1056 |  |
| `nests_first` | 1 | pass 96 | pass 96 | S100 C100 O100 P100 E71 | 100 | 1275 |  |
| `nests_first` | 2 | pass 96 | pass 96 | S100 C100 O100 P100 E71 | 100 | 1233 |  |
| `turns_the_row_round` | 0 | pass 98 | pass 98 | S100 C100 O100 P100 E83 | 100 | 995 |  |
| `turns_the_row_round` | 1 | pass 98 | pass 98 | S100 C100 O100 P100 E83 | 100 | 1014 |  |
| `turns_the_row_round` | 2 | pass 96 | pass 94 | S100 C100 O100 P100 E62 | 100 | 1306 |  |
| `fills_free_mats` | 0 | fail 64 | fail 64 | S100 C50 O75 P33 E50 | 100 | 692 |  |
| `fills_free_mats` | 1 | fail 64 | fail 64 | S100 C50 O75 P33 E50 | 100 | 841 |  |
| `fills_free_mats` | 2 | fail 64 | fail 64 | S100 C50 O75 P33 E50 | 100 | 726 |  |
| `nearest_free_mats` | 0 | fail 64 | fail 64 | S100 C50 O75 P33 E50 | 100 | 702 |  |
| `nearest_free_mats` | 1 | fail 64 | fail 64 | S100 C50 O75 P33 E50 | 100 | 841 |  |
| `nearest_free_mats` | 2 | fail 58 | fail 58 | S100 C50 O75 P0 E50 | 100 | 803 |  |
| `stacks_on_the_dolls` | 0 | fail 0 | fail 0 | S0 C0 O0 P0 E0 | 0 | 359 |  |
| `stacks_on_the_dolls` | 1 | fail 0 | fail 0 | S0 C0 O0 P0 E0 | 0 | 441 |  |
| `stacks_on_the_dolls` | 2 | fail 0 | fail 4 | S0 C0 O0 P0 E25 | 0 | 576 |  |
| `dolls_put_aside` | 0 | fail 48 | fail 48 | S100 C50 O50 P0 E50 | 100 | 674 |  |
| `dolls_put_aside` | 1 | fail 48 | fail 48 | S100 C50 O50 P0 E50 | 100 | 838 |  |
| `dolls_put_aside` | 2 | fail 48 | fail 48 | S100 C50 O50 P0 E50 | 100 | 829 |  |
| `leaves_a_doll_lying` | 0 | fail 76 | fail 76 | S100 C0 O75 P100 E75 | 100 | 912 |  |
| `leaves_a_doll_lying` | 1 | fail 76 | fail 76 | S100 C0 O75 P100 E75 | 100 | 1122 |  |
| `leaves_a_doll_lying` | 2 | fail 76 | fail 76 | S100 C0 O75 P100 E75 | 100 | 958 |  |

Fewer than three rollouts: `slides_the_doll_up` (0), `drags_small_bowl_nearer` (0), `small_bowl_first` (0), `sorts_again_low` (0), `knocks_a_doll_over` (0).
<!-- rollouts: end -->

## Confirmed in the simulator

- The reference passes with 100, with either doll first. Without cameras it did so on 20 of 20 seeds, once
  the scenes were corrected: before that, seed 14 was rejected at the reset because a doll tipped over by itself, and on
  seed 18 the wrist turned full circle with a bowl in the hand (70 and 65 points).
- Taking detours (setting a doll down on the way, nesting first, turning the row round) passes with 94 to 98.
- Filling the two free mats fails with 57 to 64 points although the original check accepts it with 100, and so does
  leaving the dolls on the table, with 47.5.

## Different from what was designed

- `stacks_on_the_dolls`: on paper the bowls stay stacked on the dolls, in the simulator they topple. KATA gives 0 either
  way; the original check would accept the stack on paper and refuses what is left of it in the simulator.
- `leaves_a_doll_lying` was first recorded under the name `knocks_a_doll_over`, which stands the doll up again on paper.
  The robot leaves it lying, and still got full marks for the row. The rule was made stricter (`design.md`), and the
  script on paper was written afterwards.
- The first films had the hand open to 35 mm when it let go of a nested bowl. That lifted the nest by 1 to 4 mm and once
  flung the small bowl out (`finds_its_mat_taken`, seed 2: 74 points instead of 97.5). It opens to 16 mm now.
- All films were recorded again on 25 December, with the dolls that no longer start inside the wall of their bowl
  (`design.md`). No score changed by more than 4 points against the films before.

## Not confirmed

- `slides_the_doll_up`, `drags_small_bowl_nearer`, `small_bowl_first`, `sorts_again_low` and `knocks_a_doll_over` exist on
  paper only; no robot script plays them.
- Whether a policy can order the dolls by height in the pictures.
