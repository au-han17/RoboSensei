BEGIN

**1. Executions I would defend that lose points**

My own plan: b lifted and held in front of the row, a moved to mat 4, b to mat 3, d to mat 5, r into q, p into r.
- S 15, C 10, O 40, P 20, E 15 = 100. I accept that.
- Holding b in the air while a moves is one grasp, so one lift. Nudging r to the middle stays under 1.5 cm.
- If a rim pinch droops and I set the bowl back, I drop to 97.5. The instruction says "as few times as you can", so that is fair.

Other runs I would defend:
- **d first, or left arm for r:** 100.
- **Both dolls on the table first:** about 95. Cautious, but the cost is stated.
- **Row turned round:** seven lifts here, so E 10.7 and about 95.7. The direction is not in the instruction, but the lifts are. Fair.
- **Sliding a:** I called this wrong because it can catch on the mat edges. The sheet gives it full marks. I accept: if it tips, Care catches it.

*Minor 1: some failures outscore some passes.* The sheet says "Every failure scores below every pass here". That holds only for the rows it lists.
- Everything right, but the arms not returned: 75% complete, so 15 + 7.5 + 40 + 20 + 11.25 = 93.75, a fail. The turned row passes with as little as 92.5.
- Knocking a doll over and standing it up scores 90, a fail. Dolls on the table first plus a 45 degree wobble passes with about 88.6.

The verdicts are right; only the ranking is off, which matters if scores are averaged. Capping failed episodes below the lowest pass would fix it.

**2. Ways to game it**

I found no cheap way to a high score.
- Economy and Care count only for completed parts, so doing little earns little.
- Filling the free mats without comparing heights passes one time in five. The sheet already reports that.
- Placing first and correcting later scores 93 to 96. The robot still has to recognise the right order, and the extra lifts are charged. I would not call that gaming.
- Carrying r with d still inside into the emptied q, then taking d out, gets full marks. It is a legitimate shortcut with the same number of lifts.

*Minor 2: Staging hardly measures anything.* With a doll in the way the next bowl cannot seat, so Outcome already catches it. In the table, S is 15 in every row except stacking with the dolls inside and doing nothing, and both of those score 0 anyway. Even "dolls left on the table" collects the full 15. The one run it would separate is stacking wrongly, noticing and undoing it, which Economy already charges. Moving most of the weight elsewhere would fix it.

**3. The ten rules**

1. **Information:** not proven.
   *Minor 3:* the programme checks that the heights differ by 12% and that 70% of each object is visible. It does not check that the difference can be read from the frames. By my eye on the head picture, a is about 30 pixels tall and b and e both about 37, although e is 1.1 cm taller; b stands nearer and is seen more steeply. One step is about 4 pixels and my reading error about 2. Not major, because the robot can bring a wrist camera closer or hold b beside the row, and a corrected mistake costs only a few points. A height estimate from rendered frames over many seeds would settle it.
2. **Preference:** holds. The instruction states the cost, and the cheapest row is unique.
3. **Equal solutions:** holds. Arm, order, sliding and small-into-medium-first all score the same.
4. **No giveaway:** the 12 to 13% step is within the 25% limit. The other half, three times the measurement tolerance, needs an error under about 2.7 mm on the 8 mm step, and no tolerance is stated. Same gap as Minor 3.
5. **No free structure:** holds, with the declared exception of the ordered row, which is needed to fix the direction.
6. **Designed positions:** the table is there, but reach was checked by distance, not with the motion planner as the rule asks. See Minor 4.
7. **Every seed:** holds for the geometry.
   *Minor 4:* nothing was run with physics. The outside finger must come out between nested bowls, where the rims leave 2 cm (18 against 14) and 1.5 cm (14 against 11), less the walls. The clearance check covers bowls and mats, not this gap. The lean and seating limits are untested too. A few reference runs in the simulator, from both arms, ending seated and passing, would settle it.
8. **Complexity:** holds, one measurement per letter. P largely repeats the order quarter of O, but it gives useful partial credit.
9. **Assets:** holds; scaled existing dolls.
10. **Contract:** holds. Every scored point traces to a phrase in the instruction.

**4. What a glance gives away**

I had the right arrangement within seconds, but I had the heights in a list. The robot does not, and the sheet says so. From the picture alone, b clearly looks bigger than a, which is enough to reject the two free mats here. Whether b goes before or after e is not obvious at a glance. The bowl order (11, 14, 18) is obvious, but nothing there is meant as a lure.

**5. Wording**

No finding.
- "The dolls that stand in them belong in the row" could suggest that only those two may move. "So that all five stand in order of height" corrects that.
- The direction is open, and the scoring accepts both.
- "Lift" excludes sliding in the scoring, which is the ordinary meaning.

VERDICT: 0 blocker, 0 major, 4 minor
END
