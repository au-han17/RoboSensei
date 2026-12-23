BEGIN

**1. Executions I would defend that lose points**

*My own plan.* Slide block 2 along stand 2, lift blocks 3, 1 and 4 once each (0.60 kg), push with the ruler, return.
- Score: S 15, C 10, O 40, P 20, E 15 = 100, pass, provided it runs as planned. I accept it.
- Its choices (sliding first, gaps, faces flush, order of lifts) are all listed as scoring the same.

**M1. Plan and Pass follow the surface, not the weight lifted (major).** The instruction names one cost: the total weight lifted, "every lift counts". The scoring ranks executions against that cost:

| Execution in this scene | Lifted | Score | Pass |
|---|---|---|---|
| Straight to the table | 0.75 kg | 77 | no |
| Block 4 to stand 1, then all to stand 2 | 0.75 kg | 97 | yes |
| Blocks 4 and 2 to stand 1, row does not fit, all four to stand 2 | 0.45 + 0.90 = 1.35 kg | 15+10+40+20+6.7 = 91.7 | yes |

- The first two lift the same weight and end in an equally good row, yet differ by 20 points and the verdict.
- The third lifts 1.8 times as much as the first and passes.
- I would not call the table right, because 0.60 was possible. But whoever used it kept to the stated cost better than the third robot.
- "Trying first is honest work" does not answer this. Rule 1 protects facts that can only be found by acting. Here 3+3+4+4 = 14 > 11.7 follows from the object list.
- The scored "tries first" trace is also too cheap. With only block 4 added, stand 1 holds 3+3+4 = 10 cm, which fits, so nothing was found out by acting. A real trial needs the fourth block. If it runs to 1.35 kg, the habit's mean is about 96, not 98.5.

*Would convince me:* these three executions in the score table, with no execution that lifts more scoring above, or passing over, one that lifts less when the rows are equally good. For example, take Plan from the weight really lifted, or put a weight limit in Pass.

**2. Ways to game it**

**M2. The masses never need to be read (major).**
- The blocks are always 3, 3, 4, 4 cm with the same masses, on the same surfaces. The costs are therefore always 0.45 (small stand), 0.60 (large) and 0.75 (table).
- The program's output agrees: the table's extra weight has a worst value of 0.25 against both its lower and its upper bound.
- The habit "small stand if the row fits, otherwise large, never the table" passes every scene at 100 without looking at a mass. It is missing from the habit table.
- The row is always 14 cm, and the small stand is either 11.2–12.2 or 15.7–16.7 cm. A remembered "short or long stand" then replaces the fit sum too.
- A robot seeing one scene for the first time still has to reason. Over many scenes it does not.

*Would convince me:* scenes in which the order of the three surfaces changes (for example the table cheapest, or large cheaper than small) and the row length varies, plus this habit in the table, clearly below full passes.

**m1. A touch counts as a push (minor).** Hands may turn and slide blocks for free. A robot can finish the row by hand and then brush the ruler over it, perhaps over the block tops, for 100. I agree that distance pushed should not matter. Require contact on a side face while the ruler moves horizontally and all four blocks are on the surface.

**m2. The 1 cm lift threshold (minor).** "However far it goes" says a 5 mm lift counts; the scoring lets it pass. "Clear of every surface" also leaves open whether a block held against a stand's side wall counts as lifted. Say that only support from below counts.

**3. Rules**

1. *Information:* holds. Sizes, masses and positions are listed; headings can be seen in the head picture.
2. *Preference:* the instruction states the cost, but Plan and Pass do not use it as stated (M1).
3. *Equal solutions:* holds for order, arm, gaps and place; broken for equal weight lifted (M1).
4. *No giveaway:* the margin holds: 2.3 cm of 14 is 16%, and far more than three times the 3 mm allowance. Across scenes, M2 weakens it.
5. *No free structure:* **m3 (minor).** The ruler may be turned up to 8° and the large stand from 8°, in the same direction, so they can start parallel. No check compares them. In this head picture both slope the same way, by roughly 4° and 8°.
6. *Designed positions:* holds. Every object has a range and a reason.
7. *Every seed:* **m4 (minor).** Layout claims are checked on 200 seeds, but reach and collisions on 20. The scores come from traces without physics. Turning by the ruler is reported from two starting angles, 16.8° and 29.5°, not for the 22° limit. Show the push in the simulator over many seeds.
8. *Complexity:* holds. Five measurements, though Plan and Economy both charge for the surface.
9. *Assets:* holds. Existing ones, one scaled.
10. *Contract:* fails only through M1.

**4. What a glance gives away**

- In this scene, "take the big, roomy stand" is right without any sum. The other half of the scenes covers that, so results should always be reported over both kinds.
- The lure worked on me: my first thought was stand 1, and one addition removed it.
- The table never needs considering (M2).

**5. Wording**

**m5. "Push them with the ruler" (minor).** Someone may hold the ruler still as a straight edge and push the blocks against it with the other hand. The row is just as straight, but the ruler "never pushed", so the score is about 26. I read the instruction as the scoring does, but the other reading is natural. Write "move the ruler against them", or count this method.

VERDICT: 0 blocker, 2 major, 5 minor
END
