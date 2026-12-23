# push_T_two_targets: design

Status: candidate 2, after one round of reviews (no blocker, two major findings, both answered below). Scene claims
hold on 200 seeds and the scripted executions score as below on 100 seeds. In the simulator the reference execution
of candidate 1 passed with 100 on the two seeds that were tried.

## Instruction

> Push a T block onto each of the two red T shapes on the table: the block of the same size, lined up as
> exactly as you can. Slide the blocks without lifting them, without letting one bump into another, and no
> farther than you need to. Leave the spare block where it is and return
> both arms to where they started.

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
| big T | 12.8 x 9.6 cm | 7.5 to 10.5 cm behind the small pad | covers 11 to 32% of the pad; no block fits there before it has given way by 2 cm | Has to leave before the small T can take the pad, and still shows how large the pad is. |
| medium T | 9.6 x 7.2 cm | 14.5 to 17.5 cm beside the small pad | within 3.5 cm of the small T's straight line | The lure: a third of the pushing. It also stands in the way. |
| small T | 8.0 x 6.0 cm | (-0.32, -0.21) | +-0.03, +-0.04 | On the far side, so both arms are needed. |

Every block starts 35 to 145 degrees from the heading it needs and at least 10 degrees off any multiple of 90. No
two of the five shapes come closer than 8 degrees to parallel, except the small T and the big one's pad.
All blocks are 1.5 cm thick. Things that do not overlap by design are at least 2.5 cm apart.

The first version had everything 7 to 9.5 cm further away, where a hand that points straight down cannot turn a
block. The blocks are slid, not lifted, held by the stem or the bar. In this layout a script does that on 200 of
200 seeds, in at most 515 of the 1200 steps (`pilots/dry.py`; arm geometry only, no physics).

## Lures

| Lure | Why it tempts | What rules it out | Margin |
| :-- | :-- | :-- | :-- |
| medium T on the small pad | at most 33% of the pushing, and the pad disappears under it | it is not the size of the pad | 20% longer than the small T; sticks out by 12 mm in length and 8 mm in width |
| straight line for the small T | the shortest | the spare block stands on it | the way round is at most 12% longer |
| small T first | the pad looks almost free | the big T covers part of it | 11 to 32% of the pad |

The rule of three times the tolerance does not fit the first lure: which block lies on a pad is read from its identity,
not from its size, so no measurement error can turn one into the other.

## Executions that must score the same

Turning a block before, during or after the way; either arm; passing the spare block on either side when the
length allows it; clearing the pad only half way, serving it, and bringing the big T home last; both arms at work at
the same time (a shove counts only while one block touches another, never because both move); changing hands on the
way, which the small T needs anyway; pushing with closed fingers or holding a block by the stem.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | how far the big T was shoved by the block that came to take its place; nothing if none came | 3 mm | 1 cm, which also fails the episode |
| C | how far the spare block was moved at most, even if it was put back | 5 mm | 5 cm; 1 cm already fails the episode |
| O | pads that hold the block of their size within 7 mm and 7 degrees (the tolerance of `push_T`) | both | neither |
| P | the first block parked on the small pad | small T | medium T, or none |
| E | straight distances of the two right blocks, divided by the distance all blocks were pushed, measured at the middle of a block's outline | up to 1.25 times the straight distance | falls in proportion |

Pass: both pads served, the spare block moved less than 1 cm, no block shoved the big T by 8 mm, no block lifted
more than 1 cm, both arms where they started. Lifting a block voids the score.

Points per measurement, mean over 40 scenes:

| Execution | Pass | S | C | O | P | E | Score | Original check |
| :-- | :-- | --: | --: | --: | --: | --: | --: | --: |
| right blocks, big first, small one round the spare; three ways of turning | yes | 15 | 10 | 40 | 20 | 15 | 100 | 100 |
| clears the pad half way, serves it, finishes the big T | yes | 15 | 10 | 40 | 20 | 15 | 100 | 100 |
| small T straight through, shoving the spare | no | 15 | 0 | 40 | 20 | 15 | 90 | 100 |
| small T shoves the big one off the pad, by as little as possible or more | no | 0 | 10 | 40 | 20 | 15 | 85 | 100 |
| medium T first, then corrected | no | 15 | 0 | 40 | 0 | 13 | 68 | 100 |
| medium T on the small pad | no | 15 | 0 | 20 | 0 | 0 | 35 | 100 |

These are scripted traces without physics.

## Reviews

Round 1 (`reviews/round1_*.md`): both blind plans were the reference execution and score 100.

| Finding | From | Severity | Answer |
| :-- | :-- | :-- | :-- |
| Shoving another block breaks the instruction but passes. | A, B | major | A shove of 1 cm of the spare or 8 mm of the big T fails the episode. |
| The least shove that makes room costs only 3 to 7 points. | B | major | No marks from 1 cm on. The scenes now guarantee that the big T has to give way by at least 2 cm (claim `big_must_give_way_mm`, worst 20.2 on 200 seeds), so no shove that makes room keeps a mark. |
| Staging is full for doing nothing. | A, B | minor | It counts only once a block has reached the small pad. An idle episode scores 0. |
| Which displacement of the spare counts. | A, B | minor | The largest one. |
| Turning a block held off its middle adds travel. | A, B | minor | Travel is measured at the middle of the outline, and 25% more than the straight distance is free. |
| Both arms at once, a handover and fingertip pushing are not listed as equal. | A, B | minor | Listed. |
| Big T and small pad nearly parallel. | B | minor | At least 8 degrees apart now. |
| The object list gives away the order. | B | minor | The list the reviewers get is shuffled. |
| One mistake is charged by O, P and C. | A, B | minor | Kept: the five measurements are fixed, and the mistake is the one the pilot is about. |
| Within 7 mm everything counts as exact. | A, B | minor | Kept: it is the tolerance of `push_T`, whose scores this pilot is compared with. |

## Open points

- Reach along the whole way of the small T, checked with the motion planner.
- Whether the sizes can be told apart in the head camera, checked on rendered frames.
- Whether 1.25 leaves enough room for the corrections real pushing needs.
- A second round with new reviewers.
