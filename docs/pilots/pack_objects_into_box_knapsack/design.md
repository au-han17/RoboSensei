# pack_objects_into_box_knapsack: design

Status: candidate 1, being tried in the simulator. Scene claims hold on 200 seeds and the scripted executions
score as below on 20 seeds. Not reviewed.

## Instruction

> Pack this box for a move so that what arrives is worth as much as possible. Anything that gets dirty or
> broken on the way is worth nothing. Values: shoe 60, toothbrush 50, toy car 45, hammer 30, power bank 25,
> correction tape 5 (already in the box). The box goes by van and over rough roads, so whatever is
> in it slides about and knocks together. The shoe is caked in wet mud, the toothbrush has no cap over its
> bristles, the hammer is solid steel and the toy car is a fragile collector's model. Lay everything flat on
> the floor of the box, side by side and all pointing the same way, with nothing on top of anything else. Do
> not drop anything, pick nothing up more often than you need to, and return both arms when done.

Why each part is there:

| Words | What they settle |
| :-- | :-- |
| "what arrives is worth as much as possible" | The cost. Without it, any set that fits is defensible. |
| "gets dirty or broken on the way is worth nothing" | Otherwise "a toothbrush can be rinsed" is a fair objection. |
| the sentence about the road and the four facts | From these the two conflicts follow. The instruction never says which items may not travel together. |
| "flat", "side by side", "pointing the same way", "nothing on top" | Turn the box into one width to share out. A power bank on its edge or a toothbrush across the end would otherwise make other sets fit. |
| "already in the box" | The tape is one of the items, not rubbish. Leaving it in is a real option that has to be worked out. |

## What changed from the draft, and why

| Flaw | Change |
| :-- | :-- |
| **The four most valuable items might have fitted.** Their boxes add up to 20.7 cm, but with the toothbrush along the handle of the hammer the real outlines could need as little as 15.4 cm of a 17 cm floor. | Other variants of shoe, car and hammer, and a box of 18.0 x 17.8 cm. The four now need at least 19.1 cm however they are nested. |
| Staging rewarded squaring the box first, which the instruction never asked for. | The tape starts across the floor of the box. Nothing else lies flat beside it, so it has to come out before the first item goes in. |
| The box was 10 cm deep. A finger is 2 cm thick 2.5 cm above its tip, so no hand could set the last item down between its neighbour and the wall. In the simulator it pushed the box 27 cm away. | A tray-like box, 3.5 cm deep (6.5 cm with its flaps). It "goes by van" instead of being closed. |
| "Lengthwise" is unclear in a floor that is nearly square. | Along or across is both fine, as long as all items point the same way. |
| The plan score gave 0.88 to the plan that ignores the road. | It starts at what that plan is worth on arrival (105) and ends at the best (120). |
| Care repeated the plan: it counted spoiled pairs. | Care measures whether anything was dropped. |

## Layout (metres; yaw in degrees)

x to the right, y away from the robot, from the origin of RoboDojo's saved scenes: the arms stand at
(±0.30, -0.45), the centre of the table is at (0, -0.05).

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| box (`Rigid/box/0`, 8.5% wider, 3% shorter, 36% as high) | floor 18.0 x 17.8 cm, walls 3.5 cm, 28 cm wide with its flaps | (0.0, -0.085) | +-0.02, +-0.015; yaw 8 to 20 either way | In reach of both arms. |
| tape (14.4 x 6.0 cm) | | on the floor of the box | yaw 38 to 52 to the box | At most 2.2 cm of floor is left beside it. |
| shoe (17.5 x 7.0), toothbrush (16.8 x 2.0), car (15.6 x 6.9), hammer (16.0 x 6.6), power bank (15.0 x 6.8) | cm | left, right or in front of the box, up to 0.40 to the side | anywhere clear of the others by 2.5 cm | No two are within 5 degrees of parallel. Which arm is nearer to what changes with the seed. |

The box stood 7 cm further away in the first version, too far to lift the tape over its walls. In this layout a
script packs the best set on 23 of 24 seeds without touching anything, in at most 709 of the 1500 steps
(`pilots/dry.py`: arm geometry and collisions, no physics). Items lie from left to right in the box: the hand is
widest in the direction in which it closes, and passes over the low walls that way. They go in from the lowest to
the highest, so that the fingers pass above what lies there already.

## Which set

| Set | Price | Arrives | Side by side | Fits in 17.8 | |
| :-- | --: | --: | --: | :-- | :-- |
| shoe, toothbrush, car, hammer | 185 | 90 | 22.1 cm | no, at least 19.1 cm nested | the four most valuable |
| shoe, toothbrush, car | 155 | 105 | 15.8 cm | yes | lure: highest price that fits; the mud ruins the toothbrush |
| toothbrush, car, hammer | 125 | 80 | 15.2 cm | yes | lure: sees the mud, misses the hammer |
| shoe, car | 105 | 105 | 13.8 cm | yes | keeps the most expensive item |
| toothbrush, car, tape | 100 | 100 | 14.9 cm | yes | lure: leaves the tape where it is |
| **toothbrush, car, power bank** | 120 | **120** | 15.7 cm | yes, 2.1 cm to spare | best |

All 63 sets are in `pilots/packing_sets.json` with their narrowest nesting, found on the outlines of the meshes.
Every set worth more than 120 is at least 1.7 cm too wide. The next best that could fit is worth 110.

The best set does not depend on how far the reader takes the hazards. If the mud ruins everything it touches, or
the hammer everything it hits, the other sets only get worse, because the best one has neither.

## Executions that must score the same

Any order of the three items, any order across the box, the row along or across it, either arm, anywhere on the
table for the tape.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | the first item set down lies on the floor of the box | yes | it lies on the tape |
| C | height an item lost without a hand holding it | 3 cm | 8 cm, which also fails the episode |
| O | items lying flat, side by side and parallel, out of three; nothing on top | three | none, or one on top of another |
| P | value that arrives | 120 | 105 or less |
| E | 4 pickups (tape, three items) divided by those made | 4 | falls in proportion |

Pass: everything in the box lies as asked, the set is the best one, nothing fell 8 cm, both arms are home and empty.

| Execution | Pass | Score | Original check |
| :-- | :-- | --: | --: |
| best set, any order, along or across | yes | 100 | 50 |
| packs the hammer, then swaps it for the power bank | yes | 95 | 50 |
| puts an item on the tape, clears it late | yes | 80 | 50 |
| best set, car dropped from the rim | no | 90 | 50 |
| most expensive set, or hammer beside the car, or tape left in | no | 80 | 50 |
| shoe and car only | no | 50 | 25 |
| best set on top of the tape | no | 0 | 50 |

The original check counts items; it has no way to tell these apart. These are scripted traces without physics.

## Open points

- Whether the gripper can lift the tape off the floor and set three items down with 2 cm to spare.
- Whether widths can be judged from the cameras. The closest call is 22.1 against 17.8 cm.
- Whether readers infer the two conflicts. The blind reviews will show it.
