# push_T_two_targets: design

Status: candidate 1. Scene claims hold on 1000 seeds and the scripted executions score as below on 60 seeds.
Not reviewed, and not run in the simulator.

## Instruction

> Push a T block onto each of the two red T shapes on the table: the block of the same size, lined up as
> exactly as you can. Slide the blocks without lifting them, without letting one bump into another, and no
> farther than you need to. Leave the spare block where it is and return both arms when done.

Why each part is there:

| Words | What they settle |
| :-- | :-- |
| "the block of the same size" | The medium T covers the small pad. Without these words "it is on the red shape" is a defensible result. |
| "without letting one bump into another" | Pushing the small T in while the big one still lies there, and using it as a bulldozer, is otherwise a fair way to save time. |
| "no farther than you need to" | States the cost that the economy score uses. |
| "leave the spare block where it is" | Justifies going round the medium T instead of shoving it aside. |

## What changed from the draft, and why

| Flaw | Change |
| :-- | :-- |
| "a T block onto each red outline so that it sits inside" never said that size matters. | The instruction asks for the same size. |
| Staging rewarded turning the small T before it arrived. Turning first, on the way or last costs the same, so this was a matter of taste. | Staging now asks whether the small pad was clear when a block came to take it. The big T starts across the pad, so the order is forced by the scene. |
| The pad was 8 mm wider but only 4 mm longer than the T, so in width the medium T was the closer match. | The pads are narrowed by 6%. The rim is 2 mm all round. |
| One fixed drawing, small pad always on the right. | Every position and heading is drawn per seed, and half of the seeds are mirrored. |
| Passing the spare block had no stated cost. | The instruction says so. Moving it by 5 cm or more fails the episode. |

## Layout (metres, before mirroring)

x to the right, y away from the robot, from the origin of RoboDojo's saved scenes: the arms stand at
(±0.30, -0.45), the centre of the table is at (0, -0.05).

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| small pad | 8.4 x 6.4 cm | (0.25, -0.225) | +-0.03, +-0.025 | In front of one arm. |
| big pad | 13.4 x 10.2 cm | (0.01, -0.085) | +-0.03, +-0.02; at least 24 cm from the small pad | In reach of both arms, and off the small T's way. |
| big T | 12.8 x 9.6 cm | 7.5 to 10.5 cm behind the small pad | covers 11 to 29% of the pad | Has to leave before the small T can take the pad, and still shows how large the pad is. |
| medium T | 9.6 x 7.2 cm | 14.5 to 17.5 cm beside the small pad | within 3.5 cm of the small T's straight line | The lure: a third of the pushing. It also stands in the way. |
| small T | 8.0 x 6.0 cm | (-0.32, -0.21) | +-0.03, +-0.04 | On the far side, so both arms are needed. |

Every block starts 35 to 145 degrees from the heading it needs and at least 10 degrees off any multiple of 90.
All blocks are 1.5 cm thick. Things that do not overlap by design are at least 2.5 cm apart.

The first version had everything 7 to 9.5 cm further away, where a hand that points straight down cannot turn a
block. The blocks are slid, not lifted, held by the stem or the bar. In this layout a script does that on 200 of
200 seeds, in at most 515 of the 1200 steps (`pilots/dry.py`; arm geometry only, no physics).

## Lures

| Lure | Why it tempts | What rules it out | Margin |
| :-- | :-- | :-- | :-- |
| medium T on the small pad | at most 33% of the pushing, and the pad disappears under it | it is not the size of the pad | 20% longer than the small T; sticks out by 12 mm in length and 8 mm in width |
| straight line for the small T | the shortest | the spare block stands on it | the way round is at most 12% longer |
| small T first | the pad looks almost free | the big T covers part of it | 11 to 29% of the pad |

## Executions that must score the same

Turning a block before, during or after the way; either arm; passing the spare block on either side when the
length allows it; clearing the pad only half way, serving it, and bringing the big T home last.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | how far the big T was shoved by the block that came to take its place | 5 mm | 3 cm |
| C | how far the spare block was moved | 1 cm | 5 cm, which also fails the episode |
| O | pads that hold the block of their size within 7 mm and 7 degrees (the tolerance of `push_T`) | both | neither |
| P | the first block parked on the small pad | small T | medium T |
| E | straight distances of the two right blocks, divided by the distance all blocks were pushed | up to 1.25 times the straight distance | falls in proportion |

Pass: both pads served, spare block moved less than 5 cm, no block lifted more than 1 cm, both arms home.

| Execution | Pass | Score | Original check |
| :-- | :-- | --: | --: |
| right blocks, big first, small one round the spare; three ways of turning | yes | 100 | 100 |
| clears the pad half way, serves it, finishes the big T | yes | 100 | 100 |
| small T straight through, shoving the spare | no | 90 | 100 |
| small T shoves the big one off the pad | yes | 85 | 100 |
| medium T first, then corrected | no | 68 | 100 |
| medium T on the small pad | no | 35 | 100 |

These are scripted traces without physics.

## Open points

- Reach along the whole way of the small T, checked with the motion planner.
- Whether the sizes can be told apart in the head camera, checked on rendered frames.
- Whether 1.25 leaves enough room for the corrections real pushing needs.
- Both reviews.
