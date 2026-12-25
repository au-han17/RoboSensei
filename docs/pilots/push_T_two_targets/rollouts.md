# push_T_two_targets: rollouts

**Out of date:** recorded before 26 December, when the scenes were drawn again. New rollouts are being recorded.

Recorded in Isaac Sim 6.1 with the scripts in `task/RoboDojo/next_gen/pilots/acts/push_T_two_targets.py`. The scripts read
the poses of the blocks from the simulator, which a policy cannot do: a rollout shows that an execution is possible and
what it scores, not that it is easy to see. "Designed" is the score of the same execution on paper, on the same scene.
"Original check" is RoboDojo's weaker look at the final scene. A command lasts 0.04 s. The head camera's videos are in
`rollouts/`, at three times the real speed.

<!-- rollouts: begin -->
| Execution | Seed | Designed | In the simulator | Axes | Original check | Commands | Note |
| :-- | --: | :-- | :-- | :-- | --: | --: | :-- |
| `right_blocks` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 508 |  |
| `right_blocks` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 274 |  |
| `right_blocks` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 271 |  |
| `leaning_hand` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 512 |  |
| `leaning_hand` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 273 |  |
| `leaning_hand` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 271 |  |
| `big_aside_first` | 0 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 612 |  |
| `big_aside_first` | 1 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 421 |  |
| `big_aside_first` | 2 | pass 100 | pass 100 | S100 C100 O100 P100 E100 | 100 | 381 |  |
| `near_block` | 0 | fail 25 | fail 25 | S0 C0 O50 P0 E33 | 100 | 287 |  |
| `near_block` | 3 | fail 25 | fail 25 | S0 C0 O50 P0 E33 | 100 | 294 |  |
| `near_block` | 5 | fail 25 | fail 25 | S0 C0 O50 P0 E33 | 100 | 317 |  |
| `far_block` | 2 | fail 24 | fail 24 | S0 C0 O50 P0 E24 | 100 | 502 |  |
| `far_block` | 4 | fail 24 | fail 24 | S0 C0 O50 P0 E27 | 100 | 510 |  |
| `far_block` | 9 | fail 24 | fail 24 | S0 C0 O50 P0 E27 | 100 | 502 |  |
| `near_block_then_corrects` | 0 | fail 70 | fail 70 | S100 C0 O100 P0 E100 | 100 | 768 |  |
| `near_block_then_corrects` | 3 | fail 70 | fail 70 | S100 C0 O100 P0 E100 | 100 | 769 |  |
| `near_block_then_corrects` | 5 | fail 69 | fail 69 | S100 C0 O100 P0 E95 | 100 | 798 |  |
| `straight_through` | 0 | fail 25 | fail 24 | S0 C0 O48 P0 E33 | 0 | 415 |  |
| `straight_through` | 3 | fail 25 | fail 25 | S0 C0 O50 P0 E33 | 0 | 553 |  |
| `straight_through` | 5 | fail 25 | fail 25 | S0 C0 O50 P0 E33 | 0 | 427 |  |
| `squeezes_past` | 0 | fail 90 | fail 94 | S100 C36 O100 P100 E100 | 100 | 521 |  |
| `squeezes_past` | 3 | fail 90 | fail 90 | S100 C0 O100 P100 E100 | 100 | 509 |  |
| `squeezes_past` | 5 | fail 90 | fail 90 | S100 C0 O100 P100 E100 | 100 | 512 |  |
| `big_straight_through` | 2 | fail 94 | fail 95 | S100 C45 O100 P100 E100 | 100 | 284 |  |
| `big_straight_through` | 4 | fail 94 | fail 97 | S100 C73 O100 P100 E100 | 100 | 284 |  |
| `big_straight_through` | 9 | fail 94 | fail 98 | S100 C78 O100 P100 E100 | 100 | 278 |  |
| `shoves_the_big_one` | 0 | fail 85 | fail 85 | S0 C100 O100 P100 E100 | 100 | 513 |  |
| `shoves_the_big_one` | 1 | fail 85 | fail 85 | S0 C100 O100 P100 E100 | 100 | 288 |  |
| `shoves_the_big_one` | 2 | fail 85 | fail 71 | S100 C60 O50 P100 E67 | 0 | 285 | differs |
| `shoves_the_big_one` | 3 | fail 85 | fail 57 | S0 C65 O50 P100 E67 | 0 | 533 | differs |
| `big_only` | 0 | fail 28 | fail 28 | S0 C33 O50 P0 E33 | 0 | 176 |  |
| `big_only` | 1 | fail 28 | fail 28 | S0 C33 O50 P0 E33 | 0 | 163 |  |
| `big_only` | 2 | fail 28 | fail 28 | S0 C33 O50 P0 E33 | 0 | 161 |  |

Fewer than three rollouts: `turns_before_the_way` (0), `turns_on_the_pad` (0), `grazes` (0).
<!-- rollouts: end -->

## Confirmed in the simulator

- The reference and its equals (a leaning hand, clearing the pad half way first) pass with 100. Without cameras the
  reference did so on 14 of 14 seeds.
- Taking the wrong small block fails with 24 to 25 points, whether it is the near or the far one, although the original
  check accepts it with 100.
- Correcting that mistake earns about 70. This needed a change in how an episode ends, see `design.md`.
- Sliding lifts a block by 0.13 mm at most, and by 0.34 mm where one block pushes another; the limit is 3 mm. Only the
  tipped spare block of `straight_through` went beyond that.

## Different from what was designed

- `straight_through`: the matching T does not shove the spare one aside, it pushes it ahead and never arrives. 24 to 25
  points instead of 90. On seeds 0 and 5 the episode ended halfway, because the second hand tipped up the spare block.
  The script on paper was corrected afterwards, so the table shows agreement that was not predicted.
- `squeezes_past`: the shove is 34 to 163 mm, not the 20 mm first put on paper. Corrected afterwards as well.
- `far_block`: in 5 of 30 scenes no way was found that leaves the other two blocks alone. These are not recorded.
- `shoves_the_big_one` costs more than designed on two of four seeds. The big T, shoved aside, still touches the matching
  block, and drags it 11 to 12 mm off its pad when it is taken home: 57 points on seed 3 instead of 85, and 71 on seed 2.
  On seed 2 it was the finger, not the block, that had pushed the big T off the pad, so staging counts in full there.

## Not confirmed

- `turns_before_the_way`, `turns_on_the_pad` and `grazes` exist on paper only; no robot script plays them.
- Pushing with closed fingers was not tried. All scripts hold a block by its stem.
- Whether a policy can tell the two small sizes apart in the pictures.
