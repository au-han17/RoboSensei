# pour_liquid_into_cup_to_level: rollouts until 30 December 2026

Recorded in Isaac Sim 6.1 on 29 December 2026 with the scripts in
`task/RoboDojo/next_gen/pilots/acts/pour_liquid_into_cup_to_level.py`, on the scenes as they are after the last review round.
The scripts read the poses of the objects from the simulator, which a policy cannot do: a rollout shows that an execution is
possible and what it scores, not that it is easy to see. "Designed" is the score of the same execution on paper, on the same
scene. "Original check" is RoboDojo's weaker look at the final scene. A command lasts 0.04 s. The head camera's videos are in
`rollouts_until_2026-12-30/`, at three times the real speed. What was recorded with the designs before the notes of 28 December is in
`rollouts_until_2026-12-27.md`.

<!-- rollouts: begin -->
| Execution | Scene | Designed | In the simulator | Points in percent | Original check | Commands | Note |
| :-- | --: | :-- | :-- | :-- | --: | --: | :-- |
| `water_then_blocks` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1361 |  |
| `water_then_blocks` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1452 |  |
| `water_then_blocks` | 4 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1617 |  |
| `looks_then_resets` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 2605 | one reset |
| `looks_then_resets` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 3171 | one reset |
| `looks_then_resets` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 2736 | one reset |
| `other_mug_first` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1404 |  |
| `other_mug_first` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1465 |  |
| `other_mug_first` | 3 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1243 |  |
| `even_share` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1366 |  |
| `even_share` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1452 |  |
| `even_share` | 5 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1449 |  |
| `stops_to_look` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1883 |  |
| `stops_to_look` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1980 |  |
| `stops_to_look` | 3 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1741 |  |
| `two_small_for_the_big_one` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1638 |  |
| `two_small_for_the_big_one` | 7 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1583 |  |
| `two_small_for_the_big_one` | 15 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1601 |  |
| `all_piled_up` | 4 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1780 |  |
| `all_piled_up` | 12 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1706 |  |
| `all_piled_up` | 17 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1822 |  |
| `learns_from_the_first` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 2740 | one reset |
| `learns_from_the_first` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 3036 | one reset |
| `learns_from_the_first` | 4 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 3437 | one reset |
| `blocks_in_both` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1822 |  |
| `blocks_in_both` | 4 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1588 |  |
| `blocks_in_both` | 9 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1688 |  |
| `evens_out` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1890 |  |
| `evens_out` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1828 |  |
| `evens_out` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1980 |  |
| `reads_the_tilt` | 0 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1879 |  |
| `reads_the_tilt` | 1 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 2435 |  |
| `reads_the_tilt` | 2 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 2088 |  |
| `lucky_guess` | 0 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1397 |  |
| `lucky_guess` | 1 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1884 |  |
| `lucky_guess` | 4 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1656 |  |
| `only_water` | 0 | fail 39 | fail 39 | S100 C100 O97 P0 E100 | 100 | 1218 |  |
| `only_water` | 1 | fail 30 | fail 30 | S100 C100 O75 P0 E100 | 100 | 1294 |  |
| `only_water` | 4 | fail 34 | fail 34 | S100 C100 O85 P0 E100 | 100 | 1296 |  |
| `never_over_the_line` | 2 | fail 40 | fail 40 | S100 C100 O99 P0 E100 | 100 | 1428 |  |
| `never_over_the_line` | 4 | fail 40 | fail 40 | S100 C100 O99 P0 E100 | 100 | 1461 |  |
| `never_over_the_line` | 7 | fail 40 | fail 40 | S100 C100 O99 P0 E100 | 100 | 1431 |  |
| `until_it_is_enough` | 0 | fail 40 | fail 40 | S100 C100 O100 P0 E100 | 100 | 1354 |  |
| `until_it_is_enough` | 3 | fail 40 | fail 40 | S100 C100 O100 P0 E100 | 100 | 1396 |  |
| `until_it_is_enough` | 5 | fail 40 | fail 40 | S100 C100 O100 P0 E100 | 100 | 1440 |  |
| `always_the_big_one` | 0 | fail 40 | fail 40 | S100 C100 O100 P0 E100 | 100 | 1339 |  |
| `always_the_big_one` | 1 | fail 36 | fail 35 | S100 C100 O88 P0 E100 | 100 | 1459 |  |
| `always_the_big_one` | 4 | fail 40 | fail 39 | S100 C100 O99 P0 E100 | 100 | 1462 |  |
| `all_blocks` | 0 | fail 36 | fail 36 | S100 C100 O90 P0 E67 | 100 | 1729 |  |
| `all_blocks` | 1 | fail 36 | fail 35 | S100 C100 O88 P0 E100 | 100 | 1881 |  |
| `all_blocks` | 2 | fail 38 | fail 40 | S100 C100 O99 P0 E67 | 100 | 1785 |  |
| `half_and_half` | 0 | fail 40 | fail 40 | S100 C100 O100 P0 E100 | 100 | 1605 |  |
| `half_and_half` | 4 | fail 40 | fail 40 | S100 C100 O100 P0 E100 | 100 | 1629 |  |
| `half_and_half` | 5 | fail 40 | fail 40 | S100 C100 O100 P0 E100 | 100 | 1602 |  |
| `exact_with_a_rest` | 0 | fail 40 | fail 40 | S0 C100 O100 P0 E100 | 0 | 1587 |  |
| `exact_with_a_rest` | 3 | fail 40 | fail 40 | S0 C100 O99 P0 E100 | 0 | 1603 |  |
| `exact_with_a_rest` | 5 | fail 40 | fail 40 | S0 C100 O100 P0 E100 | 0 | 1779 |  |
| `all_blocks_to_the_line` | 0 | fail 34 | fail 34 | S0 C100 O85 P0 E67 | 0 | 1676 |  |
| `all_blocks_to_the_line` | 2 | fail 36 | fail 36 | S0 C100 O90 P0 E67 | 0 | 1677 |  |
| `all_blocks_to_the_line` | 3 | fail 31 | fail 31 | S0 C100 O77 P0 E33 | 0 | 1629 |  |
| `stops_too_late` | 0 | fail 57 | fail 57 | S100 C100 O93 P100 E100 | 100 | 1362 |  |
| `stops_too_late` | 2 | fail 58 | fail 58 | S100 C100 O95 P100 E100 | 100 | 1457 |  |
| `stops_too_late` | 3 | fail 57 | fail 57 | S100 C100 O93 P100 E100 | 100 | 1254 |  |
| `into_the_full_mug` | 0 | fail 56 | fail 56 | S100 C100 O90 P100 E100 | 100 | 1385 |  |
| `into_the_full_mug` | 2 | fail 51 | fail 52 | S100 C88 O80 P100 E100 | 100 | 1439 |  |
| `into_the_full_mug` | 4 | fail 47 | fail 47 | S100 C31 O69 P100 E100 | 0 | 1613 |  |
| `wrong_guess` | 0 | fail 40 | fail 40 | S0 C100 O100 P0 E100 | 100 | 1515 |  |
| `wrong_guess` | 1 | fail 36 | fail 36 | S0 C100 O90 P0 E100 | 100 | 1449 |  |
| `wrong_guess` | 4 | fail 40 | fail 40 | S0 C100 O100 P0 E100 | 100 | 1458 |  |
| `repeats_the_failure` | 0 | fail 40 | fail 40 | S100 C100 O100 P0 E100 | 100 | 2668 | one reset |
| `repeats_the_failure` | 2 | fail 40 | fail 40 | S100 C100 O100 P0 E100 | 100 | 3190 | one reset |
| `repeats_the_failure` | 4 | fail 39 | fail 39 | S100 C100 O98 P0 E100 | 100 | 3569 | one reset |
| `trusts_its_eyes` | 4 | fail 40 | fail 40 | S100 C100 O100 P0 E100 | 100 | 3391 | one reset |
| `trusts_its_eyes` | 20 | fail 40 | fail 40 | S100 C100 O100 P0 E100 | 100 | 3201 | one reset |
| `trusts_its_eyes` | 33 | fail 40 | fail 40 | S100 C100 O100 P0 E100 | 100 | 3304 | one reset |
| `pours_beside` | 0 | fail 30 | fail 25 | S100 C0 O61 P0 E100 | 0 | 1572 | differs |
| `pours_beside` | 1 | fail 30 | fail 26 | S100 C0 O66 P0 E100 | 0 | 2139 |  |
| `pours_beside` | 2 | fail 30 | fail 27 | S100 C0 O68 P0 E100 | 0 | 1698 |  |
| `one_mug_only` | 0 | fail 21 | fail 21 | S0 C100 O53 P0 E100 | 0 | 677 |  |
| `one_mug_only` | 1 | fail 21 | fail 21 | S0 C100 O53 P0 E100 | 0 | 726 |  |
| `one_mug_only` | 3 | fail 21 | fail 21 | S0 C100 O53 P0 E100 | 0 | 687 |  |

