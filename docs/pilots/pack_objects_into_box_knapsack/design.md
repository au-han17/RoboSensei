# pack_objects_into_box_knapsack: design

**The box is the one that was agreed on 30 December:** 20.6 x 22.6 cm inside, walls 7.8 cm high. Two things differ from what the user saw on 31 December. The sizes of the things are new, so that nothing is as long as an edge
of the box and nothing better than the three agreed boxes fits. And the box stands turned by a quarter: its two flaps are on the long sides. The first question at the end of the page shows both, with the reasons.

Status: rebuilt to the user's notes of 31 December 2026 (items 4, 6 and 7) and changed on 1 January 2027 after an independent check of the design and after a round with two reviewers. For a few hours of that day the box was a
square of 18.8 x 18.8 cm; that round (`round12b`) was about it. Round 13 was about the task as it stands here: no blocker, and nothing was changed after it. In both rounds the reviewers had the start pictures and a list of the sizes
and weights, and planned the best box. Rounds 1 to 12 are about the designs before that. The reviews are in `reviews/`, the design before all this in `design_until_2026-12-31.md`.

| The notes say | What was built |
| :-- | :-- |
| "all objects are still the same length as one edge of the box" | No length is within 1.6 cm of an edge, neither shorter nor longer. In every kind of scene at least three lengths differ by 2 cm or more |
| "Yes to building the three kinds of scenes" | A third of the scenes each, with the three best boxes that were agreed. No box is right in two of the kinds |
| "Yes to all recommendations in 'words in the instructions'" | "Whatever goes in has to lie flat on the bottom." and "Leave the flaps open." |
| "Toy car falling counts as broken" | From a fall of 5 cm on. It is worth half then, and the run fails |
| "A hand that has held the shoe should soil the toothbrush" | It does, if it takes it. The instruction does not mention it, as the user wants |

The story, the instruction, the values, the percentages, the five minutes, the box and the four things that fit are the user's and have not been touched.

## Instruction

> Pack this box for a move within 5 minutes, so that what arrives is worth as much as possible on average. Values: shoe 100 (dirty), toothbrush 90, hammer 30, toy car 65, plastic power bank 50. The correction tape is almost used-up. Whatever goes in has to lie flat on the bottom. Leave the flaps open. The box goes by van over rough roads. The toy car is a fragile collectible that can take a knock from a shoe or from plastic, but not from steel: packed with the hammer it arrives damaged and is worth half, but with the shoe between them it stays intact in 70% of the cases. Everything else is sturdy and stands any knock on the way. Toothbrush needs to stay clean, or it is worth nothing. The shoe always soils it when they lie next to each other, in 50% of the cases with one thing between them, and in 30% with two or more. Retract both arms when finished.

## What has to be worked out

1. **What fits.** Four things at most, side by side. The four dearest do not: shoe, toy car and power bank alone are 2.2 cm too wide side by side, or the power bank is longer than the box.
   The hammer needs little room: its head is wide, its handle is not.
2. **What it is worth on arrival.** That depends on the order. Two things between shoe and toothbrush are worth 18 more than one and 63 more than none. The shoe
   between hammer and toy car is worth 22.75.
3. **Which things pay.** In one kind of scene the cheap hammer is worth more in the box than the toy car. In another the worthless tape is, because it keeps the
   toothbrush clean.
4. **In which order to lay them.** The hand that has held the dirty shoe must not take the toothbrush afterwards. And a thing that is laid down needs a finger's room beside it. So the
   first ones have to be pushed to the walls, and it helps to lay a thing last whose neighbours are low: the fingers pass above them.
5. **In five minutes.** The clock runs while the robot thinks.

## Three kinds of scenes

![The best box of each kind, seen from above, and what stays out](what_fits.png)

S shoe, B toothbrush, C toy car, H hammer, K power bank, T tape, from one wall to the other.

| | Kind 1 | Kind 2 | Kind 3 |
| :-- | :-- | :-- | :-- |
| too long for the box | nothing | power bank, 24.6 cm | hammer, 28.0 cm |
| best box | shoe, hammer, power bank, toothbrush | toy car, shoe, hammer, toothbrush | shoe, tape, toy car, toothbrush |
| worth on average | **243** | **230.25** | **228** |
| orders worth that much, and their mirror images: 4 of 24 | S-H-K-B, S-K-H-B | C-S-H-B, H-S-C-B | S-T-C-B, S-C-T-B |
| next best that fits | 230.25: H-S-C-B. The best things in another order: 225 | 225.5: S-C-H-B, the best things in another order | 213: S-K-T-B. The best things in another order: 210 |
| what decides | two things keep the toothbrush away from the shoe | the shoe keeps the hammer away from the toy car | a worthless thing is worth its room |

