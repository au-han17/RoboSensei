# stack_bowls_with_blockers: design

Status: candidate 4, **clean**: the fourth review round, with two new reviewers, found no blocker and no major point. One
rule has been made stricter since then (a doll that lies does not count, see below), and on 26 December every scene was
drawn again, because in 44 of 50 the hand at rest hid more than 30% of a bowl or doll (see "Layout").
Scene claims hold on 200 seeds, the scripted executions score as below on 40 seeds. In the simulator the reference passes
with 100 on all 13 of the new scenes that were played. The results are in `rollouts_until_2026-12-27.md`.

## Instruction

> Nest the three bowls inside one another, empty. The dolls that stand in them belong in the row on the fixed mats, one
> doll to a mat, so that all five stand in order of height. Do not knock anything over, lift things as few times as you
> can, and return both arms to where they started.

Why each part is there:

| Words | What they settle |
| :-- | :-- |
| "inside one another, empty" | A bowl that rests on a doll is stacked but not nested. |
| "one doll to a mat, so that all five stand in order of height" | The rule of the row. That one of the standing dolls may have to move first is left to be worked out. |
| "do not knock anything over" | Justifies the care score. |
| "fixed mats" | Otherwise moving a mat instead of a doll is a fair solution. |
| "lift things as few times as you can" | States the cost that the economy score uses. It also settles in which direction the row runs. |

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
| five mats | 8 cm, 11 cm apart | row centred at (0.0, -0.03) | +-0.02, +-0.01; slanted 4 to 9 degrees | Behind the bowls. Every mat is within 52.4 cm of one arm; a hand tilted by 15 degrees reaches 56 cm. One arm alone can carry every doll from its place to its mat, the medium bowl into the big one and the small bowl into the medium one, with the hand tilted by 30 degrees at most (62 cm). |
| five dolls | 10.5, 9.3, 8.25, 7.3 and 6.5 cm high, 50 g each | three on mats, two in bowls | any three of the five, in order, on any three of the five mats | At most one of them stands on a mat that another one needs. |
| big bowl | 18 cm, 250 g | one of (0.27, -0.23), (0.02, -0.24), (-0.24, -0.23) | +-0.03, +-0.03 | At least 3.5 cm of room to everything for the fingers. |
| medium bowl | 14 cm, 320 g | another one of the three | the same | |
| small bowl | 11 cm, 320 g | the third one | the same | |

The dolls are the five of `sort_nesting_dolls_by_size`, scaled. Both dolls in the bowls stick out over the rim.

The flat floor of a bowl ends 18 mm from its middle, and the feet of the three tallest dolls are wider than that, so they
stand on the rising wall, 0.1 to 1.3 mm above the floor. Until 24 December every doll started at the height of the floor,
and with that inside the wall. The simulator threw it out: on seeds 14, 23 and 25 the tallest doll tipped by 27 to 31
degrees before the robot had moved, and RoboDojo rejected seed 14 as unstable. Now each doll starts 0.3 mm above the
height at which it rests. RoboDojo accepts a scene in which nothing turns by 30 degrees after the reset. In 49 of the 50
scenes of 26 December (`pilots/settle.py`) no doll turns by more than 5 degrees, except one by 10 on seed 29. On seed 28
the tallest doll fell over in the medium bowl, every time. It does so when it is turned by 136 degrees against the bowl;
at 134 and 138 it stands, and so it does at every tenth degree, in both bowls. Headings within 5 degrees of that are not
drawn any more, which changed the scenes of seeds 25, 28, 30 and 31. The four new
ones come to rest without a doll moving by 3 mm or 3 degrees.

At least 70% of everything can be seen in one of the start pictures. Until 26 December this was checked against an outline
of the arms that lacked the open fingers, as reviewers of three other pilots noticed. The outline comes from rendered
pictures now (`sight.py`). The ranges in the table are the same; scenes that fail the check are not drawn any more.

The three dolls on the mats start in order. That is a deliberate exception to "nothing in the start scene does part of
the job": the way the row runs now is what decides in which direction it is completed with the fewest lifts.

The robot gets the instruction and its cameras, not a list of heights. The five heights are 12 to 13% apart, two of the
dolls stand in bowls nearer to the camera, and one has to compare them to see which mats they need. A solver that is
handed the heights in centimetres only has to sort five numbers.

## Which mat is whose

In a complete row the tallest doll stands at one end and so on; the row could run either way. The way for which
fewer standing dolls have to move is the best one, and it is never a tie: in each of 200 scenes the other way moves
at least one doll more. In 80% of the scenes one standing doll has to move by one mat, in 20% none has to.

## Lures

