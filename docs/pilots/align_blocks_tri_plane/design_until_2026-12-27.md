# align_blocks_tri_plane: design

Status: candidate 6. Candidate 5 went through a fifth round of reviews on 26 December: no blocker, one major finding from
one reviewer, about a word in the instruction. It is answered below, but no new reviewer has seen the answer. The scenes
are those of candidate 5. Scene claims hold on 200 seeds and the scripted executions score as below on 60 seeds. The results from the simulator are in `rollouts_until_2026-12-27.md`; two rules
were corrected because of them, see "Pass".

## Instruction

> Gather the four blocks on one surface, the table or one of the two fixed stands, and then push the long three-
> sided ruler against all four so that they form one straight row, all turned the same way and each sitting fully on
> that surface. A big block weighs twice as much as a small one. Use the surface to which the least block weight has
> to be moved, and move no more block weight from one surface to another than that takes; a stop on a third surface
> counts too, the ruler does not. Do not let a block fall. The ruler may stay where it ends, but return both arms to where they started.

"Twice" is "one and a half times" or "three times" in other scenes.

Why each part is there:

| Words | What they settle |
| :-- | :-- |
| "gather ... and then push" | The order in which the scene is prepared. |
| "push the ruler against all four" | The ruler moves, and it touches every block. Holding it still as a straight edge and pushing the blocks against it is something else. |
| "one straight row", "sitting fully on that surface" | A row that hangs over the small stand does not count, so its length decides. |
| "all turned the same way" | The blocks have to be square to the row, not only their middles in line. Quarter turns are the same. |
| "fixed stands" | Otherwise the small stand could be slid against the large one. |
| "the surface to which the least block weight has to be moved" | The table has the most room and no edge, the large stand is the obvious place for a row. Without a stated cost each is a choice a careful person could defend. |
| "a big block weighs twice as much" | The sum has to be done with weights, not with the number of blocks. How much heavier a big block is differs from scene to scene, because two small blocks outweigh a big one in some and not in others. |
| "no more block weight ... than that takes; a stop on a third surface counts too, the ruler does not" | Trying a surface first and moving on is a waste that can be avoided by looking. Parking a block on another surface is the same. |
| "the ruler may stay where it ends" | Nobody has to look for a place for a 55 cm ruler. |
| "do not let a block fall" | Otherwise blocks could be pushed off the stands. |

## What changed from the draft, and why

| Flaw found by the user | Change |
| :-- | :-- |
| The surface holding two blocks was far too small (8.0 x 5.9 cm). | It is 9 cm deep and about 12 cm long in 45% of the scenes and 16 in the others. The four blocks fit on it as a cluster either way; the 14.0 cm row fits only on the longer one. |
| It stood 1 cm from the large stand, so moving across was nearly free. | At least 10 cm of table between the stands. |
| All blocks started parallel to the edge of their surface. | Every heading is random and at least 12 degrees away from any edge of its surface. Both stands are turned, by different angles. |

Two more, found while redesigning: the table and the large stand tied on the number of grasps, and the
draft weighed mass times distance, a cost the instruction never mentioned.

## Layout (metres; yaw in degrees)

x to the right, y away from the robot, from the origin of RoboDojo's saved scenes: the arms stand at
(±0.30, -0.45), the centre of the table is at (0, -0.05).

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| large stand (`Geometry/laptop_stand/1`) | 30.7 x 12.3 cm top, 7.8 cm high | (0.12, -0.10) | +-0.02, +-0.015; yaw 8 to 16 either way | Holds the row with 16 cm to spare. Close enough for a hand that comes down steeply. |
| small stand (same asset, scaled) | 9 cm deep, 7.8 cm high; 11.2 to 12.2 or 15.7 to 16.7 cm long | (-0.215, -0.12) | +-0.02, +-0.02; yaw 10 to 25 to the right or 10 to 16 to the left | The row, laid in any direction, is at least 1.5 cm too long for it or leaves at least 1.7 cm: 11 to 20% of its length. Turned further to the left, its far end is out of the right hand's reach for the ruler. |
| big blocks (2) | 4 cm; 0.225, 0.30 or 0.45 kg | see "Which block starts where" | anywhere on their surface, 0.8 cm from the edges of the small stand and 1.5 cm from those of the large one | 12 to 45 degrees off the edges, so no edge serves as a ruler. Two on one stand are 1.5 cm apart and not parallel. |
| small blocks (2) | 3 cm, 0.15 kg | the same | the same | the same |
| the block on the table | either kind | between the stands, (-0.105, 0.04) | +-0.035, +-0.04; clear of stands and ruler by 2.5 cm | Behind the large stand a hand cannot come down to it without touching the stand. |
| ruler (`Rigid/triangular_prism/0`) | 55 x 2.7 x 2.0 cm | (0.0, -0.275) | +-0.03, +-0.01; yaw 3 to 8 either way, at least 3 off both stands | The only straight tool. |

