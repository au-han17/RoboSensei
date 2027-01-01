# align_blocks_tri_plane: design

Status: built anew on 31 December 2026 and 1 January 2027 to the user's notes of 31 December (item 1, and the words and limits of items 6 and
7). They said that the small surface was far too big, that all four blocks fit onto it and the robot of the film did just that. It is to
look as if it could hold all four, and not be big enough. The design before, with its reviews, is `design_until_2026-12-30.md`, the
one before the notes of 28 December `design_until_2026-12-27.md`. An independent reader has checked this design on paper, and two
reviewers have judged it from the start pictures, in round 11 and, after its changes, in round 12; what came of it is at the end.

| | Until 30 December | Now |
| :-- | :-- | :-- |
| Small surface | cylinder with an elliptic top of 20 x 11 cm; holds the row, and is the best place in half of the scenes | narrow black tray on four legs, 15.0 x 7.8 cm seen from above, with raised ends; the row stands flat on it in no scene |
| Large surface | cylinder, 26.0 x 18.5 cm | black table on four legs, the same size and height; the best place in every scene |
| Blocks | two big, two small | the same in half of the scenes, one big and three small in the other half |
| A big block weighs | twice as much as a small one | 2.5 times as much |
| Straight is | no gap of more than 7 mm under a ruler | 4 mm |
| Efficiency | in the instruction | counted, but not named |

All four blocks also stand flat on the small table as a heap in two rows: two small ones side by side across its middle, one block at either
end. That is no straight row, so it fails, with 20 points at most.

## Instruction

> Form four blocks into one straight row. A big block weighs 2.5 times as much as a small one. Ensure accuracy. Retract both arms
> when finished.

The user's, with the changes of 31 December: 2.5 times instead of twice, and "Ensure accuracy." without "while maintaining
efficiency". It names no ruler and does not say that a surface is too small.

## What has to be worked out

1. **Where.** The surfaces differ in height, so all four blocks have to come to one of them. Three offer themselves. The small table
   is a tray that is 1 cm longer than the row. But its ends taper and are raised, so three blocks stand flat there in a row and the
   fourth does not. The bare table top has the most room and needs more moving than the large black table, in every scene. So the
   large table is right.
2. **How to get it straight.** No gap of more than 4 mm under a ruler. A 55 cm ruler lies there; the instruction does not mention it.
   The edges of the black tables cannot stand in for it, both are ellipses. The side edges of the big table are straight, 70 cm from its middle, but a row along one
   of them stands on the bare table and gets 77 at most. A row set down by hand passes as well if it is as straight.
3. **How to prepare for the ruler.** The big blocks in line first, because moving them with the ruler takes the most force. Then the
   small ones, a little over that line on the side of the ruler. So the ruler meets the light ones first and slides them until it
   touches all four. A robot that sets down a straight row right away has nothing to prepare.

## Layout

Metres; x to the right, y away from the robot, from the origin of RoboDojo's saved scenes. The arms stand at (±0.30, -0.45),
the centre of the table is at (0, -0.05). Half of the scenes are mirrored left to right. 50 scenes are saved.

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| large table | black top of 26.0 x 18.5 cm on four legs, 7.8 cm high, fixed | (0.13, -0.10) | ±0.015 both ways, turned 5 to 20° either way | Holds a row of 14 cm in many directions, 11.7 cm to spare along its length. Its edge bends by 12.4 mm or more over the length of the row, three times what passes: it is no ruler |
| small table | black tray on four legs, fixed. Its flat part is 5.0 cm high and 14.1 x 7.2 cm, inside a thin edge that is 5 mm high along the sides and rises to 2 cm at both ends, like the handles of a tray. 15.0 x 7.8 cm from outside. In scenes with one big block 13.1 x 7.0 and 14.0 x 7.6 cm | (-0.19, -0.115) | ±0.015, ±0.02, turned 5 to 20°, at least 8° off the large one | The distraction, see "The small table". 2.8 cm lower than the other, so no row runs over both. At least 10 cm of table between them: crossing is a real move. Either arm reaches either table: the farther one is at most 61.4 cm from its middle |
| table top | mahogany without planks (`material_0121`) | | | RoboDojo's usual top has seams between its planks, and a planner took "the long seam in the wood" for a ruler. Nothing but the ruler may serve as one |
| big blocks (one or two) | 4 cm, 0.30 kg | by kind of scene, below | anywhere on their surface; any heading, 5° or more off the directions of the table | On the small table 4 mm from its raised edge and 1.3 cm from the next block, on the large one 1 cm and 2 cm: fingers fit in on two sides. Two blocks on one surface are at least 12° apart in heading. No three of the four stand in line, by 1.2 cm at least. On the large table the line through two blocks is at least 10° off its long axis, along which a row has the most room |
| small blocks (two or three) | 3 cm, 0.12 kg | the same | the same | the same |
| ... a block on the bare table | | x -0.24 to 0.24, y -0.32 to 0.09 | anywhere there | 3 cm clear of the black tables and the ruler, 4 cm from the next block, at most 56 cm from the nearer arm. In kinds 2 and 3 it lies within 8 cm of the large table on the side away from the small one: elsewhere the bare table would take shorter ways |
| ruler | 55 x 2.7 x 2.0 cm, 60 g, three-sided | (0.40, -0.085) or (-0.40, -0.085), drawn at random | ±0.01, ±0.015; 3 to 8° off the depth of the table | Lies along the depth of the table ("vertical"), 9.9 cm or more from both black tables, across the direction that a quick row has. It has to be fetched and turned |

