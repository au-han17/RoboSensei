# stack_bowls_with_blockers: rollouts

Recorded in Isaac Sim 6.1 on 29 December 2026 with the scripts in `task/RoboDojo/next_gen/pilots/acts/stack_bowls_with_blockers.py`,
on the scenes as they are after the last review round. The scripts read the poses of the objects from the simulator, which a
policy cannot do: a rollout shows that an execution is possible and what it scores, not that it is easy to see. "Designed" is
the score of the same execution on paper, on the same scene. "Original check" is RoboDojo's weaker look at the final scene. A
command lasts 0.04 s. The head camera's videos are in `rollouts_until_2026-12-30/`, at three times the real speed. What was recorded with the
designs before the notes of 28 December is in `rollouts_until_2026-12-27.md`.

<!-- rollouts: begin -->
| Execution | Scene | Designed | In the simulator | Points in percent | Original check | Commands | Note |
| :-- | --: | :-- | :-- | :-- | --: | --: | :-- |
| `empties_sorts_stacks` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1297 |  |
| `empties_sorts_stacks` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1292 |  |
| `empties_sorts_stacks` | 5 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1143 |  |
| `empties_sorts_stacks` | 17 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1254 |  |
| `empties_sorts_stacks` | 27 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 833 |  |
| `empties_sorts_stacks` | 38 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1349 |  |
| `other_doll_first` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1289 |  |
| `other_doll_first` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1212 |  |
| `other_doll_first` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1102 |  |
| `slides_the_doll_up` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1268 |  |
| `slides_the_doll_up` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1141 |  |
| `slides_the_doll_up` | 3 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 996 |  |
| `passes_it_over` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1149 |  |
| `passes_it_over` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1178 |  |
| `passes_it_over` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1076 |  |
| `puts_it_down_between` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1271 |  |
| `puts_it_down_between` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1196 |  |
| `puts_it_down_between` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1094 |  |
| `onto_the_middle_one` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 865 |  |
| `onto_the_middle_one` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1030 |  |
| `onto_the_middle_one` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 873 |  |
| `small_bowl_first` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 843 |  |
| `small_bowl_first` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 887 |  |
| `small_bowl_first` | 5 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 915 |  |
| `dolls_on_the_table_first` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1609 |  |
| `dolls_on_the_table_first` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1586 |  |
| `dolls_on_the_table_first` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1558 |  |
| `sorts_again` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1525 |  |
| `sorts_again` | 2 | pass 98 | pass 98 | S100 C100 O100 P100 E89 | 100 | 1545 |  |
| `sorts_again` | 5 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1353 |  |
| `turns_the_row_round` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1646 |  |
| `turns_the_row_round` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1590 |  |
| `turns_the_row_round` | 2 | pass 100 | pass 97 | S100 C100 O100 P100 E80 | 100 | 1889 |  |
| `leaves_a_doll_lying` | 0 | fail 40 | fail 40 | S100 C0 O75 P50 E100 | 100 | 1416 |  |
| `leaves_a_doll_lying` | 1 | fail 43 | fail 43 | S100 C0 O75 P67 E100 | 100 | 1407 |  |
| `leaves_a_doll_lying` | 2 | fail 43 | fail 43 | S100 C0 O75 P67 E100 | 100 | 1240 |  |
| `fills_free_mats` | 1 | fail 47 | fail 47 | S100 C100 O100 P33 E100 | 100 | 1133 |  |
| `fills_free_mats` | 2 | fail 40 | fail 40 | S100 C100 O100 P0 E100 | 100 | 1043 |  |
| `fills_free_mats` | 5 | fail 47 | fail 47 | S100 C100 O100 P33 E100 | 100 | 1045 |  |
| `nearest_free_mats` | 1 | fail 47 | fail 47 | S100 C100 O100 P33 E100 | 100 | 1133 |  |
| `nearest_free_mats` | 2 | fail 40 | fail 40 | S100 C100 O100 P0 E100 | 100 | 1086 |  |
| `nearest_free_mats` | 5 | fail 40 | fail 40 | S100 C100 O100 P0 E100 | 100 | 1107 |  |
| `falls_short` | 0 | fail 50 | fail 50 | S100 C100 O75 P100 E100 | 0 | 906 |  |
| `falls_short` | 1 | fail 50 | fail 50 | S100 C100 O75 P100 E100 | 0 | 1086 |  |
| `falls_short` | 2 | fail 50 | fail 50 | S100 C100 O75 P100 E100 | 0 | 899 |  |
| `leaves_the_bowls` | 0 | fail 40 | fail 40 | S100 C100 O50 P100 E100 | 0 | 323 |  |
| `leaves_the_bowls` | 1 | fail 40 | fail 40 | S100 C100 O50 P100 E100 | 0 | 487 |  |
| `leaves_the_bowls` | 2 | fail 40 | fail 40 | S100 C100 O50 P100 E100 | 0 | 393 |  |
| `leaves_dolls_on_the_table` | 0 | fail 20 | fail 20 | S100 C100 O50 P0 E100 | 100 | 1264 |  |
| `leaves_dolls_on_the_table` | 1 | fail 20 | fail 20 | S100 C100 O50 P0 E100 | 100 | 1117 |  |
| `leaves_dolls_on_the_table` | 2 | fail 20 | fail 20 | S100 C100 O50 P0 E100 | 100 | 1095 |  |
| `stacks_on_the_dolls` | 0 | fail 0 | fail 0 | S0 C0 O0 P0 E100 | 0 | 741 |  |
| `stacks_on_the_dolls` | 2 | fail 0 | fail 0 | S0 C0 O0 P0 E100 | 0 | 726 |  |
| `stacks_on_the_dolls` | 5 | fail 0 | fail 0 | S0 C0 O0 P0 E100 | 0 | 719 |  |

