# push_T_two_targets: design

Status: candidate 3, after two rounds of reviews (no blocker; the major findings are answered below). Scene claims hold
on 200 seeds and the scripted executions score as below on 40 seeds. Results from the simulator are in `rollouts.md`
once they are recorded.

## Instruction

> Push a T block onto each of the two red T shapes on the table: the block that matches it in size, lined up as exactly
> as you can. Slide the blocks without lifting them, without letting one bump into another, and no farther than you
> need to. Leave the spare block where it is and return both arms to where they started.

Why each part is there:

| Words | What they settle |
| :-- | :-- |
| "the block that matches it in size" | A block that is too large covers the smaller pad, and one that is too small lies inside it. Without these words "it is on the red shape" is a defensible result. |
| "lined up as exactly as you can" | Justifies grading the exactness. |
| "without letting one bump into another" | Pushing the smaller T in while the big one still lies there, and using it as a bulldozer, is otherwise a fair way to save time. |
| "no farther than you need to" | States the cost that the economy score uses. |
| "leave the spare block where it is" | Justifies going round the spare T instead of shoving it aside. |

## What changed from the draft, and why

| Flaw | Change |
| :-- | :-- |
| "a T block onto each red outline so that it sits inside" never said that size matters. | The instruction asks for the same size. |
| Staging rewarded turning the small T before it arrived. Turning first, on the way or last costs the same, so this was a matter of taste. | Staging now asks whether the small pad was clear when a block came to take it. The big T starts across the pad, so the order is forced by the scene. |
| The pad was 8 mm wider but only 4 mm longer than the T, so in width the medium T was the closer match. | The pads are narrowed by 6%. The rim is 2 mm all round. |
| One fixed drawing, small pad always on the right. | Every position and heading is drawn per seed, and half of the seeds are mirrored. |
| The small T was always right and always the far one, so "take the far block" and "smallest to the smaller pad" worked without comparing anything. | Four kinds of scene: the small or the medium T fits the smaller pad, and it is the near or the far block. |
| Passing the spare block had no stated cost. | The instruction says so. Moving it by 5 cm or more fails the episode. |

## Layout (metres, before mirroring)

x to the right, y away from the robot, from the origin of RoboDojo's saved scenes: the arms stand at
(±0.30, -0.45), the centre of the table is at (0, -0.05).

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| smaller pad | 8.4 x 6.4 cm, or 10.0 x 7.6 cm where the medium T fits | (0.25, -0.225) | +-0.03, +-0.025 | In front of one arm. The rim is 2 mm all round. |
| big pad | 13.4 x 10.2 cm | (0.01, -0.085) | +-0.03, +-0.02; at least 24 cm from the smaller pad | In reach of both arms, and off the other blocks' way. |
| big T | 12.8 x 9.6 cm | 7.5 to 10.5 cm behind the smaller pad | covers 11 to 32% of the pad; no block fits there before it has given way by 2 cm | Has to leave before another block can take the pad, and still shows how large the pad is. |
| near block | the medium T (9.6 x 7.2 cm) or the small one (8.0 x 6.0 cm) | 14.5 to 17.5 cm beside the smaller pad | within 3.5 cm of the far block's straight line | A third of the pushing. In 60% of the scenes it is the spare and stands in the way. |
| far block | the other one | (-0.32, -0.21) | +-0.03, +-0.04 | On the far side, so both arms are needed when it is the right one. |

Shares of the four kinds: the small T fits and is the far block 40%, the medium T fits and is the far one 20%, the small
T fits and is the near one 20%, the medium T fits and is the near one 20%. So "take the near block", "take the far block",
"the smallest block to the smaller pad" are each right in 40 to 60% of the scenes.

Half of the scenes are mirrored left to right. Every block starts 35 to 145 degrees from the heading it needs and at
least 10 degrees off any multiple of 90. No two shapes come closer than 8 degrees to parallel, and none comes closer than
that to a table edge. All blocks are 1.5 cm thick. Things that do not overlap by design are at least 2.5 cm apart.

The first version had everything 7 to 9.5 cm further away, where a hand that points straight down cannot turn a
block. The blocks are slid, not lifted, held by the stem or the bar. In this layout a script does that on 200 of
200 seeds, in at most 515 of the 1200 steps (`pilots/dry.py`; arm geometry only, no physics).

## Lures

| Lure | Why it tempts | What rules it out | Margin |
| :-- | :-- | :-- | :-- |
| the near block on the smaller pad | at most 33% of the pushing | where it is the spare, it is not the size of the pad | medium T on the small pad: sticks out by 12 mm in length and 8 mm in width; small T on the medium pad: 20 and 16 mm too short |
| straight line for the far block | the shortest | the spare block stands on it | the way round is at most 12% longer |
| the smaller block first | the pad looks almost free | the big T covers part of it | 11 to 32% of the pad |