The first version had the stands 10 cm further away. At that distance neither hand can come down from above
on them, and much of the large stand is out of reach. The ruler lies in front because a hand that closes
across it can only be tilted sideways. The loose block lies between the stands: behind the large one a hand
cannot come down to it without touching the stand.

One block on the large stand is turned by 12 to 22 degrees only. It stays where it is and the ruler has to turn it. The
limit comes from the simulator: the ruler meets a corner and turns the block flush only while it pushes, and the corner
rubs along the edge. Starting at 16.8 degrees the block was 2.8 degrees off after 12 mm, starting at 29.5 degrees it was
still 22.9 off after 14 mm; much beyond 30 it would slide on without turning. From 22 degrees some 14 mm are needed, and
the stand leaves room for 24. Turning a block by hand is free as well. (These numbers were measured on the uneven
stand described next. Seeds 0 to 9 were run again on the level one.)

**The stands are level now.** The asset looks flat but collides as convex pieces cut from voxels, which lie 1.1 mm below
to 2.0 mm above the visible top. Blocks stood at a slant of up to 5 degrees, and in one run a block caught on such a ridge
and was tipped off the stand by the ruler. The pilot puts one invisible box under the visible top and keeps the pieces
below it (`flat_top` in `env/scene_manager/objects/physics_utils.py`). The triangles of the mesh itself were tried first;
two of three runs failed, one of them because a small block stayed on the stand while the fingers slid off. RoboDojo's own
tasks with this stand are unchanged.

Reach is computed with the arm's closed-form kinematics (`pilots/arm.py`), and hands, arms and carried objects are
checked for collisions with the convex hulls the simulator uses (`pilots/touch.py`): the reference execution finds its
way on 10 of 10 seeds, in at most 920 of the 1600 steps, and so do all others (`python -m
task.RoboDojo.next_gen.pilots.dry align_blocks_tri_plane --seeds 10`).

## The choice of surface

Which block starts where, and how long the small stand is, differ from scene to scene. Weight that would have to be
moved to each surface, in kg; the row does not fit on a surface in brackets:

| Share of scenes | Big : small | On the small stand | On the large stand | On the table | small stand | large stand | table | Best |
| --: | --: | :-- | :-- | :-- | --: | --: | --: | :-- |
| 10% | 3 | big, small | big | small | 0.6 | 0.75 | 1.05 | small stand |
| 10% | 2 | big, small | small | big | 0.45 | 0.75 | 0.6 | small stand |
| 7% | 1.5 | big, small | big | small | (0.375) | 0.525 | 0.6 | large stand |
| 8% | 2 | big | big, small | small | 0.6 | 0.45 | 0.75 | large stand |
| 10% | 2 | big, small | small | big | (0.45) | 0.75 | 0.6 | table |
| 26% | 1.5 | big | small, small | big | 0.525 | 0.45 | 0.525 | large stand |
| 29% | 3 | big | small, small | big | (0.75) | 0.9 | 0.75 | table |

So three things have to be worked out: whether a row of 14 cm fits on a stand of about 12 or 16 cm (1.6 to 2.8 cm too
long or too short, 11 to 20% of its length), what has to be moved, and what that weighs: in more than half of the scenes
two small blocks stand together, and whether they or a single big block should stay where they are depends on how much
heavier a big one is. The next surface takes 14 to 33% more weight. The margin is exact, because the instruction gives
the ratio. A run on the wrong surface fails, however straight its row is: the instruction states the cost, so the surface
is part of the job.