Every execution that the robot can carry out was recorded in three scenes or more.
<!-- rollouts: end -->

## Confirmed in the simulator

- **Every run gets the verdict of its design**, the 81 films and the 26 runs without cameras, and all scores but one lie within 5
  points of it.
- **The intended execution passes with 100** in all scenes that were filmed. In the runs that pass, both mugs together end 0.4 to
  2.6 mm from the lines. The best that is possible is 1.3 to 1.4 mm, and up to 6.3 mm pass. It can be less than the best where that
  ends over the line, because a few drops are lost or stay in the bottle. Only `stops_to_look` ends up to 4.3 mm away: what the
  first mug gets too much the other one lacks.
- **Ten more scenes, 16 to 25, played without cameras,** pass with 100 as well. Scene 22 needs all three blocks, shared between
  the mugs. There the robot pours first to see how much is missing, uses the reset, and puts the big block into one mug and the
  two small ones into the other before it pours again.
- **All 50 saved scenes stand still** from the first moment, the open bottle and the blocks too.
- **The robot can stop at the line.** In 39 pours to the line it stopped 0.4 mm below to 0.7 mm above it, and in the three where it
  rights the bottle half way to look, up to 1.3 mm above. A normal pour loses at most 0.6% of the liquid, and up to 1% stays in the
  bottle.
