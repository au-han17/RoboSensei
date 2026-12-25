# pour_liquid_into_cup_to_level: rollouts

**Out of date:** recorded before 26 December, when the scenes were drawn again. New rollouts are being recorded.

Recorded in Isaac Sim 6.1 with the scripts in `task/RoboDojo/next_gen/pilots/acts/pour_liquid_into_cup_to_level.py`. The
scripts read the poses of the things and the level in the mugs from the simulator, which a policy cannot do: a rollout
shows that an execution is possible and what it scores, not that it is easy to see. "Designed" is the score of the same
execution on paper, on the same scene. "Original check" is RoboDojo's weaker look at the final scene. A command lasts
0.04 s. The head camera's videos are in `rollouts/`, at three times the real speed. All traces are scored with the
present spec.

<!-- rollouts: begin -->
| Execution | Seed | Designed | In the simulator | Axes | Original check | Commands | Note |
| :-- | --: | :-- | :-- | :-- | --: | --: | :-- |
| `water_then_solid` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1182 |  |
| `water_then_solid` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1233 |  |
| `water_then_solid` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1213 |  |
| `other_mug_first` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1629 |  |
| `other_mug_first` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1618 |  |
| `other_mug_first` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1519 |  |
| `solid_between` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1687 |  |
| `solid_between` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1849 |  |
| `solid_between` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1474 |  |
| `pours_onto_the_post` | 5 | fail 47 | fail 53 | S100 C0 O82 P0 E33 | 0 | 1570 | differs |
| `pours_onto_the_post` | 18 | fail 47 | fail 79 | S100 C0 O97 P100 E33 | 0 | 1695 | differs |
| `pours_onto_the_post` | 23 | fail 46 | pass 91 | S100 C12 O100 P100 E100 | 100 | 1864 | differs |
| `solid_before` | 0 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1512 |  |
| `solid_before` | 1 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1399 |  |
| `solid_before` | 2 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1458 |  |
| `solid_before_in_second` | 0 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1575 |  |
| `solid_before_in_second` | 1 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1513 |  |
| `solid_before_in_second` | 2 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1458 |  |
| `leaves_room` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1614 |  |
| `leaves_room` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1523 |  |
| `leaves_room` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1459 |  |
| `large_cube_before` | 0 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1361 |  |
| `large_cube_before` | 2 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1326 |  |
| `large_cube_before` | 5 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1377 |  |
| `careful_start` | 0 | pass 92 | pass 92 | S100 C100 O100 P100 E50 | 100 | 2445 |  |
| `careful_start` | 1 | pass 92 | pass 92 | S100 C100 O100 P100 E50 | 100 | 2689 |  |
| `careful_start` | 2 | pass 92 | pass 92 | S100 C100 O100 P100 E50 | 100 | 2178 |  |
| `cube_for_nothing` | 3 | fail 65 | fail 65 | S0 C100 O100 P0 E100 | 100 | 1384 |  |
| `cube_for_nothing` | 6 | fail 65 | fail 65 | S0 C100 O100 P0 E100 | 100 | 1435 |  |
| `cube_for_nothing` | 8 | fail 65 | fail 65 | S0 C100 O100 P0 E100 | 100 | 1349 |  |
| `splits_and_fills_both` | 7 | fail 80 | fail 80 | S100 C100 O100 P0 E100 | 100 | 1633 |  |
| `splits_and_fills_both` | 35 | fail 80 | fail 71 | S100 C67 O98 P0 E67 | 0 | 1535 | differs |
| `splits_and_fills_both` | 41 | fail 80 | fail 80 | S100 C100 O100 P0 E100 | 100 | 1745 |  |
| `empties_the_bottle` | 3 | fail 89 | fail 88 | S100 C67 O91 P100 E67 | 0 | 1484 |  |
| `empties_the_bottle` | 6 | fail 67 | fail 66 | S100 C67 O86 P0 E67 | 0 | 1504 |  |
| `empties_the_bottle` | 8 | fail 89 | fail 89 | S100 C67 O94 P100 E67 | 0 | 1519 |  |
| `only_water` | 0 | fail 55 | fail 55 | S100 C33 O79 P0 E33 | 0 | 1453 |  |
| `only_water` | 1 | fail 43 | fail 43 | S100 C33 O50 P0 E33 | 0 | 1453 |  |
| `only_water` | 2 | fail 54 | fail 55 | S100 C33 O79 P0 E33 | 0 | 1498 |  |
| `even_split` | 0 | fail 51 | fail 52 | S100 C0 O92 P0 E0 | 0 | 1469 |  |
| `even_split` | 1 | fail 39 | fail 40 | S100 C0 O61 P0 E0 | 0 | 1436 |  |
| `even_split` | 2 | fail 50 | fail 51 | S100 C0 O89 P0 E0 | 0 | 1366 |  |
| `small_cube` | 1 | fail 54 | fail 55 | S100 C33 O79 P0 E33 | 0 | 1582 |  |
| `small_cube` | 4 | fail 54 | fail 55 | S100 C33 O79 P0 E33 | 0 | 1595 |  |
| `small_cube` | 7 | fail 54 | fail 55 | S100 C33 O79 P0 E33 | 0 | 1495 |  |
| `small_cube_and_shares` | 1 | fail 53 | fail 53 | S100 C0 O94 P0 E0 | 0 | 1352 |  |
| `small_cube_and_shares` | 4 | fail 53 | fail 51 | S100 C0 O89 P0 E0 | 0 | 1201 |  |
| `small_cube_and_shares` | 7 | fail 53 | fail 50 | S100 C0 O88 P0 E0 | 0 | 1098 |  |
| `post` | 7 | fail 53 | fail 53 | S100 C33 O73 P0 E33 | 0 | 1097 |  |
| `post` | 12 | fail 53 | fail 52 | S100 C33 O72 P0 E33 | 0 | 1203 |  |
| `post` | 22 | fail 53 | fail 53 | S100 C33 O75 P0 E33 | 0 | 1224 |  |
| `post_before` | 7 | fail 25 | fail 25 | S0 C0 O50 P0 E33 | 0 | 1181 |  |
| `post_before` | 12 | fail 25 | fail 25 | S0 C0 O50 P0 E33 | 0 | 1206 |  |
| `post_before` | 22 | fail 25 | fail 25 | S0 C0 O50 P0 E33 | 0 | 1172 |  |
| `large_cube` | 0 | fail 53 | fail 54 | S100 C33 O77 P0 E33 | 0 | 1217 |  |
| `large_cube` | 2 | fail 54 | fail 53 | S100 C33 O74 P0 E33 | 0 | 1181 |  |
| `large_cube` | 5 | fail 53 | fail 54 | S100 C26 O78 P0 E33 | 0 | 1195 |  |
| `too_wide` | 1 | fail 43 | fail 44 | S100 C33 O51 P0 E33 | 0 | 1222 |  |
| `too_wide` | 2 | fail 54 | fail 56 | S100 C33 O82 P0 E33 | 0 | 1108 |  |
| `too_wide` | 4 | fail 44 | fail 43 | S100 C31 O50 P0 E33 | 0 | 1200 |  |
| `pours_beside` | 0 | fail 54 | fail 53 | S100 C0 O82 P0 E33 | 0 | 1460 |  |
| `pours_beside` | 1 | fail 48 | fail 44 | S100 C0 O60 P0 E33 | 0 | 1528 |  |
| `pours_beside` | 2 | fail 54 | fail 54 | S100 C0 O85 P0 E33 | 0 | 1381 |  |

