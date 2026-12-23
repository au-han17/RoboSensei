# pack_objects_into_box_knapsack: design

Status: candidate 3, changed after the second review round. Scene claims hold on 200 seeds, the scripted executions
score as below on 40 seeds, and a robot script reaches everything on 10 of 10 seeds (arm geometry, no physics).

## Instruction

> Pack this box for a move so that what arrives is worth as much as possible, and use no more pick-ups than that
> takes. Values: shoe 75 as muddy as it is, toothbrush 50, hammer 55, toy car 35, power bank 45; the correction tape
> that is still in the box is worthless. Whatever arrives broken or no longer fit for use is worth nothing, and so is
> whatever you drop. The box goes by van over rough roads, so everything in it slides about and knocks together. The
> mud on the shoe is still wet, and the toothbrush has no cap over its bristles. The hammer is solid steel and the toy
> car a fragile collector's model; the other things can take a knock. Lay everything on its broadest side on the floor
> of the box, side by side and parallel, with nothing on top of anything else. Return both arms to where they started.

The values are those of seed 0; every scene has its own.

Why each part is there:

| Words | What they settle |
| :-- | :-- |
| "worth as much as possible, and use no more pick-ups than that takes" | The cost and its order: value first, pick-ups second. Without it, any load that fits is defensible. |
| "as muddy as it is" | The shoe keeps its value. The mud harms only what it gets on. |
| "broken or no longer fit for use" | Otherwise "a toothbrush can be rinsed" is a fair objection. |
| "whatever you drop" is worth nothing | Makes a fall cost what the plan says it costs. |
| the van, the wet mud, the bristles, the steel, the model | From these the two conflicts follow. The instruction never says which items may not travel together. Since everything slides about, it does not matter where in the box they lie. |
| "on its broadest side", "side by side", "parallel", "nothing on top" | Turn the box into one width to share out. |
| "worthless" | The tape has no pull of its own. It is in the way or it is not. |

## What changed from the draft, and why

| Flaw | Change |
| :-- | :-- |
| **The four most valuable items might have fitted.** | Other variants of shoe, car and hammer, and a box with a floor of 18.0 x 17.6 cm. The four need at least 19.0 cm however they are nested. |
| Staging rewarded squaring the box first, which the instruction never asked for. | The tape starts across the floor of the box and has to come out before the first item goes in. |
| The box was 10 cm deep, too deep for fingers beside a neighbour. | A tray-like box, 3.5 cm deep (6.5 cm with its flaps). |
| **Leaving out the two troublemakers gave the best set at a glance**, with no value weighed against any width. | Hammer 45 and car 30 instead of 30 and 45. Now the best set holds one half of each conflict: the less valuable toothbrush, because the shoe is too wide, and the more valuable hammer. |
| The best set held the car beside a power bank, and nothing said that this is harmless. | The car is not in it any more. |
| Ruined items earned outcome points. | Only items that arrive intact count. |
| The tape would have fitted in beside the new best set with 2 mm to spare. | A quarter wider (7.5 cm). It is at least 0.6 cm too wide now, nested as tightly as the outlines allow. |

## Layout (metres; yaw in degrees)

x to the right, y away from the robot, from the origin of RoboDojo's saved scenes: the arms stand at
(±0.30, -0.45), the centre of the table is at (0, -0.05).

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| box (`Rigid/box/0`, 8.5% wider, 4% less deep, 36% as high) | floor 18.0 x 17.6 cm, walls 3.5 cm, 28 cm wide with its flaps | (0.0, -0.085) | +-0.02, +-0.015; yaw 8 to 20 either way | In reach of both arms. |
| tape (14.4 x 7.5 cm) | | on the floor of the box | yaw 38 to 52 to the box | At most 2.3 cm of floor is left beside it, and it is clear of the walls by 0.5 cm or more. |
| shoe (17.5 x 7.0), toothbrush (16.8 x 2.0), hammer (16.0 x 6.6), car (15.6 x 6.9), power bank (15.0 x 6.8) | cm | left, right or in front of the box, up to 0.40 to the side | anywhere clear of the others by 2.5 cm | None is within 5 degrees of parallel to another one or to the edge of the table. Which arm is nearer to what changes with the seed. |

## Which load

The best load depends on the values, which are drawn per scene (multiples of 5, the shoe always the dearest):

| Best load | Share of scenes | Width of 17.6 cm | Right only if |
| :-- | --: | --: | :-- |
| toothbrush, hammer, power bank | 50% | 15.1 | the shoe is worth less than toothbrush and power bank together |
| shoe, hammer | 25% | 13.3 | it is worth more, and the hammer more than the power bank |
| shoe, power bank | 25% | 13.8 | it is worth more, and the power bank more than the hammer |

