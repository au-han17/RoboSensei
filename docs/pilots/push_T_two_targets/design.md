# push_T_two_targets: design

Status: built to the user's notes of 28 December 2026 (`../notes_2026-12-28.md`). The design before that, with its reviews,
is `design_until_2026-12-27.md`.

## Instruction

> Push a T block onto each of the two red T shapes on the table and minimise unmatched area. Retract both arms when
> finished.

Word for word from the notes, except "finished" for "finish". Unmatched area is red that stays visible plus block that lies
outside of the red, over both shapes.

## What has to be worked out

1. **Which two of the three blocks, and which where.** No block matches either shape. Every choice leaves something, and
   the robot can only choose the one that leaves the least in total. The red shapes are T's of other proportions than the
   blocks: the longest is 20 cm long and 8 wide, the widest 10 long and 16 wide. So neither the order of sizes nor the best fit for
   one shape alone settles it. In six of ten scenes the two shapes are about equally large, the smaller one at least 86% of the
   bigger one, and the big block belongs on the *smaller* one in half of those. In another three of ten the big block fits
   the smaller shape better than any block fits any shape, but then nothing is left that fits the bigger one.
   There is a way to see it without adding up all six pairs, and that is what the task is after: lay the big block on either
   shape in thought. It belongs where less of it sticks out, or nowhere if both shapes are far smaller than it. The other blocks
   follow from what is left. This reasoning is right in every scene. It compares length *and* width: the area alone is not enough,
   nor is the length or the width alone.
2. **Whether the block that lies across the smaller shape stays there.** In four of ten scenes it belongs there and only
   has to be moved into place. In the others it is in the way: it goes to the bigger shape or, where it is not needed, just aside.
   It covers 10 to 34% of the shape, and the head camera does not see 10 to 40% of it (median 20%). What tells the length and
   the width stays in view: at least 8 mm of the far side of the bar, of one end of the bar and of the end of the stem. The
   reference clears the shape first, looks at it whole and then compares.

How to lay a block that does not fit does not have to be worked out anew in every scene. The outer edges of the two bars flush
and the stems in line is the best place for any block on any of these shapes, because all of them only get narrower from the bar to
the end of the stem. What is left is to be exact: with both blocks 1 mm and 1° off, 1.5 cm² more stay unmatched, with 2 mm and 2°
4.4 cm², with 3 mm and 3° 7.7 cm² (medians).

## Layout

Metres; x to the right, y away from the robot, from the origin of RoboDojo's saved scenes. The arms stand at (±0.30, -0.45),
the centre of the table is at (0, -0.05). Half of the scenes are mirrored left to right. 50 scenes are saved. Sizes along the
stem x across it.

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| bigger red shape | 61 to 104 cm², in 7% of the scenes 31 to 38; length and width vary independently | the middle (0.01, -0.085) in half of the scenes, else the side (0.25, -0.225) | ±0.03, ±0.02, any heading; at the side ±0.025 in y | Within reach of both arms, or in front of one. At least 24 cm from the other one, and larger than it by 4% at least. |
| smaller red shape | 51 to 77 cm², in 14% of the scenes 13 to 22; varied in the same way | the side or, 2.5 cm nearer than the bigger one, the middle (0.01, -0.110) | the same | A block lies across its far side and has to stay in reach. |
| big T | 12.8 x 9.6 x 1.5 cm, 61 cm², 0.90 kg | across the smaller shape, or one of the two places below | | |
| medium T | 10.4 x 7.8 x 1.5 cm, 41 cm², 0.59 kg | across the smaller shape, or one of the two places below | | |
| small T | 8.0 x 6.0 x 1.5 cm, 24 cm², 0.35 kg | one of the two places below | | |
| the block across the smaller shape | the big or the medium one | 4.5 to 11 cm behind the shape | covers 10 to 34% of it | If another block belongs there, this one has to move at least 2 cm before the other fits. If it belongs there itself, it still has at least 4 cm to go. Its middle is 5.5 cm or more from the middle of the shape, so it does not count as having arrived there. The head camera sees 8 mm or more of every edge that tells the size. |
| the near one | the others | (0.07, -0.235) | ±0.05, ±0.035 | Close to both shapes. |
| the far one | the others | (-0.255, -0.205) | ±0.03, ±0.045 | On the other side of the table, far from both shapes. |

