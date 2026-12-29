# pour_liquid_into_cup_to_level: rollouts

Recorded in Isaac Sim 6.1 on 29 December 2026 with the scripts in
`task/RoboDojo/next_gen/pilots/acts/pour_liquid_into_cup_to_level.py`, on the scenes as they are after the last review round.
The scripts read the poses of the objects from the simulator, which a policy cannot do: a rollout shows that an execution is
possible and what it scores, not that it is easy to see. "Designed" is the score of the same execution on paper, on the same
scene. "Original check" is RoboDojo's weaker look at the final scene. A command lasts 0.04 s. The head camera's videos are in
`rollouts/`, at three times the real speed. What was recorded with the designs before the notes of 28 December is in
`rollouts_until_2026-12-27.md`.

<!-- rollouts: begin -->
| Execution | Scene | Designed | In the simulator | Points in percent | Original check | Commands | Note |
| :-- | --: | :-- | :-- | :-- | --: | --: | :-- |
| `water_then_blocks` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1361 |  |
| `water_then_blocks` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1452 |  |
| `water_then_blocks` | 4 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1617 |  |
| `looks_then_resets` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 2605 | one reset |
| `other_mug_first` | 3 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1243 |  |
| `even_share` | 5 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1449 |  |
| `two_small_for_the_big_one` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1638 |  |
| `all_piled_up` | 4 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1780 |  |
| `learns_from_the_first` | 4 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 3437 | one reset |
| `blocks_in_both` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1822 |  |
| `evens_out` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1980 |  |
| `reads_the_tilt` | 1 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 2435 |  |
| `lucky_guess` | 4 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1656 |  |
| `only_water` | 4 | fail 34 | fail 34 | S100 C100 O85 P0 E100 | 100 | 1296 |  |
| `never_over_the_line` | 4 | fail 40 | fail 40 | S100 C100 O99 P0 E100 | 100 | 1461 |  |
| `until_it_is_enough` | 0 | fail 40 | fail 40 | S100 C100 O100 P0 E100 | 100 | 1354 |  |
| `always_the_big_one` | 4 | fail 40 | fail 39 | S100 C100 O99 P0 E100 | 100 | 1462 |  |
| `all_blocks` | 0 | fail 36 | fail 36 | S100 C100 O90 P0 E67 | 100 | 1729 |  |
| `half_and_half` | 4 | fail 40 | fail 40 | S100 C100 O100 P0 E100 | 100 | 1629 |  |
| `exact_with_a_rest` | 0 | fail 40 | fail 40 | S0 C100 O100 P0 E100 | 0 | 1587 |  |
| `all_blocks_to_the_line` | 0 | fail 34 | fail 34 | S0 C100 O85 P0 E67 | 0 | 1676 |  |
| `stops_too_late` | 2 | fail 58 | fail 58 | S100 C100 O95 P100 E100 | 100 | 1457 |  |
| `into_the_full_mug` | 2 | fail 51 | fail 52 | S100 C88 O80 P100 E100 | 100 | 1439 |  |
| `wrong_guess` | 4 | fail 40 | fail 40 | S0 C100 O100 P0 E100 | 100 | 1458 |  |
| `repeats_the_failure` | 4 | fail 39 | fail 39 | S100 C100 O98 P0 E100 | 100 | 3569 | one reset |
| `pours_beside` | 0 | fail 30 | fail 25 | S100 C0 O61 P0 E100 | 0 | 1572 | differs |
| `one_mug_only` | 3 | fail 21 | fail 21 | S0 C100 O53 P0 E100 | 0 | 687 |  |

Of the executions that the robot can carry out, fewer than three rollouts: `looks_then_resets` (1), `other_mug_first` (1),
`even_share` (1), `stops_to_look` (0), `two_small_for_the_big_one` (1), `all_piled_up` (1), `learns_from_the_first` (1),
`blocks_in_both` (1), `evens_out` (1), `reads_the_tilt` (1), `lucky_guess` (1), `only_water` (1), `never_over_the_line` (1),
`until_it_is_enough` (1), `always_the_big_one` (1), `all_blocks` (1), `half_and_half` (1), `exact_with_a_rest` (1),
`all_blocks_to_the_line` (1), `stops_too_late` (1), `into_the_full_mug` (1), `wrong_guess` (1), `repeats_the_failure` (1),
`pours_beside` (1), `one_mug_only` (1).
<!-- rollouts: end -->

## Confirmed in the simulator

- **The intended execution passes with 100** in all scenes that were filmed. In every run that passes both mugs together end 0.6 to
  2.6 mm from the lines; the best that is possible is 1.3 to 1.4 mm. It can be less where the best end is over the line, because a few
  drops stay in the bottle.
- **Ten more scenes, 16 to 25, played without cameras,** pass with 100 as well. Scene 22 needs all three blocks, shared between
  the mugs. There the robot pours first to see how much is missing, uses the reset, and puts the big block into one mug and the
  two small ones into the other before it pours again.
- **All 50 saved scenes stand still** from the first moment, the open bottle and the blocks too.
- **The robot can stop at the line.** It fills the first mug to within half a millimetre, and a normal pour loses less than 0.5%
  of the liquid.
- **Equal ways get equal scores:** either mug first, two small blocks instead of the big one, blocks in one mug or shared
  between both, the miss in one mug or shared, or pouring from the fuller mug into the other one until they are even.
- **The reset works in the middle of an episode**, and what was learned before it counts. `learns_from_the_first` fails at first,
  has the scene reset, puts the right blocks in and passes with 100. `repeats_the_failure` does the same thing twice and gets 39.
- **A wrong set of blocks fails** with 40 points at most, however exactly it is poured. RoboDojo's own check of the final scene gives
  most of these runs 100.
- **A lucky guess is worth less than knowing:** the robot that puts blocks in before the bottle has run dry loses the 15 points for
  preparation, also if they are the right ones.

## Different from what was designed

- **By eye the water stands lower than the amounts say where two blocks lie in one mug**, by 3 to 5 mm if they went into standing
  water and by 2 mm if it was poured onto them. The simulator squeezes the water under them. The reading that is better for the
  robot counts, so no run lost points for it.
- **`pours_beside` gets 25 instead of 30.** 13% of the liquid ran down beside the first mug, not the 10% of the script on paper.
- **The bottle hints at the kind of scene with the least liquid.** With 137 ml it has to be tipped one to three degrees further
  until something runs. The design page said that the angle tells nothing; it is corrected.

## Only on paper

`fills_by_eye`, `spills_a_little`, `swaps`, `tips_out_the_rest` and `one_hand_stays_out` have no script for the robot. These
hands cannot take a block out of a mug again, which is why undoing a wrong choice costs the reset.