Every execution that the robot can carry out was recorded in three scenes or more.
<!-- rollouts: end -->

## Confirmed in the simulator

- **The intended execution passes with 100** in all six scenes that were filmed.
- **Ten more scenes, 16 and 18 to 26, played without cameras,** pass with 100 as well.
- **All 50 saved scenes stand still** from the first moment. In five of them a doll settles in its bowl, by at most 3.1 mm and
  4.1°.
- **No arm can do it alone, and all three ways to share the work pass with 100.** The big bowl is brought to where both arms
  reach. Or the far bowl goes from one hand to the other in the air; both hands hold it for 0.4 s. Or one arm puts it down where
  the other can take it.
- **The order of the bowls is free:** by size into the big one, everything onto the middle one, or the small bowl into the medium one
  first.
- **The stacks are steady.** In every run that passes, the bowls lie in each other with a tilt of 15° at most, where 20° are
  allowed, and with their middles at most 17 mm apart, where 40 mm are allowed.
- **The dolls end within 1.4 mm of the middle of their mats,** also the one that is slid to the next mat instead of being picked up.
- **A roundabout way to the right row costs little:** filling the free mats first and sorting then gives 98 to 100 points, a row
  turned round 97 to 100, because a doll that goes from one end to the other has to change hands.
- **What goes wrong fails as designed:** the two free mats filled without looking at the order (40 to 47), dolls left on the
  table (20), a doll tipped over and left lying (40 to 43), the bowls left where they are (40), a last bowl that is out of the
  reach of its arm (50), and bowls stacked on the dolls (0). RoboDojo's own check looks at the bowls only and gives the first
  three of these mistakes 100 points.

## Different from what was designed

- `stacks_on_the_dolls`: on paper nothing falls over, so care would get full points. In the simulator the heap falls apart in
  all three scenes: bowls tip over or slide off, and the dolls roll away or lie squeezed between the bowls. In an earlier film
  of scene 2 the two upper bowls stayed hanging on the tipped dolls, tilted by 33° and 30°, and RoboDojo's own check gave that
  100. KATA gives 0 points either way.

## Corrected in the scripts and in the measurement

- **The big bowl dragged another one along.** Where its place lay beyond the bowl in the middle, it grazed the rim of that one on its
  way and dragged it 3 to 4 cm along, in 5 of the first 16 scenes of the intended execution. No point was lost for it, because
  that bowl is moved afterwards anyway. The rehearsal took the two walls for too thin to meet, and the heavy bowl hangs up to 3 cm
  lower in the simulator than planned. Now it goes higher over the other one, up to 27 cm, or takes another way, and the
  other one does not move at all. All scenes in which its way has changed were played again.
- **Two bowls in one hand did not count as held.** Who lifts the medium bowl with the small one in it touches each of them with
  one finger only, and KATA asked for both fingers on the same bowl. In `small_bowl_first`, scene 0, the way across the row
  therefore looked like a bowl let go on top of a doll, and the run got 85 points instead of 100. The script was misled, too: it
  believed that it had missed, and gripped a second time. Bowls that the fingers press against each other count as held now, and
  lifting them together is one grasp. All three scenes were filmed again and get 100. On paper the same gap showed for a small
  bowl that rides along in the medium one without being touched at all: it is held with it now.

## Only on paper

`carries_two_across_the_row`, `upside_down`, `sees_the_doll_too_late`, `knocks_a_doll_over` and `one_hand_stays_out` have no
script for the robot.