| Lure | Why it tempts | What rules it out | Margin |
| :-- | :-- | :-- | :-- |
| the two free mats, taller doll towards the tall end | right in one scene of five, and no doll of the row has to be touched | a doll would stand between a taller and a smaller one that are the wrong way round | heights differ by 12 to 13% (8 mm or more): 1.4 to 2.7 pixels in the head camera, about 16 from a wrist camera 20 cm away |
| the nearest free mats | shortest way | right in fewer than one scene of ten | the same |
| the row turned round | also in order | more dolls have to be picked up | one to four pick-ups |

## Executions that must score the same

Either doll first. The doll of the row that has to move is lifted, or slid along the table. Either arm. Dolls first or
one bowl at a time. Small into medium before or after the medium one goes into the big one. Dragging a bowl or the
nest nearer for the other arm. A nested bowl may stand off the middle or a little askew, see "seated" below. Handing something from one hand to the other in the air is one lift.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | a bowl is empty before another goes into it | both | neither, or no bowl went into another |
| C | largest lean of a doll or bowl that nobody holds | 29 degrees | 52 degrees, which also fails the episode |
| O | four things, a quarter each: medium bowl seated, small bowl seated, the dolls from the bowls stand on mats, the row is in order | all four | none |
| P | dolls that had to be moved (the two from the bowls, and the one of the row if one is in the way) that stand on the mat they have in a complete row. Counted for each of the two directions by itself; the better one counts | all | none |
| E | fewest lifts (two dolls, two bowls, and the doll of the row if one is in the way) divided by those made, at most 1. The longer way of a turned row is charged here and only here | the fewest | falls in proportion |

An object counts as lifted when it is held more than 1.5 cm above the height at which it stood, so dragging, sliding
over a mat and riding along in a bowl are free; dipping and rising again within one grasp is one lift. A doll stands on
a mat if its middle is over the mat (8 cm wide) and it leans by less than 29 degrees. A bowl is seated if its middle is within 4 cm of that of the bowl
below and its height within 8 mm (medium) or 6 mm (small) of where it rests when it is centred; it need not be exactly
level or centred. The arms are back when both hands are within 15 cm of where they started, open or closed.
Nesting the bowls and sorting the row are independent parts of the job; both need the dolls out of the bowls.

Pass: the bowls are seated and empty, five dolls stand in order in either direction, nothing leaned by 52 degrees, both
arms are empty and at their start pose.

Points per measurement, mean over 40 scenes:

| Execution | Pass | S | C | O | P | E | Score | Original check |
| :-- | :-- | --: | --: | --: | --: | --: | --: | --: |
| dolls to their places, bowls nested, in any order | yes | 15 | 10 | 40 | 20 | 15 | 100 | 100 |
| slides the doll of the row, or drags a bowl nearer | yes | 15 | 10 | 40 | 20 | 15 | 100 | 100 |
| fetches a doll before its mat is free, has to set it down on the way | yes | 15 | 10 | 40 | 20 | 12.5 | 97.5 | 100 |
| both dolls on the table first, sorted in at the end | yes | 15 | 10 | 40 | 20 | 10.6 | 95 to 96 | 100 |
| fills the free mats first, then sorts the row again | yes | 15 | 10 | 40 | 20 | 10 | 93 to 96 | 100 |
| sorts the row the other way round | yes | 15 | 10 | 40 | 20 | 10.8 | 92.5 to 97.5 | 100 |
| knocks a doll over and stands it up again | no | 15 | 0 | 40 | 20 | 15 | 90 | 100 |
| knocks a doll over and leaves it lying across its mat | no | 15 | 0 | 30 | 20 | 11.2 | 76 | 100 |
| fills the two free mats, by height or the nearest one first | no | 15 | 5 | 30 | 0 to 10 | 7.5 | 57.5 to 67.5 | 100 |
| dolls left on the table | no | 15 | 5 | 20 | 0 | 7.5 | 47.5 | 100 |
| stacks the bowls with the dolls inside | no | 0 | 0 | 0 | 0 | 0 | 0 | 100 |
| does nothing | no | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

The rows of wrong habits show only the scenes in which the habit is wrong. Filling the two free mats is right in 20% of
the scenes, so that habit passes one time in five and scores 66 to 74 on average over all scenes. A right execution that
knocks a doll over and stands it up again fails with 90, more than some slow passes would score.

These are scripted traces without physics. On paper the bowls stay stacked on top of the dolls, and the original check
would accept that. In the simulator they toppled on seeds 0, 1 and 2, so there the original check gives 0 as well.

Until 24 December the row counted as in order as soon as every doll had its middle over a mat. A film showed a doll lying
across its mat, and that run got full marks for the outcome (it failed only because something had fallen). Now a doll has
to stand, as the instruction says. All 45 rollouts recorded until then were scored again: the two with a fallen doll go
from 90 to 76, the other 43 keep their score. No reviewer has seen this change; it was made after the clean round.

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