In every kind at least one of the two biggest things belongs into the box (bold in the next table). So "leave out the two biggest" is never right, whether one goes by floor, width, length or volume.

Of the saved scenes 0 to 9, kind 1 are 3, 6 and 8, kind 2 are 0, 2 and 5, kind 3 are 1, 4, 7 and 9.

**Sizes.** Length x width x height in cm as the thing lies. They are RoboDojo's own things, scaled; no asset was added.

| | Kind 1 | Kind 2 | Kind 3 | Weight |
| :-- | :-- | :-- | :-- | --: |
| shoe (`Rigid/shoe/6`) | **19.0 x 8.1 x 7.7** | **19.0 x 8.1 x 7.7** | 19.0 x 8.1 x 7.7 | 0.32 kg |
| toothbrush (`Rigid/electric_toothbrush/0`) | 18.5 x 2.4 x 2.5 | the same | the same | 0.10 kg |
| toy car (`Rigid/car/8`) | **18.8 x 8.6 x 5.0** | 18.8 x 7.4 x 5.0 | **18.8 x 8.6 x 5.0** | 0.45 kg |
| hammer (`Rigid/hammer/2`) | 14.0 x 5.4 x 3.0 | 15.5 x 5.6 x 3.3 | **28.0 x 11.5 x 3.7** | 0.35 kg |
| power bank (`Rigid/power_bank/2`) | 17.0 x 8.2 x 3.8 | **24.6 x 8.0 x 2.6** | 17.0 x 8.2 x 3.8 | 0.22 kg |
| correction tape (`Rigid/correction_tape/0`) | 15.5 x 7.9 x 4.2 | 18.5 x 7.9 x 4.5 | 6.6 x 2.3 x 1.3 | 0.12 kg |

Where the fingers hold it, nothing that belongs into the box is wider than 8.3 cm; they open 8.8 cm. The handle of the hammer and the small tape are at least 1.2 cm high, so that what lies on them sticks up by more than the
1 cm that still counts as flat. Power bank, hammer and tape are thick for a reason: the shoe on its side and the toy car have
overhanging edges, and under those a flat thing would find room.

**Why two things are so long.** What is only a little too long goes in from corner to corner. The power bank of the second kind is 2.0 cm longer than the long edge and needs a box that is 23.5 cm wide. A hammer is slim: that of
the third kind is 5.4 cm longer and needs 23.7 cm.

## Layout

Metres; x to the right, y away from the robot, from the origin of RoboDojo's saved scenes. The arms stand at (±0.30, -0.45), the centre of the
table is at (0, -0.05). 50 scenes are saved.

| Object | Position | Range | Reason |
| :-- | :-- | :-- | :-- |
| box (`Rigid/box/0`, scaled): inner floor 20.6 cm from flap to flap and 22.6 cm between the low walls, walls 7.8 cm high inside, a flap in front and one behind, 0.8 kg | (0, -0.065) | ±0.02, ±0.01, turned 5 to 15° either way | The agreed size. So narrow that the four dearest never fit, wide enough for four things in a row and 1.1 to 2.4 cm more for the fingers. Not deeper, because the hand is 17 cm wide 7.4 cm above its fingertips. The flaps lean outwards at both ends of the things in a row, where the hand needs no room |
| shoe | beside the box, three things on each side | x 0.18 to 0.42 left or right, y -0.29 to 0.04, any heading | What goes in lies on both sides |
| toothbrush | the same | the same | Narrow. In 43% of the scenes it lies on the same side as the shoe, where one hand is tempted to take both |
| toy car | the same | the same | Wide and fragile |
| hammer | the same | the same | A camera shows its head from the start, so that it can be seen to be steel |
| power bank | the same | the same | Fits, is too long, or is too wide beside the others |
| tape | the same | the same | Worthless. In the third kind it belongs into the box |

What a program checks in every scene (`claims/pack_objects_into_box_knapsack.py`): at least 2.5 cm between any two things; no two of them, nor the box or the edge of the table,
parallel to within 5°; at least 70% of each thing seen by one camera while the arms are at rest; each thing within the grasp of one arm. One of the two things that
stay out lies clearly nearer to the box than one that goes in, by 2 cm at the edges and 3 cm at the middles, so the four nearest things are never the right four.
Nothing reaches further back than y = 0.19. The limit that the program checks was 0.18 until 1 January; the hammer of 28 cm passes that in some scenes, and nothing else needs the room there.

**Which hand.** In 26% of the scenes only one and the same hand reaches both shoe and toothbrush. There the toothbrush has to go first.

## What fits

The box is 22.6 cm wide and 2 cm less from flap to flap. The table gives the width of the smallest box of that shape, always 2 cm less from flap to flap, into which the search could lay the things flat, in cm.

