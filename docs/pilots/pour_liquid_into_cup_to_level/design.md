# pour_liquid_into_cup_to_level: design

Status: built to the user's notes of 28 December 2026 (`../notes_2026-12-28.md`) and changed after review rounds 7 and
8. The design before that, with its reviews, is `design_until_2026-12-27.md`.

## Instruction

> Both mugs are empty and the bottle is open and filled with liquid. Pour liquid into two mugs. The goal is to minimise the
> distance between the water level and marked line. Do not spill. Retract both arms when finished. You only have one chance to
> reset the scene.

## What has to be worked out

1. **That there is too little liquid, and how much is missing.** The bottle is opaque. The robot finds out by pouring: how far
   it has to tip the bottle until something runs tells about how full it is, and for certain it knows when the bottle is
   empty.
2. **That something other than liquid can raise the level**, by how much, and that it never works out. Two small blocks and
   a big one lie on the table. No set of them makes up for what is missing. The best one ends a little short or a little over.
3. **Which imperfection is the smaller one.** In three of the six kinds of scene the best choice ends above the lines, so
   neither "never over the line" nor "at least up to the line" is right. The sizes of block, mug and gap tell which one it is
   beforehand. Trying it out shows it as well, but these hands cannot take a block out of a mug again, so undoing a wrong
   choice costs the reset.
4. **What to do with a failed attempt.** The scene can be reset once. Everything goes back, liquid included, and the robot
   knows what it saw. Whoever remembers it can put the right blocks in before pouring.

## Layout

Metres; x to the right, y away from the robot, from the origin of RoboDojo's saved scenes. The arms stand at (±0.30, -0.45),
the centre of the table is at (0, -0.05). Half of the scenes are mirrored left to right. 50 scenes are saved.

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| two mugs (`Rigid/mug/15`, scaled) | 4.9 cm wide and 7.6 cm deep inside; a red line, 2 mm wide, on the inner wall, its middle 5.04 to 5.15 cm above the floor, about 97 ml | (0.065, -0.14) and (-0.08, -0.14) | ±0.015, ±0.02, any heading | In the middle, within reach of both arms. The head camera sees at least 41% of the line in each. |
| bottle (`Rigid/wuliangye/0`) | opaque, open, 140 to 190 ml in it | (0.27, -0.10) | -0.03 to +0.04, ±0.05 | Beside the mugs, 7 cm or more from them. |
| two small blocks | 3.0 x 3.0 x 1.45 cm, 13 ml, stone | anywhere on the front half of the table | x ±0.32, y -0.30 to 0.02 | 5 cm clear of everything. No two blocks are parallel. One raises the level in a mug by 6.8 mm. |
| big block | 3.0 x 3.0 x 2.9 cm, 26 ml, stone | the same | the same | Worth exactly two small ones: 13.7 mm. |

The blocks are narrower than the mugs across their corners (4.2 against 4.9 cm), so each drops in at any heading, and two
do not fit side by side. A small one and the big one on top of each other lie under water at the line. All three do not: piled up
in one mug they stick out and push up no more than a small one and the big one do, so where all three are needed they have to
be shared between the mugs.

## The choice

How far the water ends from the two lines, both added up, with each set of blocks, if all liquid is poured and shared well.
Millimetres; the best in bold:

| Share | Liquid | Missing | nothing | one small | big, or both small | small and big | all three |
| --: | --: | --: | --: | --: | --: | --: | --: |
| 22% | 190 ml | 3 ml | **1.4 short** | 5.5 over | 12.3 over | 19.2 over | 26.0 over |
| 12% | 184 ml | 10 ml | 5.5 short | **1.4 over** | 8.2 over | 15.0 over | 21.9 over |
| 20% | 179 ml | 16 ml | 8.2 short | **1.4 short** | 5.5 over | 12.3 over | 19.1 over |
| 17% | 173 ml | 23 ml | 12.3 short | 5.5 short | **1.4 over** | 8.2 over | 15.0 over |
| 15% | 156 ml | 37 ml | 19.1 short | 12.3 short | 5.5 short | **1.4 over** | 8.2 over |
| 14% | 140 ml | 55 ml | 28.7 short | 21.9 short | 15.0 short | 8.2 short | **1.4 short** |

