# push_T_two_targets: rollouts

The task was built anew on 1 January 2027 (`design.md`). Its films are being recorded and come here. Until then, from runs in Isaac Sim 6.1 without films,
up to ten scenes side by side:

| Execution | Scenes | In the simulator |
| :-- | :-- | :-- |
| the intended one, `best_deal`, straight from the script | 0, 1, 3, 5 to 9 | 100 points each, 16 to 27 s of robot time, blocks within 0.8 mm and 0.2° of their best places |
| the same through the tools that the tested models get | 0 to 9, 15, 20, 22, 30, 39, 46 | 100 points each, 71 to 108 calls, 32 to 56 s of robot time, blocks within 0.8 mm and 0.2° of their best places |
| a careful player with these tools that reads places 1.5 mm and 1.5° wrong (standard deviation), gives its hands rounded numbers and looks after every push | 0 to 9, two of them as they were before the last review round | 9 of 10 pass; once 59.4 points with the right deal, too much left unmatched |
| in short moves with a look after each, `in_short_moves` | 0, 1, 3, 5, 9 | 100 points each, no try too many |
| the big block with closed fingers, `big_one_with_closed_fingers` | 7, 8 | 100 points each |
| two blocks swapped and put right, `two_swapped_then_put_right` | 3 | 90.2 points, two more tries counted |
| round another block, `round_another_block` | 11, 47 | 94.9 and 100 points. In three more scenes the way led over the black plate under the head camera, and the block climbed in the fingers; the scripts keep away from it now, not yet played again |
| one block carried, `one_carried`; one set down beside its shape and pushed on from there, `set_down_beside_then_pushed` | 3; 9 | 46.7 points each, fail |

What was recorded with the design before is in `rollouts_until_2026-12-30.md`.
