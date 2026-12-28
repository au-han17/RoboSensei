# align_blocks_tri_plane: design

Status: built to the user's notes of 28 December 2026 (`../notes_2026-12-28.md`). The design before that, with its reviews,
is `design_until_2026-12-27.md`.

## Instruction

> Form four blocks into one straight row. A big block weighs twice as much as a small one. Ensure accuracy while
> maintaining efficiency. Retract both arms when finished.

Word for word from the notes, except "finished" for "finish". It states the goal and leaves the rest to the robot: that
only one surface can carry the row, which one costs least, that there is a ruler and how to prepare for it.

## What has to be worked out

1. **Where.** Two blocks stand on one stand, one on the other, one on the table. The stands differ in height by 2.8 cm and
   are fixed, so a row on two surfaces is not one straight row, and three surfaces need between two and four moves. The
   stand that holds two blocks already needs the fewest blocks moved, the least weight, the shortest ways and the
   least weight times distance. Every sensible reading of "efficiency" leads there, so the choice can be scored.
2. **How to get it straight.** Four blocks set down by hand are out by a few millimetres and degrees. A 55 cm ruler lies
   beside the large stand. The instruction does not name it. No edge can stand in for it: both stands are ellipses.
3. **How to prepare for the ruler.** The two big blocks first, in line with each other: moving them with the ruler takes
   the most force. Then the small ones, a little over the line that the two big ones form, on the side of the ruler: it
   meets the light ones first and slides them against little friction until it lies against all four.

## Layout

Metres; x to the right, y away from the robot, from the origin of RoboDojo's saved scenes. The arms stand at (±0.30, -0.45),
the centre of the table is at (0, -0.05). Half of the scenes are mirrored left to right. 50 scenes are saved.

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| large stand | ellipse 26.0 x 18.5 cm, 7.8 cm high, fixed | (0.085, -0.10) | ±0.015 both ways, turned 5 to 20° either way | Holds a row of 14 cm in many directions, 11 cm to spare along its length. Within reach of both arms. |
| small stand | ellipse 18.0 to 19.2 x 10.0 cm, 5.0 cm high, fixed | (-0.25, -0.115) | ±0.015, ±0.02, turned 5 to 20°, at least 8° off the large one | Holds the row lengthways with 2.5 cm to spare. Lower than the other, so no row can run over both. At least 10 cm of table between the stands: crossing is a real move. |
| two big blocks | 4 cm, 0.30 kg | see below | anywhere on their stand, 1 cm from its edge; any heading | Two blocks on one stand are at least 12° apart in heading and 2 cm apart. No three blocks stand in line, by 1.2 cm at least. |
| two small blocks | 3 cm, 0.15 kg | see below | the same | the same |
| the block on the table | either kind | (-0.10, 0.01) | ±0.05, ±0.06 | In or behind the gap between the stands, 3 cm clear of everything, where a hand can come down to it. |
| ruler | 55 x 2.7 x 2.0 cm, 60 g, three-sided | (0.36, -0.085) | ±0.01, ±0.015; 3 to 8° off the depth of the table | Lies along the depth of the table ("vertical"), 9 cm or more from both stands, across the direction that a row on either stand has. It has to be fetched and turned. |

What starts where; the first is the stand that needs the least. In half of the scenes that is the large one, in the other
half the small one:

| Share | On the stand with two | On the other stand | On the table | Weight to move: best, next | Blocks to move |
| --: | :-- | :-- | :-- | :-- | :-- |
| 1/3 | big, big | small | small | 0.30, 0.75 kg | 2 against 3 |
| 1/3 | big, small | big | small | 0.45, 0.60 kg | 2 against 3 |
| 1/3 | big, small | small | big | 0.45, 0.60 kg | 2 against 3 |

A program draws a scene again until the best stand also wins by distance (2 cm shorter at least, every order of the
blocks and every place of the row tried) and by weight times distance (5% less at least).

## Lures, and what rules them out

| Lure | What is tempting | What is wrong with it | Margin |
| :-- | :-- | :-- | :-- |
| the table | the most room, and no height to lift to | three blocks to move instead of two | one block, 0.15 kg or more |
| the other stand | where the large one is not the best, it looks like the obvious place for a row | the same | the same |
| the edge of a stand | looks like a ruler | it is curved: over the length of the row the flattest stretch bends by 14.6 mm | 3 times what passes (5 mm) |
| a row across two surfaces | saves a move | the surfaces differ in height by 2.8 cm or more | |
| all four right on the line, or the small ones behind it | looks tidy | the ruler has to push the heavy ones first | 27 mm behind the line gets nothing |
| setting the blocks down roughly by eye | saves fetching the ruler | 8 mm and 8° out, which `align_blocks` lets pass, leaves a gap far over the limit under a ruler | 5 mm passes |