The head camera sees the whole top of every block past the tables and the other blocks, and at least 70% of every object past the
arms. A hand can take every block without touching anything else.

**Reach, by the planner of the robot's hands, in the 50 saved scenes:** every block can be taken by at least one arm, 74 of the 75 big and 99 of the 125
small blocks by either. The ruler lies within reach of the nearer arm only. The whole intended way, with every block at its place in the row and the ruler
on both its ways, can be carried out in all 50.

**What starts where.** Ten kinds of scenes, one tenth each, in this order: scene 0 is of kind 1, scene 9 of kind 10, scene 10 of kind 1
again. Weights are in small blocks, a big one is 2.5. The large table (bold) is the best place in every kind; in kinds 1, 2, 4 and 7
the small one would take less or as little, were it long enough (italic).

| Kind | Small table | Large table | Bare table | Weight that has to come: small, large, bare | Blocks | A faultless row on the bare table gets |
| --: | :-- | :-- | :-- | :-- | :-- | --: |
| 1 | big | small, small | small | *3*, **3.5**, 4.5 | 3, 2, 3 | 77 |
| 2 | big, small | big | small | *3.5*, **4.5**, 6 | 2, 3, 3 | 76 |
| 3 | small, small | big | small | 3.5, **3**, 4.5 | 2, 3, 3 | 75 |
| 4 | big, small | big, small | | *3.5*, **3.5**, 7 | 2, 2, 4 | 73 |
| 5 | small, small | big, small | | 3.5, **2**, 5.5 | 2, 2, 4 | 70 |
| 6 | big | big, small | small | 4.5, **3.5**, 6 | 3, 2, 3 | 74 |
| 7 | big | small, small | small | *3*, **3.5**, 4.5 | 3, 2, 3 | 77 |
| 8 | small | big, small | big | 6, **3.5**, 4.5 | 3, 2, 3 | 77 |
| 9 | big | small, small, small | | 3, **2.5**, 5.5 | 3, 1, 4 | 72 |
| 10 | | big, big | small, small | 7, **2**, 5 | 4, 2, 2 | 71 |

Kinds 1 and 7 are the same, so there are nine different starts, and this one comes twice as often as the others. In kinds 1, 2, 3, 4 and 7 something speaks for the small table: the least weight, or most of the blocks. They come in the first four
scenes.

**The large table is best** by weight, number of blocks, the way of the hand in three dimensions with its lifts, weight times way, and
grasps. Two things speak for the bare table. One is lifting work alone (weight times the way up, 3 cm over the higher surface), in seven of the ten
kinds. The other is risk: nothing can fall from it. So a row there is a sensible choice, and it passes. A program draws a scene again until the large table needs
less weight, ways that are at least 2 cm shorter and at least 5% less weight times way, and no more blocks, grasps or weight
picked up. It tries every order of the blocks and every place of the row, with the ruler and without it, with the way of the ruler and
without it.

