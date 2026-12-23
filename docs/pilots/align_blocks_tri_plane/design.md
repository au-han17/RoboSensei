# align_blocks_tri_plane: design

Status: candidate 3, after two rounds of reviews (no blocker; the major findings are answered below). Scene claims hold
on 200 seeds and the scripted executions score as below on 40 seeds. The robot script reaches everything on 12 of 12
seeds (arm geometry, no physics). Results from the simulator are in `rollouts.md` once they are recorded.

## Instruction

> Gather the four blocks on one surface, the table or one of the two fixed stands, and then push them with the long
> three-sided ruler into one straight row, all turned the same way and each sitting fully on that surface. Keep the
> total weight of the blocks you lift as small as you can: every lift counts, however far it goes, and sliding a block
> along does not. Do not let a block fall, and return both arms to where they started.

Why each part is there:

| Words | What they settle |
| :-- | :-- |
| "gather ... and then push" | The order in which the scene is prepared. |
| "one straight row", "sitting fully on that surface" | A row that hangs over the small stand does not count, so its length decides. |
| "all turned the same way" | The blocks have to be square to the row, not only their middles in line. Quarter turns are the same. |
| "fixed stands" | Otherwise the small stand could be slid against the large one and the blocks pushed across without lifting any. |
| "keep the total weight of the blocks you lift as small as you can" | Gathering on the large stand and on the table both take three grasps. Without a stated cost the table, which has more room and no edge, is a choice a careful person could defend. |
| "every lift counts, however far it goes, and sliding does not" | Weight times distance would favour the table in some scenes; whether a block turned on its stand counts was open. |
| "do not let a block fall" | Otherwise the cheapest plan is to push blocks off the stands, which lifts nothing. |

## What changed from the draft, and why

| Flaw found by the user | Change |
| :-- | :-- |
| The surface holding two blocks was far too small (8.0 x 5.9 cm). | It is 9 cm deep and about 12 cm long in one half of the scenes and 16 in the other. The four blocks fit on it as a cluster either way; the 14.0 cm row fits only on the longer one. |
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
| big0, small0 | 4 cm, 0.30 kg; 3 cm, 0.15 kg | on the small stand | anywhere, 0.8 cm from its edges, 1.5 cm apart | Makes the small stand the surface that needs the least lifting. The headings are 12 to 45 degrees off its edges, so the ruler may not square them alone; turning a block on the stand by hand is free. |
| big1 | 4 cm, 0.30 kg | on the large stand | anywhere, 1.5 cm from its edges; 12 to 22 degrees off them | The weight that would have to come down for the table. It is the one block the ruler has to turn, see below. At least 1.2 cm off the line through the other two. |
| small1 | 3 cm, 0.15 kg | on the table between the stands, (-0.105, 0.04) | +-0.035, +-0.04; clear of stands and ruler by 2.5 cm | Has to be lifted for either stand. |
| ruler (`Rigid/triangular_prism/0`) | 55 x 2.7 x 2.0 cm | (0.0, -0.275) | +-0.03, +-0.01; yaw 3 to 8 either way | The only straight tool. |

The first version had the stands 10 cm further away. At that distance neither hand can come down from above
on them, and much of the large stand is out of reach. The ruler lies in front because a hand that closes
across it can only be tilted sideways. The loose block lies between the stands: behind the large one a hand
cannot come down to it without touching the stand.

The angle of big1 comes from the simulator. The ruler meets its corner and turns it flush only while it
pushes, and the corner rubs along the edge. Starting at 16.8 degrees the block was 2.8 degrees off after 12 mm,
starting at 29.5 degrees it was still 22.9 off after 14 mm; much beyond 30 it would slide on without turning.
From 22 degrees some 14 mm are needed, and the stand leaves room for 24.

Reach is computed with the arm's closed-form kinematics (`pilots/arm.py`), and hands, arms and carried objects are
checked for collisions with the convex hulls the simulator uses (`pilots/touch.py`): the reference execution finds
its way on 20 of 20 seeds, in at most 759 of the 1600 steps (`python -m task.RoboDojo.next_gen.pilots.dry
align_blocks_tri_plane --seeds 20`).

## The choice of surface

