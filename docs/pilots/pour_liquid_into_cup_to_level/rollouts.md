# pour_liquid_into_cup_to_level: rollouts

Recorded in Isaac Sim 6.1 with the scripts in `task/RoboDojo/next_gen/pilots/acts/pour_liquid_into_cup_to_level.py`. The
scripts read the poses of the things and the level in the mugs from the simulator, which a policy cannot do: a rollout
shows that an execution is possible and what it scores, not that it is easy to see. "Designed" is the score of the same
execution on paper, on the same scene. "Original check" is RoboDojo's weaker look at the final scene. A command lasts
0.04 s. The head camera's videos are in `rollouts/`, at three times the real speed. All traces are scored with the
present spec.

**Out of date:** recorded before the 3.7 cm cube became a flat cylinder on 27 December. New films are being recorded.

<!-- rollouts: begin -->
| Execution | Seed | Designed | In the simulator | Axes | Original check | Commands | Note |
| :-- | --: | :-- | :-- | :-- | --: | --: | :-- |
| `water_then_solid` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1312 |  |
| `water_then_solid` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1438 |  |
| `water_then_solid` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1336 |  |
| `other_mug_first` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1355 |  |
| `other_mug_first` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1431 |  |
| `other_mug_first` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1398 |  |
| `solid_between` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1910 |  |
| `solid_between` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1768 |  |
| `solid_between` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1644 |  |
| `solid_before` | 0 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1453 |  |
| `solid_before` | 1 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1383 |  |
| `solid_before` | 2 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1405 |  |
| `solid_before_in_second` | 0 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1400 |  |
| `solid_before_in_second` | 1 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1446 |  |
| `solid_before_in_second` | 2 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1303 |  |
| `leaves_room` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1257 |  |
| `leaves_room` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1431 |  |
| `leaves_room` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1433 |  |
| `careful_start` | 0 | pass 92 | pass 92 | S100 C100 O100 P100 E50 | 100 | 2382 |  |
| `careful_start` | 1 | pass 92 | pass 92 | S100 C100 O100 P100 E50 | 100 | 2541 |  |
| `careful_start` | 2 | pass 92 | pass 92 | S100 C100 O100 P100 E50 | 100 | 2249 |  |
| `cube_for_nothing` | 3 | fail 65 | fail 65 | S0 C100 O100 P0 E100 | 100 | 1977 |  |
| `cube_for_nothing` | 6 | fail 65 | fail 65 | S0 C100 O100 P0 E100 | 100 | 1512 |  |
| `cube_for_nothing` | 11 | fail 65 | fail 65 | S0 C100 O100 P0 E100 | 100 | 1368 |  |
| `splits_and_fills_both` | 1 | fail 53 | fail 51 | S100 C33 O70 P0 E33 | 0 | 1580 |  |
| `splits_and_fills_both` | 4 | fail 53 | fail 53 | S100 C33 O74 P0 E33 | 0 | 1596 |  |
| `splits_and_fills_both` | 7 | fail 53 | fail 53 | S100 C33 O73 P0 E33 | 0 | 1490 |  |
| `empties_the_bottle` | 3 | fail 67 | fail 66 | S100 C67 O86 P0 E67 | 0 | 1257 |  |
| `empties_the_bottle` | 6 | fail 67 | fail 66 | S100 C67 O86 P0 E67 | 0 | 1276 |  |
| `empties_the_bottle` | 11 | fail 67 | fail 66 | S100 C67 O87 P0 E67 | 0 | 1182 |  |
| `only_water` | 0 | fail 55 | fail 56 | S100 C33 O81 P0 E33 | 0 | 1169 |  |
| `only_water` | 1 | fail 44 | fail 44 | S100 C33 O51 P0 E33 | 0 | 1266 |  |
| `only_water` | 2 | fail 55 | fail 56 | S100 C33 O81 P0 E33 | 0 | 1166 |  |
| `even_split` | 0 | fail 51 | fail 52 | S100 C0 O93 P0 E0 | 0 | 1193 |  |
| `even_split` | 1 | fail 40 | fail 41 | S100 C0 O64 P0 E0 | 0 | 1254 |  |
| `even_split` | 2 | fail 51 | fail 51 | S100 C0 O91 P0 E0 | 0 | 1165 |  |
| `small_cube` | 1 | fail 55 | fail 54 | S100 C33 O78 P0 E33 | 0 | 1455 |  |
| `small_cube` | 4 | fail 54 | fail 54 | S100 C33 O76 P0 E33 | 0 | 1402 |  |
| `small_cube` | 7 | fail 54 | fail 54 | S100 C33 O77 P0 E33 | 0 | 1301 |  |
| `small_cube_and_shares` | 1 | fail 53 | fail 54 | S100 C0 O97 P0 E0 | 0 | 1440 |  |
| `small_cube_and_shares` | 4 | fail 53 | fail 52 | S100 C0 O92 P0 E0 | 0 | 1410 |  |
| `small_cube_and_shares` | 7 | fail 53 | fail 52 | S100 C0 O93 P0 E0 | 0 | 1293 |  |
| `large_cube` | 0 | fail 53 | fail 53 | S100 C33 O74 P0 E33 | 0 | 1379 |  |
| `large_cube` | 2 | fail 53 | fail 52 | S100 C33 O73 P0 E33 | 0 | 1335 |  |
| `large_cube` | 5 | fail 53 | fail 53 | S100 C33 O74 P0 E33 | 0 | 1397 |  |
| `large_cube_between` | 0 | fail 80 | fail 80 | S100 C100 O100 P0 E100 | 100 | 1821 |  |
| `large_cube_between` | 2 | fail 80 | fail 80 | S100 C100 O100 P0 E100 | 100 | 1816 |  |
| `large_cube_between` | 5 | fail 80 | fail 80 | S100 C100 O100 P0 E100 | 100 | 1867 |  |
| `large_cube_before` | 0 | fail 65 | fail 65 | S0 C100 O100 P0 E100 | 100 | 1669 |  |
| `large_cube_before` | 2 | fail 65 | fail 65 | S0 C100 O100 P0 E100 | 100 | 1704 |  |
| `large_cube_before` | 5 | fail 65 | fail 65 | S0 C100 O100 P0 E100 | 100 | 1413 |  |
| `too_wide` | 0 | fail 55 | fail 58 | S100 C33 O86 P0 E33 | 0 | 1345 |  |
| `too_wide` | 1 | fail 44 | fail 43 | S100 C33 O50 P0 E33 | 0 | 1415 |  |
| `too_wide` | 2 | fail 55 | fail 56 | S100 C33 O80 P0 E33 | 0 | 1291 |  |
| `pours_beside` | 0 | fail 54 | fail 52 | S100 C0 O81 P0 E33 | 0 | 1554 |  |
| `pours_beside` | 1 | fail 50 | fail 46 | S100 C0 O65 P0 E33 | 0 | 1707 |  |
| `pours_beside` | 2 | fail 54 | fail 55 | S100 C0 O86 P0 E33 | 0 | 1556 |  |

