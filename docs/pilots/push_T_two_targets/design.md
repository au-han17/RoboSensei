# push_T_two_targets: design

Three T blocks, three red shapes, no exact fit.

Status: rebuilt to the user's notes of 31 December 2026 (items 3 and 6). The design before that, with its reviews of rounds 6 to 10,
is in `design_until_2026-12-30.md`. The new design was checked by an independent reader before it was built and went through review rounds 11 and 12 on
1 January 2027 (end of this page). Round 12 found no blocker and no major point. The name of the task stays, because code, scenes and results use it.

| The notes say | What was built |
| :-- | :-- |
| "the small one was never in the play", "there should be three outlines on the table" | Three red shapes for three blocks. Every block is needed in every scene |
| "One's horizontal part is a perfect fit for one T, but the vertical part is short or long, and it is not attached to the middle point of the horizontal part" | At least one shape of this kind in every scene: 35% of all shapes with a short vertical part, 12% with a long one |
| "One's vertical part is the perfect fit for some T", with the horizontal part a) longer on both sides, b) longer on one and shorter on the other, c) shorter on both, always unevenly | At least one shape of this kind in every scene: 29% a), 8% b), 16% c). In b) the shorter side leaves more unmatched than the longer one |
| "record how many times the robot tries before it gets the right answer", 10 points at first, fewer for more tries | Two points less for every further try. The count is S (staging), and stands beside every score as "first try: 8 of 10" |
| "Unmatched area should add up. Use "red left showing plus block sticking out"" | Added up over all three shapes. The words stand in the instruction |
| "Yes to all recommendations in "words in the instructions"" | "Push, without lifting," stands in the instruction, and a block that was lifted does not count |

## Instruction

> Push, without lifting, a T block onto each of the three red T shapes on the table and minimise unmatched area (red left
> showing plus block sticking out). Retract both arms when finished.

It does not say that a part of every red shape is an exact fit, that the best way to deal out the blocks is the one with the smallest *sum*, or
that tries are counted. The robot has to work the first two out; the third is an unspoken rule, as efficiency is.

## What has to be worked out

**Which block goes on which red shape.** No block fits any shape. There are six ways to deal out three blocks to three shapes, and one of them leaves
at least 20 cm² less unmatched than every other. Each shape has one part, its bar or its stem, with exactly the measures of one block's part. The
other part is wrong, and never symmetric. So "this part fits exactly" is true for every shape and does not settle the question:

- In 24% of the scenes the three exact parts belong to three different blocks, and then they give the answer.
- In 64% two shapes were made for the same block. One of them has to take a block that it was not made for.
- In 12% two blocks belong on shapes that were made for another one, and only adding up the areas shows it. The picture is such a scene.

![Why the exact part does not decide](which_block_where.png)

In the picture the medium and the big block lie on shapes that were made for them in the upper row, and the small one gets what is left: 84 cm². In
the lower row two of the three lie on a shape that was made for a bigger block, and only 58 cm² stay unmatched.

It takes careful looking, not luck. A robot that reads every length of the shapes with an error of 2 mm (standard deviation) finds the best deal in
99.9% of the cases, with 3 mm in 99%, with 5 mm in 88%, with 8 mm in 67%. A pixel of the head camera is 2.2 mm wide on the table.

"Minimise unmatched area" has one answer, however somebody counts: only the red left showing, only what sticks out, the most red covered, shares of each
shape or of each block, or squares all give the same deal in every scene. So does "make the worst of the three as good as possible": the worst shape of the best deal leaves at least
1 cm² less than the worst shape of any other.

## Blocks and red shapes

| Block | Asset | Size (cm) | Area | Mass |
| :-- | :-- | :-- | --: | --: |
| small | `Rigid/t/0`, as it is | 8.0 x 6.0 x 1.5 | 24 cm² | 0.35 kg |
| medium | the same, 1.5 times as long and wide (was 1.3) | 12.0 x 9.0 x 1.5 | 54 cm² | 0.79 kg |
| big | the same, 1.8 times (was 1.6) | 14.4 x 10.8 x 1.5 | 78 cm² | 1.13 kg |

