# RoboDojo on Isaac Sim 6.1 compared with 5.1

Status 2026-12-26: reset and observation compared for all 54 configs, replays of identical commands for all 42 base
tasks.

**Short answer.** With the same saved layout, 6.1 builds the same scene as 5.1: same objects, sizes, masses, friction,
joint order, camera poses and lenses. In 43 of 54 configs every object also comes to rest in the same place within
2 mm and 1 degree. In nine configs one or a few objects that roll or tip while settling end up a little elsewhere. The two
`fold_clothes` configs are a different experiment on 6.1, because Isaac Sim removed the cloth model that 5.1 uses.
With identical commands the arms move the same within 0.03 mm, the same objects are lifted, and contacts, reward and
score change at the same commands in all 42 tasks. One difference in the physics was found: a bad grip, on the round top of
a nesting doll, squeezes the doll out on 6.1 and not on 5.1.

**The cameras stood still on 6.1 until 24 December 2026.** Every picture after the first showed the start of the
episode, in every task without liquid or cloth. A policy evaluated before that fix was blind. It is fixed now, see the
first row of the table of differences.

What this does not cover: a comparison of the pictures themselves. Isaac Sim 5.1 crashes as soon as it renders on this machine (driver
595.112.07), in a container as well, so 5.1 ran without images. No trained policy was run either.

### Isaac Sim 5.1 in Docker: tried on 26 December 2026, crashes the same way

A script that renders one picture of a cube was started in NVIDIA's image `nvcr.io/nvidia/isaac-sim:5.1.0`, with the GPU
passed through:

```bash
contrib/isaacsim61/docker51/test.sh
```

