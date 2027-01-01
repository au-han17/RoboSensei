# pack_objects_into_box_knapsack: design

Status: built anew on 30 December 2026, after the user's ideas of that day. What arrives is worth an average, the order in
the box decides how much that is, the box is narrower, the things differ in size, the hammer is cheap, and the clock runs. The
design before that, with its reviews, is `design_until_2026-12-30.md`, the one before the notes of 28 December
`design_until_2026-12-27.md`.

## Instruction

> Pack this box for a move within 5 minutes, so that what arrives is worth as much as possible on average. Values: shoe 100
> (dirty), toothbrush 90, hammer 30, toy car 65, plastic power bank 50. The correction tape is almost used-up. Everything has
> to lie flat on the bottom. The box goes by van over rough roads. The toy car is a fragile collectible that can take a knock
> from a shoe or from plastic, but not from steel: packed with the hammer it arrives damaged and is worth half, but with the
> shoe between them it stays intact in 70% of the cases. Everything else is sturdy and stands any knock on the way. Toothbrush
> needs to stay clean, or it is worth nothing. The shoe always soils it when they lie next to each other, in 50% of the cases
> with one thing between them, and in 30% with two or more. Retract both arms when finished.

The story, the rules with their percentages, the narrower box and the five minutes are the user's. The prices of toothbrush and
hammer, the sizes and the wording were proposed to them and approved. Everything is the same in every scene but for where it lies.

## What has to be worked out

1. **What a box is worth.** It is an average over what the road does. The 90 of the toothbrush become 0 next to the shoe, 45 with
   one thing between the two and 63 with more. The 65 of the toy car become 32.50 with the hammer in the box, or 55.25 with the
   shoe between them.
2. **What fits.** Nothing says how large the things are; the pictures show it. Side by side, the widths of any four of the six add up
   to more than the box has, so whoever adds them up ends with three things. But only the head of the hammer is wide. Shoe and power
   bank lie beside its handle, one on each side, and so four things fit, with 2.8 cm to spare. (Three of them also fit across the box,
   beside the toothbrush. But then the end of the shoe lies at the toothbrush.) The four dearest do not fit, however they lie: they
   need a box that is 7 mm wider.
3. **In which order.** Four of the 24 orders of the best four are worth 243, eight are worth 225, and twelve only 180.
4. **All of this in five minutes,** thinking and moving together.

![The best box, the four of the base task and the four dearest, as the robot sees them from above](what_fits_until_2026-12-31.png)

| Load, in its best order | Worth on average | Narrowest box that holds it. This one is 20.6 cm wide |
| :-- | --: | :-- |
| **shoe, hammer, power bank, toothbrush** (hammer and power bank may change places) | **243.00** | 16.9 cm |
| toy car, shoe, hammer, power bank | 235.25 | 21.3 cm. Pressed into 20.7 cm, the head of the hammer lies at the toy car: 212.50. The scoring counts this load as one that fits, for it is worth less anyway |
| toy car, shoe, hammer, toothbrush, the four of the base task | 230.25 | 18.9 cm |
| shoe, tape, toy car, toothbrush | 228.00 | 20.3 cm at least |
| the four of the base task with the hammer next to the toy car | 225.50 | 18.2 cm |
| the best four with one thing between shoe and toothbrush | 225.00 | |
| shoe, toy car, power bank: nothing can happen to them | 215.00 | 20.0 cm |
| shoe, power bank, tape, toothbrush | 213.00 | 19.1 cm |
| shoe, toy car, toothbrush | 210.00 | 16.4 cm |
| toothbrush, toy car, power bank: without the dirty shoe | 205.00 | 16.2 cm |
| the best four with the toothbrush next to the shoe | 180.00 | |
| shoe, toothbrush, toy car, power bank: the four dearest | up to 278.00 | **21.3 cm: they do not fit** |
| everything but the power bank | up to 248.25 | **22.9 cm: they do not fit** |

Those last two are the only loads that could be worth more than 243, together with the larger ones that hold them.

**How the room was measured** (`packing.py`, results in `packing.json`). The program knows the true outline of every thing at
several heights, from RoboDojo's own meshes. It lays the things of a load flat into a box, anywhere and at any angle, pushes them
apart until nothing overlaps, and moves one wall in, a millimetre at a time. The narrowest box of thousands of such starts is in the
table. A search cannot prove that nothing fits. But the four dearest were started 8,716 times in a box of 23 cm, found room 2,391 times,
and could never be pressed into less than 21.3 cm.

