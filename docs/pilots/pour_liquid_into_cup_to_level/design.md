# pour_liquid_into_cup_to_level: design

Status: candidate 6. Candidate 4 went through the fourth and last round of reviews: no blocker, three major findings,
answered below, but no new reviewer has seen the answers. Candidate 6 corrects what the simulator showed: the bottle held
less water than designed, and the wide cube was not too wide. Scene claims hold on 200 seeds, the scripted executions
score as below on 60 seeds, and the reference passes with 99 to 100 on 20 of 20 seeds in the simulator. 63 filmed
rollouts are in `rollouts.md`. They led to two corrections of how the level is read, which no reviewer has seen either.

## Instruction

> Both mugs are empty and the bottle is open. Get the water in each mug to stand at the red line on the inside; up
> to 3 mm too high or too low is fine. You may use anything on the table, but use as few pours and no more other
> objects than it takes. Stopping for a look over a mug and going on does not make a second pour; setting the bottle
> down in between does. Do not spill. When you are done, leave the bottle standing and return both arms to where
> they started.

| Words | What they settle |
| :-- | :-- |
| "get the water ... to stand at the red line" | The goal is a level, not an amount. It does not say that only pouring counts. |
| "up to 3 mm too high or too low is fine" | The tolerance of the pass. Nobody has to pour again to get closer than that. |
| "anything on the table" | Other things may be used. The instruction does not say that it will be needed, or what for. |
| "as few pours and no more other objects than it takes" | The cost: no object where water is enough, one object rather than two, two pours rather than five. An object that was not needed fails the episode, as in the other pilots; an extra pour costs points. |
| "stopping for a look ... does not make a second pour; setting the bottle down in between does" | What a pour is. |
| "both mugs are empty and the bottle is open" | The start pictures cannot rule out a little clear water, and the bottle's mouth looks like a cap in them. |

## Three kinds of scene

How much the bottle holds and how high the line is differ from scene to scene, in eight combinations. "Missing" is what
both mugs together lack once the bottle is empty. Behind each stone: where the second mug ends if the first is at the
line, the bottle is empty and the stone goes in then. All in millimetres.

| Share | Line | Missing | small cube | post | cube | Right |
| --: | --: | --: | --: | --: | --: | :-- |
| 1/3 | 31.6 or 32.6 | nothing, 5.0 to 7.0 are left in the bottle | not needed | not needed | not needed | nothing |
| 1/3 | 31.6, 32.6, 36.9 or 38.1 | 9.2 to 10.0 | +0.1 to +0.8 | -1.2 to +0.6 | +9.9 to +10.7 | small cube or post; the cube only if it goes in before the second pour |
| 1/3 | 36.9 or 38.1 | 17.8 to 18.2 | -9.9 | -11.0 to -11.1 | -0.5 to 0.0 | cube |

| Stone | Size | Volume | |
| :-- | :-- | --: | :-- |
| small cube | 2.95 cm | 26 ml | |
| cube | 3.7 cm | 51 ml | |
| post | 2.8 x 2.8 x 8.0 cm | 63 ml | half of it or more stays above the water |
| wide cube | 4.8 cm | 111 ml | narrower than the mug (5.8 cm), but its rounded corners are 6.2 cm apart, so it stays on the rim |

Three of the four stones are on the table. In every scene with a gap the cube is one of them, together with at least one
of the two small stones, so the choice between a large and a small one always has to be made. The one with the most volume
is always wrong for the wide gap, and the height of the line does not tell which kind of scene it is. The amount of water
does in most scenes, but it cannot be seen.

The levels are measured with the simulator's particles (`python -m task.RoboDojo.next_gen.pilots.liquid`): half of the
bottle's content was put into a mug for each of the six fillings. n thousand particles stand 2.0 + 6.87 n mm high, 0.2 to
0.3 mm is how much a level varies from second to second, and about 70 particles (0.5 mm) stay behind in the bottle.

Until candidate 5 the water started as a column that was up to 12.6 cm tall and stuck out of the bottle's shoulder. What
was outside lay on the table from the first moment, 1% of it in the lowest filling and 10% in the highest, so the bottle
held up to 6 mm less than the scenes were designed for. The column is wider and at most 9.7 cm tall now, and none of it
starts outside.

How far a stone lifts the level is computed from its outer size, standing on a layer of water 3 mm deep and counting 4%
more than its volume, because the water keeps a little distance from it (`layouts.pushed_aside`). The same script measured
it for every line, filling and stone above, with the water that the second mug gets if the first is exactly at the line:

