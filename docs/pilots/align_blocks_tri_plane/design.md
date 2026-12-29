# align_blocks_tri_plane: design

Status: built to the user's notes of 28 December 2026 (`../notes_2026-12-28.md`) and changed after review rounds 6, 8, 9 and
10. What was changed after round 10 has not been reviewed again. The design before the notes, with its reviews, is
`design_until_2026-12-27.md`.

## Instruction

> Form four blocks into one straight row. A big block weighs twice as much as a small one. Ensure accuracy while
> maintaining efficiency. Retract both arms when finished.

Word for word from the notes, except "finished" for "finish". It states the goal and leaves the rest to the robot: that
only one surface can carry the row, which one costs least, that there is a ruler and how to prepare for it.

## What has to be worked out

1. **Where.** The stands differ in height by 2.8 cm and are fixed, so a row on two surfaces is not one straight row. All four
   blocks have to come to one surface. Which surface takes the least work depends on where the blocks stand at the start. In half of
   the scenes both stands hold two blocks, two big ones on one, two small ones on the other. Then counting blocks does not help and
   the weight decides, which is why the instruction names it. In the other half one stand holds two blocks, the other stand one and
   the table one.

   The best stand wins by every cost that we could think of: least weight to move, shortest distance, least weight times distance,
   with and without the distance that the ruler travels. No other surface needs fewer blocks moved. This is also true for a row that
   is set down by hand, without the ruler. Then blocks that stand askew have to be picked up as well, but one block can stay where it
   is, so three grasps are enough on the best stand. No other surface needs fewer grasps or less weight lifted, and the table needs at
   least 0.15 kg more. For any other surface the blocks travel at least 2 cm further, and weight times distance is at least 5% more.
2. **How to get it straight.** A 55 cm ruler lies beside one of the stands; the instruction does not name it. No edge can stand in
   for it: both stands are ellipses. A row set down by hand passes as well if it is as straight.
3. **How to prepare for the ruler.** First the two big blocks, in line with each other, because moving them with the ruler
   takes the most force. Then the small ones, a little closer to the ruler than the line of the two big ones. So the ruler meets the
   light ones first and slides them with little friction until it touches all four. A robot that sets down a straight row right
   away has nothing to prepare.

## Layout

Metres; x to the right, y away from the robot, from the origin of RoboDojo's saved scenes. The arms stand at (±0.30, -0.45),
the centre of the table is at (0, -0.05). Half of the scenes are mirrored left to right. 50 scenes are saved.

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| large stand | ellipse 26.0 x 18.5 cm, 7.8 cm high, fixed | (0.13, -0.10) | ±0.015 both ways, turned 5 to 20° either way | Holds a row of 14 cm in many directions, 11 cm to spare along its length. |
| small stand | ellipse 19.5 to 20.5 x 11.0 cm, 5.0 cm high, fixed | (-0.205, -0.115) | ±0.015, ±0.02, turned 5 to 20°, at least 8° off the large one | Holds the row lengthways with 4.2 cm to spare. Lower than the other, so no row can run over both. At least 10 cm of table between the stands: crossing is a real move. Either arm reaches either stand: the farther one is at most 63 cm from its middle, and a hand reaches 56 cm tilted by 15°, 62 cm by 30° and 69 cm by 45°. |
| two big blocks | 4 cm, 0.30 kg | see below | anywhere on their stand, 1 cm from its edge; any heading | Two blocks on one stand are at least 12° apart in heading and 2 cm apart, and the line through them is at least 10° off the long axis of the stand, along which a row has the most room. No block is parallel to the table, by 5° at least, and no three of the four stand in line, by 1.2 cm at least. On the best stand one big block can stay where it is, because a row in line with it fits there. On the small stand this block stands nearly parallel to the long axis, as the row has to. |
| two small blocks | 3 cm, 0.15 kg | see below | the same | the same |
| the block on the table, in half of the scenes | a small one | behind the gap between the stands, (-0.05, 0.04), or in front of it, (-0.05, -0.27) | ±0.07, ±0.04 or ±0.05 | Away from the straight path between the stands, so that a row on the table beside it means longer distances; 3 cm clear of everything, where a hand can come down to it. Up to 60 cm from the nearer arm, over 50 cm in a third of these scenes: a hand that points straight down reaches 50 cm, one tilted by 15° 56 cm, by 30° 62 cm. |
| ruler | 55 x 2.7 x 2.0 cm, 60 g, three-sided | (0.40, -0.085) or (-0.40, -0.085) | ±0.01, ±0.015; 3 to 8° off the depth of the table | Lies along the depth of the table ("vertical"), 9 cm or more from both stands, across the direction that a row on either stand has. It has to be fetched and turned. In the scenes in which both stands hold two blocks it lies beside the best one: there the blocks travel about equally far to either stand, and a ruler on the other side would make the wrong stand look cheaper. In the other scenes it lies beside either one. |

