# pack_objects_into_box_knapsack: design

Status: candidate 4, changed after the third review round. Scene claims hold on 200 seeds, the scripted executions
score as below on 40 seeds, and a robot script reaches everything on 24 of 24 seeds (arm geometry, no physics). The
results from the simulator are in `rollouts.md`.

## Instruction

> Pack this box for a move so that what arrives is worth as much as possible and nothing arrives broken or unfit for
> use, with no more pick-ups than that takes. Values: shoe 65 as muddy as it is, toothbrush 55, hammer 30, toy car
> 45, power bank 25. The correction tape that is still in the box is worthless, and taking it out does not count as
> a pick-up. Whatever you drop counts as broken. The box goes by van over rough roads, so everything in it slides
> about and knocks together. The mud on the shoe is still wet: it wipes off anything smooth, but not out of
> bristles, and the toothbrush has no cap. The toy car is a fragile collector's model that can take a knock from a
> shoe or from plastic, but not from steel; everything else is sturdy and stands any knock on the way. Lay what you
> pack on the floor of the box the way it lies now, side by side and parallel, with nothing on top of anything else.
> Return both arms to where they started.

The values are those of seed 0; every scene has its own.

Why each part is there:

| Words | What they settle |
| :-- | :-- |
| "worth as much as possible", "with no more pick-ups than that takes" | The cost and its order: value first, pick-ups second. Without it, any load that fits is defensible. |
| "nothing arrives broken or unfit for use" | A load with a ruined item fails, even if the rest of it is worth as much as the best load. |
| "as muddy as it is" | The shoe keeps its value. |
| the van, the wet mud, the bristles, what the car can take | From these the two conflicts follow, and no third one. The instruction never says which items may not travel together. Since everything slides about, it does not matter where in the box they lie. |
| "whatever you drop counts as broken" | Makes a fall cost what the plan says it costs. |
| "the way it lies now", "side by side", "parallel", "nothing on top" | Turn the box into one width to share out, and settle which side is the underside. |
| the tape is "worthless", and taking it out is free | It has no pull of its own, and leaving it in where it fits is neither better nor worse. |

## What changed from the draft, and why

| Flaw | Change |
| :-- | :-- |
| **The four most valuable items might have fitted.** | Other variants of shoe, car and hammer, and a box with a floor of 18.0 x 17.3 cm. The four need at least 17.9 cm however they are nested. |
| Staging rewarded squaring the box first, which the instruction never asked for. | The tape starts across the floor of the box and has to come out before the first item goes in. |
| The box was 10 cm deep, too deep for fingers beside a neighbour. | A tray-like box, 3.5 cm deep (6.5 cm with its flaps). |
| **Leaving out the two troublemakers gave the best set at a glance**, with no value weighed against any width. | Hammer 45 and car 30 instead of 30 and 45. Now the best set holds one half of each conflict: the less valuable toothbrush, because the shoe is too wide, and the more valuable hammer. |
| The best set held the car beside a power bank, and nothing said that this is harmless. | The car is not in it any more. |
| Ruined items earned outcome points. | Only items that arrive intact count. |
| The tape would have fitted in beside the new best set with 2 mm to spare. | A quarter wider (7.5 cm). It is at least 0.6 cm too wide now, nested as tightly as the outlines allow. |
| **Shoe, hammer and power bank did fit** (found by a reviewer of round 3). With both turned by 6 degrees the power bank lies beside the hammer's handle: 15.8 of 17.6 cm. The proof had only tried items in line with the box. | The power bank is 12% longer and the car 8%, so that the hammer's head finds no room behind them, and the box is 3 mm less deep. The proof now turns every item by up to 15 degrees. |

## Layout (metres; yaw in degrees)

x to the right, y away from the robot, from the origin of RoboDojo's saved scenes: the arms stand at
(±0.30, -0.45), the centre of the table is at (0, -0.05).

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| box (`Rigid/box/0`, 8.5% wider, 6% less deep, 36% as high) | floor 18.0 x 17.3 cm, walls 3.5 cm, 28 cm wide with its flaps | (0.0, -0.085) | +-0.02, +-0.015; yaw 8 to 20 either way | In reach of both arms. |
| tape (14.4 x 7.5 cm) | | on the floor of the box | yaw 38 to 46 to the box | At most 1.6 cm of floor is left beside it, and it is clear of the walls by 0.5 cm or more. |
| shoe (17.5 x 7.0), toothbrush (16.8 x 2.0), hammer (16.0 x 6.6), car (16.8 x 6.9, 8% longer than the asset), power bank (16.8 x 6.8, 12% longer) | cm | left, right or in front of the box, up to 0.40 to the side | anywhere clear of the others by 2.5 cm | None is within 5 degrees of parallel to another one or to the edge of the table. Which arm is nearer to what changes with the seed. |

