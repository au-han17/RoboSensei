# pour_liquid_into_cup_to_level: rollouts

Recorded in Isaac Sim 6.1 on 1 January 2027 with the scripts in `task/RoboDojo/next_gen/pilots/acts/pour_liquid_into_cup_to_level.py`, ten
scenes side by side in one simulator, each with its own water and its own robot; `the_big_one` and `mends_the_first_mug` in scene 0 came later, side by side with each other. The scripts read the places of the objects and the height of the
water from the simulator, which a policy cannot do: a rollout shows that an execution is possible and what it scores, not that it is easy to see.
How it goes for a robot that only has its cameras is told below. "Designed" is the score of the same execution on paper, on the same scene.
"Original check" is RoboDojo's weaker look at the final scene. A command lasts 0.04 s. The films are in `rollouts/`, at three times the real speed: on the
left the head camera, beside it the two mugs as the wrist cameras see them while the arms are at rest. What was recorded with the design before is in
`rollouts_until_2026-12-30.md`.

<!-- rollouts: begin -->
| Execution | Scene | Designed | In the simulator | Off the lines | Points in percent | Original check | Commands | Note |
| :-- | --: | :-- | :-- | :-- | :-- | --: | --: | :-- |
| `water_then_blocks` | 9 | pass 100 | pass 100 | 2.1 mm (2.1 possible, 7.1 allowed) | S100 C100 O100 P100 E100 | 100 | 2167 |  |
| `tries_and_resets` | 0 | pass 100 | pass 100 | 1.7 mm (1.8 possible, 6.8 allowed) | S100 C100 O100 P100 E100 | 100 | 3756 | one reset |
| `tries_and_resets` | 1 | pass 100 | pass 100 | 5.1 mm (1.9 possible, 6.9 allowed) | S100 C100 O100 P100 E100 | 100 | 3844 | one reset |
| `tries_and_resets` | 2 | pass 100 | pass 100 | 2.2 mm (2.2 possible, 7.2 allowed) | S100 C100 O100 P100 E100 | 100 | 3439 | one reset |
| `tries_and_resets` | 3 | pass 100 | pass 100 | 2.4 mm (2.0 possible, 7.0 allowed) | S100 C100 O100 P100 E100 | 100 | 3543 | one reset |
| `tries_and_resets` | 4 | pass 100 | pass 100 | 2.1 mm (2.1 possible, 7.1 allowed) | S100 C100 O100 P100 E100 | 100 | 3761 | one reset |
| `tries_and_resets` | 5 | pass 100 | pass 100 | 3.4 mm (1.8 possible, 6.8 allowed) | S100 C100 O100 P100 E100 | 100 | 3753 | one reset |
| `tries_and_resets` | 6 | pass 100 | pass 100 | 2.4 mm (2.1 possible, 7.2 allowed) | S100 C100 O100 P100 E100 | 100 | 1625 |  |
| `tries_and_resets` | 7 | pass 100 | pass 100 | 2.7 mm (1.9 possible, 7.0 allowed) | S100 C100 O100 P100 E100 | 100 | 3639 | one reset |
| `tries_and_resets` | 8 | pass 100 | pass 100 | 2.0 mm (1.7 possible, 6.7 allowed) | S100 C100 O100 P100 E100 | 100 | 3638 | one reset |
| `tries_and_resets` | 9 | pass 100 | pass 100 | 2.9 mm (2.1 possible, 7.1 allowed) | S100 C100 O100 P100 E100 | 100 | 3990 | one reset |
| `looks_then_resets` | 3 | pass 100 | pass 100 | 3.0 mm (2.0 possible, 7.0 allowed) | S100 C100 O100 P100 E100 | 100 | 3092 | one reset |
| `other_mug_first` | 4 | pass 100 | pass 100 | 2.1 mm (2.1 possible, 7.1 allowed) | S100 C100 O100 P100 E100 | 100 | 1720 |  |
| `blocks_in_both` | 8 | pass 100 | pass 100 | 1.7 mm (1.7 possible, 6.7 allowed) | S100 C100 O100 P100 E100 | 100 | 1880 |  |
| `mends_the_first_mug` | 0 | pass 100 | pass 94 | 1.3 mm (1.8 possible, 6.8 allowed) | S100 C40 O100 P100 E100 | 100 | 2759 | differs |
| `mends_the_first_mug` | 3 | pass 100 | pass 100 | 3.2 mm (2.0 possible, 7.0 allowed) | S100 C100 O100 P100 E100 | 100 | 2464 |  |
| `spills_one_percent` | 5 | pass 100 | pass 98 | 4.1 mm (1.8 possible, 6.8 allowed) | S100 C75 O100 P100 E100 | 100 | 1909 |  |
| `spills_3_and_makes_up` | 9 | pass 90 | pass 90 | 1.8 mm (2.1 possible, 7.1 allowed) | S100 C0 O100 P100 E100 | 0 | 2349 |  |
| `tips_out_the_surplus` | 0 | fail 40 | fail 40 | 1.0 mm (1.8 possible, 6.8 allowed) | S100 C97 O100 P0 E100 | 100 | 4019 | one reset |
| `lucky_guess` | 3 | pass 85 | pass 85 | 2.0 mm (2.0 possible, 7.0 allowed) | S0 C100 O100 P100 E100 | 100 | 1587 |  |
| `only_water` | 5 | fail 34 | fail 34 | 28.0 mm (1.8 possible, 6.8 allowed) | S100 C100 O86 P0 E100 | 100 | 1516 |  |
| `never_over` | 8 | fail 40 | fail 39 | 8.8 mm (1.7 possible, 6.7 allowed) | S100 C100 O99 P0 E100 | 100 | 1845 |  |
| `until_reached` | 5 | fail 40 | fail 40 | 8.3 mm (1.8 possible, 6.8 allowed) | S100 C100 O99 P0 E100 | 100 | 1941 |  |
| `by_height` | 1 | fail 39 | fail 38 | 12.5 mm (1.9 possible, 6.9 allowed) | S100 C100 O96 P0 E100 | 100 | 1839 |  |
| `next_best` | 2 | fail 40 | fail 40 | 7.8 mm (2.2 possible, 7.2 allowed) | S100 C100 O100 P0 E100 | 100 | 2011 |  |
| `next_best` | 9 | fail 40 | fail 40 | 8.0 mm (2.1 possible, 7.1 allowed) | S100 C100 O99 P0 E100 | 100 | 1934 |  |
| `both_small` | 4 | fail 37 | fail 37 | 17.7 mm (2.1 possible, 7.1 allowed) | S100 C100 O93 P0 E100 | 100 | 1816 |  |
| `the_big_one` | 0 | fail 40 | fail 40 | 7.9 mm (1.8 possible, 6.8 allowed) | S100 C100 O99 P0 E100 | 100 | 1778 |  |
| `everything` | 8 | fail 36 | fail 35 | 23.4 mm (1.7 possible, 6.7 allowed) | S100 C2 O89 P0 E100 | 100 | 2144 |  |
| `half_and_half` | 7 | fail 39 | fail 39 | 12.0 mm (1.9 possible, 7.0 allowed) | S100 C100 O97 P0 E100 | 100 | 1908 |  |
| `rest_in_the_bottle` | 5 | fail 40 | fail 39 | 8.8 mm (1.8 possible, 6.8 allowed) | S0 C100 O99 P0 E100 | 0 | 1872 |  |
| `tips_the_rest_out` | 4 | fail 40 | fail 39 | 2.1 mm (2.1 possible, 7.1 allowed) | S0 C0 O98 P0 E100 | 0 | 2521 |  |
| `wrong_guess` | 1 | fail 36 | fail 36 | 22.6 mm (1.9 possible, 6.9 allowed) | S0 C100 O89 P0 E100 | 100 | 1667 |  |
| `wrong_guess` | 7 | fail 40 | fail 40 | 8.1 mm (1.9 possible, 7.0 allowed) | S0 C100 O99 P0 E100 | 100 | 1603 |  |
| `same_mistake_twice` | 2 | fail 40 | fail 40 | 7.8 mm (2.2 possible, 7.2 allowed) | S100 C100 O100 P0 E100 | 100 | 3735 | one reset |
| `first_mug_6_mm_over` | 6 | fail 58 | fail 58 | 13.6 mm (2.1 possible, 7.2 allowed) | S100 C100 O96 P100 E100 | 100 | 1563 |  |
| `into_the_full_mug` | 1 | fail 26 | fail 25 | 71.5 mm (1.9 possible, 6.9 allowed) | S100 C0 O13 P100 E100 | 100 | 2014 |  |
| `pours_10_percent_beside` | 6 | fail 30 | fail 30 | 18.4 mm (2.1 possible, 7.2 allowed) | S100 C0 O76 P0 E100 | 0 | 1914 |  |
| `one_mug_only` | 0 | fail 21 | fail 21 | 77.6 mm (1.8 possible, 6.8 allowed) | S0 C100 O52 P0 E100 | 0 | 825 |  |