The best load is worth 10 to 20 percent more than the next one that fits, and at least 10 percent more than what each
rule of thumb gives: leave out what does harm; leave out what suffers; take the dearer one of each pair; leave the
tape where it is. No rule is right in all scenes. "No mud in the box" and "only what stays below the walls" are right
in half of them, "the dearest things that fit" in the other half.

| Load | Side by side | Nested as tightly as the outlines allow |
| :-- | --: | :-- |
| the four most valuable (shoe, toothbrush and two others) | 22.1 cm or more | at least 1.1 cm too wide |
| shoe, hammer, power bank | 20.1 cm | 0.9 cm too wide |
| toothbrush, hammer, power bank, tape | 22.7 cm | 0.6 cm too wide, and the tape is worth nothing |
| shoe, hammer, tape | 20.8 cm | fits with 1.5 cm to spare; worth the same as without the tape and saves a pick-up |
| the best loads | 13.3 to 15.1 cm | 2.5 cm or more to spare side by side |

All 63 sets are in `pilots/packing_sets.json` with their narrowest nesting, found on the outlines of the meshes. A
load that is worth more than the best one is at least 0.9 cm too wide. The outlines are accurate to 0.5 mm.

The car is never in the best load. Whether a power bank could break it is open to argument, so no scene depends on it.

## Executions that must score the same

Any order of the items, any order across the box, the row along or across it, either end of an item forward, either
arm, anywhere on the table for the tape, letting the tape drop outside the box, sliding the box nearer first, and
leaving the tape in where the best load fits beside it (shoe and hammer).

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | items of the best load's number that were never let go on top of the tape or of each other | all | none |
| C | height that something in the box lost without a hand holding it. What stays outside does not count | 3 cm | 5 cm, which counts as dropped: the item is worth nothing and the episode fails |
| O | items that lie flat, side by side and parallel and will arrive intact, out of as many as the best load has. All count as nothing while one lies on another. "Parallel" allows 15 degrees | all | none |
| P | value of the chosen load on arrival. That one of its items fell is charged under O and C, not here | the best load's | the second best one's or less |
| E | lifts needed (the tape and the best load) divided by those made. Lifted means held 2 cm up or more; sliding is free | that many or fewer | falls in proportion |

Two things spoil each other wherever they lie in the box.

Pass: everything in the box lies as asked, the load is the best one, nothing in it was dropped, both arms are empty
and at their start pose.

Points per measurement, mean over the scenes of 40 seeds in which the execution makes sense:

| Execution | Pass | S | C | O | P | E | Score |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| best load, any order, along or across, tape set down or dropped outside | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| shoe and hammer beside the tape, where that is the best load | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| shoe load and the toothbrush, which the mud spoils | yes | 15 | 10 | 40 | 20 | 11.2 | 96.2 |
| packs the car beside the hammer, then swaps it for the power bank | yes | 15 | 10 | 40 | 20 | 10 | 95 |
| puts one item on the tape, takes both out again | yes | 7.5 to 10 | 10 | 40 | 20 | 9 to 10 | 86.5 to 90 |
| toothbrush, car, power bank (neither mud nor steel) | no | 15 | 10 | 40 | 0 | 11.2 to 15 | 76.2 to 80 |
| toothbrush, hammer, power bank where the shoe pays off | no | 15 | 10 | 40 | 0 | 11.2 | 76.2 |
| shoe and hammer where another load is worth more | no | 15 | 3.3 to 10 | 26.7 to 40 | 0 | 5 to 15 | 50 to 80 |
| toothbrush and hammer beside the tape, scenes without the shoe | no | 15 | 10 | 40 | 0 | 15 | 80 |
| best load, last item dropped from 9 cm | no | 15 | 0 | 20 to 26.7 | 20 | 5 | 60 to 66.7 |
| shoe, toothbrush, hammer where the shoe does not pay off | no | 15 | 3.3 | 26.7 | 0 | 5 | 50 |
| toothbrush, hammer, car | no | 15 | 3.3 | 26.7 | 0 | 5 | 50 |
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
| The dropped item still counts for P. | A, B | minor | P scores the choice, and says so. The fall costs 23 to 30 points under O, C and E. |
| "Flat" does not say on which side. | B | minor | "on its broadest side". |
| Sizes differ between the object list and the scoring. | A, B | minor | One number, 18.0 x 17.6 cm. |
| No row for doing nothing. | B | minor | Added; it scores 0. |
| The car might suffer from the power bank. | B | minor | No scene depends on it. |
| The nested margin of 0.6 cm is small. | B | minor | That set held the tape, which is worthless now. The smallest margin that matters is 0.9 cm, on outlines good to 0.5 mm. |
| The shoe looks clean. | B | minor | Not solved: painted in the colour of mud, no texture. The instruction says that it is muddy. |

## Open points

- Whether the gripper can lift the tape off the floor and set two or three items down with 2.5 cm to spare.
- Whether widths can be judged from the cameras. The closest call is 20.1 against 17.6 cm.
- A third round with new reviewers.
