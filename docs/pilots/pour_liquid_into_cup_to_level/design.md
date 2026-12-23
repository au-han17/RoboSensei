# pour_liquid_into_cup_to_level: design

Status: candidate 1, being tried in the simulator. Scene claims hold on 300 seeds and the scripted executions score
as below on 8 seeds. Not reviewed.

## Instruction

> Bring the water in both mugs up to the red line on the inside, as exactly as you can. You may use anything on the
> table, but pour as few times and put as few things into the mugs as possible. Do not spill, and leave the bottle
> standing and both arms back at rest when you are done.

| Words | What they settle |
| :-- | :-- |
| "bring the water ... up to the red line" | The goal is a level, not an amount. It does not say that only pouring counts. |
| "anything on the table" | Putting a block into a mug is allowed. The instruction does not say that it will be needed. |
| "pour as few times and put as few things into the mugs" | The cost, so that one block beats two and two pours beat five. |
| "as exactly as you can" | Rules out stopping at two mugs that are both a little short. |

## What the robot can know, and when

| Fact | Known |
| :-- | :-- |
| where the line is, how wide the mugs are, how large each block is | from the start images |
| that the bottle does not hold enough | **only when it runs dry.** It is opaque, and the robot has no scale |
| how much is missing | then: the height between the water and the line, seen from above in the mug |
| which block makes up for it | then: the missing height times the width of the mug is 47 ml, and the 3.6 cm cube has 47 ml |

The draft rewarded putting a block in before pouring. That was a reward for a guess, because nothing in the scene says
that the water will not be enough. Now it makes no difference when the block goes in: before, between or after the
pours, all score 100. What is scored is what the robot does once it knows.

## Layout (metres)

x to the right, y away from the robot, from the origin of RoboDojo's saved scenes. Half of the seeds are mirrored.

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| two mugs (`Rigid/mug/15`) with a red line 3.8 cm above the floor | inside 5.8 cm wide, 6.9 cm deep | (0.065, -0.14) and (-0.08, -0.14) | +-0.015, +-0.02; any heading | Both arms reach both, and the camera between the arms sees the far wall down to the floor. |
| bottle (`Rigid/wuliangye/0`), opaque | 8.2 cm wide, 21.8 cm high | (0.27, -0.10) | -0.03 to +0.04, +-0.05 | An arm holds it by the neck and tips it over both mugs. |
| cube | 3.6 cm, 47 ml | anywhere in x +-0.32, y -0.30 to 0.02 | at least 5 cm from everything, 5 degrees from parallel | The one block that closes the gap. |
| small cube | 3.0 cm, 27 ml | the same | the same | Lure. |
| post | 2.9 x 2.9 x 7.0 cm, 59 ml | the same | the same | Lure. |

The blocks are stone grey and 2.4 times as heavy as water: a wooden block would float, and then a different one would
be right.

## Lures

| Lure | Why it tempts | What rules it out | Margin |
| :-- | :-- | :-- | :-- |
| stop when the bottle is empty | nothing left to pour | the second mug is 18 mm short | 47% of the line |
| share the water evenly | looks fair | both mugs are 9 mm short | 23% |
| small cube | drops in easily, "a block raises the water" | leaves the level 7.6 mm short | 20%, reading error under 1 mm |
| post | it has the most volume, more than what is missing | it stands on the floor and its upper half stays dry: 8.4 mm short | 22% |

## Executions that must score the same

Either mug first. The cube before, between or after the pours, in either mug. Either arm.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | one mug is at the line when the second gets its first water, so only one can be left short | within 4 mm | 18 mm off |
| C | share of the water spilled | 2% | 8%, which also fails the episode |
| O | distance of the water from the line, mean of both mugs | within 4 mm | 18 mm, what is missing in all |
| P | what makes up for the missing water | the one block that does it alone | two blocks: half; three, or a single wrong one, or nothing: none |
| E | 3 (two pours, one block) divided by pours made and blocks put in | 3 | falls in proportion |

Pass: both levels within 4 mm of the line, the bottle standing, less than 8% spilled, both arms home.