Of the executions that the robot can carry out, fewer than three rollouts: `water_then_blocks` (1), `looks_then_resets` (1), `other_mug_first` (1), `even_share` (0), `blocks_in_both` (1), `mends_the_first_mug` (2), `first_mug_2_mm_off` (0), `spills_one_percent` (1), `spills_3_and_makes_up` (1), `tips_out_the_surplus` (1), `lucky_guess` (1), `only_water` (1), `never_over` (1), `until_reached` (1), `by_height` (1), `next_best` (2), `both_small` (1), `the_big_one` (1), `everything` (1), `half_and_half` (1), `rest_in_the_bottle` (1), `tips_the_rest_out` (1), `wrong_guess` (2), `same_mistake_twice` (1), `first_mug_6_mm_over` (1), `into_the_full_mug` (1), `pours_10_percent_beside` (1), `one_mug_only` (1).
<!-- rollouts: end -->

## Confirmed in the simulator

- **The intended way passes in ten of ten scenes with 100 points.** Both mugs together end 1.7 to 5.1 mm off the lines, which is at most 3.2 mm more than the least that is possible there; 5 mm are allowed. At most 0.1%
  lands beside the mugs, and at most 0.5% stays in the bottle. Both attempts together take 138 to 160 s of robot time. In scene 6 no block is needed: there the episode is over, and passed, as soon as both arms are back
  after the first pour, so that film shows one attempt of 65 s and no reset.