## Which load

The best load depends on the values, which are drawn per scene (multiples of 5, the shoe always the dearest):

| Best load | Share of scenes | Width of 17.3 cm | Right only if |
| :-- | --: | --: | :-- |
| toothbrush, hammer, power bank | 25% | 15.4 | the shoe is worth less than toothbrush and power bank together, the hammer more than the car |
| toothbrush, car, power bank | 25% | 15.7 | the car is worth more than the hammer that would break it, and the hammer more than the power bank: who forgets the steel takes toothbrush, hammer and car |
| shoe, hammer | 25% | 13.3 | it is worth more, and the hammer more than the power bank |
| shoe, power bank | 25% | 13.8 | it is worth more, and the power bank more than the hammer |

The best load is worth 10 to 20 percent more than the next one that fits, and at least 10 percent more than every
other load that a rule of thumb gives ("no harm": toothbrush, car, power bank; "no victims": toothbrush, hammer, power
bank, or shoe, hammer; "the dearer one of each pair": shoe, hammer).

How far a robot gets that always follows one rule, over 200 scenes:

| Habit | Passes | Mean score |
| :-- | --: | --: |
| works it out | 100% | 100 |
| always toothbrush, hammer, power bank ("only what stays below the walls") | 25% | 78 |
| the dearest first, as long as nothing harms anything | 50% | 88 |
| always shoe and hammer, or always shoe and power bank | 25% | 78, 75 |
| no mud and no steel: toothbrush, car, power bank | 25% | 74 |
| works it out, but forgets what steel does to the car | 75% | 87 |
| the dearest first, or the dearest load that fits, with no thought for mud and steel | 0% | 69 |

| Load | Side by side | Nested as tightly as the outlines allow, each item turned by up to 15 degrees |
| :-- | --: | :-- |
| the four most valuable (shoe, toothbrush and two others) | 22.1 cm or more | at least 0.6 cm too wide |
| shoe, hammer, power bank | 20.1 cm | 1.0 cm too wide |
| toothbrush, hammer, power bank, tape | 22.7 cm | 0.6 cm too wide, and the tape is worth nothing |
| shoe, hammer, tape | 20.8 cm | fits with 1.5 cm to spare; worth the same as without the tape |
| the best loads | 13.3 to 15.1 cm | 2.2 cm or more to spare side by side |

All 63 sets are in `pilots/packing_sets.json` with their narrowest nesting, found on the outlines of the meshes. A
load that is worth more than the best one is at least 1.0 cm too wide. The outlines are accurate to 0.5 mm.

The car is never in the best load. Whether a power bank could break it is open to argument, so no scene depends on it.

## Executions that must score the same

Any order of the items, any order across the box, either end of an item forward, either arm, anywhere on the table for the tape, letting the tape drop outside the box, sliding the box nearer first, and
leaving the tape in where the best load fits beside it (shoe and hammer). The row lies along the box; the shoe is too
long to lie across it. Mud that a shoe leaves behind when it is taken out again is not modelled.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | items of the best load's number that were never let go on top of the tape or of each other | all | none |
| C | height that something in the box lost without a hand holding it. What stays outside does not count | 3 cm | 5 cm, which counts as dropped: the item is worth nothing and the episode fails |
| O | value of what lies flat, side by side and parallel and will arrive intact, divided by what the best load is worth, or by what was packed if that is worth more. All counts as nothing while one item lies on another | the best load's value | nothing arrives |
| P | value of the chosen load on arrival. That one of its items fell is charged under O and C, not here | the best load's | the second best one's or less |
| E | lifts needed (one for each item of the best load) divided by those made. Lifted means held 2 cm up or more; sliding is free, and so is the tape | that many or fewer | falls in proportion |

Two things spoil each other wherever they lie in the box.

An item lies flat if its underside is at most 5 mm above that of the box. The limit was 2 cm until the films showed a car
that leaned on the tape and the toothbrush with its middle 16 mm up. In the runs recorded so far, items that were packed
properly ended 0 to 2 mm up, and those that leaned on something 11 mm or more. An item counts as let go on top of something
once it has lain there for 0.2 s. No reviewer has seen this change.

