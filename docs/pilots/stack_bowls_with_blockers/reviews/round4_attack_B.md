BEGIN

**1. Executions I would defend that lose points**

**My own plan: 100. I accept the score.**
- S 15: q and r are empty before anything enters them.
- C 10: nothing leans.
- O 40: all four things are done.
- P 20: a, b and d stand on their mats.
- E 15: five lifts of five. My 1 cm test raise of r stays under the 1.5 cm threshold, so it is not charged.

Two of my earlier statements were too strict, and the sheet is right to be milder:
- I called five lifts the minimum. Taken literally it is four, because doll a can be slid. I rejected sliding as risky, but it satisfies the instruction.
- I called "p into r, then both into q" wrong. It takes the same number of pick-ups, so equal score is fair.

**Finding 1, minor: the same number of lifts gets two scores.**
- The fewest possible lifts drops from five to four when the row's doll is slid.
- Robot A lifts a and makes five lifts: 5/5, 15 points.
- Robot B slides a, loses its grip once on another object and also makes five lifts: 4/5, 12 points.
- The instruction's only stated cost is the number of lifts, and it is equal.
- Fix: when a doll is in the way, always divide five by the lifts made, capped at full marks.

The other deductions I checked are defensible. The turned row, the temporary set-down and "both dolls on the table first" all cost extra lifts, and the instruction states that cost. A doll knocked over and stood up again breaks an explicit prohibition.

**2. Ways to game it**

**Finding 2, minor: P can be full for a wrong row, if the text is taken literally.**
- Take a scene where the row holds 9.3, 8.25 and 7.3 on mats 2, 3 and 4, and the bowls hold 10.5 and 6.5. The generator allows this; no doll is in the way.
- A robot puts 6.5 on mat 1 and 10.5 on mat 5. The row reads 6.5, 9.3, 8.25, 7.3, 10.5, which is wrong.
- Both moved dolls stand on "the mat they have in a complete row, whichever way it runs", namely the turned one. By the text P is 20 of 20, and the total is 15+5+30+20+7.5 = 77.5.
- The table gives at most 10 and 67.5 for this habit, so the program probably counts differently from the text.
- It still fails, so no verdict changes.
- Fix: say that the dolls that had to be moved are counted separately for each direction.

**Finding 3, minor: "returned" can be met without returning.**
- Within 15 cm of the start counts as back.
- In the head picture the right hand starts overlapping the rim of q, where the nest is built. After releasing p my right hand is at about (29.5, -23), at that same bowl.
- Opening the hand and rising a few centimetres may already count, and an unused left arm counts anyway. I cannot read the hand's starting height, so this is likely, not certain.
- It is lenient, so nobody is wronged, but "where they started" is not tested.
- Fix: a smaller radius, or a check that the hand is also clear of the nest.

Not a finding: dragging the whole row round costs no lifts and scores 100. The instruction counts lifts only, so this is defensible. The sentence that a turned row is always charged under E is then not strictly true.

**3. The ten rules**

1. **Information: not fully proven. Finding 4, minor.**
   - The decision rests on one fact, the order of heights. The sheet proves that dolls are visible (70% seen, 0.16 cm above the rim), not that their heights can be told apart.
   - I measured head widths roughly in the head picture: b 26 pixels, c 24, e 22, a 16, d 14. So b looks largest, although it is third.
   - One pixel is 4 to 5%, and the step to be judged is 12 to 13%, under 3 pixels.
   - I had the list; the tested robot has not. It may move its wrist cameras at no cost, so I expect this to be solvable.
   - Fix: show the order recovered from rendered frames over many scenes, stating the error.
2. **Preference:** holds; the cost is stated, and sliding against lifting is left open.
3. **Equal solutions:** holds, except for finding 1.
4. **No giveaway:** the 12 to 13% margin holds. "Three times the tolerance" is not shown: 8 mm would need an error below 2.7 mm, and none is given. This is part of finding 4.
5. **No free structure:** holds, with the declared exception. The standing row is needed to define the cheaper direction.
6. **Designed positions:** table and reasons are there. The rule asks for a motion planner; the sheet shows distances only. **Finding 5, minor**, together with rule 7.
7. **Every seed:** 200 sampled scenes are not the whole range, and the executions are "scripted traces without physics". The seating limits (8 and 6 mm) and the 29 degree limit are therefore untested on a real release. Fix: a few complete physics runs that score 100, some with bowls released off centre.
8. **Complexity:** holds. One wrong row costs points in O, P, C and E, but the row is the point of the task.
9. **Assets:** holds, as far as the sheet tells.
10. **Contract:** holds; every score traces to a phrase. The return radius is looser than the words (finding 3).

**4. What a glance gives away**

- The bowl order: 18, 14 and 11 cm are plainly different, and in my scene the largest also has another material. That half needs no reasoning, but it is not presented as a lure.
- Two dolls and two empty mats suggest the wrong answer. I fell for it in the first seconds. The lure works.
- It is right in about 20% of scenes, which the sheet admits.

**Finding 6, minor: the table does not say which scenes it averages.** It claims a mean over 40 scenes. Yet the row for filling the free mats shows "no" and exactly 30 for O, although about 8 of 40 should pass. It must cover only the scenes where the habit is wrong. Over all scenes the habit would average about 66 to 74, not 57.5 to 67.5. Fix: state both figures.

**5. Wording**

- "The dolls that stand in them belong in the row" could suggest that the others must stay. "So that all five stand in order" settles it. No finding.
- "In order of height" gives no direction; both pass. No finding.
- "Lift" does not say whether sliding counts; both are accepted, except for finding 1.
- "Where they started": finding 3.

VERDICT: 0 blocker, 0 major, 6 minor
END