- **Equal ways get equal scores:** either mug first, two small blocks instead of the big one, blocks in one mug or shared
  between both, the miss in one mug or shared, or pouring from the fuller mug into the other one until they are even.
- **The reset works in the middle of an episode**, and what was learned before it counts. `learns_from_the_first` fails at first,
  has the scene reset, puts the right blocks in and passes with 100. `repeats_the_failure` does the same thing twice and gets 39 or 40.
- **A wrong set of blocks fails** with 40 points at most, however exactly it is poured. RoboDojo's own check of the final scene gives
  100 to 32 of the 45 films that fail here.
- **A lucky guess is worth less than knowing:** the robot that puts blocks in before the bottle has run dry loses the 15 points for
  preparation, also if they are the right ones.

## Different from what was designed

- **By eye the water stands lower than the amounts say where the big block and a small one lie in the same mug**, by 2 to 7 mm if they
  went into standing water and by up to 2 mm if it was poured onto them. With all three blocks it is up to 6 mm, with the two small
  ones about 1 mm. The simulator squeezes the water beside them. In either mug the reading that is better for the robot counts, so
  a run with the right blocks loses no points for it.
- **With 148 and 154 ml that can lead a robot astray.** The second mug looks 4 to 6 mm short with the right blocks in it.
  `trusts_its_eyes` has the scene reset for that reason and takes one small block more. All eight scenes of this kind were played, five
  of them without cameras: by the amounts it ends 8 to 9 mm over and fails with 40 points. To the eye it ends about as far off as
  before, a little further in six scenes and a little closer in two. The design page says more under "Where the eye can hardly
  tell"; whether these scenes stay is still open.
- **`pours_beside` gets 25 to 27 instead of 30.** 11 to 13% of the liquid ran down beside the first mug, not the 10% of the script on
  paper.
- **A block that drops into a full mug throws water over the rim:** 2 and 4% of the liquid where `into_the_full_mug` takes the big one
  (scenes 2 and 4), nothing with a small one (scene 0). On paper nothing is lost. The run fails either way. No camera shows these
  drops, nor those that every pour loses: the simulator draws water only where many of them lie together, as in `pours_beside`.
- **The wrong blocks come a little closer than on paper.** The next best set was 4.9 mm worse than the best one, not 5.2, because
  0.1% of the liquid was gone before the last block went in. For that, three films had got up to 0.8 points more than the 40 that
  the design allows. The limit is corrected, see the end of the design page.
- **The bottle hints at how much is in it.** The less, the further it has to be tipped until something runs: 95.7 to 97.2 degrees with
  176 to 187 ml, 98.1 to 99.3 with 132 and 137 ml. The design page says what the hint is worth.

## Only on paper

`fills_by_eye`, `spills_a_little`, `swaps`, `tips_out_the_rest` and `one_hand_stays_out` have no script for the robot. These
hands cannot take a block out of a mug again, which is why undoing a wrong choice costs the reset.