Fewer than three rollouts: `stops_to_look` (0), `large_cube_between` (0), `solid_then_levels` (0), `levels_then_solid` (0), `cube_between_for_nothing` (0), `swaps` (0), `first_mug_off` (0), `reads_the_tilt` (0), `solid_and_no_water` (0).
<!-- rollouts: end -->

## Confirmed in the simulator

- The reference passes with 100, with either mug first. Without cameras it passed on 20 of 20 seeds with 99 to 100.
- Orders that the design calls equal do score the same: a cube into the dry mug before the second pour (100), and the first
  mug stopped short on purpose and raised with the stone last (100). Half of the line into each mug first, to see how much
  there is, costs two pours more (92.5, as designed).
- A cube in before any water was poured, a guess, passes with 85.
- Every wrong stone, sharing the water without a stone, emptying the bottle and pouring only water fail within 5 points of
  their design. RoboDojo's own check gives 100 to a cube for nothing and to two stones where one is enough.

## Different from what was designed

- **Water splashes off the post.** It stands higher than the rim. Over nine runs, three of them without cameras, 11 to 56% of
  the second pour went over it, 5 to 23% of all the water. On paper it had all gone in. The paper version loses the average
  now, a third, which made `post_before` agree (25 instead of 38). `pours_onto_the_post`, where the post is the right stone,
  varies around it: 53, 79 and a pass with 91.
- `splits_and_fills_both`, seed 35: the first mug ended 3.9 mm above the line, where 3.3 are allowed, so the last stage does
  not count: 71 instead of 80. It fails either way, because of the second stone.

## What the films changed in the pilot

- **Reading the level.** It is read from the highest particles in 5 mm columns, and for a step or two the front of the jet
  read as a full mug. Water counts as a surface only once it covers half of the floor that is free. The first version of
  that rule read 0 under a cube that rests on the rim; the `too_wide` films were recorded again after it was corrected.
- **Reaching the line.** The splash of a stone passed the line for up to 0.15 s and completed a stage of runs that failed. A
  mug has reached the line only once its water was there for half a second in all. Six films lose about 8 points by that
  rule. No verdict changed.
- **The scripts.** The first `pours_beside` tipped the bottle too little, spilled nothing and rightly scored 100. It watches
  the table now and spills about a tenth. The arm has bands of a few degrees that it cannot tip the bottle through, and a
  hand on its way to a stone once knocked the bottle over (seed 10); the scripts avoid both now.

Most films were recorded before the last of these changes. Their traces are scored with the present spec, but the level in
them was read the old way, with the jet's one or two false steps.

## Not confirmed

- `swaps`: this gripper cannot take a stone out of a mug again.
- `solid_then_levels` and `levels_then_solid`: nobody has scripted a pour from mug to mug.
- `stops_to_look`, `large_cube_between`, `cube_between_for_nothing`, `reads_the_tilt`, `first_mug_off` and
  `solid_and_no_water` exist on paper only.
- Pouring past the post, into the free part of the mug, was not tried.
