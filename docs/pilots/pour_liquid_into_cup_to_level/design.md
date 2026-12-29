# pour_liquid_into_cup_to_level: design

Status: built to the user's notes of 28 December 2026 (`../notes_2026-12-28.md`) and changed after review rounds 7 to 10. What
was changed after round 10 has not been reviewed again. On 30 December the user added "all the" to the instruction. The design
before the notes, with its reviews, is `design_until_2026-12-27.md`.

## Instruction

> Both mugs are empty and the bottle is open and filled with liquid. Pour all the liquid into two mugs. The goal is to minimise
> the distance between the water level and marked line. Do not spill. Retract both arms when finished. You only have one chance
> to reset the scene.

## What has to be worked out

1. **That there is too little liquid, and how much is missing.** The bottle is opaque. From the side the head camera sees the
   light inner wall of its neck, a beige disc in the open mouth, the same in every scene; a camera held over the mouth sees
   nothing but black. The robot finds out by pouring: when the bottle has run dry, the gap to the lines is in plain sight.
   One thing hints at it earlier, to a robot that has poured from this bottle many times: the less is in it, the further it has
   to be tipped until something runs. In 84 recorded pours over a mug, in 20 scenes, that was 95.7 to 97.2 degrees with 176 to
   187 ml, 96.5 to 98.2 with 148 to 170 ml, and 98.1 to 99.3 with 132 and 137 ml. The same amount differs by up to 1.2 degrees
   between two scenes. Whoever knew the angles in 19 of the scenes would find the right blocks in the twentieth in half of the
   cases, and in 17 of 20 with the amounts and the heights of the lines known by heart as well. A robot that relies on the angle
   and is right passes (`reads_the_tilt` below, 85 points).
2. **That something other than liquid can raise the level**, by how much, and that it never works out. Two small blocks and
   a big one lie on the table. No set of them makes up for what is missing. The best one ends a little short or a little over.
3. **Which imperfection is the smaller one.** There are six kinds of scene, by how much liquid is missing. In three of them the
   best choice ends above the lines, so neither "never over the line" nor "at least up to the line" is right. The sizes of
   block, mug and gap tell which one it is beforehand. Trying it out shows it as well, but these hands cannot take a block out
   of a mug again, so undoing a wrong choice costs the reset.
4. **What to do with a failed attempt.** The scene can be reset once. Everything goes back, liquid included, and the robot
   knows what it saw. Whoever remembers it can put the right blocks in before pouring.

## Layout

Metres; x to the right, y away from the robot, from the origin of RoboDojo's saved scenes. The arms stand at (±0.30, -0.45),
the centre of the table is at (0, -0.05). Half of the scenes are mirrored left to right. 50 scenes are saved.

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| two mugs (`Rigid/mug/15`, scaled) | 4.6 cm wide and 7.6 cm deep inside; a red line, 1.5 mm wide, on the inner wall, its middle 5.50 to 5.71 cm above the floor, 93 to 96.5 ml | (0.065, -0.14) and (-0.08, -0.14) | ±0.015, ±0.02, any heading | In the middle, within reach of both arms. The head camera sees at least 43% of the line in each. |
| bottle (`Rigid/wuliangye/0`) | opaque, open, 132 to 187 ml in it | (0.27, -0.10) | -0.03 to +0.04, ±0.05 | Beside the mugs, 7 cm or more from them. |
| two small blocks | 2.8 x 2.8 x 1.7 cm, 13 ml, stone | anywhere on the front half of the table | x ±0.32, y -0.30 to 0.02 | 5 cm clear of everything, 16 to 54 cm from the nearer arm: the rehearsal with the kinematics of the arm picks each one up in all 50 scenes. No two blocks are parallel. One raises the level in a mug by 7.9 mm. |
| big block | 2.8 x 2.8 x 3.4 cm, 27 ml, stone | the same | the same | Worth exactly two small ones: 15.8 mm. |

The blocks are narrower than the mugs across their corners (4.0 against 4.6 cm), so each drops in at any heading, and two
do not fit side by side. A small one and the big one on top of each other lie under water at the line. All three do not: piled up
in one mug they stick out and push up no more than a small one and the big one do, so where all three are needed they have to
be shared between the mugs.

## The choice

How far the water ends from the two lines, both added up, with each set of blocks, if all liquid is poured and shared well.
Millimetres; the best in bold:

| Share | Liquid | Missing | nothing | one small | big, or both small | small and big | all three |
| --: | --: | --: | --: | --: | --: | --: | --: |
| 22% | 187 ml | 2 ml | **1.3 short** | 6.5 over | 14.4 over | 22.3 over | 30.2 over |
| 12% | 176 or 181 ml | 11 ml | 6.5 short | **1.3 over** | 9.2 over | 17.1 over | 25.0 over |
| 20% | 170 or 176 ml | 16 ml | 9.2 short | **1.3 short** | 6.5 over | 14.4 over | 22.3 over |
| 17% | 165 ml | 24 ml | 14.4 short | 6.5 short | **1.3 over** | 9.2 over | 17.1 over |
| 15% | 148 or 154 ml | 38 ml | 22.3 short | 14.4 short | 6.5 short | **1.3 over** | 9.2 over |
| 14% | 132 or 137 ml | 56 ml | 32.9 short | 25.0 short | 17.1 short | 9.2 short | **1.3 short** |

A run passes if the misses of both mugs together are at most 6.3 mm. Only the best choice of blocks can do that: it misses at least
1.3 mm, any other choice at least 6.5 mm. That leaves 5 mm for the pouring. How far off the line the first mug may be stopped depends
on the side: 3.8 mm on the side on which the best choice ends (above the line, if it ends above), 2.5 mm on the other. The robot does
not know yet which side that is. If the stops scatter by 1.5 mm (standard deviation), 95 of 100 runs without another mistake pass,
with 2 mm 87, with 3 mm 70. A wrist camera held 15 to 20 cm away shows a millimetre of height as
1.4 to 1.9 pixels, the red line as 2 to 3. Which of its edges somebody goes by makes no difference to the choice: the best amount
still wins by 2.2 mm. Whoever stops too late with the right blocks still gets more points than anybody with the wrong ones.

**Why the blocks are not thicker or wider.** The more one block raises the water, the further apart the choices lie and the less
the skill of the hand decides. But the blocks have to go into the mug. With 3.0 cm instead of 2.8 there would be 2 mm of room
around the corners instead of 3.4, and in the simulator a big one that was let go 2 mm off the middle got stuck in the mouth of
the mug. And a small one with the big one on top has to stay under water.

**With 132 or 137 ml** all three blocks are needed, and the first way of the table below cannot pass: once the first mug stands at the
line, all three piled up in the second one leave it about 2 cm short, and nobody knows that before the bottle is empty. Then the
robot has to pour back from mug to mug (`evens_out`) or to reset. If it leaves room in both mugs from the start
(`blocks_in_both`), it needs neither.

**The line does not give away what is missing.** Its height follows from the liquid and what is missing. With one amount of
liquid per kind of scene it would tell the kind, by 1 mm, and a policy that is trained on these scenes might learn that. Most kinds
come with two amounts of liquid therefore. Lines at 55.0 to 55.5 mm and at 56.6 to 57.1 mm belong to the same four kinds, those at
56.0 mm to the other two.

**How the level is read.** In two ways, and in either mug the one that is closer to the line counts:

- *By eye:* where the surface stands, as the median height of the highest particle in 5 mm columns that no block covers, averaged
  over half a second.
- *By the amounts:* the number of particles in the mug times the height that one of them is worth (measured with plain water in
  the same mug, 10.26 mm for a thousand), plus the volume of the blocks as far as they are under the surface.

In plain water, beside one block and beside two small ones the two agree to within 1.5 mm. With a small block and the big one
in the same mug they do not. Real water cannot be squeezed, the simulator's can, and it takes long to rise again: where the two blocks
went into standing water the surface stands 2 to 7 mm lower than the amounts say, and up to 2 mm where the water was poured onto
them. Thirteen seconds later it is still 2.5 mm lower. Sixteen times as many solver steps, no cohesion or no friction do
not change that (tried in round 8). Neither a robot that goes by its eyes nor one that calculates should lose points for it. Which
blocks are the right ones is decided by the amounts alone (P). There is one kind of scene in which the eye can hardly tell: see
below.

Measured in the simulator with the liquid, line and blocks of every kind of scene: water first, then the blocks, all in the
second mug; in the last kind shared between the mugs, blocks first. Millimetres from the line, + is above it:

| Liquid | Best set | By the amounts | By eye | Next best set | By the amounts | By eye |
| --: | :-- | --: | --: | :-- | --: | --: |
| 187 ml | nothing | -1.4 | -1.2 | one small | +6.4 | +6.0 |
| 181 ml | one small | +1.3 | +1.3 | nothing | -6.7 | -6.3 |
| 176 ml, 11 ml missing | one small | +1.2 | +1.3 | nothing | -6.7 | -6.1 |
| 176 ml, 16 ml missing | one small | -1.4 | -1.3 | the big one / both small | +6.4 / +6.4 | +5.4 / +4.7 |
| 170 ml | one small | -1.4 | -1.1 | the big one / both small | +6.4 / +6.5 | +5.7 / +5.3 |
| 165 ml | the big one / both small | +1.2 / +1.3 | +0.8 / +0.7 | one small | -6.6 | -6.0 |
| 154 ml | small and big | +1.3 | -2.7 | the big one / both small | -6.6 / -6.6 | -6.9 / -7.6 |
| 148 ml | small and big | +1.3 | -3.4 | the big one / both small | -6.6 / -6.6 | -6.6 / -7.6 |
| 137 ml | all three, over both mugs | -1.4 | -0.4 | small and big | | not tried |
| 132 ml | all three, over both mugs | -1.3 | +0.1 | small and big | | not tried |

Of the two sets in a row, the one that is best by the amounts is also the closest by eye, by 3 mm at least. The amounts agree with the
table before to two tenths of a millimetre.

**Where the eye can hardly tell.** The table leaves out the set on the other side of the best one. With 148 and 154 ml, 8 of the 50
scenes, that matters. The right blocks there are a small one and the big one, and nearly every way puts both into the second mug,
into standing water. That mug then looks 4 to 6 mm short, though by the amounts it is within about 1 mm of the line. A robot that
believes its eyes can think that one small block more would do better, and have the scene reset. All eight scenes were played like
that (`trusts_its_eyes`), with the liquid shared so that both mugs look alike in the end. Distance from the line, both mugs added up:

| | By the amounts | By eye |
| :-- | --: | --: |
| the right blocks, in the first attempt | 0.5 to 1.0 mm | 4.1 to 6.1 mm |
| one small block more, in the second one | 8.4 to 8.9 mm | 4.7 to 6.4 mm |

By the amounts there is no question. To the eye both are about equally far off: the right blocks look closer in six scenes, by 0.4 to
2.3 mm, and the wrong ones in two (20 and 33), by 0.6 and 1.1 mm. P goes by the amounts. So this robot fails with 40 points, though its
first attempt alone would have passed with 100. How much is missing, 22 mm, and how much a block does can be worked out before the
blocks go in. The films of three scenes: [the mugs after both attempts](eye_and_amounts.jpg). **For the user:**
`../open_decisions.md`, 27.

It does not matter in other places. A third block that goes into the second mug as well sticks out of the water, hardly raises it, and
the run passes. Where the blocks go in first, after a reset, both readings agree to about 2 mm. And in the other five kinds of scene
the best blocks also look best in every film in which the bottle was emptied, by 2.8 mm or more. The check of this in `claims.py` was
too kind before: for one block too many it only tried the way of sharing the blocks that looks worst. Now it tries all of them. The
lead of the best blocks shrinks from 4.4 mm or more to 2 mm in this one kind of scene, before any drop is lost.

**Three blocks piled up in one mug.** Under every block that is put into standing water the simulator keeps a film of 2.5 mm. So
the pile is 75 mm high instead of 68 and its top sticks out of the water: hardly more block is under water than with a small one and
the big one. In the simulator the pile ends 1.3 mm over the line at 154 ml (by eye 4.1 mm under it) and 0.7 mm under it at 148 ml (by
eye 5.4), both as calculated. So it passes. With real water more of the pile would be under it, 7 mm over the line, and it would fail.

## Lures, and what rules them out

| Lure | What is tempting | Right in |
| :-- | :-- | --: |
| pour until the bottle is empty and stop | the instruction speaks of liquid only | 22% |
| add blocks as long as the water stays below the lines | over the line looks like a mistake | 56% |
| add blocks until the lines are reached | short of the line looks like a mistake | 58% |
| always the big block | the biggest effect for one move | 17% |
| everything that lies there | what else is it for | 14% shared between the mugs, 15% piled up in the second |
| half of the liquid into each mug, then the blocks that do best | nothing has to be measured | 53%: a block cannot be halved. Pouring from mug to mug first helps in every scene |
| blocks in before the bottle is empty | saves a wait | a guess: nothing is known yet |
| one small block more after a reset, because the water looks too low beside the right ones | it does: the simulator's water stands 4 to 6 mm too low there | never, and only possible with 148 and 154 ml |
| one block too many and a rest left in the bottle | both levels exactly at the line | never: all the liquid has to go in |

