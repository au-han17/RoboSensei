# align_blocks_tri_plane: design

Status: candidate 1, not reviewed, not run in the simulator.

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

## Layout (table frame, metres; yaw in degrees)

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| large stand (`Geometry/laptop_stand/1`) | 30.7 x 12.3 cm top, 7.8 cm high | (0.12, 0.00) | +-0.02, +-0.015; yaw 8 to 18 either way | Holds the row with 16 cm to spare. In reach of both arms. |
| small stand (same asset, scaled 0.39 x 0.65) | 12.0 x 8.0 cm top, 7.8 cm high | (-0.21, -0.02) | +-0.02, +-0.02; yaw 10 to 25 either way | 2.0 cm too short for the row, 14% of its length. |
| big0, small0 | 4 cm, 0.30 kg; 3 cm, 0.15 kg | on the small stand | anywhere, 0.8 cm from its edges, 1.5 cm apart | Makes the small stand the surface that needs the fewest lifts. |
| big1 | 4 cm, 0.30 kg | on the large stand | anywhere, 1.5 cm from its edges | The weight that would have to come down for the table. |
| small1 | 3 cm, 0.15 kg | on the table in front of the stands | clear of stands and set square by 2.5 cm | Has to be lifted for either stand. |
| set square (`Rigid/triangular_prism/0`) | 55 x 2.7 x 2.0 cm | (0.0, -0.235) | +-0.01; yaw within 6 | The only straight tool. |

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

## Open points

- Reach of every start and goal position, checked with the motion planner.
- Whether the 2.0 cm is visible in the head camera, checked on rendered frames.
- Both reviews.
