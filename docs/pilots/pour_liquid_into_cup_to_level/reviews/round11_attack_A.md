**1. Executions you would defend that lose points**

*My own plan: all three stones in first, then pour, read the surplus, reset if it is more than 13 ml.* I worked it through the nine kinds of scene on paper, with the true volumes from the sheet (23.0 and 58.6 ml; my plan assumed 26.6 and 61.5).

| Missing (mm) | What my plan does | Best set? | Score |
| :-- | :-- | :-- | --: |
| 2.0 / 8.1 / 12.0 | surplus over 69 ml, reset, water first, then none / one / one small | yes | 100 |
| 18.3 / 27.6 / 33.8 / 37.7 | surplus 63 / 42 / 28 / 19 ml, reset, both small / big / small and big / small and big | yes | 100 |
| 43.9 / 47.8 | surplus 4 ml / shortfall 4 ml, stops after the first attempt | yes | 85 |

This assumes clean pouring. It passes everywhere, and I accept the verdicts. I do not accept the 85.

- **Finding 1 (minor): S calls a test a guess.** In 16% of the scenes all three stones are right. My plan puts them in first, empties the bottle, and sees the water within 1 mm of each line. By then the choice is checked: no stone is left to add, and taking one out would miss by more. If the check fails, the reset is still there. S gives 0 because the first stone went in before the bottle was dry. The same end state in the other order gets 100. The instruction says nothing about this order. The same happens to someone who puts one small stone in early to see what it does.
  - The verdict stays "pass", so this is minor.
  - Remedy: also give S when the robot sees the levels with the bottle empty and still has its reset, or lower the weight of S.

- **Finding 2 (minor): E charges for grasps the instruction never mentions.** Setting all three stones down beside the mugs before pouring, then placing them, makes six pick-ups where four are free. E falls to 10 of 15. That is tidy preparation, and moving the bottle as often as one likes is free.
  - Remedy: do not count pick-ups that only move a stone on the table, or allow two per stone.

Other failures I looked at and accept:
- *Half into each mug, then the best stones there:* water can be poured from mug to mug, so the better result is reachable.
- *Right stones, 8 to 13 mm off:* about 2 mm was possible, and the reset was unused.

**2. Ways to game it**

I found none that pays.
- A fixed habit is right in 20% of the scenes at most, "never over" in 55%.
- Leaving the rest in the bottle, or tipping it out after a stone too many, fails through P.
- Emptying the bottle in attempt 1 without looking and then guessing earns S, but the guess still fails in about four scenes of five.
- Adding stones one by one, looking, and resetting works nearly always. That is a fair way to solve it, because the robot must still judge which miss is smaller.
- Tipping out the surplus passes with 96 to 99 (see part 6).

**3. Rules**

1. *Information:* holds. The gap shows once the bottle is dry, and a stone's effect shows once it is in.
2. *Preference:* the choice of stones holds, since the best set also wins if one goes by the larger of the two misses. E breaks it slightly (finding 2).
3. *Equal solutions:* breaks slightly. Stones first and water first end the same but score 85 and 100 (finding 1).
4. *No giveaway:* holds. The next best set is at least 5.5 mm behind, about 7 pixels.
5. *No free structure:* holds. In all three scenes nothing is lined up, and no other object could replace the stones.
6. *Designed positions:* holds. The table gives range and reason for each object.
7. *Every seed:* the lures hold by enumeration. The claim about calculating has a gap:
   - **Finding 3 (minor): the bevel is missing from the "calculating" table.** A small stone of 4.6 x 1.55 cm calculates to 25.8 ml but displaces 23.0, 12% less. The big one calculates to 61.3 against 58.6. This error always goes the same way, while the sheet describes only errors in measured lengths. Where 43.9 mm are missing, perfect measuring then predicts 5.6 mm over for all three and 5.7 mm short for small and big. That is a coin toss, although the true values are 1.9 and 8.1. Watching one stone go in repairs it, so no verdict changes.
   - Remedy: add the bevel to that simulation, or make the stones' volume match their visible size.
8. *Complexity:* holds, five measurements for one decision.
9. *New assets:* holds, with reasons given.
10. *Contract:* O and C follow from the instruction and P follows from O. S and E do not (findings 1 and 2).

**4. What a glance gives away**

Only the direction: stones in the mugs lift the water. It does not say which stones. Scenes 2 and 3 show the same objects in other places, and the liquid is hidden in all three. I would therefore do the same in each: all stones first, pour, read, reset if needed. Only the reach changes. In scene 2 the mugs stand furthest apart (-27 and 27), so bringing them to the middle matters more.

As a fixed answer, "all stones in" is right in 16% of the scenes. The files do not show whether these three are among them. The glance alone is not enough; the full plan is.

**5. Wording**

No finding that scoring or scenes could solve. The readings that matter need new words and are in part 6.

**6. For the owner**

- **"Above or below counts the same": needed, major.** A line on a mug is commonly a limit. In 46% of the scenes that reading leaves a stone out and fails.
- **Tipping out the surplus: needed, minor.** "Do not spill" already forbids it, yet it passes. I would fail spilling on purpose.
- **How exact: needed, minor.** A tolerance in the instruction would settle why 8 mm fails.
- **Both mugs (new): needed, minor.** "The water level and marked line" is singular. "In both mugs" would make the sum plain.
- "You may use anything on the table": not needed. I assumed it at once, and saying it points at the trick.
- A failed run closer to the lines scoring less: not needed. Both runs fail.

VERDICT: 0 blocker, 0 major, 3 minor; for the owner: 4