Pass: everything in the box lies as asked, the load is worth the most, nothing in it was dropped or gets ruined, both arms are empty
and at their start pose.

Points per measurement, mean over the scenes of 40 seeds in which the execution makes sense:

| Execution | Pass | S | C | O | P | E | Score |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| best load, any order, either way round, tape set down or dropped outside | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| shoe and hammer beside the tape, where that is the best load | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| packs the car beside the hammer, then swaps it for the power bank | yes | 15 | 10 | 40 | 20 | 9 | 94 |
| puts one item on the tape, takes both out again | yes | 7.5 to 10 | 10 | 40 | 20 | 7.5 to 9 | 85 to 89 |
| the same load with every item across the box, scenes without the shoe | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| shoe load and the toothbrush, which the mud spoils | no | 15 | 3.3 | 30.5 | 20 | 3.3 | 70 to 74 |
| the same, but the load was right until the toothbrush went in last | no | 15 | 6.7 | 30.5 | 20 | 6.7 | 76 to 81 |
| toothbrush, car, power bank (neither mud nor steel) where another load is worth more | no | 15 | 3.3 to 10 | 32 | 0 | 5 to 15 | 48 to 76 |
| toothbrush, hammer, power bank where the shoe pays off | no | 15 | 10 | 34 | 0 | 10 | 67 to 71 |
| shoe and hammer where another load is worth more | no | 15 | 3.3 to 10 | 33 | 0 | 5 to 15 | 50 to 76 |
| best load, last item dropped from 9 cm: the highest one, which the robot packs last (64 to 79 with a cheaper one) | no | 15 | 0 | 20 | 20 | 5 | 52 to 69 |
| toothbrush and hammer beside the tape, scenes without the shoe | no | 15 | 3.3 | 28 | 0 | 5 | 50 to 53 |
| shoe, toothbrush, hammer where the shoe does not pay off | no | 15 | 3.3 | 27 | 0 | 5 | 48 to 54 |
| toothbrush, hammer, car | no | 15 | 3.3 | 27 | 0 | 5 | 47 to 53 |
| best load on top of the tape | no | 0 | 0 | 0 | 0 | 0 | 0 |
| does nothing | no | 0 | 0 | 0 | 0 | 0 | 0 |

Every failure scores below every pass. These are scripted traces without physics.

## Reviews

Round 1 (`reviews/round1_*.md`), on candidate 1: both blind plans were the reference execution and score 100.

| Finding | From | Severity | Answer |
| :-- | :-- | :-- | :-- |
| Nothing says that the power bank leaves the car whole. | A, B | major | The car is not in the best set any more, and the instruction says what can take a knock. |
| "Leave out the two troublemakers" gives the answer; the widths only decide about the tape. | A, B | major | New values, see above. Leaving out what does harm, leaving out what suffers and keeping the dearer ones now all give 105. |
| Ruined items earn points; a failed run beats a passed one. | A, B | major | Only intact items count. The lowest pass scores 90, the highest failure 80. |
| The shoe is called muddy and looks clean. | A, B | minor | It is painted in the colour of wet mud. A texture of caked mud would be a new asset. |
| Staging looks at the first item only and charges it twice. | A, B | minor | It looks at all three, a third each. |
| The rim is lower than the fall that fails the episode. | A, B | minor | The limit is 5 cm, and the instruction says what a drop costs. |
| "Hammer beside the car" or anywhere in the box? | B | minor | Anywhere; "everything in it slides about". |
| "All pointing the same way", allowed angle. | B | minor | "Parallel", 15 degrees, either end forward. |
| Toothbrush nearly parallel to the edge of the table. | A, B | minor | At least 5 degrees for every item. |
| Rows of the table do not follow from the text; layout and margins are missing. | A, B | minor | The sub-scores, the margins and the layout are stated. |

Round 2 (`reviews/round2_*.md`), on candidate 2: both blind plans were the reference execution.