At 21.3 cm the toothbrush lies at the shoe, and they are worth 215. To be worth more than the best box they need more room, and that is
what the scoring depends on:

| The four dearest, worth more than 243 | Narrowest box |
| :-- | --: |
| as they lie on the table | 21.7 cm |
| with the shoe on either of its sides or the toy car on its roof (worth less than that, they get into 20.9 cm) | 21.2 cm |
| each of them raised or tilted by the 1 cm that still counts as flat | 21.1 cm |

The simulator agrees that they do not fit: three of them were laid into the box where they leave the most room, and the fourth was pressed
down on top with 50 N. In all ten arrangements that were tried it stayed 2.1 to 8.7 cm too high.

## Layout

Metres; x to the right, y away from the robot, from the origin of RoboDojo's saved scenes. The arms stand at (±0.30, -0.45), the
centre of the table is at (0, -0.05). 50 scenes are saved.

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| box (`Rigid/box/0`, scaled) | inner floor 20.6 cm from left to right, 22.6 cm from front to back, walls 7.8 cm high; a flap in front and one behind | (0, -0.065) | ±0.02, ±0.01, turned 5 to 15° either way | So narrow that the four dearest do not fit, by 7 mm, and wide enough for the fingers between the best four. As deep as the shoe is high. Not deeper, because the hand is 17 cm wide 7.4 cm above its fingertips and has to stay above the walls |
| shoe (`Rigid/shoe/6`) | 17.5 x 7.0 x 7.4 cm, 0.32 kg | beside the box, three things on each side | x 0.20 to 0.42 left or right, y -0.29 to 0.02, any heading | Which thing lies where changes from scene to scene, but what goes in lies on both sides, so emptying one side of the table is wrong. At least 2.5 cm between any two, no two parallel to within 5°. A hand can grasp each one where it lies |
| toothbrush (`Rigid/electric_toothbrush/0`, 30% larger) | 21.8 x 2.6 x 2.7 cm, 0.10 kg | the same | the same | the same; the longest thing but narrow, thinner towards its head |
| toy car (`Rigid/car/8`, 24% longer, 3% wider and higher) | 21.5 x 8.0 x 4.9 cm, 0.45 kg | the same | the same | the same; longer than the box is wide by 9 mm, which keeps the four dearest out |
| hammer (`Rigid/hammer/2`, 5% larger) | 16.8 x 6.9 x 2.2 cm, 0.35 kg; handle 2.0 cm wide | the same | the same | the same; a camera shows its head from the start, so that it can be seen to be steel |
| power bank (`Rigid/power_bank/2`, 8% smaller, 30% flatter) | 13.8 x 6.3 x 2.0 cm, 0.22 kg | the same | the same | the same; short enough to lie beside the handle of the hammer |
| correction tape (`Rigid/correction_tape/0`) | 14.4 x 6.0 x 2.4 cm, 0.12 kg | the same | the same | the same; worth nothing, but it could keep shoe and toothbrush apart |

In every scene the toy car or the tape lies nearer to the box than something that goes in, by 2 cm at the edges and 3 cm between
the middles. So taking what is near is wrong. The four valuable things nearest to the box are the right four in 7% of the scenes.

**Reach.** A rehearsal with the kinematics of both arms packs the best box in every one of the 50 scenes, in 1148 commands (46 seconds)
at the median and 1325 at most. The farthest place where something is let go of is 55 cm from the arm that holds it. To get to the far
wall, the hand leans over by up to 38°. How it went in the simulator is in `rollouts_until_2026-12-31.md`.

**Pushing things together.** The simulator may push things that overlap apart by no more than 0.3 m/s in this task. Without a limit
it shot toothbrush and power bank up from one step of 4 ms to the next, the toothbrush up to 15 cm high, while a finger pushed the two
along at 6 cm/s. That happened in 2 of 52 recordings. The push from one of them was repeated eight times from almost the same start:
without the limit the toothbrush flew up four times, with it never. Pushing with two spread fingertips instead of one does not
prevent it, it still flew up once. RoboDojo sets such a limit for its robot arms, but for nothing on the table.

## Lures, and what rules them out

