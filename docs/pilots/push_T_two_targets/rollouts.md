# push_T_two_targets: rollouts

Recorded in Isaac Sim 6.1 on 1 and 2 January 2027 with the scripts in `task/RoboDojo/next_gen/pilots/acts/push_T_two_targets.py`, on the
saved scenes. The scripts read the poses of the objects from the simulator, which a policy cannot do: a rollout shows that an execution
is possible and what it scores, not that it is easy to see. "Designed" is the score of the same execution on paper, on the same scene.
"Right deal" tells whether every block lies on the shape that is its own, "Each within 7 mm and 7°" what the limit of RoboDojo's push_T would
have said about that, and "First try" how many of the ten points for tries were left. "Original check" is RoboDojo's own look at the final scene.
A command lasts 0.04 s. The head camera's videos are in `rollouts/`, at three times the real speed. What was recorded with the designs before
is in `rollouts_until_2026-12-30.md` and `rollouts_until_2026-12-27.md`.

<!-- rollouts: begin -->
| Execution | Scene | Designed | In the simulator | Right deal | Each within 7 mm and 7° | First try | Points in percent | Original check | Commands | Note |
| :-- | --: | :-- | :-- | :-- | :-- | :-- | :-- | --: | --: | :-- |
| `best_deal` | 0 | pass 100 | pass 100 | yes | yes | 10 of 10 | S100 C100 O100 P100 E100 | 100 | 452 |  |
| `best_deal` | 1 | pass 100 | pass 100 | yes | yes | 10 of 10 | S100 C100 O100 P100 E100 | 100 | 648 |  |
| `best_deal` | 2 | pass 100 | pass 100 | yes | yes | 10 of 10 | S100 C100 O100 P100 E100 | 100 | 661 |  |
| `best_deal` | 3 | pass 100 | pass 100 | yes | yes | 10 of 10 | S100 C100 O100 P100 E100 | 100 | 446 |  |
| `best_deal` | 4 | pass 100 | pass 100 | yes | yes | 10 of 10 | S100 C100 O100 P100 E100 | 100 | 500 |  |
| `best_deal` | 5 | pass 100 | pass 100 | yes | yes | 10 of 10 | S100 C100 O100 P100 E100 | 100 | 671 |  |
| `best_deal` | 6 | pass 100 | pass 100 | yes | yes | 10 of 10 | S100 C100 O100 P100 E100 | 100 | 631 |  |
| `best_deal` | 7 | pass 100 | pass 100 | yes | yes | 10 of 10 | S100 C100 O100 P100 E100 | 100 | 405 |  |
| `best_deal` | 8 | pass 100 | pass 100 | yes | yes | 10 of 10 | S100 C100 O100 P100 E100 | 100 | 441 |  |
| `best_deal` | 9 | pass 100 | pass 100 | yes | yes | 10 of 10 | S100 C100 O100 P100 E100 | 100 | 450 |  |
| `leaning_hand` | 1 | pass 100 | pass 100 | yes | yes | 10 of 10 | S100 C100 O100 P100 E100 | 100 | 742 |  |
| `turns_before_the_way` | 2 | pass 100 | pass 100 | yes | yes | 10 of 10 | S100 C100 O100 P100 E100 | 100 | 739 |  |
| `turns_on_the_red` | 4 | pass 100 | pass 100 | yes | yes | 10 of 10 | S100 C100 O100 P100 E100 | 100 | 590 |  |
| `in_short_moves` | 0 | pass 100 | pass 100 | yes | yes | 10 of 10 | S100 C100 O100 P100 E100 | 100 | 892 |  |
| `round_another_block` | 10 | pass 96 | pass 96 | yes | yes | 10 of 10 | S100 C100 O100 P100 E73 | 100 | 1765 |  |
| `round_another_block` | 12 | pass 100 | pass 100 | yes | yes | 10 of 10 | S100 C100 O100 P100 E100 | 100 | 1911 |  |
| `big_one_with_closed_fingers` | 7 | pass 100 | pass 100 | yes | yes | 10 of 10 | S100 C100 O100 P100 E100 | 100 | 1518 |  |
| `half_way_first` | 6 | pass 100 | pass 100 | yes | no | 10 of 10 | S100 C100 O100 P100 E100 | 0 | 748 |  |
| `looks_then_nudges` | 5 | pass 100 | pass 100 | yes | yes | 10 of 10 | S100 C100 O100 P100 E100 | 100 | 828 |  |
| `lifts_a_little_to_set_right` | 4 | pass 100 | pass 100 | yes | yes | 10 of 10 | S100 C100 O100 P100 E100 | 100 | 641 |  |
| `all_a_little_off` | 3 | pass 100 | pass 100 | yes | yes | 10 of 10 | S100 C100 O100 P100 E100 | 100 | 446 |  |
| `one_wrong_at_first` | 4 | pass 97 | pass 97 | yes | yes | 8 of 10 | S80 C100 O100 P100 E100 | 100 | 804 |  |
| `two_swapped_then_put_right` | 3 | pass 90 | pass 90 | yes | yes | 6 of 10 | S60 C100 O100 P100 E74 | 100 | 965 |  |
| `all_wrong_then_put_right` | 0 | pass 85 | pass 85 | yes | yes | 4 of 10 | S40 C100 O100 P100 E61 | 100 | 1140 |  |
| `every_block_on_every_shape` | 6 | pass 80 | pass 80 | yes | no | 0 of 10 | S0 C100 O100 P100 E66 | 100 | 1651 |  |
| `shoves_a_laid_one_and_repairs` | 0 | pass 97 | pass 95 | yes | yes | 10 of 10 | S100 C74 O100 P100 E83 | 100 | 884 |  |
| `shoves_a_laid_one_and_repairs` | 8 | pass 96 | pass 99 | yes | yes | 10 of 10 | S100 C96 O100 P100 E94 | 100 | 826 |  |
| `next_best_deal` | 0 | fail 40 | fail 40 | no | no | right answer not found, 0 more tries | S100 C100 O99 P0 E87 | 100 | 699 |  |
| `next_best_deal` | 3 | fail 40 | fail 40 | no | no | right answer not found, 0 more tries | S100 C100 O99 P0 E100 | 100 | 484 |  |
| `worst_deal` | 7 | fail 24 | fail 24 | no | no | right answer not found, 0 more tries | S100 C100 O60 P0 E92 | 100 | 754 |  |
| `biggest_on_biggest` | 1 | fail 37 | fail 37 | no | no | right answer not found, 0 more tries | S100 C100 O92 P0 E100 | 100 | 647 |  |
| `biggest_on_biggest` | 6 | fail 38 | fail 38 | no | no | right answer not found, 0 more tries | S100 C100 O94 P0 E100 | 100 | 466 |  |
| `longest_on_longest` | 4 | fail 40 | fail 39 | no | no | right answer not found, 0 more tries | S100 C100 O99 P0 E100 | 100 | 746 |  |
| `thickest_on_thickest` | 22 | fail 40 | fail 39 | no | no | right answer not found, 0 more tries | S100 C100 O98 P0 E100 | 100 | 629 |  |
| `best_single_fit_first` | 9 | fail 40 | fail 39 | no | no | right answer not found, 0 more tries | S100 C100 O98 P0 E100 | 100 | 452 |  |
| `bars_on_the_bars` | 7 | fail 50 | fail 50 | yes | no | 10 of 10 | S100 C100 O76 P100 E100 | 0 | 413 |  |
| `all_5_mm_off` | 8 | fail 51 | fail 51 | yes | yes | 10 of 10 | S100 C100 O78 P100 E100 | 100 | 441 |  |
| `all_9_mm_off` | 8 | fail 37 | fail 37 | yes | no | 10 of 10 | S100 C100 O42 P100 E100 | 0 | 442 |  |
| `one_carried` | 5 | fail 47 | fail 47 | yes | yes | 10 of 10 | S100 C100 O67 P100 E100 | 0 | 656 |  |
| `all_carried` | 0 | fail 20 | fail 20 | yes | yes | 10 of 10 | S100 C100 O0 P100 E100 | 0 | 457 |  |
| `all_carried_low` | 1 | fail 20 | fail 20 | yes | yes | 10 of 10 | S100 C100 O0 P100 E100 | 100 | 672 |  |
| `set_down_beside_then_pushed` | 9 | fail 47 | fail 47 | yes | yes | 10 of 10 | S100 C100 O67 P100 E100 | 0 | 570 |  |
| `one_shape_left_empty` | 5 | fail 27 | fail 27 | no | no | right answer not found, 0 more tries | S100 C100 O67 P0 E100 | 0 | 492 |  |
| `laid_one_shoved_and_left` | 8 | fail 47 | fail 27 | no | no | right answer not found, 0 more tries | S100 C78 O67 P0 E97 | 0 | 749 | differs |
| `hand_stays_over_the_table` | 9 | fail 56 | fail 56 | yes | yes | 10 of 10 | S100 C100 O90 P100 E100 | 0 | 491 |  |
| `stacked` | 9 | fail 3 | fail 2 | no | no | right answer not found, 0 more tries | S100 C85 O5 P0 E100 | 0 | 497 |  |