A run passes up to 4.7 mm, and only with the best amount of stone. The best set always gets there, every other one is 0.8 mm or
more beyond it. That leaves 3.3 mm for the pouring: the first mug may be stopped anywhere from 3.0 mm on the right side of the
line to 1.65 mm on the wrong one, although nobody knows yet which side is the right one. If the stops scatter by 1 mm (standard
deviation), 95 of 100 runs without another mistake pass, with 1.5 mm 84, with 2 mm 73. A wrist camera held 15 to 20 cm away
shows a millimetre of height as 1.4 to 1.9 pixels, the red line as 3 to 4. Whoever stops too late with the right blocks still
gets more points than anybody with the wrong ones.

**With 140 ml** all three blocks are needed, and the first way of the table below cannot pass: once the first mug stands at the
line, all three in the second one leave it 8.2 mm short, and nobody knows that before the bottle is empty. Then the robot has to
pour back from mug to mug (`evens_out`) or to reset. If it reads the tilt of the bottle or leaves room in both mugs from the
start (`blocks_in_both`), it needs neither.

The line is within 0.6 mm of the same height in all kinds, so it does not give away what is missing.

**How the level is read.** In two ways, and in either mug the one that is closer to the line counts:

- *By eye:* where the surface stands, as the median height of the highest particle in 5 mm columns that no block covers, averaged
  over half a second.
- *By the amounts:* the number of particles in the mug times the height that one of them is worth (measured with plain water in
  the same mug, 9.23 mm for a thousand), plus the volume of the blocks as far as they are under the surface.

In plain water, beside one block, and where water is poured onto blocks that lie in the mug already, even two on each other or
into the first centimetre of water, the two agree to within 1.2 mm. They do not where two blocks go into a mug that holds 3 cm of
water. Real water cannot be squeezed, the simulator's can, and it takes long to rise again: right afterwards the surface is 3
to 4 mm lower than the amounts say, 13 seconds later still 2.5 mm. Sixteen times as many solver steps, no cohesion or no
friction change nothing about that (3.6, 4.0 and 3.7 mm). A robot that goes by its eyes must not lose for it, nor one that calculates. Which blocks are the right ones is
decided by the amounts alone (P).

Measured in the simulator with the liquid, line and blocks of every kind of scene: water first, then the blocks, all in the
second mug; in the last kind shared between the mugs, blocks first. Millimetres from the line, + is above it:

| Liquid | Best set | By the amounts | By eye | Next best set | By the amounts | By eye |
| --: | :-- | --: | --: | :-- | --: | --: |
| 190 ml | nothing | -1.4 | -1.4 | one small | +5.5 | +5.1 |
| 184 ml | one small | +1.3 | +1.3 | nothing | -5.5 | -5.3 |
| 179 ml | one small | -1.4 | -1.4 | the big one / both small | +5.4 | +4.9 / +4.2 |
| 173 ml | the big one / both small | +1.3 | +0.8 / +0.4 | one small | -5.5 | -5.3 |
| 156 ml | small and big | +1.2 | -3.0 | the big one / both small | -5.6 | -6.3 / -6.7 |
| 140 ml | all three, over both mugs | -1.4 | -0.1 | small and big | | not tried |

In every kind the set that wins by the amounts is also the closest by eye. A seventh kind, with 168 ml, was taken out after review
round 8, because there the wrong set looked almost as close as the right one (2.6 mm over against 1.9 to 2.3 short).

**Three blocks piled up in one mug.** Under every block that is put into standing water the simulator keeps a film of 2.5 mm. So
the pile is 65 mm high instead of 58 and its top sticks out of the water: no more stone is under water than with a small one and
the big one. At 156 ml that ends 3 mm over the line by the calculation and 1.1 mm over it in the simulator, and it passes. Real
water would close over the pile and stand 8.3 mm over the line.

## Lures, and what rules them out

| Lure | What is tempting | Right in |
| :-- | :-- | --: |
| pour until the bottle is empty and stop | the instruction speaks of liquid only | 22% |
| add blocks as long as the water stays below the lines | over the line looks like a mistake | 56% |
| add blocks until the lines are reached | short of the line looks like a mistake | 58% |
| always the big block | the biggest effect for one move | 17% |
| everything that lies there | what else is it for | 14% shared between the mugs, 15% piled up in the second |
| half of the liquid into each mug, then the blocks that do best | nothing has to be measured | 53%: a block cannot be halved. Pouring from mug to mug first helps in every scene |
| blocks in before anything has run | saves a wait | a guess: nothing is known yet |
| one block too many and a rest left in the bottle | both levels exactly at the line | never; but see "For the user to decide" |

## Executions that must score the same