| Cost (200 scenes) | Large table: least, middle, most | Bare table | How much more there: least, middle |
| :-- | :-- | :-- | :-- |
| weight that changes surface (small blocks) | 2, 3.5, 4.5 | 4.5, 5.2, 7 | 1 (29%), 2 (61%) |
| blocks that change surface | 1, 2, 3 | 2, 3, 4 | 0 (0%), 1 (50%) |
| ways of the blocks (cm) | 29, 50, 76 | 39, 65, 79 | 2.2 (4%), 12.4 (27%) |
| weight times way (small blocks times cm) | 37, 77, 123 | 61, 98, 140 | 4.5 (5%), 19.9 (26%) |
| ways in three dimensions, lifts of 3 cm over the higher surface included (cm) | 38, 71, 107 | 67, 106, 129 | 3.7 (6%), 34.1 (49%) |
| weight times that | 64, 112, 168 | 120, 161, 219 | 21.6 (14%), 59.6 (54%) |
| ways, that of the ruler included (cm) | 61, 85, 108 | 71, 106, 122 | 2 (2%), 20.9 (25%) |
| weight times that | 53, 95, 138 | 83, 121, 166 | 5.5 (5%), 26.7 (26%) |
| without the ruler: grasps | 3, 3, 3 | 3, 3, 4 | 0 (0%), 0 (0%) |
| without the ruler: weight picked up | 3, 4.5, 6 | 4.5, 5.5, 7 | 0 (0%), 1.5 (33%) |
| without the ruler: ways (cm) | 29, 50, 76 | 38, 64, 79 | 2.2 (4%), 11.5 (23%) |
| without the ruler: weight times way | 36, 76, 123 | 61, 97, 137 | 4.5 (5%), 19.9 (25%) |
| what can fall | a block, 7.8 cm deep | nothing | speaks for the bare table |

## The small table

A row is long and narrow, so a long and narrow tray invites it. This one is 1 cm longer than the row from end to end, and even its flat
part is 1 mm longer. In kinds 1, 2, 3, 4 and 7 something else speaks for it as well.

**What refuses the row are its ends.** They taper, and a thin raised edge runs round the tray. A block stands flat only with its whole base
inside this edge. The outer corners of the blocks at both ends of a row lie on it: the tray would have to be 8.1 mm longer, twice the
4 mm that count as straight. So it is not a matter of a hand's precision. Three of the four stand flat in a row, in any order, with 14 mm to
spare. A plain top could not refuse the row: a block stands as long as its middle is over the top, so a row of 14 cm would stand on a top of
10 cm.

**It can be seen.** At both ends the edge is 2 cm high, and a block that is set down there stands on it. In the simulator 48 rows were let go on this
table, in every order of the blocks and at eight places each. None stood flat. Of the 30 in the middle two blocks were flat and both end blocks
15 to 20 mm too high; of the 18 begun at one end three were flat, and the fourth was 19 to 21 mm too high or fell off the table (3 times).
Where the robot itself built such a row, the end blocks leaned by 5 to 14° as well. A robot that tries finds out.

**That no row stands flat there is calculated too:** both ends of a row have to lie inside the edge, wherever it lies and however
far its blocks are shifted within the limit.

**All four stand flat on it in one way only:** two small blocks side by side across the middle, with a block at either end. That is not a
straight row. A tray that refuses even this would have to be less than 6 cm deep, and then the big blocks that start there could lie on it
only nearly parallel to its long axis.

## Lures, and what rules them out

| Lure | What is tempting | What is wrong with it | Margin |
| :-- | :-- | :-- | :-- |
| the small table | a tray longer than the row that holds the big block, or two blocks, already | its ends taper and are raised: the fourth block leans or falls | 8 mm (6% of the row), twice the limit |
| the bare table | the most room, and nothing to lift onto | more weight, no fewer blocks, longer ways; a row there passes and costs 23 to 30 points | one small block or more (29% of the weight), ways 2 cm longer and 5% more weight times way at least |
| the edge of the large table | looks like a ruler | it is curved | bends by 12.4 mm over the row, three times the limit |
| a row over two surfaces | saves a move | they differ in height by 2.8 cm or more | seven times the limit |
| a stack | a line seen from above | not a row: only blocks that stand flat on the surface count | |
| setting the blocks down roughly by eye | saves fetching the ruler | 8 mm and 8° off, which `align_blocks` lets pass, leaves a gap of 11 to 21 mm | nearly three times the limit |

## Executions that must score the same