- **What is meant to count the same does.** The right blocks at the first try, blocks into dry mugs after the reset, blocks in both mugs, the mugs exchanged, and the surplus of an overfilled first mug poured back into the
  other one: 100 points each, but for pouring back in scene 0, which spills and gets 94 (see below).
- **Every mistake fails, with the points of the design to within one point.** RoboDojo's own check of the last picture gives full marks to 16 of these 20 runs.
- **All 65 blocks that were let go over a mug lie flat in it.**
- **All 50 saved scenes stand still.** While they settled no object moved by more than 3 mm or 3 degrees.
- **The level that counts is the one that is seen.** In 36 mugs, from 4.7 mm below to 3.9 mm above the line, the drawn water stood at the counted height in the picture of the resting wrist
  camera. A small block raises it by 10.1 mm and the big one by 25.7 mm, as designed.
- **Every scene has its own water.** With ten scenes side by side none disturbs another. One scene was reset while the water of three others was in the air: there nothing moved, and it went
  on falling afterwards. The bottle came back within 0.11 mm, with all its water.
- **What is too much runs over.** Of a mug filled beyond its rim 52.7 ml ran over where 52.6 ml were calculated, and a mug that is tipped over empties.

## Different from what was designed

- **The bottle has to be tipped to about 150 degrees to run dry.** At 124 degrees, as the paper design had it, 3 to 4% stays inside. The scripts go to 152 degrees; then at most 0.7% is left.
- **Water runs on after the bottle has stopped turning,** for some seconds. The scripts allow for it. Whoever looks too early pours too much, see below.
- **The bottle swings in a hand that points down.** Held that way, by 25 degrees, it turned in the fingers while it was tipped, and its mouth moved by 1 to 3 cm. A mug that is lifted like this swings, too, by up to 16
  degrees. The scripts here see it and correct it. Asked through the tools the script cannot, and 4 and 18% of the liquid fell beside the second mug of scene 1 in two runs. The scripts take a level hand first now, which 49 of
  the 50 saved scenes allow: 0.0% beside in the same scene.