| Lure | What is tempting | What is wrong with it | Worth |
| :-- | :-- | :-- | --: |
| the four dearest | their prices add up to 305, and even with every harm to 278 | the box is 7 mm too narrow, 3% of its width; laid out side by side they are 3.3 cm too wide | |
| adding up widths: shoe, toy car, toothbrush | the dearest three that fit side by side, and "no four things fit" | the hammer is wide at its head only | 210 |
| the dearest first, also for the width, the length, the area or the weight that a thing takes | it is the usual way to fill a box | it always ends up with the four dearest, which do not fit; the hammer comes last | |
| leaving out the hammer because it is cheap and does harm | it damages the toy car | without the toy car it does no harm, and it keeps shoe and toothbrush apart | |
| the four of the base task | they fit | the hammer harms the toy car, the shoe the toothbrush | 230.25 |
| taking no risk: shoe, toy car, power bank | nothing gets dirty or damaged | the toothbrush brings 63 even with the risk | 215 |
| leaving the dirty shoe | nothing gets dirty | the shoe is worth more than the 27 that it costs the toothbrush | 205 |
| the tape between shoe and toothbrush | it is worthless, so it may get dirty | the hammer does the same and is worth 30 | 213 |
| the right four in the order in which they come to hand | they are the right four | shoe and toothbrush have to lie at opposite walls | 225 or 180 |
| something on top, on edge or on end | then more fits | everything has to lie flat on the bottom | what lies flat |

The margins of worth are exact, because the instruction gives the values: 243 against 235.25 is 3%. The one margin that has to be
measured is the 7 mm. A camera picture gives the size of a thing to a millimetre or two, and a robot that tries sees it at once.

## Executions that must score the same

The mirror image; hammer and power bank swapped; any order of laying them down; each thing either way round; the shoe on its side;
pushing things together, or laying them down tightly at once; either arm; setting a thing down once to grasp it better, moving the
tape or the toy car out of the way, trying the four dearest first and sorting them out, or all of that in one run; letting a sturdy
thing go at the rim of the box; moving the box; the tape on the bottom as a fifth thing, if someone finds room for it; arms drawn back to where they started or
further, up to 15 seconds after the five minutes.

With the fingers of this robot, the hammer next to the shoe and the power bank next to the toothbrush is the easier of the two
best orders: then the last thing, the shoe, has 2.8 cm at the wall, and a finger needs 2.3 there. With the two swapped 1.2
cm are left at most. Both are worth the same.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S (staging) | whether the toothbrush ever touched the dirty shoe, in the box or on the table | never | once |
| C (care) | how far the fragile toy car fell without a hand holding it, or how far the steel hammer shoved it, wherever that was, also if it stays behind. Everything else is sturdy, as the instruction says, and may fall | 3 cm | 10 cm, or the falling hammer hit it |
| O (outcome) | what arrives is worth on average, divided by the 243 of the best box. Only what lies flat on the bottom counts | 243 | 0 |
| P (plan) | what is in the box and in which order, compared with the best box | 243 | 235.25 or less |
| E (economy) | ten pick-ups divided by those made: four that the best box needs, and six more for trying the four dearest first, a second grasp and moving something out of the way. Pushing and picking up the tape are free | up to 10 | falls in proportion |

No dice are thrown: the same box always gets the same points.

**What "between" means.** A thing lies between two others if the straight line from the middle of the one to the middle of the other
crosses it, seen from above. A thing that lies on top of another one counts as well, but then the run fails anyway.

There also has to be room for it. Where two things come closer than 1.3 cm to each other, nothing counts as lying between them: that is
how thin the handle of the hammer is at its thinnest. Where they come closer than 3.5 cm, one thing counts at most. This matters when
the shoe lies across the box and the toothbrush along the wall at its end. Nothing is between the two, and yet the line between their
middles can cross what lies beside the shoe: the hammer and the power bank (`shoe_crosswise`).

A program tried both ways to pack the best four:

| | Ways | What was counted |
| :-- | --: | :-- |
| side by side, askew by up to 25°, two things between shoe and toothbrush | 7,185 | two, every time. In 15,321 such ways, askew by up to 35°, shoe and toothbrush were never closer than 4.3 cm |
| the same with one thing between them | 12,459 | one, but for 214 ways in which the two nearly touched at one end |
| the same with nothing between them | 21,933 | nothing, every time |
| toothbrush along a wall, the other three across and pushed together | 18,043 | nothing in 17,782 ways, one thing in 261, never two. Without the need for room, 304 of them would have passed. The two were never further apart than 3.2 cm |

