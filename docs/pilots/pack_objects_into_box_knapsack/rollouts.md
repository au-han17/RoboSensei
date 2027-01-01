# pack_objects_into_box_knapsack: rollouts

Recorded in Isaac Sim 6.1 on 2 January 2027 with the scripts in `task/RoboDojo/next_gen/pilots/acts/pack_objects_into_box_knapsack.py`, ten scenes side by side in one simulator. The scripts read
the places of the things from the simulator, which a policy cannot do: a rollout shows that an execution is possible and what it scores, not that it is easy to see. How it goes with the tools that
the tested models get is told below. "Designed" is the score of the same execution on paper, in the same scene. "Original check" is RoboDojo's weaker look at the final scene. A command lasts 0.04 s.
The head camera's videos are in `rollouts/`, at three times the real speed. What was recorded with the design before is in `rollouts_until_2026-12-31.md`.

Of the scenes 0 to 9, kind 1 are 3, 6 and 8, kind 2 are 0, 2 and 5, kind 3 are 1, 4, 7 and 9.

<!-- rollouts: begin -->
| Execution | Scene | Designed | In the simulator | Points in percent | Original check | Commands | Note |
| :-- | --: | :-- | :-- | :-- | --: | --: | :-- |
| `best_box` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1179 |  |
| `best_box` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1273 |  |
| `best_box` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1245 |  |
| `best_box` | 3 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1251 |  |
| `best_box` | 4 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1355 |  |
| `best_box` | 5 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1190 |  |
| `best_box` | 6 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1295 |  |
| `best_box` | 7 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1191 |  |
| `best_box` | 8 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1359 |  |
| `best_box` | 9 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1347 |  |
| `another_best_order` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1467 |  |
| `from_the_other_side` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1311 |  |
| `tries_the_dearest_first` | 6 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1940 |  |
| `drops_the_car` | 9 | fail 51 | fail 51 | S100 C0 O77 P100 E100 | 100 | 1432 |  |
| `brushes_along_the_shoe` | 5 | fail 52 | fail 52 | S0 C100 O80 P100 E100 | 100 | 1407 |  |
| `soils_it_by_hand` | 2 | fail 52 | fail 52 | S0 C100 O80 P100 E100 | 100 | 1402 |  |
| `in_another_order` | 5 | fail 39 | fail 39 | S100 C100 O98 P0 E100 | 100 | 1359 |  |
| `toothbrush_next_to_the_shoe` | 8 | fail 30 | fail 30 | S100 C100 O74 P0 E100 | 100 | 1207 |  |
| `dearest_three` | 2 | fail 36 | fail 36 | S100 C100 O91 P0 E100 | 0 | 867 |  |
| `leaves_the_dirty_shoe` | 7 | fail 36 | fail 36 | S100 C100 O90 P0 E100 | 0 | 868 |  |
| `four_of_the_base_task` | 3 | fail 38 | fail 38 | S100 C100 O95 P0 E100 | 100 | 1570 |  |
| `bank_instead_of_the_car` | 1 | fail 37 | fail 37 | S100 C100 O93 P0 E100 | 100 | 1196 |  |
| `leaves_the_car` | 0 | fail 34 | fail 34 | S100 C100 O84 P0 E100 | 100 | 1184 |  |
| `something_on_top` | 4 | fail 56 | fail 56 | S100 C100 O90 P100 E100 | 100 | 1735 |  |
| `presses_them_in` | 3 | fail 32 | fail 32 | S100 C25 O79 P0 E100 | 100 | 1633 |  |
| `misses_the_box` | 6 | fail 32 | fail 32 | S100 C100 O80 P0 E100 | 0 | 1041 |  |
| `one_hand_stays_out` | 9 | fail 56 | fail 56 | S100 C100 O90 P100 E100 | 100 | 1365 |  |

