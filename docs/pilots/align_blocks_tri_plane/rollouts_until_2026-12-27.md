# align_blocks_tri_plane: rollouts

Recorded in Isaac Sim 6.1 with the scripts in `task/RoboDojo/next_gen/pilots/acts/align_blocks_tri_plane.py`. The scripts
read the poses of the things from the simulator, which a policy cannot do: a rollout shows that an execution is possible
and what it scores, not that it is easy to see. "Designed" is the score of the same execution on paper, on the same scene.
"Original check" is RoboDojo's weaker look at the final scene. A command lasts 0.04 s. The head camera's videos are in
`rollouts/`, at three times the real speed. All traces are scored with the present spec.

<!-- rollouts: begin -->
| Execution | Seed | Designed | In the simulator | Axes | Original check | Commands | Note |
| :-- | --: | :-- | :-- | :-- | --: | --: | :-- |
| `gathers_where_least_is_moved` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 900 |  |
| `gathers_where_least_is_moved` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 959 |  |
| `gathers_where_least_is_moved` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 789 |  |
| `other_order_with_gaps` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 904 |  |
| `other_order_with_gaps` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 921 |  |
| `other_order_with_gaps` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 757 |  |
| `pushes_before_gathering` | 3 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1033 |  |
| `pushes_before_gathering` | 16 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1030 |  |
| `pushes_before_gathering` | 37 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1042 |  |
| `always_the_large_stand` | 0 | fail 77 | fail 77 | S100 C100 O100 P0 E80 | 100 | 713 |  |
| `always_the_large_stand` | 1 | fail 78 | fail 78 | S100 C100 O100 P0 E83 | 100 | 701 |  |
| `always_the_large_stand` | 4 | fail 78 | fail 78 | S100 C100 O100 P0 E83 | 100 | 672 |  |
| `always_the_table` | 2 | fail 78 | fail 78 | S100 C100 O100 P0 E86 | 100 | 964 |  |
| `always_the_table` | 3 | fail 78 | fail 78 | S100 C100 O100 P0 E88 | 100 | 922 |  |
| `always_the_table` | 6 | fail 74 | fail 74 | S100 C100 O100 P0 E57 | 100 | 952 |  |
| `small_stand_because_it_fits` | 2 | fail 78 | fail 78 | S100 C100 O100 P0 E86 | 100 | 779 |  |
| `small_stand_because_it_fits` | 7 | fail 78 | fail 78 | S100 C100 O100 P0 E86 | 100 | 726 |  |
| `small_stand_because_it_fits` | 8 | fail 76 | fail 76 | S100 C100 O100 P0 E75 | 100 | 787 |  |
| `hangs_over_small_stand` | 0 | fail 27 | fail 27 | S100 C50 O0 P0 E50 | 100 | 715 |  |
| `hangs_over_small_stand` | 1 | fail 27 | fail 27 | S100 C50 O0 P0 E50 | 100 | 751 |  |
| `hangs_over_small_stand` | 3 | fail 27 | fail 8 | S50 C0 O0 P0 E0 | 0 | 691 | differs |
| `tries_small_stand_first` | 1 | fail 98 | fail 98 | S100 C100 O100 P100 E83 | 100 | 1062 |  |
| `tries_small_stand_first` | 3 | fail 97 | fail 97 | S100 C100 O100 P100 E78 | 100 | 863 |  |
| `tries_small_stand_first` | 4 | fail 98 | fail 98 | S100 C100 O100 P100 E83 | 100 | 1184 |  |
| `tries_small_stand_first` | 5 | fail 97 | fail 97 | S100 C100 O100 P100 E80 | 100 | 938 |  |
| `lines_up_by_hand` | 0 | fail 26 | fail 26 | S0 C25 O0 P100 E25 | 0 | 657 |  |
| `lines_up_by_hand` | 1 | fail 26 | fail 26 | S0 C25 O0 P100 E25 | 0 | 719 |  |
| `lines_up_by_hand` | 2 | fail 26 | fail 26 | S0 C25 O0 P100 E25 | 0 | 476 |  |
| `pushes_blocks_off` | 0 | fail 90 | fail 24 | S0 C0 O0 P100 E25 | 0 | 489 | stopped: no row of blocks both arms can build |
| `pushes_blocks_off` | 1 | fail 90 | fail 90 | S100 C0 O100 P100 E100 | 100 | 1292 |  |
| `pushes_blocks_off` | 2 | fail 68 | fail 68 | S100 C0 O100 P0 E86 | 100 | 1322 |  |
| `pushes_blocks_off` | 3 | fail 68 | fail 3 | S0 C0 O0 P0 E22 | 0 | 476 | stopped: no row of blocks both arms can build |
| `pushes_blocks_off` | 4 | fail 90 | fail 90 | S100 C0 O100 P100 E100 | 100 | 1323 |  |
| `pushes_blocks_off` | 5 | fail 90 | fail 90 | S100 C0 O100 P100 E100 | 100 | 1277 |  |

