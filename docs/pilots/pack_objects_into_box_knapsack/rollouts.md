# pack_objects_into_box_knapsack: rollouts

Recorded in Isaac Sim 6.1 on 30 December 2026 with the scripts in
`task/RoboDojo/next_gen/pilots/acts/pack_objects_into_box_knapsack.py`. The scripts read the poses of the objects from the simulator,
which a policy cannot do: a rollout shows that an execution is possible and what it scores, not that it is easy to see. "Designed"
is the score of the same execution on paper, on the same scene. "Original check" is RoboDojo's weaker look at the final scene. A
command lasts 0.04 s, and the five minutes are 7500 of them. The head camera's videos are in `rollouts/`, at three times the real
speed. What was recorded with the designs before is in `rollouts_until_2026-12-30.md` and `rollouts_until_2026-12-27.md`.

<!-- rollouts: begin -->
| Execution | Scene | Designed | In the simulator | Points in percent | Original check | Commands | Note |
| :-- | --: | :-- | :-- | :-- | --: | --: | :-- |
| `best_load` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1034 |  |
| `best_load` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1090 |  |
| `best_load` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1047 |  |
| `best_load` | 4 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1049 |  |
| `best_load` | 9 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 966 |  |
| `tries_the_dearest_first` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1451 |  |
| `tries_the_dearest_first` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1504 |  |
| `tries_the_dearest_first` | 3 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 1530 |  |
| `drops_the_car` | 0 | pass 90 | pass 90 | S100 C0 O100 P100 E100 | 100 | 1155 |  |
| `drops_the_car` | 1 | pass 90 | pass 90 | S100 C0 O100 P100 E100 | 100 | 1200 |  |
| `drops_the_car` | 3 | pass 90 | pass 90 | S100 C0 O100 P100 E100 | 100 | 1119 |  |
| `one_thing_between` | 1 | fail 37 | fail 37 | S100 C100 O93 P0 E100 | 100 | 1263 |  |
| `one_thing_between` | 2 | fail 37 | fail 37 | S100 C100 O93 P0 E100 | 100 | 1092 |  |
| `one_thing_between` | 3 | fail 37 | fail 37 | S100 C100 O93 P0 E100 | 100 | 1067 |  |
| `toothbrush_next_to_the_shoe` | 0 | fail 30 | fail 30 | S100 C100 O74 P0 E100 | 100 | 1129 |  |
| `toothbrush_next_to_the_shoe` | 1 | fail 30 | fail 30 | S0 C100 O74 P0 E100 | 100 | 981 |  |
| `toothbrush_next_to_the_shoe` | 3 | fail 30 | fail 30 | S100 C100 O74 P0 E100 | 100 | 1042 |  |
| `leaves_the_dirty_shoe` | 0 | fail 34 | fail 34 | S100 C100 O84 P0 E100 | 0 | 714 |  |
| `leaves_the_dirty_shoe` | 1 | fail 34 | fail 34 | S100 C100 O84 P0 E100 | 0 | 667 |  |
| `leaves_the_dirty_shoe` | 2 | fail 34 | fail 34 | S100 C100 O84 P0 E100 | 0 | 695 |  |
| `dearest_by_width` | 0 | fail 35 | fail 35 | S100 C100 O86 P0 E100 | 0 | 842 |  |
| `dearest_by_width` | 1 | fail 35 | fail 35 | S100 C100 O86 P0 E100 | 0 | 712 |  |
| `dearest_by_width` | 2 | fail 35 | fail 35 | S100 C100 O86 P0 E100 | 0 | 684 |  |
| `tape_on_top` | 0 | fail 56 | fail 56 | S100 C100 O90 P100 E100 | 100 | 1168 |  |
| `tape_on_top` | 1 | fail 56 | fail 56 | S100 C100 O90 P100 E100 | 100 | 1225 |  |
| `tape_on_top` | 3 | fail 56 | fail 56 | S100 C100 O90 P100 E100 | 100 | 1125 |  |
| `bank_on_top` | 0 | fail 34 | fail 34 | S100 C100 O84 P0 E100 | 100 | 990 |  |
| `bank_on_top` | 1 | fail 34 | fail 34 | S100 C100 O84 P0 E100 | 100 | 873 |  |
| `bank_on_top` | 2 | fail 34 | fail 34 | S100 C100 O84 P0 E100 | 100 | 886 |  |
| `misses_the_box` | 0 | fail 32 | fail 32 | S100 C100 O80 P0 E100 | 0 | 1039 |  |
| `misses_the_box` | 1 | fail 32 | fail 32 | S100 C100 O80 P0 E100 | 0 | 887 |  |
| `misses_the_box` | 2 | fail 32 | fail 32 | S100 C100 O80 P0 E100 | 0 | 994 |  |