What fixed habits get, over 200 scenes:

| Habit | Passes | Mean score |
| :-- | --: | --: |
| works out both | 100% | 100 |
| least weight, without asking whether the row fits | 54% | 66 |
| where two blocks are; if the row does not fit there, where a single big one is | 71% | 93 |
| where a single big block is; if there is none, where two blocks are | 46% | 88 |
| the small stand if the row fits, otherwise the large one | 27% | 84 |
| always the large stand | 42% | 86 |
| always the small stand | 20% | 59 |
| always the table | 39% | 86 |

## Executions that must score the same

Any order, either arm for each, a block passed from hand to hand in the air, lifting or sliding a block within its
surface first to make room or to turn it, any place and direction of the row on the best surface, gaps between the blocks or
none, blocks flush on one face or centred on the line, straightening some blocks before the others are there and
pushing again when all are.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | blocks on the common surface when the ruler began its last push | all four | no more than at the start, or it never pushed |
| C | height a block lost without a hand holding it | 1.5 cm | 5 cm, which also fails the episode |
| O | the four blocks sit fully on one surface: distance from one line, times difference in heading, times the share of blocks the ruler pushed | 8 mm and 8 degrees | 5 cm or 37 degrees, or a block sticks out |
| P | the surface on which all four blocks rest at the end | the one to which the least weight has to be moved, among those that hold the row | any other |
| E | weight the best surface needs, divided by the weight moved. A block counts each time it comes to rest on another surface than before, no matter how it got there | no more than that | falls in proportion |

Pass: the row is straight within 8 mm and 8 degrees and fully on the best surface (3 mm over the edge are allowed), no
more weight was moved between surfaces than that takes, the ruler pushed every block, nothing fell 5 cm, both arms are
empty and back within 15 cm of where they started. The ruler pushes a block when it moves against its side while all four
are gathered; how far the block goes does not matter, because one that was set down exactly has nowhere to go. Against
the side means that the underside of the ruler is less than 28 mm above that of the block; the small blocks are 30 mm
high, and passing over the tops counts for nothing. Until 24 December the limit was 20 mm. On scene 19 the ruler came at
20.9 mm, moved every block and left a perfect row, and got 57.5 points. No reviewer has seen the correction.

Which side of a block is down makes no difference: its place is the middle of its footprint, its heading that of its sides.
Until 24 December a block on another side failed a perfect row (54 or 85 points); no reviewer has seen the correction.

Points per measurement, mean over 40 scenes. "Original check" is the final-state check of `align_blocks`:

| Execution | Pass | S | C | O | P | E | Score | Original check |
| :-- | :-- | --: | --: | --: | --: | --: | --: | --: |
| gathers where the least weight has to be moved, any order, with or without gaps | yes | 15 | 10 | 40 | 20 | 15 | 100 | 100 |
| passes a block from hand to hand on the way | yes | 15 | 10 | 40 | 20 | 15 | 100 | 100 |
| straightens the block that is there, adds the others and pushes again | yes | 15 | 10 | 40 | 20 | 15 | 100 | 100 |
| tries the short stand with a third block, then uses the right surface | no | 15 | 10 | 40 | 20 | 12 | 97 | 100 |
| gathers all four on the short stand, then moves them all to the right surface | no | 15 | 10 | 40 | 20 | 6.2 | 91 | 100 |
| the small stand although another surface needs less | no | 15 | 10 | 40 | 0 | 12.5 | 76 to 78 | 100 |
| the large stand although another surface needs less | no | 15 | 10 | 40 | 0 | 12 | 74 to 78 | 100 |
| the table although another surface needs less | no | 15 | 10 | 40 | 0 | 11.4 | 74 to 78 | 100 |
| pushes the blocks over the edges onto the table | no | 15 | 0 | 40 | 0 to 20 | 9 to 15 | 64 to 90 | 100 |
| hangs the row over the short stand | no | 15 | 5 | 0 | 0 | 7.5 | 27.5 | 100 |
| lines the blocks up by hand and never uses the ruler | no | 0 | 2.5 | 0 | 20 | 3.8 | 26 | 0 |