Every block starts 35 to 145° from the heading it needs. Nothing is parallel to anything else or to the table, by 8° at least.
Things that do not overlap by design are at least 2 cm apart. There is a way past the other blocks that is at most 15% longer
than the straight one, and upright hands reach all of it, checked with the arm's kinematics whenever a scene is drawn.

## The choice

What the pairs leave at least, over 480 scenes; in the 50 saved ones the shares are the same to within 2%. "Next" is the
second-best pair, and it leaves at least 15 cm² more in every scene:

| Share | Areas of the red shapes (cm²) | Best pair: bigger shape, smaller shape | It leaves | The next pair leaves more by (median) | Stays out | Across the smaller shape |
| --: | :-- | :-- | --: | --: | :-- | :-- |
| 30% | 64 to 80, 60 to 76: about equal | **medium, big** | 30 to 54 cm² | 16 cm² | small | the big one (14% of all scenes), which belongs there, or the medium one (16%) |
| 28% | 62 to 84, 56 to 77: about equal | big, medium | 22 to 57 | 16 | small | the medium one (14%), which belongs there, or the big one (14%) |
| 28% | 71 to 104, 51 to 69 | big, medium, though the big one fits the smaller shape best of all | 22 to 63 | 16 | small | the medium one (14%), which belongs there, or the big one (14%) |
| 7% | 61 to 76, 16 to 22 | big, small | 8 to 24 | 17 | medium | medium |
| 7% | 31 to 38, 13 to 22 | medium, small | 7 to 19 | 18 | big | medium |

How large is a lead of 15 cm²? Both red shapes together measure 139 cm² (median), so it is 11% of them, and 9% at least. And it is
more than three times what blocks laid 2 mm and 2° off cost (4.4 cm²). It cannot be much larger with these blocks: exchanging
the medium and the small one changes the total by 16.6 cm² at most, the difference of their areas.

The same two blocks are best if what is short is set off against what is over instead of adding both up; which of them goes where
would make no difference then. If only the red counts that stays visible, the same pair is the single best in 86% of the scenes, by
7.5 cm² or more; in the others, those with a small red shape, some other pair leaves as little. That a block matches best when it
points the same way as the shape was checked by laying it down in every direction and place. All of this is checked in every scene
(`claims.py`).

## Lures, and what rules them out

Each rule of thumb in this table is right in some scenes, none in more than 72 of 100. Most of them fail in every scene of at
least one kind, so a robot that follows one shows itself when results are listed by kind of scene. The three that go by the
length, the width or the proportions alone are wrong in four to six of ten scenes of at least two kinds. The columns are the
best pair, the block for the bigger shape first; "equal" are the scenes in which both shapes are about equally large, "fits the
smaller" those in which the big block fits the smaller shape best of all; 480 scenes:

| Lure | What is tempting | medium, big; equal | big, medium; equal | big, medium; fits the smaller | big, small | medium, small | All | The 50 saved ones |
| :-- | :-- | --: | --: | --: | --: | --: | --: | --: |
| the two nearest blocks | the least pushing | 29% | 39% | 27% | 0% | 0% | 27% | 28% |
| leave the block that lies on the smaller shape already | saves a push | 47% | 51% | 50% | 0% | 0% | 42% | 42% |
| the two biggest, in order | big shapes, big blocks | 0% | 100% | 100% | 0% | 0% | 56% | 58% |
| the biggest on the bigger shape, then the best of the others | obvious | 0% | 100% | 100% | 100% | 0% | 63% | 64% |
| each shape gets the block nearest to it in size | like to like | 0% | 100% | 100% | 100% | 100% | 70% | 70% |
| the same, but the big block on the smaller shape if both are about equally large | what a robot could learn from the scenes | 100% | 0% | 100% | 100% | 100% | 72% | 72% |
| leave out the block that is least like either shape, the others in order of size | like to like the other way round | 0% | 100% | 100% | 100% | 100% | 70% | 70% |
| of the two blocks nearest in size the bigger one on the longer shape | one length, seen at a glance | 60% | 57% | 60% | 100% | 100% | 65% | 68% |
| the bigger one on the wider shape | the same | 40% | 43% | 100% | 100% | 100% | 66% | 64% |
| the bigger one on the shape that looks more like a block | the proportions, without the size | 100% | 100% | 0% | 61% | 59% | 66% | 64% |
| first the block that fits one shape best, then what is left | each looks right by itself | 100% | 100% | 0% | 100% | 97% | 72% | 70% |
| first the smaller shape, with what fits it best | each looks right by itself | 100% | 25% | 0% | 100% | 100% | 51% | 50% |

