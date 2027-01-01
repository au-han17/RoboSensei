# stack_bowls_with_blockers: rollouts

Recorded in Isaac Sim 6.1 on 1 and 2 January 2027 with the scripts in `task/RoboDojo/next_gen/pilots/acts/stack_bowls_with_blockers.py`, on the
saved scenes. The scripts read the poses of the objects from the simulator, which a policy cannot do: a rollout shows that an execution is possible
and what it scores, not that it is easy to see. "Designed" is the score of the same execution on paper, on the same scene. "Original check" is
RoboDojo's weaker look at the final scene. A command lasts 0.04 s. The head camera's videos are in `rollouts/`, at three times the real speed. What
was recorded with the designs before is in `rollouts_until_2026-12-30.md` and `rollouts_until_2026-12-27.md`.

<!-- rollouts: begin -->
| Execution | Scene | Designed | In the simulator | Points in percent | Original check | Commands | Note |
| :-- | --: | :-- | :-- | :-- | --: | --: | :-- |
| `empties_sorts_stacks` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1115 |  |
| `empties_sorts_stacks` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1505 |  |
| `empties_sorts_stacks` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1100 |  |
| `empties_sorts_stacks` | 3 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1017 |  |
| `empties_sorts_stacks` | 4 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1382 |  |
| `empties_sorts_stacks` | 5 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1116 |  |
| `empties_sorts_stacks` | 6 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1206 |  |
| `empties_sorts_stacks` | 7 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1368 |  |
| `empties_sorts_stacks` | 8 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 976 |  |
| `empties_sorts_stacks` | 9 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1360 |  |
| `dolls_of_the_bowls_first` | 3 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1010 |  |
| `one_at_a_time` | 3 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1245 |  |
| `in_the_air` | 3 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1266 |  |
| `small_into_the_big_one_first` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1139 |  |
| `both_nested_between` | 9 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1455 |  |
| `turns_the_row_round` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1105 |  |
| `dolls_on_the_table_first` | 6 | pass 98 | pass 98 | S100 C100 O100 P100 E88 | 100 | 1581 |  |
| `fills_mats_then_sorts` | 2 | pass 98 | pass 98 | S100 C100 O100 P100 E88 | 100 | 1437 |  |
| `sees_the_doll_too_late` | 0 | pass 83 | pass 83 | S0 C100 O100 P100 E88 | 100 | 1437 |  |
| `knocks_a_doll_over` | 4 | pass 90 | pass 90 | S100 C0 O100 P100 E100 | 100 | 1676 |  |
| `takes_it_with_the_doll_there` | 4 | pass 90 | pass 90 | S100 C0 O100 P100 E100 | 100 | 1566 |  |
| `moves_the_big_bowl` | 6 | pass 96 | pass 96 | S100 C100 O100 P100 E74 | 100 | 1366 |  |
| `moves_it_and_the_stack_back` | 8 | pass 95 | pass 96 | S100 C100 O100 P100 E76 | 100 | 1367 |  |
| `big_bowl_goes_away_and_comes_back` | 1 | pass 93 | pass 94 | S100 C100 O100 P100 E61 | 100 | 2213 |  |
| `nudges_the_big_bowl` | 5 | pass 99 | pass 99 | S100 C100 O100 P100 E94 | 100 | 1195 |  |
| `shoves_the_big_bowl` | 0 | pass 98 | pass 97 | S100 C100 O100 P100 E79 | 100 | 1250 |  |
| `lifts_the_big_bowl` | 5 | pass 96 | pass 96 | S100 C100 O100 P100 E76 | 100 | 1245 |  |
| `onto_the_medium_one` | 7 | pass 97 | pass 97 | S100 C100 O100 P100 E78 | 100 | 1572 |  |
| `big_one_in_the_middle_of_it` | 8 | pass 98 | pass 98 | S100 C100 O100 P100 E84 | 100 | 1216 |  |
| `fills_free_mats` | 6 | fail 40 | fail 40 | S100 C100 O100 P0 E100 | 100 | 880 |  |
| `doll_only_put_aside` | 7 | fail 48 | fail 48 | S100 C100 O83 P75 E100 | 100 | 1385 |  |
| `falls_short` | 8 | fail 50 | fail 50 | S100 C100 O75 P100 E100 | 0 | 1076 |  |
| `leaves_the_bowls` | 0 | fail 40 | fail 40 | S100 C100 O50 P100 E100 | 0 | 650 |  |
| `leaves_dolls_on_the_table` | 1 | fail 20 | fail 20 | S100 C100 O50 P0 E100 | 100 | 1219 |  |
| `stacks_on_the_dolls` | 7 | fail 0 | fail 0 | S0 C0 O0 P0 E100 | 0 | 652 |  |
| `leaves_a_doll_lying` | 9 | fail 48 | fail 48 | S100 C0 O83 P75 E100 | 100 | 1496 |  |
| `one_hand_stays_out` | 5 | fail 56 | fail 56 | S100 C100 O90 P100 E100 | 0 | 1084 |  |

Of the executions that the robot can carry out, fewer than three rollouts: `dolls_of_the_bowls_first` (1), `one_at_a_time` (1), `in_the_air` (1), `small_into_the_big_one_first` (1), `both_nested_between` (1), `turns_the_row_round` (1), `dolls_on_the_table_first` (1), `fills_mats_then_sorts` (1), `sees_the_doll_too_late` (1), `knocks_a_doll_over` (1), `takes_it_with_the_doll_there` (1), `moves_the_big_bowl` (1), `moves_it_and_the_stack_back` (1), `big_bowl_goes_away_and_comes_back` (1), `nudges_the_big_bowl` (1), `shoves_the_big_bowl` (1), `lifts_the_big_bowl` (1), `onto_the_medium_one` (1), `big_one_in_the_middle_of_it` (1), `fills_free_mats` (1), `doll_only_put_aside` (1), `falls_short` (1), `leaves_the_bowls` (1), `leaves_dolls_on_the_table` (1), `stacks_on_the_dolls` (1), `leaves_a_doll_lying` (1), `one_hand_stays_out` (1).
<!-- rollouts: end -->

## What the films show

- **The intended way passes with 100 points in ten of ten scenes,** in 39 to 60 s of robot time. Six other right ways score 100 as well, filmed in one scene each. Two that handle the dolls twice, over the table or over the wrong mats, get 98.
- **Moving the big bowl never gets 100.** Shoved by 4 cm it costs about one point, by 9 cm three, carried off it costs four to six. In the intended way it moves by 0.9 cm at most, 2 cm are free.
- **A tidy row in the wrong order fails** (`fills_free_mats`, 40 points), although all bowls are stacked and every doll stands on a mat. RoboDojo's own check passes it.
- **Who lets a bowl go on top of a doll** has to take it off again and loses the 15 points for Staging (`sees_the_doll_too_late`, 83 points).
- **A doll that falls over on the way** costs the 10 points for Care, and the run still passes when the doll stands in the right place at the end.