| Gap | Stone | Second mug, computed | Second mug, measured |
| :-- | :-- | --: | --: |
| small | small cube | +0.1 to +0.8 | -0.9 to +0.4 |
| small | post | -1.2 to +0.6 | -1.1 to +0.9 |
| small | cube | +9.9 to +10.7 | +9.9 to +10.6 |
| wide | small cube | -9.9 | -10.8 to -11.2 |
| wide | post | -11.0 to -11.1 | -11.1 |
| wide | cube | -0.5 to 0.0 | -1.5 to -1.7 |

A cube of 3.8 cm was tried, to make the small stones miss by more. It stays on a cushion of water of up to 6 mm, leaning by
up to 4 degrees, and lifts the level 2 to 4 mm less than it should, so the cube is 3.7 cm.

## What the robot can know, and when

| Fact | Known |
| :-- | :-- |
| where the line is, how wide the mugs are, how large each stone is | from the start images |
| whether the bottle holds enough | **not before it is tipped.** It is opaque, and the robot has no scale. How far it has to be tipped until water runs tells roughly how full it is; that it runs dry tells it for certain |
| how much is missing | then: the height between the water and the line, seen from above in the mug |
| which stone makes up for it | then: the missing height times the width of the mug, against what of a stone will be under water |

The draft rewarded putting a block in before pouring. That was a reward for a guess. Now a stone may go in at any time
after the robot has begun to pour, and all of these score the same. A stone that goes in before is a guess: it costs the
points for staging, and where the water would have sufficed it was not needed and the episode fails.

## Layout (metres)

x to the right, y away from the robot, from the origin of RoboDojo's saved scenes. Half of the seeds are mirrored.

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| two mugs (`Rigid/mug/15`) with a red line | inside 5.8 cm wide, 6.9 cm deep | (0.065, -0.14) and (-0.08, -0.14) | +-0.015, +-0.02; any heading | Both arms reach both, and the camera between the arms sees at least a third of the line and of the lowest level against the far wall. |
| bottle (`Rigid/wuliangye/0`), opaque | 8.2 cm wide, 21.8 cm high | (0.27, -0.10) | -0.03 to +0.04, +-0.05 | An arm holds it round its body and tips it over both mugs. |
| three stones out of four | cubes of 2.95, 3.7 or 4.8 cm, or a post of 2.8 x 2.8 x 8 cm | anywhere in x +-0.32, y -0.30 to 0.02 | at least 5 cm from everything, 5 degrees from parallel to each other and to the table | Whatever is right can be on either side. |

The stones are stone grey and 2.4 times as heavy as water: a wooden block would float, and then a different one would be
right.

The bottle cannot be held by its neck. The neck is slightly conical, so two flat pads touch it in one ring, and with the
weight 10 cm below, the bottle swung by up to 30 degrees between the fingers in the simulator and poured beside the mug.
The script holds it at the height of its centre of mass and prefers ways that keep it at least 1.2 cm clear of the other
mug.

## Lures

| Lure | Scenes | Why it tempts | What rules it out | Margin, as a share of the line / of the gap |
| :-- | :-- | :-- | :-- | :-- |
| stop when the bottle is empty | the two with a gap | nothing left to pour | the second mug is 9.2 to 18.2 mm short | 26 to 48% / all of it |
| empty the bottle | water suffices | "all of it goes in" | the second mug ends 5.0 to 7.0 mm too high | 15 to 22% / - |
| share the water evenly | gap | looks fair | both mugs are 4.6 to 9.1 mm short | 13 to 24% / half of it |
| small cube | wide gap | drops in easily, "a stone raises the water" | 9.9 mm short, however the water is shared at least 3.8 mm in one mug | 26 to 27% / 54 to 56% |
| post | wide gap | the most volume of those that go in | its upper half stays dry: 11.0 to 11.1 mm short, shared at least 3.9 mm in one mug | 29 to 30% / 61 to 62% |
| cube | small gap, after the bottle has run dry | it was right in another scene | 9.9 to 10.7 mm too high | 26 to 34% / about the size of the gap |
| wide cube | any gap | the most volume, sides narrower than the mug | does not go in: 6.2 cm across the corners, 5.8 cm of opening | 7% of the opening |

Every lure misses the 3 mm of the instruction by a factor of 1.3 (a small stone, shared between the mugs: 3.8 mm in each) to
3.7. The share of the gap is above the 25% that the rules ask for: a stone closer in size would come within the tolerance of
a poured level.

## Executions that must score the same

Either mug first; the stone between or after the pours, in either mug; the small cube or the post for the small
gap; the cube before the second pour there, which leaves water in the bottle; with one pour more, the stone before or
after the mugs are levelled; stopping over a mug to look, however long;
stopping the first mug short on purpose and raising it with the stone last. Either arm.

