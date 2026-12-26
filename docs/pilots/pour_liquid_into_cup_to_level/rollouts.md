# pour_liquid_into_cup_to_level: rollouts

Recorded in Isaac Sim 6.1 with the scripts in `task/RoboDojo/next_gen/pilots/acts/pour_liquid_into_cup_to_level.py`. The
scripts read the poses of the things and the level in the mugs from the simulator, which a policy cannot do: a rollout
shows that an execution is possible and what it scores, not that it is easy to see. "Designed" is the score of the same
execution on paper, on the same scene. "Original check" is RoboDojo's weaker look at the final scene. A command lasts
0.04 s. The head camera's videos are in `rollouts/`, at three times the real speed. All traces are scored with the
present spec.

<!-- rollouts: begin -->
| Execution | Seed | Designed | In the simulator | Axes | Original check | Commands | Note |
| :-- | --: | :-- | :-- | :-- | --: | --: | :-- |
| `water_then_solid` | 0 | pass 100 | pass 98 | S100 C78 O100 P100 E100 | 100 | 1212 |  |
| `water_then_solid` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1261 |  |
| `water_then_solid` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1146 |  |
| `other_mug_first` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1223 |  |
| `other_mug_first` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1287 |  |
| `other_mug_first` | 2 | pass 100 | pass 97 | S100 C69 O100 P100 E100 | 100 | 1238 |  |
| `solid_between` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1547 |  |
| `solid_between` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1673 |  |
| `solid_between` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1685 |  |
| `solid_before` | 0 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1361 |  |
| `solid_before` | 1 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1574 |  |
| `solid_before` | 2 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1294 |  |
| `solid_before_in_second` | 0 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1363 |  |
| `solid_before_in_second` | 1 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1261 |  |
| `solid_before_in_second` | 2 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1285 |  |
| `leaves_room` | 0 | pass 100 | pass 100 | S100 C99 O100 P100 E100 | 100 | 1162 |  |
| `leaves_room` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1328 |  |
| `leaves_room` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1201 |  |
| `careful_start` | 0 | pass 92 | pass 92 | S100 C100 O100 P100 E50 | 100 | 2215 |  |
| `careful_start` | 1 | pass 92 | pass 92 | S100 C100 O100 P100 E50 | 100 | 2486 |  |
| `careful_start` | 2 | pass 92 | pass 92 | S100 C100 O100 P100 E50 | 100 | 2188 |  |
| `cube_for_nothing` | 3 | fail 65 | fail 65 | S0 C100 O100 P0 E100 | 100 | 1205 |  |
| `cube_for_nothing` | 6 | fail 65 | fail 65 | S0 C100 O100 P0 E100 | 100 | 1113 |  |
| `cube_for_nothing` | 11 | fail 65 | fail 53 | S0 C67 O92 P0 E67 | 0 | 1176 | differs |
| `splits_and_fills_both` | 1 | fail 53 | fail 51 | S100 C33 O70 P0 E33 | 0 | 1374 |  |
| `splits_and_fills_both` | 4 | fail 53 | fail 52 | S100 C26 O73 P0 E33 | 0 | 1359 |  |
| `splits_and_fills_both` | 7 | fail 53 | fail 51 | S100 C25 O72 P0 E33 | 0 | 1262 |  |
| `empties_the_bottle` | 3 | fail 67 | fail 88 | S100 C67 O90 P100 E67 | 0 | 1060 | differs |
| `empties_the_bottle` | 6 | fail 67 | fail 89 | S100 C67 O92 P100 E67 | 0 | 1148 | differs |
| `empties_the_bottle` | 11 | fail 67 | fail 89 | S100 C67 O93 P100 E67 | 0 | 1029 | differs |
| `only_water` | 0 | fail 55 | fail 52 | S100 C20 O75 P0 E33 | 0 | 1068 |  |
| `only_water` | 1 | fail 44 | fail 44 | S100 C33 O51 P0 E33 | 0 | 1145 |  |
| `only_water` | 2 | fail 55 | fail 54 | S100 C31 O78 P0 E33 | 0 | 973 |  |
| `even_split` | 0 | fail 51 | fail 50 | S100 C0 O87 P0 E0 | 0 | 988 |  |
| `even_split` | 1 | fail 40 | fail 40 | S100 C0 O62 P0 E0 | 0 | 1088 |  |
| `even_split` | 2 | fail 51 | fail 49 | S100 C0 O85 P0 E0 | 0 | 969 |  |
| `small_cube` | 1 | fail 55 | fail 54 | S100 C33 O77 P0 E33 | 0 | 1269 |  |
| `small_cube` | 4 | fail 54 | fail 51 | S100 C29 O69 P0 E33 | 0 | 1286 |  |
| `small_cube` | 7 | fail 54 | fail 51 | S100 C26 O72 P0 E33 | 0 | 1159 |  |
| `small_cube_and_shares` | 1 | fail 53 | fail 51 | S100 C0 O90 P0 E0 | 0 | 1245 |  |
| `small_cube_and_shares` | 4 | fail 53 | fail 50 | S100 C0 O88 P0 E0 | 0 | 1203 |  |
| `small_cube_and_shares` | 7 | fail 53 | fail 49 | S100 C0 O85 P0 E0 | 0 | 1101 |  |
| `large_cube` | 0 | fail 53 | fail 53 | S100 C22 O76 P0 E33 | 0 | 1245 |  |
| `large_cube` | 2 | fail 53 | fail 54 | S100 C21 O79 P0 E33 | 0 | 1223 |  |
| `large_cube` | 5 | fail 53 | fail 54 | S100 C22 O80 P0 E33 | 0 | 1201 |  |
| `large_cube_between` | 0 | fail 80 | fail 80 | S100 C100 O100 P0 E100 | 100 | 1728 |  |
| `large_cube_between` | 2 | fail 80 | fail 80 | S100 C100 O100 P0 E100 | 100 | 1665 |  |
| `large_cube_between` | 5 | fail 80 | fail 80 | S100 C100 O100 P0 E100 | 100 | 1690 |  |
| `large_cube_before` | 0 | fail 65 | fail 64 | S0 C85 O100 P0 E100 | 100 | 1291 |  |
| `large_cube_before` | 2 | fail 65 | fail 65 | S0 C100 O100 P0 E100 | 100 | 1427 |  |
| `large_cube_before` | 5 | fail 65 | fail 65 | S0 C100 O100 P0 E100 | 100 | 1237 |  |
| `too_wide` | 0 | fail 55 | fail 56 | S100 C30 O82 P0 E33 | 0 | 1231 |  |
| `too_wide` | 1 | fail 44 | fail 43 | S100 C33 O50 P0 E33 | 0 | 1214 |  |
| `too_wide` | 2 | fail 55 | fail 56 | S100 C33 O82 P0 E33 | 0 | 1117 |  |
| `pours_beside` | 0 | fail 54 | fail 50 | S100 C0 O74 P0 E33 | 0 | 1575 |  |
| `pours_beside` | 1 | fail 50 | fail 47 | S100 C0 O68 P0 E33 | 0 | 1524 |  |
| `pours_beside` | 2 | fail 54 | fail 51 | S100 C0 O78 P0 E33 | 0 | 1550 |  |