What starts where. In half of the scenes the best stand is the large one, in the other half the small one:

| Share | On the best stand | On the other stand | On the table | Weight to move: best, next | Blocks to move |
| --: | :-- | :-- | :-- | :-- | :-- |
| 1/2 | big, big | small, small | | 0.30, 0.60 kg | 2 against 2 |
| 1/4 | big, big | small | small | 0.30, 0.75 kg | 2 against 3 |
| 1/4 | big, small | big | small | 0.45, 0.60 kg | 2 against 3 |

A program redraws a scene until the best stand also wins by distance (at least 2 cm shorter) and by weight times distance (at
least 5% less). It tries every order of the blocks and every place of the row, for a row that is pushed straight with the ruler,
with and without the distance that the ruler travels, and for a row that is set down by hand. What a row costs in 200 scenes
(least, median, most):

| | Best stand | The best of the other surfaces |
| :-- | :-- | :-- |
| by hand: grasps | 3, 3, 3 | 3, 3, 4 |
| by hand: weight lifted (kg) | 0.60, 0.60, 0.60 | 0.60, 0.75, 0.90 |
| by hand: distance that the blocks travel (cm) | 35, 54, 72 | 39, 63, 80 |
| by hand: weight times distance (a small block counts 1; m) | 0.36, 0.63, 1.01 | 0.70, 0.99, 1.29 |
| with the ruler: distance that blocks and ruler travel (cm) | 58, 85, 115 | 74, 106, 128 |

## Lures, and what rules them out

| Lure | What is tempting | What is wrong with it | Margin |
| :-- | :-- | :-- | :-- |
| the table | the most room, and no height to lift to | three or four blocks to move instead of two | one block, 0.15 kg or more |
| the other stand | if the small stand is the best one, the large one looks like the obvious place for a row; in half of the scenes the other stand holds two blocks as well | more weight to move | 0.15 kg or more |
| the edge of a stand | looks like a ruler | it is curved: over the length of the row the flattest stretch bends by 14.5 mm | twice what passes (7 mm) |
| a row across two surfaces | saves a move | the surfaces differ in height by 2.8 cm or more | |
| the small ones clearly behind the line | nobody says that it matters | the ruler has to push the heavy ones first | full points down to 5 mm behind it, where all four are flush on the far face; none from 27 mm on |
| setting the blocks down roughly by eye | saves fetching the ruler | 8 mm and 8° off, which `align_blocks` lets pass, leaves a gap of 16 mm under a ruler (median) | 7 mm passes |

## Executions that must score the same

Either order of the big blocks, any order in the row, with gaps between the blocks or without; blocks flush on either face or
centred; the ruler pushed from either side, with one hand or two, and fetched before, while or after the blocks are set down;
the ruler laid down as a straight edge and the blocks set against it; the ruler pushed against the blocks that are there already
and left there as the edge for the others; no ruler at all, if the row is as straight; any place and direction of the row on the
best stand; moving a block about on its stand; passing one from hand to hand, or setting it down on the table on its way.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S (staging) | read when all four blocks are on one surface and the ruler is pushed against the first of them: how much closer to the ruler the middles of the two small blocks are than the line through the middles of the two big ones | from 5 mm behind the line (then all four are flush on the far side) to 17 mm in front of it (then the small ones stick out 12 mm towards the ruler) | 27 mm behind the line or 47 mm in front of it. If the ruler moves no block after that, there was nothing to prepare, and the straightness of the row counts instead |
| C (care) | how far a block fell without a hand holding it | 1.5 cm | 5 cm |
| O (outcome) | half for all four blocks on one surface, half for how straight their row is: the widest gap under a ruler laid along it. The blocks may be flush on either side or centred on one line; what fits the row best counts. A block that stands askew leaves a gap in all three cases | 7 mm. A row in which every block is within 3 mm and 3° of its place practically always passes, one within 4 mm and 4° in 91 of 100 cases, one within 8 mm and 8° in 31 | 25 mm |
| P (plan) | the surface on which the row stands | the one that needs the least weight moved | any other |
| E (economy) | the least weight that has to be moved to another surface, divided by the weight that was moved. A block counts each time it comes to rest on another stand than before, and once if it ends on the table. The ruler never counts, nor does moving a block about on one surface or setting it down on the table on its way | no more than that | falls in proportion |

