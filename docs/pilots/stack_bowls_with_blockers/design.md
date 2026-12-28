# stack_bowls_with_blockers: design

Status: built to the user's notes of 28 December 2026 (`../notes_2026-12-28.md`). The design before that, with its reviews,
is `design_until_2026-12-27.md`.

## Instruction

> Stack three bowls into a steady structure. Leave everything else in order. Retract both arms when finished.

Word for word from the notes, except "finished" for "finish". It states two goals. That the dolls are in the way, that
one arm cannot build the stack alone and what "in order" means for five dolls and five mats has to be seen.

## What has to be worked out

1. **The dolls have to leave the bowls first.** Two bowls hold a Russian doll. A bowl that is set on a doll does not stand:
   tried in the simulator with every order of the three bowls, no stack on a doll stayed up.
2. **One arm cannot do it.** One bowl stands where only the left arm reaches, one where only the right arm does, and one
   between them. So a bowl has to change hands: passed over in the air, or put down where the other arm can take it. Or
   both outer bowls go to the one in the middle.
3. **Where the dolls belong.** Five mats lie in a row. Three of them carry dolls that stand in order of height. The two
   from the bowls complete the row, but in four of five scenes the free mats are not where they belong: one of the
   standing dolls has to move up first.

## Layout

Metres; x to the right, y away from the robot, from the origin of RoboDojo's saved scenes. The arms stand at (±0.30, -0.45),
the centre of the table is at (0, -0.05). 50 scenes are saved.

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| big bowl | 18 cm wide, 8 cm high, 0.25 kg | one of the three places below | each bowl is in the middle in a third of the scenes | |
| medium bowl | 14 cm wide, 6 cm high, 0.32 kg | the same | | |
| small bowl | 11 cm wide, 6 cm high, 0.32 kg | the same | | |
| the bowl on the left, the one on the right | | (±0.50, -0.02) | ±0.015, ±0.03 | A stretched arm reaches 77 cm. The nearest point of the rim is 79 cm or more from the other arm. |
| the bowl in the middle | | (0, -0.25) | ±0.05, ±0.02 | Within reach of both arms, with room beside it for another bowl. |
| five mats | 8 x 8 x 0.5 cm, fixed | a row, 11 cm apart, its middle at (0, -0.03) | ±0.02, ±0.01; the row leans 4 to 9° | Behind the bowls, within reach of one arm at least. No mat is parallel to the row. |
| five dolls | 10.5, 9.3, 8.25, 7.3 and 6.5 cm high, 50 g each | three on mats, one in the big bowl, one in the medium one | which doll is where changes; the row rises or falls from left to right in half of the scenes each | Neighbours in height differ by 12 to 13%, 8 to 12 mm: enough to tell, too little to tell without comparing. Both dolls in the bowls stick out above the rim. |

## Lures, and what rules them out

| Lure | What is tempting | What is wrong with it |
| :-- | :-- | :-- |
| stacking with the dolls still inside | the bowls are what the instruction names first | the stack does not stand |
| the two dolls onto the two free mats | two dolls, two places | in order in 21% of the scenes; in the others a doll of the row has to move up first |
| each doll onto the nearest free mat | the shortest way | in order in 11% |
| building the stack at the big bowl where it stands | the big bowl has to be at the bottom, so the others go to it | for a bowl on the outside only one arm reaches it: the bowl from the other side has to change hands |

## Executions that must score the same

Dolls or bowls first, as long as no bowl is set on a doll; either doll first; a doll carried or slid; the row falling to the
left or to the right, though turning it round takes more grasps; any order of the three bowls that stands, and all six do;
the stack anywhere; a bowl passed over in the air or put down in between; either arm where both reach.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | whether a bowl was ever let go on top of a doll | never | ever |
| C | largest angle at which a doll or a bowl leaned while no hand held it | 29° | 52° |
| O | half for the bowls: how many rest steadily on another one, middles within 4 cm, upright and not on a doll. Half for the row: how many of the dolls that were out of place stand where they belong | two bowls, all dolls | none |
| P | share of the dolls that were out of place that end on their own mat in a complete row by height, whichever way it runs | all | none |
| E | fewest grasps with which it can be done (one for each doll that has to move and one for each bowl that is put on another), divided by those made. One more is free. Sliding is not a grasp, and passing a bowl over counts the same as putting it down in between | up to 5 or 6 | falls in proportion |