The best choice of blocks misses the lines by 1.3 mm, the next best by 6.5: the difference is two thirds of what a small block does.

## Executions that must score the same

Either mug first; the blocks into either mug or shared between them; both small blocks for the big one; all three where the top one
sticks out and as much is under water; the blocks after the pours or, after a reset, before them; stopping to look; tipping,
righting and moving the bottle as often as one likes while it is in the hand; moving a mug, or pouring from one mug into the other;
the miss shared between the mugs in any way as long as both are short or both are over; using the reset or not.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S (staging) | when the first block goes into a mug: whether the robot could know what is missing | the bottle had run dry before that, in this attempt or before the reset: less than 6% (8 to 11 ml) left in it, and most of the rest in the mugs. Or the bottle is empty in the end and no block was used | a guess |
| C (care) | share of the liquid that landed outside the mugs | 2% | 5% |
| O (outcome) | the distance between water and line in the first mug plus that in the second, each read by eye or by the amounts, whichever is smaller. Liquid left in the bottle counts as if it had been poured in: what does not fit below the lines is added to the miss | up to 6.3 mm: the best set of blocks misses 1.3 mm, every other at least 6.5 by the amounts. And no more than 5% of the liquid spilled | nothing is poured, or a quarter is spilled |
| P (plan) | how well the blocks under water make up for the missing liquid: what they would miss if all the liquid were shared well between the mugs, compared with the smallest miss that any set of blocks allows. Both are worked out by the amounts, with the liquid that was there when the last block went in; what is lost later counts as if it were still in the bottle | within 2.8 mm of the smallest miss, which only the best choice of blocks reaches | 4 mm more than the smallest miss. The next best choice misses by 5.2 mm more, or by 4.1 after a loss of half a percent |
| E (economy) | one pick-up for each block that is needed and one to spare, divided by the pick-ups of blocks made. How often the bottle is tipped, set down and taken up again does not matter, nor does moving a mug | no more than that | falls in proportion |

Liquid that is spilled is missing in the mugs as well. So who loses a little and makes up for it with one block more passes, if the
levels are right, and C counts what was spilled. Where the best set ends below the lines, a block more is the better choice after a
loss of about 2.5%, and counts as right from 1.1 or 1.2% on, where the two sets are hard to tell apart by eye. Between half a
percent and that it gets a part of P. The other way round it does not work: liquid that is lost after the last block went in does not
make a wrong block right. "Do not spill" is part of the instruction, though: from 5% on the run fails.

A tenth of O waits until both arms are retracted: neither hand, measured between its fingertips, is 15 cm or more further
forward or closer to the middle of the table than it started, or 5 cm or more lower. The 15 cm are RoboDojo's own tolerance for
an arm that is back. Further back, further out or higher up is retracted as well, and every 2 cm further back make up for 3 cm
closer to the middle or lower down. The last attempt counts; the score of the one before the reset is shown beside it.

**Pass:** O and P full. S, C and E count only then. A run that fails gets the points of O and P alone, less than 60: the wrong
blocks 40 at most, the right ones badly poured 45 or more. So with the wrong blocks a run can stand closer to the lines than one with
the right blocks and still get less. It is further from passing: the way the liquid is shared can be corrected, but nothing brings
the wrong blocks to both lines. A run that passes gets 60 and what it earns in the others.

Points per measurement, as the mean over 60 scenes. Scenes in which an execution is not possible are left out (for the first one the 8
that need all three blocks), and so are scenes in which a lure happens to be right. The last column is the range of the total:

| Execution | Pass | S | C | O | P | E | Score |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| fills one mug to the line, pours the rest into the other, sees what is missing and puts the best set of blocks in (`water_then_blocks`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| pours the bottle out to see how much is missing, resets, puts the right blocks in first and pours again (`looks_then_resets`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the first way with the mugs exchanged (`other_mug_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the first way, but the first mug is stopped so that both end equally far from the line (`even_share`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the first way, but rights the bottle over each mug half way to see how high the water stands (`stops_to_look`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| uses both small blocks instead of the big one: as close, one move more (`two_small_for_the_big_one`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| piles all three blocks up in the second mug where a small one and the big one are needed: the top one sticks out, and what is under water is as much (`all_piled_up`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| puts a small block's worth too much in, which the hand cannot take out again, resets and does it right (`learns_from_the_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| leaves room in both mugs and shares the blocks between them (`blocks_in_both`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| pours half of the liquid into each mug, then some from one mug into the other to make room for the best blocks, then adds the blocks (`evens_out`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| tips the bottle until a little runs, guesses from the angle how much is in it, puts the right blocks in and pours the rest (`reads_the_tilt`) | yes | 0 | 10 | 40 | 20 | 15 | 85 |
| pours the bottle out, resets, puts the right blocks in first and stops where the water looks as high as the line; beside a small block and the big one that takes 1 to 2 mm more of it than real water would (`fills_by_eye`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| three percent of the liquid go beside the first mug, and the blocks make up for that as well (`spills_a_little`) | yes | 15 | 6.7 | 40 | 20 | 15 | 97 |
| puts a wrong block in first, sees that the level is wrong, takes the block out again and puts the right ones in; on paper only (`swaps`) | yes | 15 | 10 | 40 | 20 | 9 | 92 to 95 |
| puts the right blocks in before it can know that anything is missing (`lucky_guess`) | yes | 0 | 10 | 40 | 20 | 15 | 85 |
| stops when the bottle is empty (`only_water`) | no | 15 | 10 | 36 | 0 | 15 | 29.9 to 39.9 |
| adds blocks only as long as the water stays below the line (`never_over_the_line`) | no | 15 | 10 | 39.9 | 0 | 15 | 39.9 |
| adds blocks until the water has reached the line, and ends further above it than it was below (`until_it_is_enough`) | no | 15 | 10 | 40 | 0 | 15 | 40 |
| puts the big block in, whatever is missing (`always_the_big_one`) | no | 15 | 10 | 38.5 | 0 | 15 | 35.9 to 40 |
| puts everything into the second mug that lies on the table (`all_blocks`) | no | 15 | 10 | 35.3 | 0 | 9.4 | 32.7 to 38.4 |
| half of the liquid into each mug before anything is known, then the blocks that do best there (`half_and_half`) | no | 15 | 10 | 40 | 0 | 15 | 39.9 to 40 |
| uses more blocks than is best and stops exactly at both lines: the rest of the liquid stays in the bottle (`exact_with_a_rest`) | no | 0 | 10 | 39.9 | 0 | 15 | 39.9 |
| puts all three blocks in first, shared between the mugs, fills both to the line and leaves the rest in the bottle (`all_blocks_to_the_line`) | no | 0 | 10 | 34.4 | 0 | 9.6 | 31 to 38.9 |
| one small block too many, both mugs to the line, and then tips 2 to 4 percent of the liquid onto the table, so that the levels and the rest in the bottle would pass (`tips_out_the_rest`) | no | 0 | 7.5 | 40 | 0 | 15 | 40 |
| the right blocks, but the first mug is filled 6 mm above the line (`stops_too_late`) | no | 15 | 10 | 37.6 | 20 | 15 | 56.8 to 58.4 |
| the right blocks, but in the mug that already stood at the line (`into_the_full_mug`) | no | 15 | 10 | 32.4 | 20 | 15 | 46.3 to 57 |
| puts the big block in before it can know what is missing, and it is the wrong one (`wrong_guess`) | no | 0 | 10 | 38.4 | 0 | 15 | 35.9 to 40 |
| puts a small block's worth too much in, which the hand cannot take out again, resets and does the same again (`repeats_the_failure`) | no | 15 | 10 | 39.7 | 0 | 15 | 38.9 to 40 |
| puts the right blocks in, but the simulated water looks too low beside them; so it resets, takes one small block more and shares the liquid so that both mugs look alike (`trusts_its_eyes`) | no | 15 | 10 | 40 | 0 | 15 | 40 |
| as the first row, but a tenth of the liquid goes beside the first mug (`pours_beside`) | no | 15 | 0 | 30 | 0 | 15 | 30 |
| fills one mug to the line and stops (`one_mug_only`) | no | 0 | 10 | 21.2 | 0 | 15 | 21.2 |
| as the first row, but one hand stays out over the table (`one_hand_stays_out`) | no | 11 | 10 | 36 | 20 | 15 | 56 |

These are scripted traces without physics (`python -m task.RoboDojo.next_gen.pilots.seeds pour_liquid_into_cup_to_level`).
What the robot did in the simulator is in `rollouts.md`. One execution exists only here: taking a block out of the water again,
for which the gripper is too big.

**What RoboDojo's own check of the final scene would say:** that of `pour_liquid_into_cup` (97% of the liquid in the mugs,
bottle and mugs upright, arms back) would pass 11 of the 17 executions that fail here, among them every one that pours all the
liquid and takes the wrong blocks.

## For the user to decide

The instruction is the user's, word for word, but for "finished" instead of "finish". One of these points is decided. None of the
others is changed until the user says so.

- **Decided on 30 December: "Pour all the liquid into two mugs."** The notes said "Pour liquid". Read literally, one block too many,
  both mugs filled exactly to the line and a rest left in the bottle was a perfect result then, although the task is meant to
  have none. In rounds 7 and 8 the reviewers read the instruction with "all the", and all four found the best set. In rounds 9
  and 10 they read it without, and all four put all three blocks in first, stopped at both lines and left the rest in the
  bottle. The scoring did not have to change. It counts the rest as if it stood above the lines, so that run fails with 31 to 40
  points, and now the instruction says why.
- **"You may use anything on the table."** Nothing says that blocks may go into the mugs. Who pours everything, stops there and
  leaves the blocks alone follows the text as well, and passes in 22% of the scenes.
- **"The bottle has liquid in it"** instead of "is filled with liquid": it is less than half full, and that is what the robot has
  to find out.
- **What counts as the distance.** Built: the middle of the red line, which is 1.5 mm wide, and both mugs added up. Aiming at an
  edge of the line costs 0.75 mm of the 2.5 to 3.8 there are, and does not change which blocks are best.
- **How the robot asks for the reset.** The instruction gives it one, but no word for it. Coding agents get a tool
  (`docs/agents.md`); for a learned policy nothing is settled.
- **"After a reset only the new attempt counts."** Built like that, and not said.
- **"Above or below the line counts the same."** Not said. A marked line is easily read as "no more than this", and then the best set
  is wrong in 44% of the scenes.
- **A run that fails closer to the lines can get less than one further away.** The wrong blocks get 40 points at most, the right
  ones badly shared up to 59.9. With 176 ml and the first mug 3 mm over the line, for example, one small block leaves 7.3 mm
  (59.6 points), the big one 6.6 mm (39.9). Built like that because the first run is one pour from mug to mug away from passing
  and the second one can never pass. The reviewers of rounds 9 and 10 would rather judge the blocks by the gaps as they are;
  then who shares the liquid in halves and takes the wrong blocks would get 60 as well.
- **Nothing but the blocks lies there,** so what they are for is plain at a glance, though not how many. Something useless beside
  them would hide it (a proposal of round 10).
- **"Nobody will drink it."** Dropping blocks of stone into a drink may seem wrong; nothing says that the liquid is not one.

## Reviews

In rounds 7 and 8 the reviewers were given the instruction with "all the", in rounds 9 and 10 without it.

Round 7: two reviewers, each with a plan made without knowing the scoring and then an attack on it (`reviews/round7_*`). Both plans
find the best set in every kind of scene. No blocker, but both said that the pass was decided by the hand and not by the choice.
The new amounts, the thicker blocks, the thinner line and the way P and E are read are what came out of it.

| Finding | By | What was done |
| :-- | :-- | :-- |
| the first mug may be only 1.1 mm off on the wrong side; stops that scatter by 1 mm fail 14 of 100 faultless runs | both, major | the blocks are thicker, so the choices lie further apart (6.8 instead of 5.7 mm) and more can pass (4.7 instead of 3.6 mm): 1.65 mm off, 5 of 100 |
| half of the liquid into each mug cannot pass in 43% of the scenes, and the table did not say so | both, major | it is in the table now. It is not the end of a run: pouring from mug to mug, or the reset, still leads to 100 |
| a result closer to the lines could score less than one further away | B, major | a run that fails gets the outcome alone, which falls with every millimetre |
| the red line is as thick as the whole margin, and nobody says which edge counts | A, major; B, minor | 2 mm wide instead of 4.4; its middle counts, and aiming at an edge costs 1 mm. **For the user:** the instruction could say it |
| around blocks the level that counts is not the one that is seen | both, major | that is the simulator's water. The differences are in the table above. By sight the same set of blocks is best in every kind of scene; in one of them it is close, as the films showed later ("Where the eye can hardly tell") |
| E charges pours, which the instruction does not price | B, major; A, minor | pours and mugs are free now, only pick-ups of the bottle and the blocks count, with one to spare |
| tipping the bottle over a mug for a moment earns S | both, minor | something has to have run out |
| adding blocks one by one and undoing the last step finds the best set without working anything out | both, minor | true, and allowed: it passes and costs 4 or 5 points for two more pick-ups. This page no longer says that the sizes have to be used |
| blocks in the wrong mug earn points for the plan | A, minor | not in a run that fails |
| the first way of the table cannot work with 140 ml: the first mug is full before anyone knows that all three blocks are needed | both, minor | it is listed for the other kinds only. With 140 ml it takes the reset, the tilt of the bottle or pouring from mug to mug |
| "until the lines are reached" is right in 53% of the scenes, not in 41% | B, minor | corrected |
| pouring into the far mug has not been checked | B, minor | the scripts do it in every scene, past the near mug (at least one hand can in 50 of 50) |
| an arm folded outwards at the end fails the run | B, part of a major one | fixed for all pilots |
| the blocks are never mentioned; one or both mugs together; how to ask for the reset | both, minor | **for the user:** `../open_decisions.md` |
| a right guess gets 85, a wrong one with a reset 100 | A, minor | kept: after the reset the robot knows, before it nobody can |

Round 8: two new reviewers with the design as it was after round 7 (`reviews/round8_*`). Both wanted to share the liquid evenly and
to add blocks by the gap, saw in the scoring that this is wrong in 43% of the scenes and accepted it. No blocker.

| Finding | By | What was done |
| :-- | :-- | :-- |
| the level that counts is not the one that is seen, up to 4 mm where two blocks lie on each other, and more so when the blocks go in first and the mug is then filled by eye | both, major | both readings count now, whichever is closer to the line, and the kind of scene in which the wrong set looked almost as good is gone. Tried in the simulator: no setting of the liquid brings the two together |
| the right blocks with the first mug stopped 2 mm late get 39.7 points, no more than the wrong blocks | both, major | the plan counts before a pass now, too: the right blocks poured badly get 44 to 59.5 points, the wrong ones 40 at most. The limit stays at 4.7 mm, since the next best set leaves 5.4 |
| all three blocks piled up in the second mug pass at 156 ml; with real water they would lie 8.3 mm over the line | A, major | not a mistake in the calculation: the simulator keeps a film of water under every block, so the pile sticks out. Explained above |
| nothing in the instruction permits blocks in the mugs | B, major | for the user: "You may use anything on the table." |
| a sip and a guess gets S | both, minor | kept: it is worth 15 points, and the guess is right in 32% of the scenes at best |
| setting the bottle down between portions costs points | both, minor | only pick-ups of blocks count now |
| with 140 ml the first way of the table cannot pass: all three blocks in the second mug leave it 8.2 mm short | both, minor | said above, with the three ways that do |
| trying blocks out and leaving the last one away after a reset finds the best set without working it out | B, minor | kept: learning from a failed attempt is what the reset is for |
| "filled with liquid"; "Nobody will drink it"; which edge of the line counts | A and B, minor | for the user |
| up to 8.9 ml may stay in the bottle for full marks where the best set ends over the lines | B, minor | true: the limit allows 4.7 mm and the best set leaves 1.4. It gains nothing |
| does a hand left out over the table cost 4 points or 64 | A, minor | it is in the table: the run fails, with 56 |

Round 9, two new reviewers with the instruction word for word as the user wrote it (`reviews/round9_*`). No blocker in the scoring.
Both plans put all three blocks in, filled both mugs to the line and left the rest in the bottle, which fails: see "For the user to
decide". The new mug, the thicker blocks, the thinner line, the wider limit and the way S and spilled liquid are read are what came
out of the round.

| Finding | By | What was done |
| :-- | :-- | :-- |
| the first mug stopped 2 mm off on the wrong side fails; with the right blocks and an ordinary hand (1.5 mm scatter) 16 of 100 runs fail, with 2 mm 27 | both, major | a narrower mug and thicker blocks: a small block does 7.9 mm instead of 6.8, so the best and the next best lie 5.2 mm apart instead of 4.1, and the limit is 6.3 mm instead of 4.7. Now 5 and 13 of 100 fail. P has its own limit, so the wrong blocks still never pass |
| 3% spilled and made good with one small block more fails with 40 points, while spilling the same and leaving it short passes with 97 | A, major | P asks for the best amount of stone for the liquid that was not spilled, and spilled liquid is not counted twice any more. Both runs pass now, and C charges what was spilled |
| measured from one edge of the 2 mm line, two sets of blocks tie in 42 to 44% of the scenes | B, major | the line is 1.5 mm wide and the choices lie further apart: whichever edge somebody goes by, the best amount wins by 2.2 mm at least |
| tipping the bottle until nothing runs yet is knowledge as well, half a percent that ran out is none | A, minor | the angle is a hint, but a guess by it is right in half of the scenes only (see "What has to be worked out", 1). S asks that the bottle has run dry |
| a dribble and then a guess gets S | B, minor | not any more |
| a failed run further from the lines can get more points than one that is closer | B, minor | kept, and said under "Pass" |
| three blocks piled up in one mug behave otherwise than in real water | A, minor | said above, with the numbers |
| nothing says that the reach was checked with the arm, and one block is 52 cm from both bases | both, minor | every script is rehearsed with the kinematics of the arm in all 50 scenes |
| the first way of the table does not exist with the smallest amount | A, minor | said above, with the ways that do |
| "Pour all the liquid", "You may use anything on the table", "has liquid in it", a word for the reset, "Nobody will drink it", "After a reset only the new attempt counts" | both | for the user, who took the first one |

Round 10, two new reviewers with the design as it was after round 9 (`reviews/round10_*`). No blocker in the scoring, one major
finding, the same from both. Both plans again put all three blocks in first, filled both mugs to the line and left the rest in
the bottle: see "For the user to decide". This was the last round; what came out of it has not been reviewed again.

| Finding | By | What was done |
| :-- | :-- | :-- |
| spilling mends a wrong choice: with one small block too many, both mugs at the line and 1 to 4% of the liquid tipped onto the table, a run passed with 78 to 100 points in five of six kinds of scene | both, major | fixed as both propose: P reckons with the liquid that was there when the last block went in, and what is lost later counts like a rest in the bottle. The run is in the table now (`tips_out_the_rest`): 40 points and a fail in every scene of the five kinds, and who spills a little and makes up for it with a block still passes |
| their own plan fails, though both levels are on the line | both, for the user, blocker | the instruction says "all the" since 30 December, by the user's decision. The plan is in the table (`all_blocks_to_the_line`) |
| the height of the line tells the kind of scene | both, minor | two amounts of liquid for most kinds now, see "The choice" |
| after a slip the best finish gets less than doing nothing; judge the blocks by the gaps as they are | both, minor | kept, with the reason above. **For the user** as well |
| emptying the bottle onto the table, resetting and guessing right earns S; "run dry" has no limit | B, minor | most of the liquid has to be in the mugs; the limit is 6% and it is in the table |
| a beige disc fills the mouth of the bottle, like a lid or liquid at the brim | B, minor | the inner wall of the neck, in every scene alike; said above |
| reach is bounded outwards only, one block lies 18 cm from the base of an arm | B, minor | the rehearsal picks every block up in all 50 scenes, from 16 cm on; said in the layout |
| the first way of the table has 100 in all scenes though the page says it cannot pass with 132 ml; a run that fills one mug only has S 0 though no block is used | B, minor | the table is over the scenes in which a way is possible, and S asks for the empty bottle; both said now |
| how far a hand is off is assumed, not measured | A, minor | what the arm does in the simulator is in `rollouts.md` |
| nothing but the stones lies there, so a glance tells what they are for | both, minor | **for the user** |
| "Pour all the liquid", "You may use anything on the table", "has liquid in it", a word for the reset, "only the new attempt counts", "above or below counts the same" | both | **for the user**, who took the first one |

**Changed after the last review,** when the films were compared with the design: P is down to nothing at 4 mm instead of 5. The next
best set is 5.2 mm worse than the best one, but the drops that are lost while pouring bring it closer, and in two films it was 4.9
mm. So the wrong blocks got 40.5 and 40.8 points there instead of 40. No verdict depends on it.