Fewer than three rollouts: `stops_to_look` (0), `solid_then_levels` (0), `levels_then_solid` (0), `cube_between_for_nothing` (0), `swaps` (0), `first_mug_off` (0), `reads_the_tilt` (0), `solid_and_no_water` (0).
<!-- rollouts: end -->

The films are from 27 December, on the scenes drawn after the fifth round of reviews. They replace those of the day before,
after two changes: the bottle holds more where the water suffices, and the scripts pour half as fast (see below).

## Confirmed in the simulator

- The reference passes with 100, with either mug first. Without cameras it also passed on ten more scenes, seeds 3 to 12,
  each time with 100. At most 1.1% of the water was spilled there, and each mug ended 1.3 mm from the line at most.
- Orders that the design calls equal do score the same: the stone between the two pours (100), and the first mug stopped
  short on purpose and raised with the stone last (100). Half of the line into each mug first, to see how much there is,
  costs two pours more (92.5, as designed).
- The right stone put in before any water was poured, a guess, passes with 85, in either mug.
- A stone lowered into standing water and water poured onto a stone both come out right, with the small cube (seeds 0 and 2)
  and with the 3.7 cm cube (seed 1): over the 21 films that pass, each mug ends 1.5 mm from the line at most, where 3.3 are
  allowed, and at most 0.7% of the water is spilled, where 2% cost nothing.
- The 3.7 cm cube where the small one would do fails with 80, or 65 if it goes in first, although both mugs end at the line.
  RoboDojo's own check gives 100 to that and to a cube for nothing.
- Every other wrong stone, sharing the water without a stone, and pouring only water fail within 5 points of their design.

## Different from what was designed

Nothing in the verdicts, and every film lies within 5 points of its design. One thing the design did not foresee:

- **Beside the 3.7 cm cube the level creeps.** The cube nearly fills the mug (5.2 cm from corner to corner, the mug is
  5.8 cm wide) and divides the water into three or four pockets. The simulated water seeps through the narrow gaps only
  slowly: right after the pour one pocket stood 10 to 12 mm lower than the others in two runs in which the water was
  recorded column by column. The level is the middle value over all columns, so it goes on moving while the pockets even
  out: by 1.1 mm (median) and 1.7 mm at most, up or down, for 200 to 500 commands. In every other mug it stays within
  0.3 mm. The tolerance is 3.3 mm. In all runs that should pass, the mugs ended within 1.5 mm of the line; a policy that
  stops just inside the limit could still be carried over it, or back. A smaller large cube would cure it, but it would
  push up less water, so the scenes would have to be designed again. That has not been done.

## What the films changed in the pilot

- **How much is left over where the water suffices.** It was 5.0 mm in half of those scenes. `empties_the_bottle`, which
  should fail, passed there with 99 on seed 3: 2.3% was spilled, the first mug ended 0.6 mm above the line, and the second
  3.2 mm. The bottle of those scenes holds as much as it can now, and 7.0 mm are left over in all of them. The three films
  fail with 66 points now, one less than designed.
- **Pouring half as fast.** The water rose by up to 1 mm per command, and up to 3.7% of it splashed out of a dry mug. That
  cost the reference 5.5 points on seed 7, and it moved the levels of several lures away from their design. The scripts let
  it rise by 0.45 mm per command at most now, which takes about 200 commands more.
- **Pouring onto a large stone.** `cube_for_nothing` overfilled the mug with the stone by 4 mm on seeds 3 and 11, and got 55
  points instead of 65 for a mistake that was not its own. Its script tips the bottle more slowly the second time now.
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