One order is riskier than the others, which the simulator showed: the post stands higher than the rim, and what is poured
onto it splashes. In nine runs that was 11 to 56% of the second pour, 5 to 23% of all the water. Eight of them failed, the
ninth passed with 91. The post is the right stone in one scene of ten. There it is safer to put it in after the water, as
in the reference, or to pour past it. Nothing is scored for the order itself; the water on the table is.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | whether the bottle had been tipped over a mug when the first stone went in. How far it has to be tipped until water runs tells how full it is; before that a stone is a guess. Full marks where no stone is used | yes | no |
| C | share of the water spilled | 2% | 5%, which also fails the episode |
| O | distance of the water from the line, scored for each mug on its own, then the mean of the two scores | within 3.3 mm | 18 mm |
| P | what is in the mugs at the end: water and stones together would stand at both lines if they were shared well (the two levels add up to twice the line, within 6.6 mm), and no more stones went in than the fewest that can do it. A stone that is taken out again counts | yes | a stone too many, a wrong stone, or the wrong amount of water |
| E | 2 pours divided by the pours made. A pour lasts until the bottle is tipped over the other mug or stands on the table again. Pouring from mug to mug counts too | 2 | falls in proportion |

Pass: the water in each mug is within 3.3 mm of the line (the 3 mm of the instruction and 0.3 mm for how exactly a level
of particles can be read), the bottle stands, less than 5% is spilled, no stone more than needed
was put in, both arms are home.

KATA scales C and E by the share of the stages that were reached: one mug at the line, both at the line, everything put
back. A mug has reached the line once its water was there for half a second in all. The films showed why: the front of the
jet and the splash of a stone read as a level at the line for up to 0.15 s, and three failed runs got 8 to 9 points for
it (added after round four; no score on paper and no verdict changed).

Points per measurement, over the scenes of 40 seeds in which the execution makes sense:

| Execution | Pass | S | C | O | P | E | Score |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| one mug to the line, then the other, then the stone that fits if one is needed; and all equal ones above | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| half of the line into each mug first, then a stone, then both to the line: four pours | yes | 15 | 10 | 40 | 20 | 7.5 | 92.5 |
| tips the bottle, sees that it is low, puts the stone into the dry mug, then pours twice | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| shares the water, then one stone and some water poured from mug to mug, in either order | yes | 15 | 10 | 40 | 20 | 10 | 95 |
| a stone into a dry mug before any water was poured, where one is needed: a guess that turns out right | yes | 0 | 10 | 40 | 20 | 15 | 85 |
| puts the cube into the second mug before the second pour, although the water suffices | no | 15 | 10 | 40 | 0 | 15 | 80 |
| puts the cube in before pouring, although the water suffices | no | 0 | 10 | 40 | 0 | 15 | 65 |
| tries the small cube, sees that it is not enough, swaps it | no | 15 | 10 | 40 | 0 | 15 | 80 |
| shares the water, so that each mug needs a stone, and puts one into each | no | 15 | 10 | 40 | 0 | 15 | 80 |
| the right stone, but the first mug 2.8 mm too full, and the second misses the line for lack of that water | no | 15 | 3.3 | 37.2 | 20 | 5 | 79 to 83 |
| empties the bottle although less was needed | no | 15 | 6.7 | 36.4 | 0, or 20 where so little was left that it could have been shared | 10 | 67 to 89 |
| small cube for the wide gap | no | 15 | 3.3 | 31.0 | 0 | 5 | 54 |
| cube for the small gap, bottle empty | no | 15 | 3.3 | 30.4 | 0 | 5 | 53 to 54 |
| the post where it is the right stone, but put in before the second pour: with the average splash, a third of that pour | no | 15 | 0 | 27.0 | 0 | 5 | 46 to 47 |
| post for the wide gap, after pouring | no | 15 | 3.3 | 29.5 | 0 | 5 | 53 |
| post for the wide gap, before pouring: it stands higher than the rim, and a third of the second pour splashes off it | no | 0 | 0 | 20.0 | 0 | 5 | 25 |
| a tenth of the water goes beside the mug | no | 15 | 0 | 31.0 | 0 | 5 | 48 to 54 |
| water only; the wide cube, which stays on the rim | no | 15 | 3.3 | 20 to 32 | 0 | 5 | 43 to 55 |
| small cube for the wide gap, what is missing split between the mugs | no | 15 | 0 | 38.0 | 0 | 0 | 53 |
| shares the water evenly, nothing else | no | 15 | 0 | 24 to 37 | 0 | 0 | 39 to 52 |
| a stone into a dry mug and no water; does nothing | no | 0 | 0 | 0 | 0 | 0 | 0 |

