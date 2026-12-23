BEGIN

# 1. Executions I would defend that lose points

**My own plan: 100 points, but the pass is a coin flip.** All four blocks are on A before the bar pushes (15), nothing falls (10), near faces in line (40), large stand (20), 0.60 kg lifted (15). I accept the score. I do not accept the pass rule.

**M1 (major): the 5 mm rule fails careful work.** Pass requires the set square to move every block at least 5 mm. The instruction says nothing of the kind. My plan stops when the bar touches all four faces and block 3 has moved "about 0.5 cm", so 4 mm fails and 6 mm passes, with the same row.
- Worse case: use block 3 as the stop. Set the other three slightly nearer, push until the bar meets block 3. The row is straight, block 3 has moved 0 mm: fail.
- Setting blocks down accurately also fails, because the bar then has less than 5 mm left to correct.
- The rule does not prove the bar did the aligning either: line the row up by hand, shove it 6 mm as a unit, and it passes.
- *Convinced when:* either the instruction states that every block must be moved noticeably with the set square, or runs with block 3 moved 0, 2 and 4 mm pass while a run that never uses the bar still fails.

**M2 (major): Staging charges 15 points for an order nobody asked for.** The first push by the set square must come after all four blocks are gathered. The instruction does not say so, and pushing earlier lifts no extra weight. These lose up to 15:
- Making room by sliding block 3 with the set square. `scoring.md` says sliding it to make room scores the same, but with the bar only one block is on A at that moment, so Staging is zero: 85. Doing it with fingers gives 100. The instruction names the set square for pushing, so the more literal execution is the one punished.
- Drawing block 4 closer with the bar, because it is far from both arms.
- Setting down one block, pushing it flush, then the next.
- *Convinced when:* these three traces score 100, or Staging is judged at the last aligning push, or it is removed.

# 2. Ways to game it

**m1 (minor): failed runs score too well.**
- Lining the blocks up on A by hand and never touching the set square: Outcome, Plan, Care and Economy are full, 85 in all. If Staging counts as full when no push happens, 100. The table does not list this run. It ignores the first words of the instruction, yet beats the passing table run (77).
- Pushing blocks over the edges lifts nothing, so it gets full Economy for breaking "do not let a block fall".

**m2 (minor): the 70 in the table does not follow from the definitions if the bar does the pushing.** Care 0, Plan 0, Outcome 40, Economy 15 makes 55. Reaching 70 needs full Staging, but the bar's first push then happens with the blocks still spread out. It is right only if hands push them off.

# 3. The ten rules

1. **Information: holds.** Sizes and masses are only in the object list, but the decision needs just "block 3 is heavier than block 4", which their sizes show.
2. **Preference: fails for Staging (M2).** Holds for the surface, because the instruction states the cost.
3. **Equal solutions: fails (M1, M2).**
4. **No giveaway: fails (M3).** The margins are also not stated. Mine: B is 2 cm short of 14 (14%); the table costs 0.15 kg more than 0.60 (25%, at the limit).
5. **No free structure: m3 (minor).** Blocks 1, 2 and 3 start at y = -10, -11, -10, almost one line. The set square lies centred at x = 0 and looks parallel to the table edge.
6. **Designed positions: m4 (minor, a blocker if the planner fails).** Block 4 is 52.2 cm from the left base and 64.5 cm from the right; the brief says an arm works well to about 50. Every full-mark run must lift it. I was shown no reach check, and the traces have no physics.
7. **Every seed: cannot judge.** No ranges or enumeration are given in what I read.
8. **Complexity: m5 (minor).** Plan and Economy both measure lifted weight, so choosing the table is charged twice (20 + 3).
9. **Assets: nothing against it visible;** not documented in what I read.
10. **Contract: fails.** The push order (M2) and the 5 mm (M1) are not in the instruction.

# 4. What a glance gives away

**M3 (major): the surface can be chosen without calculating.** My first look gave A, and the arithmetic only confirmed it. I am one reader, so this needs a test, but the reasons are visible:
- Blocks 1 and 2 already span 9.5 of B's 12 cm. Even pushed together they leave 5 cm for the 7 cm still needed. B looks full.
- A is more than twice as long as the row and nearly empty. "Take the roomy stand" gives the right answer with no thought about weight.
- A against the table reduces to "leave the bigger block where it is".

*Convinced when:* several fresh readers, given only the pictures and a few seconds, choose B or the table often, and readers who calculate choose A. Moving blocks 1 and 2 together to one end of B would help.

# 5. Wording

- **m6 (minor): "Lift as little weight as possible".** I read total block mass, as the scoring does. Someone who counts effort (weight times height) prefers the table: three blocks lifted barely clear, against block 4 raised about 8 cm. "Pick up as little total block weight as possible" closes this.
- **m7 (minor): "straight".** Pass also needs 8 degrees, but the Outcome row measures only distance, and it is not said whether the angle is each block's or the row's. A run could get full Outcome and fail.
- **m8 (minor): "clear of every surface".** No minimum height or duration is given. Sliding block 3 while gripping it may lift it for an instant: 0.60/0.90, 5 points lost for a slide that is meant to be free.

VERDICT: 0 blocker, 3 major, 8 minor

END

VERDICT: 0 blocker, 3 major, 8 minor

Major findings:
- M1: the 5 mm rule fails careful work
- M2: Staging charges 15 points for an order nobody asked for
- M3: the surface can be chosen without calculating

No blockers. One minor finding (m4, block 4 at 52.2 cm from the nearer arm) becomes a blocker if the motion planner cannot reach it. Besides my round-one material, I opened only `common_attack.md` and `scoring.md`. No file was written.
