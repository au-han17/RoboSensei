# align_blocks_tri_plane: rollouts

Recorded in Isaac Sim 6.1 on 1 January 2027 with the scripts in `task/RoboDojo/next_gen/pilots/acts/align_blocks_tri_plane.py`, on the
saved scenes. The scripts read the poses of the objects from the simulator, which a policy cannot do: a rollout shows that an execution
is possible and what it scores, not that it is easy to see. "Designed" is the score of the same execution on paper, on the same scene.
"Original check" is RoboDojo's own look at the final scene. A command lasts 0.04 s. The head camera's videos are in `rollouts/`, at three
times the real speed. What was recorded with the designs before is in `rollouts_until_2026-12-30.md` and `rollouts_until_2026-12-27.md`.

<!-- rollouts: begin -->
| Execution | Scene | Designed | In the simulator | Points in percent | Original check | Commands | Note |
| :-- | --: | :-- | :-- | :-- | --: | --: | :-- |
| `heavy_first` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 938 |  |
| `heavy_first` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 920 |  |
| `heavy_first` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 918 |  |
| `heavy_first` | 3 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 955 |  |
| `heavy_first` | 4 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 896 |  |
| `heavy_first` | 5 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 968 |  |
| `heavy_first` | 6 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 954 |  |
| `heavy_first` | 7 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 906 |  |
| `heavy_first` | 8 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 938 |  |
| `heavy_first` | 9 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 942 |  |
| `with_gaps` | 5 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 918 |  |
| `against_the_ruler` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1127 |  |
| `by_steady_hand` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 0 | 492 |  |
| `tries_one_on_small` | 2 | pass 96 | pass 96 | S100 C100 O100 P100 E75 | 100 | 1399 |  |
| `tries_all_on_small` | 6 | pass 91 | pass 90 | S100 C88 O100 P100 E41 | 100 | 1509 |  |
| `fourth_falls_off` | 1 | pass 81 | pass 83 | S100 C0 O100 P100 E56 | 100 | 1630 |  |
| `tries_then_the_bare_table` | 9 | pass 67 | pass 66 | S100 C87 O100 P0 E14 | 100 | 1454 |  |
| `moves_house` | 4 | pass 90 | pass 90 | S100 C100 O100 P100 E36 | 100 | 1380 |  |
| `small_ones_behind` | 5 | pass 91 | pass 91 | S41 C100 O100 P100 E100 | 100 | 982 |  |
| `roughly_in_line` | 6 | pass 90 | pass 90 | S31 C100 O100 P100 E100 | 100 | 883 |  |
| `parks_the_small_ones` | 9 | pass 85 | pass 85 | S0 C100 O100 P100 E100 | 100 | 1043 |  |
| `one_big_nearer` | 3 | pass 89 | pass 89 | S25 C100 O100 P100 E100 | 100 | 957 |  |
| `drops_one` | 8 | pass 90 | pass 90 | S100 C0 O100 P100 E100 | 100 | 1186 |  |
| `on_the_table` | 1 | pass 76 | pass 76 | S100 C100 O100 P0 E75 | 100 | 957 |  |
| `fence_that_gives_way` | 3 | pass 72 | pass 72 | S100 C100 O100 P0 E50 | 100 | 1261 |  |
| `pushes_blocks_off` | 7 | pass 67 | pass 67 | S100 C0 O100 P0 E78 | 100 | 1612 |  |
| `row_on_small` | 0 | fail 0 | fail 0 | S0 C100 O0 P0 E100 | 0 | 545 |  |
| `cluster_on_small` | 4 | fail 20 | fail 20 | S0 C100 O50 P0 E57 | 0 | 561 |  |
| `along_the_edge` | 8 | fail 24 | fail 27 | S33 C100 O67 P100 E100 | 0 | 454 |  |
| `by_eye` | 5 | fail 24 | fail 23 | S18 C100 O59 P100 E100 | 0 | 522 |  |
| `leaves_one_out` | 1 | fail 10 | fail 10 | S0 C100 O25 P0 E100 | 0 | 816 |  |
| `stacks_four` | 7 | fail 0 | fail 0 | S0 C100 O0 P0 E100 | 0 | 486 |  |
| `one_hand_stays_out` | 2 | fail 36 | fail 36 | S100 C100 O90 P100 E100 | 0 | 957 |  |