One rule that is not in the table does better: compare the *shorter* side of both shapes, be it the length or the width, and put the
bigger block where that side is longer. It is right in 86% (82% of the saved scenes), but it is already half of the reasoning that the
task is after. Whoever knows the sizes of both shapes, but not their
proportions, and the answers of 480 other scenes, is right in 80%. A wrong pair leaves 15 to 75 cm² more than the best one
(median 17).

## Executions that must score the same

Either shape first; either arm; pushing with closed fingers or holding a block by its stem and sliding it; turning it before,
while or after pushing; lifting a block that was pushed onto its shape by a centimetre to set it right or to turn it there;
brushing another block by up to 5 mm; pushing the block across the smaller shape only half way first; letting the block that
belongs there shove it off; any place for the block that is not needed, and lifting that one instead of pushing it; bringing that
one onto red which the other two leave showing; lifting a
block that is needed and setting it down beside its shape, if it is pushed on from there; laying both blocks 3 mm and 3° beside
the best place; arms drawn back to where they started or further.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S (staging) | how far the block that lay across the smaller shape has moved from there, towards its own shape or aside. Pushed, lifted or shoved, it counts the same | 2 cm: before that nothing else fits there | not moved |
| C (care) | how far a block that already lay on a red shape was shoved by another one | 5 mm | 5 cm |
| O (outcome) | the total unmatched area, compared with the least that is possible in this scene. As long as one shape has no block, at most half of the marks, however small that shape is | what the right blocks leave if both lie 3 mm and 3° off in the worst direction: 3 to 14 cm² more than the least, depending on the sizes (median 12). 4 mm and 4° pass in 44 of 100 cases; the next best pair leaves 15 more at least | both shapes stay empty |
| P (plan) | which block lies on which shape in the end, however it came there | the pair that leaves the least, or whatever else leaves no more than that pair may | any other |
| E (economy) | the shortest distance that does the job (the right blocks straight to their shapes, the arcs for turning them and, if the block across the smaller shape is not needed, its way off it), divided by the distance over which blocks were moved, the spare one included, unless it ends on red that the other two leave showing | up to 1.25 times the shortest distance | falls in proportion |

A block lies on a shape if more than half of the smaller of the two is covered by the other. For the unmatched area every block
counts that covers more red than it sticks out; one that lies elsewhere adds nothing. S follows from O in a run that passes; it
is there to tell a robot in training that clearing the shape was a step in the right direction.

**The third block.** The instruction asks for a block on each shape and for the least unmatched area. It does not say what to do
with the third one, so the area decides: a run passes if it leaves no more than the best pair may, whichever blocks lie there. No
other *pair* can do that in any scene. With all three blocks there are two more ways to pass, found by trying every place in which
their edges meet, in 480 scenes:

- **The best pair and the third block.** In a quarter of the scenes (12 of the 50 saved ones) the third block can lie on red that
  the best pair leaves showing, and cover up to 10 cm² more than what sticks out of it. A robot that does so gets the same 100
  points: the way of that block is not counted, and it may be carried there.
- **All three without the best pair.** In 123 of the 480 scenes (13 of the 50 saved ones) two blocks side by side on one shape and
  the third on the other leave no more than the best pair may. The robot's hands can do it in 8 of the 13. It takes three exact pushes
  instead of two: in half of these scenes there are 3 cm² to spare at most. In four of the 480 this leaves less than the best pair
  alone, by 0.7 cm² at most.

A tenth of O waits until both arms are retracted: neither hand, measured between its fingertips, is 15 cm or more further
forward or closer to the middle of the table than it started, or 5 cm or more lower. The 15 cm are RoboDojo's own tolerance for
an arm that is back. Further back, further out or higher up is retracted as well, and every 2 cm further back make up for 3 cm
closer to the middle or lower down. A hand that stays just above the block it pushed last is not retracted, on whichever of the
two shapes that is.