Round 2 (`reviews/round2_*.md`), on candidate 2 with new reviewers: both blind plans were the reference execution and
score 100.

| Finding | From | Severity | Answer |
| :-- | :-- | :-- | :-- |
| A correct row the other way round scores no better than an unordered one, and P charges what E already charges. | A, B | major | The order of the row is a quarter of O, and the other direction keeps half of P: 81 to 84 against 57.5 to 64. |
| "Parts in this order" contradicts "row before nest". | B (A: minor) | major | Nest and row are independent. |
| A run that passes scores below a run that knocked a doll over. | B | major | The verdict separates them. Capping failed runs would change the framework, so it is a question to the user in `docs/PROGRESS.md`. |
| S when nothing is nested. | A | minor | 0, said above. |
| The middle doll belongs on mat 3 in both directions, so P would be 6.7 for the turned row. | A, B | minor | The turned row now counts half as a whole. |
| Are the mats fixed? | A | minor | Yes; the instruction says so. |
| Reach is shown per mat, not per carry. | A, B | minor | Three new claims, worst 61.9 cm; a hand tilted by 30 degrees reaches 62. |
| "Pick-up" is not defined. | B | minor | "Lift things as few times as you can"; the 3.5 cm are stated above and never charge more than the wording does. |
| Heights are not shown to be readable in the pictures. | B | minor | 8 mm are only 1.4 to 2.7 pixels in the head camera (640 x 480). From a wrist camera 20 cm away they are about 16, and looking from there costs nothing. That a robot has to do so is part of the task. |

Round 3 (`reviews/round3_*.md`), on candidate 3 with new reviewers: both blind plans were the reference execution and
score 100.

| Finding | From | Severity | Answer |
| :-- | :-- | :-- | :-- |
| With the heights printed in the object list, the scored choice needs no working out. | B (A: minor) | major | The robot does not get the list. The brief for reviewers says so now, and so does this document. |
| The turned row is charged under P and under E, and its trace wastes lifts. | A, B | minor | P is full for a row in either direction. The trace makes the fewest lifts possible: 6 to 8 instead of 4 or 5. |
| A run that knocked a doll over (90) outranks a turned row that passes (81 to 84). | A, B | minor | The turned row scores 92.5 or more now. |
| Dolls carried less than 3.5 cm high are moved for free. | A, B | minor | A lift counts from 1.5 cm above the height at which the object stood. New case: sorting again with low carries costs 4 to 7 points. |
| Whoever slides the doll of the row has a lift to waste. | A, B | minor | The fewest lifts are one less then. |
| "Seated" and "back where they started" have no tolerance. | A, B | minor | Stated above. |
| Fingers between the rims while nesting; carrying a bowl 14 cm high at 61 cm of reach. | A, B | minor | Needs the simulator; see `rollouts_until_2026-12-27.md`. |
| Three dolls start in order. | B | minor | Deliberate, and said so above. |
| Staging separates nothing that outcome does not. | A | minor | True for these executions. The five measurements and their shares are fixed, so it stays. It does tell a bowl that was set on a doll and taken off again. |

Round 4 (`reviews/round4_*.md`), on candidate 4 with new reviewers: **no blocker, no major finding from either.** Both
blind plans were the reference execution and score 100.

| Finding | From | Severity | Answer |
| :-- | :-- | :-- | :-- |
| Five lifts score 15 or 12, depending on whether the doll of the row was slid. | B | minor | The fewest lifts are a fixed number per scene now. |
| By its text, P can be full for a wrong row. | B | minor | It was counted for each direction by itself; the text says so. |
| "Returned" can be met above the nest. | B | minor | Open, below. |
| A failure can outscore a slow pass. | A | minor | The table no longer claims otherwise. The verdict separates them; the shares are fixed. |
| Staging hardly separates anything. | A | minor | True here: a bowl with a doll in it cannot be nested. The five measurements and their shares are fixed. |
| Whether the heights can be read from the pictures is not shown. | A, B | minor | Open, below. A hand camera can come closer, and a doll can be held next to another. |
| Reach by distance only, no physics; the finger has to come out between the rims. | A, B | minor | The reference ran in the simulator with both arms: the fingers come out, the bowls seat. Reach is checked with the arm's kinematics and collision shapes. |
| The table does not say which scenes it averages. | B | minor | It does now. |

## Open points

- The arms count as back within 15 cm of their start, which the right hand can meet above the nest. It is lenient; the
  original check of `stack_bowls` still asks for the start pose.

- Whether a policy can read a height difference of 12% from the pictures.