These are scripted traces without physics. Rerun: `python -m task.RoboDojo.next_gen.pilots.claims` for the scene,
`python -m task.RoboDojo.next_gen.pilots.seeds` for the scores.

## Reviews

Round 1 (`reviews/round1_*.md`), on candidate 1, in which the small stand was always too short: both blind plans were
the reference execution and score 100.

| Finding | From | Severity | Answer |
| :-- | :-- | :-- | :-- |
| A block that is set down exactly moves less than 5 mm under the push and fails the episode. | A, B | major | The ruler has to touch every block, no more. |
| "Lift" can mean "raise"; then the table is free. | A | major | The instruction says "carry", and "in total". |
| Staging charges an order nobody asked for. | A, B | major | The instruction says "gather, and then push", and what counts is the last push. Straightening earlier costs nothing. |
| "Always the large stand" needs no reasoning; the small one looks too small. | A, B | major | The small stand is deeper and in half of the scenes long enough. This goes beyond what the user described, so it is listed in `docs/PROGRESS.md` for a decision. |
| Lining up by hand scores 85. | A | minor | Only blocks the ruler touched count for O: 26. |
| Set square parallel to the table, three blocks nearly in line. | A, B | minor | At least 3 degrees and 1.2 cm apart from that. |
| "Clear of every surface" has no threshold. | A | minor | 1 cm, stated above. |
| "Straight row" does not say how a block is turned. | A | minor | "All turned the same way". |
| Plan and economy both measure the weight of the surface. | A | minor | Kept: the five measurements are fixed; the overlap is 3 to 6 points. |

Round 2 (`reviews/round2_*.md`), on candidate 2 with new reviewers and a scene with the short stand: both blind plans
were the reference execution and score 100.

| Finding | From | Severity | Answer |
| :-- | :-- | :-- | :-- |
| "Always the large stand" passes every scene and loses 7 points on average, so the question the task is built around never decides a pass. | A, B | major | A pass needs the surface that takes the least lifting. The habits have their own table above. |
| A block passed from hand to hand in the air might count as two lifts. | A | major (B: minor) | It counts once; a scripted execution shows it. |
| Pushing blocks over the edge gets full Economy. | A, B | minor | A block that falls counts as lifted: 64 to 67 instead of 70. |
| A tap with the ruler is enough. | A, B | minor | The ruler has to be moving while it touches. Placing blocks exactly by hand and pushing afterwards stays allowed: that is careful work, and the instruction asks for the row to be pushed, not for blocks to travel. |
| "All turned the same way" earns no points. | B | minor | The heading is part of O. |
| How lifts are counted is not said. | A, B | minor | "Every lift counts, however far it goes, and sliding a block along does not." |
| The headings of big0 and small0 have no stated range, and the small stand was not run with physics. | A, B | minor | 12 to 45 degrees, see the layout. Seeds 0 to 9 are run in the simulator, about half of them with the long stand. |
| "Set square" does not describe the tool; stands are called platforms in the list. | A, B | minor | "Long three-sided ruler" and "stand" in both. |
| The brief lists masses and says the robot learns weights by lifting. | B | minor | The list replaces the pictures' lack of scale for a reader. The ranking needs only "a big block weighs more than a small one". |

Round 3 (`reviews/round3_*.md`), on candidate 3 with new reviewers: both blind plans were the reference execution and
score 100.

| Finding | From | Severity | Answer |
| :-- | :-- | :-- | :-- |
| The pass follows the surface, but the instruction names the weight lifted: the same 0.75 kg passes when the small stand is tried first and fails on the table, and 1.35 kg passes. | A, B | major | The instruction asks for the surface to which the least weight has to be moved and for no more weight than that. Both are needed for a pass, so no execution that moves more passes over one that moves less. |
| Lowering a block to the table is not "lifting" it. | A | major | "Lift" is gone. What counts is that a block rests on another surface than before. |
| The masses never need to be read: "small stand if the row fits, otherwise large, never the table" passes every scene. | B | major | Four arrangements of the blocks. Each surface is the best one in 25 to 45% of the scenes, and that habit passes 49%. |
| A brush of the ruler counts as a push. | A, B | minor | The ruler has to move against the side of a block, with all four gathered. Sweeping it over the tops counts for nothing. |
| "Squarish stand means use the large one" needs no sum. | A | minor | It passes about half of the scenes now. The row is still 14 cm long in all of them; varying it needs blocks of other sizes. |
| The stands' sizes do not say that they are the top. | A | minor | Said in the brief for reviewers. |
| The ruler and the large stand may be parallel. | B | minor | At least 3 degrees apart (claim `ruler_to_stands_deg`). |
| Lifts below 1 cm are free; what "clear of a surface" means is open. | B | minor | Lifting within a surface is free now. |
| Reach on 20 seeds only, scores without physics. | A, B | minor | Seeds 0 to 9 are run in the simulator with both lengths of the stand. |
| "Push with the ruler" can mean pushing blocks against it. | B | minor | "Push the ruler against them." |

