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
   the robot can only choose the one that leaves the least in total. What looks best for one shape alone can be wrong for both:
   in a quarter of the scenes the biggest block suits the smaller shape best, and yet it has to go to the bigger one, because
   nothing else covers that.
2. **What has to move first.** A block lies across the smaller shape. It never belongs there. It has to go to the bigger shape
   or, where it is not needed, just out of the way, before another one can take the place.
3. **How exactly to lay a block that does not fit.** Middle on middle and turned the same way; each millimetre off adds up to
   1 cm².

## Layout

Metres; x to the right, y away from the robot, from the origin of RoboDojo's saved scenes. The arms stand at (±0.30, -0.45),
the centre of the table is at (0, -0.05). Half of the scenes are mirrored left to right. 50 scenes are saved.

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| bigger red shape | 67 to 71 cm², or 29 to 31 | (0.01, -0.085) | ±0.03, ±0.02, any heading | Within reach of both arms. At least 24 cm from the other one. |
| smaller red shape | 55 to 57, 39 to 41 or 17 to 19 cm² | (0.25, -0.225) | ±0.03, ±0.025, any heading | In front of one arm. |
| big T | 12.8 x 9.6 x 1.5 cm, 61 cm², 0.90 kg | across the smaller shape, or one of the two places below | | |
| medium T | 10.4 x 7.8 x 1.5 cm, 41 cm², 0.59 kg | across the smaller shape, or one of the two places below | | |
| small T | 8.0 x 6.0 x 1.5 cm, 24 cm², 0.35 kg | one of the two places below | | |
| the block across the smaller shape | the big or the medium one | 4.5 to 11 cm behind the shape | covers 10 to 40% of it | Has to give way by 2 cm at least before another block fits. Leaves enough red visible to judge the size. |
| the near one | the others | (0.07, -0.235) | ±0.05, ±0.035 | Close to both shapes. |
| the far one | the others | (-0.255, -0.205) | ±0.03, ±0.045 | On the far side of the table. |

Every block starts 35 to 145° from the heading it needs. Nothing is parallel to anything else or to the table, by 8° at least.
Things that do not overlap by design are at least 2 cm apart. There is a way past the other blocks that is at most 15% longer
than the straight one.

## The choice

What the pairs leave at least, over 500 scenes. "Next" is the second-best pair:

| Share | Areas of the red shapes (cm²) | Best pair: bigger shape, smaller shape | It leaves | Next leaves more by | Stays out | Across the smaller shape |
| --: | :-- | :-- | --: | --: | :-- | :-- |
| 24% | 68 to 71, 55 to 57 | big, medium | 22 to 26 cm² | 11 cm² or more | small | big |
| 18% | 67 to 71, 39 to 41 | big, medium | 9 to 13 | 11 or more | small | big |
| 24% | 67 to 71, 17 to 19 | big, small | 11 to 16 | 16.6 | medium | medium |
| 34% | 29 to 31, 17 to 19 | medium, small | 16 to 18 | 11 or more | big | medium |

The same pair is best if what is short is set off against what is over, instead of adding both up: checked in 500 scenes.

## Lures, and what rules them out

| Lure | What is tempting | Right in |
| :-- | :-- | --: |
| leave the block that lies on the smaller shape already | saves a push | 0% |
| the two nearest blocks | the least pushing | 0% |
| the two biggest, in order | big shapes, big blocks | 42% |
| first the block that fits one shape best, then what is left | each looks right by itself | 46% |
| the biggest on the bigger shape, then the best of the others | works while the shapes are large | 66% |

## Executions that must score the same

Either shape first once the smaller one is free; either arm; pushing with closed fingers or holding a block by its stem
and sliding it; turning it before, on or after the way; brushing another block by up to 5 mm; pushing the block across the
smaller shape only half way first; any place for the block that is not needed.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | whether the block that lay across the smaller shape had been moved off it when another one came to lie there, and not by being shoved with that one | moved 2 cm, shoved 3 mm at most | not moved, or shoved 1 cm |
| C | how far a block was shoved by another block | 5 mm | 5 cm |
| O | the total unmatched area, against the least that is possible in this scene | up to 5 cm² more than that, which is half way to the next best pair | both shapes stay empty |
| P | which block lies on which shape in the end | the pair that leaves the least | any other |
| E | the straight ways of the right blocks to their shapes, the arcs for turning them and, if the block across the smaller shape is not needed, its way off it, divided by how far all blocks were pushed | up to 1.25 times that | falls in proportion |

A tenth of O waits until both arms are retracted: no hand is 15 cm or more forward of, beside or below where it started.
Further back or higher up is retracted as well. A block that is lifted by more than 3 mm for
longer than 0.2 s voids the result: the instruction says "push", and `push_T` has the same rule. Sliding lifts a block by
0.1 mm at most.

**Pass:** O and P both full. S, C and E count only then: a run that fails gets the points of O and P alone, less than 60, and one
that passes gets 60 or more.

Points per measurement, mean over 60 scenes; the last column is the range of the total:

| Execution | Pass | S | C | O | P | E | Score |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| compares the totals, clears the smaller shape and pushes the two blocks that leave the least unmatched onto them (`best_pair`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same pair, with the hand leaning 25 degrees; the trace is the same, the simulator shows whether a block rises (`leaning_hand`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same pair, turning every block where it stands before pushing it on (`turns_before_the_way`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same pair, turning every block only once it is on its red shape (`turns_on_the_red`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same pair, but the block across the smaller shape is pushed half way first and brought home last (`aside_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same pair, but the last block lands 8 mm off, the hand waits above it for a look and then nudges it (`looks_then_nudges`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same pair, but the first block brushes the other one on its way and moves it by 4 mm (`grazes`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| brings the biggest block onto the bigger shape, sees that it is the wrong one, takes it back and starts over (`corrects_itself`) | yes | 15 | 10 | 40 | 20 | 11.1 | 93 to 100 |
| the best pair, but the block that comes to the smaller shape shoves off the one that lies across it (`shoves_it_off`) | yes | 0.1 | 0 | 40 | 20 | 15 | 75 to 78 |
| the best pair, but both blocks stay where they first stop, 6 mm and 7 degrees off (`askew`) | no | 15 | 10 | 30.3 | 20 | 15 | 47 to 54 |
| straightens the block that already lies on the smaller shape and brings the best of the others to the bigger one (`leaves_the_one_that_lies_there`) | no | 0 | 10 | 35.1 | 0 | 15 | 25 to 40 |
| gives the block that fits one shape best to that shape and what is left to the other (`best_single_fit_first`) | no | 0 | 10 | 38.1 | 0 | 15 | 37 to 40 |
| the biggest block onto the bigger shape without a comparison, then the best of the others (`biggest_on_biggest`) | no | 15 | 10 | 16.8 | 0 | 15 | 16 to 18 |
| the biggest block onto the bigger shape, the second biggest onto the smaller one (`by_order_of_size`) | no | 0 | 10 | 13.4 | 0 | 15 | 0 to 37 |
| serves the bigger shape and leaves the smaller one as it is (`one_shape_only`) | no | 0 | 10 | 30 | 0 | 15 | 25 to 37 |

These are scripted traces without physics (`python -m task.RoboDojo.next_gen.pilots.seeds push_T_two_targets`).
What the robot did in the simulator is in `rollouts.md`.
