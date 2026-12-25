BEGIN

**The two other scenes**

Same procedure as in mine: left arm, one holding of the bottle, right-hand mug first, then the left one. Add a stone only if the bottle runs dry, chosen by the gap that is left.

| Scene | Line | Runs dry at about | Stone |
| :-- | :-- | :-- | :-- |
| 1 (mine) | 3.3 cm | 2.3 / 1.6 cm | 2.9 cube / 3.7 cube |
| 2 | 3.7 cm | 2.6 / 1.8 cm | post, after the water / 3.7 cube |
| 3 | 3.2 cm | 2.2 / 1.5 cm | 2.9 cube (rather than the post, which stands above the rim) / 3.7 cube |

If the bottle does not run dry: no stone. The 4.8 cube never goes in. In scene 3 I would lift the bottle above 8 cm before moving it, because the post stands beside it.

My rule at a glance ("fill both, ignore the stones") is right only where the water suffices. No picture shows me which of the three scenes that is.

**1. Executions I would defend that lose points**

My plan by the table:
- **Water suffices, small gap or wide gap: 100 each.** Accepted. This includes the 3.7 cube put in at the 1.6 cm pause with water left over, which the sheet lists as equal.
- **My branch with two blocks when the first water comes "far past horizontal": 80, fail.** Accepted. One stone does it in every scene, and waiting until the bottle runs dry costs nothing. That branch was my mistake.
- **My step 6, going back to the first mug to correct while still holding the bottle: a third pour, E 10 instead of 15.** Not accepted, see A.

**A. Major: return visits in one holding are counted as pours, but the instruction does not say so.** It names one thing that makes a second pour: "setting the bottle down in between does". I noted before seeing the scoring that the text is silent about going from mug to mug. Someone who never sets the bottle down and goes back to top up loses 5 points; sharing in halves loses 7.5. By the text, both can claim one pour.
*Solved when:* the instruction says so, for example "setting the bottle down or going over to the other mug in between does".

**B. Minor: S gives 0 to someone who looks into the open bottle.** The instruction says the bottle is open, and the robot has wrist cameras. If the water can be seen through the mouth, a stone put into a dry mug after that look is no guess, yet it scores 85. The head camera shows a pale disc in the mouth; I cannot tell what it is. A render from above the mouth would settle it. If water is visible there, I would call this major.

**2. Ways to game it**

**C. Major: "3.7 cube into the second mug before the second pour, always" passes 67% with a mean of 93.** This is the sheet's own habit table. The robot need not judge the water or measure the gap. If the cube goes in early, it is right for the small gap and the wide gap alike, and the surplus stays in the bottle. Where the water suffices, the habit fails but still collects 80. The seed check does not catch this: it tests the largest stone of all (0.47), not the largest that goes in (0.67).

Removing the cube from small-gap scenes would not help, because its absence would then give the case away. More scenes where the water suffices would help, as would fewer points for an unneeded stone.
*Solved when:* no unconditional habit passes more than about half of the scenes or averages above about 80, and "largest that goes in, before the second pour" is among the seed checks.

**D. Minor: S can be had with a token tip.** Tipping the bottle briefly over a mug and then putting in the usual stone earns all 15 points, whether or not the tilt was read. This is part of why the habit in C averages 93.

**3. The ten rules**

1. **Information:** holds. The amount of water is found by pouring, and that costs nothing. B is open.
2. **Preference:** holds. Mug order, arm and stone order are not scored; the post's splash is charged only as water spilled.
3. **Equal solutions:** holds for those listed. *Minor (E):* moving an empty mug aside before pouring is missing from the list. I did that to keep the hand clear of the other mug; the sheet should confirm that it is free.
4. **No giveaway:** broken by C. *Minor (F):* the small cube in the wide gap misses by at least 7.7 mm. Split between the mugs that is 3.85 mm each, against 3.3 allowed. So a wrong choice fails by about half a millimetre per mug, well short of three times the tolerance.
5. **No free structure:** holds; headings and positions look irregular in all three scenes.
6. **Designed positions:** holds; ranges and reasons are given.
7. **Every seed:** the geometry holds. *Minor (G):* the score table comes from traces without physics. The simulator results reported are the post put in before the water, and the neck grip. No run is reported for the reference order, a stone lowered into standing water, although 5% spilled fails the episode.
8. **Complexity:** holds; one measurement per letter.
9. **Assets:** holds; existing mug and bottle, plain stones.
10. **Contract:** broken by A. Otherwise it holds: "no more other objects than it takes" hints at the stones but does not say what for. At first I ignored them.

**4. What a glance gives away**

- The pictures do not show whether the water suffices. Good.
- They do show which stone is the largest that goes in, and that is all the habit in C needs.
- **H. Minor: the height of the line.** As I read the last check, "low line means enough water" is right in 75% of the scenes; always saying "not enough" is right in 67%. Combined with the habit in C, a look at the line could lift the passes to about 75%.

**5. Wording**

- "Pour": see A. This is the only wording that costs points.
- "Other objects": could include the mugs. The scoring counts only stones, the milder reading, so nobody loses.
- "Stopping for a look over a mug": read the same way by the scoring.

VERDICT: 0 blocker, 2 major, 6 minor

END
