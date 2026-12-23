BEGIN

**1. Executions I would defend that lose points**

**My own plan** (b to mat 1, e to mat 3, a to mat 4, q into p, r into q; 5 lifts).
- By the table it scores S 15, C 10, O 40, P 20, E 15 = **100**. I accept that.
- My 1–2 cm test lifts stay under the 3.5 cm limit, which is right.

**F1 (major): the "parts in this order" rule contradicts my plan.**
- The text says the parts "have to be completed in this order": dolls out, bowls nested, row in order, retreat. My plan completes the row before the nest.
- The table gives "in any order" 100. Read literally, the text gives my finished run only 25% progress, so C 2.5, E 3.75 and a total of 81.
- Even if a finished run gets full credit, an unfinished one may not. If my plan stops after the row is right, two of four parts are done. In strict order only one counts, which costs 6.25 points. Someone who nests first and leaves the dolls on the table gets 50%.
- Both orders are declared equal, so rule 3 breaks.
- *Solved when:* parts 2 and 3 count independently, and two traces (row done without nest, nest done without row) show the same progress.

**F2 (major): a run that passes scores below runs that break the instruction.**
- Tallest-right is wrong for one stated reason only: more pick-ups. It should lose for that, and it does under E. It then loses up to 20 more under P for the same choice.

| Run | Pass | Score in table |
| :-- | :-- | :-- |
| Row reversed, everything else right | yes | 71 to 74 |
| Doll knocked over, stood up again | no | 90 |
| Two free mats filled, row out of order | no | 67.5 to 74 |

- The instruction says "Do not knock anything over" and "in order of height". It never states a direction.
- In this scene, reversing takes 7 lifts. So does putting both dolls on the table first. The first scores about 76 to 82, the second about 96. The only cost the instruction names is equal.
- *Solved when:* no failed run can score above a passing one (for example a cap on failed runs), and the table shows it. Reducing the P loss for a correct reversed row would also help.

**2. Ways to game it**

- **Never compare heights, just fill the free mats.** This is right in 19.5% of scenes and earns 67.5 to 74 otherwise, so about 76 on average. Only the pass verdict exposes it. The cap in F2 cures this too.
- **Carry low.** See F4.
- Stacking bowls with dolls inside gives 0. Good.

**3. The ten rules**

1. **Information:** holds if the robot gets the object list, as I was told. Not proven from the pictures (F5).
2. **Preference:** holds. The instruction states the cost, and tallest-left also moves the fewest dolls. The size of the loss is F2.
3. **Equal solutions:** breaks for unfinished runs (F1). The list of equal executions itself is good; I miss nothing in it.
4. **No giveaway:** holds for filling the free mats: 7.3 against 8.2 cm is about 12%. The measurement tolerance is not stated, so "three times the tolerance" cannot be checked (F5).
5. **No free structure:** holds. The mats form an even row, but the task needs one, and it is slanted.
6. **Designed positions:** partly. Positions and reasons are given, but only distances are checked, no motion planner is mentioned, and the cross-table carry is missing (F6).
7. **Every seed:** holds for what is listed, by 200 samples rather than the full range. F6 is not listed.
8. **Complexity:** holds, one measurement per letter.
9. **Assets:** holds as described, scaled existing dolls.
10. **Contract:** mostly holds. It reads naturally and does not reveal that e must move. Weak spots are F2 and F4.

**F3 (minor): the P rule and the table disagree.**
- In this scene e belongs on mat 3 in both directions. By the written rule, a reversed row has one of three moved dolls right, so P is 6.7. The table says 0.
- E would be 15 × 5/7 = 10.7, so the total is 82.4 (75.7 with P = 0). Both are outside "71 to 74". Either a condition is unwritten or the script is not the best reversal.

**F5 (minor; major if the robot does not get the list): height is not shown to be readable.**
- My deciding fact, a shorter than e, came from the list.
- In the head picture both dolls are roughly 21–22 pixels wide and 33–36 long, because a is nearer the camera. By eye they look equal. Neither wrist picture shows a.
- The check "seen >= 0.7" measures how much is visible, not whether 8 mm can be told apart. "More than any error of measurement" gives no error.
- A robot that has to lift a to measure it would have to park it and lose 2.5 points.
- *Solved when:* it is stated that the robot has the list, or heights measured from start frames are within about 2.7 mm.

**F6 (minor): reach is checked per mat, not per carry.**
- Doll a must go from (-22, -24) to (10, -1). The right arm needs 56.1 and 48.3 cm, the left 22.5 and 59.5. Neither does both at 15°.
- In the worst stated range, a bowl at (-27, -20) is 62.2 cm from the right arm, so 40° inside a bowl, while the left arm cannot reach mat 5.
- Dragging or handing over solves it without loss, so no verdict changes, but it should be checked.
- Also, the text says 52.2 cm and the check 52.38.

**4. What a glance gives away**

The direction (the three standing dolls already fall from left to right), that the big bowl stays, and that b goes on mat 1. It does not give away that e must move: my first impression was two gaps for two dolls. The lure works.

**5. Wording**

**F4 (minor): "pick-up".**
- The scoring means "underside above 3.5 cm"; the instruction does not say so. Read strictly, sliding e saves a pick-up, so "as few as you can" pushes a careful reader towards the riskier move, over two mat edges. The scoring treats both alike, which is right.
- A low carry of e is free although the minimum counts it, which hides one wasted lift.
- It is not said whether dipping below 3.5 cm and rising again in one grasp, to correct a placement, counts twice. It should not.

VERDICT: 0 blocker, 2 major, 4 minor

END