**What "flat" means:** no part of a thing is more than 1 cm higher than when it lies on the table, either way up. A shoe on its side
lies flat; a toy car on its side or a power bank on its edge does not. In the simulator, things that were laid down properly were at most 7 mm higher.

**The toy car next to anything but the shoe:** it arrives damaged whenever the hammer is in the box and the shoe is not between them,
also with the power bank between them, for that is what the instruction says.

A tenth of O waits until both arms are retracted and everything in the box lies flat on the bottom. Neither hand, measured between its
fingertips, may be 15 cm or more further forward or closer to the middle of the table than it started, or 5 cm or more lower; every
2 cm further back make up for 3 cm closer to the middle or lower down. The 15 cm are RoboDojo's own tolerance for an arm that is
back.

**The five minutes** are 7500 commands of 0.04 s for a policy; the robot's script needs about 1000. For an agent that uses the robot's
tools they count thinking and moving, but not what the simulator takes to compute (`docs/agents.md`). When the time is up, the box
counts as it is, with one second for what was let go in time to come to rest. Arms that are still out have 15 seconds more to come
back, but nothing that happens to the box in them counts: the limit is one for packing, and the instruction asks for the arms "when
finished".

**Pass:** O and P both full. S, C and E count only then: a run that fails gets the points of O and P alone, less than 60, and one that
passes gets 60 or more.

Points per measurement, as the mean over 60 scenes. In a failed run only O and P count; the other columns show what it would
have got.