Of the executions that the robot can carry out, fewer than three rollouts: `with_gaps` (1), `against_the_ruler` (1), `by_steady_hand` (1), `tries_one_on_small` (1), `tries_all_on_small` (1), `fourth_falls_off` (1), `tries_then_the_bare_table` (1), `moves_house` (1), `small_ones_behind` (1), `roughly_in_line` (1), `parks_the_small_ones` (1), `one_big_nearer` (1), `drops_one` (1), `on_the_table` (1), `fence_that_gives_way` (1), `pushes_blocks_off` (1), `row_on_small` (1), `cluster_on_small` (1), `along_the_edge` (1), `by_eye` (1), `leaves_one_out` (1), `stacks_four` (1), `one_hand_stays_out` (1).
<!-- rollouts: end -->

## Confirmed in the simulator

- **The intended way passes in ten of ten scenes with 100 points.** The widest gap under a ruler is 5.0 to 5.2 mm when the last block has been let go, and 0.01 to 0.08 mm at the end; 4 mm are allowed. It takes 36 to 39 s of robot time.
- **A row of four does not fit on the small table.** In `row_on_small` the two blocks in the middle stand flat and the two at its ends stand on the raised ends of the tray: 0 points. In `fourth_falls_off` the last block slides off as soon as it is let go.
  Before the films 48 rows were let go there, in every order of the blocks: none stood flat.
- **A try on the small table costs little, if the row is then built on the large one:** 96 points after a try with one more block, 89 and 83 after a try with all four. Ending on the bare table costs more: 65.
- **What is meant to count the same does.** Wider gaps between the blocks, every block pushed against the ruler that lies still, and blocks set down by a steady hand without the ruler: 100 points each.
- **A faultless row on the bare table passes with 76 points** (scene 1), with 72.5 if the ruler is held there as a fence and the blocks are pushed against it (scene 3).
- **Every mistake gets the verdict of the design.** The points are the designed ones to within half a point, but for the runs below.
- **Played twice, the same comes out.** Seven of these runs had been recorded some hours before in the same scenes. Six got the same points to within 0.2. `tries_all_on_small` got 85.5 and 88.9 by the measure of that day, which added up all that a block loses in height: 3.5 cm the first time and 2.3 cm the second.
- **All 50 saved scenes stand still** from the first moment: nothing moves by more than 3 mm or 3 degrees.

## Different from what was designed

- **Blocks that lean on a raised end of the small table slide down when their neighbour is taken away.** One did in `tries_all_on_small`, by 1.9 cm in one go: 89.9 points instead of 91.2. Two did in `tries_then_the_bare_table`, by 1.9 cm at most: 65.9 instead of 67.1. A block that falls by more than
  1.5 cm without a hand counts as fallen, and "blocks should not fall" is an unspoken rule. On paper they stayed where they were.
- **The fourth block does not rest on the small table before it falls.** So in `fourth_falls_off` it is not counted as set down there: 83.4 points instead of 81.4.
- **A row along the bent edge of the large table** is as crooked as the edge: 18 mm in scene 8, 26.7 points instead of 24.3.

## Corrected on the way

- **In the first recording the intended way failed in one scene of ten** (scene 6, 28 points). On its fast way to the ruler the hand swept two blocks out of the row that stood there; on paper it had passed them by a hair. In scene 3 a finger shoved the next block by 4 mm while it took one, which
  cost 0.6 points. The scripts keep 3 mm more from every block now where a hand grasps or sets down, and 12 mm from the row on the way to the ruler.
- **Small blocks that wait behind the big ones** were pushed over 5 cm with closed fingers at first, to set them against the ruler. The fingers caught the big block beside them and shoved it, and the run failed with 32 points (gap 12.5 mm). Now the hand picks them up and sets them down against the ruler: 85 points
  as designed, gap 2.4 mm.
- **The hand that stays out** passed with 100 points twice. First it came home and went out again after that, but an episode is over as soon as the row is straight and both arms are home. Then it went only 8 cm further in than it had started, and up to 15 cm count as retracted. Now it goes to the
  middle of the table. There it fails with 36 points, as designed.
- **The roughly set row** had its small blocks 16 mm behind instead of 23, and got 93.6 points. Set as designed it gets the designed 89.6.

## Through the agents' tools

The tools are what a language model gets: it asks for movements of a hand and for pictures, one call after the other. The intended script, asked through the tools, passes with 100 points in scenes 0 and 4. It needs 207 and 208 calls, none refused, and 76 to 77 s of robot time where 400 s are
allowed. A row on the small table gets 0 points there, too (scene 5, 79 calls). The script knows where the objects are, which a model is not told.

## Only on paper

- Every mistake was filmed in one scene only. That it gets these points in all kinds of scenes is calculated: 43 executions in 100 scenes.
- 19 of the 43 executions have no script for the robot: small variations of the good ways, robots that stop early, and a few more mistakes, such as a fence on the bare table that does not give way.
- Two programs that give the hands rounded numbers as a language model does, half centimetres and whole degrees, get through on paper in ten scenes. They were not played in the simulator.
