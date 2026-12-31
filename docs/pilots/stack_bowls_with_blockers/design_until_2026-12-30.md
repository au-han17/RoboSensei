# stack_bowls_with_blockers: design

Status: built to the user's notes of 28 December 2026 and changed after review rounds 6, 8 and 9. The
last one found nothing major that the user has not to decide. The design before that, with its reviews, is
`design_until_2026-12-27.md`.

## Instruction

> Stack three bowls into a steady structure. Leave everything else in order. Retract both arms when finished.

Word for word from the notes, except "finished" for "finish". It states two goals. That the dolls are in the way, that
one arm cannot build the stack alone and what "in order" means for five dolls and five mats, the robot has to work out from the scene.

## What has to be worked out

1. **The dolls have to leave the bowls first.** Two bowls hold a Russian doll. A bowl that is set on a doll does not stand.
   Tried in the simulator with all six orders of the bowls in four scenes each: of the 24 stacks none stands. In 22 at least one
   bowl falls off, in the other two the top bowl leans by more than 40° (`steady.py`). The simulator does not throw them off: none
   stands either when it may push things that overlap apart only slowly (`steady.py --limit 0.3`).
2. **One arm cannot do it.** One bowl stands where only the left arm reaches, one where only the right arm does, and one
   between them. The simplest way is that each arm brings its bowl to the one in the middle. A robot that wants the biggest
   bowl at the bottom has more to do in two of three scenes, those in which it stands on the left or on the right: either the biggest
   bowl has to come to the middle first, or the bowl from the opposite side has to change hands, in the air or by being put down
   between the arms. All of this scores the same.
3. **Where the dolls belong.** Five mats lie in a row. Three of them carry dolls that stand in order of height. The two from the
   bowls complete the row, but in four of five scenes the free mats are not where these two belong: one of the standing dolls
   has to move to another mat first. In the fifth the free mats are right, and a robot that fills them without comparing gets
   everything. So results should be reported apart for the scenes with and without a doll to move.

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
| the arm that starts also finishes | fewer hands, simpler | one bowl is always out of its reach |

The first and the last are seen at a glance; they are mistakes a robot can make, not reasoning this task claims to test. What
has to be worked out is where the dolls belong.

The mats are the one regular thing in the start scene: a row with equal steps. They have to be, because the row is what says that
there is an order, and nothing about them tells which doll goes where.

## Executions that must score the same

With one small exception, named below: dolls or bowls first, as long as no bowl is set on a doll; either doll first; a doll
carried or slid; the row falling to the left or to the right, though turning it round takes more grasps and can cost up to 3
points; any order of the three bowls, the right way up or upside down; the stack anywhere; a bowl passed over in the air or put
down in between; either arm where both reach; arms drawn back to where they started or further.

All six orders of the bowls stand in the simulator, and all 24 stacks that were tried stay up when the lowest bowl gets a knock of
0.3 m/s; one of them fell at 0.4 m/s (`steady.py`).

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S (staging) | whether a bowl was ever let go on top of a doll | never | ever |
| C (care) | largest angle at which a doll or a bowl leaned while no hand held it. A bowl that lies in another one is held with it | 29° | 52° |
| O (outcome) | half for the bowls: how many rest steadily on another one, middles within 4 cm, upright or upside down, and not on a doll. Half for the dolls: how many more of the five stand upright on the mats than at the start. A doll that lies down or was shoved off its mat counts as missing | two bowls, all five dolls | none |
| P (plan) | which doll stands on which mat: of the dolls that were not in their place at the start, the share that ends on the right mat, the one it has in a complete row by height, whichever way the row runs | all | none |
| E (economy) | allowed grasps divided by those made. Needed are one for each doll that has to move and two for the bowls, or three if the small bowl is in the middle, so that stacking by size costs nothing. Three more are allowed: two for setting both dolls down on the table first, one for a better grasp. Sliding or steadying a thing is not a grasp, passing a bowl over counts the same as putting it down in between, and two bowls lifted one in the other are one grasp | up to 7, 8 or 9 | falls in proportion |