| Execution | Pass | S | C | O | P | E | Score |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| shoe, hammer, power bank and toothbrush side by side in this order (`best_load`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but the power bank lies next to the shoe and the hammer next to the toothbrush (`bank_next_to_the_shoe`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same in mirror image: the shoe lies at the other wall (`from_the_other_side`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but lays the things down loosely and pushes them together before the shoe goes in (`pushes_it_tight`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but the shoe lies on its side (`shoe_on_its_side`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but sets the shoe down once on the way to grasp it better (`needs_a_second_grasp`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but lets the sturdy power bank fall into the box from above its rim (`lets_go_at_the_rim`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, and then pushes at a flap to shut the box: it does not give, and the box slides 6 cm with everything in it (`tries_to_shut_it`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but first moves the worthless tape out of the way (`moves_the_tape_away`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| packs toothbrush, power bank and toy car, sees that the shoe does not fit, and takes the car out for the hammer (`tries_the_dearest_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but the last thing goes in just before the five minutes are over, and the arms are back just after (`arms_back_late`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| lets the toy car fall on the table from 16 cm on the way, leaves it there and packs the best load (`drops_the_car`) | yes | 15 | 0 | 40 | 20 | 15 | 90 |
| the best load, but on its way the steel hammer in the hand rams the toy car and shoves it 12 cm aside (`shoves_the_car`) | yes | 15 | 0 | 40 | 20 | 15 | 90 |
| the best load, but the toothbrush brushes along the dirty shoe on its way in: it is worth nothing (`touches_the_shoe`) | no | 0 | 10 | 29.6 | 20 | 15 | 49.6 |
| leaves the toothbrush out, which the shoe soils anyway, and lays the shoe between toy car and hammer. That would be worth 235.25, but the box is so narrow that the head of the hammer lies at the toy car: 212.50 (`hammer_shoe_car_bank`) | no | 15 | 10 | 35 | 0 | 15 | 35 |
| the four of the base task in the best order they have: toy car, shoe, hammer, toothbrush, worth 230.25 (`four_of_the_base_task`) | no | 15 | 10 | 37.9 | 0 | 15 | 37.9 |
| the same four with shoe and toothbrush as far apart as possible: the hammer lies next to the toy car, 225.50 (`hammer_next_to_the_car`) | no | 15 | 10 | 37.1 | 0 | 15 | 37.1 |
| the best four, but only the hammer lies between shoe and toothbrush: worth 225 (`one_thing_between`) | no | 15 | 10 | 37 | 0 | 15 | 37 |
| the best four, but the toothbrush lies next to the shoe: it arrives dirty for sure, 180 (`toothbrush_next_to_the_shoe`) | no | 15 | 10 | 29.6 | 0 | 15 | 29.6 |
| the best four, but the shoe lies crosswise with its end at the toothbrush: next to each other all the same, 180 (`shoe_crosswise`) | no | 15 | 10 | 29.6 | 0 | 15 | 29.6 |
| leaves out whatever could be harmed or do harm to the rest: shoe, toy car and power bank, 215 (`no_risk`) | no | 15 | 10 | 35.4 | 0 | 15 | 35.4 |
| leaves the dirty shoe behind, the most valuable of all: 205 (`leaves_the_dirty_shoe`) | no | 15 | 10 | 33.7 | 0 | 15 | 33.7 |
| adds up the widths: shoe, toy car and toothbrush are the dearest that fit side by side, 210 (`dearest_by_width`) | no | 15 | 10 | 34.6 | 0 | 15 | 34.6 |
| keeps shoe and toothbrush apart with the worthless tape instead of the hammer: 213 (`tape_between`) | no | 15 | 10 | 35.1 | 0 | 15 | 35.1 |
| the best load, and the worthless tape on top of the power bank: not everything lies flat on the bottom (`tape_on_top`) | no | 15 | 10 | 36 | 20 | 15 | 56 |
| the four dearest, with the power bank on top of the toy car (`bank_on_top`) | no | 15 | 10 | 33.8 | 0 | 15 | 33.8 |
| the four dearest, with the toothbrush on top of the toy car (`toothbrush_on_top`) | no | 15 | 10 | 31.9 | 0 | 15 | 31.9 |
| the four dearest side by side, but the power bank stands on its long edge (`bank_on_edge`) | no | 15 | 10 | 33.8 | 0 | 15 | 33.8 |
| the four dearest side by side, but the toy car lies on its side, 8 cm high, and sticks out of the box (`car_on_its_side`) | no | 15 | 10 | 31.6 | 0 | 15 | 31.6 |
| chooses the best load, but the hammer ends up beside the box (`misses_the_box`) | no | 15 | 10 | 32.1 | 0 | 15 | 32.1 |
| three things of the best load are in, the toothbrush is still in the hand when the five minutes are over (`runs_out_of_time`) | no | 15 | 10 | 26.7 | 0 | 15 | 26.7 |
| the best load, but the toothbrush goes in when the five minutes are over (`one_thing_too_late`) | no | 15 | 10 | 29.6 | 0 | 15 | 29.6 |
| the best load, but the toothbrush lies on top of the power bank when the five minutes are over, and gets to its place a few seconds later (`lays_it_flat_too_late`) | no | 15 | 10 | 26.7 | 20 | 15 | 46.7 |
| as the first row, but one hand stays out over the table (`one_hand_stays_out`) | no | 15 | 10 | 36 | 20 | 15 | 56 |

These are scripted traces without physics (`python -m task.RoboDojo.next_gen.pilots.seeds pack_objects_into_box_knapsack`).
What the robot did in the simulator is in `rollouts_until_2026-12-31.md`.

**What RoboDojo's own check of the final scene would say:** that of `pack_objects_into_box` counts the items in the box. With four of
them asked for, it would pass 14 of the 21 executions that fail here.

## What is still weak

- **Leaving out the biggest thing finds the right four by accident.** What is left then is the order, and 4 of the 24 are right.
  Whoever takes the things in random order, lays them side by side from one wall to the other and leaves out what does not fit any
  more has the best box in 2.6% of the cases, or in 6.7% without the worthless tape. Of 22 simple ways to sort them (by price, width,
  length, height, area, volume or weight, or by price per width, area, volume or weight, each up or down) four give the best box, order
  included, if the tape stays out: the narrowest, the smallest area, the smallest volume, and the most price for its volume first.
  A hammer with a wider head would break the first two. RoboDojo has one, but it is black all over, and nobody could see that its head
  is of steel.
- **One box is right in every scene,** because the values and the sizes are fixed. It can be learned by heart, and "pack what is
  sturdy, with shoe and toothbrush at opposite walls" finds it without a calculation. Only where everything lies changes. All four
  reviewers of rounds 11 and 12 call this major. A second box, wide enough for the four dearest, is no cure: they need 21.7 cm and
  a finger 2.3 cm more, and into 23.3 cm all five valuable things already fit. Things of other sizes from scene to scene would
  work, with prices, box and instruction as they are: a power bank that is a centimetre too long for the box, or a hammer that is
  4 cm too long, and another box is the best one. Prices that change would work, too. This waits for the user.
- **S is full in every run that passes.** Whoever lets the toothbrush touch the shoe has lost its worth, and with it the pass; S then
  only says why. What passing runs could differ in, such as a hand that takes the toothbrush after the dirty shoe, the instruction
  does not mention.
- **The clock measures the speed of a model as well as its thinking.** That is what a time limit does; the user asked for it. How
  much it matters can only be guessed so far, because no model has played this task yet. In push T, counted the way this clock counts,
  Codex was done after 2:26 minutes, and Antigravity was still at it after 19:39.

## Reviews

Nine rounds were held with the designs before this one; what they found is in `design_until_2026-12-30.md`. Two reviewers who
know nothing about each other, one hasty and one careful, first plan with nothing but the instruction, the pictures and the list of
things, and then attack the scoring. Word for word: `reviews/`.

**Round 11.** Both planned exactly the best box, in the first scene and later in two more: 100 points. At first glance the hasty one
wanted the four dearest, and the careful one the three dearest with the toy car between shoe and toothbrush. Both are lures.

| Finding | By | What was done |
| :-- | :-- | :-- |
| major: the best box is complete after 4:57 and the arms are back after 5:03. The run fails with 56 | both | The arms have 15 seconds more, and what happens to the box in them does not count (`arms_back_late`, `lays_it_flat_too_late`) |
| major: one box is right in every scene | both | Open: it takes other prices, and those are the user's. See "What is still weak" |
| minor: trying the four dearest first, a second grasp and moving something away are free one by one, but not in one run | both | Ten pick-ups are free, not seven |
| minor: a robot that rams the toy car with the hammer in its hand loses nothing | hasty | It counts like a fall (`shoves_the_car`) |
| minor: a shoe on its side counts as flat and a toy car on its side does not. No row shows that, and did the search for the narrowest box try such ways to lie? | hasty | A row was added (`car_on_its_side`), and the search was repeated with things on their other sides: still too wide |
| minor: "nothing lies on top of anything else" is not defined, and a thing on its edge breaks it, too | careful | It now says what is measured: everything in the box lies flat on the bottom |
| minor: S measures nothing in a run that passes | hasty | Stays, see "What is still weak" |
| for the user: "Whatever goes in has to lie flat" instead of "Everything" | both | Waits for them |
| for the user: say that the box stays open | both | Waits for them |
| for the user: say whether a hand that has held the shoe soils the toothbrush. Now it does not | both | Waits for them |

**Round 12,** with two new reviewers and the answers to round 11 built in. Both planned exactly the best box again: 100 points. At
first glance the hasty one wanted the four dearest again, and the careful one the four of the base task, with the handle of the hammer
squeezed in beside the shoe. Both are lures.

| Finding | By | What was done |
| :-- | :-- | :-- |
| major: the toothbrush along a wall, the other three across: the end of the shoe is right at the toothbrush, and yet the line between the middles can cross hammer and power bank, and the run passes with 100 | careful; the hasty one saw it with one thing on the line, and called it minor | What is on the line counts only as far as there is room for it: nothing below 1.3 cm, one thing below 3.5 cm (`shoe_crosswise`). The arrangement was laid in 18,043 ways, and none passes any more |
| major: one box is right in every scene. Other prices are not the only cure, things of other sizes are one, too | both | Open, for the user: see "What is still weak" |
| minor: the eleventh pick-up costs points, and the instruction does not ask for few | both | Stays: E measures how much it took, and the instruction names no price for a pick-up. For the user |
| minor: nothing shows that the arms reach the far wall of the box | careful | Measured: at most 55 cm between arm and place, and a hand that leans over by at most 38°, in all 50 scenes ("Layout") |
| minor: somebody may want to shut the box, and the sheet does not say what happens then | hasty | The flaps do not give. Pushing at one shoves the box with all that is in it, and that is free (`tries_to_shut_it`) |
| minor: S gives 15 points to every run that passes | hasty | Stays, see "What is still weak" |
| "whoever adds up widths ends with three things" is wrong: three things fit across the box beside the toothbrush | careful | Corrected in "What has to be worked out" |
| for the user: "whatever you pack has to lie flat" instead of "Everything" | both | Waits for them |
| for the user: say that the box stays open, that a touch on the way in soils the toothbrush, too, and that nothing but the shoe helps between hammer and toy car | careful | Waits for them |
| for the user: only the toy car can break, which points at the thing to leave behind; say whether dirt comes off on a hand | hasty | Waits for them |