- **The bottle hints at how much is in it.** It begins to run at 98.0 to 101.7 degrees, the later the less there is: 24 ml for each degree. But the same amount begins to run up to a degree earlier or
  later, which is 7 mm of water level, and two neighbouring sets of blocks lie 4 to 10 mm apart. So it is a hint and no answer.
- **Spilling a given amount takes a steady hand, too.** The scripts that are to miss the mug for a moment lost 11 to 19% at first, where 3 and 10 were meant, as the water ran on after them. Now they tip by a twentieth of a degree
  at a time and lose 1.5, 3.5 and 9.9%, where 1, 3 and 10 are meant. The half percent too much is why `spills_one_percent` gets 98 points and not 100.
- **Whoever has overfilled the first mug and then looks at the other one alone picks other blocks.** A first version of `first_mug_6_mm_over` did that. With 6.6 mm too much in the first mug, a small block in the second one brings both
  together from 15.3 to 7.9 mm. That is as close as this robot can still come without pouring back, but no block at all was the best choice for this amount of liquid: 40 points instead of the 58 that the right blocks get. Both fail.
- **Pouring from one mug into the other needs a hand that holds the mug level.** So it does in scene 3: 0.5% lands beside, 100 points. In scene 0 the arm gets there only with a hand that points down by 25 degrees.
  The mug swings in it as it is tipped, and 2.2% lands beside: 94 points. In scene 7 (12 degrees) the mug swung by 13 degrees while it was carried and by 20 more when it was tipped, 2.1% fell beside the other mug, and the
  script did not find its way back. That run was stopped at 32 points and is not in the table.

## Corrected on the way

- **Pouring the surplus onto the table on purpose passed with 100 points** in the first recording: 1.0% on the table, which care lets go free, brought both mugs to within 0.5 mm of the lines. Now it fails with 40 points; `design.md` tells
  how it is told from an accident.
- **The red line was missing in some scenes** as long as it lay 0.2 mm inside the glass: with ten scenes side by side the renderer left it out in three of them. It lies 0.8 mm inside now, and is whole in all ten.
- **The water of one scene stood still or ran like honey** for a second or two when the particles of other scenes were switched on or off at that moment. Three first mugs of ten got 8 to 23 mm too much. Resting
  water is put aside now, and nothing is switched off: 0 of 56 pours were wrong afterwards, 18 of 31 before.
- **A small block could stay standing on its rim** when it was let go 4 mm beside the middle. The edges of the blocks are bevelled now and the mug has a funnel under its rim; all blocks lie flat in the end.

## Through the agents' tools

The tools are what a language model gets: it asks for movements of a hand and for pictures, one call after the other.

**The intended script, asked through the tools, passes in ten of ten scenes with 100 points.** It makes one call for each movement, 1,514 to 1,682 for both attempts, which take 434 to 492 s of robot time. It knows where the
objects are and is told the height of the water, which a model is not. How the bottle sits in the fingers it cannot see. Both mugs together end 1.9 to 2.8 mm off the lines, where 1.7 to 2.2 mm is possible. At most 0.1% lands
beside the mugs, and at most 0.8% stays in the bottle.

**Players that only look.** They are programs, too, but with nothing except the pictures. They round every place to half a centimetre, read the level from the resting wrist camera and play one attempt, without the reset. Nine of
ten finished it; the tenth poured until the mug ran over. Two had pushed the big block aside with the hand and gripped where it had been. The other seven chose the best blocks. Two of them passed with 100 points, 1.7 and 1.8 mm
off the lines. Five had filled the first mug 3.6 to 6.4 mm too high and ended 7.9 to 13.0 mm off, where 6.7 to 7.2 mm is allowed: 58 to 60 points. The water runs on for some seconds after the bottle has stopped, and they looked
too early. The level read by colours alone was right to within 1 mm in 13 of 19 mugs, and 2.5 mm off at worst. Players that wait longer before they look were started in five scenes and not played to the end.

## Only on paper

`one_hand_stays_out`, `lifts_the_blocks_first` and `lifts_them_again_and_again` have no script for the robot.

