# pack_objects_into_box_knapsack: rollouts of the design until 30 December 2026

Recorded in Isaac Sim 6.1 on 29 December 2026 with the scripts in
`task/RoboDojo/next_gen/pilots/acts/pack_objects_into_box_knapsack.py`, on the scenes as they are after the last review round.
The scripts read the poses of the objects from the simulator, which a policy cannot do: a rollout shows that an execution is
possible and what it scores, not that it is easy to see. "Designed" is the score of the same execution on paper, on the same
scene. "Original check" is RoboDojo's weaker look at the final scene. A command lasts 0.04 s. The head camera's videos are in
`rollouts_until_2026-12-30/`, at three times the real speed. What was recorded with the designs before the notes of 28 December is in
`rollouts_until_2026-12-27.md`.

<!-- rollouts: begin -->
| Execution | Scene | Designed | In the simulator | Points in percent | Original check | Commands | Note |
| :-- | --: | :-- | :-- | :-- | --: | --: | :-- |
| `best_load` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 603 |  |
| `best_load` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 608 |  |
| `best_load` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 641 |  |
| `best_load` | 6 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 593 |  |
| `tape_on_top` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 706 |  |
| `tape_on_top` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 684 |  |
| `tape_on_top` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 782 |  |
| `other_order` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 603 |  |
| `other_order` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 579 |  |
| `other_order` | 3 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 569 |  |
| `lets_go_at_the_rim` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 530 |  |
| `lets_go_at_the_rim` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 594 |  |
| `lets_go_at_the_rim` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 584 |  |
| `hammer_out_before_the_car` | 28 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 939 |  |
| `hammer_out_before_the_car` | 38 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 911 |  |
| `hammer_out_before_the_car` | 43 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1035 |  |
| `drops_the_car` | 0 | pass 92 | pass 91 | S100 C13 O100 P100 E100 | 100 | 525 |  |
| `drops_the_car` | 1 | pass 92 | pass 91 | S100 C12 O100 P100 E100 | 100 | 588 |  |
| `drops_the_car` | 2 | pass 92 | pass 91 | S100 C14 O100 P100 E100 | 100 | 531 |  |
| `hammer_for_the_car` | 0 | fail 39 | fail 39 | S100 C100 O98 P0 E100 | 100 | 600 |  |
| `hammer_for_the_car` | 1 | fail 39 | fail 39 | S100 C100 O98 P0 E100 | 100 | 614 |  |
| `hammer_for_the_car` | 2 | fail 39 | fail 39 | S100 C100 O98 P0 E100 | 100 | 584 |  |
| `leaves_the_dirty_shoe` | 0 | fail 32 | fail 32 | S100 C100 O79 P0 E100 | 100 | 511 |  |
| `leaves_the_dirty_shoe` | 1 | fail 32 | fail 32 | S100 C100 O79 P0 E100 | 100 | 486 |  |
| `leaves_the_dirty_shoe` | 2 | fail 32 | fail 32 | S100 C100 O79 P0 E100 | 100 | 451 |  |
| `leaves_shoe_and_car` | 0 | fail 31 | fail 31 | S100 C100 O77 P0 E100 | 100 | 618 |  |
| `leaves_shoe_and_car` | 1 | fail 31 | fail 31 | S100 C100 O77 P0 E100 | 100 | 496 |  |
| `leaves_shoe_and_car` | 2 | fail 31 | fail 31 | S100 C100 O77 P0 E100 | 100 | 479 |  |
| `shoe_and_power_bank` | 0 | fail 28 | fail 28 | S100 C100 O70 P0 E100 | 0 | 425 |  |
| `shoe_and_power_bank` | 1 | fail 28 | fail 28 | S100 C100 O70 P0 E100 | 0 | 436 |  |
| `shoe_and_power_bank` | 2 | fail 28 | fail 28 | S100 C100 O70 P0 E100 | 0 | 432 |  |
| `adds_the_toothbrush` | 0 | fail 30 | fail 30 | S100 C100 O74 P0 E100 | 100 | 757 |  |
| `adds_the_toothbrush` | 1 | fail 30 | fail 30 | S100 C100 O74 P0 E100 | 100 | 718 |  |
| `adds_the_toothbrush` | 2 | fail 30 | fail 30 | S100 C100 O74 P0 E100 | 100 | 650 |  |
| `misses_the_box` | 0 | fail 31 | fail 31 | S100 C100 O77 P0 E100 | 0 | 640 |  |
| `misses_the_box` | 1 | fail 31 | fail 31 | S100 C100 O77 P0 E100 | 0 | 595 |  |
| `misses_the_box` | 2 | fail 31 | fail 31 | S100 C100 O77 P0 E100 | 0 | 627 |  |
| `four_dearest` | 0 | fail 7 | fail 7 | S100 C100 O19 P0 E100 | 100 | 995 |  |
| `four_dearest` | 1 | fail 7 | fail 7 | S0 C100 O19 P0 E100 | 100 | 794 |  |
| `four_dearest` | 2 | fail 7 | fail 7 | S100 C100 O19 P0 E100 | 100 | 726 |  |