Every execution that the robot can carry out was recorded in three scenes or more.
<!-- rollouts: end -->

## Confirmed in the simulator

- **The intended execution passes with 100** in all five scenes that were filmed. It takes 39 to 44 s of the five minutes; the rest is time
  to think.
- **More scenes without cameras:** the first version of the script passed with 100 in seven of ten, scenes 10 to 17, 19 and 20. In 10, 13
  and 17 it chose the right things and failed with its hands (see "Corrected in the scripts"). The repaired script is being tested.
- **All 50 saved scenes stand still** from the first moment. Nothing moves by 3 mm or turns by 3°.
- **Trying the four dearest things first costs time and nothing else.** In `tries_the_dearest_first`, toothbrush, power bank and toy car
  go into the box, the toy car comes out again, and hammer and shoe go in. The run passes with 100 and takes 20 s longer.
- **The order in the box counts.** The right four things get 37 points if only the hammer lies between shoe and toothbrush, and 30 if the
  two lie side by side. RoboDojo's own check looks only at what is in the box, and gives both 100.
- **What lies on top of something else fails:** the worthless tape on the power bank with 56 points, the power bank on the toy car
  with 34. RoboDojo's own check gives both 100.
- **Three things in the box are not enough,** whichever they are: shoe, toy car and toothbrush get 35, toy car, power bank and
  toothbrush 34, and the best four with the hammer beside the box 32.
- **A toy car dropped on the table** costs 10 points. The run passes with 90.

## Different from what was designed

- **The box slides by up to 27 mm** while things are pushed together in it, because it is light. It never tips by more than 1.2°. The
  scripts look where it stands and go on from there. The scoring does not ask where the box stands.
- **Side by side can mean touching.** In `toothbrush_next_to_the_shoe`, scene 1, the toothbrush really touches the shoe, so its preparation
  counts 0 instead of 100. The run fails anyway, and preparation counts only after a pass, so the score is the designed one.

## Corrected in the scripts

The box is as narrow as the task wants it, and that makes the handwork hard. In every one of these runs the robot had chosen the right
things and failed with its hands:

- **The hand could not rise after a push.** The box had slid along, and the arm was stretched further than in the rehearsal. The hand
  now goes back along its way until it can rise.
- **The shoe leaned on the toothbrush** where the two lie side by side on purpose. The toothbrush is pushed to the wall first now.
- **The toothbrush jumped up** when three things were pushed together at once: the power bank turned, and one end of the toothbrush caught
  at the wall. The row is pushed together in two steps now.
- **The power bank slipped out of a fast hand,** held 6 mm beside its middle. It is carried as slowly as the hammer now.
- **No grip reached the last place,** after the box had slid 1 cm towards the shoe. The row begins at the other wall now, so that what
  goes in last ends up on the side from which it is taken.

## Only on paper

The other 24 executions have no script for the robot. Some leave its fingers too little room, such as `bank_next_to_the_shoe`, the second
of the two best orders. Others are about the clock, such as `runs_out_of_time`. The clock itself ran when the tools for coding agents
were tested with this task ([agents.md](../../agents.md)).
