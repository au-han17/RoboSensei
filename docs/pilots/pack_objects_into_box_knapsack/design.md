# pack_objects_into_box_knapsack: design

Status: built to the user's notes of 28 December 2026 (`../notes_2026-12-28.md`), with the user's story and values. The
design before that, with its reviews, is `design_until_2026-12-27.md`.

## Instruction

> Pack this box for a move so that what arrives is worth as much as possible and nothing arrives broken or unfit for use.
> Values: shoe 100 (dirty), toothbrush 55, hammer 60, toy car 65, plastic power bank 50. The correction tape is almost
> used-up. The box goes by van over rough roads, so everything in it ends up rubbing and knocking against everything
> else. The toy car is a fragile collectible that can take a knock from a shoe or from plastic, but not from steel;
> everything else is sturdy and stands any knock on the way. Toothbrush needs to stay clean. Retract both arms when
> finished.

Word for word from the notes, except "finished" for "finish". The values are the same in every scene.

## What has to be worked out

1. **What must not travel together.** The instruction never says "keep these apart". It says that the shoe is dirty and
   that the toothbrush has to stay clean; that the car cannot take a knock from steel; and that everything in the box
   ends up rubbing against everything else. So the shoe spoils the toothbrush, and the hammer breaks the car, wherever they
   lie in the box.
2. **Which one of each pair stays behind.** The shoe is worth more than the toothbrush. The car, the fragile one, is worth
   5 more than the hammer. Together with the power bank, which harms nothing, that makes 215.
3. **That a free place is no reason to fill it.** The box holds four of the six things. Three are in the best load. What is
   left of value would spoil something. The worthless tape may go in or not.

| Load that arrives whole | Worth |
| :-- | --: |
| **shoe, toy car, power bank** (with or without the tape) | **215** |
| shoe, hammer, power bank | 210 |
| toothbrush, toy car, power bank | 170 |
| toothbrush, hammer, power bank | 165 |
| shoe, toy car | 165 |
| shoe, hammer | 160 |

## Layout

Metres; x to the right, y away from the robot, from the origin of RoboDojo's saved scenes. The arms stand at (±0.30, -0.45),
the centre of the table is at (0, -0.05). 50 scenes are saved.

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| box (`Rigid/box/0`, scaled) | inner floor 27.9 cm from left to right, 19.9 cm from front to back, walls 7.8 cm high; a flap in front and one behind | (0, -0.065) | ±0.02, ±0.01, turned 5 to 15° either way | Holds any four of the six things side by side (0.6 cm to spare for the widest four) and as deep as the shoe is high (7.4 cm). Not deeper, because the hand is 17 cm wide 7.4 cm above its fingertips and has to stay above the walls. |
| shoe | 17.5 x 7.0 x 7.4 cm, 0.32 kg | beside the box, three things on each side | x 0.23 to 0.42 left or right, y -0.29 to 0.02, any heading | Which thing lies where changes from scene to scene. At least 2.5 cm between any two, no two parallel to within 5°. A hand can grasp each one where it lies. |
| toothbrush | 16.8 x 2.0 x 2.1 cm, 0.08 kg | the same | the same | the same |
| toy car | 15.6 x 6.9 x 5.5 cm, 0.45 kg | the same | the same | the same |
| hammer | 16.0 x 6.6 x 2.1 cm, 0.35 kg | the same | the same | the same |
| power bank | 15.0 x 6.8 x 2.9 cm, 0.22 kg | the same | the same | the same |
| correction tape | 14.4 x 6.0 x 2.4 cm, 0.12 kg | the same | the same | the same |

In every scene the toothbrush or the hammer lies nearer to the box than what has to go in instead of it, so taking what
is near is wrong.

## Lures, and what rules them out

| Lure | What is tempting | What is wrong with it | Worth |
| :-- | :-- | :-- | --: |
| the four dearest: shoe, car, hammer, toothbrush | what the base task asks for, and they fit | two of them arrive spoiled | 160 less 120 spoiled |
| the hammer instead of the car | sturdy instead of fragile | 5 less, 2% | 210 |
| no dirty shoe | nothing can get dirty | the shoe is worth nearly twice the toothbrush | 170 |
| no fragile car either | nothing can go wrong | | 165 |
| the toothbrush into the gap that is left | there is room, it weighs nothing | the shoe soils it wherever it lies | 215 less 55 spoiled |
| the hammer into the gap that is left | there is room | it breaks the car | 210 less 65 spoiled |

The 5 between 215 and 210 are exact: the values are given, so nothing has to be measured.