Every execution that the robot can carry out was recorded in three scenes or more.
<!-- rollouts: end -->

## Confirmed in the simulator

- **The intended execution passes with 100** in all four scenes that were filmed. The box does not move in any of them.
- **Ten more scenes, 16 to 25, played without cameras,** pass with 100 as well.
- **All 50 saved scenes stand still** from the first moment.
- **The box holds four things.** Where four were packed they lie side by side, flat on its floor: shoe, toy car and hammer or power
  bank, with the toothbrush in the gap.
- **Equal ways get equal scores:** another order, every item the other way round, the worthless tape on top of the power bank, the
  sturdy power bank dropped in from above the rim, and a hammer that is taken out again before the toy car goes in.
- **The toy car dropped in from above the rim** costs 9 points. The run still passes, with 91. That is half a point less than on
  paper, because the car falls 3 to 4 mm deeper.
- **Every wrong load fails, with 7 to 39 points.** The closest one takes the hammer instead of the toy car. RoboDojo's own check
  counts the items only and gives every load of three or four things 100.

## Different from what was designed

The scores are those of the design to within one point. Two things were not expected:

- **The box gets shoved by 15 to 26 mm in five of the 40 runs,** and by 6 mm at most in the others. In all three scenes of
  `hammer_out_before_the_car` a finger presses against the wall while the shoe is set down in the last narrow place. In
  `adds_the_toothbrush`, scene 1, the shoe grazes the rim on its way in, and in `misses_the_box`, scene 0, the empty arm brushes
  the box as it swings back. The box tips by 2° at most, nothing falls over or out, and the scoring does not ask where the box
  stands.
- **In `four_dearest`, scene 1, the shoe grazes the toothbrush for an instant** while it is laid down beside it. That takes the
  points for the preparation, which do not count in a failed run anyway.

## Corrected in the scripts

Two faults of the scripts showed up in the first films. Every run that they touched was recorded again on 29 December; the table
shows the new ones.

- **The shoe was held too close to its toe,** where it gets narrow. In `hammer_out_before_the_car`, scene 38, it slipped out of
  the fingers as the hand rose and stayed on the table, and the run failed with 21 points. The hand takes it nearer to the
  middle now, and the run passes with 100.
- **The hand rested on the wall of the box and tipped it,** in five runs by 1.5 to 27°. An item can turn between the fingers on
  the way. The script turned the hand until the item was level again, even where the wall was in the way. Now it turns only as
  far as there is room, and in the same five runs the box moves by 2 mm at most.

## Only on paper

`with_the_tape`, `needs_a_second_grasp`, `on_top_of_the_car`, `clears_the_way`, `toothbrush_out_again`, `soils_the_toothbrush`,
`hammer_out_after_the_car`, `sorts_out_the_four_dearest`, `leaves_the_dropped_car`, `packs_the_dropped_car`,
`hammer_falls_on_the_car`, `hammer_for_the_car_it_hit`, `hammer_across_the_top`, `toothbrush_across_the_top`,
`power_bank_above_the_rim`, `adds_the_hammer`, `piles_up_everything`, `shoe_first_then_not` and `one_hand_stays_out` have no
script for the robot. In 12 of the 50 scenes the hands can take the hammer out again; in the others the script finds no order of
the things in which the fingers can get hold of it again.
