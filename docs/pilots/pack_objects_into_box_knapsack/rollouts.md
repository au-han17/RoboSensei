# pack_objects_into_box_knapsack: rollouts

**Out of date:** recorded before 26 December, when the scenes were drawn again. New rollouts are being recorded.

Recorded in Isaac Sim 6.1 with the scripts in `task/RoboDojo/next_gen/pilots/acts/pack_objects_into_box_knapsack.py`. The
scripts read the poses of the things from the simulator, which a policy cannot do: a rollout shows that an execution is
possible and what it scores, not that it is easy to see. "Designed" is the score of the same execution on paper, on the
same scene. "Original check" is RoboDojo's weaker look at the final scene. A command lasts 0.04 s. The head camera's
videos are in `rollouts/`, at three times the real speed.

<!-- rollouts: begin -->
| Execution | Seed | Designed | In the simulator | Axes | Original check | Commands | Note |
| :-- | --: | :-- | :-- | :-- | --: | --: | :-- |
| `best_load` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 571 |  |
| `best_load` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 592 |  |
| `best_load` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 473 |  |
| `best_load_other_order` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 571 |  |
| `best_load_other_order` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 614 |  |
| `best_load_other_order` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 520 |  |
| `drops_the_tape_outside` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 518 |  |
| `drops_the_tape_outside` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 579 |  |
| `drops_the_tape_outside` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 459 |  |
| `adds_the_toothbrush` | 1 | fail 72 | fail 72 | S100 C33 O75 P100 E22 | 100 | 734 |  |
| `adds_the_toothbrush` | 2 | fail 72 | fail 72 | S100 C33 O75 P100 E22 | 100 | 617 |  |
| `adds_the_toothbrush` | 4 | fail 72 | fail 72 | S100 C33 O76 P100 E22 | 100 | 703 |  |
| `swaps_the_car_late` | 3 | pass 94 | pass 94 | S100 C100 O100 P100 E60 | 100 | 1027 |  |
| `swaps_the_car_late` | 6 | pass 94 | pass 94 | S100 C100 O100 P100 E60 | 100 | 947 |  |
| `swaps_the_car_late` | 11 | pass 94 | pass 94 | S100 C100 O100 P100 E60 | 100 | 983 |  |
| `clears_the_tape_late` | 0 | pass 89 | pass 89 | S67 C100 O100 P100 E60 | 100 | 834 |  |
| `clears_the_tape_late` | 1 | pass 85 | pass 85 | S50 C100 O100 P100 E50 | 100 | 906 |  |
| `clears_the_tape_late` | 2 | pass 85 | pass 85 | S50 C100 O100 P100 E50 | 100 | 646 |  |
| `leaves_out_what_does_harm` | 1 | fail 50 | fail 50 | S100 C33 O70 P0 E22 | 100 | 671 |  |
| `leaves_out_what_does_harm` | 2 | fail 71 | fail 71 | S100 C100 O90 P0 E67 | 100 | 550 |  |
| `leaves_out_what_does_harm` | 3 | fail 75 | fail 75 | S100 C100 O88 P0 E100 | 100 | 612 |  |
| `leaves_the_shoe` | 1 | fail 68 | fail 68 | S100 C100 O83 P0 E67 | 100 | 719 |  |
| `leaves_the_shoe` | 2 | fail 70 | fail 70 | S100 C100 O87 P0 E67 | 100 | 634 |  |
| `leaves_the_shoe` | 4 | fail 71 | fail 71 | S100 C100 O90 P0 E67 | 100 | 659 |  |
| `shoe_and_hammer` | 0 | fail 70 | fail 70 | S100 C100 O76 P0 E100 | 0 | 678 |  |
| `shoe_and_hammer` | 2 | fail 72 | fail 72 | S100 C100 O80 P0 E100 | 100 | 535 |  |
| `shoe_and_hammer` | 3 | fail 74 | fail 74 | S100 C100 O85 P0 E100 | 0 | 589 |  |
| `dearest_that_fit` | 0 | fail 49 | fail 49 | S100 C33 O63 P0 E33 | 100 | 773 |  |
| `dearest_that_fit` | 3 | fail 50 | fail 50 | S100 C33 O67 P0 E33 | 100 | 722 |  |
| `dearest_that_fit` | 5 | fail 49 | fail 48 | S100 C33 O65 P0 E25 | 100 | 1448 |  |
| `car_beside_the_hammer` | 0 | fail 49 | fail 49 | S100 C33 O65 P0 E33 | 100 | 671 |  |
| `car_beside_the_hammer` | 3 | fail 53 | fail 53 | S100 C33 O73 P0 E33 | 100 | 735 |  |
| `car_beside_the_hammer` | 5 | fail 49 | fail 49 | S100 C33 O65 P0 E33 | 100 | 781 |  |
| `leaves_the_tape` | 3 | fail 53 | fail 53 | S100 C33 O73 P0 E33 | 100 | 544 |  |
| `leaves_the_tape` | 6 | fail 50 | fail 50 | S100 C33 O68 P0 E33 | 100 | 458 |  |
| `leaves_the_tape` | 11 | fail 51 | fail 51 | S100 C33 O70 P0 E33 | 100 | 511 |  |
| `drops_one` | 0 | fail 66 | fail 66 | S100 C0 O64 P100 E33 | 100 | 556 |  |
| `drops_one` | 1 | fail 52 | fail 52 | S100 C0 O30 P100 E33 | 100 | 575 |  |
| `drops_one` | 2 | fail 55 | fail 40 | S100 C0 O0 P100 E33 | 100 | 450 | differs |
| `packs_on_top_of_the_tape` | 0 | fail 0 | fail 13 | S33 C33 O0 P0 E33 | 100 | 447 | differs |
| `packs_on_top_of_the_tape` | 1 | fail 0 | fail 0 | S0 C0 O0 P0 E0 | 100 | 407 |  |
| `packs_on_top_of_the_tape` | 2 | fail 0 | fail 0 | S0 C0 O0 P0 E0 | 100 | 362 |  |

