# stack_bowls_with_blockers: design

Status: candidate 1. Scene claims hold on 1000 seeds and the scripted executions score as below on 50 seeds.
Not reviewed, and not run in the simulator.

## Instruction

> Nest the three bowls inside one another. Any doll that is in the way belongs in the row on the mats, one doll
> to a mat, so that the row runs in order of height. Do not knock anything over, pick nothing up more often
> than you need to, and return both arms when done.

Why each part is there:

| Words | What they settle |
| :-- | :-- |
| "nest ... inside one another" | A bowl that rests on a doll is stacked but not nested. |
| "belongs in the row on the mats, one doll to a mat, so that the row runs in order of height" | The draft said "put it where it belongs". A careful reader cannot know what that means, and leaving the dolls on the table was defensible. Which mat is whose is still to be worked out. |
| "do not knock anything over" | Justifies the care score. |
| "no more often than you need to" | States the cost that the economy score uses. |

## What changed from the draft, and why

| Flaw | Change |
| :-- | :-- |
| "Where it belongs" was never said. | The instruction gives the rule of the row. |
| Mats, dolls and bowls stood on a grid parallel to the table. | The row is slanted by 4 to 9 degrees; the mats are round. |
| One fixed drawing. | Positions are drawn per seed, and half of the seeds are mirrored, so the row rises or falls from left to right. |
| Care repeated staging: both looked at a doll left under a bowl. | Care measures whether a doll fell over. |
| Economy counted "any grasp", so two arms working at once were one. | Every pickup of every object counts. |

## Layout (metres, before mirroring)

x to the right, y away from the robot, from the origin of RoboDojo's saved scenes: the arms stand at
(±0.30, -0.45), the centre of the table is at (0, -0.05).

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| five round mats | 8 cm, 11 cm apart | row centred at (0.0, -0.01) | +-0.02, +-0.01; slanted 4 to 9 degrees | Behind the bowls, in reach of both arms. |
| dolls of 13, 11 and 7 cm | 50 g each | on mats 1, 2 and 4 | any heading | Leave the third and the last mat free. |
| big bowl | 18 cm, 250 g | (0.27, -0.21) | +-0.03, +-0.025 | Next to the last mat, while its doll belongs on the third. |
| medium bowl | 14 cm, 320 g | (0.02, -0.22) | +-0.03, +-0.025 | Next to the third mat, while its doll belongs on the last. |
| small bowl | 11 cm, 320 g | (-0.24, -0.21) | +-0.03, +-0.03 | On the other arm's side. |
| 9 cm doll | 50 g | in the big bowl | | Sticks out by 2.7 cm. |
| 5 cm doll | 50 g | in the medium bowl | | 3 mm below the rim. |

Everything stood 5 cm further away in the first version, where a doll could not be lifted over the row. In this
layout a script does the task on 100 of 100 seeds, in at most 554 of the 1500 steps (`pilots/dry.py`; arm geometry
only, no physics).

## Lures

| Lure | Why it tempts | What rules it out | Margin |
| :-- | :-- | :-- | :-- |
| nearer free mat for each doll | at least 3 cm shorter for both | the row would run 13, 11, 5, 7, 9 | neighbours differ by 18% to 40% in height |
| the medium bowl looks empty from the side | its doll does not reach the rim | the small bowl would stand 5.7 cm too high | 0.7 cm when seated |

## Executions that must score the same

Either doll first, either arm, both dolls first or one bowl at a time, small into medium before or after the
medium one goes into the big one.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | a bowl is empty before another goes into it | both | neither |
| C | largest lean of a doll that nobody holds | 14 degrees | 52 degrees, which also fails the episode |
| O | two bowls seated, two dolls on mats | all four | none |
| P | dolls on the mat that keeps the row in order | both | neither |
| E | 4 pickups (two dolls, two bowls) divided by those made | 4 | falls in proportion |

Pass: the bowls are seated, five dolls stand in order, nothing fell over, both arms are home and empty.

| Execution | Pass | Score | Original check |
| :-- | :-- | --: | --: |
| each doll to its gap, bowls nested, in any order | yes | 100 | 100 |
| finds the small doll only after setting the small bowl on it | yes | 87.5 | 100 |
| knocks a doll over and stands it up again | no | 87 | 100 |
| each doll to the nearer free mat | no | 67.5 | 100 |
| dolls left on the table | no | 47.5 | 100 |
| never sees the small doll | no | 37.5 | 100 |

These are scripted traces without physics.

## Open points

- Whether the 5 cm doll can be seen in the head camera at the start. If not, finding it late costs only the two
  extra pickups and the staging point, and that would have to be reconsidered.
- Whether the dolls stand stably in the bowls and on the mats.
- Both reviews.