| Surface | Lifted | Weight | Row fits | Short stand | Long stand |
| :-- | :-- | --: | :-- | :-- | :-- |
| small stand | big1, small1 | 0.45 kg | only in half of the scenes | lure: least weight, two blocks there | **best** |
| large stand | big0, small0, small1 | 0.60 kg | yes | **best** | lure: the obvious place for a row, 33% more weight |
| table | big0, small0, big1 | 0.75 kg | yes | lure: most room, 25% more weight | lure, 67% more |

So neither "always the largest stand" nor "always the least weight" is right: each fails in about half of the scenes
(claim: between 40 and 60%, 50% on 200 seeds), and a 14 cm row has to be compared with a stand of 12 or 16 cm. A run on the wrong surface fails, however straight its
row is: the instruction states the cost, so the surface is part of the job.
The order of the weights holds for any two kinds of block as long as a big one weighs more than a small one, which is
visible, so the weights need not be stated.

## Executions that must score the same

Any order of the lifts, either arm for each, a block passed from hand to hand in the air (one lift), sliding a block
along its stand first to make room, any place and direction of the row on the best surface, gaps between the blocks or
none, blocks flush on one face or centred on the line, straightening some blocks before the others are there and
pushing again when all are.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | blocks on the common surface when the ruler began its last push | all four | no more than at the start, or it never pushed |
| C | height a block lost without a hand holding it | 1.5 cm | 5 cm, which also fails the episode |
| O | the four blocks sit fully on one surface: distance from one line, times difference in heading, times the share of blocks the ruler pushed | 8 mm and 8 degrees | 5 cm or 37 degrees, or a block sticks out |
| P | weight that the chosen surface makes the robot lift | the cheapest surface that holds the row | the most expensive one, or one the row does not fit on |
| E | weight the best surface needs, divided by the weight lifted. A block counts each time it leaves a surface: held more than 1 cm clear of every surface, or fallen by more than 1.5 cm | 0.45 or 0.60 kg | falls in proportion |

Pass: the row is straight within 8 mm and 8 degrees and fully on the surface that needs the least lifting of those the
row fits on (3 mm over the edge are allowed), the ruler pushed every block, nothing fell 5 cm, both arms are empty and
back where they started. The ruler pushes a block when it touches it while it moves; how far the block goes does not
matter, because one that was set down exactly has nowhere to go.

Points per measurement, mean over 40 scenes. "Original check" is the final-state check of `align_blocks`:

| Execution | Pass | S | C | O | P | E | Score | Original check |
| :-- | :-- | --: | --: | --: | --: | --: | --: | --: |
| gathers where the least is lifted, any order, with or without gaps | yes | 15 | 10 | 40 | 20 | 15 | 100 | 100 |
| passes a block from hand to hand on the way | yes | 15 | 10 | 40 | 20 | 15 | 100 | 100 |
| straightens the block that is there, adds the others and pushes again | yes | 15 | 10 | 40 | 20 | 15 | 100 | 100 |
| tries the short stand first, then uses the large one | yes | 15 | 10 | 40 | 20 | 12 | 97 | 100 |
| uses the large stand although the row fits on the small one | no | 15 | 10 | 40 | 10 | 11.2 | 86 | 100 |
| gathers on the table | no | 15 | 10 | 40 | 0 | 9 to 12 | 77, or 74 with the long stand | 100 |
| pushes the blocks over the edges onto the table | no | 15 | 0 | 40 | 0 | 9 to 12 | 64 to 67 | 100 |
| hangs the row over the short stand | no | 15 | 5 | 0 | 0 | 7.5 | 27.5 | 100 |
| lines the blocks up by hand and never uses the ruler | no | 0 | 2.5 | 0 | 20 | 3.8 | 26 | 0 |

What fixed habits get, over all scenes:

| Habit | Passes | Mean score |
| :-- | :-- | --: |
| works out whether the row fits | all | 100 |
| tries the small stand, then moves to the large one if it does not fit | all | 98.5 |
| always the large stand | half | 93 |
| always the table | none | 75.5 |
| always the small stand | half | 64 |

Trying first is honest work: the robot finds out by acting and pays for the extra lifts, so it passes.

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

## Open points

- Whether the length of the small stand can be judged in the head camera. The claims compute how much of it is visible,
  not how well a policy can measure it.
