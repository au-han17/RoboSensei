# push_T_two_targets: rollouts

Recorded in Isaac Sim 6.1 on 29 December 2026 with the scripts in `task/RoboDojo/next_gen/pilots/acts/push_T_two_targets.py`,
on the scenes as they are after the last review round. The scripts read the poses of the objects from the simulator, which a
policy cannot do: a rollout shows that an execution is possible and what it scores, not that it is easy to see. "Designed" is
the score of the same execution on paper, on the same scene. "Original check" is RoboDojo's weaker look at the final scene. A
command lasts 0.04 s. The head camera's videos are in `rollouts_until_2026-12-30/`, at three times the real speed. What was recorded with the
designs before the notes of 28 December is in `rollouts_until_2026-12-27.md`.

<!-- rollouts: begin -->
| Execution | Scene | Designed | In the simulator | Points in percent | Original check | Commands | Note |
| :-- | --: | :-- | :-- | :-- | --: | --: | :-- |
| `best_pair` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 298 |  |
| `best_pair` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 307 |  |
| `best_pair` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 501 |  |
| `best_pair` | 3 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 319 |  |
| `best_pair` | 5 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 273 |  |
| `best_pair` | 8 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 497 |  |
| `best_pair` | 10 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 273 |  |
| `leaning_hand` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 286 |  |
| `leaning_hand` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 323 |  |
| `leaning_hand` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 522 |  |
| `turns_before_the_way` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 358 |  |
| `turns_before_the_way` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 356 |  |
| `turns_before_the_way` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 566 |  |
| `turns_on_the_red` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 358 |  |
| `turns_on_the_red` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 356 |  |
| `turns_on_the_red` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 553 |  |
| `aside_first` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 412 |  |
| `aside_first` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 643 |  |
| `aside_first` | 6 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 481 |  |
| `looks_then_nudges` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 451 |  |
| `looks_then_nudges` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 453 |  |
| `looks_then_nudges` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 633 |  |
| `corrects_itself` | 1 | pass 95 | pass 95 | S100 C100 O100 P100 E65 | 100 | 771 |  |
| `corrects_itself` | 3 | pass 99 | pass 99 | S100 C100 O100 P100 E94 | 100 | 734 |  |
| `corrects_itself` | 6 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 822 |  |
| `shoves_it_off` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 0 | 298 |  |
| `shoves_it_off` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 319 |  |
| `shoves_it_off` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 499 |  |
| `covers_the_rest` | 8 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 622 |  |
| `covers_the_rest` | 10 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 423 |  |
| `covers_the_rest` | 24 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 483 |  |
| `other_three_as_good` | 4 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 0 | 810 |  |
| `other_three_as_good` | 12 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 0 | 860 |  |
| `other_three_as_good` | 17 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 0 | 901 |  |
| `other_three_too_much` | 0 | fail 38 | fail 37 | S100 C100 O94 P0 E100 | 0 | 859 |  |
| `other_three_too_much` | 1 | fail 13 | fail 13 | S100 C100 O32 P0 E100 | 100 | 739 |  |
| `other_three_too_much` | 9 | fail 40 | fail 40 | S100 C100 O99 P0 E100 | 100 | 782 |  |
| `three_mm_off` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 298 |  |
| `three_mm_off` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 312 |  |
| `three_mm_off` | 3 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 318 |  |
| `a_little_off` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 298 |  |
| `a_little_off` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 312 |  |
| `a_little_off` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 501 |  |
| `askew` | 0 | fail 49 | fail 49 | S100 C100 O73 P100 E100 | 0 | 297 |  |
| `askew` | 1 | fail 40 | fail 40 | S100 C100 O50 P100 E100 | 0 | 319 |  |
| `askew` | 2 | fail 47 | fail 47 | S100 C100 O69 P100 E100 | 0 | 497 |  |
| `askew` | 3 | fail 49 | fail 49 | S100 C100 O72 P100 E100 | 0 | 319 |  |
| `leaves_the_one_that_lies_there` | 1 | fail 27 | fail 27 | S100 C100 O67 P0 E100 | 100 | 304 |  |
| `leaves_the_one_that_lies_there` | 2 | fail 38 | fail 38 | S100 C100 O96 P0 E100 | 100 | 298 |  |
| `leaves_the_one_that_lies_there` | 3 | fail 38 | fail 38 | S100 C100 O96 P0 E100 | 100 | 266 |  |
| `like_to_like` | 3 | fail 38 | fail 38 | S100 C100 O96 P0 E100 | 100 | 266 |  |
| `like_to_like` | 6 | fail 37 | fail 37 | S100 C100 O92 P0 E100 | 100 | 275 |  |
| `like_to_like` | 8 | fail 39 | fail 39 | S100 C100 O99 P0 E100 | 100 | 356 |  |
| `swapped_if_alike` | 5 | fail 38 | fail 38 | S100 C100 O96 P0 E98 | 100 | 427 |  |
| `swapped_if_alike` | 10 | fail 38 | fail 38 | S100 C100 O95 P0 E100 | 100 | 297 |  |
| `swapped_if_alike` | 23 | fail 39 | fail 39 | S100 C100 O97 P0 E100 | 100 | 309 |  |
| `without_the_least_alike` | 3 | fail 38 | fail 38 | S100 C100 O96 P0 E100 | 100 | 266 |  |
| `without_the_least_alike` | 6 | fail 37 | fail 37 | S100 C100 O92 P0 E100 | 100 | 275 |  |
| `without_the_least_alike` | 8 | fail 39 | fail 39 | S100 C100 O99 P0 E100 | 100 | 356 |  |
| `bigger_on_the_longer` | 3 | fail 38 | fail 38 | S100 C100 O96 P0 E100 | 100 | 266 |  |
| `bigger_on_the_longer` | 8 | fail 39 | fail 39 | S100 C100 O99 P0 E100 | 100 | 356 |  |
| `bigger_on_the_longer` | 10 | fail 38 | fail 38 | S100 C100 O95 P0 E100 | 100 | 297 |  |
| `bigger_on_the_wider` | 5 | fail 38 | fail 38 | S100 C100 O96 P0 E98 | 100 | 427 |  |
| `bigger_on_the_wider` | 6 | fail 37 | fail 37 | S100 C100 O92 P0 E100 | 100 | 275 |  |
| `bigger_on_the_wider` | 26 | fail 38 | fail 38 | S100 C100 O96 P0 E100 | 100 | 326 |  |
| `bigger_on_the_likest` | 2 | fail 38 | fail 38 | S100 C100 O96 P0 E100 | 100 | 298 |  |
| `bigger_on_the_likest` | 4 | fail 37 | fail 37 | S100 C100 O92 P0 E100 | 100 | 317 |  |
| `bigger_on_the_likest` | 12 | fail 37 | fail 37 | S100 C100 O94 P0 E100 | 100 | 403 |  |
| `smaller_shape_first` | 2 | fail 38 | fail 38 | S100 C100 O96 P0 E100 | 100 | 298 |  |
| `smaller_shape_first` | 4 | fail 37 | fail 37 | S100 C100 O92 P0 E100 | 100 | 317 |  |
| `smaller_shape_first` | 5 | fail 38 | fail 38 | S100 C100 O96 P0 E98 | 100 | 427 |  |
| `best_single_fit_first` | 2 | fail 38 | fail 38 | S100 C100 O96 P0 E100 | 100 | 298 |  |
| `best_single_fit_first` | 4 | fail 37 | fail 37 | S100 C100 O92 P0 E100 | 100 | 317 |  |
| `best_single_fit_first` | 12 | fail 37 | fail 37 | S100 C100 O94 P0 E100 | 100 | 403 |  |
| `biggest_on_biggest` | 1 | fail 25 | fail 25 | S100 C100 O63 P0 E100 | 100 | 437 |  |
| `biggest_on_biggest` | 3 | fail 38 | fail 38 | S100 C100 O96 P0 E100 | 100 | 266 |  |
| `biggest_on_biggest` | 6 | fail 37 | fail 37 | S100 C100 O92 P0 E100 | 100 | 275 |  |
| `by_order_of_size` | 1 | fail 13 | fail 13 | S100 C100 O32 P0 E100 | 100 | 307 |  |
| `by_order_of_size` | 3 | fail 38 | fail 38 | S100 C100 O96 P0 E100 | 100 | 266 |  |
| `by_order_of_size` | 6 | fail 37 | fail 37 | S100 C100 O92 P0 E100 | 100 | 275 |  |
| `one_shape_only` | 0 | fail 20 | fail 20 | S100 C100 O50 P0 E100 | 0 | 164 |  |
| `one_shape_only` | 1 | fail 20 | fail 20 | S100 C100 O50 P0 E100 | 0 | 183 |  |
| `one_shape_only` | 2 | fail 20 | fail 20 | S100 C100 O50 P0 E100 | 0 | 168 |  |

