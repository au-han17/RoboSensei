## 1. Executions I would defend that lose points

**My own plan, scene 1** (kind 2: the large table needs 4.5 small-block weights, the bare table 6).

| S | C | O | P | E | Total |
| --: | --: | --: | --: | --: | --: |
| 15 | 10 | 40 | 0 | 11 | 76, pass |

S is full because the held ruler moves no block. I accept the pass. I also accept the small loss in E, because I did move more weight than needed. I do not accept P = 0.

**Finding 1, major: P calls the bare table wrong, but that choice is a preference.**
- The instruction names neither a place nor a cost. "A big block weighs 2.5 times as much" is a fact, not a goal.
- Rule 2 lists *risk* as a cost, and the sheet's cost table leaves it out. A block knocked off the large table falls 7.8 cm, and C gives nothing from 5 cm. On the bare table it cannot fall. The 55 cm ruler also lies fully supported there, while it overhangs a 26 cm top. "Ensure accuracy" supports that choice.
- The sheet admits a second cost that disagrees: by lifting work alone, the large table is better in only 3 of 10 kinds.
- P and E both charge the same extra weight, so one choice is punished twice.
- The ranking is odd. My plan gets 76. The same plan after first cramming all four blocks onto the small table gets 87 to 91.

*Solved when* a straight row on the bare table, made at once, gets full P and loses at most E, or when the instruction states the cost.

**Finding 2, minor: a fall during the forgiven try costs 10 points.** The sheet says the robot is meant to find out by trying, and its own physics test says the fourth block of a row begun at one end slides off. Rows 15 and 16 are the same try, yet they differ by 10 points depending on whether that block leans or slides. Rule 1 allows only the real cost of the discovery.

## 2. Ways to game it

- **"Always the big black table"** collects all of P and nearly always E without comparing anything (finding 3 and owner's item 5).
- **Setting blocks down by the numbers** gets 100 without the ruler. Fingers that close across the row also centre and square each block, so equal hand positions give a straight line (owner's item 9).
- **A sham try:** a robot that prefers the bare table gains 14 points or more by first filling the small table (owner's item 8).
- **Luck is well contained:** rough placing (8 mm, 8°) passes in 4 of 100 cases.

## 3. The ten rules

1. **Information:** holds for sizes, rim and positions, which the pictures show. The fall in a try is overcharged (finding 2).
2. **Preference:** broken by P (finding 1).
3. **Equal solutions:** holds for order, gaps, side, arm and ruler method. The surface is the exception (finding 1).
4. **No giveaway:** broken for the small table (finding 3).
5. **No free structure:** holds for the objects; nothing is aligned in the three scenes. The exact hand replaces the ruler (owner's item 9).
6. **Designed positions:** the layout table is complete. Reach is given as distances; no motion planner check is mentioned (finding 4).
7. **Every seed:** the geometry is enumerated over 200 scenes; the executions are not simulated (finding 4).
8. **Complexity:** holds, one measurement per letter, though S and the try rule carry many exceptions.
9. **Assets:** cannot be judged; the sheet lists none.
10. **Contract:** broken; no word in the instruction justifies P (finding 1).

**Finding 4, minor: the scored runs are calculated only.** The sheet says they have not been played in this simulator, and that the small table was tried in another engine. Rule 4 asks for lures that are unambiguous in the simulator. The reference run, the ruler push on the large table and the failed small-table row should be played there in each kind.

## 4. What a glance gives away

**Finding 3, major: the small table does not tempt.** It is the main distraction, but my plan dismissed it in two words: "too small". In the head picture it is a little dish with a visible rim. In scene 1 two blocks already fill about half its length; in scene 2 one big block does. The blocks stand above the top, nearer the camera, and so look larger still. The 9% never has to be worked out. Without this lure, the sheet's own table gives simple habits 10 of 10. What remains is large against bare, which is the preference in finding 1, not geometry.

*Solved when* people who see only the head picture for a few seconds choose the small table about as often as the large one in kinds 1, 2, 4 and 7, or when no points depend on this lure.

**The three scenes**

| Scene | What I would do | Glance rule "open table, ruler as fence" | Glance rule "big black table" |
| :-- | :-- | :-- | :-- |
| 1 | bare table, as planned | passes, 76, P = 0 | right |
| 2 | either long surface; two small blocks are already on the large one | passes, 77, P = 0 | right |
| 3 | large table: both big blocks are there, only two small ones have to come | passes, 71, P = 0 | right |

My glance rule makes a straight row in all three and is marked wrong in all three. The other rule is right in all three without any weighing.

## 5. Wording

- The weight sentence reads as information, or as a hint about order or balance. The scoring reads it as "move the least weight" (finding 1).
- "Ensure accuracy" can be read as "choose the steadiest place". The scoring reads it only as straightness.

## 6. For the owner

1. Big against two small: leave out, unless item 11 is adopted.
2. Line of one big block: fine.
3. A run with a fall passes: fine.
4. Raised edge: keep; without it the table refuses nothing.
5. Large table always right: **change needed, major**; a fixed habit is enough.
6. Bare row passes: yes, keep; its lost points are finding 1.
7. Passing starts at 40: fine.
8. Bare table right only after a try: **change needed, minor**; it rewards a wasted try and is superfluous once finding 1 is solved.
9. Inexact hands: **needed, major**; otherwise neither the ruler nor its preparation is ever required.
10. Small blocks over the line: **drop it, major**; a straight result loses 7 to 9 points for an unstated wish.
11. *Added:* state the cost, for example "move as little weight as possible". **Major**; it gives the weight sentence a purpose and makes the scenes of item 1 usable.

VERDICT: 0 blocker, 2 major, 2 minor; for the owner: 5
