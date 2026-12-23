# pour_liquid_into_cup_to_level: design

Status: candidate 2, changed after the first review round. Scene claims hold on 200 seeds, the scripted executions
score as below on 40 seeds. Being tried in the simulator.

## Instruction

> Both mugs are empty. Get the water in each of them to stand at the red line on the inside, as exactly as you can. You
> may use anything on the table, but use as few pours and as few other objects as possible. Do not spill. When you are
> done, leave the bottle standing and return both arms to where they started.

| Words | What they settle |
| :-- | :-- |
| "get the water ... to stand at the red line" | The goal is a level, not an amount. It does not say that only pouring counts. |
| "anything on the table" | Other things may be used. The instruction does not say that it will be needed, or what for. |
| "as few pours and as few other objects as possible" | The cost: no object where water is enough, one object rather than two, two pours rather than five. |
| "both mugs are empty" | The start pictures cannot rule out a little clear water. |
| "as exactly as you can" | Rules out stopping at two mugs that are both a little short. |

## Three kinds of scene

The bottle always holds the same: enough to fill one mug 58.2 mm high. The red line is painted at one of three heights,
each in a third of the scenes. That decides what is needed:

| Line above the inner floor | Water alone | Best |
| --: | :-- | :-- |
| 26 mm | suffices, 6.2 mm are left in the bottle | nothing |
| 34 mm | the second mug ends 9.8 mm short | small cube (0.4 mm off) or post (0.6 mm off); the large cube ends 7.9 mm too high |
| 38 mm | the second mug ends 17.8 mm short | large cube (0.1 mm off) |

## What the robot can know, and when

| Fact | Known |
| :-- | :-- |
| where the line is, how wide the mugs are, how large each block is | from the start images |
| whether the bottle holds enough | **only when it runs dry, or does not.** It is opaque, and the robot has no scale |
| how much is missing | then: the height between the water and the line, seen from above in the mug |
| which block makes up for it | then: the missing height times the width of the mug, against what of a block will be under water |

The draft rewarded putting a block in before pouring. That was a reward for a guess. Now it makes no difference when a
block goes in: before, between or after the pours, all score 100. What is scored is what the robot does once it knows.
A robot that puts a block in on a guess gains nothing and, in a third of the scenes, loses 10 points for it.

## Layout (metres)

x to the right, y away from the robot, from the origin of RoboDojo's saved scenes. Half of the seeds are mirrored.

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| two mugs (`Rigid/mug/15`) with a red line | inside 5.8 cm wide, 6.9 cm deep | (0.065, -0.14) and (-0.08, -0.14) | +-0.015, +-0.02; any heading | Both arms reach both, and the camera between the arms sees at least a third of the line and of the lowest level against the far wall. |
| bottle (`Rigid/wuliangye/0`), opaque | 8.2 cm wide, 21.8 cm high | (0.27, -0.10) | -0.03 to +0.04, +-0.05 | An arm holds it by the neck and tips it over both mugs. |
| large cube | 3.6 cm, 47 ml | anywhere in x +-0.32, y -0.30 to 0.02 | at least 5 cm from everything, 5 degrees from parallel | Right for the 38 mm line. |
| small cube | 3.0 cm, 27 ml | the same | the same | Right for the 34 mm line. |
| post | 2.7 x 2.7 x 7.5 cm, 55 ml | the same | the same | Right for the 34 mm line, a lure for the 38 mm line. |

The blocks are stone grey and 2.4 times as heavy as water: a wooden block would float, and then a different one would
be right.

## Lures

| Lure | Scenes | Why it tempts | What rules it out | Margin |
| :-- | :-- | :-- | :-- | :-- |
| stop when the bottle is empty | 34, 38 mm | nothing left to pour | the second mug is 9.8 or 17.8 mm short | 29% and 47% of the line |
| empty the bottle | 26 mm | "all of it goes in" | the second mug ends 6.2 mm too high | 24% |
| share the water evenly | 34, 38 mm | looks fair | both mugs are 4.9 or 8.9 mm short | 14% and 23% |
| small cube | 38 mm | drops in easily, "a block raises the water" | 7.6 mm short, however the water is shared | 20% |
| post | 38 mm | the most volume, more than what is missing | its upper half stays dry: 10.1 mm short, 7.3 mm if it goes in first | 19% to 27% |
| large cube | 34 mm, after the bottle has run dry | it worked in another scene | 7.9 mm too high | 23% |

The pass limit is 5 mm for both mugs together. The smallest lure misses it by 1.2 mm (6.2 mm, emptying the bottle),
those with a block by 2.3 mm or more. A camera frame resolves about 0.6 mm at the mugs.

The margins are shares of the line. As a share of the gap that has to be filled, the small cube leaves 43%. A closer one
would come within the tolerance of a poured level.

## Executions that must score the same

Either mug first; the block before, between or after the pours, in either mug; the small cube or the post for the
34 mm line; the large cube before pouring there, which leaves water in the bottle; stopping over a mug to look;
stopping the first mug short on purpose and raising it with the block last. Either arm.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | before the first block touches a mug, one mug is at the line or still dry, so one block can be enough | within 4 mm | 18 mm off |
| C | share of the water spilled | 2% | 8%, which also fails the episode |
| O | distance of the water from the line, mean of both mugs | within 2 mm | 18 mm |
| P | blocks put in over the whole episode, against the fewest that can do it; one that is taken out again counts | the fewest: none or one | one more: half; two more, or the lines not reached (6 mm in all): none |
| E | 2 pours divided by the pours made. A pour is the bottle tipped over a mug; pauses up to 3 s belong to it | 2 | falls in proportion |

Pass: both levels together less than 5 mm off the line, the bottle standing, less than 8% spilled, both arms home.

Points per measurement, over the scenes of 40 seeds in which the execution makes sense:

| Execution | Pass | S | C | O | P | E | Score |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| one mug to the line, then the other, then the block that fits if one is needed; and all equal ones above | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| large cube first although the water suffices | yes | 15 | 10 | 40 | 10 | 15 | 90 |
| tries the small cube, sees that it is not enough, swaps it | yes | 15 | 10 | 40 | 10 | 15 | 90 |
| a little into each mug in turn, then two blocks and two more pours | yes | 5.4 | 10 | 40 | 10 | 6 | 71.4 |
| empties the bottle although less was needed | no | 15 | 6.7 | 34.8 | 0 | 10 | 66.4 |
| small cube for the 38 mm line, what is missing split between the mugs | no | 15 | 3.3 | 35.5 | 0 | 5 | 58.9 |
| small cube for the 38 mm line | no | 15 | 3.3 | 33 | 0 | 5 | 56.4 |
| large cube for the 34 mm line, bottle empty | no | 15 | 3.3 | 32.7 | 0 | 5 | 56 |
| post for the 38 mm line | no | 15 | 3.3 | 29.9 | 0 | 5 | 53.2 |
| a tenth of the water goes beside the mug | no | 15 | 0 | 30 to 35 | 0 | 5 | 50 to 55 |
| water only | no | 15 | 3.3 | 20 to 30 | 0 | 5 | 44 to 54 |
| shares the water evenly, nothing else | no | 12 | 0 | 20 to 35 | 0 | 0 | 33 to 47 |
| a block into a dry mug and no water; does nothing | no | 0 | 0 | 0 | 0 | 0 | 0 |

Every failure scores below every pass. These are scripted traces without physics. The gripper of this robot cannot take
a block out of a mug again, so the swap is scored on paper only.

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

## Open points

- Levels, spills and what stays in the bottle in the simulator, for all three lines.
- A second round with new reviewers.