Every execution that the robot can carry out was recorded in three scenes or more.
<!-- rollouts: end -->

## Confirmed in the simulator

- **The intended execution passes with 100** in every scene that was filmed. Both blocks come to lie within 0.3 mm of the best
  place, and what stays unmatched is within 0.3 cm² of the least that is possible.
- **Ten more scenes, 16 to 25, played without cameras,** pass with 100 as well, each within 0.3 cm² of the least that is possible.
- **All 50 saved scenes stand still** from the first moment.
- **No block leaves the table.** All scripts hold a block by its stem or its bar and slide it along. None rises by more than 0.2 mm on
  the way, also when the hand leans by 25° or a block shoves another one off, with one exception in 93 recordings: in scene 17 the
  big block rises by 1.6 mm, right in front of the robot. A block counts as carried from 5 mm on.
- **Equal ways get equal scores:** turning a block before, during or after its way, clearing the smaller shape only half way first,
  nudging a block after a look, or shoving off the one that lies there.
- **A mistake can be put right.** The robot that brings the biggest block to the bigger shape first, sees that it does not belong
  there and starts over passes with 95 to 100. How much it loses depends on the length of the detour.
- **How exact is exact enough:** blocks 2 mm and 2°, or 3 mm and 3°, beside the best place still get 100. Left 9 mm and 10° beside it,
  the right pair fails with 40 to 49.