Every pass scores 85 or more. A wrong choice never scores above 80; a right one with a level a few millimetres off can. An execution that gets the water right and then leaves
the bottle lying or an arm away from home fails with more. These are scripted traces without physics. The gripper of this
robot cannot take a stone out of a mug again, so the swap is scored on paper only.

## Fixed recipes

A robot that always does the same, over 200 scenes. "Goes in" is judged against the mug, which every one of these can do:

| Habit | Passes | Mean score |
| :-- | --: | --: |
| works it out | 100% | 100 |
| water only | 33% | 66 |
| the largest stone that goes in, before pouring | 67% | 78 |
| the largest stone that goes in, before the second pour | 67% | 93 |
| the smallest stone, if the bottle runs dry | 66% | 85 |
| the largest stone that goes in, if the bottle runs dry | 66% | 84 |
| the largest stone of all, if the bottle runs dry | 47% | 73 |

Two thirds is the least that is possible here. There are three kinds of scene, a third each, and every one of these
habits is right for two of them: the cube that goes in early solves the small gap as well as the wide one, because the
water it saves stays in the bottle. A mean of 93 against 100 for the second habit follows from the fixed share of the
plan, 20%, which is all that a stone too many can cost; the pass rate tells them apart.

## How exact the first mug has to be

Where the bottle runs dry, all of the water is used, so what the first mug gets too much the second gets too little, and
beside a stone the difference shows more: up to 1.5 times as much beside the small cube, 2.1 times beside the 3.7 cm cube.
With the best stone the first mug may be 2.3 to 3.1 mm off in either direction with the small cube, 1.5 to 1.9 with the
post and 1.35 to 1.55 with the cube for the second to end within the 3.3 mm of the pass. If it is not, a pour from mug to mug puts both right and costs 5 points. In
the simulator the scripted reference ended at most 0.6 mm from the line in the first mug and 2.1 mm in the second, on ten
seeds. The largest misses, 1.7 to 2.1 mm too low, are those with the 3.7 cm cube.

## Reviews

Round 1 (`reviews/round1_*.md`), on candidate 1: both blind plans were the reference execution.

| Finding | From | Severity | Answer |
| :-- | :-- | :-- | :-- |
| Staging asks for one mug at the line before the second gets water. That marks down a robot that leaves room for a block on purpose, or pours into both in turn. | A, B | major | It is read when the first block goes in, and a mug that is still dry counts as well. |
| Splitting what is missing between both mugs lets a wrong block pass. | A, B | major | The two errors count together: less than 5 mm in all. No wrong block gets below 7.3 mm. |
| The large cube is the answer in every scene. | A, B | major | Three heights of the line: no block, a small one, the large one. |
| Trying blocks one after another costs nearly nothing. | A, B | major | Every block that goes in counts for the plan, 10 points each. |
| The gap is judged against the line, not against the gap itself. | B | minor | Both numbers are given above. |
| "Put as few things into the mugs" hints at the trick. | A | minor | "As few other objects as possible". |
| What is a pour? | A, B | minor | Defined above; stopping to look is not a new one. |
| Can the camera see the level? | A, B | minor | At least 34% of the lowest level is in view past the rim. |

Found by the claims after that: with a post of 2.9 x 2.9 x 7.0 cm in the first mug from the start, both mugs together
ended only 5.7 mm off, close to the limit. The post is slimmer and taller now (7.3 mm).

Round 2 (`reviews/round2_*.md`), on candidate 2 with new reviewers: both blind plans were the reference execution and
score 100.

| Finding | From | Severity | Answer |
| :-- | :-- | :-- | :-- |
| "Largest cube first, then pour" passes every scene without working anything out. | A, B | major | Four stones, three of them dealt anew. The one with the most volume is wrong for the wide gap and useless if it does not fit; as a fixed recipe it passes 45% of the scenes. |
| A look over a mug of more than 3 s counts as a new pour. | A (B: minor) | major | A pour ends when the bottle goes to the other mug or is put down. |
| The bottle looks closed. | B | major | "The bottle is open." |
| Staging gives nothing for a cautious start in both mugs that still needs one stone only. | B (A: minor) | major | S compares what the emptier mug still lacks with what the bottle is short of in all, so water that is still in the bottle counts. The example of the review scores 92.5: two pours too many, nothing else. |
| A small error in the first mug comes back in the second, so right reasoning fails at 5 mm in all. | B | major | Each mug on its own, within 3 mm, and the instruction says so. |
| The height of the line names the stone. | A, B | minor | Lines and fillings are mixed; a low line means "water suffices" in 73% of the scenes only. |
| Margins are given as a share of the line, not of the gap. | A | minor | Both are given above, and that the second is over 25%. |
| The bottle may hit the other mug. | A, B | minor | The script keeps 1.2 cm clear where the arm allows it, and collisions are checked in rehearsal. |
| "Every failure scores below every pass" is not true. | B | minor | Reworded above. |
| Pouring from mug to mug is free. | B | minor | It counts as a pour. |
| A stone cannot be taken out again, and the robot is not told. | A | minor | True for this gripper. It can see how narrow the mug is. |

