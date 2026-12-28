# pack_objects_into_box_knapsack: rollouts

Recorded in Isaac Sim 6.1 with the scripts in `task/RoboDojo/next_gen/pilots/acts/pack_objects_into_box_knapsack.py`. The
scripts read the poses of the things from the simulator, which a policy cannot do: a rollout shows that an execution is
possible and what it scores, not that it is easy to see. "Designed" is the score of the same execution on paper, on the
same scene. "Original check" is RoboDojo's weaker look at the final scene. A command lasts 0.04 s. The head camera's
videos are in `rollouts/`, at three times the real speed.

<!-- rollouts: begin -->
| Execution | Seed | Designed | In the simulator | Axes | Original check | Commands | Note |
| :-- | --: | :-- | :-- | :-- | --: | --: | :-- |
| `best_load` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 684 |  |
| `best_load` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 584 |  |
| `best_load` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 641 |  |
| `best_load_other_order` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 696 |  |
| `best_load_other_order` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 543 |  |
| `best_load_other_order` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 549 |  |
| `drops_the_tape_outside` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 668 |  |
| `drops_the_tape_outside` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 569 |  |
| `drops_the_tape_outside` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 612 |  |
| `adds_the_toothbrush` | 1 | fail 50 | fail 50 | S100 C33 O71 P0 E22 | 100 | 732 |  |
| `adds_the_toothbrush` | 2 | fail 49 | fail 62 | S100 C100 O68 P0 E67 | 100 | 782 | differs |
| `adds_the_toothbrush` | 4 | fail 49 | fail 49 | S100 C33 O69 P0 E22 | 100 | 703 |  |
| `shoe_first_then_not` | 0 | fail 68 | fail 68 | S100 C33 O68 P100 E20 | 100 | 1184 |  |
| `shoe_first_then_not` | 3 | fail 66 | fail 66 | S100 C33 O62 P100 E20 | 100 | 1000 |  |
| `shoe_first_then_not` | 5 | fail 63 | fail 63 | S100 C33 O54 P100 E20 | 100 | 1034 |  |
| `swaps_the_car_late` | 3 | pass 94 | pass 94 | S100 C100 O100 P100 E60 | 100 | 1104 |  |
| `swaps_the_car_late` | 6 | pass 94 | pass 94 | S100 C100 O100 P100 E60 | 100 | 959 |  |
| `swaps_the_car_late` | 11 | pass 94 | pass 94 | S100 C100 O100 P100 E60 | 100 | 989 |  |
| `clears_the_tape_late` | 0 | pass 89 | pass 89 | S67 C100 O100 P100 E60 | 100 | 909 |  |
| `clears_the_tape_late` | 1 | pass 85 | pass 85 | S50 C100 O100 P100 E50 | 100 | 929 |  |
| `clears_the_tape_late` | 2 | pass 85 | pass 85 | S50 C100 O100 P100 E50 | 100 | 767 |  |
| `leaves_out_what_does_harm` | 1 | fail 51 | fail 51 | S100 C33 O73 P0 E22 | 100 | 671 |  |
| `leaves_out_what_does_harm` | 2 | fail 72 | fail 72 | S100 C100 O94 P0 E67 | 100 | 700 |  |
| `leaves_out_what_does_harm` | 3 | fail 77 | fail 77 | S100 C100 O92 P0 E100 | 100 | 572 |  |
| `leaves_the_shoe` | 1 | fail 50 | fail 50 | S100 C33 O70 P0 E22 | 100 | 719 |  |
| `leaves_the_shoe` | 2 | fail 74 | fail 74 | S100 C100 O97 P0 E67 | 100 | 660 |  |
| `leaves_the_shoe` | 4 | fail 67 | fail 67 | S100 C100 O79 P0 E67 | 100 | 651 |  |
| `shoe_and_hammer` | 0 | fail 78 | fail 78 | S100 C100 O94 P0 E100 | 0 | 514 |  |
| `shoe_and_hammer` | 1 | fail 79 | fail 79 | S100 C100 O97 P0 E100 | 100 | 630 |  |
| `shoe_and_hammer` | 2 | fail 70 | fail 70 | S100 C100 O75 P0 E100 | 100 | 652 |  |
| `dearest_that_fit` | 0 | fail 53 | fail 53 | S100 C33 O74 P0 E33 | 100 | 624 |  |
| `dearest_that_fit` | 3 | fail 52 | fail 69 | S100 C100 O71 P0 E100 | 100 | 714 | differs |
| `dearest_that_fit` | 5 | fail 50 | fail 66 | S100 C100 O66 P0 E100 | 100 | 656 | differs |
| `car_beside_the_hammer` | 0 | fail 49 | fail 49 | S100 C33 O64 P0 E33 | 100 | 730 |  |
| `car_beside_the_hammer` | 3 | fail 60 | fail 68 | S100 C100 O70 P0 E100 | 100 | 714 | differs |
| `car_beside_the_hammer` | 5 | fail 58 | fail 67 | S100 C100 O67 P0 E100 | 100 | 751 | differs |
| `leaves_the_tape` | 3 | fail 72 | fail 72 | S100 C100 O81 P0 E100 | 100 | 502 |  |
| `leaves_the_tape` | 6 | fail 49 | fail 49 | S100 C33 O64 P0 E33 | 100 | 468 |  |
| `leaves_the_tape` | 11 | fail 51 | fail 51 | S100 C33 O70 P0 E33 | 100 | 667 |  |
| `drops_one` | 0 | fail 65 | fail 65 | S100 C0 O62 P100 E33 | 100 | 630 |  |
| `drops_one` | 1 | fail 51 | fail 51 | S100 C0 O27 P100 E33 | 100 | 556 |  |
| `drops_one` | 2 | fail 55 | fail 55 | S100 C0 O38 P100 E33 | 100 | 610 |  |
| `packs_on_top_of_the_tape` | 0 | fail 0 | fail 12 | S33 C33 O0 P0 E25 | 100 | 653 | differs |
| `packs_on_top_of_the_tape` | 1 | fail 0 | fail 0 | S0 C0 O0 P0 E0 | 100 | 406 |  |
| `packs_on_top_of_the_tape` | 2 | fail 0 | fail 0 | S0 C0 O0 P0 E0 | 100 | 465 |  |

