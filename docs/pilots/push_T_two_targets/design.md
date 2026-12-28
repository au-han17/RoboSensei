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
   blocks: some are long and narrow, some short and wide. So neither the order of sizes nor the best fit for one shape alone
   settles it. In a third of the scenes the biggest block belongs on the *smaller* shape, because the medium one covers the
   bigger one well enough and nothing else covers the smaller one.
2. **Whether the block that lies across the smaller shape stays there.** In a quarter of the scenes it belongs there and only has
   to be moved into place. In the others it is in the way: it goes to the bigger shape or, where it is not needed, just aside.
3. **How exactly to lay a block that does not fit.** Turned the same way as the shape and moved along its stem until the least
   stays unmatched, which is not always middle on middle. Each millimetre off adds up to 1 cm².

## Layout

Metres; x to the right, y away from the robot, from the origin of RoboDojo's saved scenes. The arms stand at (±0.30, -0.45),
the centre of the table is at (0, -0.05). Half of the scenes are mirrored left to right. 50 scenes are saved. Sizes along the
stem x across it.

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| bigger red shape | 57 to 79 cm², or 29 to 34; its length and width vary apart from each other | (0.01, -0.085) | ±0.03, ±0.02, any heading | Within reach of both arms. At least 24 cm from the other one, and larger than it by 4% at least. |
| smaller red shape | 52 to 67 cm², or 15 to 23; varied in the same way | (0.25, -0.225) | ±0.03, ±0.025, any heading | In front of one arm. |
| big T | 12.8 x 9.6 x 1.5 cm, 61 cm², 0.90 kg | across the smaller shape, or one of the two places below | | |
| medium T | 10.4 x 7.8 x 1.5 cm, 41 cm², 0.59 kg | across the smaller shape, or one of the two places below | | |
| small T | 8.0 x 6.0 x 1.5 cm, 24 cm², 0.35 kg | one of the two places below | | |
| the block across the smaller shape | the big or the medium one | 4.5 to 11 cm behind the shape | covers 10 to 35% of it | If another one belongs there, it has to give way by 2 cm at least before that fits. Leaves enough red visible to judge the size. |
| the near one | the others | (0.07, -0.235) | ±0.05, ±0.035 | Close to both shapes. |
| the far one | the others | (-0.255, -0.205) | ±0.03, ±0.045 | On the far side of the table. |

Every block starts 35 to 145° from the heading it needs. Nothing is parallel to anything else or to the table, by 8° at least.
Things that do not overlap by design are at least 2 cm apart. There is a way past the other blocks that is at most 15% longer
than the straight one.

## The choice

What the pairs leave at least, over 500 scenes. "Next" is the second-best pair, and it leaves at least 11 cm² more in every scene:

| Share | Areas of the red shapes (cm²) | Best pair: bigger shape, smaller shape | It leaves | Next leaves more by, middle value | Stays out | Across the smaller shape |
| --: | :-- | :-- | --: | --: | :-- | :-- |
| 34% | 62 to 72, 56 to 67 | **medium, big** | 28 to 37 cm² | 14 cm² | small | medium (20%), big (14%): the big one belongs there |
| 34% | 64 to 79, 52 to 58 | big, medium | 19 to 34 | 14 | small | big (22%), medium (12%): the medium one belongs there |
| 16% | 57 to 75, 17 to 23 | big, small | 8 to 23 | 16 | medium | medium |
| 16% | 29 to 34, 15 to 20 | medium, small | 12 to 20 | 14 | big | medium |

The same pair is best if what is short is set off against what is over instead of adding both up. If only the red counts that stays
visible, no other pair does better by more than 0.6 cm², but in a third of the scenes, those with a small red shape, some other pair
does as well. That a block matches best when it points the same way as the shape was checked by laying it down in every direction and place. All of this is checked in every scene
(`claims.py`).

## Lures, and what rules them out

Every rule of thumb is right in some scenes, none in more than about two of three:

| Lure | What is tempting | Right in |
| :-- | :-- | --: |
| the two nearest blocks | the least pushing | 13% |
| leave the block that lies on the smaller shape already | saves a push | 26% |
| the two biggest, in order | big shapes, big blocks | 34% |
| the biggest on the bigger shape, then the best of the others | obvious | 50% |
| each shape gets the block nearest to it in size | like to like | 66% |
| leave out the block that is least like either shape, the others in order of size | the same thought the other way round | 66% |
| first the smaller shape, with what fits it best | each looks right by itself | 66% |
| first the block that fits one shape best, then what is left | each looks right by itself | 69% |

## Executions that must score the same

