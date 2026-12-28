BEGIN

**1. Executions I would defend that lose points**

My plan (first mug to 11.5 mm below the line, the rest into the other, stones by the remaining gap) finds the best set for all seven amounts: 100 each time if I pour exactly. That I accept. Not this:

**A. The pass limit is finer than the pouring. Major.** 168 ml, first stop 1.5 mm too high: best stones, nothing spilled, one mug 1.4 mm over, the other 2.7 short. My plan calls that finished. The sum is 4.1, so 59.8 and a fail instead of 100. The reference must stop its first mug within 1.1 mm (2 ml) of the line, not knowing yet whether the rest will end short or over. With a stopping error of 2 mm (standard deviation, my simulation) the right stones fail 40% of the time. The 2% spill that C forgives can eat 2.0 of the 2.2 mm of slack. The table's 100s are traces without physics.
*Solved if* pass means P full and O up to 6.5 mm: P tells the sets apart without noise, and every listed failure with the right stones is 7 mm off or more. Plus a simulated robot, stopping by its own camera, that passes 95% with the right stones.

**B. The even pour. Major.** Half in each mug is what most people do first. With 184, 179 or 162 ml, 43% of scenes, no stones can then pass, however exact the pour: the best choice leaves 2.1 mm in each mug and gets 50. The table lacks this case; `even_share` knows the amount beforehand. Nobody sensible pours everything again to gain 1.4 mm per mug, and the instruction does not say how close is close enough.
*Solved if* the instruction says it, or the even pour with its best stones passes.

**C. The line is thicker than the margin. Major.** In the head pictures it is about one pixel thick, and the 26 mm from line to brim take 7 pixels. So it is some 3 to 4 mm thick, and nobody says which edge counts. Stop the first mug at the lower edge, and the right stones fail in the 41% of scenes that end over; cover the line, and they fail in the other 59%.
*Solved if* the line is 1 mm thick, or the instruction names the edge.

**D. The scored level is not the one the robot sees. Major.** Around stones the two differ by up to 1.5 mm; I assume the gaps push the visible water up. At the full 1.5 mm, with 173 ml, one flat stone is scored 4.2 short but looks 2.7 short; the thick one is scored 1.4 over but looks 2.9 over. Whoever goes by the water takes the flat one: 50, fail. Same with 162 ml, together 27% of scenes. And in `looks_then_resets` the first mug, stones in, is filled until the water stands at the line: scored 1.5 short, so the other is 2.9 over, sum 4.4. That is 59, not 100, wherever the best set ends over.
*Solved if* the visible surface is scored, or measured heights show that it ranks the sets the same way with 1.5 mm to spare.

**2. Ways to game it**

- Trying instead of working out: flat, flat, thick into the second mug until the water is over; if that is worse than before, reset and leave the last one out. Passes 75% of scenes without a look at any size. Keep the points, drop the claim that it takes the sizes. *Minor.*
- Tipping the bottle over a mug for a second buys S. And a right guess gets 85, a wrong guess plus reset 100. *Minor.*
- P pays for stones, not for water. 145 ml, first mug full: leaving the last stone out ends 6.9 mm off and gets 39; dropping it into the full mug ends 12.6 off and gets 56. *Minor.*

**3. Rules**

1. Information: breaks (C, D); the amount itself is found by pouring.
2. Preference: holds for the stones: sum or worst mug, same set. Breaks for E: nobody said that pours cost. Four small levelling pours lose 4 points when no stone is needed. *Minor.*
3. Equal solutions: breaks (D: stones first or last).
4. No giveaway: breaks. Misjudging the gap by 1.4 mm changes the set; the sheet's own measuring difference is 1.5. The rule wants three times that.
5. No free structure: holds.
6. Positions: holds; the farthest stone, 52 cm from both arms in scene 2, takes a tilted hand.
7. Every seed: holds for sizes, not for scores (A). The first row cannot get 100 with 145 ml: its first mug is full before anyone knows that all three stones are needed, and three in one mug stick out, says the sheet. *Minor.*
8. Complexity: holds.
9. Assets: holds.
10. Contract: breaks; tolerance, edge, price of pours and guesses are unsaid.

**4. What a glance gives away**

The idea, not the amount; no finding. My first-seconds rule (half the water each, two flat stones in one mug, the thick one in the other) is right only with 145 ml, 12% of scenes. The amount is in neither briefs nor pictures, but the chance that it fits all three is 0.2%. My worked-out rule does. Scene 2: left arm pours, far mug first, then fetches the thick stone (18 cm; the right arm has 58). Scene 3: mirrored, right arm pours, left brings the thick stone (47 cm).

**5. Wording**

- "Marked line", "minimise": C and B.
- "One chance to reset": not told how to ask, that the same amount comes back, that only the last attempt counts. *Minor.*
- "Pour": nobody said that stones may go into a drink. Leaving them out fails in 84% of scenes. The goal covers it, but "you may use anything on the table" would settle it. *Minor.*

VERDICT: 0 blocker, 4 major, 7 minor

END

### Critical Files for Implementation
(Files these findings rest on; no software is involved.)
- /tmp/claude-1000/s/054499176696/scratchpad/sheets_round7/pour_liquid_into_cup_to_level.md
- /tmp/claude-1000/s/054499176696/scratchpad/blind7/attack.md
- /tmp/claude-1000/s/054499176696/scratchpad/blind7/two_mugs/scene_1/brief.md
- /tmp/claude-1000/s/054499176696/scratchpad/blind7/two_mugs/scene_2/brief.md
- /tmp/claude-1000/s/054499176696/scratchpad/blind7/two_mugs/scene_3/brief.md