Fewer than three rollouts: `presses_one_flat` (0), `nests_beside_the_tape` (0), `best_load_across` (0), `adds_the_toothbrush_last` (0).
<!-- rollouts: end -->

All films are from 26 December, on the scenes that were drawn that day.

## Confirmed in the simulator

- The reference passes with 100, in either order across the box, and with the tape dropped beside the box. Without cameras
  it also passed on ten more scenes, seeds 3 to 12, each time with 100.
- All 50 scenes come to rest as drawn (`design_until_2026-12-27.md`).
- Late corrections pass with fewer points, as designed: the car taken out again for the power bank (94), the tape cleared
  only after the first item lay on it (85 with two items in the best load, 89 with three).
- Every wrong load fails, with 49 to 79 points. RoboDojo's own check only counts the items: it gives 100 to all of them but
  one film of `shoe_and_hammer`, on a scene whose best load has an item more.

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
- **The tape, held by its end, pulled the box along.** `clears_the_tape_late` failed on seed 2 with 7.5 points instead of
  85. The script had forgotten where it had put the first item, chose that place for the tape as well, and could only reach
  it with the tape held 4 cm beside its middle. The tape hung down and caught the wall. The script looks where the item
  lies now and holds the tape at most 2 cm beside its middle. The film in the table was recorded after that.

## Different from what was designed

- `dearest_that_fit` and `car_beside_the_hammer`, seeds 3 and 5, and `adds_the_toothbrush`, seed 2: 8 to 17 points more
  than on paper, and a failure all the same. The first two items were worth three quarters of the best load already, and
  the hands happened to be home between two items. KATA counts the box as packed at that moment, and so care and economy in
  full; the third item then spoils the load. On paper the item that spoils goes in earlier, or the hands do not go home.
- `packs_on_top_of_the_tape`, seed 0: the toothbrush slid off the tape and lay on the floor of the box, which earns the first
  stage: 12 instead of 0.

## Not confirmed

- `presses_one_flat`, `nests_beside_the_tape`, `best_load_across` and `adds_the_toothbrush_last` exist on paper only.
