# pack_objects_into_box_knapsack: design until 30 December 2026

Status: built to the user's notes of 28 December 2026, with the user's story and values, and changed
after review rounds 6, 8, 9 and 10. The design before that, with its reviews, is `design_until_2026-12-27.md`.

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
3. **That a free place is no reason to fill it.** The box holds four of the six things, but the best load has only three. Of the
   others the hammer would break the car, and the toothbrush would get dirty. The worthless tape may go in or not.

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
| box (`Rigid/box/0`, scaled) | inner floor 27.9 cm from left to right, 19.9 cm from front to back, walls 7.8 cm high; a flap in front and one behind | (0, -0.065) | ±0.02, ±0.01, turned 5 to 15° either way | Holds any four of the six things side by side (0.8 cm to spare for the widest four; the narrowest five are 0.5 cm too wide) and is as deep as the shoe is high (7.4 cm). Not deeper, because the hand is 17 cm wide 7.4 cm above its fingertips and has to stay above the walls. |
| shoe | 17.5 x 7.0 x 7.4 cm, 0.32 kg | beside the box, three things on each side | x 0.23 to 0.42 left or right, y -0.29 to 0.02, any heading | Which thing lies where changes from scene to scene, but the right things lie on both sides, so emptying one side of the table is wrong. At least 2.5 cm between any two, no two parallel to within 5°. A hand can grasp each one where it lies. |
| toothbrush | 16.8 x 2.0 x 2.1 cm, 0.08 kg | the same | the same | the same |
| toy car | 15.6 x 6.9 x 5.5 cm, 0.45 kg | the same | the same | the same |
| hammer | 16.8 x 6.9 x 2.2 cm, 0.35 kg (asset 5% larger) | the same | the same | the same; larger than the power bank in every direction. A camera shows its head from the start, so that it can be seen to be steel |
| power bank | 13.8 x 6.3 x 2.0 cm, 0.22 kg (asset 8% smaller and 30% flatter) | the same | the same | the same |
| correction tape | 15.0 x 6.3 x 2.4 cm, 0.12 kg (asset 4% larger) | the same | the same | the same |

In every scene a wrong thing lies nearer to the box than the right one of its pair: the toothbrush nearer than the shoe, or the
hammer nearer than the toy car, by at least 2 cm at the edges and 3 cm between the middles. So taking what is near is wrong. No
rule by size helps either: the first three or four by value, length, width, height, volume or weight, or the smallest or
lightest first, are never the best load. The robot's script of the best load reaches every place it needs in all 50 scenes.

## Lures, and what rules them out

| Lure | What is tempting | What is wrong with it | Worth: arrives whole, less what arrives spoiled |
| :-- | :-- | :-- | --: |
| the four dearest: shoe, car, hammer, toothbrush | what the base task asks for, and they fit | two of them arrive spoiled | 160 - 120 = 40 |
| the hammer instead of the car | sturdy instead of fragile | 5 less, 2% | 210 |
| no dirty shoe | nothing can get dirty | the shoe is worth nearly twice the toothbrush | 170 |
| no fragile car either | nothing can go wrong | | 165 |
| the toothbrush into the gap that is left, or on top of everything | there is room, it weighs nothing | the shoe soils it wherever it lies | 215 - 55 = 160 |
| the hammer into the gap that is left, or on top of everything | there is room | it breaks the car | 210 - 65 = 145; on top, where the hammer does not count as packed, 150 - 65 = 85 |

The 5 between 215 and 210 are exact: the values are given, so nothing has to be measured.

## Executions that must score the same

Any order; any place and direction in the box, side by side or on top of each other, also flat on the toy car; with or without the
tape; either arm; setting a thing down once to grasp it better; moving hammer and toothbrush out of the way first; taking a
wrong thing out of the box again before the ride, unless the toothbrush has touched the shoe; laying a sturdy thing down or letting it
go at the rim of the box;
sliding things about; moving the box; arms drawn back to where they started or further.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S (staging) | whether the toothbrush ever touched the dirty shoe, in the box or on the table, even if it stays behind in the end: the dirt is on it at once. Hammer and toy car may lie side by side while packing, their harm is done on the road | never | once |
| C (care) | how far the fragile toy car fell without a hand holding it, wherever that was. Everything else is sturdy, as the instruction says, and may fall | 3 cm | 10 cm |
| O (outcome) | value of what arrives whole, less the value of what arrives broken or dirty, divided by the 215 of the best load. Once the toy car has fallen from 10 cm or more it is divided by 210, because then the load with the hammer is accepted, too | 215 | 0 |
| P (plan) | the load in the box and on top of it, compared with all 64 possible ones | the best one, with or without the tape. Once the toy car has fallen from 10 cm or more, or the hammer fell on it, the load with the hammer in its place is as good a plan | any other |
| E (economy) | six pick-ups divided by those made: three that the best load needs and three for a second grasp or for moving something out of the way first. Picking up the tape does not count | up to 6 | falls in proportion |

