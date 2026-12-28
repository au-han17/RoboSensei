# push_T_two_targets: design

Status: candidate 6. Candidate 5 went through a fifth round of reviews on 26 December: no blocker, one major finding from
each reviewer. One is answered below, the other is a question about the framework for the user. No new reviewer has seen
the answers. Scene claims hold on 200 seeds and the scripted executions score as below on 50 seeds. The results from the
simulator are in `rollouts_until_2026-12-27.md`.

## Instruction

> Push a T block onto each of the two red T shapes on the table: the block that matches it in size, lined up as exactly
> as you can. Slide the blocks without lifting them, without pushing one with another, and no farther than you
> need to. Leave the spare block where it is and return both arms to where they started.

Why each part is there:

| Words | What they settle |
| :-- | :-- |
| "the block that matches it in size" | A block that is too large covers the smaller pad, and one that is too small lies inside it. Without these words "it is on the red shape" is a defensible result. |
| "lined up as exactly as you can" | Justifies grading the exactness. |
| "without pushing one with another" | Pushing the smaller T in while the big one still lies there, and sliding the big one home through the block beside its way, are otherwise fair ways to save time. |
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
| smaller pad | 8.4 x 6.4 cm, or 10.1 x 7.7 cm where the medium T fits | (0.25, -0.225) | +-0.03, +-0.025 | In front of one arm. The rim is 2 to 2.5 mm all round. |
| big pad | 13.4 x 10.2 cm | (0.01, -0.085) | +-0.03, +-0.02; at least 24 cm from the smaller pad | In reach of both arms. The rim is 3 mm. |
| big T | 12.8 x 9.6 cm | 7.5 to 10.5 cm behind the smaller pad | covers 11 to 32% of the pad; no block fits there before it has given way by 2 cm | Has to leave before another block can take the pad, and still shows how large the pad is. |
| near block | the medium T (9.6 x 7.2 cm) or the small one (8.0 x 6.0 cm) | 14.5 to 17.5 cm beside the smaller pad | within 3.5 cm of the far block's straight line | A third of the pushing. In half of the scenes it is the spare. In about half of the scenes the big T runs into it if it is slid straight home, turning evenly. |
| far block | the other one | (-0.255, -0.205) | +-0.025, +-0.045 | On the far side, 45 to 56 cm from the smaller pad and in front of the other arm, so both arms are needed when it is the right one. It lies beside the hand at rest: further out, the hand hid it from the head camera. |

The four kinds of scene are equally frequent: the small or the medium T fits the smaller pad, and it is the far or the
near block. So "take the near block", "take the far block" and "the smallest block to the smaller pad" are each right in
half of the scenes.

Half of the scenes are mirrored left to right. Every block starts 35 to 145 degrees from the heading it needs and at
least 10 degrees off any multiple of 90. No two shapes come closer than 8 degrees to parallel, and none comes closer than
that to a table edge. All blocks are 1.5 cm thick. Things that do not overlap by design are at least 2.5 cm apart.

The first version had everything 7 to 9.5 cm further away, where a hand that points straight down cannot turn a
block. The blocks are slid, not lifted, held by the stem or the bar. In this layout a script does that on 200 of
50 of 50 seeds, in at most 530 of the 1200 steps (`pilots/dry.py`; arm geometry only, no physics).

## Lures

| Lure | Why it tempts | What rules it out | Margin |
| :-- | :-- | :-- | :-- |
| the near block on the smaller pad | at most 37% of the pushing | where it is the spare, it is not the size of the pad | medium T on the small pad: sticks out by 12 mm in length and 8 mm in width; small T on the medium pad: 20 and 16 mm too short |
| straight line for the far block | the shortest | the spare block stands on it and is pushed ahead towards the pad | the way round is at most 12% longer |
| the big T straight home | the shortest | the near block stands on it in about half of the scenes, whether that is the spare or not | in the others the way is free |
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
| S | when the block that matches the smaller pad comes to rest there, the big T has left it, and not because another block shoved it: how far it went, times how far it was shoved. Brushing a block while the hand pushes does not count as being shoved | 2 cm away, shoved at most 3 mm | not moved, shoved 1 cm, or the matching block never comes |
| C | how far the spare block was moved at most, even if it was put back, or how far another block shoved the matching one, whichever is more | 5 mm | 1 cm, from where on the run fails as well |
| O | how exactly each pad is covered by the block of its size, mean of both; for each block the worse of distance and heading counts | 3 mm and 3 degrees | 20 mm or 20 degrees |
| P | the first of the two smaller blocks parked on the smaller pad: at rest with its middle within 3 cm of the pad's | the one of its size | the spare, or none |
| E | straight distances of the two right blocks to their pads, plus the arcs for turning them (at 6 cm from the middle for the big T, 4 cm for the other: where a hand holds the bar), divided by the distance all blocks were pushed, measured at the middle of a block's outline | up to 1.25 times that | falls in proportion |