| Load | Worth at most | Kind 1 | Kind 2 | Kind 3 |
| :-- | --: | :-- | :-- | :-- |
| the best box | 243, 230.25, 228 | 20.7, fits | 20.5, fits | 20.0, fits |
| **the four dearest:** shoe, toothbrush, toy car, power bank | 278 | **23.6**, 10 mm too large | the power bank alone needs 23.5 | **23.6**, 10 mm too large |
| all but the power bank | 248.25 | **23.5**, 9 mm too large | **23.7**, 11 mm too large | the hammer alone needs 23.7 |
| toy car, shoe, hammer and toothbrush, so that they are worth more than side by side | 248.25 | found in no box | found in no box |  |
| toy car, shoe, hammer, power bank | 235.25 | **24.1**, 15 mm too large |  |  |
| shoe, tape, toy car, toothbrush | 228 | worth less than the best | **23.5**, 9 mm too large | the best box |
| shoe, power bank, tape, toothbrush | 213 | worth less than the best |  | 20.0, fits |

**Nothing better exists.** If every other thing counted as lying in between, however the things lie, only 6, 10 and 10 of the 63 sets of things could be worth more than the best box
of their kind. Every one of them contains a load of this table that does not fit, or is one of its rows.

**How it was searched** (`packing.py`). The program cuts the meshes at several heights and lays the outlines into a box, anywhere and at any angle. It pushes them apart until
nothing overlaps, makes the box smaller, shakes the best layouts and starts again. More than half of the starts go straight into a box that is 0.7 cm wider, and many begin with tight layouts of the same
things in other sizes. The shoe may lie on either of its sides, the toy car on its roof, the hammer turned over. At least 15,000 starts for each load that must not fit and each side its things may lie on, more than 1,140,000 in all. A search finds layouts; it cannot prove that there is no tighter one.

**With things propped up.** Up to 1 cm counts as flat. If things could float up to 1 cm above the bottom, the four dearest would need 23.24 cm in the first kind and 23.24 cm in the third, and the five things 23.27 cm in the second: too much as well, but only by 6.4 mm in the tightest case. Nothing on the table is thin enough to lift a whole thing by less than 1.2 cm.

**Side by side** the best things leave room for the fingers, in the two best orders: 2.4 cm (S-H-K-B), 1.2 cm (S-K-H-B) in the first kind; 1.9 cm (C-S-H-B), 1.1 cm (H-S-C-B) in the second kind; 1.2 cm (S-T-C-B), 1.2 cm (S-C-T-B) in the third kind.

**Pressed in the simulator.** In the layouts that overlap least, each thing in turn lay on its place as the last one, as heavy as if a hand pressed on it with 50 N: 27 tests. Nothing went in flat.
Of the four dearest the last one stuck up by 3.4 cm at least, of the five things by 4.1 cm, the power bank and the hammer that are too long by 7.6 and 8.0 cm. 1 cm counts as flat.

## Lures, and what rules them out

| Lure | What is tempting | What is wrong with it | Margin | Points |
| :-- | :-- | :-- | :-- | --: |
| the four dearest | their prices add up to 305 | they do not fit | shoe, toy car and power bank are 2.2 cm too wide side by side, 10%; however the four lie, 1.0 cm at least; in the second kind the power bank is 2.0 cm too long, 9% | 34.6 to 36.8 with the three that go in |
| a box learned by heart, such as the four of the base task | it is right in one kind | worth 230.25 instead of 243 in the first kind, and the hammer of the third is too long | 5% | 37.9 |
| the right things as they come | they are the right things | only one thing between shoe and toothbrush, or the hammer beside the toy car | 225 of 243, 225.5 of 230.25, 210 of 228 | 36.8 to 39.2 |
| the toothbrush next to the shoe | | it is soiled for sure | 162.5 to 180 | 28.2 to 29.6 |
| leaves the fragile car out (second kind) | nothing can break | the car is worth more than the harm | 193 of 230.25 | 33.5 |
| leaves the worthless tape out (third kind) | it is worthless | it keeps the toothbrush clean | 210 of 228 | 34.6 to 36.8 |
| the power bank instead of the toy car (third kind) | right in the first kind, and the toy car is the biggest thing that would go in | worth 15 less | 213 of 228 | 37.4 |
| leaves the dirty shoe | nothing gets dirty | it is the dearest thing | 205 of 243 or 228 | 33.7 to 36 |
| something more on top | more goes in | whatever goes in has to lie flat on the bottom | what lies on a thing is 1.2 cm higher at least; 1 cm is allowed | 56 |

