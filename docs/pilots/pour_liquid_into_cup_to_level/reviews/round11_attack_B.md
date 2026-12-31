**1. Executions you would defend that lose points**

*My own plan: 100 points if poured well. I accept the score.*
- Staging is full, because the bottle runs dry before any stone goes in. Economy is full, because each stone is picked up once.
- I took the stones as plain cylinders of the listed size, which is too much: 11.6 mm for a small one (really 10.1) and 26.9 mm for the big one (really 25.7).
- My table still picks the best set in eight of the nine kinds. In the 251 ml kind it misses by a hair: 43.9 mm are missing, and my boundary is at 44.3. Step 6 (check the rise after each stone) mends that: I would see 8 mm still missing and add the last small stone.
- My uneven first fill costs margin where stones go into both mugs and the best set ends over the lines (274 and 251 ml, 20% of scenes). Poured perfectly, it ends about 4.6 mm off instead of 2. If mug 1 is then more than about 1.2 mm too low, the run fails with just under 60. My own rule would reset there, so I do not call that unfair.

*Scenes 2 and 3:* I would do the same. Pour everything, read the gap, choose the nearest set. The left arm puts the big stone into mug 1, and the small ones go wherever they are needed. Every stone is within 51 cm of both arms.

**Finding 1 (minor): lifting a stone to learn what it is costs points.**
- The robot is not told that the discs are stone or that they sink. It sees grey discs and learns a weight only by lifting.
- Suppose it lifts all three once, sets them down, then uses the big one. That is 4 pick-ups where 2 are free, so Economy is 7.5 and the total 92.5. Where no stone is needed, the same check leaves 5 of 15.
- Setting stones out beside the mugs first is charged as well once two or more are used.
- A careful person would defend this, and the instruction asks nowhere for few pick-ups. The pass is not touched, so it is minor.
- *Fix:* count only pick-ups after which a stone goes into a mug or is dropped, or allow one extra per stone on the table.

*Not raised as a finding:* right stones, but the first mug 3 to 6 mm too high. It can be mended by pouring from mug to mug before the stones go in, or by the reset, so I would not defend stopping there. See part 6.

**2. Ways to game it**

I found none that pays and is not already handled.
- Leaving the rest in the bottle, or tipping it out after a stone too many, fails through Plan.
- Guessing passes in about a fifth of scenes, with 85.
- Pouring and stopping passes only in the 8% of scenes where it is right.
- Tipping out the surplus passes with 96 to 99, but needs the right stones and stays below the honest best. See part 6.

**3. Rules that fail**

1. *Information:* holds for line, water and gap; in all three scenes I see both lines in the wrist pictures. That the discs sink has to be found out by acting, and Economy can charge for it (finding 1).
2. *Preference:* holds for the set: sum, worst mug and average all give the same best one.
3. *Equal solutions:* holds on paper; see finding 3.
4. *No giveaway:* holds for a clean pour, weak after a small spill (finding 2).
5. *No free structure:* holds; nothing lines up in the three scenes.
6. *Designed positions:* holds; each object has a range and a reason.
7. *Every seed:* holds for the geometry, checked in 200 to 300 scenes.
8. *Complexity:* holds; five measurements, two decide.
9. *New assets:* holds; both are explained.
10. *Contract:* nearly holds; the instruction does not justify the pick-up count (finding 1).

**Finding 2 (minor): the margin shrinks inside the spill that is forgiven.**
- Up to 1% spilled costs nothing in Care. But it cuts the lead of the best set from 5.5 mm to as little as 2.6 mm, both mugs added up.
- The robot then picks wrongly if its reading of the gap is out by 1.3 mm, about 2 pixels over two readings. That is less than three times any realistic reading error.
- The wrong pick gets 40 at most, although it can end within the 5 mm that Outcome accepts.
- The pick is still the worse one, and the reset can mend it, so this is minor.
- *Fix:* state the margin at 1% loss as the real one, or widen the gaps between the sets a little.

**Finding 3 (minor): most "equal" executions are not yet shown in physics.**
- Only `tries_and_resets` was played in the simulator, by a script that knows all positions and levels.
- Stones first into dry mugs, stones in both mugs, and the mugs exchanged are traces without physics.
- The players that had only cameras never used the reset or poured back, which are the two remedies the scoring relies on.
- *Fix:* play each of them, and show one camera-only run that recovers from an overfilled first mug.

**4. What a glance gives away**

- That the stones go into the mugs: three discs that fit the bore, on an otherwise empty table. I saw it within seconds.
- Not which ones. The three scenes look alike in everything that matters, and nothing shows the amount.
- The rule at a glance, "pour, then add stones until the lines are reached", cannot be confirmed for any of the three from the files. By the sheet it is right in 53% of scenes, so I would not trust it in all three. "Measure the gap, take the nearest set" works in all nine kinds. No finding.

**5. Wording**

- "Distance": sum, worst mug or average lead to the same stones, and an even share passes.
- "Retract": the 15 cm allowance covers every sensible reading.
- "Do not spill" against tipping out on purpose, and the line as a limit: part 6.

**6. For the owner**

- *Above or below counts the same:* useful, gives nothing away. "Distance" already says it, but many read a fill line as a limit. **Minor.**
- *You may use anything on the table:* not needed; it would give away half of the idea.
- *Tipping out on purpose:* needed. It breaks "all the liquid" and "do not spill" and still passes. Say whether it fails. **Minor.**
- *How exactly to fill:* needed. Seven of nine camera-only players chose the right stones, and five of those failed on 3.6 to 6.4 mm in the first mug. The result then mostly shows pouring skill. Name a tolerance or accept a wider one; Plan already separates the sets. **Major.**
- *A failed run closer to the lines gets fewer points:* no change needed, as long as pass or fail is what is reported.

VERDICT: 0 blocker, 0 major, 3 minor; for the owner: 3
