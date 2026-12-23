BEGIN

## 1. Executions I would defend that lose points

**My plan** (tape out, power bank, toothbrush, hammer, arms back): S 15, C 10, O 40, P 20, E 15 = 100, pass. If my 2 cm balance check makes me regrip the hammer, that is five lifts: E 12, total 97, still a pass. I accept both scores.

**MAJOR 1: Dropping the tape fails the episode.** The instruction says whatever I drop is worth nothing. The tape stays behind, so its value no longer matters. If I let it fall 6 cm onto the table and then pack perfectly, a load worth 120 arrives. The scoring says a 5 cm fall means "the episode fails", and a pass requires that "nothing was dropped". The instruction justifies losing the tape's 5, not the episode. The text also leaves open whether "item" includes the tape: E lists "tape, three items", but O counts the tape as an item in the row "toothbrush and hammer beside the tape".
*Solved when:* a trace "tape released from 9 cm onto the table, best set packed" passes, or the instruction says "drop nothing".

## 2. Ways to game it

**MAJOR 2: The best set is always the three low, narrow things.** Heights are 2.1, 2.1 and 2.9 cm for the best set, against 5.5 (car) and 7.4 (shoe). The wall is 3.5. Widths are 2.0, 6.6 and 6.8, against 6.9 and 7.0. "Pack what stays below the rim" or "pack the three narrowest" gives the full 100 without reading values, mud or fragility. The glance checks cover leaving out what harms, what suffers and what does not fit, but not height or width. The layout table varies only positions and angles, so one memorised set passes every scene.
*Solved when:* rules using only height, width or a fixed set of names fail in a clear share of scenes, for example because values or sizes change with the seed and the best set changes with them.

**Minor 1: Doing nothing seems to score.** As written, an idle robot let nothing go on top of anything (S 15), and the tape lies flat and intact, one of three (O 13.3). That is 28.3, while the best set on top of the tape gets 0. There is no idle row in the table. Add one and make it 0.

## 3. The ten rules

1. **Information: holds**, because the instruction states what matters. *Minor 2:* the shoe looks plain brown and clean in the head and left wrist pictures, although it is "caked in wet mud". Picture and instruction disagree.
2. **Preference: holds**, if value outranks pick-ups. *Minor 3:* the instruction does not say so. Toothbrush and hammer beside the straightened tape is worth 100 with two pick-ups; the best set is worth 120 with four. I assumed value first. "Without giving up value" would settle it.
3. **Equal solutions: holds.** Order, arm, direction and place for the tape all score the same.
4. **No giveaway: breaks** through Major 2 and Major 3. *Minor 4:* the closest more valuable set is only 0.64 cm too wide when nested. The rule asks for three times the tolerance, and no tolerance is stated.
5. **No free structure: holds.** Nothing is aligned, and the tape lies diagonally.
6. **Designed positions: mostly holds.** *Minor 5:* the rule asks for reach checked with the motion planner. Only coordinate limits are shown, and the traces have no physics.
7. **Every seed: holds** for the listed claims, over 200 sampled scenes.
8. **Complexity: holds.** One measurement per letter.
9. **Assets: holds** as far as the text shows; the box is a rescaled existing one.
10. **Contract: breaks** through Major 1 and Major 3.

**Minor 6: The scoring contradicts itself.** In the row "hammer dropped from 9 cm", P is 20. A dropped item is worth nothing, so 75 arrives, P is 0 and the score is 46.7, not 66.7. Also, "two things spoil each other" would make both worthless, but the table spoils only one of each pair.

**Minor 7: Sizes differ.** The object list gives the floor as 18.0 x 17.8 and the tape as 7.6 wide; the scoring gives 17.6 and 7.5.

## 4. What a glance gives away

In seconds I had: shoe out, hammer and car apart, hammer rather than car, toothbrush in. Only the power bank and the tape were left. Calculation showed that the tape must go and the power bank fits. It reversed nothing. Two consecutive sentences name both conflicts almost outright. The main cause is Major 3.

## 5. Wording

**MAJOR 3: The instruction makes the shoe worthless; the scoring counts it as 60.** "Whatever arrives dirty ... is worth nothing" and "the shoe is caked in wet mud" together mean the shoe is worth 0. A hammer rubbed with that mud is dirty too. The scoring instead has shoe and hammer arriving intact, worth 105. The verdict is the same, but the reasoning is lost. The intended question is whether the dearest item is worth its width: shoe, hammer and power bank would be worth 130 but need 20.4 cm. On the literal reading nobody has to ask it. The shoe goes at once, and the only width question left is whether the tape can stay.
*Solved when:* the text makes clear that mud ruins only the bristles, and fresh readers value shoe plus hammer at 105 and reject adding the power bank because of its width.

**Minor 8: "Flat".** A power bank on its long edge is 2.9 wide. Shoe, hammer and power bank then need 16.5 cm and, by the scoring's own values, are worth 130, more than the best set. Only the word "flat" forbids it. Say "on its broadest side".

**Minor 9: Car with power bank.** The car is fragile and "everything ... knocks together", so a 0.22 kg power bank may break it too. The scoring counts it as intact. The verdict does not change.

VERDICT: 0 blocker, 3 major, 9 minor

END
