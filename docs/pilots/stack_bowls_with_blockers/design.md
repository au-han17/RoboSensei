# stack_bowls_with_blockers: design

Status: candidate 2, changed after the first review round. Scene claims hold on 200 seeds, the scripted executions
score as below on 40 seeds, and a robot script reaches everything on 12 of 12 seeds (arm geometry, no physics).

## Instruction

> Nest the three bowls inside one another, empty. The dolls that stand in them belong in the row on the mats, one
> doll to a mat, so that all five stand in order of height. Do not knock anything over, use as few pick-ups as you
> can, and return both arms to where they started.

Why each part is there:

| Words | What they settle |
| :-- | :-- |
| "inside one another, empty" | A bowl that rests on a doll is stacked but not nested. |
| "one doll to a mat, so that all five stand in order of height" | The rule of the row. That one of the standing dolls may have to move first is left to be worked out. |
| "do not knock anything over" | Justifies the care score. |
| "as few pick-ups as you can" | States the cost that the economy score uses. It also settles in which direction the row runs. |

## What changed from the draft, and why

| Flaw | Change |
| :-- | :-- |
| "Where it belongs" was never said. | The instruction gives the rule of the row. |
| Mats, dolls and bowls stood on a grid parallel to the table. | The row is slanted by 4 to 9 degrees, mats and dolls have headings of their own, the bowls are neither in line nor sorted by size. |
| One fixed drawing. | Positions, the free mats and the dolls in the bowls are drawn per seed, and half of the seeds are mirrored. |
| Care repeated staging: both looked at a doll left under a bowl. | Care measures whether anything fell over. |
| Economy counted "any grasp", so two arms working at once were one. | Every time an object is lifted counts. |
| Two free mats and two dolls: a coin flip that a glance decides, since the dolls differed by up to 44% in height. | The dolls differ by 12 to 13%. In four of five scenes a free mat lies where neither doll belongs, and one standing doll has to move by one mat first. |

## Layout (metres, before mirroring)

x to the right, y away from the robot, from the origin of RoboDojo's saved scenes: the arms stand at
(±0.30, -0.45), the centre of the table is at (0, -0.05).

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| five mats | 8 cm, 11 cm apart | row centred at (0.0, -0.03) | +-0.02, +-0.01; slanted 4 to 9 degrees | Behind the bowls. Every mat is within 52.2 cm of one arm; a hand tilted by 15 degrees reaches 56 cm. |
| five dolls | 10.5, 9.3, 8.25, 7.3 and 6.5 cm high, 50 g each | three on mats, two in bowls | any three of the five, in order, on any three of the five mats | At most one of them stands on a mat that another one needs. |
| big bowl | 18 cm, 250 g | one of (0.27, -0.23), (0.02, -0.24), (-0.24, -0.23) | +-0.03, +-0.03 | At least 3.5 cm of room to everything for the fingers. |
| medium bowl | 14 cm, 320 g | another one of the three | the same | |
| small bowl | 11 cm, 320 g | the third one | the same | |

The dolls are the five of `sort_nesting_dolls_by_size`, scaled. Both dolls in the bowls stick out over the rim.

## Which mat is whose

In a complete row the tallest doll stands at one end and so on; the row could run either way. The way for which
fewer standing dolls have to move is the best one, and it is never a tie: in each of 200 scenes the other way moves
at least one doll more. In 80% of the scenes one standing doll has to move by one mat, in 20% none has to.

## Lures

| Lure | Why it tempts | What rules it out | Margin |
| :-- | :-- | :-- | :-- |
| the two free mats, taller doll towards the tall end | right in one scene of five, and no doll of the row has to be touched | a doll would stand between a taller and a smaller one that are the wrong way round | heights differ by 12 to 13% (8 mm or more); a head camera sees them side by side |
| the nearest free mats | shortest way | right in fewer than one scene of ten | the same |
| the row turned round | also in order | more dolls have to be picked up | one to three pick-ups |