- **Every habit that picks a wrong pair fails** with 40 points at most, however exactly the blocks are laid. RoboDojo's own check of
  the final scene gives all of them 100.
- **The third block may help.** Laid on red that the best pair leaves showing, it covers up to another 10 cm² in the three scenes
  that were filmed (36.9 cm² stay unmatched instead of 46.4, 38.5 instead of 48.2 and 36.2 instead of 37.3), and the run gets the
  same 100 points.
- **All three blocks without the best pair** pass where they leave no more than the pair may: 59.6, 51.3 and 47.2 cm² in three
  scenes, as planned to half a square centimetre. Where they leave more, they fail, also in three scenes. RoboDojo's own check
  cannot tell the two apart: it fails all three runs that pass here, and passes two of the three that fail.

## Different from what was designed

No score: the largest difference between design and simulator is a fraction of a point. In one run the scene ended differently,
and only RoboDojo's own check noticed:

- `shoves_it_off`, scene 0: on its way out the big block brushed the medium one, which lay in its place already, and turned it
  by 9°. So 37 cm² stay unmatched instead of 32, well within what counts as exact, and the run gets 100. RoboDojo's check allows
  7° and gives 0.

## Corrected in the scripts

- **The last block shoved its neighbour.** The first films with two blocks side by side on one shape failed with 26 to 36
  points. The block that came last was still turning when it reached the other one, and pushed it up to 5 cm away. The test of
  its way took an overlap for "no distance left" and let it pass. Now the block has to stay 1 mm clear until it arrives, and for
  the last centimetres the hand takes a new hold with no finger between the two.
- **A hand got stuck in front of its own arm.** In scene 23 the third block went round a point 9 cm from the base of the left arm. The
  kinematics allowed it, but in the simulator the hand jammed and brushed the block away. Such places are ruled out now. So the
  hands can bring all three blocks home in 8 of the 13 saved scenes in which their area would do.

## Only on paper

Pushing with closed fingers from behind has not been tried in the simulator: every script holds the block and slides it, which counts
the same. `lifts_to_correct`, `turned_there_by_lifting`, `grazes`, `carried_beside_then_pushed`, `carried_onto_the_red`,
`carried_there_then_turned`, `shoves_it_out_again`, `one_hand_stays_out` and `hand_stays_there` have no script for the robot. So
lifting a flat T block has not been seen in the simulator either.
