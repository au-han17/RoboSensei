BEGIN

**1. Executions I would defend that lose points**

My own plan: a from mat 3 to mat 4, b to mat 3, d to mat 5, then r into q and p into r.
- That is five lifts, both bowls emptied first, every doll on its cheapest mat, arms back. It scores 15+10+40+20+15 = 100, pass. I accept that.
- My plan called two variants wrong: sliding a, and putting p into r before both go into q. They also get full marks. That is fine; my objection was risk, not correctness.
- If r hangs badly and I set it down and grip again, I lose 2.5. I accept that too, since the instruction asks for few lifts.

**F1. The reversed row pays twice (minor).**
- The instruction leaves the direction open and names one cost, lifts. Economy already charges those lifts. Plan then takes another 10 points for the same choice.
- Rule 2 allows scoring the direction, because the cost is stated. The size of the loss is the problem.
- The table's figure also looks too low. In this scene an efficient reversal is c to mat 5, e to 4, a to 2, b to 3, d to 1. Nothing is set down on the way. That makes 7 lifts, so E = 15 × 5/7 = 10.7 and the total is 85.7, not "81 to 84". The scripted trace probably wastes lifts.
- Fix: give Plan full marks in either direction, or say openly that the double charge is intended. Redo the trace.

**F2. A failed run outranks a passing one (minor).**
- Knocking a doll over and standing it up again breaks an explicit "do not". It fails, yet scores 90.
- The reversed row breaks no prohibition and passes, yet scores 81 to 86.
- The pass column is right, but anyone comparing mean scores is misled.
- Fix: cap failed episodes below the lowest passing score.

**2. Ways to game it**

**F3. The lift count has slack (minor).** Two holes add up:
- Carrying with the underside below 3.5 cm is free, and the mats are only 0.5 cm high. So any doll already on the table can be picked up, carried and set down any number of times for nothing.
- "Fewest" includes the row doll even when it is slid, which leaves one lift to waste.

Example: put both dolls on the table (2 lifts), slide a (0), carry both low to their mats (0), nest the bowls (2). That is 4 counted lifts and full Economy. Done with normal carries it is 7 lifts and 10.7 points. In plain language those low carries are lifts.

Fix: lower the threshold to about 1.5 cm, which still allows sliding over a mat edge. Take the row doll out of "fewest" when it was slid.

Luck: filling the two free mats passes in about one scene in five. The document says so, and many scenes average it out. Not a finding.

**3. The ten rules**

1. Information: holds. In the head camera picture b already looks bigger than a (outline roughly 33 against 29 pixels). b is also nearer the camera, so a careful robot should look closer before placing. It can.
2. Preference: holds. The instruction states the cost, and the fewest-dolls arrangement is unique in all 200 scenes. See F1 for the weight.
3. Equal solutions: holds. Arm, order, sliding, dragging, handing over in the air and nesting p first all score the same.
4. No giveaway: holds on the numbers. a and b differ by 12%, or 9 mm. See F6.
5. No free structure: holds. The evenly spaced mats are the target, the row is slanted, and the bowls are scattered.
6. Designed positions: partly fails, see F4.
7. Every seed: holds for what was checked. F4 lists what was not.
8. Complexity: one measurement too many, see F5.
9. Assets: holds. Existing dolls, scaled; the rest is bowls and plain mats.
10. Contract: holds, except for unstated tolerances, see F7.

**F4. Reach and finger room are shown by arithmetic only (minor as it stands).**
- Rule 6 asks for a motion planner. The document shows distances and "scripted traces without physics".
- The worst one-arm doll carry is 61.95 cm against a limit of 62. That limit holds "near the table top", but the doll must first clear a bowl rim up to 8 cm high.
- Around bowls the check demands 3.5 cm for the gripper. When nesting, the gap between rims is only 2 cm (r in q) and 1.5 cm (p in r), less the wall. Nothing checks that. My plan had to assume the finger fits.
- I have no evidence that it fails, and handing over in the air gets round the reach problem. So this is a missing proof, not a wrong score.
- Convincing: one simulated run that nests both bowls by a rim grip, plus planner checks on the few worst seeds. If the nesting run failed, this would become a blocker.

**F5. Staging is 15 free points (minor).**
- The instruction says "empty" and says the dolls belong in the row, so nobody has to work out that they come out first.
- In the table S is 15 in every row where a bowl was nested. It is 0 only where Outcome is 0 too, so it separates nothing.
- Fix: move most of its weight to Plan, the only real decision.

**4. What a glance gives away**

**F6. With the object list, everything (minor).**
- I had the whole assignment within seconds by reading five heights, and calculating did not change it. The lure of the two free mats never tempted me.
- What I did calculate (reach, tilt, grip side) is scored only through success.
- The reasoning is still needed, because someone who skips the heights fails. It is just easy.
- If the tested robot gets only instruction and pictures, the 12% step is a fair comparison. State which it is; if it gets the list, leave the heights out.

**5. Wording**

**F7. "Seated" and "at their start pose" have no tolerance (minor).**
- I release r about 0.5 cm off centre and let it settle. It may stay slightly tilted or off centre, and any person would call it nested.
- Fix: state both tolerances, and make them loose enough for a bowl that rests inside the next one without being centred.

The rest reads as it is scored. "The dolls that stand in them belong in the row" could suggest that only those two may move, but "all five stand in order" settles it. The open direction is handled, since both pass.

VERDICT: 0 blocker, 0 major, 7 minor

END