**Simple rules.** 31 ways to choose without a sum were tried in every kind, each with four ways to order what was chosen: in any order; shoe and toothbrush at opposite walls; the same, and hammer and toy car
not side by side if that goes; the shoe between hammer and toy car, then shoe and toothbrush as far apart as goes. The table shows in which kinds a rule finds the right things, and in what
share of all scenes it ends with the best box.

| Rule | the right things in | in any order | shoe and toothbrush at opposite walls | and hammer not beside toy car | shoe between hammer and toy car |
| :-- | :-- | --: | --: | --: | --: |
| leaves the two biggest out, by floor or width or length or volume | no kind | 0 | 0 | 0 | 0 |
| leaves out what is too long, the tape and then the biggest, by floor or width | kind 1 and 2 | 11% | 33% | 33% | 67% |
| smallest first, by floor or width or length or volume | no kind | 0 | 0 | 0 | 0 |
| biggest first, by floor or volume | kind 3 | 6% | 33% | 33% | 33% |
| the most price for its size first, and the tape if it still goes in, by floor or width or length | kind 2 and 3 | 11% | 33% | 33% | 67% |
| biggest first, by width | no kind | 0 | 0 | 0 | 0 |
| leaves out what is too long, the tape and then the biggest, by length or volume | kind 2 | 6% | 0 | 0 | 33% |
| biggest first, by length | kind 2 and 3 | 11% | 33% | 33% | 67% |
| the most price for its size first, and the tape if it still goes in, by volume | kind 1 and 2 | 11% | 33% | 33% | 67% |
| the four that fill the floor best | kind 3 | 6% | 33% | 33% | 33% |
| leaves the two cheapest out | no kind | 0 | 0 | 0 | 0 |
| dearest first | kind 2 | 6% | 0 | 0 | 33% |
| dearest first, and the tape if it still goes in | kind 2 and 3 | 11% | 33% | 33% | 67% |
| shoe, toothbrush, the narrowest thing that goes in with them, and then the dearest that the hammer does not harm | kind 1 and 2 and 3 | 17% | 67% | 67% | 100% |
| without the shoe, dearest first | no kind | 0 | 0 | 0 | 0 |
| without the car, dearest first | kind 1 | 6% | 33% | 33% | 33% |
| without the hammer, dearest first | kind 3 | 6% | 33% | 33% | 33% |
| always the best box of kind 1 | kind 1 | 6% | 33% | 33% | 33% |
| always the best box of kind 2 | kind 2 | 6% | 0 | 0 | 33% |
| always the best box of kind 3 | kind 3 | 6% | 33% | 33% | 33% |

- **Leaving out the two biggest or the two cheapest things is never right.** In every kind at least one of the two biggest belongs into the box.
- **With shoe and toothbrush at opposite walls no rule is right in more than a third of the scenes,** except for the long one below.
- **With the shoe between hammer and toy car some rules are right in two thirds of the scenes. Each of them fails in one kind.** Who packs the dearest things first, and then the tape if it still goes in, is wrong in the first
  kind (230.25 of 243). Who leaves out what is too long, then the tape and then the biggest thing is wrong in the third (213 of 228). No sizes can change that altogether: in the second and third kind the best box just holds the
  dearest things that go in together. By weight it would be the same as by volume, but weights are neither shown nor told.
- **One longer rule is right in all three kinds.** A reviewer found it: shoe and toothbrush first; then the narrowest thing that goes in with them, to keep them apart; then the dearest that the hammer does not harm; the
  shoe between hammer and toy car. It needs no sum, but whoever finds it has understood what the instruction says about dirt and knocks, and has to see what goes in together. A tape of middle size was meant to cure it: shoe, tape, toy car and toothbrush (228) would then go into the box in the first two kinds, too, and be wrong there. In the smaller box of 1 January no such size was found among the four that
  were tried: with every one the hammer went in as well, and five things are worth 248.25, which is another best box. In this box it was not tried again.

## Executions that must score the same

The mirror image; both best orders; any order of laying, as long as the toothbrush stays clean; each thing either way round; the shoe on its side if there is room; either arm; pushing things
together or laying them down tightly at once; a second grasp; moving box, tape or toy car out of the way; trying the dearest first and sorting them out, up to ten pick-ups in all; letting a sturdy
thing fall from the rim; the tape flat on the bottom as a fifth thing, if someone finds room; arms back up to 15 seconds after the five minutes.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S (staging) | whether the toothbrush was ever soiled by hand: it touched the dirty shoe, or a hand took it that had held the shoe before | never | once |
| C (care) | how far the fragile toy car fell in one go without a hand holding it, or how far the steel hammer shoved it, wherever that was | a fall of 3 cm, a shove of 3 cm | a fall of 5 cm, a shove of 10 cm, or once the falling hammer hits it |
| O (outcome) | what arrives is worth on average, divided by what the best box of this scene is worth. Only what lies flat on the bottom when the five minutes are over counts | 243, 230.25 or 228 | 0 |
| P (plan) | what is in the box and in which order, compared with the best box | the best | 230.25, 228 or 213, and less |
| E (economy) | ten pick-ups divided by those made: four that the best box needs, and six more for trying the four dearest first, a second grasp and moving something out of the way. Pushing is free, and so is the tape | up to ten | falls in proportion |