| Finding | From | Severity | Answer |
| :-- | :-- | :-- | :-- |
| Dropping the worthless tape outside the box fails the episode. | A, B | major | Only what is in the box counts for care and for a pass. A new case scores 100. |
| The best load is the same in every scene, and always what lies lowest. | A, B | major | Values differ per scene; three kinds of best load, none in more than half of the scenes. |
| "Whatever arrives dirty is worth nothing" makes the muddy shoe worthless. | A, B | major | "shoe 75 as muddy as it is"; what counts is "broken or no longer fit for use". |
| Value or few pick-ups first? | A, B | minor | "use no more pick-ups than that takes". |
| The dropped item still counts for P. | A, B | minor | P scores the choice, and says so. The fall costs 21 to 48 points under O, C and E, by what the item is worth. |
| "Flat" does not say on which side. | B | minor | "on its broadest side". |
| Sizes differ between the object list and the scoring. | A, B | minor | One number, 18.0 x 17.6 cm. |
| No row for doing nothing. | B | minor | Added; it scores 0. |
| The car might suffer from the power bank. | B | minor | No scene depends on it. |
| The nested margin of 0.6 cm is small. | B | minor | That set held the tape, which is worthless now. The smallest margin that matters is 0.9 cm, on outlines good to 0.5 mm. |
| The shoe looks clean. | B | minor | Not solved: painted in the colour of mud, no texture. The instruction says that it is muddy. |

Round 3 (`reviews/round3_*.md`), on candidate 3: both blind plans were the reference execution.

| Finding | From | Severity | Answer |
| :-- | :-- | :-- | :-- |
| What else does the mud spoil, and what else breaks the car? | A, B | major | The instruction settles every pair: mud wipes off anything smooth, and the car can take a knock from a shoe or from plastic. |
| "On its broadest side" would tip the shoe over. | A, B | major | "The way it lies now". |
| Dearest first with no thought for the mud passes in some scenes. | A | major | "Nothing arrives broken or unfit for use": a load with a ruined item fails. That habit passes in none of 200 scenes. |
| Shoe, hammer and power bank may fit after all. | B | minor, "a blocker if my estimate is right" | It was right. Longer power bank and car, and a proof that also turns the items. |
| Fewest pick-ups would mean leaving the tape in. | A, B | minor | Taking it out does not count, in the instruction and in the scoring. |
| The rule-of-thumb claim is worded as if it held for the best load too. | A, B | minor | Reworded, and the habits are listed above with their pass rates. |
| One fixed load does well (50% pass, mean 88). | B | minor | Still so, and reported above. With three kinds of best load some fixed one has to be right in a third of the scenes or more. |
| Any safe load scores 80. | A | minor | Kept. The verdict tells it from the best load; P is the only measurement that is about the choice, and 20 points are its share. |
| Mud left behind by a shoe that is taken out again. | A | minor | Not modelled, and said so above. |
| 0.1 cm to spare across the box; reach into the box. | B | minor | The row only lies along the box now, with 0.5 cm to spare. Reach is checked with the arm's geometry on 8 seeds. |

## Open points

- Whether the gripper can lift the tape off the floor and set two or three items down with 2.2 cm to spare.
- Whether widths can be judged from the cameras. The closest call is 20.1 against 17.3 cm.
- Round 4 was the last one the guide allows. Its findings are answered below, but no new reviewer has seen the result.
- The shoe is called muddy and looks clean in the pictures. A muddy texture would be a new asset, so it is a question for
  the user.

## Round 4

Both reviewers, working blind, packed the best load (100 points). No blocker, two major findings each, on the same two points.

| Finding | By | Severity | Answer |
| :-- | :-- | :-- | :-- |
| Keeping the hammer away from the power bank is prudent, and nothing rules it out. | A, B | major | The instruction says now that everything except the car is sturdy and stands any knock on the way. |
| O counts items although the instruction asks for value; a load that is never the best one averages 78, and a dearer load of two scores less than a cheaper one of three. | A, B | major | O is the value that arrives, divided by the best load's. The pack stage is done from three quarters of the best value on, so C and E no longer charge the choice again. A load of lower value scores less in every scene. |
| The car is never in a best load, so the steel rule does no work. | A, B | minor | A fourth kind of scene, a quarter of all, in which the car goes in and the hammer stays out. Forgetting the steel fails in these. |
| A row across the box is not listed as equal. | A, B | minor | Scripted, scores 100. |
| "Lay everything on the floor" can be read as all five things. | A | minor | "Lay what you pack". |
| Shoe and hammer beside the tape needs more width than the box has. | A, B | minor | The tape nests along the handle of the hammer; shown with the outlines, not in the simulator. |
| Failures and passes overlap: tape cleared late with every item (77.5) against a wrong load (up to 80). | B | minor | Wrong loads end at 76 now. An otherwise right load with a ruined toothbrush still gets up to 81. |
| The shoe looks clean. | A, B | minor | Open, see above. |