Fewer than three rollouts: `hands_over` (0), `makes_room_first` (0), `tries_all_on_small_stand_first` (0).
<!-- rollouts: end -->

The films are from 26 December, after the tops of the stands were painted grey. The scenes are the same as before.

## Confirmed in the simulator

- The reference passes with 100, on the table and on the large stand. Without cameras it passed on 20 of 20 seeds before
  the tops were grey, each time with 100, and moved exactly the least weight the scene allows. Seed 19 first got 57.5, because the scoring took a
  push high on the blocks for none; the rule was wrong and has been corrected (see `design_until_2026-12-27.md`). Of 58 recorded runs no
  other changes its score.
- The ruler makes a straight row: 1.5 to 3.1 mm off one line where 8 are allowed, and 0.2 degrees at most where 8 are
  allowed. Up to 2.5 mm of that is the difference in size of blocks that lie flush.
- Orders that the design calls equal do score the same: the blocks in another order with gaps between them (100), and some
  blocks straightened before the others are there (100).
- Trying the small stand first costs only economy (97 to 98), but it fails, because more weight was moved than needed.
- The wrong surface fails with 74 to 78, though the row on it is perfect. RoboDojo's own check gives 100 to all of these.
- A row set down by hand, without the ruler, fails with 26.
- The small stand holds the row where it is long enough, and choosing it for that reason alone fails with 76 to 78.
- Three blocks pushed off a stand fall 7.8 cm and may land on another side. Lined up on the table they make a perfect row,
  which fails for the fall alone: 90 where the table is the best surface, 68 where it is not.

## Different from what was designed

- `hangs_over_small_stand`, seed 3: the last block falls off, 7.5 instead of 27.5. On this stand, 11.5 cm long, its middle
  is 0.6 mm inside the edge. On stands of 11.8 and 12.0 cm (2 and 3 mm inside) the row stays and scores 27.5. It fails
  either way.
- `pushes_blocks_off`, seeds 0 and 3: a big and a small block landed side by side, close in front of the stand. The script
  found no way to grip them one after the other and stopped, with 24 instead of 90 and 3 instead of 68. This is a limit of
  the script. On the other four scenes filmed the blocks were lined up again and the scores are the designed ones.

## What the films changed in the pilot

- **A cube on another side.** The first films of blocks pushed off led to a check of how KATA reads a block that lies on
  another side. It took the middle of one particular side for its place, so a perfect row failed with 54 or 85 points. It
  reads the side that is down now. No recorded score changed.
- **The scripts.** Fingers cut 1 mm into the neighbours on the small stand and pushed them up to 9 mm, and on short stands
  the row was not centred, so that its end blocks fell. A first `pushes_blocks_off` ended after the fall and never lined
  the blocks up. The films of these three scripts were recorded again.

## Not confirmed

- `tries_all_on_small_stand_first`, `hands_over` and `makes_room_first` exist on paper only.
- `tries_small_stand_first` cannot set the third block on seed 0; seeds 1, 3, 4 and 5 are filmed.