## Executions that must score the same

Either doll first. The doll of the row that has to move is lifted, or slid along the table. Either arm. Dolls first or
one bowl at a time. Small into medium before or after the medium one goes into the big one. Dragging a bowl or the
nest nearer for the other arm. Handing something from one hand to the other in the air is one lift.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | a bowl is empty before another goes into it | both | neither |
| C | largest lean of a doll or bowl that nobody holds | 29 degrees | 52 degrees, which also fails the episode |
| O | two bowls seated in the nest, two dolls from the bowls standing on mats | all four | none |
| P | dolls that had to be moved (the two from the bowls, and the one of the row if one is in the way) that stand on the mat where the row is in order with the fewest dolls moved | all | none |
| E | fewest lifts (two dolls, two bowls, and the doll of the row if one is in the way) divided by those made. An object counts as lifted when its underside is held more than 3.5 cm up, so dragging and riding along in a bowl are free | the fewest | falls in proportion |

A doll stands on a mat if its middle is over the mat (8 cm wide).

Pass: the bowls are seated and empty, five dolls stand in order, nothing leaned by 52 degrees, both arms are empty and
at their start pose.

Points per measurement, mean over 40 scenes:

| Execution | Pass | S | C | O | P | E | Score | Original check |
| :-- | :-- | --: | --: | --: | --: | --: | --: | --: |
| dolls to their places, bowls nested, in any order | yes | 15 | 10 | 40 | 20 | 15 | 100 | 100 |
| fetches a doll before its mat is free, has to set it down on the way | yes | 15 | 10 | 40 | 20 | 12.5 | 97.5 | 100 |
| both dolls on the table first, sorted in at the end | yes | 15 | 10 | 40 | 20 | 10.6 | 95 to 96 | 100 |
| sorts the row the other way round | yes | 15 | 10 | 40 | 0 | 8.2 | 71 to 74 | 100 |
| knocks a doll over and stands it up again | no | 15 | 0 | 40 | 20 | 15 | 90 | 100 |
| fills the two free mats | no | 15 | 5 | 40 | 0 to 6.7 | 7.5 | 67.5 to 74 | 100 |
| dolls left on the table | no | 15 | 5 | 20 | 0 | 7.5 | 47.5 | 100 |
| stacks the bowls with the dolls inside | no | 0 | 0 | 0 | 0 | 0 | 0 | 100 |

These are scripted traces without physics.

## Reviews

Round 1 (`reviews/round1_*.md`), on candidate 1: both blind plans were the reference execution and score 100.

| Finding | From | Severity | Answer |
| :-- | :-- | :-- | :-- |
| Two dolls and two free mats are a coin flip that a glance solves. | A, B | major | Heights 12 to 13% apart, varying gaps, and mostly a standing doll that has to move first. Filling the free mats is right in 15 to 20% of the scenes, and never for one kind of scene only. |
| The mat for the taller doll is 52.7 cm from the nearer arm, "about 50" is the stated reach. | A, B | major | The row lies 2 cm nearer. The brief now states the measured reach per tilt of the hand (50 cm upright, 56 cm at 15 degrees). |
| "Lift" is not defined; a hand-over could count twice. | A, B | minor | Defined above. |
| "No more often than you need to" can mean "no object twice". | A | minor | "As few pick-ups as you can". |
| Bowls stand in a line, sorted by size. | A, B | minor | Any order, at least 2 cm out of line. |
| Care watches dolls only, and 14 degrees is not "knocked over". | A, B | minor | Bowls count too, and points are lost from 29 degrees on. |
| Staging and economy both charge a bowl set on a doll. | B | minor | Kept: one is about the order, the other about the lifts. It costs 7.5 and 3 to 5 points. |
| Rows of the table cannot be recomputed. | A, B | minor | The five sub-scores are listed. |

## Open points

- The reference execution with physics: do the dolls stand stably in bowls and on mats.
- A second round with new reviewers.
