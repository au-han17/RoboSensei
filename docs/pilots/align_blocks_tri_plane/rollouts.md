# align_blocks_tri_plane: rollouts

Recorded in Isaac Sim 6.1 on 29 December 2026 with the scripts in `task/RoboDojo/next_gen/pilots/acts/align_blocks_tri_plane.py`,
on the scenes as they are after the last review round. The scripts read the poses of the objects from the simulator, which a
policy cannot do: a rollout shows that an execution is possible and what it scores, not that it is easy to see. "Designed" is
the score of the same execution on paper, on the same scene. "Original check" is RoboDojo's weaker look at the final scene. A
command lasts 0.04 s. The head camera's videos are in `rollouts/`, at three times the real speed. What was recorded with the
designs before the notes of 28 December is in `rollouts_until_2026-12-27.md`.

<!-- rollouts: begin -->
| Execution | Scene | Designed | In the simulator | Points in percent | Original check | Commands | Note |
| :-- | --: | :-- | :-- | :-- | --: | --: | :-- |
| `heavy_first` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 981 |  |
| `heavy_first` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 954 |  |
| `heavy_first` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 903 |  |
| `heavy_first` | 3 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 925 |  |
| `other_order_with_gaps` | 5 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 929 |  |
| `by_steady_hand` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 0 | 489 |  |
| `by_steady_hand` | 4 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 0 | 513 |  |
| `small_ones_behind` | 3 | pass 93 | pass 95 | S64 C100 O100 P100 E100 | 100 | 938 |  |
| `roughly_in_line` | 2 | pass 97 | pass 97 | S82 C100 O100 P100 E100 | 100 | 898 |  |
| `moves_house` | 1 | pass 90 | pass 90 | S100 C100 O100 P100 E30 | 100 | 1484 |  |
| `on_the_table` | 0 | pass 71 | pass 71 | S100 C100 O100 P0 E40 | 100 | 948 |  |
| `on_the_other_stand` | 2 | pass 72 | pass 72 | S100 C100 O100 P0 E50 | 100 | 933 |  |
| `along_the_edge` | 3 | fail 20 | fail 32 | S59 C100 O79 P100 E100 | 0 | 482 | differs |
| `by_eye` | 2 | fail 24 | fail 24 | S20 C100 O60 P100 E100 | 0 | 468 |  |
| `pushes_blocks_off` | 1 | pass 64 | pass 64 | S100 C0 O100 P0 E60 | 100 | 1735 |  |

Of the executions that the robot can carry out, fewer than three rollouts: `other_order_with_gaps` (1), `by_steady_hand` (2), `small_ones_behind` (1), `roughly_in_line` (1), `moves_house` (1), `on_the_table` (1), `on_the_other_stand` (1), `along_the_edge` (1), `by_eye` (1), `pushes_blocks_off` (1).
<!-- rollouts: end -->

## Confirmed in the simulator

- **The intended execution passes with 100** in every scene that was filmed. After the ruler no gap is left at all: 0.0 mm under it,
  and all four blocks point the same way to a tenth of a degree.
- **Ten more scenes, 16 to 25, played without cameras,** pass with 100 as well. The largest gap after the ruler is 0.8 mm, where 7
  are allowed.
- **All 50 saved scenes stand still** from the first moment, and the stands do not move in any recording, though the ruler is pushed
  across them.
- **Other ways that the design calls equal get the same:** another order of the blocks with gaps between them, and a row that is set
  down by hand without the ruler.
- **What the ruler is good for.** In one of the two rows set down by hand the gripper brushed a big block while it fetched the small
  one beside it, and turned it by 9°. The row ended with a gap of 6.6 mm, where 7 are allowed. With the ruler such a slip is
  straightened again.
- **Setting the blocks down roughly and leaving the rest to the ruler** works as well as designed, and costs only points for the
  preparation: 97, and 94 with the small blocks behind the big ones.
- **The wrong surface** passes, with 71 on the table and 72 on the other stand. Carrying everything to the wrong stand first and then
  to the right one costs 10 points. A robot that pushes the blocks over the edges of the stands instead of lifting them passes with
  64: they fall 8 cm, and care gets nothing.
- **The edge of a stand is no ruler.** A row set flush with it has a gap of 14 mm and fails, though every block touches the edge. So
  does a row that is set down as roughly as `align_blocks` lets pass (21 mm).

## Different from what was designed

- `along_the_edge`, scene 3: 32 points instead of 20. The robot set the blocks along the edge in another order than the version on
  paper, and there the edge bends less. It fails either way.

## Only on paper

`centred_then_pushed`, `flush_behind_then_pushed`, `from_the_far_side`, `against_the_ruler`, `stops_on_the_table`,
`fetches_the_ruler_early`, `pushes_before_gathering`, `pushes_then_sets_against`, `drops_one`, `over_two_stands`, `leaves_one_out` and
`one_hand_stays_out` have no script for the robot.