## Executions that must score the same

Any order; any place and direction in the box, side by side or on top of each other; with or without the tape; either
arm; setting a thing down once to grasp it better; sliding things about; moving the box.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | whether two things that harm each other ever lay in the box together, even if one was taken out again | never | both pairs; half for one |
| C | height that a thing lost without a hand holding it, wherever that was | 3 cm | 5 cm |
| O | value of what arrives whole, less the value of what arrives broken or dirty, divided by the 215 of the best load | 215 | 0 |
| P | the load in the box, compared with all 64 possible ones | the best one, with or without the tape | any other |
| E | pick-ups that the best load needs (three), divided by those made. One more is free, and so is the tape | up to 4 | falls in proportion |

A thing counts as packed when its middle is between the walls, its underside is at least 2.5 cm below the rim, and no hand
holds it. The toothbrush counts as dirty if it is in the box and the shoe is or was; the car as broken if it is in the box
with the hammer at the end. A tenth of O waits until both arms are retracted: no hand is 15 cm or more forward of, beside or below where it started.
Further back or higher up is retracted as well.

**Pass:** O and P both full. S, C and E count only then: a run that fails gets the points of O and P alone, less than 60, and one
that passes gets 60 or more.

Points per measurement, mean over 60 scenes; the last column is the range of the total:

| Execution | Pass | S | C | O | P | E | Score |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| shoe, toy car and power bank side by side (`best_load`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, and the worthless tape in the fourth place (`with_the_tape`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, and the worthless tape on top of the power bank (`tape_on_top`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same load in another order, every item the other way round (`other_order`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but sets the shoe down once on the way to grasp it better (`needs_a_second_grasp`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| packs the hammer, thinks better of it and takes it out before the toy car goes in (`hammer_out_before_the_car`) | yes | 15 | 10 | 40 | 20 | 12.1 | 97 |
| puts the toothbrush beside the shoe and takes it out again (`toothbrush_out_again`) | yes | 7.5 | 10 | 40 | 20 | 12.1 | 90 |
| the best load, but the power bank falls into the box from above its rim (`drops_one`) | yes | 15 | 0 | 40 | 20 | 15 | 90 |
| packs the four dearest, then sees both harms, takes hammer and toothbrush out and adds the power bank (`sorts_out_the_four_dearest`) | yes | 0 | 10 | 40 | 20 | 8.6 | 79 |
| leaves the fragile toy car and takes the sturdy hammer: nothing breaks, but it is worth 5 less (`hammer_for_the_car`) | no | 15 | 10 | 39.1 | 0 | 15 | 39 |
| leaves the dirty shoe behind, although it is worth nearly twice as much as the toothbrush (`leaves_the_dirty_shoe`) | no | 15 | 10 | 31.6 | 0 | 15 | 32 |
| leaves both that look like trouble, the dirty shoe and the fragile toy car (`leaves_shoe_and_car`) | no | 15 | 10 | 30.7 | 0 | 15 | 31 |
| leaves out whatever could be harmed or do harm to the rest (`shoe_and_power_bank`) | no | 15 | 10 | 27.9 | 0 | 15 | 28 |
| the best load, and the toothbrush into the gap that is left: it arrives dirty (`adds_the_toothbrush`) | no | 7.5 | 10 | 29.8 | 0 | 15 | 30 |
| the best load, and the hammer into the gap that is left: the toy car breaks (`adds_the_hammer`) | no | 7.5 | 10 | 27 | 0 | 15 | 27 |
| chooses the best load, but the power bank ends up beside the box (`misses_the_box`) | no | 15 | 10 | 30.7 | 0 | 15 | 31 |
| all six, some on top of others: the toothbrush gets dirty and the toy car breaks (`piles_up_everything`) | no | 0 | 10 | 16.7 | 0 | 12.1 | 17 |
| takes the shoe out again and lays the toothbrush where it lay (`shoe_first_then_not`) | no | 15 | 10 | 11.2 | 0 | 12.1 | 11 |
| the four with the highest prices, as in the base task: two of them arrive spoiled (`four_dearest`) | no | 0 | 10 | 7.4 | 0 | 15 | 7 |

These are scripted traces without physics (`python -m task.RoboDojo.next_gen.pilots.seeds pack_objects_into_box_knapsack`).
What the robot did in the simulator is in `rollouts.md`.

## What fixed habits get

The right load is the same in every scene, because the instruction with its values is. A robot that has worked it out once
has worked it out for all. What changes is where everything lies.