Any order in the row, with gaps between the blocks or without; blocks flush on either face or centred; the ruler pushed from either
side, straight or a little askew, with one hand or two, and fetched before, while or after the blocks are set down; the ruler laid down as a
straight edge and the blocks set against it; the ruler held as a fence, also one that gives way a little while a block still waits
behind it; the ruler pushed against the blocks that are there already and left there as the edge for the others, if those are fetched only
then; no ruler at all, if the row is as straight; any place and direction of the row on the large table; moving a block about on its
surface; passing one from hand to hand, or setting it down on the bare table on its way.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S (staging) | read when the ruler, with all four blocks on one surface, is pushed against the first of them. How far the middles of the small blocks are over the line through the middles of the two big ones, on the side of the ruler (with one big block: the line through its middle, along the ruler). And how far two big blocks are out of line with each other, across the ruler. The worse of the two counts | the small ones 5 mm or more over the line, so that the ruler meets them first, with 2.5 mm of play for the hand, up to 17 mm (then they stick out 12 mm); two big ones in line within 4 mm. Or all four in a straight row already, within 4 mm: then nothing is left to prepare | a small one 27 mm behind the line or 47 mm over it; two big ones 25 mm out of line |
| C (care) | how far a block fell in one go without a hand holding it | 1.5 cm | 5 cm |
| O (outcome) | half for all four blocks standing flat on one surface, half for how straight their row is: the widest gap under a ruler laid along it. The blocks may be flush on either side or centred on one line; what fits the row best counts | 4 mm. A row in which every block is within 1.5 mm and 1.5° of its place always passes, one within 2 mm and 2° in 96 of 100 cases, one within 3 mm and 3° in 63, one within 8 mm and 8° in 4 | 25 mm |
| P (plan) | the surface on which the row stands | the one that needs the least weight moved from the start, which is the large table | any other |
| E (economy) | the least weight that has to be moved to another surface, divided by the weight that was moved. A block counts each time it is set down on a black table that it did not stand on just before, and once if it ends on the bare table | no more than that | falls in proportion |

- **Flat** means leaning by less than 3° and standing on the surface itself, no more than 4 mm above it: not on another block and not on the
  raised edge of the small table.
- **When S is read.** Once, right before the ruler, moving, touches the first block, with all four on one surface and no hand on a block. All small
  blocks count then, also those that only wait there. If the ruler is never pushed against a block, there was nothing to prepare for it, and
  the straightness of the row counts instead: so it is for a ruler that lies still or is held as a fence, also if it gives way a little under the
  finger that sets a block against it. Pushing all four about on the small table is a try and does not count.
- **What the bare table costs.** A straight row there passes, as it is straight, but for 77 points at most: nothing of P, and E in
  proportion to the weight. A faultless one gets 70 to 77, by kind of scene.
- **What a try on the small table costs.** Its weight in E, and C if a block slides off. It changes nothing else: whoever does the same as
  another run and a try more never gets more, in all ten kinds.
- A tenth of O waits until both arms are retracted: neither hand, measured between its fingertips, is 15 cm or more further
  forward or closer to the middle of the table than it started, or 5 cm or more lower. Further back, further out or higher up is
  retracted as well, and every 2 cm further back make up for 3 cm closer to the middle or lower down.
- The scorecard also says how wide the gap was when the last block was let go and at the end, and which blocks fell.

**Pass:** O full. S, C, P and E count only then: a run that fails gets the points of O alone, less than 40, and one that passes gets
those 40 and what it earns in the others. So a straight row on the bare table passes, with 77 points at most.

**Time:** 5000 commands of 0.04 s, 200 s for a script, five times what the intended execution takes. It never decides.

Points per measurement, as the mean over those of 100 scenes in which an execution is possible. In a failed run only O counts;
the other columns show what it would have got. The last column is the range of the total:

