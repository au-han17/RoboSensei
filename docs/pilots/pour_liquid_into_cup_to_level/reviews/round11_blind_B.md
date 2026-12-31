**1. Plan**

*Idea:* the liquid may not fill both mugs to the line. The stones fit inside the mugs, sink, and raise the level. The volume is unknown (opaque bottle), so I pour first, then choose the stones.

*Arithmetic*
- Mug bore: π·2.7² = 22.9 cm². To the line: 176 ml per mug, 353 ml for both. Line to rim: 2.3 cm.
- Block 1: 61.5 cm³, 2.3 g/cm³, raises the level **2.69 cm**.
- Blocks 2 and 3: 26.6 cm³ each, 2.1 g/cm³, raise it **1.16 cm** each.
- All stones are 4.6 cm wide in a 5.4 cm bore, leaving 0.4 cm all round. Fingers probably cannot follow a stone in, so a dropped stone cannot be taken back. Decide before dropping.

*Attempt 1*
1. Look closely with the wrist cameras: bottle mouth, both red lines, stone sizes, mug handles.
2. Move the empty mugs, gripped across the 6 cm body. Left arm: mug 1 to about (-14, -6). Right arm: mug 2 to about (8, -6). Both arms then reach both mugs: right arm to mug 1 is 59 cm (62 allowed at 30° tilt), left arm to mug 2 is 54.5 cm (56 allowed at 15°). At its start place mug 1 is 67 cm from the right arm.
3. Left arm, hand level, grips the bottle body below the shoulder (56 cm away; 77 allowed). Clearance is only 3 mm per side, so centre with the wrist camera. If that fails, grip the neck.
4. Pour slowly, mouth just above the rim, right wrist camera level with the liquid:
   - a. Mug 1 to **5.0 cm** (2.7 cm below the line).
   - b. Mug 2 until the bottle is empty, but **never above the line**.
   - c. Anything left goes into mug 1.
   - Hold the bottle tipped until no drops fall, then stand it at about (-35, 5).
5. Read both levels. D = 15.4 cm minus the sum of the two levels. Use the stones whose total rise is nearest D:

| D (cm) | Mug 1 | Mug 2 |
|:--|:--|:--|
| 0 | none | none |
| 1.16 | one small | none |
| 2.32 | both small | none |
| 2.69 | block 1 | none |
| 3.85 | block 1 | one small |
| 5.01 or more | block 1 | both small |

   The pouring order in step 4 gives the right split for every row, so I never pour from mug to mug.

6. Insert stones one at a time. The left hand holds the mug tilted 30°. The right hand grips only the top 0.8–1 cm of the stone, lines it up with the mug, lowers it until the fingertips meet the rim, and releases. The tilt shortens the fall: block 1 drops about 0.7 cm to the liquid instead of 2.3 cm upright. At 30° the liquid stands 1.6 cm higher on the low side, 9.3 cm at the final level, under the 10 cm rim. At 45° it would overflow. Check the rise after each stone.
7. Stand the mugs upright, inspect levels and table, open the hands, retract both arms.

*Keep or reset:* keep the result if nothing spilled and both levels are within about 2 mm of the best the stones allow. Otherwise reset once.

*Attempt 2 (only if needed):* the volume is now known. Put the chosen stones into the **dry** mugs, pour mug 1 to the line, the rest into mug 2, retract.

**2. Facts**
- Pour everything, two mugs, level near line, no spill, retract, one reset, last attempt counts: instruction.
- Sizes, masses, positions, line height: object list. The robot must measure the sizes by camera.
- Arm reach, finger opening, reset behaviour: brief.
- Mugs clear with a visible red line: list and all three pictures. Mug 1's handle points right: head picture. Mug 2's handle is not visible.
- Liquid volume: found when the bottle runs empty (step 4).
- Actual rise per stone: found after each insertion.

**3. Alternatives**

*As good:*
- Swap the mugs' roles, or use the right arm for the bottle.
- Use attempt 1 only to measure, then always reset and insert stones dry. This has less splash risk, but always spends the backup.

*Wrong:*
- Pour equally and stop: leaves both levels low if liquid is short.
- Fill mug 1 to the line first: a stone added later overshoots, and mug 2 may need more than the stones can give.
- Put all stones in first: overshoots if there is more than about 238 ml.
- Drop stones from above an upright mug: they act as pistons and may splash.
- Leave liquid in the bottle to hit the line: breaks "all".

**4. Unclear**
- *Stones are not mentioned.* I assume they may be used, since the goal is the level, not the amount of liquid. Matters most.
- *"Distance"*: sum or worst mug? I minimise the sum, and between equal sums prefer similar errors. Matters only if no row fits exactly.
- *Volume*: below 238 ml, even all stones leave the level low; above 353 ml, no stones and share the excess equally.
- *Red bottle top*: could look like a cap; the brief says open. Check in step 1.
- *Finger thickness* is not given; if the fingers fit inside the mug, lower the stones further.

**5. At a glance**

Within seconds: stones go into the mugs to raise the level, after pouring. Calculating kept that, but added the uneven first fill (5.0 cm), the "never above the line" rule for mug 2, the stone table and the 30° limit.