The rule of three times the tolerance does not fit the first lure: which block lies on a pad is read from its identity,
not from its size, so no measurement error can turn one into the other. For the robot the two sizes differ by 20%,
about 6 pixels in the head camera.

## Executions that must score the same

Turning a block before, during or after the way; either arm; passing the spare block on either side when the
length allows it; clearing the pad only half way, serving it, and bringing the big T home last; both arms at work at
the same time (a shove counts only while one block touches another, never because both move); changing hands on the
way, which the far block needs anyway; pushing with closed fingers or holding a block by the stem.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | the big T has left the smaller pad, and not because another block shoved it: how far it went, times how far it was shoved | 2 cm away, shoved at most 3 mm | not moved, or shoved 1 cm, which also fails the episode |
| C | how far the spare block was moved at most, even if it was put back | 5 mm | 5 cm; 1 cm already fails the episode |
| O | how exactly each pad is covered by the block of its size, mean of both | 3 mm and 3 degrees | 20 mm or 20 degrees |
| P | the first block parked on the smaller pad | the one of its size | the spare, or none |
| E | straight distances of the two right blocks, divided by the distance all blocks were pushed, measured at the middle of a block's outline | up to 1.25 times the straight distance | falls in proportion |

The two pads are independent parts of the job; which one is served first does not matter.

Pass: both pads served within 7 mm and 7 degrees (the tolerance of `push_T`), the spare block moved less than 1 cm, no
block shoved the big T by 1 cm, no block lifted more than 1 cm, both arms where they started. Lifting a block voids the
score.

Points per measurement, mean over 40 scenes:

| Execution | Pass | S | C | O | P | E | Score | Original check |
| :-- | :-- | --: | --: | --: | --: | --: | --: | --: |
| right blocks, big first, the other one round the spare; three ways of turning | yes | 15 | 10 | 40 | 20 | 15 | 100 | 100 |
| clears the pad half way, serves it, finishes the big T | yes | 15 | 10 | 40 | 20 | 15 | 100 | 100 |
| far block straight through, shoving the spare | no | 15 | 0 | 40 | 20 | 15 | 90 | 100 |
| a block shoves the big T off the pad, by as little as possible or more | no | 0 | 10 | 40 | 20 | 15 | 85 | 100 |
| near block first, then corrected | no | 15 | 0 | 40 | 0 | 13 | 68 | 100 |
| big T home, nothing else | no | 15 | 3.3 | 20 | 0 | 5 | 43 | 0 |
| near block on the smaller pad, where the far one fits | no | 15 | 0 | 20 | 0 | 5 | 40 | 100 |
| far block on the smaller pad, where the near one fits | no | 15 | 0 | 20 | 0 | 3 | 38 | 100 |
| does nothing | no | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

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

Round 2 (`reviews/round2_*.md`), on candidate 2 with new reviewers: both blind plans were the reference execution and
score 100.

| Finding | From | Severity | Answer |
| :-- | :-- | :-- | :-- |
| The right block is in the same place in every scene and always the smallest, so nobody has to compare sizes. | A, B | major | Four kinds of scene, see the layout; claims `far_one_is_right` 61% and `smallest_is_right` 60% on 200 seeds. |
| The big T home and nothing else scores below the wrong block on the pad. | A (B: minor) | major | 43 against 40. Staging pays once the big T has left, no matter what comes next. |
| The numbers in the object list pair blocks and pads. | A | major | Names are dealt out per scene. A simulated robot gets the instruction and the pictures, not the list. |
| Order of the two parts. | A, B | minor | They are independent. |
| Two limits for the same shove, 8 mm and 1 cm. | A, B | minor | 1 cm in both places. |
| "As exactly as you can" against 7 mm. | A, B | minor | O is graded from 3 to 20 mm. The pass line stays at the tolerance of `push_T`. |
| The margin of the first lure is not three times the tolerance. | A, B | minor | Blocks are told apart by identity, see "Lures". |
| Shapes can be parallel to the table edge. | B | minor | At least 8 degrees off. |
| Scenes are mirrored and the table does not say so. | B | minor | Said now. |
| "The block of the same size": none has the same size. | B | minor | "The block that matches it in size." |
| At least 70% of every object is seen, yet up to 32% of the pad is covered. | A | minor | "Seen" is what the arms leave visible, at least 70%. What the big T covers comes on top and is its own claim, at most 32%. The two together were looked at in the start images only. |
| Shoving the spare still scores 90. | A, B | minor | The verdict is "fail". Whether failed runs should be capped is a question about the framework, listed in `docs/PROGRESS.md`. |
| Pushing with closed fingers is declared equal but was not run. | A | minor | True, it has only been scripted without physics. The recorded executions hold a block by its stem. |

## Open points

- Whether 1.25 leaves enough room for the corrections that pushing with closed fingers needs.