Of the executions that the robot can carry out, fewer than three rollouts: `leaning_hand` (1), `turns_before_the_way` (1), `turns_on_the_red` (1), `in_short_moves` (1), `round_another_block` (2), `big_one_with_closed_fingers` (1), `half_way_first` (1), `looks_then_nudges` (1), `lifts_a_little_to_set_right` (1), `all_a_little_off` (1), `one_wrong_at_first` (1), `two_swapped_then_put_right` (1), `all_wrong_then_put_right` (1), `every_block_on_every_shape` (1), `shoves_a_laid_one_and_repairs` (2), `next_best_deal` (2), `worst_deal` (1), `biggest_on_biggest` (2), `longest_on_longest` (1), `thickest_on_thickest` (1), `best_single_fit_first` (1), `bars_on_the_bars` (1), `all_5_mm_off` (1), `all_9_mm_off` (1), `one_carried` (1), `all_carried` (1), `all_carried_low` (1), `set_down_beside_then_pushed` (1), `one_shape_left_empty` (1), `laid_one_shoved_and_left` (1), `hand_stays_over_the_table` (1), `stacked` (1).
<!-- rollouts: end -->

What the table does not say:

- **The intended way.** Every block ends within 0.8 mm and 0.2° of its best place. A run takes 16 to 27 s of robot time, and 1.2 to 3 minutes of real time with ten scenes side by side.
- **A hand that brushes a laid block costs nothing.** In two films of scene 6 a hand touches the small block, which already lies on its shape: in `half_way_first` the right hand, while it slides another block past it, in
  `every_block_on_every_shape` the left hand, while it reaches for the next one. The block ends 7 mm off, in the first film also turned by 17°. That is still less unmatched than any other deal could leave. C counts only what another block
  shoves; charged for the hand as well, it would be half a point.
