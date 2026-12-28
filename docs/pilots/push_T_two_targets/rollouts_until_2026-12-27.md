# push_T_two_targets: rollouts

Recorded in Isaac Sim 6.1 with the scripts in `task/RoboDojo/next_gen/pilots/acts/push_T_two_targets.py`. The scripts read
the poses of the blocks from the simulator, which a policy cannot do: a rollout shows that an execution is possible and
what it scores, not that it is easy to see. "Designed" is the score of the same execution on paper, on the same scene.
"Original check" is RoboDojo's weaker look at the final scene. A command lasts 0.04 s. The head camera's videos are in
`rollouts/`, at three times the real speed.

<!-- rollouts: begin -->
| Execution | Seed | Designed | In the simulator | Axes | Original check | Commands | Note |
| :-- | --: | :-- | :-- | :-- | --: | --: | :-- |
| `right_blocks` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 514 |  |
| `right_blocks` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 305 |  |
| `right_blocks` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 284 |  |
| `leaning_hand` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 517 |  |
| `leaning_hand` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 388 |  |
| `leaning_hand` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 284 |  |
| `looks_then_nudges` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 660 |  |
| `looks_then_nudges` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 481 |  |
| `looks_then_nudges` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 430 |  |
| `big_aside_first` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 615 |  |
| `big_aside_first` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 447 |  |
| `big_aside_first` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 395 |  |
| `near_block` | 0 | fail 25 | fail 25 | S0 C0 O50 P0 E33 | 100 | 300 |  |
| `near_block` | 3 | fail 25 | fail 25 | S0 C0 O50 P0 E33 | 100 | 307 |  |
| `near_block` | 5 | fail 25 | fail 25 | S0 C0 O50 P0 E33 | 100 | 330 |  |
| `far_block` | 1 | fail 25 | fail 24 | S0 C0 O50 P0 E30 | 100 | 506 |  |
| `far_block` | 2 | fail 24 | fail 24 | S0 C0 O50 P0 E25 | 100 | 491 |  |
| `far_block` | 4 | fail 25 | fail 24 | S0 C0 O50 P0 E28 | 100 | 492 |  |
| `near_block_then_corrects` | 0 | fail 70 | fail 70 | S100 C0 O100 P0 E100 | 100 | 761 |  |
| `near_block_then_corrects` | 3 | fail 70 | fail 70 | S100 C0 O100 P0 E100 | 100 | 757 |  |
| `near_block_then_corrects` | 5 | fail 69 | fail 69 | S100 C0 O100 P0 E93 | 100 | 797 |  |
| `straight_through` | 0 | fail 25 | fail 90 | S100 C0 O100 P100 E100 | 100 | 488 | differs |
| `straight_through` | 3 | fail 25 | fail 25 | S0 C0 O50 P0 E33 | 0 | 532 |  |
| `straight_through` | 5 | fail 25 | fail 90 | S100 C0 O100 P100 E100 | 100 | 511 | differs |
| `squeezes_past` | 0 | fail 90 | fail 90 | S100 C0 O100 P100 E100 | 100 | 500 |  |
| `squeezes_past` | 3 | fail 90 | fail 90 | S100 C0 O100 P100 E100 | 100 | 497 |  |
| `squeezes_past` | 5 | fail 90 | fail 90 | S100 C0 O100 P100 E100 | 100 | 500 |  |
| `big_straight_through` | 2 | fail 90 | fail 90 | S100 C0 O100 P100 E100 | 100 | 297 |  |
| `big_straight_through` | 4 | fail 90 | fail 90 | S100 C0 O100 P100 E100 | 100 | 297 |  |
| `big_straight_through` | 9 | fail 90 | fail 90 | S100 C0 O100 P100 E100 | 100 | 291 |  |
| `shoves_the_big_one` | 0 | fail 85 | fail 85 | S0 C100 O100 P100 E100 | 100 | 504 |  |
| `shoves_the_big_one` | 1 | fail 85 | fail 55 | S0 C67 O45 P100 E67 | 0 | 352 | differs |
| `shoves_the_big_one` | 2 | fail 85 | fail 66 | S100 C10 O50 P100 E67 | 0 | 285 | differs |
| `big_only` | 0 | fail 28 | fail 28 | S0 C33 O50 P0 E33 | 0 | 176 |  |
| `big_only` | 1 | fail 28 | fail 28 | S0 C33 O50 P0 E33 | 0 | 158 |  |
| `big_only` | 2 | fail 28 | fail 28 | S0 C33 O50 P0 E33 | 0 | 161 |  |

Fewer than three rollouts: `turns_before_the_way` (0), `turns_on_the_pad` (0), `grazes` (0).
<!-- rollouts: end -->

## Confirmed in the simulator

- The reference and three of its equals (a leaning hand, looking and nudging at the end, clearing the pad half way first)
  pass with 100. Without cameras the reference also passed on ten more scenes, seeds 3 to 12, each time with 100.
- Taking the wrong small block fails with 24 to 25 points, whether it is the near or the far one, although the original
  check accepts it with 100. Correcting that mistake earns 69 to 70.
- Shoving a block that is not to be moved fails with 90 points, whether the matching T does it (`squeezes_past`) or the
  big one (`big_straight_through`). The original check gives 100.

## Different from what was designed

- `straight_through`, scenes 0 and 5: 90 points instead of at most 45. The spare T gives way to the side, so the matching
  T arrives after all. The episode still fails, because the spare T was shoved. On scene 3 the spare T stays in front and
  the matching T never arrives, as designed. The score follows what happened.
- `shoves_the_big_one`, scenes 1 and 2: 55 and 66 points instead of 85. The big T, shoved aside, still touches the
  matching one and drags it off its pad when it is taken home. On scene 2 it was the finger, not the block, that had
  pushed the big T off the pad, so staging counts in full there.
- `big_aside_first` first scored 89 on scene 1: the script had parked the big T so close to the pad that the matching
  block pushed it on by 8 mm. The script was corrected, not the scoring: it now parks the big T farther away.

## Not confirmed

- `turns_before_the_way`, `turns_on_the_pad` and `grazes` exist on paper only; no robot script plays them.
- Pushing with closed fingers was not tried. All scripts hold a block by its stem.
- Whether a policy can tell the two small sizes apart in the pictures.