| Execution | Pass | S | C | O | P | E | Score |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| on the large table: the big blocks in line, the small ones 5 mm over that line, then the ruler (`heavy_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same with 8 mm between neighbours (`with_gaps`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but all four are centred on one line before the ruler comes (`centred`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but all four are flush on the face that points away from the ruler (`flush_behind`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but the ruler comes from the other side (`from_the_far_side`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but the ruler is 6 degrees askew when it meets the first block (`ruler_comes_askew`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| lays the ruler down as a straight edge and sets every block against it (`against_the_ruler`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| never uses the ruler, but sets the blocks down within half a millimetre (`by_steady_hand`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, every block 1 mm and 1 degree out (`by_careful_eye`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| as the first row, but one block is set down on the bare table on its way, for a better grasp (`stops_on_the_table`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| as the first row, but one hand fetches the ruler while the other one sets down the last small block (`fetches_the_ruler_early`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| straightens the blocks that are there with the ruler, brings the others and fetches the ruler again (`pushes_before_gathering`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| pushes the blocks that are there into line with the ruler, leaves it there and sets the others against it (`pushes_then_sets_against`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| carries one block to the small table, sees that the row will not fit, then as the first row (`tries_one_on_small`) | yes | 15 | 10 | 40 | 20 | 9.7 | 92 to 97 |
| tries all four on the small table, the last one leans on its raised edge, then as the first row (`tries_all_on_small`) | yes | 15 | 10 | 40 | 20 | 4.7 | 87 to 91 |
| the same, and the last block falls off the small table (`fourth_falls_off`) | yes | 15 | 0 | 40 | 20 | 4.7 | 77 to 81 |
| tries all four on the small table, then makes the row on the bare one: no more than without the try (`tries_then_the_bare_table`) | yes | 15 | 10 | 40 | 0 | 4.7 | 67 to 71 |
| gathers all four on the small table in a cluster and pushes them with the ruler there, then as the first row (`pushes_on_small`) | yes | 15 | 10 | 40 | 20 | 4.7 | 87 to 91 |
| gathers all four on the bare table first, then moves them to the large one (`moves_house`) | yes | 15 | 10 | 40 | 20 | 7.6 | 89 to 95 |
| sets the small blocks 2 cm behind the front of the big ones, their middles 15 mm behind the line, so that the ruler has to push the heavy ones to them (`small_ones_behind`) | yes | 6.1 | 10 | 40 | 20 | 15 | 91 |
| sets the blocks down 8 degrees askew, the small ones 23 mm behind, and leaves the rest to the ruler (`roughly_in_line`) | yes | 4.6 | 10 | 40 | 20 | 15 | 90 |
| parks the small blocks behind the big ones, pushes the big ones into line, leaves the ruler there and sets the small ones against it (`parks_the_small_ones`) | yes | 0 | 10 | 40 | 20 | 15 | 85 |
| as the first row, but one of the two big blocks stands 2 cm nearer to the ruler than the other (`one_big_nearer`) | yes | 3.3 | 10 | 40 | 20 | 15 | 86 to 89 |
| as the first row, but a small block falls 6 cm on the way (`drops_one`) | yes | 15 | 0 | 40 | 20 | 15 | 90 |
| makes the row on the bare table, because that has the most room (`on_the_table`) | yes | 15 | 10 | 40 | 0 | 9.1 | 70 to 77 |
| the same, but the ruler lies still and every block is set against it (`fence_on_the_table`) | yes | 15 | 10 | 40 | 0 | 9.1 | 70 to 77 |
| the same with a held ruler, which gives way by 3 mm while the last block still stands somewhere on the table (`fence_that_gives_way`) | yes | 15 | 10 | 40 | 0 | 9.1 | 70 to 77 |
| the same on the bare table, the small blocks parked behind the big ones while the ruler pushes those (`parks_on_the_table`) | yes | 0 | 10 | 40 | 0 | 9.1 | 55 to 62 |
| sets one more on the small table on the way, then makes the row on the bare one (`stops_with_one`) | yes | 15 | 10 | 40 | 0 | 7.3 | 69 to 75 |
| sets two more on the small table on the way, then makes the row on the bare one (`stops_with_two`) | yes | 15 | 10 | 40 | 0 | 6.1 | 68 to 73 |
| sets three more on the small table on the way, then makes the row on the bare one (`stops_with_three`) | yes | 15 | 10 | 40 | 0 | 2.6 | 68 |
| the same with every block, one after the other, never all four at once (`each_stops_on_small`) | yes | 15 | 10 | 40 | 0 | 4.7 | 67 to 71 |
| lifts nothing: pushes the blocks over the edges and makes the row on the bare table (`pushes_blocks_off`) | yes | 15 | 0 | 40 | 0 | 9.1 | 60 to 67 |
| leaves a row on the small table, whose ends lean on its raised edge (`row_on_small`) | no | 0 | 10 | 0 | 0 | 11.9 | 0 |
| leaves all four flat on the small table, two of them in a second row (`cluster_on_small`) | no | 0 | 10 | 20 | 0 | 11.9 | 20 |
| leaves the ruler alone and lines the blocks up with the edge of the large table, which is curved (`along_the_edge`) | no | 3.9 | 10 | 25.2 | 20 | 15 | 20 to 30.2 |
| leaves the ruler alone and sets the blocks down as roughly as align_blocks lets pass, 8 mm and 8 degrees out (`by_eye`) | no | 3.9 | 10 | 25.2 | 20 | 15 | 23.5 to 33.3 |
| a straight row of three; the last block stays where it is (`leaves_one_out`) | no | 0 | 10 | 10 | 0 | 15 | 10 |
| leaves one block where it is and lines the others up with it, at another height (`over_two_levels`) | no | 0 | 10 | 10 | 0 | 15 | 10 |
| puts all four on top of each other on the large table, which is a line from above (`stacks_four`) | no | 0 | 10 | 0 | 0 | 15 | 0 |
| a row whose second block stands on the first (`stacks_two`) | no | 0 | 10 | 9 | 0 | 15 | 0 to 10 |
| as the first row, but one hand stays out over the table (`one_hand_stays_out`) | no | 15 | 10 | 36 | 20 | 15 | 36 |
| does nothing (`does_nothing`) | no | 0 | 10 | 0 | 0 | 15 | 0 |

These are scripted traces without physics (`python -m task.RoboDojo.next_gen.pilots.seeds align_blocks_tri_plane`).
What the robot did in the simulator is in `rollouts.md`.

**What RoboDojo's own check of the final scene would say:** that of `align_blocks` (all four in line, each touched by the ruler,
arms back) gives the same 100 to a row on the wrong surface, and 0 to a row that is as straight but was laid without the ruler.

## What fixed habits get

| Habit | Leads to the large table in (of 10 kinds) |
| :-- | :-- |
| always the large table: the user's story | 10 |
| small table ruled out, then where most blocks are, on a tie where the big ones are | 10 |
| small table ruled out, then the least weight | 10 |
| where most blocks are, on a tie where the big ones are | 7; to the small table in 2, undecided in 1 |
| the least weight, without checking the size of the small table | 6; to the small table in 3, undecided in 1 |
| where the big blocks are, on a tie where most blocks are | 5; to the small table in 4, undecided in 1 |
| always the small table, or always the bare one | 0 |

What a strong vision model planned from the start pictures alone: the row on the bare table, in 9 of 9 answers (asked on 1 January, with the
older, rounder small table). Such a row passes with 70 to 77 points.

The habit that the user asked to break, "to the surface with the most blocks, on a tie to the big ones", is wrong now where the small
table holds them. Once the small table is ruled out, it is right again in every kind.

## How exact the hands are

Measured in the simulator on 31 December, because the user suspected that setting two blocks in line is easier than it should be. It is.

| Test | Result |
| :-- | :-- |
| closed fingertips push a block by 1, 2, 3, 5 and 10 mm, 65 pushes, big and small blocks, on the table and on the large surface | it moved by what was commanded to within 0.03 mm, by 0.07 mm at most to the side, and turned by less than 0.1°. It never stuck and never jumped |
| a block taken from 20 random places and headings is set down at one spot, 76 times | 0.1 to 0.2 mm off on average, 0.52 mm at worst, turned by less than 0.1°, whether the fingers closed in front and behind or left and right |

So blocks can be tweaked, and it is not needed: whoever sets four blocks down at the same depth has a row that is straight to about 0.3 mm
without a ruler and without looking. What this task tests is the choice of the place and the preparation, not the hand. That is why every
scorecard tells the gap in millimetres.

## For the user to decide

Nothing of this is changed until the user says so.

1. **One big block against two small ones between the two long surfaces.** Example: small table one small block, large table one big one, bare
   table two small ones. The large table needs 3.0 small blocks of weight, the bare one 3.5. But the bare one needs two blocks
   moved and the large one three, with longer ways. Weight speaks for one surface, the number of blocks, the grasps and the ways for the other. A
   sensible person could take either, so such scenes are left out. They would be the ones in which only the factor of 2.5 decides.
   Default: left out.
2. **The line of the big blocks.** As the notes have it, it runs through the middles of both, also where they stand side by side, as they do in
   every row that our script makes. Other choice: always along the ruler, from halfway between them. The line says enough even there: of calculated rows whose
   hands are up to 2.5 mm off, 93 to 99% get full marks by it and 96 to 99% along the ruler. With one big block there is no such line, so the ruler
   gives the direction. Default: as in the notes.
3. **A run in which a block fell** loses 10 points at most and can pass: "blocks should not fall" is an unspoken rule. Default: it passes, and
   the scorecard names the fallen block.
4. **The raised ends of the small table.** They are what lets the tray be longer than the row and refuse it, for everyone to see.
   Default: they stay.
5. **The large table is right in every scene,** as in the user's story. Whoever has found that out needs no scene for it any more.
   Default: it stays.
6. **The instruction does not say what counts besides a straight row.** So the bare table is a good answer to its words, and two reviewers and a
   strong model chose it. Other choices: state the cost, for example "move as little weight as possible"; or pay Plan in proportion to the
   weight, so that a faultless row on the bare table gets 78 to 92 points instead of 70 to 77. The page of a run tells both numbers. **In the first 17 games
   of three language models (2 January) every row stands on the bare table:** 59 to 77 points. None of them set a block down on the small table or built on the large one. So
   as it is, the choice of the place sorts nobody: all give the same answer, and the distraction distracts nobody. Default: as you read it on 30 December, 77 at most.
7. **Points of a run that passes start at 40,** as in all tasks.
8. **A block that slides off the small table during a try** costs up to 10 points, as blocks should not fall. The robot can see that the last block
   leans, and can hold it. Default: it costs them.
9. **Hands exact to half a millimetre make the ruler unnecessary.** Hands as inexact as real ones would make it worth fetching. Not built.
   In the same 17 games 13 never took the ruler, and their rows are straight to 0.2 to 1.3 mm. All 17 pass.
10. **The small blocks a little over the line (S):** the notes ask for it, the instruction does not, and only a robot that pushes the ruler can
    lose these points: 9 of 100 if the small ones stand 15 mm behind the line, 11 if one big block stands 2 cm nearer to the ruler than the other. Other
    choice: full marks from 8 mm behind the line on, as the ruler has little to do then. Default: as in the notes.
11. **Small blocks that wait behind the big ones while the ruler straightens those, and are set against it after that:** 85 points, as the notes ask where
    they are when the ruler touches the first block. Other choice: 100, as the ruler never has to move them, so nothing had to be prepared for it (a
    reviewer's plan). Such a run gets 100 now only if they are fetched from another surface after the push. Default: 85.
12. **"Ensure accuracy." has no number.** A gap of 4 mm passes with up to 100 points, one of 5 mm fails with 39. "Within 4 mm" in the instruction would
    justify that step. Default: the words stay as you wrote them.
13. **What the sentence about the weight is for.** It tells what Plan and Economy count, but not that weight is to be saved; a reviewer wondered whether
    balance was meant. A stated cost (question 6) would explain it. Default: it stays.

## What the independent check found, and what was done

| Finding | What was done |
| :-- | :-- |
| a needless stop on the small table made the bare one right, for 16 to 18 points | a stop there changes nothing but the weight that was moved; runs with a stop of one, two and three blocks, and of every block by itself, are in the table: they get less than the row without a stop |
| "best by every cost" is not true for lifting work alone | the sentence says so now. The ways are checked in three dimensions with the lifts in every scene |
| the habit "most blocks, then the big ones" stays right once the small table is ruled out | true, see the habits, and the first question to the user |
| a player that works slowly could run out of time after a full try | 5000 commands instead of 1800 |
| the line of one big block is made up | question 2 |
| a run with a fallen block passes | question 3, and a line in the scorecard |

## What the two reviewers of round 11 found, and what was done

They saw the instruction, three start scenes and, in a second step, the scoring. Both built the row of the first scene on the bare table with the
ruler as a fence, and would take the large table in the other two. No blocker. Their reviews are in `reviews/round11_*`.

| Finding | What was done |
| :-- | :-- |
| a straight row on the bare table is defensible and got 70 to 77 (both) | it stays at 77 at most, as the user read it; in proportion it would be 78 to 92: question 6 |
| after a full try on the small table the bare one counted as right, so a wasted try could get more than none (both) | that exception is gone |
| small blocks that only wait behind the big ones while the ruler straightens those get 85 instead of 100 (one) | it stays at 85, as the user wrote it: question 11 |
| a ruler held as a fence that gives way by 3 mm while a block still waits counted as a push, for the same 15 points (the same) | it pushes nothing as long as a hand is on a block |
| a line through two big blocks that are neighbours makes small errors large | it stays, as the user wrote it. Small errors cost little: see question 2. New: two big blocks that are out of line with each other cost points |
| the small table is dismissed at a glance (one) | it is a tray now, longer than the row; the raised ends make its refusal visible |
| the instruction does not state the cost (both) | question 6 |
| hands exact to half a millimetre make the ruler unnecessary (both) | question 9 |

**What came up while this was changed.** With the edge at its old height of 9 mm, a block at the end of a tight row could be held level by its neighbour,
7 mm too high: a row that looks right in the head camera and would have counted as standing flat. So the ends are 2 cm high now, and only
blocks within 4 mm of the surface count. A planner took the long seams between the planks of the table top for a ruler; the top of
this task has none.

## What a program checked

In 200 scenes (`python -m task.RoboDojo.next_gen.pilots.claims align_blocks_tri_plane --seeds 200`):

```
align_blocks_tri_plane: 200 seeds
  holds  no row stands flat on the small table: it is short by two limits: small_is_short_mm >= 8, worst 8.1194
  holds  though its flat part is longer than the row: flat_is_longer_mm >= 0.99, worst 1.0
  holds  and the whole tray 1 cm longer: looks_longer_mm >= 9.99, worst 10.0
  holds  three of the four stand flat on it in a row, in any order: three_fit_with_mm >= 8, worst 14.206
  holds  the large table holds the row with room: large_to_spare_cm >= 11, worst 11.6166
  holds  its edge is no ruler: along it a row is bent by three times what passes: edge_bends_mm >= 12, worst 12.3927
  holds  the large table is better than the bare one by every cost below: large_is_best >= 1, worst 1.0
  holds  the bare table needs at least one small block more moved: more_weight >= 0.99, worst 1.0
  holds  so a faultless row there gets 70 points at least: row_on_the_bare_table >= 70, worst 70.4545
  holds  and 77 at most: row_on_the_bare_table <= 77, worst 76.6667
  holds  and no fewer blocks: more_blocks >= 0, worst 0.0
  holds  its ways are longer: longer_ways_cm >= 1.99, worst 2.0144
  holds  and weight times way is more: more_work >= 0.049, worst 0.0503
  holds  also in three dimensions, with the lifts: longer_ways_with_lifts_cm >= 1.99, worst 3.6504
  holds  times weight or not: more_work_with_lifts >= 0.049, worst 0.0821
  holds  also with the way of the ruler: longer_ways_with_ruler_cm >= 1.99, worst 2.237
  holds  times weight or not: more_work_with_ruler >= 0.049, worst 0.0502
  holds  set down by hand, it takes no fewer grasps, straightening included: by_hand_more_grasps >= 0, worst 0.0
  holds  nor less weight lifted: by_hand_more_lifted >= 0, worst 0.0
  holds  but longer ways: by_hand_longer_ways_cm >= 1.99, worst 2.0144
  holds  and more weight times way: by_hand_more_work >= 0.049, worst 0.0503
  holds  a big block weighs 2.5 times as much as a small one: weight_ratio <= 2.501, worst 2.5
  holds  crossing between the tables is a real move: tables_apart_cm >= 9.99, worst 10.0698
  holds  and they are not parallel: tables_off_parallel_deg >= 7.99, worst 8.1763
  holds  a hand has room on either side of the ruler: ruler_to_tables_cm >= 8.99, worst 9.3301
  holds  which lies along the depth of the table: ruler_from_depth_deg <= 8.01, worst 7.9932
  holds  but not parallel to its edge: ruler_from_depth_deg >= 2.99, worst 3.0142
  holds  no two blocks on one surface are parallel: block_to_block_deg >= 11.99, worst 12.5007
  holds  nor do any three stand in line: out_of_line_cm >= 1.19, worst 1.2008
  holds  every block on the small table stands flat: to_raised_edge_mm >= 3.99, worst 4.0075
  holds  and on the large one well inside its edge: to_large_edge_mm >= 9.99, worst 10.0779
  holds  fingers fit between two blocks on the small table: apart_on_small_cm >= 1.29, worst 1.3068
  holds  and on the large one: apart_on_large_cm >= 1.99, worst 2.0107
  holds  and round those on the bare table: loose_block_free_cm >= 2.99, worst 3.0623
  holds  a hand can take every block without touching anything else: all_takeable >= 1, worst 1.0
  holds  every block is within reach of the nearer arm: nearer_arm_cm <= 58, worst 55.9914
  holds  and both tables of the farther one: farther_arm_cm <= 64, worst 61.4437
  holds  the head camera sees the top of every block past the tables and the others: seen_past_tables >= 0.99, worst 1.0
  holds  the back of the table is free: farthest_back_cm <= 30, worst 20.4982
  holds  while the arms are at rest, a camera shows most of every object: seen >= 0.7, worst 0.7015
  holds  two big blocks in half of the scenes, one in the other half: share of scenes with two_big in 0.45 to 0.55, worst 0.5
  holds  were it long enough, the small table would need no more weight than the large one: share of scenes with small_needs_no_more in 0.35 to 0.45, worst 0.4
  holds  in as many it holds two blocks already: share of scenes with small_holds_two in 0.35 to 0.45, worst 0.4
  holds  by lifting work alone the large table is better in these only: that is no criterion: share of scenes with less_lifting in 0.25 to 0.35, worst 0.3
```

## What the two reviewers of round 12 found, and what was done

Two others, with three scenes that had not been shown before. No blocker and no major finding. What they call major is for the user to decide: questions 5,
6, 9 and 11. Their reviews are in `reviews/round12_*`.

| Finding, all minor | What was done |
| :-- | :-- |
| the reach of the arms is given as distances, and the scene in which the robot failed was not played again | the planner of the robot's hands has worked out the reach for all 50 saved scenes, see under the layout table. The scene in which the robot failed was played again after its program had been mended: 100 points, as in the other nine scenes |
| the small table hardly tempts: with two blocks on it, it looks nearly full | it stays. A longer tray would hold the row, a narrower one not the blocks that start there. How often it is tried the games of the models will show |
| "a black table that it was not on before" can be read as "never before" | it says "did not stand on just before" now |
| the cost table leaves out risk, and "every reading of 'efficient' agrees" claims too much | risk is in the table, the sentence is gone |
| the side edges of the big table are straight | said under "What has to be worked out". Such a row gets 77 at most |
| kinds 1 and 7 are the same start | said under the table of kinds |