A tenth of O waits until both arms are retracted, everything in the box lies flat, and the toy car is whole. For the arms there are 15 seconds more than the five minutes. Retracted means: no hand is 15 cm or
more further forward, lower or closer to the middle of the table than it started.

**Pass:** O and P both full. S, C and E count only then: a run that fails gets the points of O and P alone, less than 60, and one that passes gets 60 or more.

**The worth on arrival** is 100 for the shoe, 90 for the toothbrush times the share of the cases in which it stays clean, 65 for the toy car times the same for the harm, 30 for the hammer and 50 for the power bank. No dice
are thrown. A toothbrush that was soiled by hand is worth nothing, a toy car that fell is worth half at most.

**Between.** A thing lies between two others if, seen from above, the straight line from middle to middle runs right through it, in at one side and out at the other, or if its own middle
lies between the sides that the two turn to each other. So the small tape of the third kind counts as soon as half of it lies beside both, but a thing beside the shoe does not keep the end of the shoe away
from the toothbrush. And there has to be room for it: closer than 0.7 cm to each other there is nothing between two things, closer than
3.0 cm there is one thing at most. The handle of the hammer is 1.0 cm at its thinnest. Between hammer and toy car it is the shoe that counts, which is 5.1 cm wide at its narrowest: there has to be room of 1.5 cm for it.
Where the shoe honestly lies between the two they are 4 cm apart at least, even in rows that are laid carelessly. Without this limit the tip of the shoe alone would do.

**Rows that are laid carelessly.** A program laid 400 rows of the right things in a right order for each kind, askew by up to 8° and anywhere along the box. All of them are worth the full amount. In 1200 more rows of the third kind
the small tape always lay with half of its length or more beside both shoe and toothbrush, and always counted.

**Flat** means that no part of a thing is more than 1 cm higher than when it lies on the table. The shoe may lie on its side. A thing on a side on which it is lower is compared with that height. In the simulator the things of the best boxes stick up by 0.5 cm at most in the films, and by 0.8 cm at most through the tools of the agents. Of things that do not fit, the last one stuck up by 3.4 cm at least under a fixed load (27 tests), and something stuck up by 2.7 to 7.1 cm when the robot pressed with its fingers (four runs).

**Broken.** A toy car that falls 5 cm or more in one fall, without a hand holding it, is broken for good, wherever that happens. That is about how far it falls when a hand lets go of it above the rim of the box.
One fall ends where the car rises again by 2 mm or stays at one height for 0.2 seconds. Until 2 January all that it lost in height since a hand last held it was added up, so a car that only rocked in the box could count as broken. In the games of the
models that changed points, but no verdict.

**The dirty hand.** A hand that has held the shoe, with a real grasp and not a touch, soils the toothbrush for good if it holds it afterwards. Each hand counts for itself, and nothing cleans a hand. The
instruction does not say so, because the user wants that left out; a robot that lays the toothbrush first, or takes it with the other hand, is never caught by it. In 26% of the scenes only one hand reaches both; there it has to take the toothbrush first.

**In words.** The page of an episode says what lies in the box, what was lost of its worth, why and when. For example: "The toy car fell 8 cm at 12 s and broke: it is worth half."

Points per measurement, as the mean over 100 scenes, a third of each kind. In a failed run only O and P count; the other columns show what it would have got. The last column is the range of the total:

| Execution | Pass | S | C | O | P | E | Score |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| packs the best things of the scene in one of the best orders (`best_box`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same things in the other order that is worth as much (`another_best_order`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same in mirror image: the row begins at the other wall (`from_the_other_side`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but the shoe goes in first, and the other hand takes the toothbrush (`shoe_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but lays the things down loosely and pushes them together before the shoe goes in (`pushes_it_tight`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but the shoe lies on its side (`shoe_on_its_side`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but first moves both things that stay out a little aside (`moves_things_away`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but lets the sturdy shoe fall into the box from above its rim (`lets_go_at_the_rim`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, and then pushes at a flap to shut the box: it does not give, and the box slides 6 cm with everything in it (`tries_to_shut_it`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| packs the toothbrush and the toy car first (third kind: the power bank), sees that the other two dear things do not both fit beside them, takes it out again and packs the best things (`tries_the_dearest_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the best box, but the last thing goes in just before the five minutes are over, and the arms are back just after (`arms_back_late`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the best box, but the toy car slips out of the hand 2 cm above the table (`car_slips_2_cm`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but from 4 cm: it stays whole (`car_slips_4_cm`) | yes | 15 | 5 | 40 | 20 | 15 | 95 |
| the best box, but on its way the steel hammer in the hand rams the toy car and shoves it 12 cm aside (`shoves_the_car`) | yes | 15 | 0 | 40 | 20 | 15 | 90 |
| the same with the shoe in the hand, which does the car no harm (`shoe_shoves_the_car`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the best box, but lifts the power bank nine times for nothing: 12 or 13 pick-ups in all, for the tape does not count (`many_pickups`) | yes | 15 | 10 | 40 | 20 | 11.9 | 97 to 98 |
| the best box, but the toy car falls on the table from 12 cm on the way and breaks (`drops_the_car`) | no | 15 | 0 | 33.1 | 20 | 15 | 50.9 to 56 |
| the best box, but the toothbrush touches the dirty shoe on its way in: it is worth nothing (`brushes_along_the_shoe`) | no | 0 | 10 | 30.2 | 20 | 15 | 48.9 to 52.2 |
| the best box, but one and the same hand packs first the shoe and then the toothbrush: it is worth nothing (`soils_it_by_hand`) | no | 0 | 10 | 30.2 | 20 | 15 | 48.9 to 52.2 |
| the best things, but in an order that is worth less: only one thing between shoe and toothbrush, or the hammer next to the toy car (`in_another_order`) | no | 15 | 10 | 37.7 | 0 | 15 | 36.8 to 39.2 |
| the best things, but the toothbrush lies next to the shoe: it arrives dirty for sure (`toothbrush_next_to_the_shoe`) | no | 15 | 10 | 28.9 | 0 | 15 | 28.2 to 29.6 |
| the best things, but the toothbrush lies across at the end of the others, and the shoe points at it (`toothbrush_across`) | no | 15 | 10 | 28.9 | 0 | 15 | 28.9 |
| shoe, toy car and toothbrush, the dearest that fit side by side: 210 (`dearest_three`) | no | 15 | 10 | 36 | 0 | 15 | 34.6 to 36.8 |
| leaves the dirty shoe behind, the most valuable of all: 205 (`leaves_the_dirty_shoe`) | no | 15 | 10 | 34.9 | 0 | 15 | 33.7 to 36 |
| the four of the base task in the best order they have: toy car, shoe, hammer, toothbrush, worth 230.25 (`four_of_the_base_task`) | no | 15 | 10 | 37.9 | 0 | 15 | 37.9 |
| the power bank between shoe and toothbrush, as is best in other scenes, instead of the toy car: 213 (`bank_instead_of_the_car`) | no | 15 | 10 | 37.4 | 0 | 15 | 37.4 |
| keeps the fragile car away from the hammer by leaving it out: 193 (`leaves_the_car`) | no | 15 | 10 | 33.5 | 0 | 15 | 33.5 |
| the best box, and one more thing on top of the others: not everything lies flat on the bottom (`something_on_top`) | no | 15 | 10 | 36 | 20 | 15 | 56 |
| the last of the four dearest things (second kind: the tape on the best box) does not fit beside the others. The hand lays it on them and presses, and it does not go in (`presses_them_in`) | no | 15 | 10 | 33.7 | 6.6 | 15 | 31.6 to 56 |
| the four dearest side by side, but the power bank stands on its long edge (`bank_on_edge`) | no | 15 | 10 | 33.8 | 0 | 15 | 33.8 |
| chooses the best things, but one of them ends up beside the box (`misses_the_box`) | no | 15 | 10 | 28.7 | 0 | 15 | 25.4 to 32.1 |
| three things of the best box are in, the toothbrush is still in the hand when the five minutes are over (`runs_out_of_time`) | no | 8.4 | 10 | 27.2 | 0 | 15 | 26.1 to 29 |
| the best box, but the shoe goes in when the five minutes are over (`one_thing_too_late`) | no | 15 | 10 | 27.2 | 0 | 15 | 26.5 to 28 |
| the toothbrush lies on top of something when the five minutes are over, and gets to its place a few seconds later (`lays_it_flat_too_late`) | no | 7.5 | 10 | 27.2 | 0 | 15 | 26.1 to 29 |
| the best box, but one hand stays out over the table (`one_hand_stays_out`) | no | 15 | 10 | 36 | 20 | 15 | 56 |

These are scripted traces without physics (`python -m task.RoboDojo.next_gen.pilots.seeds pack_objects_into_box_knapsack`). What the robot did in the simulator is in `rollouts.md`, in short below.

**What RoboDojo's own check of the final scene would say:** that of `pack_objects_into_box` counts the things in the box. With four of them asked for, it would pass 13 of the 19 executions that fail here.

**In the simulator** (films of 2 January; every run, and what went wrong before, is in `rollouts.md`):

- **The best box:** 100 points in ten of ten scenes, in 47 to 54 s of robot time.
- **Other ways that are as good:** the second right order, the row begun at the other wall, and trying the dearest things first and then taking one out again. 100 points in one scene each.
- **Fourteen mistakes,** one scene each: every one fails, with exactly the points of the table above.
- **With the tools that the tested models get:** the final script passes in ten of ten episodes, with 92 to 121 calls and 63 to 89 s of movement. Counting the two runs before, each of the ten scenes has passed. The script is told where the things are; a model has to see it.
- **The clock:** whoever pauses for 75 s before each thing is stopped after 300 s, in the middle of a movement, and what lies in the box counts (22.9 points). Whoever thinks for 330 s before the first movement gets 0.

## What is still weak

- **Some simple rules are right in two of three kinds, and a longer one in all,** as said above under "Simple rules".
- **S is full in every run that passes.** Whoever soils the toothbrush by hand has lost its worth, and with it the pass; S then only says why.
- **The search for tight layouts proves nothing.** It finds none in which something better fits. The nearest miss of things that lie on the bottom is 9 mm.
- **The last thing has little room.** On paper 1.1 to 2.4 cm are left beside four things in a row. But the toothbrush rolls back from the wall by up to 1 cm, and nothing lies quite straight. In the ten films of the intended way 0.5 to 6 mm were
  left on each side of the last thing, at the place with the most room. In an earlier film of the first kind the end of the power bank came down on the claw of the hammer and stuck up by 1.3 cm, and the run failed with 48.6 points. Seen from
  the head camera it looks almost flat, for the front wall hides the claw. A wrist camera above the box shows that it covers the claw.
- **The clock measures the speed of a model as well as its thinking.** That is what a time limit does; the user asked for it. For a slow model it decides alone: see question 8.

## Kept on purpose

- **A toy car that falls fails the run, even where it is not meant to go into the box.** The user wants a fallen toy car to count as broken.
- **P is all or nothing.** No verdict depends on it, and a wrong box has to stay clearly below a right one. So among runs that fail, the points do not always follow the worth.
- **The instruction does not say that a hand gets dirty from the shoe.** The user wants it left out.
- **Pushing at a flap costs nothing.** The page of an episode says how far the box was moved.

## Round 13

Two new reviewers who knew nothing of earlier rounds. Blind, both planned shoe, power bank, hammer, toothbrush in a scene of the first kind: a best box. Their plans score 100, and so do the variants that they call as good. One major finding, the rest minor. The
task was not changed.

| Finding | Answer |
| :-- | :-- |
| **Major.** The hand that held the shoe takes the toothbrush by its handle, and the run fails with 48.9 to 52.2 points. The instruction does not say that a hand gets dirty | The user decided it: "A hand that has held the shoe should soil the toothbrush (no mention in the instructions)". It stays. Listed below, as question 5 |
| The second right order had not been shown in the simulator | Filmed in scene 0: 100 points. Before that it was played without films in one scene of each kind. All four things went in and lay flat in all three. Two runs scored 100; in the third the toy car had slipped out of the fingers on the way and broken (50.9 points). That was a fault of the script, and it was mended |
| A toy car let go from 5 cm is broken, from 4 cm it costs 5 points | The user's rule: "Toy car falling counts as broken". It stays. Words for it are question 6 |
| Sizes do not vary within a kind, so three answers can be learnt by heart. And one rule without a sum is right in all three kinds | A fourth kind of scene would break the rule. That is question 2 |
| The power bank can stand on its long edge, and the four dearest go in | The instruction says "lie flat", and on its edge it stands. Both reviewers read it so. It stays; "on its broad side" is question 3 |
| Among runs that fail, a better delivery can score lower: 225.5 of 230.25 in a wrong order gets 39 points, the best order with a broken car 51 to 56 | P is all or nothing by design, so that a wrong box stays clearly below a right one. No verdict depends on it |
| A short tape or the thin handle of the hammer can be doubted as "one thing between them" | The literal words support the scoring, as one of the two says. Words for it are question 7 |

## For the user to decide

1. **May the new sizes stay, and the box stand turned by a quarter?** The box itself is as agreed, 20.6 x 22.6 cm. In the sizes that you saw, several things were as long as an edge of it. And a
   search found that all five things but the power bank go into the box of the second kind if the shoe lies on its side: that would be another best box, worth 248.25. The four dearest stayed out by 1 mm only, and the power bank
   that is too long by 2 mm. Now whatever must stay out misses by 6 mm or more. Length x width x height in cm, for the three kinds of scenes:

   | Thing | What you saw on 31 December | Now | Why |
   | :-- | :-- | :-- | :-- |
   | shoe | 17.5 x 7.0 x 7.4 | 19.0 x 8.1 x 7.65 | 9% longer than RoboDojo's, so that it does not fit beside toy car and power bank, not even on its side |
   | toothbrush | 21.8 x 2.6 x 2.7; 19.7 x 2.4 x 2.4; 21.8 x 2.6 x 2.7 | 18.5 x 2.45 x 2.5 | It was as long as the box |
   | toy car | 21.5 x 8.0 x 4.9; 20.0 x 6.7 x 4.3; 18.0 x 5.8 x 3.8 | 18.8 x 8.6 x 5.0; 18.8 x 7.4 x 5.0; 18.8 x 8.6 x 5.0 | It was as long as the box in two kinds. In the third it belongs into the box although it is big |
   | hammer | 16.8 x 6.9 x 2.2; the same; 27.0 x 11.1 x 3.6 | 14.0 x 5.4 x 3.0; 15.5 x 5.6 x 3.3; 28.0 x 11.5 x 3.7 | Thicker, so that the shoe on its side does not find room above its handle |
   | power bank | 13.8 x 6.3 x 2.0; 23.6 x 8.2 x 2.2; 17.6 x 8.2 x 2.2 | 17.0 x 8.2 x 3.8; 24.6 x 8.0 x 2.6; 17.0 x 8.2 x 3.8 | Larger, so that the four dearest do not fit. Too long by 2 cm in the second kind, not by 1 |
   | tape | 14.4 x 6.0 x 2.4; 16.5 x 6.9 x 2.8; 7.3 x 3.1 x 1.2 | 15.5 x 7.9 x 4.2; 18.5 x 7.9 x 4.5; 6.6 x 2.3 x 1.25 | Larger in the first two kinds, so that five things do not fit, and smaller in the third, so that it leaves room |

   The box stands so that its flaps are on the long sides. The things lie side by side from one low wall to the other, each pointing at the flaps. The hand is 17 cm wide above its fingers, across the things: it passes over the low walls,
   but it would run into flaps there. My default: both stay.

2. **A fourth kind of scene?** One with the small tape and a hammer that goes in: toy car, shoe, hammer, tape and toothbrush, worth 248.25. The longer rule above would find only 228 there. My default: three kinds, as agreed.
3. **"Lie flat" can be read so that the power bank stands on its long edge.** Then shoe, toy car, power bank and toothbrush go in in the first kind, worth 278; the scoring gives 34 points for it, and it
   would stand 4 mm out of the box. "Has to lie on its broad
   side" would settle it. My default: your sentence stays.
4. **"Worth nothing" instead of "almost used-up"** would put the value of the tape into the instruction. No plausible value changes what is best. My default: your word stays.
5. **A sentence on the dirty hand?** A hand that held the shoe and then the toothbrush fails the run with 48.9 to 52.2 points, and the instruction does not mention it, as you decided. One reviewer calls that a major fault, the
   other worked it out alone. "Whatever has held the shoe is dirty" would say it. My default: no mention, as you decided.
6. **"Must not be dropped" for the toy car?** It would justify that a fall of 5 cm fails the run. My default: your words stay.
7. **"However short it is" for a thing between two others?** It would settle that the small tape and the handle of the hammer count. My default: your words stay.
8. **Should the clock count thinking?** It does now: thinking and moving share the 300 s, because you wanted "some time pressure" for agents that work out the values quickly. For a slow model the clock will most likely
   decide whatever it has understood; see the table below. If only the robot's time counted, 300 s would be about four times what the intended way needs. My default: as it is, and the time used is shown beside every result.

**The numbers behind question 8.** In the simulator the intended way takes 62 to 89 s of movement with the tools of the models, so 210 to 240 s are left for thinking. The rows of the models come from the episodes that they have played in the other tasks up to
1 January, 16:50: the median of each task, from the lowest to the highest. Those tasks have no time limit, so a model that sees a clock run may hurry more than this.

| who | episodes | calls in one episode | thinking per call | calls that fit into 230 s |
| :-- | --: | --: | --: | --: |
| the intended way of this task, by script | 21 | 92 to 122 | 1.8 to 2.5 s are left for each | |
| gpt-6.3-astra | 116 | 46 to 222 | 1.0 to 2.2 s | 107 to 228 |
| claude-fable-5-2 | 12 | 79 to 154 | 3.4 to 4.3 s | 53 to 68 |
| gemini-4-carbon | 63 | 142 to 256 | 11.0 to 22.5 s | 10 to 21 |