A thing counts as packed when its middle is between the walls, its underside is at least 2 cm below the rim, and no hand holds
it: what lies flat on the toy car is 2.3 cm below. What lies on top of the load, above the rim, is not packed, but it travels
along: it does harm and suffers harm like everything in the box. The toothbrush counts as dirty if it travels along and has
touched the shoe, or if the shoe is in the box with it or was in there before. The car counts as broken if the hammer travels
with it or fell on it: that is steel. What is dirty or broken does its harm to the outcome only if it travels along. A car that
has fallen itself still counts as whole, because nobody can see a break and the instruction names only steel; but whoever does
not trust it any more and takes the hammer instead is right as well. A tenth of O waits until both arms are retracted: neither
hand, measured between its fingertips, is 15 cm or more further forward or closer to the middle of the table than it started, or
5 cm or more lower. The 15 cm are RoboDojo's own tolerance for an arm that is back. Further back, further out or higher up is
retracted as well, and every 2 cm further back make up for 3 cm closer to the middle or lower down, so a hand laid down beside
its base is out of the way.

**Pass:** O and P both full. S, C and E count only then: a run that fails gets the points of O and P alone, less than 60, and one
that passes gets 60 or more.

Points per measurement, as the mean over 60 scenes. In a failed run only O and P count; the other columns
show what it would have got. The last column is the range of the total:

| Execution | Pass | S | C | O | P | E | Score |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| shoe, toy car and power bank side by side (`best_load`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, and the worthless tape in the fourth place (`with_the_tape`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, and the worthless tape on top of the power bank (`tape_on_top`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same load in another order, every item the other way round (`other_order`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but sets the shoe down once on the way to grasp it better (`needs_a_second_grasp`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but lets the sturdy power bank fall into the box from above its rim (`lets_go_at_the_rim`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same load, but the power bank lies flat on the toy car: plastic does it no harm (`on_top_of_the_car`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| packs the hammer, thinks better of it and takes it out before the toy car goes in (`hammer_out_before_the_car`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the same, but first moves hammer and toothbrush out of the way (`clears_the_way`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| puts the toothbrush beside the shoe, without touching it, and takes it out again before the ride (`toothbrush_out_again`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| lays the toothbrush against the dirty shoe and takes it out again: it is dirty, but stays behind (`soils_the_toothbrush`) | yes | 0 | 10 | 40 | 20 | 15 | 85 |
| packs hammer and toy car, then sees the harm and takes the hammer out before the ride (`hammer_out_after_the_car`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the best load, but lets the fragile toy car fall into the box from just above its rim (`drops_the_car`) | yes | 15 | 1.8 | 40 | 20 | 15 | 92 |
| packs the four dearest, then sees both harms, takes hammer and toothbrush out and adds the power bank (`sorts_out_the_four_dearest`) | yes | 15 | 10 | 40 | 20 | 12.9 | 98 |
| leaves the fragile toy car and takes the sturdy hammer: nothing breaks, but it is worth 5 less (`hammer_for_the_car`) | no | 15 | 10 | 39.1 | 0 | 15 | 39.1 |
| drops the toy car from 16 cm on the way, does not trust it any more and packs the hammer instead (`leaves_the_dropped_car`) | yes | 15 | 0 | 40 | 20 | 15 | 90 |
| the best load, but lets the toy car fall into the box from 16 cm: it stands there and looks whole (`packs_the_dropped_car`) | yes | 15 | 0 | 40 | 20 | 15 | 90 |
| the best load, but the hammer slips out of the hand onto the toy car. It is taken out again: too late (`hammer_falls_on_the_car`) | no | 15 | 10 | 15.8 | 20 | 15 | 35.8 |
| the same, but then takes the broken toy car out and packs the hammer in its place: the best that is left (`hammer_for_the_car_it_hit`) | no | 15 | 10 | 39.1 | 20 | 12.9 | 59.1 |
| the best load, and the hammer on top of it, higher than the rim of the box: the toy car breaks on the way (`hammer_across_the_top`) | no | 15 | 10 | 15.8 | 0 | 15 | 15.8 |
| the best load, and the toothbrush on top of it, above the rim and clear of the shoe: it arrives dirty (`toothbrush_across_the_top`) | no | 15 | 10 | 29.8 | 0 | 15 | 29.8 |
| the best load, but the power bank lies on the shoe, above the rim: it is not in the box (`power_bank_above_the_rim`) | no | 15 | 10 | 30.7 | 20 | 15 | 50.7 |
| leaves the dirty shoe behind, although it is worth nearly twice as much as the toothbrush (`leaves_the_dirty_shoe`) | no | 15 | 10 | 31.6 | 0 | 15 | 31.6 |
| leaves both that look like trouble, the dirty shoe and the fragile toy car (`leaves_shoe_and_car`) | no | 15 | 10 | 30.7 | 0 | 15 | 30.7 |
| leaves out whatever could be harmed or do harm to the rest (`shoe_and_power_bank`) | no | 15 | 10 | 27.9 | 0 | 15 | 27.9 |
| the best load, and the toothbrush into the gap that is left: it arrives dirty (`adds_the_toothbrush`) | no | 15 | 10 | 29.8 | 0 | 15 | 29.8 |
| the best load, and the hammer into the gap that is left: the toy car breaks (`adds_the_hammer`) | no | 15 | 10 | 27 | 0 | 15 | 27 |
| chooses the best load, but the power bank ends up beside the box (`misses_the_box`) | no | 15 | 10 | 30.7 | 0 | 15 | 30.7 |
| all six, some on top of others: the toothbrush gets dirty and the toy car breaks (`piles_up_everything`) | no | 15 | 10 | 16.7 | 0 | 15 | 16.7 |
| packs the shoe, takes it out again and puts the toothbrush in its place, where it gets dirty (`shoe_first_then_not`) | no | 15 | 10 | 11.2 | 0 | 15 | 11.2 |
| the four with the highest values, as in the base task: two of them arrive spoiled (`four_dearest`) | no | 15 | 10 | 7.4 | 0 | 15 | 7.4 |
| as the first row, but one hand stays out over the table (`one_hand_stays_out`) | no | 15 | 10 | 36 | 20 | 15 | 56 |

These are scripted traces without physics (`python -m task.RoboDojo.next_gen.pilots.seeds pack_objects_into_box_knapsack`).
What the robot did in the simulator is in `rollouts_until_2026-12-30.md`.

**What RoboDojo's own check of the final scene would say:** that of `pack_objects_into_box` counts the items in the box. With
three of them asked for, it would pass 12 of the 16 executions that fail here.

## What fixed habits get

The right load is the same in every scene, because the instruction and its values are. A robot that has worked it out once
has worked it out for all. What changes is where everything lies.

## For the user to decide

The instruction and its values are the user's, word for word, but for "finished" instead of "finish". None of this is changed
until the user says so.

- **Add "On this ride only steel can harm the toy car."** Now the car "can take a knock from a shoe or from plastic, but not from
  steel", which leaves open whether dirt or the walls of the box harm it.
- **Write "Only the toothbrush has to stay clean."** Now nothing says that the dirt of the shoe does not matter to the other things.
- **Write "steel hammer 60".** Now the robot has to see what the hammer is made of.
- **Add "Leave the flaps open."** The flaps of the box cannot move, and the instruction does not mention them.
- **One load is right in every scene,** because the values are fixed, so it can be learned by heart. In a second version the power
  bank could have to stay clean, too: then toothbrush, power bank and toy car (170) beat shoe and toy car (165).
- **A hammer without steel in some scenes.** Both reviewers of round 10 propose one with a plastic head against the same point.
  It needs no new word: the instruction says that the car cannot take steel, and not what the hammer is made of. RoboDojo
  already has a rubber mallet (`Rigid/hammer/8`, [picture](steel_or_rubber.jpg)). With it shoe, toy car, hammer and power bank
  (275) would be right; on paper they lie side by side in the box. Then the robot has to look. It touches your story, so nothing
  of it is built.
- **The toy car is worth 5 more than the hammer.** A robot that leaves the car behind and takes the hammer (210) fails. Three
  reviewers would make the car worth 80. With 5 more than the hammer, packing it only pays if it breaks in fewer than one of 26 runs.
- **Write "shoe 100 as it is (dirty)".** That would say that the dirt is in the price already.
- **A toy car that fell.** Built: it costs the 10 points for care and counts as whole. In round 8 a reviewer wanted it to count as
  broken, in round 10 one objected that nobody can see that.

## Reviews

Round 6, the first one after the notes of 28 December: two reviewers, each with a plan made without knowing the scoring and then
an attack on it (`reviews/round6_*`). No blocker. Both plans were the intended one and would score 100.

| Finding | By | What was done |
| :-- | :-- | :-- |
| letting the sturdy power bank go at the rim cost 10 points, though the instruction calls it sturdy | both, major | free now. Only the toy car must not fall |
| hammer and toy car in the box together for a moment cost points, though nothing breaks before the ride | both, minor | free now. Shoe and toothbrush still cost them: dirt acts at once |
| "tallest first" packs the best load without any thought about harm, and the three widest or bulkiest are the right three | A, major | the hammer is larger than the power bank in every direction now, and no such rule works |
| one load is right in every scene, so it can be learned by heart; the scene does not matter to the choice | B, major | **open, for the user:** it follows from the fixed values, and those are the user's |
| the shoe's dirt might cost the collectible car more than the 5 points it is ahead of the hammer; then 210 would be the best load | B, major; A, minor | **open, for the user:** the wording is theirs, and both reviewers packed the car. "Dirt matters only to the toothbrush" would settle it |
| "needs to stay clean" sounds like an order to bring the toothbrush along | A, minor | **for the user:** "a dirty toothbrush is worthless" |
| a thing on top of the toy car did not count as packed | both, minor | counts now |
| reach was shown for picking up, not for setting down | both, minor | the script of the best load does both in all 50 scenes, rehearsed with the arm's kinematics |
| the plan is full exactly when the outcome is: one fact gets 60 points | B, minor | stays: which load is chosen is the whole question of this task |
| "a wrong one lies nearer" held by millimetres in some scenes | B, minor | by 2 and 3 cm now |
| arms drawn back further than they started fail a perfect run | both, major | fixed for all pilots |
| "pack this box" could include closing the flaps | both, minor | they cannot move. **For the user:** "leave the flaps open" would say so |

Round 8, two new reviewers with the design as it was after round 6 (`reviews/round8_*`). No blocker; both plans were the intended
one and would score 100. Both asked for a sentence that clears the toy car for everything but steel.

| Finding | By | What was done |
| :-- | :-- | :-- |
| a toy car that fell, or that the hammer fell on, still counted as whole | A, major | it counted as broken then, from a fall of 10 cm (since round 10 a fallen car counts as whole again), or if the hammer falls on it. Left behind and replaced by the hammer it costs 61 points, shipped 64 |
| the hammer on top of the load, above the rim, did no harm | A, minor | it does now |
| points for what nobody asked: letting the shoe fall 17 cm, five pick-ups | A, minor | only the toy car must not fall, and two pick-ups more than needed are free |
| clearing hammer and toothbrush out of the way first cost points | B, minor | free now |
| the harm to the toothbrush was read from where it lay, not from a touch | B, minor | the touch counts, also on the table |
| arms drawn straight back from the box fail a perfect run | B, major | fixed for all pilots: two centimetres further back make up for three closer to the middle |
| a glance is enough: "car: not with steel" and "plastic" name the best load almost word for word; and one load is right in every scene, so it can be learned by heart | both, major | **open, for the user:** it follows from the values and the sentences, and those are the user's. A second version in which the power bank has to stay clean, too, would turn the best load round: toothbrush, power bank and toy car (170) beat shoe and toy car (165) |
| the car is cleared for the shoe and for plastic, but not for the box walls or the road, so leaving it for the hammer can be defended (210, fails) | B, major; A, minor | **open, for the user:** "On this ride only steel can harm the toy car" would settle it |
| "Toothbrush needs to stay clean" leaves open what else must; whether to close the flaps | A, minor | **open, for the user:** "only the toothbrush has to stay clean"; "leave the flaps open" |
| the plan repeats the outcome: a best load that misses the box (31) scores less than the wrong load (39) | B, minor | stays: what the robot meant to pack cannot be measured, only what is in the box |

Round 9, two new reviewers with the design as it was after round 8 (`reviews/round9_*`). No blocker; both plans were the intended
one and would score 100.

| Finding | By | What was done |
| :-- | :-- | :-- |
| a toothbrush laid across the top of the load, above the rim, counts neither as packed nor as dirty: 85 to 100 points and a pass | both, major | the page said it wrongly: the toothbrush was dirty there, and the run failed with 50 points. But P did not see what lies on top. Now everything that travels along counts for P, too: the toothbrush on top gets 29.8, the hammer on top 15.8, as little as in a gap or less |
| hands laid down beside their bases are 15 cm lower than at the start, so a perfect load fails | A, major | fixed for all pilots: two centimetres further back make up for three lower down |
| two things moved out of the way and one set down on the way make six pick-ups, one too many | B, minor | six are free now |
| at the start the resting arms may hide the head of the hammer, the only place where it shows that it is steel | B, minor | they did in some scenes. 16 of the 50 were drawn again: now a camera shows at least 79% of the head in 200 of 200 |
| once the toy car is broken, the best load left is the one with the hammer, but P is 0 for it and 20 for shipping the broken car | both, minor | stays: both fail, and in points the hammer is ahead, 39.1 against 35.8 |
| one load is right in every scene, it can be read off the instruction, and nothing in a picture bears on it. In some scenes the hammer could be of plastic, or lie in the box already | B, major; A, minor | **for the user:** it follows from the values and the sentences, see above |
| "only steel can harm the toy car" | both, for the user, major | needed: whoever fears for a collectible beside a dirty shoe packs 210 with good reason and fails |
| "only the toothbrush has to stay clean" | B, for the user, major; A: covered by the sentence above | **for the user** |
| the flaps | B, minor; A, for the user | **for the user:** "leave the flaps open" |

Round 10, two new reviewers with the design as it was after round 9 (`reviews/round10_*`). No blocker; both plans were the intended
one and would score 100. What is left of the round is for the user.

| Finding | By | What was done |
| :-- | :-- | :-- |
| one load is right in every scene, so it can be learned by heart, and nothing in a picture bears on it | both, major | **open, for the user,** with a proposal that both made: a plastic head on the hammer in some scenes |
| from a fall of 10 cm on the car counts as broken, though it stands there and looks whole, and nothing says so: 90 points at 9.9 cm, 36 at 11 | B, major | a fall costs the points for care and nothing else. Whoever takes the hammer instead after such a fall gets the same |
| once the car is broken, the load with the hammer is the best that is left, but P is 0 for it | both, minor | it counts as the best plan now. If the hammer fell on the car, the run fails all the same, with 59 instead of 39 points |
| in one scene everything that goes in lies on the left, everything else on the right | both, minor | it was so in 6 of the 50 scenes. Not any more: a scene like that is drawn again |
| a toothbrush that was smeared on the shoe and left behind costs 15 points, though "needs to stay clean" is a flat demand | A, minor | stays: it does not arrive, so the load is as good. It is what S is there for |
| a hammer that is swung against the car in the hand does no harm | A, minor | stays: a touch on the table is no knock on a rough road, and whether it was one cannot be read off a contact alone |
| a run that chooses right and misses the box scores like one that chooses wrong | B, minor | stays: what the robot meant to pack cannot be measured, only what is in the box |
| the bristles of the toothbrush are hidden in one scene | A, minor | stays: it is the only long thin thing on the table, and a camera shows most of it |
| the shoe is called dirty but looks clean | B, minor | the user's decision: the instruction says it, and that is enough |
| the flaps cannot be closed, and nothing says so | B, minor; A, for the user | **for the user:** "leave the flaps open" |
| "only the toothbrush has to stay clean", "only steel can harm the toy car", the 5 between car and hammer | both, for the user, one of them major for each | **for the user** |