Of the executions that the robot can carry out, fewer than three rollouts: `another_best_order` (1), `from_the_other_side` (1), `tries_the_dearest_first` (1), `drops_the_car` (1), `brushes_along_the_shoe` (1), `soils_it_by_hand` (1), `in_another_order` (1), `toothbrush_next_to_the_shoe` (1), `dearest_three` (1), `leaves_the_dirty_shoe` (1), `four_of_the_base_task` (1), `bank_instead_of_the_car` (1), `leaves_the_car` (1), `something_on_top` (1), `presses_them_in` (1), `misses_the_box` (1), `one_hand_stays_out` (1).
<!-- rollouts: end -->

## Confirmed in the simulator

- **The intended way passes in ten of ten scenes with 100 points.** It takes 47 to 54 s of robot time; the instruction allows 300 s. Nothing in the box sticks up by more than 0.5 cm at the end, and by more than 0.8 cm through the tools of the agents; 1 cm is allowed.
- **What is meant to count the same does:** the other right order (scene 0), the row begun at the other wall (scene 1), and trying the dearest things first and taking one out again (scene 6). 100 points each.
- **Every mistake fails, with the points of the design.** Fourteen were played, one scene each, and each gets exactly the points that were calculated for it.
- **What does not fit does not go in by force.** In `presses_them_in` the hand lays the toy car on the other three of the four dearest things and presses. In the end the car sticks up by 4.9 cm. Before the films each thing was
  pressed from above with 50 N, in the layouts that overlap least, 27 times in all: the last one stuck up by 3.4 cm at least.
- **All 50 saved scenes stand still from the start,** and a robot that does nothing gets 0 points.

## Different from what was designed

- **Pressing does more harm than on paper.** In `presses_them_in` the hand shoves the box 7 cm aside, and the toy car goes down by 10 cm in several small falls, the longest one of 4.5 cm. The score stays the designed one, for it counts what lies flat.
- **The box gives way a little.** A hand that lays something down or pushes it moves the box by up to 1.7 cm in the films that pass, and by up to 4.9 cm through the tools of the agents. That costs nothing. The page of an episode says it from 3 cm on.

## Corrected on the way

All of these were faults of the scripts. Sizes, scenes and scoring were not touched for them.

The ten films of the intended way are newer than the mending of the hammer below, the other seventeen are some hours older. Two things came after all films: the last look at what rolled away, and that a last thing that slid far is laid again
where it was meant to lie, not just 4 mm further. In the ten films neither would have changed anything. The second has been tried on paper only, for the last runs did not need it.

- **The shoe hangs askew in the fingers,** by 6 to 16 degrees in 20 carries, so that one end is up to 2.6 cm lower than the other. Twice it caught a flap and pushed the box away, once by 36 cm (13 points). Now it goes in over the
  low walls at the sides, and keeps more height.
- **The toy car slipped out of the fingers** and fell 13 cm: everything in place, but broken, 50.9 points. It was held away from its middle. Three centimetres above the table it was already askew by 3.8 degrees, against 0.6 at
  most in 13 good carries. Now the hand looks there, puts it down and takes it elsewhere. A fall of less than 5 cm breaks nothing.
- **The hammer turned in the fingers.** Held 8 mm beside the point where it balances, it hung at 28 degrees after 3 cm, was lost on the rim and stood upright in the box. The hand shoved the box while it tried to take it again (25.9 points,
  scene 8 of the first films). In 16 good carries it hung at 4 degrees at most. Now it is held closer to that point, and the hand looks, as with the car.
- **The hammer turned when it was pushed.** Pushed at the middle of its handle it came to rest up to 10 degrees askew. Once the shoe came to lie on the handle (40.4 points), and once one end of the power bank on the claw, 1.3 cm up (48.6 points,
  scene 3 of the second films). Now it is pushed where it balances. And if the last thing leans, the hand takes it again and lays it 4 mm further.
