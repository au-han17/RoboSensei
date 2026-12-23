BEGIN

**1. Executions I would defend that lose points**

My own plan, scored with the table:

| Branch of my plan | Score |
| :-- | --: |
| Water suffices, no stone | 100 |
| Bottle judged short from the tilt, large cube into dry mug 2, pour to the line | 100 |
| Bottle runs dry, stone chosen by the gap | 100 |
| Tilt misjudged, large cube used although the water suffices | 90 |
| Stream weakens in mug 2: stop, add stone, top up (3 pours) | 95 |

I accept all five. The instruction states both costs, and letting the bottle run dry first avoids the third pour. Moving mug 2 aside costs nothing, which is right.

**A. The 3-second rule charges for looking. Major.**
- The scoring lists "stopping over a mug to look" as equal. But a pause over 3 s starts a new pour.
- "As exactly as you can" asks for this behaviour: pour to just below the line, turn upright, look (perhaps bring the other wrist camera over), then dribble the rest.
- With one 5 s look per mug, E = 2/4 and the score is 92.5. With one look in total it is 95. The bottle never left the mug, so I would call each of these one pour.
- *Solved when:* a new pour counts only after the bottle has left the mug or tipped over the other one, and a trace with a 10 s look over each mug scores 100.

**B. S charges for something that is not yet lost. Minor.**
- S assumes that two part-filled mugs mean one block cannot be enough. That is false while the bottle still holds water.
- Example, 38 mm line and 154 ml in the bottle: mug 1 to 28 mm, mug 2 to 20 mm, large cube into mug 2, top up mug 1. That is one block, exact levels and three pours.
- E already charges the third pour. S takes about 6 more points (10 mm off gives 8 of 14).
- Fix: count the water still in the bottle.

**2. Ways to game it**

**C. One fixed recipe passes every scene. Major.**
- Recipe: put the large cube into a dry mug, pour both mugs to the line, leave the rest in the bottle.
  - 38 mm, short: the cube is the right one. 100.
  - 34 mm, short: the cube displaces 3.6² × 3.4 = 44 ml, so 136 ml is needed and about 154 ml is there. The scoring lists this as equal. 100.
  - Water suffices: 90, and it passes.
- The mean is about 97, with a pass on every seed. It never finds out whether the bottle is short, never reads a gap and never compares volumes. "Biggest cube that fits, first" is enough.
- The lures (small cube, post, large cube at 34 mm) only catch someone who adds the block last.
- The recipe is a legitimate reading of the instruction, so marking it down would be wrong. The scenes have to change, not the score.
- *Solved when:* this recipe, run over all 200 seeds, fails in at least a third of them. One way is to vary the stones so that the one displacing most below the line is not always the largest cube. In some scenes the largest cube should be too small, and a taller or flatter solid right.

Other fixed recipes are weaker. "Water only" passes the third of scenes where water suffices. "Small cube once the bottle is dry" passes about two thirds.

**3. The ten rules**

1. **Information:** holds. Sizes and line height are listed, and the shortage is found by pouring at no charge. One gap, minor: the robot is not told that a block cannot be taken out of a mug again, although the scoring knows it.
2. **Preference:** holds. The instruction states both costs, and the fewest pours and fewest objects can be reached together.
3. **Equal solutions:** breaks at A.
4. **No giveaway:** breaks, **D, minor**.
   - The "misses by share" check reports 0.1925. That is 7.3151 / 38: the miss divided by the height of the line.
   - What rules a stone out is the missing water. Against that gap, the small cube is about 42% short at 38 mm (27 of 47 ml), and the large cube about 80% too much at 34 mm (7.9 mm over a 9.8 mm gap).
   - So the "under 25%" line is not met, and a rough estimate by eye separates the stones. It stays minor because some estimate of displacement is still needed.
   - Fix: divide by the gap, then tighten the sizes or state the real margin. At a 17.7 mm gap, 25% is 4.4 mm, so the 5 mm pass limit would have to shrink too.
5. **No free structure:** holds. The stones are turned and scattered.
6. **Designed positions:** one gap, **E, minor**.
   - The table says the bottle is tipped over both mugs, but no check covers the bottle hitting the other mug.
   - The bottle is 21.8 cm long and the mugs about 11.5 to 17.5 cm apart. Level, with the mouth 2 cm above the rim, its underside is about 7 cm up; the neighbouring rim is at 7.6 cm.
   - Pouring higher or moving a mug solves it. Add a sweep check with the motion planner.
7. **Every seed:** holds for what is checked. D and E are not properly covered.
8. **Complexity:** holds, one measurement per letter.
9. **Assets:** holds. Existing mug and bottle, plain blocks.
10. **Instruction as contract:** holds, except for the pour definition (A).

**4. What a glance gives away**

- Loose stones beside a pouring job, plus "you may use anything on the table", suggest raising the water. Acceptable, because in a third of the scenes that is the wrong move.
- Over many seeds, the line height names the stone: 38 mm means large cube or nothing, 34 mm means small cube, post or nothing. A trained policy can memorise this. Minor (**F**). Mixing line heights and gaps fixes it, and helps with C.

**5. Wording**

- "Pours": a person counts bottle visits to a mug, not pauses. See A.
- "Pours" could also include tipping one mug into the other; the scoring counts only the bottle. No sensible execution loses by this.
- The pictures show a bottle with what looks like a red cap, while the list says "open at the top". Someone going by the pictures may try to uncap it. Minor (**G**): show an open mouth.

Minor findings: B, D, E, F, G, and the block that cannot be taken out (rule 1).

VERDICT: 0 blocker, 2 major, 6 minor

END