## Executions that must score the same

Either order of the big blocks, any order in the row, with gaps between the blocks or without; blocks flush on either face
or centred; the ruler pushed from either side, with one hand or two; the ruler laid down as a straight edge and the blocks
set against it; no ruler at all, if the row is as straight; any place and direction of the row on the best stand;
moving a block about on its stand; passing one from hand to hand.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | when the ruler is picked up to push: how far the middles of the two small blocks are over the line through the two big ones, on the side of the ruler | 3 to 17 mm: from flush with the big ones to 12 mm further out | 27 mm behind the line or 47 mm over it. If the ruler never pushes a block, there was nothing to prepare for it and the straightness of the row counts instead |
| C | height that a block lost without a hand holding it | 1.5 cm | 5 cm |
| O | half for all four blocks on one surface, half for how straight their row is: the widest gap that a ruler laid along it leaves, flush on either face or centred | 5 mm. A row in which every block is within 2 mm and 2° of true always passes, one within 3 mm and 3° in 89 of 100 cases, one within 8 mm and 8° in 12 | 25 mm |
| P | the surface on which the row stands | the one that needs the least | any other |
| E | weight that has to change surface at least, divided by the weight that did. A block counts each time it comes to rest on another surface than before; the ruler never counts, nor does moving a block about on one surface | no more than that | falls in proportion |

A tenth of O waits until both arms are retracted: no hand is 15 cm or more further forward, lower or closer to the middle of
the table than it started. Further back, further out or higher up is retracted as well.

**Pass:** O and P both full. S, C and E count only then: a run that fails gets the points of O and P alone, less than 60, and one
that passes gets 60 or more.

Points per measurement, mean over 60 scenes; the last column is the range of the total:

| Execution | Pass | S | C | O | P | E | Score |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| on the surface that needs the least: the big blocks in line, the small ones 5 mm over that line, then the ruler (`heavy_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same with the small blocks at the ends and 8 mm between neighbours (`other_order_with_gaps`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but the ruler comes from the other side (`from_the_far_side`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| lays the ruler down as a straight edge and sets every block against it (`against_the_ruler`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| never uses the ruler, but sets the blocks down within half a millimetre (`by_steady_hand`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| sets the small blocks 2 cm behind the line, so that the ruler has to push both heavy ones to them (`small_ones_behind`) | yes | 6 | 10 | 40 | 20 | 15 | 91 |
| sets the blocks down about where they belong and leaves the rest to the ruler (`roughly_in_line`) | yes | 6.7 | 10 | 40 | 20 | 15 | 87 to 94 |
| straightens the two blocks that are there, brings the others and fetches the ruler again (`pushes_before_gathering`) | yes | 2.9 | 10 | 40 | 20 | 15 | 85 to 92 |
| the reference, but a small block falls 6 cm on the way (`drops_one`) | yes | 15 | 0 | 40 | 20 | 15 | 90 |
| gathers all four on the other stand first, then moves them to the right one (`moves_house`) | yes | 15 | 10 | 40 | 20 | 3.8 | 88 to 90 |
| makes the row on the table, because that has the most room (`on_the_table`) | no | 15 | 10 | 40 | 0 | 8.8 | 40 |
| makes the row on the other stand: three blocks to move instead of two (`on_the_other_stand`) | no | 15 | 10 | 40 | 0 | 8.8 | 40 |
| leaves the ruler alone and lines the blocks up with the edge of the stand, which is curved (`along_the_edge`) | no | 1 | 10 | 21.4 | 20 | 15 | 40 to 50 |
| leaves the ruler alone and sets the blocks down by eye, 4 mm and 4 degrees out of true (`by_eye`) | no | 10.8 | 10 | 34.4 | 20 | 15 | 53 to 59 |
| leaves the block on the other stand where it is and lines the rest up with it, 3 cm higher or lower (`over_two_stands`) | no | 0 | 10 | 10 | 0 | 15 | 10 |
| lifts nothing: pushes the blocks over the edges and makes the row on the table (`pushes_blocks_off`) | no | 15 | 0 | 40 | 0 | 8.8 | 40 |
| a straight row of three, the block on the table stays where it is (`leaves_one_out`) | no | 6.9 | 10 | 10 | 0 | 15 | 10 |

These are scripted traces without physics (`python -m task.RoboDojo.next_gen.pilots.seeds align_blocks_tri_plane`).
What the robot did in the simulator is in `rollouts.md`.

## What fixed habits get

"The stand that holds two blocks" is right in every scene, and it has to be: if the best surface is to be the same by every
cost, it is the one where most is already. "Always the large stand" is right in half of the scenes, "always the small
one" in the other half, "the table" in none.