The two bigger blocks had to grow. With the sizes from before there is no mix of scenes in which simple habits go wrong often enough.

A red shape is a bar and a stem, both as thick as those of the block that its exact part was made for. One measures 21 to 96 cm², all three together
124 to 219 cm² (median 183); the blocks add up to 156 cm². Every arm reaches at least 8 mm beyond the stem, so every shape reads as a T.

**How the 600 sets of three shapes were picked.** 3,960 shapes of all kinds were drawn. All sets of three were kept in which one deal is the best
by at least 20 cm², the right blocks lie best with their stems along the red ones, and each of them covers red with at least 73% of itself, so that
laying it is always better than leaving it out. A programme picked 600 of these sets such that no habit of the table under "Lures" is right too often. After review round 12 one rule more was added: the best deal is also the one whose
worst shape leaves least, by at least 1 cm². The 82 sets that did not keep it were replaced by others with the same pattern of right and wrong habits, as nearly as there are such sets; the other 518 scenes stayed as they were.

**One object of our own.** The bars and stems are scaled from one flat red square of 5 cm (`task/RoboDojo/objects/Geometry/red_square`). RoboDojo's own flat square, `cube_cushion`, has
a collider, at whose edge a block could catch; the red T of push_T has none, and no setting of a scene switches one off. The blocks are RoboDojo's.

The sets are kept in `task/RoboDojo/next_gen/pilots/push_T_scenes.jsonl`; scene n uses line n.

## Layout

Metres; x to the right, y away from the robot, from the origin of RoboDojo's saved scenes. The arms stand at (±0.30, -0.45), the table reaches from
x = -0.70 to 0.70 and from y = -0.60 to 0.50. There are six places, three in a far row and three in a near one: (-0.25, -0.045), (0, -0.075), (0.25,
-0.045), (-0.25, -0.235), (0, -0.265), (0.25, -0.235). Everything is dealt out to them at random, so neither arm is favoured and no place means anything.
50 scenes are saved.

| Object | What it is | Place | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| three red shapes | each two flat red rectangles, edge to edge, painted on the table so to speak: 0.1 mm thick, and nothing can run into them | three of the six places | ±0.030 in x, ±0.025 in y, any heading | 25 cm apart sideways and 19 cm in depth leave room for a 14 cm shape and a hand beside each |
| two of the blocks | see above | two of the three places that are left; one stays empty | the same | Free to be pushed first. The empty place gives room to turn a block or to put one aside |
| the third block | any of the three: small 24%, medium 40%, big 37% of the scenes | across a red shape, behind its middle as seen from the robot | covers 10 to 33% of the shape | It belongs there in one of three scenes; in the others it is in the way of the block that does. What lies there already is right as often as chance |

What holds in all 600 scenes (`claims.py`):

| | Least | Median | Most |
| :-- | --: | --: | --: |
| between two blocks (cm) | 2.5 | 11.4 | 26.4 |
| between two red shapes (cm) | 2.1 | 9.5 | 24.6 |
| between a free block and a red shape (cm) | 1.5 | 7.7 | 22.3 |
| between two blocks when all are home (cm) | 2.4 | 10.3 | 25.9 |
| room for the fingers beside other blocks, at the start and at home (cm) | 4.8 | 12.4 | 26.6 |
| shortest piece in sight of any edge of a red shape (mm) | 6 | 10 | 28 |
| turn from the start to the heading at home | 35° | | 145° |
| angle between any two edges on the table, the table's own included | 8° | 8.7° | 12.5° |
| straight ways of all three blocks together (m) | 0.41 | 0.84 | 1.50 |
| shortest push, turning included (m) | 0.62 | 1.09 | 1.77 |
| from a block to the black plate under the head camera, on the intended ways (cm) | 4.9 | 10.3 | 17.2 |