Fewer than three rollouts: `nests_beside_the_tape` (0), `best_load_across` (0), `adds_the_toothbrush_last` (0).
<!-- rollouts: end -->

## Confirmed in the simulator

- The reference passes with 100, in either order across the box, and with the tape dropped beside the box. Without cameras
  it passed on 20 of 20 seeds, and the box moved by 1 mm at most.
- Late corrections pass with fewer points, as designed: the car taken out again for the power bank (94), the tape cleared
  only after the first item lay on it (85 with two items in the best load, 89 with three).
- Every wrong load fails within a point of its design, from 48 for the dearest three to 75 for a load that avoids every
  conflict. RoboDojo's own check only counts the items: it gives 100 to all of them but two films of `shoe_and_hammer`, on
  scenes whose best load has an item more.

## What the films changed in the pilot

- **An item that leans is not flat.** "Flat" allowed 2 cm above the bottom of the box, and a car that leaned on the tape
  passed as flat. The limit is 5 mm now. Properly packed items end 0 to 2 mm up, leaning ones 11 mm or more.
- **The paper versions pack in the robot's order.** The robot goes from the lowest item to the highest, so that the fingers
  pass above what lies there. A toothbrush that does not belong goes in first (70 to 74 instead of 76 to 81), and the item
  that falls is the highest, which is worth more (52 to 69 instead of 64 to 79).
- **The scripts.** In the first film of the reference a finger pressed on the wall of the box and tipped it (38); the
  fingers keep 2 mm off it now. The first item set on the tape tipped off it, because it lay beside the middle (20 instead
  of 89). The car, gripped 2 cm beside its middle, hung at 40 degrees and swept the box away (20 instead of 49).
- **The shoe slips out if it is not held at half its height, near its middle.** On scene 1 of the scenes drawn on
  26 December the reference failed twice with 34 points. First the hand took the shoe 4 cm beside its middle, and it swung
  down by 90 degrees and dragged the box along; then it took it at 65% of its height, where the sides lean inwards, and
  the shoe stayed on the table. All 36 other recorded grasps, at half its height and at most 2 cm beside the middle, had
  held. The script uses only those now and still reaches all 50 scenes. The scoring was right both times.
- **Taking the car out again** needed four versions. A finger that goes down between the car and the wall lifted the whole
  box (33), and a grip above the wall slipped off the sloping cab (14 to 51). The rehearsal had not shown it, because an item
  that was let go stayed hanging 8 mm above the floor there. It falls now, and the script leaves room behind the car.
- The films in the table were recorded after the corrections that concern them.

## Different from what was designed

- `drops_one`, seed 2: the shoe came to rest against the front wall, 11 mm up, so nothing counts as packed in order: 40
  instead of 55.
- `packs_on_top_of_the_tape`, seed 0: the toothbrush slid off the tape and lay on the floor of the box, which earns the
  first stage: 13 instead of 0.

## Not confirmed

- `nests_beside_the_tape`, `best_load_across` and `adds_the_toothbrush_last` exist on paper only.
