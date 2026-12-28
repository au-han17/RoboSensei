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
| `water_then_solid` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1344 |  |
| `water_then_solid` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1442 |  |
| `water_then_solid` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1333 |  |
| `other_mug_first` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1359 |  |
| `other_mug_first` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1469 |  |
| `other_mug_first` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1359 |  |
| `solid_between` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1743 |  |
| `solid_between` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1741 |  |
| `solid_between` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1694 |  |
| `solid_before` | 0 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1346 |  |
| `solid_before` | 1 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1555 |  |
| `solid_before` | 2 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1411 |  |
| `solid_before_in_second` | 0 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1481 |  |
| `solid_before_in_second` | 1 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1411 |  |
| `solid_before_in_second` | 2 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1680 |  |
| `leaves_room` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1466 |  |
| `leaves_room` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1415 |  |
| `leaves_room` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1317 |  |
| `careful_start` | 0 | pass 92 | pass 92 | S100 C100 O100 P100 E50 | 100 | 2351 |  |
| `careful_start` | 1 | pass 92 | pass 92 | S100 C100 O100 P100 E50 | 100 | 2486 |  |
| `careful_start` | 2 | pass 92 | pass 92 | S100 C100 O100 P100 E50 | 100 | 2504 |  |
| `cylinder_for_nothing` | 3 | fail 65 | fail 65 | S0 C100 O100 P0 E100 | 100 | 1540 |  |
| `cylinder_for_nothing` | 6 | fail 65 | fail 65 | S0 C100 O100 P0 E100 | 100 | 1262 |  |
| `cylinder_for_nothing` | 11 | fail 65 | fail 65 | S0 C100 O100 P0 E100 | 100 | 1449 |  |
| `splits_and_fills_both` | 1 | fail 55 | fail 55 | S100 C26 O80 P0 E33 | 0 | 1773 |  |
| `splits_and_fills_both` | 4 | fail 55 | fail 55 | S100 C33 O80 P0 E33 | 0 | 1521 |  |
| `splits_and_fills_both` | 7 | fail 55 | fail 54 | S100 C33 O78 P0 E33 | 0 | 1565 |  |
| `empties_the_bottle` | 3 | fail 67 | fail 66 | S100 C67 O86 P0 E67 | 0 | 1263 |  |
| `empties_the_bottle` | 6 | fail 67 | fail 66 | S100 C67 O86 P0 E67 | 0 | 1263 |  |
| `empties_the_bottle` | 11 | fail 67 | fail 66 | S100 C67 O86 P0 E67 | 0 | 1237 |  |
| `only_water` | 0 | fail 55 | fail 56 | S100 C33 O81 P0 E33 | 0 | 1224 |  |
| `only_water` | 1 | fail 44 | fail 44 | S100 C33 O51 P0 E33 | 0 | 1276 |  |
| `only_water` | 2 | fail 55 | fail 56 | S100 C33 O81 P0 E33 | 0 | 1176 |  |
| `even_split` | 0 | fail 51 | fail 51 | S100 C0 O91 P0 E0 | 0 | 1174 |  |
| `even_split` | 1 | fail 40 | fail 41 | S100 C0 O64 P0 E0 | 0 | 1267 |  |
| `even_split` | 2 | fail 51 | fail 51 | S100 C0 O91 P0 E0 | 0 | 1157 |  |
| `small_cube` | 1 | fail 56 | fail 56 | S100 C33 O81 P0 E33 | 0 | 1518 |  |
| `small_cube` | 4 | fail 56 | fail 56 | S100 C33 O80 P0 E33 | 0 | 1383 |  |
| `small_cube` | 7 | fail 56 | fail 55 | S100 C33 O80 P0 E33 | 0 | 1378 |  |
| `small_cube_and_shares` | 1 | fail 53 | fail 53 | S100 C0 O95 P0 E0 | 0 | 1522 |  |
| `small_cube_and_shares` | 4 | fail 53 | fail 52 | S100 C0 O92 P0 E0 | 0 | 1365 |  |
| `small_cube_and_shares` | 7 | fail 53 | fail 52 | S100 C0 O92 P0 E0 | 0 | 1386 |  |
| `cylinder` | 0 | fail 56 | fail 56 | S100 C33 O82 P0 E33 | 0 | 1329 |  |
| `cylinder` | 2 | fail 56 | fail 56 | S100 C33 O80 P0 E33 | 0 | 1342 |  |
| `cylinder` | 5 | fail 56 | fail 56 | S100 C33 O81 P0 E33 | 0 | 1398 |  |
| `cylinder_between` | 0 | fail 80 | fail 80 | S100 C100 O100 P0 E100 | 100 | 2034 |  |
| `cylinder_between` | 2 | fail 80 | fail 80 | S100 C100 O100 P0 E100 | 100 | 1711 |  |
| `cylinder_between` | 5 | fail 80 | fail 80 | S100 C100 O100 P0 E100 | 100 | 2112 |  |
| `cylinder_before` | 0 | fail 65 | fail 65 | S0 C100 O100 P0 E100 | 100 | 1712 |  |
| `cylinder_before` | 2 | fail 65 | fail 65 | S0 C100 O100 P0 E100 | 100 | 1459 |  |
| `cylinder_before` | 5 | fail 65 | fail 65 | S0 C100 O100 P0 E100 | 100 | 1337 |  |
| `too_wide` | 0 | fail 55 | fail 58 | S100 C33 O86 P0 E33 | 0 | 1321 |  |
| `too_wide` | 1 | fail 44 | fail 44 | S100 C33 O51 P0 E33 | 0 | 1415 |  |
| `too_wide` | 2 | fail 55 | fail 57 | S100 C33 O84 P0 E33 | 0 | 1346 |  |
| `pours_beside` | 0 | fail 54 | fail 50 | S100 C0 O75 P0 E33 | 0 | 1575 |  |
| `pours_beside` | 1 | fail 77 | fail 52 | S100 C0 O80 P0 E33 | 0 | 1716 | differs |
| `pours_beside` | 2 | fail 54 | fail 54 | S100 C0 O85 P0 E33 | 0 | 1621 |  |