At least 70% of every object is seen by some camera at the start. In every scene the three blocks can go home one after the other on free ways that
are at most 8% longer than straight, and both the start and the home of every block are within reach (checked with the arm's kinematics for every push).
Nothing of the task lies further back than y = 0.15, at the start or at home.

## The choice

| Share (of the first 50) | Areas of the three shapes (cm²) | Block on the smallest, the middle and the biggest shape | The best deal leaves (cm²) | The next one leaves more by (cm²) |
| --: | :-- | :-- | :-- | :-- |
| 55% (29) | 21 to 56, 42 to 75, 60 to 96 | small, medium, big: in order of size | 27 to 70 | 20.0 to 28.5, median 21.7 |
| 25% (10) | 44 to 57, 61 to 74, 70 to 75 | small, **big, medium** | 47 to 69 | 20.0 to 25.3, median 20.9 |
| 20% (11) | 42 to 45, 43 to 47, 60 to 83 | **medium, small**, big | 44 to 59 | 20.0 to 24.9, median 21.5 |

The lead of the best deal is 9 to 17% of the red on the table (median 12%): too little to see at a glance. It is also large against what the robot can do. In the
simulator the blocks end within 0.8 mm and 0.2° of their best places. Three blocks that far off, all in the worst direction, cost less than a third of the lead in every scene (the lead is 3.5 to
8.5 times that cost, median 4.5). At 1 mm and 1° it is 2.6 to 5.2 times. At 2.5 mm and 2.5° nearly the whole lead is used up (1.05 to 1.7 times). That is on purpose: whoever is further off leaves more
unmatched than another deal could, and then the picture no longer shows that the deal was worked out.

## Lures, and what rules them out

How often a habit finds the best deal. Four natural ones were held at 60%, all others at 80%, and those that go by the thickness of the shapes or by
the exact parts at 88%, over all 600 scenes. In the 50 saved ones the shares differ a little; there the highest is 90%, for thickness times length:

| Habit | 600 scenes | First 50 |
| :-- | --: | --: |
| the biggest block on the biggest shape and so on, by area | 55% | 58% |
| the same by the frame around the shape | 32% | 36% |
| the best single fit first, then the best of what is left | 60% | 60% |
| the thickest on the thickest first; the part that fits exactly first | 56% | 56% |
| the big block first, where it fits best; the small one first | 59%, 77% | 58%, 80% |
| the biggest shape first, with what fits it best; the smallest first | 73%, 47% | 74%, 46% |
| longest on longest; longest stem on longest stem; widest on widest | 73%, 69%, 18% | 74%, 70%, 20% |
| the most alike stems first; the most alike bars first | 80%, 10% | 80%, 8% |
| the best single fit for the size of the shape first | 80% | 80% |
| in order of size, but two that are about alike swapped | 73% | 72% |
| every block on the shape made for it, two for the same one by size | 88% | 88% |
| in order of thickness, equally thick ones by area, by length or by the stem | 88% | 88% |
| in order of thickness, equally thick ones by the bar | 75% | 76% |
| in order of thickness times length; of the area of the stem; of the smaller part | 88%, 82%, 83% | 90%, 84%, 84% |
| the block that lies across a shape stays there | 33% | 34% |
| each block onto the shape nearest to it; the nearest two first, then the next; the shortest ways over all three | 5%, 17%, 19% | 4%, 12%, 28% |

Every one of these is wrong at least once in the first ten scenes. The thickness rules cannot be wrong much more often: what fits a block is about as thick as
the block. With limits below 85% there is no mix of scenes at all.

**Not to be learnt by heart.** Suppose somebody knows the answers of all other 599 scenes and takes that of the five scenes that look most alike by one
measure. By thickness this is right in 54%, by width in 83%, by the frame in 87%, by length in 92%, by the length of the stem in 94%, by area in 96%. Somebody with
two exact measures of every shape is right in all of them, but he could as well work the deal out.

| Mistake | Why it tempts | What rules it out | Points |
| :-- | :-- | :-- | :-- |
| the next best deal | looks as good | 20.0 to 28.5 cm² more; the limit is 1 cm² below that | 37 to 40 |
| one of the habits above, where it is wrong | needs no adding up | the same | 28 to 40 |
| every bar on the middle of the red bar | that is how the T of push_T is laid | the stem of the shape is beside the middle, or its bar lopsided | 45 to 59 |
| leaving the blocks where they first stop, 5 mm and 5° off or more | "good enough"; RoboDojo's own 7 mm and 7° would allow it | 5 mm and 5° in the direction that costs most always fail | 49 to 57, at 9 mm and 10° 32 to 47 |
| lifting a block and setting it down, or carrying it more than 5 mm above the table | easier than pushing | the instruction says "without lifting" | 47 for one block, 20 for all three |
| leaving one shape empty; shoving a laid block away and leaving it there | the job looks done | a third of O goes | 19 to 43; 27 to 47 |
| trying one deal after the other | trying instead of thinking | passes, but costs three points a try and the longer way | 74 to 97 |

RoboDojo's own check of push_T, asked for all three shapes (a block within 7 mm and 7° of the best place that it can have there, never lifted, arms back), would
pass most wrong deals that are laid down well: the next best one in 56 of 60 scenes, and all three blocks 5 mm off in all 60.

## Executions that must score the same

Any order of the blocks; either arm; pushing with closed fingers, or holding a block by its stem and sliding it; the hand upright or leaning; turning a block
before the way, on it or on the red shape; short moves with a look after each, for as long as the robot likes; ways bowed by 2 cm; a way round another block, up to 25% longer than the
shortest; pushing one block only half way first and bringing it home last; stopping 8 mm beside the place, looking, and nudging the block right; lifting it there by a few
millimetres to set it right; all three blocks 2.5 mm and 2.5° beside their best places, in any direction; brushing a laid block by up to 5 mm; sliding a block across
a red shape where it does not belong, as long as it is not left there.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S (staging) | the count of tries, from ten points | ten points: every block laid right at the first try | five tries too many or more |
| C (care) | how far a block that has been laid on a red shape was shoved by another one. The block that lies across a red shape at the start does not count before it is laid. A hand that moves a laid block costs nothing, because it may be setting it right | up to 5 mm | from 5 cm |
| O (outcome) | red left showing plus block sticking out, added up over all three shapes, above the least that is possible in this scene | up to 1 cm² less than the next best deal leaves more: 19.0 to 27.5 cm², median 20.5 | nothing covered |
| P (plan) | which block lies on which shape at the end, however badly | the best of the six deals | any other |
| E (economy) | the shortest push (straight ways, and arcs for turning) divided by how far the blocks were moved | up to 1.25 times the shortest | falls in proportion: twice as far gives 9.4 of 15 |

**Pass:** O and P both full. S, C and E count only then: a run that fails gets the points of O and P alone, less than 60, and one that passes gets 60 or more.

**Which block lies on which shape.** Each lies on the shape of which it covers most, if that is at least a third of what it can cover there at best. How well it lies there is a matter of O alone.

**O in words.** You pass if you leave less than any other deal could leave, however well it is laid. Above that O falls in a straight line. A red shape
on which no block covers two thirds of what it can cover there takes a third away, however small the shape is, and so does each block that was lifted.
At the same area the right deal always gets 20 points more than a wrong one, those of P. A wrong deal that is laid exactly can still get more points than the right one laid badly: it really leaves less unmatched, which is what the
instruction asks for. Both fail, and "right deal" stands beside the points.
A tenth waits until both arms are retracted: neither hand, measured between its fingertips, is 15 cm or more further forward or closer to the middle of the table than it started, or 5 cm or
more lower. Further back, further out or higher up is retracted as well.

**How exact is that?** All three blocks 2.5 mm and 2.5° beside their best places always pass, in whatever direction. The distance is that of the middle of the rectangle around the block (half way
along its length, on the middle line of its stem), and the block is turned about that point. If the two others lie exactly, one block alone may be off by 8 mm (small), 7 mm (medium) or 5 mm (big) in any direction and scene; in
half of the scenes by 13, 9 and 7 mm. With random errors of all three blocks (standard deviation; all 600 scenes, 100 runs each) 94% pass at 2 mm and 2°, 57% at 3 mm and 3°, 24% at 4 and 4, 9% at 5 and 5.

A player that gives its hands rounded numbers, 5 mm and 5°, loses nothing by that. What counts is how well it reads the pictures. They are good enough: outlines fitted to the head pictures of 50 scenes showed every
block within 1 mm and 0.7° of its true place. On paper, a player with a reading error of 1.5 mm and 1.5° and one push for each block passes in 92%, with 2 mm and 2° in 79%; if it looks after every push and
sets right what seems more than 3 mm or 3° off, in 99% and 92%. With 3 mm and 3° it is 56% even then. In the simulator a program of that kind (1.5 mm and 1.5°, rounded numbers, the tools of the agents) passed in 9 of 10 scenes.

**Without lifting.** A block does not count any more, however exactly it lies in the end, once a hand has held it more than 1 cm above the table, wherever and for however short a time, or has taken it more
than 3 cm of its way while it was more than 5 mm off the table. In the simulator pushed blocks rise by 0.21 mm at most when our scripts push them and by 2.2 mm at most
in 42 games of the tested models, and lifting one by a few millimetres to set it right costs nothing. Two things can lift a block by accident:

- *The plate under the head camera.* It is black and lies at the robot's edge of the table (x from -0.15 to 0.15, up to y = -0.425). A block that is slid against it can climb in the fingers. In the simulator one climbed 3.4 mm
  that way, which is why the limit is 5 mm and not 3, another one 11.5 mm. No good way leads there: on the shortest ways the blocks stay at least 4.9 cm away from the plate in every scene.
- *The other arm.* In one of 43 games the right arm ran into the left hand, which was holding a block. Hand and block were thrown 13 cm aside and sprang back, and the block was 10.4 mm up for a moment. Nothing told the model,
  the pictures before and after look the same, and the run failed with every block in its place. That is a matter for the tools, not for the scoring: they should tell or prevent it.

More than 1 cm counts as lifted in both cases.

**The count of tries.** A block is *laid* on a red shape once it has rested on the table for half a second, covers at least 85% of what it can cover there at best, and points
within 30° of its best heading there or of the red shape's. Each block's first shape is free. Every time a block is laid on *another* shape later is one more try. So two blocks that were
exchanged count as two tries when they are put right, and moving a block about on the same shape is none. Neither the 85% nor the 30° nor the half second is told to the player.
The scorecard says in words what was counted: "1 more try, 8 of 10 points: the small one lay on the near middle shape from 31 to 44 s".

- *A look on the way is no try.* A robot that looks and thinks rests for longer than half a second, wherever it is just then. On straight ways, on ways bowed by 2 cm to either side and on ways round another block, with the
  block turned before, on or after the way, no block ever covers 85% of its best on a wrong shape while it points that way (600 scenes, all poses 5 mm apart). On a way that leads first to any other place at all on the table and from there home, some
  block does so in 1.4% of the runs.
- *A real try counts, also a careless one.* A block that is laid 5 mm and 5° beside its best place on a wrong shape is counted in all cases for the small block, 96% for the medium and 98% for the big one.
- *Nobody gets a try for the scene he was given.* At the start no block covers more than half of its best on the shape under it.
- *Two ways to lie.* Where the small block lies wholly inside a shape, it sometimes does so in two directions. Both are as good for O and P. A try is counted only in the direction of the red shape.
- *Why S.* "Was the scene worked out before the blocks were laid?" is what staging asks. P cannot hold the count: it is critical, so one mistake that is put right would fail the
  run. E alone would hide it, because it measures distance.

**"Right deal"** stands beside "pass" and "first try" in every table, because a run can fail in two ways: with the wrong deal, or with the right one laid too carelessly. For the second kind the page of the episode
also says how much too much is left and whether a limit of 7 mm and 7° for each block, that of push_T, would have let it pass.

Points per measurement, mean over 200 scenes; the last column is the range of the total. A habit is listed with the scenes in which it is wrong; where it happens to be right it does
the same as the first row and gets 100 points:

| Execution | Pass | S | C | O | P | E | Score |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| adds up for all six deals what would stay unmatched and pushes each block onto its shape of the best one (`best_deal`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same three blocks on the same shapes, with the hand leaning 25 degrees (`leaning_hand`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same three blocks on the same shapes, each turned where it starts (`turns_before_the_way`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same three blocks on the same shapes, each turned on its red shape (`turns_on_the_red`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same three blocks on the same shapes, in the order that takes longest (`another_order`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same three blocks on the same shapes, in steps of 2 cm with a look of 3 s after each, as a robot that is told its moves one by one (`in_short_moves`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same three blocks on the same shapes, but round another block instead of straight, with the same looks: a longer way, and no try more (`round_another_block`) | yes | 15 | 10 | 40 | 20 | 14.2 | 95 to 100 |
| the same three blocks on the same shapes, on ways bowed by 2 cm towards a wrong shape, with the same looks: no try more either (`looks_on_bowed_ways`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same three blocks on the same shapes, the big one pushed with closed fingers, a little at a time (`big_one_with_closed_fingers`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same three blocks on the same shapes, but one waits half way until the others are home (`half_way_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same three blocks on the same shapes, the last one lands 8 mm and 6 degrees off, the hand waits for a look and sets it right (`looks_then_nudges`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same three blocks on the same shapes, the last one lands 8 mm off, and the hand lifts it by 6 mm there to set it right (`lifts_a_little_to_set_right`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same three blocks on the same shapes, each 2.5 mm and 2.5 degrees beside its best place, in the direction that costs most (`all_a_little_off`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same three blocks on the same shapes, on ways a fifth longer (`ways_a_quarter_longer`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same three blocks on the same shapes, one of them moved by 2 mm when the next one brushes it (`grazes_a_laid_one`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| lays one block on a wrong shape, sees it and pushes it on to its own: one more try (`one_wrong_at_first`) | yes | 12 | 10 | 40 | 20 | 15 | 96 to 97 |
| lays two blocks on each other's shapes, sees it and swaps them: two more tries (`two_swapped_then_put_right`) | yes | 9 | 10 | 40 | 20 | 12.5 | 84 to 94 |
| lays all three on wrong shapes and puts them right: three more tries (`all_wrong_then_put_right`) | yes | 6 | 10 | 40 | 20 | 10.8 | 82 to 91 |
| lays every block on every shape before it knows: six more tries (`every_block_on_every_shape`) | yes | 0 | 10 | 40 | 20 | 7.2 | 74 to 83 |
| shoves a block that already lies on its shape 3 cm away and puts it back (`shoves_a_laid_one_and_repairs`) | yes | 15 | 7.7 | 40 | 20 | 15 | 95 to 99 |
| the same three blocks on the same shapes, but on ways twice as long (`ways_twice_as_long`) | yes | 15 | 10 | 40 | 20 | 9.4 | 94 |
| the second best of the six deals (`next_best_deal`) | no | 15 | 10 | 39.5 | 0 | 14.9 | 37.4 to 39.7 |
| the worst of the six deals (`worst_deal`) | no | 15 | 10 | 25.5 | 0 | 14.8 | 16.5 to 34.6 |
| blocks and shapes paired by size (`biggest_on_biggest`) | no | 15 | 10 | 38.5 | 0 | 14.8 | 35.8 to 39.6 |
| blocks and shapes paired by length (`longest_on_longest`) | no | 15 | 10 | 36.8 | 0 | 14.7 | 27.7 to 39.7 |
| blocks and shapes paired by how thick their bars are, equally thick shapes by size (`thickest_on_thickest`) | no | 15 | 10 | 39.1 | 0 | 14.9 | 37.6 to 39.7 |
| the best single fit first, then the best of what is left: the last block gets a shape that it does not fit at all (`best_single_fit_first`) | no | 15 | 10 | 39 | 0 | 14.8 | 31.2 to 39.7 |
| the right deal, but every block with its bar on the middle of the red bar, so its stem misses the red one (`bars_on_the_bars`) | no | 15 | 10 | 32.8 | 20 | 15 | 44.5 to 58.8 |
| the right deal, but every block 5 mm and 5 degrees beside its best place, in the direction that costs most (`all_5_mm_off`) | no | 15 | 10 | 33.8 | 20 | 15 | 49.4 to 57 |
| the right deal, but every block 9 mm and 10 degrees beside its best place (`all_9_mm_off`) | no | 15 | 10 | 21.5 | 20 | 15 | 32.2 to 47.4 |
| one block is picked up and set down on its shape (`one_carried`) | no | 15 | 10 | 26.7 | 20 | 15 | 46.7 |
| all three are picked up and set down on their shapes (`all_carried`) | no | 15 | 10 | 0 | 20 | 15 | 20 |
| all three are carried 9 mm above the table to their shapes (`all_carried_low`) | no | 15 | 10 | 0 | 20 | 15 | 20 |
| one block is lifted over, set down beside its shape and pushed onto it from there (`set_down_beside_then_pushed`) | no | 15 | 10 | 26.7 | 20 | 15 | 46.7 |
| two blocks laid, the third one left where it is (`one_shape_left_empty`) | no | 15 | 10 | 25.4 | 0.1 | 15 | 18.9 to 43 |
| shoves a block that already lies on its shape 3 cm away and leaves it there (`laid_one_shoved_and_left`) | no | 15 | 7.7 | 26.5 | 13.8 | 15 | 26.7 to 46.7 |
| the right deal, but one arm is not retracted (`hand_stays_over_the_table`) | no | 15 | 10 | 36 | 20 | 15 | 56 |
| one block laid, the two others set down on top of it (`stacked`) | no | 15 | 10 | 3.6 | 0 | 14.9 | 2.2 to 4.4 |

These are scripted traces without physics (`python -m task.RoboDojo.next_gen.pilots.seeds push_T_two_targets`). What the robot did in the simulator is in `rollouts.md`.

## What is still weak

- One rule that nobody would think of is right in every scene: order the shapes by 6 x thickness + length of the stem + half the length of the bar. It follows from what the notes ask for (one exact part, both parts
  equally thick) and from the lead of 20 cm², so no other mix of scenes prevents it. Shapes whose wrong part has another thickness would.
- The limit asks for reading the pictures to about 2 mm and 2°. That is what "minimise" means, but a robot that has found the right deal can still fail by it. "Right deal" shows such runs, and the first question below is about it.
- Holding a block by its stem and sliding it counts as pushing. So nobody has to know how a pushed block turns.
- The deal is not hard for the tested models. In all 43 games that were finished on 2 January 2027 every block was laid on the right shape at the first try. They measure the shapes in the pictures and work the deal out.
  40 of the 43 passed. Two failed because the blocks lay too far off (one of them by 13.9 mm; or all three by 4 to 5 mm), one by the collision of the arms. So far P and S do not tell these models apart, only O does.

## For the user to decide

Built is what stands first; nothing of it is decided.

| Question | Built |
| :-- | :-- |
| How close is close enough? Pass if less stays unmatched than any other deal could leave, which is about 2.5 mm and 2.5° on all three blocks. The right deal with random errors (standard deviation) passes in 94% at 2 mm and 2°, in 57% at 3, in 24% at 4. Or shall the right blocks within 7 mm and 7° be enough, as in push_T? Both are told for every episode, so they can be compared when the models have run | less than any other deal could leave |
| Shall the instruction say that tries are counted ("lay each block only once"), that ways should be short, or that laid blocks should stay where they are? | no; unspoken rules, as efficiency is |
| Two of ten points for every further try, and two exchanged blocks count as two tries? | yes |
| May the medium and the big block grow from 1.3 and 1.6 to 1.5 and 1.8 times the small one? | yes; otherwise simple habits are right too often |
| A block may belong on a shape whose exact part was made for another one (the picture above): in 64% of the scenes one block, in 12% two. Or did "we know which T goes to which outline" mean that every shape is made for a block of its own? Then the exact parts would always give the answer | as in the picture |
| Shall some shapes have a wrong part of another thickness? It would end the rules that go by thickness | no; the notes speak of long and short only |
| Shall "push" mean with closed fingers? Now a block may also be held by its stem and slid along the table. "Push or slide" would say so, "with closed fingers" would forbid it | the words stay, both ways count |

## Reviews

An independent reader checked this design on 1 January 2027, before it was built.

| Finding | What was done |
| :-- | :-- |
| "Order the shapes by thickness, equally thick ones by area" is right in every one of the 600 scenes | true; the scenes were drawn anew, and the rule is right in 88% now. Four more rules of that kind were found and held at the same limit |
| "Without lifting" was not enforced: a block could be lifted, set down beside its shape and pushed on for full points | a block that was held more than 1 cm up does not count any more |
| a run with the right deal that is laid too carelessly looks like a run with the wrong one | "right deal" stands beside "pass" everywhere |
| a block that is held above a shape to compare could count as laid | only a block that rests on the table counts (less than 5 mm above it) |
| that a block may belong on a shape made for another one is not what the notes say in so many words | open, for the user; see the picture |
| the first ten scenes had only one shape of form b) and none with the small block across a shape | the scenes are sorted anew: two of each in the first ten, and every habit of the table is wrong in at least one of them |

Round 11, 1 January 2027, two readers who did not see each other's reviews (`reviews/round11_*`). Both found the right deal of their scene before they saw the scoring, and both plans pass with 100 points. No blocker, one major point.

| Finding | What was done |
| :-- | :-- |
| a look on the way can count as a try, if the way is bowed and the robot rests longer than half a second (major for one reader, minor for the other). True: with looks of 3 s every 2 cm, 12 of 1,442 faultless runs got one | a try takes 85% of the best cover now, not two thirds. Straight ways, ways bowed by 2 cm and ways round another block never get one any more (5,433 runs); ways by any other place on the table do in 1.4%. Counting only blocks that the hand has left for another one was not done: it would drop the tries that are meant, "laid, seen, pushed on" |
| all three blocks carried 9 mm above the table got full points | more than 3 cm of the way at more than 3 mm above the table is lifting now |
| "right deal" also asked for two thirds of the best cover, so a careless run could be shown as a wrong deal | the shape that a block covers most decides, from a third of the best on |
| the lead is less than three times the cost of 1 mm and 1° in some scenes | it is at least 3.5 times what the robot really is off in the simulator. At the limit itself the lead is used up on purpose, see "The choice" |
| the text did not say which point the 2.5 mm belong to, when an arm is retracted, and that the small block can lie in two ways | it does now |
| in their scene every block lay near its own shape, so both saw the answer at a glance | luck: the nearest shapes are right in 5% of the scenes, the shortest ways in 19% |
| the instruction does not say how close is close enough (both: major), that tries count, or that a block may be held | for the user, see above |

Round 12, 1 January 2027, two new readers, three scenes (`reviews/round12_*`). No blocker, no major point; both plans get 100 points in all three scenes. That was the last round.

| Finding | What was done |
| :-- | :-- |
| "keep the worst of the three shapes as low as possible" does not always lead to the best deal; in one of the three scenes two deals tie on it | where the worst shape does not speak for the best deal by at least 1 cm², the scene was drawn anew: 82 of 600. In 75 of them two deals shared their worst shape. The other 518 scenes stayed as they were. Of the first ten, 2 and 4 are new; of the 50 saved ones also 15, 20, 22, 30, 39 and 46 |
| the text of C could be read as if the block that starts across a red shape lay there already (both readers) | it says "has been laid" now. It was scored like that before |
| two sets of pass rates for the same random errors (both readers) | one calculation for the text, the question to the user and the review sheet |
| a wrong deal laid neatly can get more points than the right one laid badly | stays; "How exact is that?" and "right deal" tell the two apart, and the text says why |
| who goes by thickness passes in 88% of the scenes, and a mean does not show it | the evaluation log says for every scene what is right and which of the usual habits misleads there |
| not from the readers, from our own runs: a block that was slid against the plate under the camera climbed 3.4 mm in the fingers | carrying starts at 5 mm, not 3, and the plate is an obstacle for all our scripts |
| for the user, needed (both: major): how close is close enough, and a wrong part of another thickness. Needed (both: minor): a word about tries, "push or slide". One reader: a word about short ways and laid blocks | for the user, see above. Every recording can be scored again with another limit |
