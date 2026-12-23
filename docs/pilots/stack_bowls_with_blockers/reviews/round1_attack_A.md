BEGIN

# Round 2, attack, persona A

I read only the attack instructions and `scoring.md`, and reused the scene. I also measured pixels in the head picture. Nothing was written to disk.

## 1. Executions I would defend that lose points

**My own plan: 100, and I accept it.** S 15, C 10, O 40, P 20, E 15 (four lifts: d, e, q, r). The drag of r is free, as I assumed.

I missed a neater way. The right arm puts r into q (36 cm away), then the left arm carries both into p (37 cm, then 24 cm). That is also four lifts, needs no drag, and stays in easy reach. The scoring rates it equal, which is right.

**1a. The right mat for doll d is outside the stated reach of both arms. MAJOR until shown otherwise.**
- Mat 3 is 52.7 cm from the left arm and 53.8 cm from the right. The brief says "up to about 50". The wrong mat, mat 5, is 46.5 cm from the left arm.
- A robot that respects the brief is therefore pushed towards the wrong answer. One that tries mat 3 and fumbles loses Care, or the whole episode, through reach and not through reasoning.
- The table comes from "scripted traces without physics", so nobody has shown that 100 can be reached.
- *Solved when:* the planner puts d on mat 3 for every seed, a physics run scores 100 with lean under 14 degrees, or the row moves about 4 cm nearer.

**1b. "Lift" is not defined. MINOR (3 points, no verdict).** Three sensible moves could count as an extra lift:
- passing r from hand to hand in the air, which is missing from the list of equal executions;
- carrying q into p with e still inside and taking e out there, which shortens e's trip from 35 to 23 cm;
- a pinched drag that raises the bowl a few millimetres.

Say what counts: a height threshold, no charge for riding along, and a hand-over is one lift.

**1c. Moving p to the middle costs 3 points. MINOR.** Someone sees that neither arm can carry r to p, and lifts p once to the middle. That is five lifts, so 97. Each object was still picked up only once, so they can say they obeyed. See section 5.

I accept the 87.5 for finding doll e late. It is visible and listed, so that is carelessness.

## 2. Ways to game it

**2a. The only real decision is a coin flip that a glance also solves. MAJOR.**
- Two dolls, two free mats: they are both right or both wrong. P is one bit.
- Filling the mats blindly gives 100 and a pass half the time, and 67.5 otherwise. The average is about 84.
- Nobody has to compare d or e with the standing dolls. "Bigger one towards the tall end" is enough.
- *Fix with the same objects:* start doll c on mat 3, leaving mats 4 and 5 free. Now c must shift to mat 4 before d goes on mat 3 and e on mat 5. That is five lifts, in a forced order. Filling the free mats never passes, and neither does taking the nearest.
- *Solved when:* blind filling passes at most one time in ten, and people answering at a glance often get it wrong.

I found no other exploit. Doing nothing scores 0, Economy and Care shrink with unfinished work, and four lifts is the true minimum.

## 3. The ten rules

1. **Information: holds.** d and e are visible and listed. Doll d looks tilted in the head picture, so I fitted the camera to the listed positions. An upright d lands within a few pixels of where it appears.
2. **Preference: holds.** Height order and few pick-ups are both stated.
3. **Equal solutions: nearly holds.** The hand-over is missing (1b).
4. **No giveaway: fails** (2a). The height margins are 2 cm: 22% for d, but 40% for e. The heights are also printed in the list, so nothing needs working out.
5. **No free structure: slightly broken. MINOR.** The bowls stand in size order from left to right, p, q, r. Shuffle them. The evenly spaced mats are the row itself, so they are fine.
6. **Designed positions: not shown.** I was given no layout table, and mat 3 is the problem (1a).
7. **Holds for every seed: cannot be judged.** I see one layout. If the free mats are always 3 and 5, a fixed script passes.
8. **Complexity: holds.** Five measurements, one each.
9. **Assets: nothing looks special.** I cannot check it from here.
10. **Instruction is the contract: mostly holds.** Exceptions in section 5.

## 4. What a glance gives away

Everything except the reach problem. Within seconds I had d in the middle gap, e at the end, q in p, r in q. Arithmetic changed only how r travels, and the scoring does not test that. Bowl order is obvious from size, and a wrong order does not fit. That the bowls must be emptied is plain from the picture and from the "stands on or in" column. So Staging separates only robots that do not look.

## 5. Wording

- **"Pick nothing up more often than you need to" (MINOR, same finding as 1c).** It can mean "no object twice" or "as few pick-ups as possible". The scoring uses the second. Say "use as few pick-ups as you can".
- **Two clauses have no points behind them. MINOR.** "Do not knock anything over" covers bowls, but Care watches only dolls. "Return both arms" counts only for the pass, so a perfect job with an arm left out appears to score 100 and fail. Say so in the table.
- **One row cannot be rebuilt. MINOR.** "Never sees the small doll" is listed at 37.5. I get S 7.5, O 20 and P 10, which is already 37.5. That leaves nothing for Care and Economy, though half the job is done. "Dolls left on the table", also half done, gets 12.5 for them. Define "how much of the job was completed". It evidently is not O: swapped dolls get full O but only half of Care and Economy.
- **"In the way" and "in order of height": no problem.** The standing dolls settle the direction.

VERDICT: 0 blocker, 2 major, 5 minor

END

**VERDICT: 0 blocker, 2 major, 5 minor**

Major findings:
- 1a. The right mat for doll d is outside the stated reach of both arms (major until a planner and physics run show otherwise).
- 2a. The only real decision is a coin flip that a glance also solves.

There are no blockers.