Either shape first; either arm; pushing with closed fingers or holding a block by its stem and sliding it; turning it before, on or
after the way; brushing another block by up to 5 mm; pushing the block across the smaller shape only half way first; letting the
block that belongs there shove it off; any place for the block that is not needed, and lifting that one instead of pushing it;
laying both blocks 2 mm and 2° beside the best place; arms drawn back to where they started or further.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | how far the block that lay across the smaller shape has left that place, for its own one or out of the way, pushed, lifted or shoved | 2 cm: nothing fits there before | not moved |
| C | how far a block that already lay on a red shape was shoved by another one | 5 mm | 5 cm |
| O | the total unmatched area, against the least that is possible in this scene | up to 10 cm² more than that; the next best pair leaves 11 more at least | both shapes stay empty |
| P | which block lies on which shape in the end | the pair that leaves the least | any other |
| E | the straight ways of the right blocks to their shapes, the arcs for turning them and, if the block across the smaller shape is not needed, its way off it, divided by how far all blocks were moved. A spare block that is moved far away counts | up to 1.25 times that | falls in proportion |

A block lies on a shape if more than half of the smaller of the two is covered by the other. S follows from O in a run that
passes; it is there to tell a robot in training that clearing the shape was a step in the right direction.

A tenth of O waits until both arms are retracted: no hand is 15 cm or more further forward, lower or closer to the middle of
the table than it started. Further back, further out or higher up is retracted as well. The instruction says "push": a block that was lifted by more than 1 cm for longer
than 0.2 s does not count on a red shape. `push_T` has the same limit, and below 1.5 cm, their own height, blocks cannot be
carried over each other. Sliding lifts a block by 0.1 mm at most.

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
| brings the biggest block onto the bigger shape, sees that it is the wrong one, takes it back and starts over (`corrects_itself`) | yes | 15 | 10 | 40 | 20 | 11.4 | 93 to 100 |
| the same pair, but the block that comes to the smaller shape shoves off the one that lies across it (`shoves_it_off`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same pair, both blocks 2 mm and 2 degrees off, as a careful robot leaves them (`a_little_off`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the best pair, but the second block shoves the first one 3 cm out of its place, and it is brought back (`shoves_it_out_again`) | yes | 15 | 6 | 40 | 20 | 13.4 | 88 to 98 |
| the best pair, but both blocks stay where they first stop, 9 mm and 10 degrees off (`askew`) | no | 15 | 10 | 26.1 | 20 | 15 | 35 to 51 |
| straightens the block that already lies on the smaller shape and brings the best of the others to the bigger one (`leaves_the_one_that_lies_there`) | no | 15 | 10 | 38 | 0 | 15 | 36 to 40 |
| gives each shape the block nearest to it in size; if both want the same one, the bigger goes on the bigger (`like_to_like`) | no | 15 | 10 | 38.4 | 0 | 14.7 | 37 to 39 |
| leaves out the block that is least like either shape and lays the others in order of size (`without_the_least_alike`) | no | 15 | 10 | 38.4 | 0 | 14.7 | 37 to 39 |
| gives the smaller shape the block that fits it best and the bigger one the best of the others (`smaller_shape_first`) | no | 15 | 10 | 37.8 | 0 | 15 | 36 to 39 |
| gives the block that fits one shape best to that shape and what is left to the other (`best_single_fit_first`) | no | 15 | 10 | 38.6 | 0 | 15 | 36 to 40 |
| the biggest block onto the bigger shape without a comparison, then the best of the others (`biggest_on_biggest`) | no | 15 | 10 | 32.6 | 0 | 14.8 | 17 to 39 |
| the biggest block onto the bigger shape, the second biggest onto the smaller one (`by_order_of_size`) | no | 15 | 10 | 29.1 | 0 | 14.9 | 0 to 39 |
| serves the bigger shape and leaves the smaller one as it is (`one_shape_only`) | no | 15 | 10 | 28.7 | 0 | 15 | 18 to 40 |

These are scripted traces without physics (`python -m task.RoboDojo.next_gen.pilots.seeds push_T_two_targets`).
What the robot did in the simulator is in `rollouts.md`.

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
| "unmatched area" can be read as red left showing only | both, major | with only the red counted, the same pair is the single best in 68% of the scenes, by 5 cm² or more; in the others, those with a small red shape, some other pair leaves as little red showing and would fail. **For the user:** "unmatched area (red left showing plus block sticking out)" would settle it |
| "middle on middle" is not where a block matches best | both | corrected above |
| when a block counts as lying on a shape was not said; nor that the way of the spare block counts | A, minor | both said above |
| brushing a block by 5 mm was called equal but cost points; the table of habits did not say that it lists failures only | B, minor | the brush is free; the share of scenes in which each habit is right is listed above |