- **An arm beside its own base counts as retracted.** In scene 9 the hand that stays out costs the pass, as designed. In scene 2 the same script got 100 points, because there the last shape lies right beside the arm's base, lower and further back than
  where the hand starts. That is so in 4 of the 50 saved scenes (2, 28, 31, 34).
- **A laid block that is shoved and left** gets 27 where 47 was designed. On paper it goes 3 cm straight to the right and still covers a third of its shape; in the simulator the other block takes it 3.5 cm along its own way, and it covers
  less than that. Over all scenes the design has 27 to 47 points for this.
- **C is coarse.** A block goes 5 to 8 mm in one step of the recording. The same shove in scene 8 cost 22% of C in one film and 4% in the other, which is 2 points and nothing.
- **Stacking.** The arms can only hold the upper two blocks by the bar there, so these hang down in the fingers, by 57° and 36°, and shove the one at the bottom by 1 cm. That costs a little of C.

Runs without films, on the same scenes:

| Execution | Scenes | In the simulator |
| :-- | :-- | :-- |
| the intended one through the tools that the tested models get | 0 to 9, 15, 20, 22, 30, 39, 46 | 100 points each, 71 to 108 calls, 32 to 56 s of robot time |
| a careful program with these tools that reads places 1.5 mm and 1.5° wrong (standard deviation), gives its hands rounded numbers and looks after every push | 0 to 9, two of them (2 and 4) as they were before the last review round | 9 of 10 pass; once 59.4 points with the right deal, too much left unmatched |
| in short moves with a look after each, `in_short_moves` | 1, 3, 5, 9 | 100 points each, no try too many |
| the big block with closed fingers, `big_one_with_closed_fingers` | 8 | 100 points |
| round another block, `round_another_block` | 11, 47 | 94.9 and 100 points, before the plate under the head camera became an obstacle for the scripts |
| one block carried, `one_carried` | 3 | 46.7 points, fail |

Mended because of what the simulator showed: a detour over the black plate under the head camera lifted the block in the fingers (the scripts keep away from the plate now); a block that was carried by the end of its stem hung down and swept another one away
(it is held at the middle of its mass now, wherever the arm can reach its goal that way); a laid block was shoved by a finger and not by the other block (the bar goes ahead now, and the hand holds the stem).