It ends with a segmentation fault in `librtx.scenedb.plugin.so` while it starts, at the same place as without Docker. A
container brings its own Isaac Sim but uses the driver of the machine, so the fault stays: `nvidia-smi` inside shows
595.112.07. The fault is known for drivers of the 595 series ([discussion 648](https://github.com/isaac-sim/IsaacSim/discussions/648),
and [issue 619](https://github.com/isaac-sim/IsaacSim/issues/619) inside the official container). NVIDIA tested 5.1 with
580.65.06 and 6.1 with 595.58.03, so going back to 580 for 5.1 may break 6.1 on the same machine; that was not tried.

What is left: a second machine with driver 580 for the pictures of 5.1, or doing without them. Without rendering 5.1 runs
here without Docker, which is how everything below was measured.

## How it was measured

| | |
| :-- | :-- |
| Versions | 5.1.0 from the `main` checkout in `dojo`, 6.1.0 from this repository in `dojo6`, both with Isaac Lab 0.54.3 |
| Scenes | the saved evaluation layouts of seed 0, three per config, each reset through the normal evaluation entry point |
| Compared | about 65 quantities per config: poses after settling, sizes, masses, inertia, friction, contact offsets, collision shapes, joint limits, stiffness and order, solver settings, camera poses and lenses, observation keys, shapes and types |
| Tolerance | 2 mm and 1 degree for settled poses; 0.1% for sizes, masses and joint properties, 1% for inertia; none for names, order, shapes and types |
| Repeats | every layout was reset twice. Within one version the results are identical to the last digit |
| Sensitivity | on 5.1 alone, every object was started 0.1 mm higher. This shows how much of a difference chance decides |

```bash
python3 contrib/isaacsim61/parity/run.py                      # capture both versions
python3 contrib/isaacsim61/parity/run.py --versions 5.1 --nudge 0.0001 --tasks <a,b>
python3 contrib/isaacsim61/parity/compare.py --json comparison.json
python3 contrib/isaacsim61/parity/compare.py --versions 5.1,5.1-nudged --json sensitivity.json
python3 contrib/isaacsim61/parity/summary.py comparison.json sensitivity.json
python3 contrib/isaacsim61/parity/moving_picture.py push_T align_blocks   # do the cameras follow the arms?
```

## Differences

| Task or module | What differs | Size | Cause | Fix, or why there is none | Affects scores |
| :-- | :-- | :-- | :-- | :-- | :-- |
| all tasks without liquid or cloth | the cameras show the start of the episode for ever | in `push_T` 0.0% of the head camera's pixels change while a hand moves 24 cm; 8.9% after the fix, and 6 to 15% in all 54 configs | without Fabric, PhysX has to write poses to the stage for the renderer. At run time `/physics/updateToUsd` is on in 5.1 and off in 6.1, with the same RoboDojo code. Only the liquid and cloth objects switched it on themselves. The validator sends zero actions, so nothing moved and nobody could see it | **fixed** in `env/environment/base_env.py`; `parity/moving_picture.py` checks it | yes: a policy that uses the cameras would fail. Replays and poses were never affected: five replays from before and after the fix agree to the last digit |
| `fold_clothes`, `fold_clothes_random` | the cloth | outline after settling differs by 18 to 27 mm | Isaac Sim 6.1 removed particle cloth. The port uses surface deformables with its own stiffness and damping | none possible: the old model is gone. Results on 6.1 must be reported as a different environment | yes |
| `fold_clothes_random` | friction, contact offsets and inertia of the 77 rigid objects cannot be read back on 6.1 | - | reloading the cloth replaces the physics stage, which leaves the reading interface without its view | not needed by the task; the values are set from the same files | not known |
| `pour_liquid_into_cup`, `pour_liquid_into_cup_random` | number of water particles | 6047 instead of 6072 | newer scipy drops grid points that lie exactly on the hull in single precision | **fixed** in `env/scene_manager/objects/fluid.py`, commit `1224f04`; measured again: no difference | would have: the score counts particles |
| `sort_nesting_dolls_by_size`, perhaps every task with weak grips | fingers that close on the round top of a doll squeeze it out | it rolls 120 to 296 mm away in 5 of 5 runs on 6.1; it stays within 16 mm in 6 of 6 on 5.1 | the newer PhysX: every setting of the physics scene and of the robots' bodies, shapes and joints that concerns contacts, friction, drives or the solver is equal in both versions (`engine` in `parity/capture.py`) | none: there is no setting left to correct | possibly: a grip that barely holds on 5.1 may fail on 6.1. Grips that lift an object do so on both, see below |
| `make_toast`, `make_toast_random` | the bread leans differently in its rack | 7.1 mm, 7.8 degrees | chance: 5.1 alone moves it by 7.2 mm and 8.1 degrees when it starts 0.1 mm higher | none | start pose only |
| `make_toast_random`, `stack_bowls_random`, `fold_clothes_random` | one or two loose background objects | up to 8.6 mm, 11 degrees | they tip while settling | none | no, they are not part of the task |
| `pour_balls_into_vase` | balls in the cup | 17 mm, any angle | chance: 24 mm on 5.1 alone | none | start pose only |
| `fill_egg_holder` | eggs roll a little further | 7.9 mm, 25 degrees; 0.9 mm and 3.5 degrees on 5.1 alone | contact solver of the newer PhysX | none found: shapes, mass, inertia, friction, offsets and solver settings are equal | start pose only |
| `match_and_pick_from_conveyor` | one puppet in one of three layouts tips over differently | 13 mm, 29 degrees; 0.3 mm on 5.1 alone | the same | none found | start pose only |
| `play_Xylophone` | the mallet rolls in one layout | 1.3 mm, 8 degrees; 0.9 degrees on 5.1 alone | the same | none found | start pose only |
| `deposit_coin` | a coin | 1.1 mm, 2.4 degrees | chance: 1.2 mm and 3.4 degrees on 5.1 alone | none | start pose only |
| `pick_from_conveyor_by_image` | a figurine | 1.1 degrees, under 1.2 mm | the same as for the eggs | none found | start pose only |
| both conveyor tasks | a loose end panel of the conveyor | 2.4 mm in every layout | it is a separate body of the asset that settles | none needed: it is 1.7 m away, out of reach | no |

"Start pose only" means that the object is where the layout puts it within these numbers, and that a policy sees it there
in its images. No other effect on the episode was found.

## Identical commands

One sequence of joint commands per task was planned on 5.1 and played on both versions through the same entry point a
policy uses. Both arms first swing freely above the table, then each picks the nearest object from above, lifts it 12 cm
and lets go. In `imitate_sorting_sequence`, `make_kong` and `play_tic_tac_toe` the recorded demonstration runs first. These are not attempts at the
task: they are meant to make the same contacts in both versions. Scene of layout 0.

What it shows:

- **Arms.** Moving freely, every link is within 0.03 mm on both versions, so control, joint order and gripper commands act the
  same. While a hand pushes against something it can be a few centimetres off for a moment.
- **Grasps.** An object that one version lifts is lifted by the other. The height is the same within 5 mm, except where the
  object hangs differently in the fingers: a mug by 10 mm, the mallet of the xylophone by 14 mm.
- **Contacts, reward and score** change at the same commands (within 3 of 25 per second) in every task.
- **Objects** that are dropped, pushed or tipped come to rest a little elsewhere, by more than 5 mm on the way in 15 of 42
  tasks. How much of that is chance was measured on 5.1 alone: once with all objects started 0.1 mm higher, and where the gap
  between the versions was clearly larger than that, four more times with both shoulders turned by 1 or 2 milliradians, which
  shifts the hand by 0.5 to 1 mm. Ten tasks need no second look. The other five:

| Task | 5.1 to 6.1 | 5.1 alone, five variants | Verdict |
| :-- | :-- | :-- | :-- |
| `sort_nesting_dolls_by_size` | a doll rolls 296 mm away | 0 of 6 roll away; the doll ends within 16 mm of its place | **different physics**: turned the same way, 6.1 squeezes the doll out in 5 of 5 runs (120 to 296 mm). The fingers close on its round top, 3.5 cm below the tip |
| `make_kong` | a tile differs by 27 mm for a moment, by 2 mm at the end | 1.4 mm | the support arm tips the tile in both; it falls about 0.1 s earlier on 6.1 and lies in the same place |
| `pour_liquid_into_cup` | a mug that is pushed ends 12 mm apart | up to 31 mm | chance |
| `classify_objects_by_language` | a dropped toy rolls 17 mm further | the toy once stands instead of falling (45 mm), a car ends up to 15 mm apart | chance: 6.1 shows the same two endings |
| `play_Xylophone` | the mallet hangs 14 mm higher in the fingers, ends 10 mm apart | up to 8 mm at the end | about chance |

<!-- replays: begin -->
| Task | Commands | Arm links, moving freely | Arm links, handling objects | Objects, largest gap | The same on 5.1 alone | Raised by left, right arm on 5.1 and 6.1 | Contacts, reward and score |
| :-- | --: | --: | --: | --: | --: | :-- | :-- |
| `align_blocks` | 78 | 0.00 mm | 0.08 mm | 0.1 mm |  | 13 and 13 mm, - | the same |
| `arrange_largest_number` | 208 | 0.00 mm | 4.38 mm | 4.4 mm | 9.4 mm | 0 and 0 mm, 1 and 0 mm | the same |
| `build_tower` | 214 | 0.00 mm | 0.11 mm | 1.4 mm |  | 118 and 118 mm, 118 and 118 mm | the same |
| `classify_objects` | 212 | 0.00 mm | 3.30 mm | 17.2 mm | 17.0 mm | 1 and 1 mm, 118 and 118 mm | the same |
| `classify_objects_by_language` | 217 | 0.00 mm | 1.20 mm | 29.7 mm | 6.0 mm | 118 and 118 mm, 119 and 119 mm | the same |
| `cover_blocks` | 221 | 0.00 mm | 0.00 mm | 0.0 mm |  | 118 and 118 mm, 118 and 118 mm | the same |
| `deposit_coin` | 124 | 0.00 mm | 0.06 mm | 0.4 mm |  | 1 and 1 mm, - | the same |
| `fasten_screws` | 211 | 0.00 mm | 0.05 mm | 3.5 mm |  | 118 and 118 mm, 118 and 118 mm | the same |
| `fill_egg_holder` | 230 | 0.00 mm | 25.55 mm | 22.1 mm | 22.4 mm | 0 and 0 mm, 118 and 118 mm | the same |
| `fill_pen_holder` | 232 | 0.00 mm | 0.00 mm | 0.5 mm |  | 0 and 0 mm, 1 and 1 mm | the same |
| `fold_clothes` | 30 | 0.03 mm | 0.00 mm | 0.0 mm |  | -, - | the same |
| `general_pickup` | 200 | 0.00 mm | 0.00 mm | 0.0 mm |  | 0 and 0 mm, 0 and 0 mm | the same |
| `hang_mugs` | 214 | 0.00 mm | 37.96 mm | 22.2 mm | 17.8 mm | 108 and 118 mm, 117 and 118 mm | the same |
| `imitate_sorting_sequence` | 705 | 0.00 mm | 11.07 mm | 21.9 mm | 36.9 mm | 118 and 117 mm, 118 and 118 mm | the same |
| `insert_key` | 237 | 0.00 mm | 0.00 mm | 0.1 mm |  | 0 and 0 mm, 0 and 0 mm | the same |
| `insert_tubes` | 227 | 0.00 mm | 3.99 mm | 37.0 mm | 70.0 mm | 118 and 118 mm, 0 and 0 mm | the same |
| `make_kong` | 279 | 0.01 mm | 19.60 mm | 27.5 mm | 0.5 mm | 118 and 118 mm, 118 and 118 mm | the same |
| `make_toast` | 227 | 0.00 mm | 0.37 mm | 7.1 mm | 7.2 mm | 1 and 0 mm, 0 and 0 mm | the same |
| `match_and_pick_from_conveyor` | 134 | 0.00 mm | 0.00 mm | 3.5 mm |  | -, 0 and 0 mm | the same |
| `organize_table` | 243 | 0.00 mm | 8.95 mm | 31.1 mm | 150.6 mm | 2 and 2 mm, 117 and 117 mm | the same |
| `pack_objects_into_box` | 229 | 0.00 mm | 0.08 mm | 4.5 mm |  | 0 and 0 mm, 0 and 0 mm | the same |
| `pick_from_conveyor_by_image` | 278 | 0.00 mm | 0.00 mm | 4.4 mm |  | 0 and 0 mm, 0 and 0 mm | the same |
| `play_Xylophone` | 122 | 0.00 mm | 2.97 mm | 40.8 mm | 16.3 mm | 88 and 102 mm, - | the same |
| `play_stacking_toy` | 226 | 0.00 mm | 0.43 mm | 2.6 mm |  | 0 and 0 mm, 0 and 0 mm | the same |
| `play_tic_tac_toe` | 206 | 0.00 mm | 0.00 mm | 0.0 mm |  | 0 and 0 mm, 0 and 0 mm | the same |
| `plug_in_charger` | 222 | 0.00 mm | 1.03 mm | 1.2 mm |  | 118 and 118 mm, 0 and 0 mm | the same |
| `pour_balls_into_vase` | 130 | 0.00 mm | 23.03 mm | 70.6 mm | 139.0 mm | -, 135 and 131 mm | the same |
| `pour_by_language` | 217 | 0.00 mm | 0.21 mm | 3.8 mm |  | 93 and 93 mm, 90 and 88 mm | the same |
| `pour_liquid_into_cup` | 250 | 0.00 mm | 6.30 mm | 13.6 mm | 3.5 mm | 0 and 0 mm, 2 and 5 mm | the same |
| `press_by_number` | 218 | 0.00 mm | 0.11 mm | 0.0 mm |  | 0 and 0 mm, 0 and 0 mm | the same |
| `push_T` | 130 | 0.00 mm | 0.09 mm | 0.0 mm |  | 0 and 0 mm, - | the same |
| `put_bottles_into_dustbin` | 292 | 0.00 mm | 0.02 mm | 13.1 mm | 8.0 mm | 0 and 0 mm, 119 and 119 mm | the same |
| `solve_equation` | 228 | 0.00 mm | 0.01 mm | 0.0 mm |  | 0 and 0 mm, 0 and 0 mm | the same |
| `sort_nesting_dolls_by_size` | 219 | 0.00 mm | 41.14 mm | 331.0 mm | 3.3 mm | 7 and 11 mm, 118 and 118 mm | the same |
| `stack_blocks` | 115 | 0.00 mm | 0.00 mm | 0.0 mm |  | -, 118 and 118 mm | the same |
| `stack_blocks_by_language` | 232 | 0.00 mm | 0.06 mm | 1.9 mm |  | 118 and 118 mm, 118 and 118 mm | the same |
| `stack_bowls` | 239 | 0.00 mm | 0.01 mm | 2.3 mm |  | 95 and 95 mm, 95 and 96 mm | the same |
| `store_laptop_and_headphones` | 230 | 0.00 mm | 0.19 mm | 1.2 mm |  | 1 and 1 mm, 0 and 0 mm | the same |
| `store_tools_in_toolbox` | 231 | 0.00 mm | 8.61 mm | 21.8 mm | 29.2 mm | 118 and 118 mm, 112 and 112 mm | the same |
| `swap_T` | 220 | 0.00 mm | 0.16 mm | 0.0 mm |  | 118 and 118 mm, 0 and 0 mm | the same |
| `swap_blocks` | 231 | 0.00 mm | 1.86 mm | 3.0 mm |  | 118 and 118 mm, 117 and 118 mm | the same |
| `sweep_blocks` | 212 | 0.00 mm | 0.01 mm | 0.0 mm |  | 0 and 0 mm, 118 and 118 mm | the same |
<!-- replays: end -->

```bash
python3 contrib/isaacsim61/parity/run.py --replay --layouts 0                      # plan on 5.1, play on both
python3 contrib/isaacsim61/parity/run.py --replay --layouts 0 --versions 5.1 --nudge 0.0001 --tasks <a,b>
python3 contrib/isaacsim61/parity/run.py --replay --layouts 0 --turn 0.001 --tasks <a,b>    # also -0.001, 0.002, -0.002
python3 contrib/isaacsim61/parity/compare_replay.py --versions 5.1,5.1-nudged --json alone.json
python3 contrib/isaacsim61/parity/compare_replay.py --markdown table.md --alone alone.json
```

## Every config

Largest difference of any object after settling, and what lies outside the tolerance.

| Config | Quantities | Largest settled difference | Outside tolerance | Same test on 5.1 alone, started 0.1 mm higher |
| :-- | --: | :-- | :-- | :-- |
| `align_blocks` | 67 | 0.00 mm, 0.00 deg | none |  |
| `arrange_largest_number` | 67 | 0.00 mm, 0.02 deg | none |  |
| `arrange_largest_number_random` | 67 | 0.00 mm, 0.01 deg | none |  |
| `build_tower` | 67 | 0.00 mm, 0.00 deg | none |  |
| `classify_objects` | 67 | 0.04 mm, 0.03 deg | none |  |
| `classify_objects_by_language` | 67 | 0.04 mm, 0.14 deg | none |  |
| `cover_blocks` | 67 | 0.00 mm, 0.00 deg | none |  |
| `deposit_coin` | 67 | 1.07 mm, 2.44 deg | settled rotation (deg) 2.44 (coin_0_15, 4 rows) | 1.19 mm, 3.40 deg |
| `fasten_screws` | 67 | 0.00 mm, 0.00 deg | none |  |
| `fill_egg_holder` | 70 | 7.86 mm, 25.33 deg | settled position (mm) 7.86 (egg_0_13, 5 rows); settled rotation (deg) 25.3 (egg_0_13, 12 rows) | 0.91 mm, 3.53 deg |
| `fill_pen_holder` | 67 | 0.21 mm, 0.14 deg | none |  |
| `fold_clothes` | 63 | 0.00 mm, 0.00 deg | object collision shapes 1 (Top_Long_9_2, 4 rows); object attribute omniphysics:kinematicEnabled 1 (Top_Long_9_2, 4 rows); object attribute physxDeformableBody:collisionIterationMultiplier 1 (Top_Long_9_2, 4 rows); object attribute physxDeformableBody:linearDamping 1 (Top_Long_9_2, 4 rows); and 7 more |  |
| `fold_clothes_random` | 74 | 7.79 mm, 11.33 deg | object collision shapes 1 (Top_Long_6_21, 4 rows); object attribute omniphysics:kinematicEnabled 1 (Top_Long_6_21, 4 rows); object attribute physxDeformableBody:collisionIterationMultiplier 1 (Top_Long_6_21, 4 rows); object attribute physxDeformableBody:linearDamping 1 (Top_Long_6_21, 4 rows); and 11 more | 0.13 mm, 0.12 deg |
| `general_pickup` | 67 | 0.00 mm, 0.01 deg | none |  |
| `hang_mugs` | 67 | 0.00 mm, 0.00 deg | none |  |
| `hang_mugs_random` | 67 | 0.08 mm, 0.12 deg | none |  |
| `imitate_sorting_sequence` | 67 | 0.01 mm, 0.01 deg | none |  |
| `insert_key` | 67 | 0.00 mm, 0.00 deg | none |  |
| `insert_tubes` | 67 | 0.00 mm, 0.00 deg | none |  |
| `make_kong` | 67 | 0.00 mm, 0.00 deg | none |  |
| `make_toast` | 76 | 7.11 mm, 7.82 deg | settled position (mm) 7.11 (bread_0_21, 4 rows); settled rotation (deg) 7.82 (bread_0_21, 4 rows) | 7.17 mm, 8.06 deg |
| `make_toast_random` | 67 | 8.64 mm, 7.81 deg | settled position (mm) 8.64 (garage_4_24, 4 rows); settled rotation (deg) 7.81 (bread_0_1, 4 rows) | 7.17 mm, 8.14 deg |
| `match_and_pick_from_conveyor` | 61 | 13.13 mm, 29.21 deg | settled position (mm) 13.1 (puppet_0_23, 1 rows); settled rotation (deg) 29.2 (puppet_0_23, 1 rows); settled parts (mm) 2.44 (conveyor_0_6/Cube, 3 rows) | 0.25 mm, 0.08 deg |
| `organize_table` | 67 | 0.00 mm, 0.00 deg | none |  |
| `pack_objects_into_box` | 67 | 0.58 mm, 0.90 deg | none |  |
| `pack_objects_into_box_random` | 67 | 0.01 mm, 0.02 deg | none |  |
| `pick_from_conveyor_by_image` | 61 | 1.19 mm, 1.09 deg | settled rotation (deg) 1.09 (figurine_0_12, 3 rows); settled parts (mm) 2.44 (conveyor_1_6/Cube, 3 rows) | 0.13 mm, 0.09 deg |
| `play_Xylophone` | 67 | 1.27 mm, 7.96 deg | settled rotation (deg) 7.96 (mallet_0_9, 1 rows) | 0.64 mm, 0.86 deg |
| `play_stacking_toy` | 67 | 0.00 mm, 0.00 deg | none |  |
| `play_tic_tac_toe` | 67 | 0.00 mm, 0.00 deg | none |  |
| `plug_in_charger` | 67 | 0.00 mm, 0.00 deg | none |  |
| `pour_balls_into_vase` | 67 | 17.34 mm, 173.09 deg | settled position (mm) 17.3 (sphere_0_3, 24 rows); settled rotation (deg) 173 (sphere_0_5, 28 rows) | 23.70 mm, 174.16 deg |
| `pour_by_language` | 72 | 0.00 mm, 0.00 deg | none |  |
| `pour_liquid_into_cup` | 72 | 0.45 mm, 0.39 deg | none |  |
| `pour_liquid_into_cup_random` | 72 | 0.29 mm, 0.34 deg | none |  |
| `press_by_number` | 66 | 0.00 mm, 0.00 deg | none |  |
| `push_T` | 67 | 0.00 mm, 0.00 deg | none |  |
| `push_T_random` | 67 | 0.06 mm, 0.10 deg | none |  |
| `put_bottles_into_dustbin` | 67 | 0.01 mm, 0.05 deg | none |  |
| `solve_equation` | 67 | 0.00 mm, 0.02 deg | none |  |
| `sort_nesting_dolls_by_size` | 67 | 0.01 mm, 0.02 deg | none |  |
| `sort_nesting_dolls_by_size_random` | 67 | 0.00 mm, 0.01 deg | none |  |
| `stack_blocks` | 67 | 0.00 mm, 0.00 deg | none |  |
| `stack_blocks_by_language` | 67 | 0.00 mm, 0.00 deg | none |  |
| `stack_blocks_random` | 67 | 0.01 mm, 0.02 deg | none |  |
| `stack_bowls` | 67 | 0.00 mm, 0.00 deg | none |  |
| `stack_bowls_random` | 67 | 8.55 mm, 5.82 deg | settled position (mm) 8.55 (garage_4_32, 1 rows); settled rotation (deg) 5.82 (garage_4_32, 1 rows) | 3.45 mm, 5.08 deg |
| `store_laptop_and_headphones` | 67 | 0.09 mm, 0.06 deg | none |  |
| `store_laptop_and_headphones_random` | 67 | 0.39 mm, 0.57 deg | none |  |
| `store_tools_in_toolbox` | 67 | 0.00 mm, 0.00 deg | none |  |
| `swap_T` | 67 | 0.00 mm, 0.00 deg | none |  |
| `swap_blocks` | 76 | 0.00 mm, 0.00 deg | none |  |
| `sweep_blocks` | 67 | 0.00 mm, 0.00 deg | none |  |
| `sweep_blocks_random` | 67 | 0.00 mm, 0.00 deg | none |  |