The two pads are independent parts of the job; which one is served first does not matter.

Pass: both pads served within 7 mm and 7 degrees (the tolerance of `push_T`), no block shoved by another one by 1 cm or
more, the spare block moved less than 1 cm, no block lifted, both arms within 15 cm of where they started. Lifting a block
voids the score. The limit is 3 mm, measured at the middle of its underside and for longer than 0.2 s, so that one tipped
edge does not count; sliding lifts a block by at most 0.1 mm in the simulator.

An episode ends once KATA has passed it and both hands have then kept still for three seconds, so a hand that hovers
over a pad to look can still correct what it sees.

Points per measurement, mean over 50 scenes:

| Execution | Pass | S | C | O | P | E | Score | Original check |
| :-- | :-- | --: | --: | --: | --: | --: | --: | --: |
| right blocks, big first, the other one round the spare; three ways of turning | yes | 15 | 10 | 40 | 20 | 15 | 100 | 100 |
| the same, but the big T brushes the matching block for 2 cm and moves it by 4 mm | yes | 15 | 10 | 40 | 20 | 15 | 100 | 100 |
| clears the pad half way, serves it, finishes the big T | yes | 15 | 10 | 40 | 20 | 15 | 100 | 100 |
| the matching block lands 6 mm off, the hand waits above it for a look, then nudges it home | yes | 15 | 10 | 40 | 20 | 15 | 100 | 100 |
| right blocks, but squeezing past the spare one and shoving it by 5 cm | no | 15 | 0 | 40 | 20 | 15 | 90 | 100 |
| far block straight through, pushing the spare ahead of it | no | 0 | 0 | 20 | 0 | 5 | 25 | 0 |
| big T straight home, shoving the right block beside its way by 3 cm | no | 15 | 0 | 40 | 20 | 15 | 90 | 100 |
| a block shoves the big T off the pad, by as little as possible or more | no | 0 | 0 | 40 | 20 | 15 | 75 | 100 |
| near block first, then corrected | no | 15 | 0 | 40 | 0 | 15 | 70 | 100 |
| big T home, nothing else | no | 0 | 3.3 | 20 | 0 | 5 | 28 | 0 |
| near block on the smaller pad, where the far one fits | no | 0 | 0 | 20 | 0 | 5 | 25 | 100 |
| far block on the smaller pad, where the near one fits | no | 0 | 0 | 20 | 0 | 4 | 24 | 100 |
| does nothing | no | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

These are scripted traces without physics. Until 24 December the straight line was thought to shove the spare block aside
and to end with both pads served (90 points). In the simulator the matching T never arrived: it ended 8 to 10 cm from its
pad on seeds 0, 3 and 5, for 24 to 25 points. It pushed the spare block ahead each time. On seed 3 that came
to rest 26 mm from the middle of the pad, which is what the script on paper does now. On seeds 0 and 5 the arms changed
hands on the way: the second hand came down where the two blocks lay side by side and tipped the spare one up by 13 to
15 mm, and RoboDojo's limit of 1 cm for lifting ended the episode there.

Squeezing past with half the room was first put on paper as a shove of 2 cm (97 points). In the simulator it was 34, 51
and 163 mm on seeds 0, 3 and 5 of the scenes of that time, so the script on paper shoves by 5 cm now.

The far block, where it is the wrong one, has to pass the near block and the big one at home. On 25 of the 30 such scenes
among seeds 0 to 59 of the scenes before candidate 6 a way with one bend left them alone; on the other five none was
found. Taken straight on one of these, the block pushed the big one 3 cm off its pad and the score fell from 24 to 4. The
rollouts are therefore recorded on scenes that have such a way.

The original check accepts either small block on the smaller pad. RoboDojo ends an episode as soon as its check passes, so
a robot that had taken the wrong block was stopped before it could correct that. An episode of a pilot now goes on until
KATA passes it, too, or until the step limit (`PatientRewardManager` in `env/environment/process_task.py`).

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

Round 3 (`reviews/round3_*.md`), on candidate 3 with new reviewers: both blind plans were the reference execution and
score 100.

