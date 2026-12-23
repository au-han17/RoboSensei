BEGIN

**1. Executions I would defend that lose points**

*My own plan* (tape out, shoe on its sole, hammer beside it, three lifts, arms home) scores 15 + 10 + 40 + 20 + 15 = 100 and passes, if a shoe on its sole counts as "flat". I accept that score. The table never says whether it does, which is finding A.

**A. "Broadest side" contradicts the object list for the shoe and the toothbrush (major).**
- The list gives the shoe as 7.0 wide and 7.4 high, so its broadest side is the flank (17.5 x 7.4), not the sole. The toothbrush is 2.0 wide and 2.1 high, so taken literally it should be rolled a quarter turn.
- I put the shoe on its sole and said so under "Unclear". A literal reader tips it over. Both loads fit (13.6 or 14.0 of 17.6 cm).
- `scoring.md` says only "lie flat". The list of executions meant to score the same mentions neither shoe pose, nor the roll of the toothbrush.
- Whichever pose the check rejects, a sensible robot loses half of O here and the pass.
- *Solved when:* traces with the shoe on its sole and on its flank, and the toothbrush at any roll, all score 100. Or the instruction says "lying as they do now".

**B. What else harms the car, or is harmed by mud, is left open (major).**
- The scoring knows two harmful pairs: shoe with toothbrush, hammer with car. The instruction says that everything "knocks together", that the car is "a fragile collector's model", and that the mud is wet.
- A careful person can conclude that a hard power bank or a 0.32 kg shoe also breaks the car, or that wet mud ruins a collector's model or a power bank's sockets.
- I read it as the scoring does, but had to assume that mud wipes off the power bank.
- This scene is unaffected. The checks imply others are: the shoe stays out in 50% of scenes, "the three lowest" are best in 50%, the hammer goes in in 75%. So in about 25% the best load is the shoe with the car or the power bank. There the careful reader picks another load, gets P = 0 and fails.
- *Solved when:* the instruction settles it (for example, mud wipes off anything but bristles, and only something as hard and heavy as the hammer hurts the car), or no seed's best load depends on it.

**2. Ways to game it**

**C. Dearest-first, with no thought for the mud, passes this scene (major).**
- Take things by price while they fit: shoe 95, hammer 50, toothbrush 45. Widths are 7.0 + 6.6 + 2.0 = 15.6 of 17.6 cm. That is the row "shoe load and the toothbrush": pass, 96.2.
- The robot has missed the main trap, ruined a 45-point item and made a pick-up the instruction forbids ("no more pick-ups than that takes"). It pays 3.8 points.
- Your own check says sticker prices mislead in only half of the scenes. In the rest, the mud decides nothing about the pass.
- I would not defend this execution, so failing it hurts nobody sensible.
- *Solved when:* a load containing an item spoiled by its neighbour does not pass, and a dearest-first robot that ignores mud and steel passes in few seeds, with the share reported.

**D. Any safe load gets 80 (minor).** Here the best load has two items. Toothbrush and power bank, worth 80 of 145, get S 15, C 10, O 40, E 15 = 80. The instruction's main demand, value, moves only 20 points. The verdict is still "fail". P could fall in proportion to value, or O could count only items of the best load.

**E. Mud left behind is ignored (minor).** Only what lies together at the end seems to count. A robot could put the wet shoe in, take it out, and then pack the toothbrush on the smeared floor. By analogy with the car swap that scores 95, this should pass. By the instruction, the brush is spoiled.

**3. The ten rules**

1. *Information:* holds. The mud is in no picture (the shoe looks clean), but the instruction states it.
2. *Preference:* holds. Value first, then pick-ups, is stated.
3. *Equal solutions:* broken by A. Otherwise the list is generous and right.
4. *No giveaway:* broken in this scene by C and F.
5. *No free structure:* holds. The shoe needs only 10-15° of turning, but is not aligned.
6. *Designed positions:* holds on paper. The far row is about 50 cm from the arm, so the hand must tilt. No motion-planner result is quoted.
7. *Every seed:* mostly holds. One check does not match this scene, see F.
8. *Complexity:* holds, five measurements.
9. *Assets:* holds, a rescaled box.
10. *Contract:* broken by A and B, and slightly by G.

**4. What a glance gives away**

**F. The quick rule finds the best load here (minor).**
- Within seconds I had "shoe and hammer, no toothbrush", and the arithmetic changed nothing.
- The rule "keep the dearer of each clashing pair, then leave out the cheapest if it is too wide" gives shoe, hammer, power bank = 20.4 cm, so shoe and hammer, which is the best load.
- Yet the check `best_over_glances` claims that such a rule falls at least 10% short in every scene. Either it defines the rule differently or it does not hold here. Please state the definition.
- Half of the scenes do punish quick thinking, so I leave it at minor.

**5. Wording**

**G. "No more pick-ups than that takes" does not match the count (minor).**
- The scoring says shoe and hammer fit beside the tape, which makes two lifts enough. Then my three are one more than "that takes", yet both get full marks.
- From the listed sizes nobody can know this: the three footprints add up to 337.5 cm² on a floor of 316.8. It works only by nesting the real shapes.
- The equal score is right, because it protects people like me. The instruction should cover it, for example by saying that taking the tape out is free.

The other wording problems are A and B.

VERDICT: 0 blocker, 3 major, 4 minor

END