Round 4 (`reviews/round4_*.md`), on candidate 4 with new reviewers, the last round the guide allows: both blind plans
were the reference execution and score 100.

| Finding | From | Severity | Answer |
| :-- | :-- | :-- | :-- |
| The weights never have to be added: "the surface with two blocks, and if the row does not fit there, the one with the single big block" is right in every scene. | A, B | major | A big block weighs 1.5, 2 or 3 times as much as a small one, and in 55% of the scenes the two small ones start together on the large stand. The rule passes 71% of the scenes now, the reverse of it 46%. |
| The same mistake costs P half or all, depending on how many surfaces hold the row. | A | minor | Any surface but the best earns nothing under P. |
| Going back from a wrong surface is charged by P and by E. | B | minor | P looks at the surface the row ends on; E charges the detour. |
| Is parking a block on another surface "moving more weight"? | A | minor | The instruction says so. |
| Where the ruler may end is open. | B | minor | "The ruler may stay where it ends". |
| The blocks can be bumped with the ruler and then straightened by hand. | A | minor | Kept: straightening them by hand before the push is allowed as well, so nothing is gained. |
| The score separates weakly, the verdict well. | A, B | minor | The shares of the five measurements are fixed. Habits are listed by pass rate first. |
| The top of the black stand is hard to tell from its side in the wrist picture. | B | minor | Painted grey after round 5. |
| The ruler does not turn blocks that start far askew. | B | minor | On the large stand one block starts at most 22 degrees off, which the ruler can do; the others are carried and set down straight. |
| Reach and collisions on 10 seeds only. | A, B | minor | Seeds 0 to 9 are run in the simulator with the new scenes. |

Round 5 (`reviews/round5_*.md`), on candidate 5 with new reviewers: both blind plans were the reference execution and
score 100.

| Finding | From | Severity | Answer |
| :-- | :-- | :-- | :-- |
| "Least weight" does not say whether the ruler counts. It has to be lifted onto a stand but not onto the table, and nobody can see how heavy it is. | A, B | major, minor | "Block weight", and "the ruler does not" count. |
| Closing the last block by hand against the ruler gives a perfect row, but fails. | A | minor | The instruction says "against all four" now. |
| Four blocks set down exactly by hand and then dabbed with the ruler one by one pass. | A, B | minor | Kept. Whoever does that has done what was asked. The task does not show that the ruler was needed. |
| Shoving blocks off the stands fails but scores up to 90, more than careful work on the wrong surface. | A | minor | Question 4 in `docs/PROGRESS.md`. |
| The black top of a stand cannot be told from its black front. | B | minor | The tops are grey now: a sheet of colour that nothing collides with. Looked at in all three cameras on three scenes. |
| Reach and collisions on 10 seeds only. | A, B | minor | The arms reach everything the reference needs on 100 of 100 scenes; on seed 44 one hand has to hold the ruler nearer to its middle, which the script had not tried. In the simulator it passed on 20 of 20 before the tops were grey, and on seed 44 since, with 100 points. |
| The sheet for reviewers lacks the section on which block starts where. | B | minor | It is "The choice of surface" above. The sheet had left it out. |
| A habit passes 71% of the scenes with a mean of 93. | A, B | minor | Kept. Report how many scenes pass first, the mean second. |

## Open points

- No reviewer has seen the answers to round 5.

- Whether the length of the small stand can be judged in the head camera. The claims compute how much of it is visible,
  not how well a policy can measure it.
