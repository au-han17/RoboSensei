BEGIN

**The three scenes** (small block = 1)

| Scene | Load on long stand / short stand / table | Weight to move there | My choice |
| :-- | :-- | :-- | :-- |
| 1 | 3 / 2 / 1 | 3 / 4 / 5 | long stand |
| 2 (big = 3) | 2 / 3 / 3 | 6 / 5 / 5 | table: the row is 14 cm, the short stand 11.3 |
| 3 (big = 2) | 1 / 3 / 2 | 5 / 3 / 4 | table: the short stand is 11.2 cm |

In scenes 2 and 3 I would first draw the ruler towards the robot. Then I would set the row on the table in front of the stands, bring the loose block there too (same surface, so free), and push away from the robot.

**1. Executions I would defend that lose points**

None found.

My own plan: S 15, C 10, O 40, P 20, E 15 = 100, pass. It moves blocks 3 and 4 once each (0.45 of 0.45 kg), all four are gathered before the push, and the ruler lies on the stand against every block. I accept that.

One reservation concerns my plan, not the scoring. I let the ruler turn both blocks that already stand on the long stand. The sheet limits only one of them to 22 degrees and says the ruler hardly turns a block beyond about 30. If the other one stands steeper, my step 7 (push on, at most 2 cm) is not enough. At 22.9 degrees off, the outcome would earn about half and the episode would fail. That is right, because the row would not be straight. I would see it, and turning the block by hand and pushing again is free.

I also tried these, and the sheet already treats them fairly: flush or centred rows, gaps, a hand-over in the air, moving a block within its surface, repeated pushes, and any face down.

**2. Ways to game it**

- *Minor.* Set all four blocks exactly by hand, then dab each with the ruler, one after another. This passes with 100. Parallel fingers can set a block within 8 mm and 8 degrees, so the ruler is needed only because the instruction asks for it. I would not tighten this: someone who sets the blocks well and then presses the ruler on has done the job. But do not claim that the task shows the ruler was needed for straightening.
- Luck: see part 4.

**3. The ten rules**

1. **Information: holds, with one gap (*minor*).** The stands are black on all sides. In all three head pictures the near edge of the long stand's top cannot be told from its black front. That edge decides where the blocks and the ruler still have support. `seen >= 0.7` counts visible area, not whether an edge can be recognised. A wrist camera moved above the stand should settle it, so no verdict changes. A lighter top or rim would solve it.
2. **Preference: holds.** The cost is stated, and the next surface always takes at least a seventh more.
3. **Equal solutions: holds.** I found no arbitrary choice that is scored differently.
4. **No giveaway: holds in each scene.** Across scenes see part 4.
5. **No free structure: holds.** Blocks, stands, ruler and table are all turned against each other.
6. **Designed positions: cannot be fully judged (*minor*).** The table refers to "Which block starts where", but the sheet has no such section. It decides which blocks start together, which is the core of the choice. Include it.
7. **Every seed: only partly (*minor*).** The geometry was checked on 200 scenes, but reach and collisions on only 10, and the points come from traces without physics. The loose block can lie at about (-7, 8), 58 cm from the left arm. That is beyond the 56 cm for a 15 degree tilt, and it lies beside a stand. Running the dry check on the same 200 seeds would convince me.
8. **Complexity: holds.** One measurement per letter.
9. **Assets: holds.** Existing ones, one scaled, plus an invisible box that is explained.
10. **Contract: holds, except for one word.** See part 5.

**4. What a glance gives away**

My first reason in scene 1 was "stand 2 already has two blocks and is the longest". Applied to the others, it fails:
- Scene 2: it names the long stand, which is wrong (6 instead of 5).
- Scene 3: the two blocks are on the short stand, where the row does not fit, so it gives no answer.

So my glance is right in one of three.

*Minor.* The better habit from the sheet, "where two blocks are; if the row does not fit, where a single big one is", is right in scenes 1 and 3 and wrong in 2. Overall it passes 71% with a mean of 93.
- If the pair contains a big block and the row fits there, that surface wins at any weight ratio. Scene 1 is such a case, so the stated ratio is not needed there.
- From the 14 to 33% margins I infer that two big blocks never start together. The ratio then overturns the habit only when the pair is two small blocks and a big one weighs three times as much.
- The row is always 14 cm and the short stand comes in only two shapes, nearly square (never fits) or oblong (always fits). Over many scenes the fit can be learned without adding.

I do not call this major: the habit already includes the fit check, and it passes ten scenes in a row only about 3% of the time (0.71^10). Judge by passes, not by the mean, since 93 against 100 looks like noise. More scenes like scene 2 would help.

**5. Wording**

- *Minor.* "The least weight has to be moved" does not say *block* weight. The ruler also goes from the table to a stand. I dismissed it in my plan because it weighs 0.06 kg, but that came from the list, which the robot does not get. By volume it is about five small blocks, so a literal reader could prefer the table. A robot that lifts it finds it light, and at its true weight (0.4 of a small block) the best surface never changes. The closest case is 3.9 against 4.0. "The least block weight" would solve it.
- "Straight row", "turned the same way", "fully on" and "fall" are scored at least as generously as I read them.

VERDICT: 0 blocker, 0 major, 6 minor
END
