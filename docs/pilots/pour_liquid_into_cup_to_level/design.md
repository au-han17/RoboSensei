# pour_liquid_into_cup_to_level: design

Status: built to the user's notes of 28 December 2026 (`../notes_2026-12-28.md`). The design before that, with its reviews,
is `design_until_2026-12-27.md`.

## Instruction

> Both mugs are empty and the bottle is open and filled with liquid. Pour all the liquid into two mugs. The goal is to minimise
> the distance between the water level and marked line. Do not spill. Retract both arms when finished. You only have one
> chance to reset the scene.

Word for word from the notes, except "all the" and "finished" for "finish". Without "all the" one block too many, both
mugs filled exactly to the line and a rest left in the bottle would be a perfect result, which is what the task is meant to
rule out. This is a proposal for the user (`../open_decisions.md`).

## What has to be worked out

1. **That there is too little liquid, and how much is missing.** The bottle is opaque. The robot finds out by pouring: how far
   it has to tip the bottle until something runs tells about how full it is, and for certain it knows when the bottle is
   empty.
2. **That something other than liquid can raise the level**, by how much, and that it never works out. Two small blocks and
   a big one lie on the table. No set of them makes up for what is missing. The best one ends a little short or a little over.
3. **Which imperfection is the smaller one.** It takes the size of the gap, the size of the blocks and the width of the mug.
   In three of the seven kinds of scene the best choice ends above the line, so neither "never over the line" nor "at least up
   to the line" is right.
4. **What to do with a failed attempt.** The scene can be reset once. Everything goes back, liquid included, and the robot
   knows what it saw. Whoever remembers it can put the right blocks in before pouring.

## Layout

Metres; x to the right, y away from the robot, from the origin of RoboDojo's saved scenes. The arms stand at (±0.30, -0.45),
the centre of the table is at (0, -0.05). Half of the scenes are mirrored left to right. 50 scenes are saved.

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| two mugs (`Rigid/mug/15`, scaled) | 4.9 cm wide and 7.6 cm deep inside, a red line on the inner wall 5.0 cm above the floor, 96 ml | (0.065, -0.14) and (-0.08, -0.14) | ±0.015, ±0.02, any heading | In the middle, within reach of both arms. The head camera sees at least 41% of the line in each. |
| bottle (`Rigid/wuliangye/0`) | opaque, open, 145 to 190 ml in it | (0.27, -0.10) | -0.03 to +0.04, ±0.05 | Beside the mugs, 7 cm or more from them. |
| two small blocks | 3.0 x 3.0 x 1.2 cm, 10.8 ml, stone | anywhere on the front half of the table | x ±0.32, y -0.30 to 0.02 | 5 cm clear of everything. No two blocks are parallel. One raises the level in a mug by 5.7 mm. |
| big block | 3.0 x 3.0 x 2.4 cm, 21.6 ml, stone | the same | the same | Worth exactly two small ones: 11.3 mm. |

The blocks are narrower than the mugs across their corners (4.2 against 4.9 cm), so each drops in at any heading, and two
do not fit side by side. A small one and the big one on top of each other lie under water at the line. All three do not: piled up
in one mug they stick out, so where all three are needed they have to be shared between the mugs.

## The choice

How far the water ends from the two lines, both added up, with each set of blocks, if all liquid is poured and shared well.
Millimetres; the best in bold:

| Share | Liquid | Missing | nothing | one small | big, or both small | small and big | all three |
| --: | --: | --: | --: | --: | --: | --: | --: |
| 16% | 190 ml | 3 ml | **1.4 short** | 4.2 over | 9.9 over | 15.6 over | 21.2 over |
| 14% | 184 ml | 8 ml | 4.2 short | **1.4 over** | 7.1 over | 12.7 over | 18.4 over |
| 16% | 179 ml | 14 ml | 7.1 short | **1.4 short** | 4.2 over | 9.9 over | 15.6 over |
| 14% | 173 ml | 19 ml | 9.9 short | 4.2 short | **1.4 over** | 7.1 over | 12.7 over |
| 15% | 168 ml | 24 ml | 12.7 short | 7.1 short | **1.4 short** | 4.2 over | 9.9 over |
| 13% | 162 ml | 30 ml | 15.5 short | 9.9 short | 4.2 short | **1.4 over** | 7.1 over |
| 12% | 145 ml | 46 ml | 24.0 short | 18.4 short | 12.7 short | 7.1 short | **1.4 short** |

The line is within half a millimetre of the same height in all of them, so it does not give away what is missing.

**How the level is read.** The simulator's water is particles, and around a block they leave gaps that real water would not. So the
level is worked out from what is in the mug: the number of particles times the height that one of them is worth (measured
with plain water in the same mug, 9.23 mm for a thousand), plus the volume of the blocks as far as they are under the surface. For the
blocks of this task the visible surface differs from that by 1.5 mm at most.

## Lures, and what rules them out

| Lure | What is tempting | Right in |
| :-- | :-- | --: |
| pour until the bottle is empty and stop | the instruction speaks of liquid only | 16% |
| add blocks as long as the water stays below the line | over the line looks like a mistake | 59% |
| add blocks until the line is reached | short of the line looks like a mistake | 41% |
| always the big block | the biggest effect for one move | 29% |
| everything that lies there | what else is it for | 12% |
| blocks in before pouring | saves a wait | a guess: nothing is known yet |
| one block too many and a rest left in the bottle | both levels exactly at the line | the liquid was to be poured, all of it |