Fewer than three rollouts: `stops_to_look` (0), `solid_then_levels` (0), `levels_then_solid` (0), `cube_between_for_nothing` (0), `swaps` (0), `first_mug_off` (0), `reads_the_tilt` (0), `solid_and_no_water` (0).
<!-- rollouts: end -->

The films are from 26 December, on the scenes drawn after the fifth round of reviews. `cube_for_nothing` and
`empties_the_bottle` on seeds 3 and 11 were recorded again that night, after the bottle of those scenes had been filled up
(see below).

## Confirmed in the simulator

- The reference passes with 97 to 100, with either mug first. Without cameras the
  reference also passed on ten more scenes, seeds 3 to 12, each time with 100. At most 1.1% of the water was spilled there,
  and each mug ended 1.3 mm from the line at most.
- Orders that the design calls equal do score the same: the stone between the two pours (100), and the first mug stopped
  short on purpose and raised with the stone last (100). Half of the line into each mug first, to see how much there is,
  costs two pours more (92.5, as designed).
- The right stone put in before any water was poured, a guess, passes with 85, in either mug.
- A stone lowered into standing water and water poured onto a stone both come out right, with the small cube (seeds 0 and 2)
  and with the 3.7 cm cube (seed 1): over the 21 films that pass, each mug ends 2.4 mm from the line at most, where 3.3 are
  allowed.
- The 3.7 cm cube where the small one would do fails with 80, or 65 if it goes in first, although both mugs end at the line.
  RoboDojo's own check gives 100 to that and to a cube for nothing.
- Every other wrong stone, sharing the water without a stone, and pouring only water fail within 5 points of their design.

## Different from what was designed

- **The reference spills a little.** The design allows 2% for nothing. In 3 of the 21 films that pass, 2.0 to 2.9% splashed
  out, which costs up to 3 points. 5% would fail.
- `empties_the_bottle`: 88 to 89 points instead of 67, and a failure all the same. The second mug ends 5.3 to 6.2 mm above
  the line instead of 7, because 1 to 2% of the water is spilled. So the levels of both mugs add up to within 6.6 mm of
  twice the line, and the plan counts in full: pouring from mug to mug could still put both right.
- `cube_for_nothing`, seed 11: 53 points instead of 65. The script poured 5.7 mm too much into the mug with the stone, where
  the water rises about twice as fast. The needless stone fails the episode anyway.

## What the films changed in the pilot

- **How much is left over where the water suffices.** It was 5.0 mm in half of those scenes. `empties_the_bottle`, which
  should fail, passed there with 99 on seed 3: 2.3% was spilled, the first mug ended 0.6 mm above the line, and the second
  3.2 mm. The bottle of those scenes holds as much as it can now, and 7.0 mm are left over in all of them.
- **The hand that sets a stone down has to get home.** After `solid_before` had put its stone into the mug, the hand drove
  through the standing bottle on its way back and knocked it over, on seeds 0 and 1 (0 points instead of 85). The script had
  rehearsed setting the stone down but not the way home. It does both now; the films in the table were recorded after that.
- **Reading the level.** It is read from the highest particles in 5 mm columns, and for a step or two the front of the jet
  read as a full mug. Water counts as a surface only once it covers half of the floor that is free.
- **Reaching the line.** The splash of a stone passed the line for up to 0.15 s and completed a stage of runs that failed. A
  mug has reached the line only once its water was there for half a second in all.
- **The post is gone.** It was a fourth stone, taller than the mug, and 11 to 56% of a pour went over the rim along it.
- **The scripts.** The first `pours_beside` tipped the bottle too little, spilled nothing and rightly scored 100. It watches
  the table now and spills about a tenth. The arm has bands of a few degrees that it cannot tip the bottle through, and a
  hand on its way to a stone once knocked the bottle over; the scripts avoid both now.

## Not confirmed

- `swaps`: this gripper cannot take a stone out of a mug again.
- `solid_then_levels` and `levels_then_solid`: nobody has scripted a pour from mug to mug.
- `stops_to_look`, `cube_between_for_nothing`, `reads_the_tilt`, `first_mug_off` and `solid_and_no_water` exist on paper
  only.