| Finding | From | Severity | Answer |
| :-- | :-- | :-- | :-- |
| The big T may shove the right block beside its way for free, against "without letting one bump into another". | A, B | major | Every shove counts, whichever two blocks it is: 1 cm fails the episode, and C measures it. New execution `big_straight_through`: 79, fail. |
| Nudging the big T by 2 cm and stopping earns full Staging. | A, B | minor | Staging is read when a block comes to rest on the smaller pad. |
| Economy counts straight distances, but blocks have to be turned. | A, B | minor | The arc a block describes when it is turned about the hand is part of the best distance; a quarter more stays free. |
| Two of the four kinds are twice as frequent as one other. | B | minor | 25% each. |
| 1 cm of lifting is allowed although the instruction forbids it. | A, B | minor | 3 mm. |
| "Parked", the rims, "arms where they started" and how distance and heading combine are not said. | A, B | minor | Said above. |
| The far block does not always need both arms. | B | minor | True: 59 cm is the worst case, see the layout. |
| The object list tells sizes that a robot has to judge from pictures. | A | minor | The tested robot gets the instruction and the cameras only. The list helps a reader who cannot measure in a picture. |

## Open points

- Whether 1.25 leaves enough room for the corrections that pushing with closed fingers needs.
- The hand that brings the matching block may push the big T off the pad with a finger. No block touches another, so S
  and C are not reduced, as the scoring says. It happened on seed 2 of `shoves_the_big_one`: S was full, but the big T
  dragged the matching block 12 mm off its pad when it left, and the episode failed with 71 points. No reviewer has seen
  this case.

## Round 4

Both reviewers, working blind, chose the reference plan (100 points). No blocker, two major findings each.

| Finding | By | Severity | Answer |
| :-- | :-- | :-- | :-- |
| S charges a bump although the hand moved the big T off the pad. | A, B | major | `pushed` counted any way travelled in contact with another block. It counts only what a block travels while no hand touches it. A graze keeps full marks; the bump itself is charged under C. |
| Stopping after the big T (28) scores less than going on with the wrong block (40). | A | major | S is paid when the matching block arrives, so the wrong block ends at 24 or 25. |
| A lift of 3 mm voids the score, and the measured point is not named. | B | major | It is the height of the block's middle. Measured on 8 runs in the simulator with an upright hand on the stem: 0.12 mm at most, 25 times less than the limit. With a hand that leans by 25 degrees (`leaning_hand`, 4 runs) it is 0.09 mm, and all four pass with 100. |
| "Always the near block" passes half of the scenes. | A, B | minor | With two candidates that cannot be avoided. The mean falls from 70 to 62. |
| The 70% that is visible of the smaller pad leaves out what the big T covers. | A, B | minor | True. The pad is seen in full once the big T has gone, which is before its size matters. |

## Round 5

Both new reviewers, working blind, chose the reference plan (100 points). No blocker, one major finding each. The reviews
are `reviews/round5_*.md`.

| Finding | By | Severity | Answer |
| :-- | :-- | :-- | :-- |
| The episode can end while the hand hovers over the pad to look and is about to nudge the block: 7 mm are enough for a pass, 3 mm for full marks. | A | major | It ends once both hands have kept still for three seconds after the pass. New execution `looks_then_nudges`, 100 points. Confirmed in the simulator (`rest_test.py`): moving hands kept an episode open for 5 s, and it ended 3.1 s after they stopped. |
| Runs that shove a block fail, but can score more (90 to 94) than a clean run that is 7 mm off (91). | B | major | Half answered. Care reaches zero at 1 cm, where the run fails, so such a run gets 90 at most, just below the lowest pass. More would need a cap for failed runs or other shares, which is question 4 in `docs/PROGRESS.md`. |
| The far block is less than half visible behind the hand at rest, although 70% was claimed. | A, B | minor | True, and it was a fault of the check: the outline of the arms lacked the open fingers. The outline is taken from rendered images now, the far block lies beside the hand, and every scene was drawn again. |
| Where the 3 mm of lifting are measured is not said. | A, B | minor | At the middle of the underside, for longer than 0.2 s. |
| The radius of the arcs is not said. | A, B | minor | 6 cm for the big T, 4 cm for the other. |
| "Bump" can mean any touch. | A, B | minor | "Without pushing one with another." |
| "Always the near block" passes half of the scenes. | A, B | minor | Unavoidable with two candidates. Results should be reported apart for scenes in which the near and the far block is right. |
| The big T is always the one in the way. | A | minor | True. S asks for the order, not for a discovery. |
| The bar of the smaller pad is never covered, so one comparison of two bars decides. | B | minor | That comparison is the reasoning the task asks for. The sizes differ by 20%, 6 to 13 pixels. |
| Economy hardly bites. | A | minor | True for the way round; it is meant to leave room for corrections. |