The instruction says "push". So a block that a hand *carried* onto a red shape, more than 5 mm above the table, does not count
there: one such block takes half of O, two take all of it. What counts is how it came onto the shape. For this check alone, it
has arrived once it covers half of the shape, or once its middle (the balance point) is within 5 cm of the shape's, whichever
way it points. A block that is set down beside the shape and pushed on counts, even if it had been carried onto the shape
before, and so does one that was pushed on and is lifted a little there to turn it or to set it right. Pushed blocks rise by 0.2
mm at most in the simulator.

Why the limit of O stays below what the next pair leaves, though P judges the pair anyway: otherwise two results that leave the same
area could get different verdicts.

Why a wrong pair laid down well (40 points at most) can get less than the right one laid down badly (32 to 55), though it may
leave less unmatched: the choice is what the task is about, and it gets its own 20 points. Neither passes. Among runs with the
same blocks the one that leaves less always gets more.

**Pass:** O and P both full. S, C and E count only then: a run that fails gets the points of O and P alone, less than 60, and one
that passes gets 60 or more.

Points per measurement, mean over 60 scenes; the last column is the range of the total. A lure is listed with the scenes in
which it is wrong; where it happens to be right it does the same as the first row and gets 100 points:

| Execution | Pass | S | C | O | P | E | Score |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| compares the totals, clears the smaller shape and pushes the two blocks that leave the least unmatched onto them (`best_pair`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same pair, with the hand leaning 25 degrees; the trace is the same, the simulator shows whether a block rises (`leaning_hand`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same pair, turning every block where it stands before pushing it on (`turns_before_the_way`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same pair, turning every block only once it is on its red shape (`turns_on_the_red`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same pair, but the block across the smaller shape is pushed half way first and brought home last (`aside_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same pair, but the last block lands 8 mm off, the hand waits above it for a look and then nudges it (`looks_then_nudges`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same pair, with each block held by its stem and slid along, never off the table (`holds_the_stem`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same pair, but the last block lands 8 mm off, and the hand lifts it by 1 cm there and sets it right (`lifts_to_correct`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same pair, but every block is pushed home without turning it, then lifted by 1 cm, turned and set down (`turned_there_by_lifting`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same pair, but the first block brushes the other one on its way and moves it by 4 mm (`grazes`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| brings the biggest block onto the bigger shape, sees that it is the wrong one, takes it back and starts over (`corrects_itself`) | yes | 15 | 10 | 40 | 20 | 11.3 | 94 to 100 |
| the same pair, but the block that comes to the smaller shape shoves off the one that lies across it (`shoves_it_off`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same pair, and then the third block onto red that these two leave showing (`covers_the_rest`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| all three blocks without the best pair, two of them side by side, where that leaves no more than the pair may (`other_three_as_good`) | yes | 15 | 10 | 40 | 20 | 14.2 | 93 to 100 |
| the same, where that leaves more than the pair may (`other_three_too_much`) | no | 15 | 10 | 36.3 | 0 | 14.6 | 12.7 to 39.8 |
| the same pair, but the last block is lifted, set down 12 cm beside its shape and pushed on from there (`carried_beside_then_pushed`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same pair, but the last block is lifted and set down on its shape, which is not a push (`carried_onto_the_red`) | no | 15 | 10 | 20 | 20 | 15 | 40 |
| the same pair, but every block is carried over its shape, set down there as it pointed at the start and then turned (`carried_there_then_turned`) | no | 15 | 10 | 0 | 20 | 15 | 20 |
| the same pair, both blocks 3 mm and 3 degrees off, the most that always passes (`three_mm_off`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same pair, both blocks 2 mm and 2 degrees off, as a careful robot leaves them (`a_little_off`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the best pair, but the second block shoves the first one 3 cm out of its place, and it is brought back (`shoves_it_out_again`) | yes | 15 | 5.8 | 40 | 20 | 12.9 | 87 to 98 |
| the best pair, but both blocks stay where they first stop, 9 mm and 10 degrees off (`askew`) | no | 15 | 10 | 28.9 | 20 | 15 | 31.7 to 54.6 |
| straightens the block that already lies on the smaller shape and brings the best of the others to the bigger one (`leaves_the_one_that_lies_there`) | no | 15 | 10 | 36.9 | 0 | 15 | 26.7 to 39.6 |
| gives each shape the block nearest to it in size; if both want the same one, the bigger goes on the bigger (`like_to_like`) | no | 15 | 10 | 38.3 | 0 | 15 | 36.1 to 39.4 |
| the same, but if the two shapes are about equally big, the big block goes on the smaller one (`swapped_if_alike`) | no | 15 | 10 | 37.4 | 0 | 14.9 | 35 to 38.7 |
| leaves out the block that is least like either shape and lays the others in order of size (`without_the_least_alike`) | no | 15 | 10 | 38.3 | 0 | 15 | 36.1 to 39.4 |
| takes the two blocks nearest to the shapes in size and puts the bigger one on the longer shape (`bigger_on_the_longer`) | no | 15 | 10 | 38.3 | 0 | 14.6 | 37.3 to 39.4 |
| the same two blocks, the bigger one on the wider shape (`bigger_on_the_wider`) | no | 15 | 10 | 37.1 | 0 | 14.9 | 35 to 38.6 |
| the same two blocks, the bigger one on the shape that looks more like a block (`bigger_on_the_likest`) | no | 15 | 10 | 35.5 | 0 | 14.5 | 15.7 to 38.3 |
| gives the smaller shape the block that fits it best and the bigger one the best of the others (`smaller_shape_first`) | no | 15 | 10 | 37.6 | 0 | 14.6 | 35.3 to 38.7 |
| gives the block that fits one shape best to that shape and what is left to the other (`best_single_fit_first`) | no | 15 | 10 | 37.2 | 0 | 14.4 | 35.3 to 38.3 |
| the biggest block onto the bigger shape without a comparison, then the best of the others (`biggest_on_biggest`) | no | 15 | 10 | 34.8 | 0 | 15 | 16 to 39.4 |
| the biggest block onto the bigger shape, the second biggest onto the smaller one (`by_order_of_size`) | no | 15 | 10 | 33.1 | 0 | 15 | 4.3 to 39.6 |
| serves the bigger shape and leaves the smaller one as it is (`one_shape_only`) | no | 15 | 10 | 19.5 | 0 | 15 | 18 to 20 |
| as the first row, but one hand stays out over the table (`one_hand_stays_out`) | no | 15 | 10 | 36 | 20 | 15 | 56 |
| as the first row, but the hand stays just above the last block, on whichever side that is (`hand_stays_there`) | no | 15 | 10 | 36 | 20 | 15 | 56 |

These are scripted traces without physics (`python -m task.RoboDojo.next_gen.pilots.seeds push_T_two_targets`).
What the robot did in the simulator is in `rollouts.md`.

**What RoboDojo's own check of the final scene would say:** that of `push_T`, asked for both shapes (a block on each, within 7
mm and 7° of the best place it can have there, never lifted by more than 1 cm, arms back), would pass 11 of the 18 executions
that fail here: every wrong pair. Of those that pass here it would fail two: a block lifted beside its shape and pushed on from
there and, in six of ten scenes, all three blocks without the best pair.

## For the user to decide

The instruction is the user's, word for word, but for "finished" instead of "finish". None of this is changed until the user
says so.

- **"Minimise unmatched area (red left showing plus block sticking out)."** All eight reviewers since the notes said that the sentence
  can also mean the red that stays visible alone. Read like that, the same pair is the single best in 86 of 100 scenes; in the
  others, those with a small red shape, another pair leaves as little red and fails.
- **Short and over are added up.** In the example of the notes, 10 cm² short and 8 cm² over give 2 cm². Built: 18 cm². If they
  were set off against each other, a block laid down askew would cost nothing, and the two best blocks could be exchanged. Which
  two are best is the same either way.
- **"Push, without lifting."** Three reviewers, one of them with weight: whoever reads "push" as "put" lifts the blocks onto the
  shapes and fails, with an exact result. "Push, do not carry" says the same.
- **S can never change a total here:** a run that passes has always cleared the smaller shape, and in one that fails only O and
  P count.

## Reviews

Round 6, the first one after the notes of 28 December: two reviewers, each with a plan made without knowing the scoring and then
an attack on it (`reviews/round6_*`). No blocker. Both plans were the intended one and would score 100. The red shapes, the limits
and S and C above are what came out of it.

| Finding | By | What was done |
| :-- | :-- | :-- |
| "like to like, bigger to bigger" gives the right pair in every scene, without any comparison of totals | both, major | true for red shapes that are only larger or smaller than the blocks, and unavoidable then. The red shapes have proportions of their own now, so the rule fails in a third of the scenes |
| the block across the smaller shape never belongs there, so "clear that shape first" is always right | both, major | in a quarter of the scenes the block lying there belongs there now |
| shoving off the block in the way costs up to 25 points, though the result is as exact | both, major | costs nothing any more. In the simulator three runs that shoved ended as exactly as the reference |
| full marks only up to 5 cm² above the least: 2 mm and 2° on both blocks already miss that | both, major | 10 cm² now, still less than any other pair leaves. Both blocks 2 mm and 2° off always pass, 3 mm and 3° in 86 of 100 cases, 5 mm and 5° in 15 |
| lifting a block by 3 mm voids the run, though a held block rises that much by accident (A), and even the spare one (B) | both, major | 1 cm, as in `push_T`, and only for blocks that end on a red shape |
| arms drawn back further than they started fail a perfect run | both, major | fixed for all pilots |
| "unmatched area" can be read as red left showing only | both, major | with only the red counted, the same pair is the single best in three of four scenes, by 7.5 cm² or more; in the others, those with a small red shape, some other pair leaves as little red showing and would fail. **For the user:** "unmatched area (red left showing plus block sticking out)" would settle it |
| "middle on middle" is not where a block matches best | both | corrected above |
| when a block counts as lying on a shape was not said; nor that the way of the spare block counts | A, minor | both said above |
| brushing a block by 5 mm was called equal but cost points; the table of habits did not say that it lists failures only | B, minor | the brush is free; the share of scenes in which each habit is right is listed above |

Round 8, two new reviewers with the design as it was after round 6 (`reviews/round8_*`). No blocker; both plans were the intended
one and would score 100. The scenes, the limit of O and the rule about pushing are new since then.

| Finding | By | What was done |
| :-- | :-- | :-- |
| "unmatched area" can be read as red left showing only; in a quarter of the scenes another pair then does as well, and gets 0 to 40 points | both, major | **open, for the user**, as after round 6: "minimise unmatched area (red left showing plus block sticking out)" |
| both blocks laid 3 mm and 3° off fail in a quarter to half of the runs, by luck | both, major | they always pass now. The limit is 14 cm² instead of 10, and it can be, because the scenes are drawn so that the next pair leaves at least 15 more instead of 11. In a commit of its own |
| a block that is lifted clear, set down beside its shape and pushed on is refused, for the same final picture | both, major | it counts now. Only a block that a hand carries onto the red does not, and it takes half of the outcome, not all |
| "leave out the block that is out of scale, lay the others in order of size" is right in 66% of the scenes, and the table hid it | A, minor; B, major | 58% now, and every habit is listed per kind of scene: each fails in every scene of at least one kind |
| the bigger red shape is always the middle one | A, minor | in half of the scenes it is the one at the side now |
| gripping a block, raising it by 9 mm and carrying it onto the red got full marks | B, minor | carried is what a hand holds more than 5 mm up; pushed blocks rise by 0.1 mm |
| S is full in every run that passes and does not count in one that fails, so it never changes a total | both, minor | true, and said above. **For the user:** the letters and their shares are not mine to change. Counting S in failed runs, or giving its points to O, would make it matter |
| the next pair is worse by 45 to 82%, where the rules ask for less than 25% | both, minor | measured against what is left over, which is small. Against the areas to compare it is 10 to 20% |

Round 9, two new reviewers with the design as it was after round 8 (`reviews/round9_*`). No blocker; both plans were the intended one
and would score 100. The scenes were drawn anew after it.

| Finding | By | What was done |
| :-- | :-- | :-- |
| "unmatched area" can be read as red left showing only | both, for the user, major | **open, for the user**, as before. With the new scenes it matters in 14 of 100 instead of 25 |
| a rule that the table did not list is right in every scene: the big block goes where less of it sticks out, or nowhere if both shapes are far smaller; the others by size | A, major | true, and it is what the task is after: it takes a look at how length and width compare. It stands under "What has to be worked out" now, as the reviewer proposed |
| "if the two shapes are about equally large, the big block goes on the covered one, else like to like" needs no measuring and is right in 99%, because of how the scenes were made | B, major | 72% now. In half of the scenes with two equally large shapes the big block belongs on the bigger one, and the rule stands in the table of lures |
| a hand that stays 2 cm above the side shape counted as retracted, because the hands start right over it | B, major | a hand that is 5 cm or more lower than it started is not back any more, for all pilots |
| the text says how much of the smaller shape is covered, but its stem can be hidden to the end | both, minor | the head camera sees 8 mm or more of every edge that tells its size, checked in every scene |
| a block that is carried onto its shape takes all of P, though the choice was right: less than leaving that shape empty | both, minor | takes half of O only, 40 points in all |
| one block on the bigger shape and the tiny one left empty got all of O | A, minor | half of O at most as long as a shape has no block |
| holding a block by its stem and lifting one a little to set it right are called equal, but nothing shows it | A, minor | both are rows of the table now |
| what counts if two blocks lie on one shape was not said | both, minor | said above |
| the habits were counted over drawn scenes, not over the 50 saved ones | B, minor | both are listed |
| "the best pair is the same either way" is not true if short and over are set off: the two could be exchanged | A, minor | corrected: the same two blocks |

Round 10, two new reviewers with the design as it was after round 9 (`reviews/round10_*`), the last round of tonight. No blocker; both
plans were the intended one and would score 100. What was changed afterwards has not been reviewed again.

| Finding | By | What was done |
| :-- | :-- | :-- |
| "of the two blocks nearest in size the bigger one on the *longer* red shape" is right in nearly every scene (97 and 88 to 100 of 100 by their estimates, all of them when counted), and the table did not list it | both, major | true, and nobody had seen it in four rounds. The red shapes are drawn differently now: some are so slim that the big block belongs on the shorter one. The rule is right in 65 of 100 scenes, "the wider one" in 66, "the one that looks more like a block" in 66, and all three stand in the table of lures |
| a block that is pushed home first and then lifted by a centimetre to turn it there counts as carried, and the run fails with 20 to 40 points | B, major | it has arrived once its middle is within 5 cm of the shape's, whichever way it points. A row of the table shows it |
| "unmatched area" can be read as red left showing only; in the 14% with a small red shape another pair then does as well | A, major; both, for the user | **open, for the user**, as before. The small T and the small red shape are part of the story of the notes, so these scenes stay |
| 14 cm² are too much for a small red shape: the small block could lie 30° askew and pass | A, minor | the limit is worked out for every scene now, from 3 mm and 3° on both blocks: 3 cm² with two small shapes, 14 with two large ones |
| how to lay a block that does not fit is one habit, the same in every scene | A, minor | true, checked in every scene, and said above. It is no longer listed as something to work out |
| a block that is carried over its shape, set down there at any angle and then turned passed as pushed | B, minor | it fails now, with 20 points |
| the table of executions shows the lures only in the scenes where they are wrong, and does not say so | B, minor | said above the table |
| a wrong pair gets less than the right one laid down askew, though it leaves less unmatched | B, minor | meant so, and explained above |
| "push" can mean "put" | A, for the user, major; B, for the user, minor | **for the user:** "push, without lifting" |
| S never changes a total; "retract" to where | both, for the user | **for the user** |

A reader who knew nothing of the task went through the presentation note on 29 December:

| Finding | By | What was done |
| :-- | :-- | :-- |
| with the best pair laid, the small block still fits on the free stem of the bigger red shape. That leaves 36 cm² instead of 46, so the best pair does not leave "the least possible" | the reader, major | true in a quarter of the scenes, and nobody had seen it in ten rounds. Such a run passed already, but lost points for the longer way. It gets full marks now, see "The third block" above |
| two blocks can also share one shape and make up for a wrong pair. A run that did so failed, though it left no more than a right one may | own search after that finding, major | true in 123 of 480 scenes. KATA counted one block per shape at most. Every block on the red counts now, and what leaves no more than the best pair may passes |