Fewer than three rollouts: `stops_to_look` (0), `solid_then_levels` (0), `levels_then_solid` (0), `cylinder_between_for_nothing` (0), `swaps` (0), `first_mug_off` (0), `reads_the_tilt` (0), `solid_and_no_water` (0).
<!-- rollouts: end -->

The films are from 27 December, on scenes with a stone cylinder where a cube of 3.7 cm was before (`design_until_2026-12-27.md`, "Why a
flat cylinder"). They replace all earlier ones.

## Confirmed in the simulator

- The reference passes with 100, with either mug first. Without cameras it also passed on ten more scenes, seeds 3 to 12,
  each time with 100. At most 1.0% of the water was spilled there, and each mug ended 1.5 mm from the line at most.
- Orders that the design calls equal do score the same: the stone between the two pours (100), and the first mug stopped
  short on purpose and raised with the stone last (100). Half of the line into each mug first, to see how much there is,
  costs two pours more (92.5, as designed).
- The right stone put in before any water was poured, a guess, passes with 85, in either mug.
- A stone lowered into standing water and water poured onto a stone both come out right, with the small cube (seeds 0 and 2)
  and with the cylinder (seed 1): over the 21 films that pass, each mug ends 1.2 mm from the line at most, where 3.3 are
  allowed, and at most 1.0% of the water is spilled, where 2% cost nothing.
- The cylinder where the small cube would do fails with 80, or 65 if it goes in first, although both mugs end at the line.
  RoboDojo's own check gives 100 to that and to a cylinder for nothing.
- Every other wrong stone, sharing the water without a stone, and pouring only water fail within 3 points of their design.

## Different from what was designed

One failure has other points than designed. `pours_beside` on seed 1 got 52, designed are 77. The script watches the table and
stops at about a tenth, and 11.5% went beside the mug there. The points for the plan stay only while the water that is left could
still reach both lines, and on that scene this ends between 11.0 and 11.5%. With 11.5% the paper execution gets 55 as well.
Everything else is within 4 points.

## What the films changed in the pilot

- **The flat cylinder.** Beside the cube of 3.7 cm the measured level crept by up to 1.9 mm after a pour. The cube split the
  water into pockets, and water ran off its top. No run failed because of it, but a policy that stops just inside the
  limit could have been carried over it. Beside the flat cylinder it moves by 0.4 mm at most in the films in which that
  stone is right. Put into a mug where it is not needed, it sticks out of the water, and the level still moves by up to
  0.8 mm.
- **How much is left over where the water suffices.** It was 5.0 mm in half of those scenes. `empties_the_bottle`, which
  should fail, passed there with 99 on seed 3: 2.3% was spilled, the first mug ended 0.6 mm above the line, and the second
  3.2 mm. The bottle of those scenes holds as much as it can now, and 7.0 mm are left over in all of them. The three films
  fail with 66 points now, designed are 67.
- **Pouring half as fast.** The water rose by up to 1 mm per command, and up to 3.7% of it splashed out of a dry mug. That
  cost the reference 5.5 points on seed 7, and it moved the levels of several lures away from their design. The scripts let
  it rise by 0.45 mm per command at most now, which takes about 200 commands more.
- **Pouring onto a large stone.** With the cube, the plan that puts the large stone in for nothing overfilled that mug by
  4 mm on two scenes, and got 55 points instead of 65 for a mistake that was not its own. Its script tips the bottle more slowly the second time now.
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
- `stops_to_look`, `cylinder_between_for_nothing`, `reads_the_tilt`, `first_mug_off` and `solid_and_no_water` exist on paper
  only.