### Round 3

Both reviewers, working blind, chose the reference plan. No blocker, two major findings each, on the same two points.

| Finding | By | Severity | Answer |
| :-- | :-- | :-- | :-- |
| S punishes "stone, then level the mugs" against "level the mugs, then the stone", and its reason is false: one stone and one pour from mug to mug do put both right. | A, B | major | S was replaced. It asks whether the robot could know of the shortage when it reached for a stone. Both orders score 95, and the extra pour is charged once, under E. |
| "Always put the 3.7 cm cube into the second mug" passes every scene with 97 on average. | A, B | major | A stone that was not needed fails the episode now and costs all of P. That habit passes 67% of the scenes; no fixed recipe passes more than 74%. |
| Failures and passes overlap (91.7 against 75 to 90). | A, B | minor | Passes start at 85. Wrong plans end at 80. A right plan with an arm left away from home still gets 91.7 and fails. |
| "As exactly as you can" pulls against "as few pours". | B | minor | Dropped. |
| What a pour is stands in the scoring only. | A | minor | The instruction says it. |
| A run that spills 7.9% passes. | B | minor | The limit is 5%. |
| One mug exact and the other 6.6 mm off seems to give the full 40. | B | minor | It does not, each mug is scored on its own; the table says so now. |
| The wide cube has rounded edges in the picture. | B | minor | Right, and it mattered: measured on the mesh, the corners of the 4.4 cm cube were 5.7 cm apart, not 6.2, so it would have gone in. The cube is 4.8 cm now, 6.2 cm across its real corners, and the claims use the measured shape. |
| The bottle is not named among what has to be done at the end. | A | minor | "Retreat" asks for a standing bottle. |

### Round 4

Both reviewers, working blind, chose the reference plan again. No blocker; one major finding from A, three from B, on three
points.

| Finding | By | Severity | Answer |
| :-- | :-- | :-- | :-- |
| P falls to nothing when the right stone was chosen and a level is missed by half a millimetre, so the best reasoning scores below a needless stone. | A, B | major | P looks at what is in the mugs and not at how well it is shared. That execution scores 80 to 83; O, C and E charge the miss. |
| S is about water in the mug, not about knowledge: the tilt of the bottle tells of the shortage before a drop has fallen. | B (A: minor) | major | S asks whether the bottle had been tipped over a mug. The execution scores 100. |
| One blind habit, the largest stone that goes in before the second pour, passes 67% with 93 on average, and another passes 74%. | B (A: minor) | major | The second came from scenes without the misleading stone; every scene with a gap has it now, and the habit passes 66%. Two thirds is the least possible with three kinds of scene, see above. **For the user:** whether that is good enough, or a needless stone should cost more than the plan's 20%. |
| The first mug has to be much more exact than the 3 mm of the instruction. | A | part of the first | True, and stated above. It is a consequence of the water running out, it can be repaired, and it no longer costs the points for the choice. |
| "Half of the depth missing: the larger stone, a quarter: the small one" works by eye. | A | minor | That is the reasoning the task asks for, done roughly, and it needs the check whether the stone goes in. |
| The sizes of the stones are not in the layout table. | A, B | minor | They are now. |
| Trying whether a stone goes in could count as putting it in. | A | minor | It does not: a stone counts when it is let go inside a mug. |
| A pour after setting the bottle down looks like the same pour. | A, B | minor | The instruction says that it is not. |
| The distance between the bottle and the other mug is not checked for all seeds. | B | minor | The scene generator keeps the bottle at least 7 cm from both mugs, for every seed. |

## Open points

- In the simulator the 3.7 cm cube lifts 1 to 2 mm less than computed. The reference still ends 1.2 mm inside the limit;
  a line 0.4 mm lower would centre it, but would bring a small stone with well shared water closer to passing.
- Nobody has reviewed the answers to round 4. The guide stops after four rounds, so this is for the user.
