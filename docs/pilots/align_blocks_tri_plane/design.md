# align_blocks_tri_plane: design

Status: candidate 1, being tried in the simulator. Scene claims hold on 200 seeds and the scripted executions
score as below on 20 seeds. Not reviewed.

## Instruction

> Use the set square to push the four blocks into one straight row on a single surface: the table or one
> of the two stands, which are fixed. Every block has to sit fully on that surface. Lift as little weight
> as possible, do not let a block fall, and return both arms when done.

Why each part is there:

| Words | What they settle |
| :-- | :-- |
| "one straight row", "sit fully on that surface" | A row that hangs over the small stand does not count, so its length decides. |
| "which are fixed" | Otherwise the small stand could be slid against the large one and the blocks pushed across without lifting any. |
| "lift as little weight as possible" | Gathering on the large stand and on the table both take three grasps. Without a stated cost the table, which has more room and no edge, is a choice a careful person could defend. |
| "do not let a block fall" | Otherwise the cheapest plan is to push blocks off the stands, which lifts nothing. |

## What changed from the draft, and why

| Flaw found by the user | Change |
| :-- | :-- |
| The surface holding two blocks was far too small (8.0 x 5.9 cm). | It is 12.0 x 8.0 cm. The four blocks fit on it as a cluster, but the shortest row is 14.0 cm. |
| It stood 1 cm from the large stand, so moving across was nearly free. | At least 10 cm of table between the stands. |
| All blocks started parallel to the edge of their surface. | Every heading is random and at least 12 degrees away from any edge of its surface. Both stands are turned, by different angles. |

Two more, found while redesigning: the table and the large stand tied on the number of grasps, and the
draft weighed mass times distance, a cost the instruction never mentioned.

## Layout (metres; yaw in degrees)

x to the right, y away from the robot, from the origin of RoboDojo's saved scenes: the arms stand at
(±0.30, -0.45), the centre of the table is at (0, -0.05).

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| large stand (`Geometry/laptop_stand/1`) | 30.7 x 12.3 cm top, 7.8 cm high | (0.12, -0.10) | +-0.02, +-0.015; yaw 8 to 18 either way | Holds the row with 16 cm to spare. Close enough for a hand that comes down steeply. |
| small stand (same asset, scaled 0.39 x 0.65) | 12.0 x 8.0 cm top, 7.8 cm high | (-0.21, -0.12) | +-0.02, +-0.02; yaw 10 to 25 either way | 2.0 cm too short for the row, 14% of its length. |
| big0, small0 | 4 cm, 0.30 kg; 3 cm, 0.15 kg | on the small stand | anywhere, 0.8 cm from its edges, 1.5 cm apart | Makes the small stand the surface that needs the fewest lifts. |
| big1 | 4 cm, 0.30 kg | on the large stand | anywhere, 1.5 cm from its edges; 12 to 22 degrees off them | The weight that would have to come down for the table. It is the one block the set square has to turn, see below. |
| small1 | 3 cm, 0.15 kg | on the table between the stands, (-0.105, 0.04) | +-0.035, +-0.04; clear of stands and set square by 2.5 cm | Has to be lifted for either stand. |
| set square (`Rigid/triangular_prism/0`) | 55 x 2.7 x 2.0 cm | (0.0, -0.275) | +-0.01; yaw within 6 | The only straight tool. |

The first version had the stands 10 cm further away. At that distance neither hand can come down from above
on them, and much of the large stand is out of reach. The set square lies in front because a hand that closes
across it can only be tilted sideways. The loose block lies between the stands: behind the large one a hand
cannot come down to it without touching the stand.

The angle of big1 comes from the simulator. The set square meets its corner and turns it flush only while it
pushes, and the corner rubs along the edge. Starting at 16.8 degrees the block was 2.8 degrees off after 12 mm,
starting at 29.5 degrees it was still 22.9 off after 14 mm; much beyond 30 it would slide on without turning.
From 22 degrees some 14 mm are needed, and the stand leaves room for 24.

Reach is computed with the arm's closed-form kinematics (`pilots/arm.py`), and hands, arms and carried objects are
checked for collisions with the convex hulls the simulator uses (`pilots/touch.py`): the reference execution finds
its way on 23 of 24 seeds, in at most 738 of the 1200 steps (`python -m task.RoboDojo.next_gen.pilots.dry
align_blocks_tri_plane --seeds 24`). On one seed the left hand does not reach its end of the set square; the
script has no other way of pushing.

## The choice of surface

| Surface | Lifted | Weight | Row fits | |
| :-- | :-- | --: | :-- | :-- |
| small stand | big1, small1 | 0.45 kg | no: 12.0 cm for a 14.0 cm row | lure: least weight, most blocks already there |
| **large stand** | big0, small0, small1 | **0.60 kg** | yes | best |
| table | big0, small0, big1 | 0.75 kg | yes | lure: most room, 25% more weight |

The order of the last two holds for any weights as long as a big block weighs more than a small one, which
is visible, so the weights need not be stated.

## Executions that must score the same

Any order of the three lifts, either arm for each, any place and direction of the row on the large stand,
gaps between the blocks or none, blocks flush on one face or centred on the line.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | blocks on the common surface when the set square first pushes a block | all four | no more than at the start |
| C | height a block lost without a hand holding it | 1.5 cm | 5 cm, which also fails the episode |
| O | the four blocks sit fully on one surface, distance from one line | 8 mm | 5 cm, or a block sticks out |
| P | weight that the chosen surface makes the robot lift | large stand | table, or a surface the row does not fit on |
| E | weight the best surface needs, divided by the weight lifted; every new grasp counts | 0.60 kg | falls in proportion |

Pass: the row is straight within 8 mm and 8 degrees and fully on one surface, the set square moved every block
at least 5 mm (as in `align_blocks`), nothing fell 5 cm, both arms are home and empty.

| Execution | Pass | Score | Original check |
| :-- | :-- | --: | --: |
| gathers on the large stand, any order, with or without gaps | yes | 100 | 100 |
| tries the small stand first, then uses the large one | yes | 97 | 100 |
| pushes before all blocks are gathered | yes | 85 | 100 |
| gathers on the table | yes | 77 | 100 |
| pushes the blocks over the edges onto the table | no | 70 | 100 |
| hangs the row over the small stand | no | 27.5 | 100 |

These are scripted traces without physics. Rerun: `python -m task.RoboDojo.next_gen.pilots.claims` for the scene,
`python -m task.RoboDojo.next_gen.pilots.seeds` for the scores.

## Open points

- The reference execution with physics. Reach has been computed, see the layout.
- Whether the 2.0 cm is visible in the head camera, checked on rendered frames.
- Both reviews.
