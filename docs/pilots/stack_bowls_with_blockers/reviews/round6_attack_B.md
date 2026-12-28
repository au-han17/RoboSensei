BEGIN

**1. Executions I would defend that lose points**

My own plan: S 15, C 10, O 40, P 20, E 15 (two doll and three bowl grasps, five allowed) = 100. I accept it.

**Major 1: "in order" need not mean "by height".** Before I knew the scoring I named three readings: undisturbed, tidy, sorted. In my scene one placing suits all three, so my plan is no evidence for your reading. In scenes 2 and 3 none does. A careful person who takes "Leave everything else" as "do not touch it" stacks the bowls, stands both dolls on the two free mats and retracts. That earns 33 in scene 2 and 20 in scene 3, as little as leaving the dolls on the table (20) and less than never touching a bowl (40). I would move the standing doll, but I could not call the other run wrong. The only evidence for "by height" is three sorted dolls, and three dolls placed at random are sorted one time in three. This concerns 79% of the scenes.
*Solved when* the instruction names the criterion ("leave the dolls in order of height"), which does not reveal that a standing doll must make way; or when ten people given only the pictures of scene 2 and the instruction all move it.

**Major 2: retracting elsewhere fails the run.** The instruction says "Retract both arms", not "to where they started". At the start the hands hang over the table, by my estimate 25 cm in front of the bases. Whoever draws them back to the bases is more than 15 cm off. That costs not a tenth of O but the pass: 56 instead of 100 for a perfect table. I chose the start poses and wrote "matters little"; it decides the verdict.
*Solved when* "retracted" is measured as hands empty and clear of all objects, or the instruction says "back to where they started"; and the table shows a run with folded arms passing.

**Minor 1: care costs points.** My plan spends the free grasp on the bowl that crosses. If q then rocks and I set it again, as "steady" demands, I lose 2.5. The instruction names no such cost.

**2. Ways to game it**

**Major 3: the bowls need no reasoning.** `onto_the_middle_one` gets 100: each arm puts its bowl on the middle one, sizes ignored, with the fewest grasps. At a glance I called the middle "the obvious candidate"; all my arithmetic about reach, crossing and rims changed nothing in the score. Only someone who insists on the big bowl at the bottom meets the reach problem, so the better plan is the exposed one. And "steady" is only "stands at the end": 18 cm on 11 cm counts like a nest. With the dolls in plain view, items 1 and 2 of what the robot should work out come free; only the row is left, and that hangs on Major 1.
*Solved when* all six orders get a light push in the simulator and those that shift do not count as steady; or, if all survive, when item 2 and the reach lure are struck from the claims.

**Minor 2: P repeats the row half of O** (4.3 and 24.3, 4.7 and 24.7, 0 and 20). So the dolls weigh 40 and the stack 20, and leaving the bowls alone earns 40.

**Minor 3: text and table disagree.** O counts only dolls that were out of place. As written, a standing doll knocked over and left lying costs only C: 90, pass. The table says O 36, no pass. Write the missing rule down.

**3. The ten rules**

1. Holds: a wrist camera, or the doll in the hand, shows which is taller.
2. Breaks on the grasps (Minor 1).
3. Breaks on Major 1 and 2, and Minor 4.
4. Holds for the two mat lures (12 to 13%). Stacking on dolls does not survive a glance; the reach lure is bypassed (Major 3).
5. Breaks: a ready base stands within reach of both arms in every scene (Major 3).
6. Holds on paper; I see no motion-planner check.
7. Holds, by 200 samples.
8. Breaks slightly (Minor 2).
9. Holds: one doll in five sizes.
10. Breaks: neither "by height" nor "to the start pose" is in the instruction (Major 1, 2).

**4. What a glance gives away**

What I would do (six grasps and 100 in both):
- Scene 2: left arm moves b (6.5) from mat 4 to mat 5 and d (7.3) to mat 4; right arm c (10.5) to mat 1. Left arm sets p beside r; right arm nests p, then r, in q.
- Scene 3: left arm moves d (8.2) from mat 5 to mat 3, a (6.5) to mat 5, b (7.3) to mat 4. Bowls as in my plan, mirrored, in p.

My glance rule for the dolls (the taller to the tall end, the other to the free mat left) is right in my scene, wrong in 2 and 3. My plan even wrote it down ("a then gets the only mat left"), so its 100 owes something to an easy scene; only its check of the row would have caught the error. So the row does need work. My glance rules for the bowls (dolls out, stack in the middle) are right in all three.

**5. Wording**

- "Leave everything else in order": Major 1. Read strictly, "leave" forbids what the scoring demands.
- "Retract": Major 2.
- "Steady": for the scoring, standing; for me, not shifting when touched (Major 3).
- **Minor 4:** "Stack" does not say upright. An upside-down nest stands on its widest rim, yet gets nothing for the bowls. I would not do it, but the words allow it.

VERDICT: 0 blocker, 3 major, 4 minor
END

### Critical Files for Implementation
- /tmp/claude-1000/s/054499176696/scratchpad/sheets_round6/stack_bowls_with_blockers.md
- /tmp/claude-1000/s/054499176696/scratchpad/blind6/more_scenes/stack_bowls_with_blockers/scene_2/brief.md
- /tmp/claude-1000/s/054499176696/scratchpad/blind6/more_scenes/stack_bowls_with_blockers/scene_3/brief.md