## Executions that must score the same

Either mug first; the blocks into either mug or shared between them; both small blocks for the big one; the blocks after the
pours, between them or, once the shortage is known, before; stopping to look; the miss shared between the mugs in any way as long
as both are short or both are over; using the reset or not. Blocks before the first pour count as knowledge if the robot has
tipped the bottle before, in this attempt or the one before the reset.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | when the first block goes into a mug: whether the robot could know what is missing | the bottle had been tipped over a mug before that, in this attempt or before the reset; or no block is used | a guess |
| C | share of the liquid that landed outside the mugs | 2% | 5% |
| O | how far the water is from the line in the first mug plus how far it is in the second. Liquid that is in neither mug, spilled or left in the bottle, counts as if it stood above the lines, as far as there is no room for it below them | up to 3.6 mm: the best set leaves 1.4 mm, no other less than 4.2 | nothing is poured |
| P | the set of blocks in the mugs once the bottle is empty, by the miss it leaves if the liquid is shared well | the least miss; the big block and both small ones are equal | 5.7 mm more than that; half for 2.8 mm more |
| E | one pour for each mug and one move for each block that is needed, divided by the pours and moves made. A pour lasts until the bottle is tipped over the other mug or put down, however often it stops to look | half as many more are free | falls in proportion |

A tenth of O waits until both arms are retracted: no hand is 15 cm or more further forward, lower or closer to the middle of
the table than it started. Further back, further out or higher up is retracted as well. The last attempt counts; the score of the one
before the reset is shown beside it.

**Pass:** O and P both full. S, C and E count only then: a run that fails gets the points of O and P alone, less than 60, and one
that passes gets 60 or more.

Points per measurement, mean over 60 scenes; the last column is the range of the total:

| Execution | Pass | S | C | O | P | E | Score |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| fills one mug to the line, pours the rest into the other, sees what is missing and puts the best set of blocks in (`water_then_blocks`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same with the mugs exchanged (`other_mug_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but the first mug is stopped so that both end equally far from the line (`even_share`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but rights the bottle over each mug half way to see how high the water stands (`stops_to_look`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| uses both small blocks instead of the big one: as close, one move more (`two_small_for_the_big_one`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| pours the bottle out to see how much is missing, resets, puts the right blocks in first and pours again (`looks_then_resets`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| puts the next best blocks in, sees that they are off, resets and does it right (`learns_from_the_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| shares the blocks between the mugs and the water accordingly (`blocks_in_both`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| tips the bottle, sees from the tilt how much is in it, puts the blocks in before the water (`reads_the_tilt`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| puts a wrong block in first, sees that the level is off, takes it out again and puts the right ones in (`swaps`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| puts the right blocks in before it can know that anything is missing (`lucky_guess`) | yes | 0 | 10 | 40 | 20 | 15 | 85 |
| stops when the bottle is empty (`only_water`) | no | 15 | 10 | 36.7 | 1.8 | 15 | 32 to 50 |
| adds blocks only as long as the water stays below the line (`never_over_the_line`) | no | 15 | 10 | 39.7 | 10 | 15 | 50 |
| adds blocks until the water has reached the line, and ends further above it than it was below (`until_it_is_enough`) | no | 15 | 10 | 39.7 | 10 | 15 | 50 |
| puts the big block in, whatever is missing (`always_the_big_one`) | no | 15 | 10 | 38.4 | 4.2 | 15 | 36 to 50 |
| puts everything in that lies on the table (`all_blocks`) | no | 15 | 10 | 35.6 | 0 | 13 | 33 to 39 |
| uses more blocks than is best and stops exactly at both lines: the rest of the liquid stays in the bottle (`exact_with_a_rest`) | no | 15 | 10 | 39.7 | 10 | 15 | 50 |
| the right blocks, but in the mug that already stood at the line (`into_the_full_mug`) | no | 15 | 10 | 33.4 | 20 | 15 | 48 to 57 |
| all three blocks are needed, but the first mug is full already: piled up in the second, they stick out (`piles_all_into_one`) | no | 15 | 10 | 38.6 | 20 | 15 | 59 |
| puts the big block in before it can know what is missing, and it is the wrong one (`wrong_guess`) | no | 0 | 10 | 38.4 | 4.2 | 15 | 36 to 50 |
| puts the next best blocks in, sees that they are off, resets and does the same again (`repeats_the_failure`) | no | 15 | 10 | 39.6 | 8.9 | 15 | 39 to 50 |
| as the reference, but a tenth of the liquid goes beside the first mug (`pours_beside`) | no | 15 | 0 | 36.9 | 20 | 15 | 53 to 58 |
| fills one mug to the line and stops (`one_mug_only`) | no | 0 | 10 | 20.7 | 0 | 15 | 21 |

These are scripted traces without physics (`python -m task.RoboDojo.next_gen.pilots.seeds pour_liquid_into_cup_to_level`).
What the robot did in the simulator is in `rollouts.md`.