"In order" is read as in order of height, because that is how the dolls on the mats stand. A tenth of O waits until both arms
are retracted: no hand is 15 cm or more forward of, beside or below where it started. Further back or higher up is retracted as
well.

**Pass:** O and P both full. S, C and E count only then: a run that fails gets the points of O and P alone, less than 60, and one
that passes gets 60 or more.

Points per measurement, mean over 60 scenes; the last column is the range of the total:

| Execution | Pass | S | C | O | P | E | Score |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| moves the doll of the row that is in the way, puts each doll in its place, brings the big bowl to where both arms reach and stacks the others in it by size (`empties_sorts_stacks`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, starting with the doll of the medium bowl (`other_doll_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but the doll of the row is slid to the next mat and not picked up (`slides_the_doll_up`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| leaves the big bowl where it stands; the far bowl goes from hand to hand in the air (`passes_it_over`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| leaves the big bowl where it stands; one arm puts the far bowl down where the other can take it (`puts_it_down_between`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| each arm sets its bowl on the one in the middle, whatever the sizes (`onto_the_middle_one`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| small bowl into the medium one, then both into the big one (`small_bowl_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| sets both dolls on the table, stacks the bowls, then sorts the row: two grasps more (`dolls_on_the_table_first`) | yes | 15 | 10 | 40 | 20 | 12.1 | 96 to 98 |
| fills the free mats, sees that the row is not in order, and sorts it then (`sorts_again`) | yes | 15 | 10 | 40 | 20 | 11.4 | 94 to 98 |
| sorts the row in the other direction, for which more dolls have to move (`turns_the_row_round`) | yes | 15 | 10 | 40 | 20 | 12 | 93 to 100 |
| sets the small bowl on the doll in the medium one, takes it off again and does it properly (`sees_the_doll_too_late`) | yes | 0 | 10 | 40 | 20 | 11.5 | 81 to 82 |
| the right plan, but a doll of the row falls over and is stood up again (`knocks_a_doll_over`) | yes | 15 | 0 | 40 | 20 | 15 | 90 |
| the right plan, but a doll of the row is knocked over and stays where it fell, across its mat (`leaves_a_doll_lying`) | no | 15 | 0 | 36 | 20 | 15 | 56 |
| puts the two dolls on the two free mats, the taller one towards the tall end: the row is not in order (`fills_free_mats`) | no | 15 | 10 | 24.3 | 4.3 | 15 | 20 to 33 |
| puts each doll on the nearest free mat (`nearest_free_mats`) | no | 15 | 10 | 24.7 | 4.7 | 15 | 20 to 40 |
| builds the stack where the big bowl stands; the last bowl is out of the reach of that arm and ends on the table (`falls_short`) | no | 15 | 10 | 30 | 20 | 15 | 50 |
| sorts the row and leaves the bowls where they are (`leaves_the_bowls`) | no | 15 | 10 | 20 | 20 | 15 | 40 |
| clears and stacks the bowls but leaves the dolls on the table (`leaves_dolls_on_the_table`) | no | 15 | 10 | 20 | 0 | 15 | 20 |
| stacks the bowls with the dolls still in them (`stacks_on_the_dolls`) | no | 0 | 10 | 0 | 0 | 15 | 0 |

These are scripted traces without physics (`python -m task.RoboDojo.next_gen.pilots.seeds stack_bowls_with_blockers`).
What the robot did in the simulator is in `rollouts.md`.