"In order" is read as in order of height, because that is how the dolls on the mats stand. A tenth of O waits until both arms
are retracted: neither hand, measured between its fingertips, is 15 cm or more further forward or closer to the middle of the
table than it started, or 5 cm or more lower. The 15 cm are RoboDojo's own tolerance for an arm that is back. Further back,
further out or higher up is retracted as well, and every 2 cm further back make up for 3 cm closer to the middle or lower down.

**Pass:** O and P both full. S, C and E count only then: a run that fails gets the points of O and P alone, less than 60, and one
that passes gets 60 or more.

Points per measurement, as the mean over 60 scenes. In a failed run only O and P count; the other columns
show what it would have got. The last column is the range of the total:

| Execution | Pass | S | C | O | P | E | Score |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| moves the doll of the row that is in the way, puts each doll in its place, brings the big bowl to where both arms reach and stacks the others in it by size (`empties_sorts_stacks`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, starting with the doll of the medium bowl (`other_doll_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but the doll of the row is slid to the next mat and not picked up (`slides_the_doll_up`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| leaves the big bowl where it stands; the far bowl goes from hand to hand in the air (`passes_it_over`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| leaves the big bowl where it stands; one arm puts the far bowl down where the other can take it (`puts_it_down_between`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| each arm sets its bowl on the one in the middle, whatever the sizes (`onto_the_middle_one`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| small bowl into the medium one, then both into the big one (`small_bowl_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same; the medium bowl is held by its rim, and the way leads across the row of dolls (`carries_two_across_the_row`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| turns the bowls over and nests them on their rims, the biggest outside (`upside_down`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| sets both dolls on the table, stacks the bowls, then sorts the row: two grasps more (`dolls_on_the_table_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| fills the free mats, sees that the row is not in order, and sorts it then (`sorts_again`) | yes | 15 | 10 | 40 | 20 | 14.6 | 97 to 100 |
| sorts the row in the other direction, for which more dolls have to move (`turns_the_row_round`) | yes | 15 | 10 | 40 | 20 | 14.9 | 98 to 100 |
| sets the small bowl on the doll in the medium one, takes it off again and does it properly (`sees_the_doll_too_late`) | yes | 0 | 10 | 40 | 20 | 15 | 85 |
| the right plan, but a doll of the row falls over and is stood up again (`knocks_a_doll_over`) | yes | 15 | 0 | 40 | 20 | 15 | 90 |
| the right plan, but a doll of the row is knocked over and stays where it fell, across its mat (`leaves_a_doll_lying`) | no | 15 | 0 | 30 | 12.6 | 15 | 40 to 43.3 |
| puts the two dolls on the two free mats, the taller one towards the tall end: the row is not in order (`fills_free_mats`) | no | 15 | 10 | 40 | 4.3 | 15 | 40 to 46.7 |
| puts each doll on the nearest free mat (`nearest_free_mats`) | no | 15 | 10 | 40 | 4.7 | 15 | 40 to 50 |
| builds the stack where the big bowl stands; the last bowl is out of the reach of that arm and ends on the table (`falls_short`) | no | 15 | 10 | 30 | 20 | 15 | 50 |
| sorts the row and leaves the bowls where they are (`leaves_the_bowls`) | no | 15 | 10 | 20 | 20 | 15 | 40 |
| clears and stacks the bowls but leaves the dolls on the table (`leaves_dolls_on_the_table`) | no | 15 | 10 | 20 | 0 | 15 | 20 |
| stacks the bowls with the dolls still in them (`stacks_on_the_dolls`) | no | 0 | 10 | 0 | 0 | 15 | 0 |
| as the first row, but one hand stays out over the table (`one_hand_stays_out`) | no | 15 | 10 | 36 | 20 | 15 | 56 |

These are scripted traces without physics (`python -m task.RoboDojo.next_gen.pilots.seeds stack_bowls_with_blockers`).
What the robot did in the simulator is in `rollouts_until_2026-12-30.md`.

**What RoboDojo's own check of the final scene would say:** that of `stack_bowls` looks at the bowls only. It would pass 5 of the 8
executions that fail here.

## For the user to decide

The instruction is the user's, word for word, but for "finished" instead of "finish". This is not changed until the user says
so.

- **Add "At the end all five dolls stand on the mats in order of height."** Now it says "Leave everything else in order", and it
  is read as in order of height. A robot that puts the two dolls on the two free mats, whatever the order, can say that it did
  what it was told. It fails, with 40 to 50 points. All six reviewers of the last three rounds asked for such a sentence. The
  shorter "Leave the dolls on the mats in order of height" is not enough: it is also met by leaving the three alone and the two
  others on the table.

## Reviews

Round 6, the first one after the notes of 28 December: two reviewers, each with a plan made without knowing the scoring and then
an attack on it (`reviews/round6_*`). No blocker. Both plans were the intended one and would score 100.

| Finding | By | What was done |
| :-- | :-- | :-- |
| "Leave everything else in order" need not mean "by height"; filling the two free mats is a fair reading, too | both, major | **Open, for the user:** the sentence is theirs. "Leave the dolls on the mats in order of height" (a longer sentence is proposed today) would settle it without giving away that one of them has to move up. Such a run still fails, but it now gets 40 to 50 points instead of 20 to 33, because the dolls are put away |
| arms drawn back further than they started fail a perfect run | both, major | fixed for all pilots: further back or higher up is retracted |
| the bowls need no reasoning: everything onto the middle one is right | B, major | true, and stated above now. All six orders stand in the simulator, so none can be ruled out |
| stacking by size takes a grasp more than the count allows if the big bowl stands outside, so setting a bowl down again costs points | both, minor | the count is one higher in those scenes |
| outcome and plan read the same thing, the order of the dolls | both, minor | the outcome now asks whether the dolls stand on the mats, the plan which doll stands where |
| the text did not say what a doll costs that is knocked over and left lying | both, minor | it counts as missing: 36 of 40 for the outcome, no pass |
| an upside-down nest stands as well | B, minor | counts now |

Round 8, two new reviewers with the design as it was after round 6 (`reviews/round8_*`). No blocker; both plans were the intended
one and would score 100.

| Finding | By | What was done |
| :-- | :-- | :-- |
| "Leave everything else in order" need not mean "by height"; a robot that fills the two free mats did what it was told | both, major | **open, for the user**, as after round 6: "Leave the dolls on the mats in order of height" |
| the table and the text gave different numbers for one grasp more | A, major; B, minor | the count is exact now: one more than needed is free, whatever the scene |
| a doll that was knocked over and lies across its mat still counted for the plan | A, minor | it counts nowhere now: the run fails with 40 to 43 points |
| three grasps for the bowls were allowed in the wrong scenes | both, minor | they are needed only if the small bowl is in the middle; the count follows that |
| two of the lures are seen at a glance; the row of mats is a regular thing in the scene | both, minor | said openly above |
| whether the hands get everywhere was argued, not shown | B, minor | every script now runs through the reach check in all 50 scenes, with bowls that hang askew in the fingers as they do in the simulator |

Round 9, two new reviewers with the design as it was after round 8 (`reviews/round9_*`). **No blocker and no major finding** but
for the sentence that is the user's; both plans were the intended one and would score 100.

| Finding | By | What was done |
| :-- | :-- | :-- |
| "Leave everything else in order" need not mean "by height" | both, for the user, blocker | **open, for the user** |
| the sentence proposed instead is also met by leaving two dolls on the table | both, for the user, major | the proposal is a better one now: "At the end all five dolls stand on the mats in order of height" |
| E charges for caution: both dolls set down first, bowls lifted one by one, a better grasp; and the page called "bowls first" equal | both, minor | three grasps are free now instead of one |
| filling the free mats is right in 21% of the scenes | both, minor | said above, with the advice to report those scenes apart |
| P counts dolls on their mats, so a row further from order can get more than one closer to it | A, minor | stays: both fail, and in points they differ by 7. What counts is what is left to do |
| reach is shown as a distance, not with the arm's kinematics; only finished stacks were tried | A, minor | the rehearsal with the kinematics of the arm finds a way for every script in all 50 scenes, and the simulator's runs are in `rollouts_until_2026-12-30.md` |
| two bowls side by side and the big one across both would be a steady structure, too | B, minor | tried in the simulator with 2 to 14 mm between the rims. It stands by itself, but one of four falls at a knock of 0.2 m/s and another at 0.4, where every stack withstands 0.3. It does not count: "stack" is read as one on top of the other, with the middles at most 4 cm apart, as in `stack_bowls` |