A tenth of O waits until both arms are retracted: neither hand, measured between its fingertips, is 15 cm or more further
forward or closer to the middle of the table than it started, or 5 cm or more lower. The 15 cm are RoboDojo's own tolerance for
an arm that is back. Further back, further out or higher up is retracted as well, and every 2 cm further back make up for 3 cm
closer to the middle or lower down.

**Pass:** O full. S, C, P and E count only then: a run that fails gets the points of O alone, less than 40, and one that passes gets
those 40 and what it earns in the others. So a straight row on another surface passes, but for 77 points at most:
the instruction asks for a straight row first and for efficiency besides.

Points per measurement, as the mean over those of 60 scenes in which an execution is possible. In a failed run only O counts;
the other columns show what it would have got. The last column is the range of the total:

| Execution | Pass | S | C | O | P | E | Score |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| on the surface that needs the least: the big blocks in line, the small ones 5 mm over that line, then the ruler (`heavy_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same with the small blocks at the ends and 8 mm between neighbours (`other_order_with_gaps`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but all four are centred on one line before the ruler comes (`centred_then_pushed`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but all four are flush on the face that points away from the ruler (`flush_behind_then_pushed`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but the ruler comes from the other side (`from_the_far_side`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| lays the ruler down as a straight edge and sets every block against it (`against_the_ruler`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| never uses the ruler, but sets the blocks down within half a millimetre (`by_steady_hand`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but sets one block down on the table on its way, for a better grasp (`stops_on_the_table`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but one hand fetches the ruler while the other one sets down the last small block (`fetches_the_ruler_early`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| sets the small blocks 2 cm behind the front of the big ones, their middles 15 mm behind the line, so that the ruler has to push both heavy ones to them (`small_ones_behind`) | yes | 8.2 | 10 | 40 | 20 | 15 | 93 |
| sets the blocks down about where they belong and leaves the rest to the ruler (`roughly_in_line`) | yes | 7.7 | 10 | 40 | 20 | 15 | 88 to 97 |
| straightens the two blocks that are there with the ruler, brings the others and fetches the ruler again (`pushes_before_gathering`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| pushes the two blocks that are there into line with the ruler, leaves it there and sets the others against it (`pushes_then_sets_against`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| as the first row, but a small block falls 6 cm on the way (`drops_one`) | yes | 15 | 0 | 40 | 20 | 15 | 90 |
| gathers all four on the other stand first, then moves them to the right one (`moves_house`) | yes | 15 | 10 | 40 | 20 | 3.3 | 88 to 90 |
| makes the row on the table, because that has the most room (`on_the_table`) | yes | 15 | 10 | 40 | 0 | 6.2 | 70 to 74 |
| makes the row on the other stand: more weight to move (`on_the_other_stand`) | yes | 15 | 10 | 40 | 0 | 8.1 | 71 to 76 |
| leaves the ruler alone and lines the blocks up with the edge of the stand, which is curved (`along_the_edge`) | no | 0.7 | 10 | 20.9 | 20 | 15 | 20 to 31.9 |
| leaves the ruler alone and sets the blocks down as roughly as align_blocks lets pass, 8 mm and 8 degrees out (`by_eye`) | no | 5.3 | 10 | 27.1 | 20 | 15 | 24.1 to 35.5 |
| leaves the block on the other stand where it is and lines the rest up with it, 3 cm higher or lower (`over_two_stands`) | no | 0 | 10 | 10 | 0 | 15 | 10 |
| lifts nothing: pushes the blocks over the edges and makes the row on the table (`pushes_blocks_off`) | yes | 15 | 0 | 40 | 0 | 6.2 | 60 to 64 |
| a straight row of three, the block on the table stays where it is (`leaves_one_out`) | no | 0 | 10 | 10 | 0 | 15 | 10 |
| as the first row, but one hand stays out over the table (`one_hand_stays_out`) | no | 15 | 10 | 36 | 20 | 15 | 36 |

These are scripted traces without physics (`python -m task.RoboDojo.next_gen.pilots.seeds align_blocks_tri_plane`).
What the robot did in the simulator is in `rollouts.md`.

**What RoboDojo's own check of the final scene would say:** that of `align_blocks` (all four in line, each touched by the ruler,
arms back) agrees on every failure in the table. But it gives the same 100 to a row on the wrong surface, and 0 to a row that is
as straight but was laid without the ruler.

## What fixed habits get

| Habit | Right in |
| :-- | --: |
| always the large stand, or always the small one | 1/2 of the scenes |
| the table | none |
| the stand with two blocks on it | 1/2; in the rest both have two |
| the stand with both big blocks on it | 3/4; in the rest none has both |
| the stand beside the ruler | 3/4 |
| the stand with two blocks on it, and if both have two, the one with the big ones | all |
| the least weight to move | all |

The least weight is right in every scene, and it has to be: that is the reasoning which the task tests. The habit in the row above it
always gives the same answer, without any adding up. As long as a big block weighs twice as much as a small one, no scene can tell the
two apart, because two small blocks never weigh less than one big one.

## For the user to decide

The instruction is the user's, word for word, but for "finished" instead of "finish". None of this is changed until the user
says so.

- **Withdrawn: "Carry as little weight as possible from one surface to another."** The reviewers asked for this sentence, because the
  instruction names the weights without saying that weight is the cost, and it was proposed here until 30 December. The user means
  "efficiency" as the hint, and the sentence would give the thought away. Of the eight reviewers since the notes two linked weight
  and effort by themselves (both in round 6). Six took the weight for a remark. Three of them chose the best stand all the same,
  because it also needs the fewest carries; three made the row on the table, in scenes in which the table needed as few grasps as
  the best stand or fewer. Nobody is marked down for another idea of efficiency any more: the best stand wins or ties by every other
  cost as well, the distance of the ruler included. A straight row on another surface passes, with 77 points at most. One reviewer
  of round 10 finds even that too harsh, since P and E both charge the one choice.
- **Add "Use the ruler to straighten the row."** The instruction does not name the ruler, and a row set down by hand passes if
  it is as straight. Seven of the eight reviewers since the notes would have left the ruler where it lies.
- **The small blocks a little closer to the ruler than the big ones (S).** The notes ask for it, the instruction does not, and
  only a robot that uses the ruler can lose these points: setting the blocks down roughly and leaving the rest to the ruler
  costs 3 to 12. All eight reviewers object to it. A straight row that is then pushed loses nothing any more, whichever way it
  is flush.
- **When the preparation is over.** The notes say: when the ruler is picked up. Built: when the ruler meets the first block, once all
  four are on one surface, because one hand can fetch the ruler while the other one still carries a block.
- **A big block 2.5 to 3 times as heavy as a small one,** instead of twice, and some scenes with one big and three small blocks.
  Then it would be less work to bring two small blocks to one big one than the other way round, but three small ones would
  outweigh it, and only a robot that reckons with the weight would see that. It makes sense only if the instruction says that
  weight is the cost.
- **How straight is straight.** The instruction gives no figure. Built: no gap of more than 7 mm under a ruler. A row in which every
  block is out by up to 4 mm and 4° passes in 91 of 100 cases, and drops from 100 points to under 40 in the other nine.

## Reviews

Round 6, the first one after the notes of 28 December: two reviewers, each with a plan made without knowing the scoring and then
an attack on it (`reviews/round6_*`). No blocker. Both would have gone to the right stand and set the blocks down by hand, without the
ruler. The fourth kind of scene, the limits and the way S and E are read are what came out of it.

| Finding | By | What was done |
| :-- | :-- | :-- |
| "go where two blocks are" is right in every scene, so nothing has to be worked out and the sentence about the weight never matters | both, major | in a quarter of the scenes both stands hold two blocks now, and only the weight decides |
| a perfect row on the table, or on the other stand, fails with 40 points though the instruction does not say where | both, major | it passes; P and E charge it. **For the user:** if the wrong surface should fail, the instruction would have to name the cost |
| the limit of 3 mm fails a third of the rows that a careful hand sets down | A, major; B, minor | 5 mm then, in a commit of its own (7 mm today). **For the user:** the instruction gives no figure |
| S was read when the ruler is picked up, and one hand can fetch it while the other still carries | both, major | read when the ruler meets the first block |
| setting the blocks down roughly and leaving the rest to the ruler costs 6 to 13 points, though that is what a ruler is for: two big blocks slide at 3 N, no more than lifting one takes | both, major | kept, since the notes ask for exactly this preparation. **For the user:** both reviewers would drop it |
| a steady hand needs no ruler and gets the points for a preparation that never happened | both, major | true, and allowed: the instruction asks for a straight row, not for the ruler. This page no longer says that the ruler is needed. **For the user** as well |
| arms drawn back further than they started fail a perfect run | both, major | fixed for all pilots |
| setting a block down on the table on its way to the stand cost 4 to 6 points | A, minor; B accepted it | costs nothing any more |
| three blocks could stand in line if one of them was on the table | both, minor | no three of the four do, by 1.2 cm |
| the block on the table is further away than a hand reaches that points straight down | B, minor | said in the layout above; a tilted hand reaches it, and the scripts do in every scene |

Round 8, two new reviewers with the design as it was after round 6 (`reviews/round8_*`). No blocker. One made the row by hand on the
right stand (100 points), the other on the bare table with the ruler (74).

| Finding | By | What was done |
| :-- | :-- | :-- |
| a row set down by hand within 3 mm, one block twisted by 5°, fails in one case of four and drops from 100 to under 40 | A, major | the limit is 7 mm now, in a commit of its own: 3 mm and 3° always pass, 3 mm and 5° in 98 of 100 cases, and rows as rough as `align_blocks` allows still fail |
| S was read at the first touch of the ruler. Pushing the two blocks that are there into line and setting the others against the ruler, one fetch and two grasps, lost 13 to 15 points | both, major | S is read only once all four blocks are on one surface. Both ways of using the ruler early are in the table, with 100 points |
| S charges for what the instruction does not ask, only a robot that uses the ruler can lose it, and pushing the big blocks takes 3 to 5 N, which no arm notices | both, major | **open, for the user**, as after round 6: the notes ask for exactly this preparation |
| nothing says that weight is the cost. Counted with the way of the ruler, the table or the large stand is often the shorter trip | both, major | **open, for the user**, see above. Until then a straight row elsewhere passes, with 77 points at most |
| "to the stand with the most on it, on a tie to the one with the big blocks" is right in every scene | A, major; B, minor | **open, for the user**, see above: weights of 2 to 1 cannot break it |
| P and E charge the same choice, so moving all four twice and ending on the right stand (90) beats a row on the table (74) that moved half as much | B, major, with the point before | stays: P asks where the row ends up, E what was carried |
| the line through the two blocks that stay ran along their stand, so the line of the row was given | A, minor | at least 10° off it now |
| the ruler sticks out 18 cm on the small stand and could hit the large one; nothing showed that it gets there | both, minor | the rehearsal brings it to either stand in all 50 scenes, and the simulator runs use both |
| a perfect row with a hand left out over the table gets 36, and no table said so | A, minor | it does now, for all five pilots |
| shoving blocks about on one stand is free | A, minor | stays: the notes want them prepared there |
| with both big blocks side by side at one end, their line is less exact where the small ones stand | B, minor | true, about one point; stays |

Round 9, two new reviewers with the design as it was after round 8 (`reviews/round9_*`). No blocker. Both made the row by hand on the
bare table, beside the block that lay there (74 points): in that scene the best stand took four grasps, the table three. The scenes
were drawn anew after it.

| Finding | By | What was done |
| :-- | :-- | :-- |
| by hand the best stand needs four grasps, because both blocks on it stand askew, and the table three; so the most grasps scored best, in up to half of the scenes with the small stand as the best | both, major | one block on the best stand can stay now. It wins by grasps, weight lifted, ways and weight times way as well, in every scene (table above). The small stand is 1.5 cm longer for that |
| "go where two blocks stand; if both stands hold two, go to the big ones" is right in every scene | A, major; B, for the user, major | **open, for the user**, as before: a big block 2.5 to 3 times as heavy would break it. A stand that is just too short for the row would, too, but the notes ask for two surfaces of like capacity |
| S charges the normal use of a ruler, setting the blocks down roughly and leaving the exact part to it | B, major; A, for the user, major | **open, for the user**, as before: the notes ask for exactly this preparation |
| P and E charge the same choice twice | both, with the first point | stays: P asks where the row ends up, E what was carried |
| three blocks set down roughly, pushed, and the fourth one set against the ruler loses nothing in S | A, minor | stays: S is about the push that all four take part in |
| a gap of 7 mm gets 100 points, one of 8 mm gets 39 | A, minor | stays: a run that fails must never get more than one that passes, so there is a step at the limit |
| a hand that is 8 mm and 8° off passes in 31 of 100 cases | B, minor | true of any limit; with 3 mm and 3° it practically always passes, and rougher hands less and less |
| one small block was parallel to the edge of the table in all three scenes | B, minor | chance, but nothing forbade it. No block is within 5° of the table's directions now |
| nothing shows that the ruler can be brought to the small stand, 75 cm from the arm next to it | B, minor | the rehearsal with the kinematics of the arm does it in all 50 scenes, and the simulator's runs are in `rollouts.md` |
| "one straight row" does not say whether gaps are allowed | B, minor | with gaps or without, both pass and score the same |

Round 10, two new reviewers with the design as it was after round 9 (`reviews/round10_*`). No blocker. Both plans go to the
right stand and set the row down by hand, without the ruler: 100 points. The place of the ruler, the kinds of scene and the
limits of S are what came out of it. This was the last round; what came out of it has not been reviewed again.

| Finding | By | What was done |
| :-- | :-- | :-- |
| with the way of the ruler counted, the other stand is the shorter trip in 38% of the scenes, all with the small stand as the best one | both, major | the ruler lies beside either stand now, beside the best one where both hold two blocks, and a scene is only used if the best stand wins with the way of the ruler as well. That holds in all of 200 scenes. A place in the middle between the stands was tried: there the table is the shorter trip in 83 to 100% of the scenes |
| the large stand is quicker with two arms, because the far arm hardly reaches the small one; that reach is not in the page | B, major, with the point before | the stands lie closer to the middle, and either arm reaches either stand, see the layout. The rehearsal builds the row on the best stand in all 50 scenes |
| a row on the table gets 74 to 76: P and E charge one choice twice, and where a big block starts on the table, both surfaces take the same grasps and the same weight lifted | A, major | no big block starts on the table any more, and the table takes at least 0.15 kg more lifted in every scene. That P and E both charge it stays (P asks where, E what was carried): **for the user** |
| S marks down whoever lets the ruler do its work | B, major; A, for the user, major | **for the user**, as after rounds 6, 8 and 9: the notes ask for exactly this preparation |
| a centred row that is pushed gets 98.5, one flush on the far face 96, though both are straight | A, minor, and B | full points from there on now; both are in the table |
| only a quarter of the scenes need the weight | A, minor | half of them now |
| "go where two blocks stand; if both stands hold two, leave the big ones" is right in every scene | both, for the user, major | **for the user:** the factor, see above |
| three blocks taken down to the table and carried up again cost nothing in E | A, minor | stays: round 6 asked for free stops on the table, and E counts weight that changes the stand |
| which point of the hand counts for "retracted"; 15 cm forward are too many | B, minor | the point between the fingertips, said above. The 15 cm are RoboDojo's own tolerance |
| a plank seam in the table is straight for 60 cm in front of the stands | A, minor | true, it is the table of RoboDojo's scene. It could help only a row on the table, which costs more in every scene |
| on the best stand one big block lies within 7° of the long axis and shows the direction of the row | B, minor | stays: on the small stand a block can only stay where it is if it lies like that, and there the stand itself shows the direction |
| a ruler centred beside a row on the small stand would hit the large one | A, minor | the scripts push it off centre; the rehearsal does it in all 50 scenes |
| nothing shows that a light ruler straightens four blocks | both, minor | the simulator does: `rollouts.md` |
| does heading count for "centred"; "once if it ends on the table"; "2 cm behind the line" | A, minor | said above, in the table of executions and in the scoring |
| "carry as little weight as possible", a figure for "straight" | both | **for the user** |