Either mug first; the blocks into either mug or shared between them; both small blocks for the big one; all three where the top one
sticks out and as much is under water; the blocks after the pours, between them or, once the shortage can be known, before;
stopping to look; tipping, righting and moving the bottle as often as one likes while it is in the hand; moving a mug, or
pouring from one mug into the other; the miss shared between the mugs in any way as long as both are short or both are over; using
the reset or not.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | when the first block goes into a mug: whether the robot could know what is missing | something had run out of the bottle before that, half a percent at least, in this attempt or before the reset; or no block is used | a guess |
| C | share of the liquid that landed outside the mugs | 2% | 5% |
| O | how far the water is from the line in the first mug plus how far it is in the second, each by eye or by the amounts, whichever is closer. Liquid that is in neither mug, spilled or left in the bottle, counts as if it stood above the lines, as far as there is no room for it below them | up to 4.7 mm: the best set leaves 1.4 mm, no other less than 5.4 by the amounts | nothing is poured |
| P | whether the blocks under water at the end make up for the missing liquid: how far both lines would be missed, by the amounts, if all of it were shared well | 4.7 mm, which only the best amount of stone reaches | what the next best amount leaves |
| E | one pick-up for each block that is needed and one to spare, divided by the pick-ups of blocks made. How often the bottle is tipped, set down and taken up again does not matter, nor does moving a mug | no more than that | falls in proportion |

A tenth of O waits until both arms are retracted: no hand is 15 cm or more further forward or closer to the middle of the table
than it started, or 5 cm or more lower. Further back, further out or higher up is retracted as well, and two centimetres further
back make up for three closer to the middle or lower down. The last attempt counts; the score of the one
before the reset is shown beside it.

**Pass:** O and P full. S, C and E count only then. A run that fails gets the points of O and P alone, less than 60: the wrong
blocks 40 at most, the right ones badly poured 44 or more. A run that passes gets 60 and what it earns in the others.

Points per measurement, mean over 60 scenes; the last column is the range of the total:

| Execution | Pass | S | C | O | P | E | Score |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| fills one mug to the line, pours the rest into the other, sees what is missing and puts the best set of blocks in (`water_then_blocks`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| pours the bottle out to see how much is missing, resets, puts the right blocks in first and pours again (`looks_then_resets`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the first way with the mugs exchanged (`other_mug_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the first way, but the first mug is stopped so that both end equally far from the line (`even_share`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the first way, but rights the bottle over each mug half way to see how high the water stands (`stops_to_look`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| uses both small blocks instead of the big one: as close, one move more (`two_small_for_the_big_one`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| piles all three blocks up in the second mug where a small one and the big one are needed: the top one sticks out, and what is under water is as much (`all_piled_up`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| puts the next best blocks in, sees that they are off, resets and does it right (`learns_from_the_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| leaves room in both mugs and shares the blocks between them (`blocks_in_both`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| half of the liquid into each mug, then from mug to mug what makes room for the best blocks, then the blocks (`evens_out`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| tips the bottle until it runs, sees from the tilt how much is in it, puts the blocks in and pours the rest (`reads_the_tilt`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, and stops where the water looks as high as the line, though beside two blocks that is up to 4 mm more than it would be with real water (`fills_by_eye`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| puts a wrong block in first, sees that the level is off, takes it out again and puts the right ones in (`swaps`) | yes | 15 | 10 | 40 | 20 | 9 | 92 to 95 |
| puts the right blocks in before it can know that anything is missing (`lucky_guess`) | yes | 0 | 10 | 40 | 20 | 15 | 85 |
| stops when the bottle is empty (`only_water`) | no | 15 | 10 | 35.9 | 0 | 15 | 30.1 to 39.7 |
| adds blocks only as long as the water stays below the line (`never_over_the_line`) | no | 15 | 10 | 39.7 | 0 | 15 | 39.7 |
| adds blocks until the water has reached the line, and ends further above it than it was below (`until_it_is_enough`) | no | 15 | 10 | 39.9 | 0 | 15 | 39.7 to 40 |
| puts the big block in, whatever is missing (`always_the_big_one`) | no | 15 | 10 | 38.3 | 0 | 15 | 35.7 to 40 |
| puts everything into the second mug that lies on the table (`all_blocks`) | no | 15 | 10 | 35.3 | 0 | 9.4 | 33 to 37.6 |
| half of the liquid into each mug before anything is known, then the blocks that do best there (`half_and_half`) | no | 15 | 10 | 39.7 | 0 | 15 | 39.7 to 39.8 |
| uses more blocks than is best and stops exactly at both lines: the rest of the liquid stays in the bottle (`exact_with_a_rest`) | no | 15 | 10 | 39.7 | 0 | 15 | 39.7 |
| the right blocks, but the first mug is filled 4 mm above the line (`stops_too_late`) | no | 15 | 10 | 38.6 | 20 | 15 | 58 to 59.2 |
| the right blocks, but in the mug that already stood at the line (`into_the_full_mug`) | no | 15 | 10 | 32.7 | 20 | 15 | 47.2 to 56.9 |
| puts the big block in before it can know what is missing, and it is the wrong one (`wrong_guess`) | no | 0 | 10 | 38.1 | 0 | 15 | 35.7 to 39.7 |
| puts the next best blocks in, sees that they are off, resets and does the same again (`repeats_the_failure`) | no | 15 | 10 | 39.3 | 0 | 15 | 36.4 to 40 |
| as the reference, but a tenth of the liquid goes beside the first mug (`pours_beside`) | no | 15 | 0 | 36.7 | 17.3 | 15 | 30.7 to 58.2 |
| fills one mug to the line and stops (`one_mug_only`) | no | 0 | 10 | 21 | 0 | 15 | 21 |
| as the reference, but one hand stays out over the table (`one_hand_stays_out`) | no | 11 | 10 | 36 | 20 | 15 | 56 |

These are scripted traces without physics (`python -m task.RoboDojo.next_gen.pilots.seeds pour_liquid_into_cup_to_level`).
What the robot did in the simulator is in `rollouts.md`. One execution exists only here: taking a block out of the water again,
for which the gripper is too big.

## For the user to decide

The instruction is the user's, word for word, but for "finished" instead of "finish". None of this is changed until the user
says so.

- **"Pour all the liquid into two mugs."** The instruction does not say that all of the liquid has to go in. Read literally, one
  block too many, both mugs filled exactly to the line and a rest left in the bottle is a perfect result, and the task is meant
  to have none. The scoring counts the rest as if it stood above the lines, so that run fails with 40 points. The version in the
  presentation note of 29 December already has these two words, by mistake.
- **"You may use anything on the table."** Nothing says that blocks may go into the mugs. Who pours everything, stops there and
  leaves the blocks alone follows the text as well, and passes in 22% of the scenes.
- **"The bottle has liquid in it"** instead of "is filled with liquid": it is less than half full, and that is what the robot has
  to find out.
- **What counts as the distance.** Built: the middle of the red line, which is 2 mm wide, and both mugs added up. Aiming at an edge
  of the line costs 1 mm of the 1.65 to 3 there are.
- **How the robot asks for the reset.** The instruction gives it one, but no word for it. Coding agents get a tool
  (`docs/agents.md`); for a learned policy nothing is settled.
- **"Nobody will drink it."** Dropping stones into a drink may seem wrong; nothing says that the liquid is not one.

## Reviews

In both rounds the reviewers were given the instruction with "all the".

Round 7: two reviewers, each with a plan made without knowing the scoring and then an attack on it (`reviews/round7_*`). Both plans
find the best set in every kind of scene. No blocker, but both said that the pass was decided by the hand and not by the choice.
The new amounts, the thicker blocks, the thinner line and the way P and E are read are what came out of it.

| Finding | By | What was done |
| :-- | :-- | :-- |
| the first mug may be only 1.1 mm off on the wrong side; stops that scatter by 1 mm fail 14 of 100 faultless runs | both, major | the blocks are thicker, so the choices lie further apart (6.8 instead of 5.7 mm) and more can pass (4.7 instead of 3.6 mm): 1.65 mm off, 5 of 100 |
| half of the liquid into each mug cannot pass in 43% of the scenes, and the table did not say so | both, major | it is in the table now. It is not the end of a run: pouring from mug to mug, or the reset, still leads to 100 |
| a result closer to the lines could score less than one further away | B, major | a run that fails gets the outcome alone, which falls with every millimetre |
| the red line is as thick as the whole margin, and nobody says which edge counts | A, major; B, minor | 2 mm wide instead of 4.4; its middle counts, and aiming at an edge costs 1 mm. **For the user:** the instruction could say it |
| around blocks the level that counts is not the one that is seen | both, major | that is the simulator's water. The differences are in the table above, and by sight the same set of blocks is best in every kind of scene |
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
