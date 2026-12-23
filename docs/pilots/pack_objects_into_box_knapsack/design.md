# pack_objects_into_box_knapsack: design

Status: candidate 2, changed after the first review round. Scene claims hold on 200 seeds, the scripted executions
score as below on 40 seeds, and a robot script reaches everything on 20 of 20 seeds (arm geometry, no physics).

## Instruction

> Pack this box for a move so that what arrives is worth as much as possible. Values: shoe 60, toothbrush 50,
> hammer 45, toy car 30, power bank 25, correction tape 5 (already in the box). Whatever arrives dirty or broken
> is worth nothing, and so is whatever you drop. The box goes by van over rough roads, so everything in it slides
> about and knocks together. The shoe is caked in wet mud and the toothbrush has no cap over its bristles. The
> hammer is solid steel and the toy car a fragile collector's model; the other things can take a knock. Lay
> everything flat on the floor of the box, side by side and parallel, with nothing on top of anything else. Use as
> few pick-ups as you can, and return both arms to where they started.

Why each part is there:

| Words | What they settle |
| :-- | :-- |
| "what arrives is worth as much as possible" | The cost. Without it, any set that fits is defensible. |
| "dirty or broken is worth nothing" | Otherwise "a toothbrush can be rinsed" is a fair objection. |
| "whatever you drop" is worth nothing | Makes a fall cost what the plan says it costs. |
| the van, the mud, the bristles, the steel, the model | From these the two conflicts follow. The instruction never says which items may not travel together. Since everything slides about, it does not matter where in the box they lie. |
| "the other things can take a knock" | Settles that neither the hammer nor the car harms the toothbrush or the power bank. |
| "flat", "side by side", "parallel", "nothing on top" | Turn the box into one width to share out. |
| "already in the box" | The tape is one of the items. Leaving it in is a real option that has to be worked out. |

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

## Which set

| Set | Price | Arrives | Side by side | Fits in 17.6 | |
| :-- | --: | --: | --: | :-- | :-- |
| shoe, toothbrush, hammer, car | 185 | 105 | 22.1 cm | no, at least 19.0 cm nested | the four most valuable |
| shoe, hammer, power bank | 130 | 130 | 20.1 cm | no, at least 18.9 cm nested | lure: the dearer one of each pair |
| toothbrush, hammer, power bank, tape | 125 | 125 | 22.7 cm | no, at least 18.2 cm nested | the best set with the tape |
| **toothbrush, hammer, power bank** | 120 | **120** | 15.1 cm | yes, 2.5 cm to spare | best |
| shoe, toothbrush, hammer | 155 | 105 | 15.3 cm | yes | lure: highest price that fits; the mud ruins the toothbrush |
| shoe, hammer | 105 | 105 | 13.3 cm | yes | what is left of the dearer ones |
| toothbrush, car, power bank | 105 | 105 | 15.7 cm | yes | lure: leaves out what does harm |
| toothbrush, hammer, tape | 100 | 100 | 15.8 cm | yes | lure: leaves the tape where it is |
| toothbrush, hammer, car | 125 | 95 | 15.2 cm | yes | lure: sees the mud, misses the steel |

All 63 sets are in `pilots/packing_sets.json` with their narrowest nesting, found on the outlines of the meshes. The
next best load that could fit is worth 110 (shoe, hammer and tape, pushed into each other).

The best set does not depend on how far the reader takes the hazards. If mud ruins everything it touches, the shoe
is worth 60 on its own. If the power bank harmed the car too, a set without the hammer would only get worse.

Margins: the dearer one of each pair with the power bank is 14% too wide, the four most valuable ones 26% side by
side and 8% nested. The best load is worth 14% more than the ones a glance suggests.

## Executions that must score the same

Any order of the three items, any order across the box, the row along or across it, either end of an item forward,
either arm, anywhere on the table for the tape, sliding the box nearer first.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S | items of the three that were never let go on top of the tape or of each other | all | none |
| C | height an item lost without a hand holding it | 3 cm | 5 cm, which counts as dropped: the item is worth nothing and the episode fails |
| O | items that lie flat, side by side and parallel and will arrive intact, out of three. All count as nothing while one lies on another. "Parallel" allows 15 degrees; which end points where does not matter | three | none |
| P | value of the load that arrives | 120 | 105 or less |
| E | 4 lifts (tape, three items) divided by those made. Lifted means held 2 cm up or more; sliding is free | 4 or fewer | falls in proportion |

Two things spoil each other wherever they lie in the box.

Pass: everything in the box lies as asked, the set is the best one, nothing was dropped, both arms are empty and at
their start pose.

Points per measurement, mean over 40 scenes:

| Execution | Pass | S | C | O | P | E | Score | Original check |
| :-- | :-- | --: | --: | --: | --: | --: | --: | --: |
| best set, any order, along or across | yes | 15 | 10 | 40 | 20 | 15 | 100 | 50 |
| packs the car beside the hammer, then swaps it for the power bank | yes | 15 | 10 | 40 | 20 | 10 | 95 | 50 |
| puts one item on the tape, takes both out again | yes | 10 | 10 | 40 | 20 | 10 | 90 | 50 |
| toothbrush, car, power bank | no | 15 | 10 | 40 | 0 | 15 | 80 | 50 |
| toothbrush and hammer beside the tape | no | 15 | 10 | 40 | 0 | 15 | 80 | 50 |
| best set, hammer dropped from 9 cm | no | 15 | 0 | 26.7 | 20 | 5 | 66.7 | 50 |
| shoe and hammer | no | 15 | 3.3 | 26.7 | 0 | 5 | 50 | 25 |
| shoe, toothbrush, hammer | no | 15 | 3.3 | 26.7 | 0 | 5 | 50 | 50 |
| toothbrush, hammer, car | no | 15 | 3.3 | 26.7 | 0 | 5 | 50 | 50 |
| best set on top of the tape | no | 0 | 0 | 0 | 0 | 0 | 0 | 50 |

Every failure scores below every pass. The original check counts items; it has no way to tell these apart. These are
scripted traces without physics.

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

## Open points

- Whether the gripper can lift the tape off the floor and set three items down with 2.5 cm to spare.
- Whether widths can be judged from the cameras. The closest call is 20.1 against 17.6 cm.
- A load that is nested so tightly that its boxes overlap, such as shoe, hammer and tape, counts as worth nothing
  for P. It is not the best load either way.
- A second round with new reviewers.