- **Closed fingers that press on the toy car** caught in it and lifted it out of the box, up to 31 cm high (21.5 and 25.7 points instead of 31.6). Now the two fingers press 7 cm apart.
- **One push is not always enough.** Through the tools of the agents the shoe once stopped short of the wall, and the last thing found no room (22.9 points). Three times a push on one side jerked the light box so that the toothbrush
  rolled 2.0 to 3.3 cm away from the wall on the other side, and again there was no room for the last thing (22.9 and twice 25.9 points). In the films it rolled 1 cm at most. Now the script looks before the last thing and pushes again what
  lies more than 1.2 cm from where it belongs.

## Through the agents' tools

Played through the same program as the tested models, with the clock of five minutes that counts thinking and moving: three runs from the evening of 1 January to the morning of 2 January 2027, ten scenes side by side. The script was
told after every call where the things really are; for that the program was changed in a copy of the repository. A model has to read it from the pictures. So this shows that the task can be done with the tools and how much it takes, not
that it is easy to see. "Rounded" means places to half a centimetre and angles to five degrees, and finer only where the arm could not reach the rounded pose.

**The best box with the final script:** 10 of 10 episodes pass. The scenes 1, 2 and 8 had passed in the runs before, so every one of the ten scenes has passed with exact numbers.

| Scene | Kind | Numbers | Points | Calls | Moving | Thinking |
| --: | --: | :-- | --: | --: | --: | --: |
| 0 | 2 | exact | 100.0 | 101 | 67 s | 8 s |
| 3 | 1 | exact | 100.0 | 114 | 78 s | 4 s |
| 4 | 3 | exact | 100.0 | 119 | 89 s | 17 s |
| 5 | 2 | exact | 100.0 | 92 | 68 s | 6 s |
| 6 | 1 | exact | 100.0 | 118 | 81 s | 7 s |
| 7 | 3 | exact | 100.0 | 112 | 75 s | 25 s |
| 9 | 3 | exact | 100.0 | 109 | 78 s | 24 s |
| 0 | 2 | rounded | 100.0 | 94 | 63 s | 6 s |
| 3 | 1 | rounded | 100.0 | 121 | 76 s | 4 s |
| 9 | 3 | rounded | 100.0 | 114 | 76 s | 23 s |

**The two runs before:** 5 of 7 and 6 of 10 episodes of the best box passed, all with 100 points. What failed were faults of the script; each of these scenes has passed since.

| Run | Scene | Kind | Numbers | Points | What went wrong |
| --: | --: | --: | :-- | --: | :-- |
| 1 | 4 | 3 | rounded | 22.9 | a push stopped short of the wall, and the toy car found no room |
| 1 | 8 | 1 | exact | 14.8 | the shoe caught a flap and pushed the box 4 cm away; from there the arm could not bring the hammer in |
| 2 | 0 | 2 | rounded | 13.3 | the shoe came down on the hammer, and the script broke off where it should have laid it anew |
| 2 | 3 | 1 | rounded | 25.9 | the toothbrush had rolled 3.3 cm away from its wall, and the power bank found no room |
| 2 | 6 | 1 | exact | 25.9 | the same, by 2.2 cm |
| 2 | 9 | 3 | rounded | 22.9 | the same, by 2.0 cm, and it was the toy car that found no room |

**Three other things were tried in the first run:**

- Only the three dearest things go in (scene 9): 36.8 points, as designed.
- The script pauses for 75 s before each thing (scene 7): stopped after 300 s, in the middle of a movement, and what lay in the box counted. 22.9 points.
- It thinks for 330 s before the first movement (scene 5): cut off before it did anything. 0 points.

## Only on paper

- Every mistake was filmed in one scene only. That it gets these points in all three kinds of scenes is calculated: 35 executions in 100 scenes.
- 17 of the 35 executions have no script for the robot. Twelve of them pass: the shoe first, the shoe on its side, things laid loosely and pushed together, things moved aside, the shoe let go at the rim, a push at a flap, arms back a little late,
  a toy car that slips by 2 or by 4 cm, a toy car shoved aside by the hammer or by the shoe, and nine needless pick-ups. Five fail: the toothbrush across the end of the row, the power bank on its long edge, and three that are too late for the five minutes.
- In every script the last thing goes into the middle of the row. At a wall the fingers find no room beside it.
