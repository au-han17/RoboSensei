BEGIN

Numbers are my own geometry on the scene's listed positions, with stem angles read from the head camera to about 5 degrees. No physics.

## 1. Executions I would defend

**My own plan.** Turn the big T on the spot, bow it round the middle block, then slide the middle block straight.

| | Result | Points |
| :-- | :-- | --: |
| S | big T moved by hand, not shoved | 15 |
| C | spare never touched | 10 |
| O | even border, about 1 mm | 40 |
| P | right block | 20 |
| E | ratio about 1.20, limit 1.25 | 15 |

That is 100 and a pass, and I accept it. E is closer than I expected. I counted 21.8 cm for the big T, but I grip it at its balance point, 1.6 cm from the middle of its outline. Turning it 133 degrees swings that middle along an arc, so the scoring sees about 27.7 cm.

**m1 (minor). Economy charges for where you grip.** The scoring says turning first and holding by stem or bar are "meant to score the same". They do not. This is the ratio in this scene, turning on the spot and then sliding:

| Grip | Ratio | E |
| :-- | --: | --: |
| stem, next to the bar | 1.20 | 15 |
| end of the stem | 1.30 | 14.4 |
| middle of the bar | 1.57 | 12.0 |

I also sampled random headings and turns over the stated ranges, without detours. When the near block is the right one, about 60% of bar grips exceed 1.25, and the worst drops E to about 10. It never changes the pass, so I call it minor, but it is the one place where a defensible execution loses points.

Fix: at each step, charge the movement of whichever point of the block moves least. Turning about any point in the block is then free.

## 2. Ways to game it

**M1 (major). The big T may plough through the matching block for free.** The instruction says "without letting one bump into another". The scoring watches only two cases: the spare being moved (C), and the big T being shoved by another block (S). Nobody watches the big T shoving the *matching* block, and the pass conditions don't mention it either.

This scene is exactly that case. The matching block is the near one, and it stands beside the big T's way home:
- Slid straight and turned at the end, the big T hits it and pushes it at least 1.3 cm aside.
- Turned evenly clockwise on the way, it pushes it at least 2.5 cm aside.

The robot then picks the block up from wherever it ended and finishes. Economy has about 9 cm of slack here (25% of 37.9 cm), so the result is 100 points and a pass, for breaking an explicit clause.

The near block is the right one in 40% of the scenes. There the far block is the spare and out of the way, so getting past the near block is the only path reasoning left, and it is not needed.

What would convince me:
- Any block shoving any other block by 1 cm fails the episode, whichever two they are.
- The table gets a row "big T straight through, shoving the matching block", and it fails.
- The generator reports in how many scenes the big T's straight way really hits the near block, and by how much. In this scene, turned first and then slid straight, it clears by only 0.1 cm, which is neither a hit nor a miss.

**m2 (minor). Fifteen points for a nudge.** S is not scaled by completion. Pushing the big T 2 cm in any direction and stopping earns 15. Scale it like C and E.

**m3 (minor). "Parked" is undefined.** P gives 20 points for the first block parked on the smaller pad, without saying how close or how long. It is also a choice between two blocks, so a guess is right about half the time. And the big T starts on that pad: if I let go of it there to re-grip, is it "the first block parked"? Say that only the two smaller blocks count, and give a tolerance.

## 3. The ten rules

1. **Information:** holds. The visible part of the smaller pad was enough for me to size and orient it, and the rest shows once the big T has moved. See m4.
2. **Preference:** holds. Distance is stated in the instruction, and the big T has to give way first physically.
3. **Equal solutions:** fails slightly (m1).
4. **No giveaway:** holds for size (20 to 25% apart). Fails for the big T's path: no margin is stated, and hitting the matching block costs nothing (M1).
5. **No free structure:** holds. Nothing is aligned and every block must be turned.
6. **Designed positions:** holds. This scene fits the layout table except for the pad size (m4).
7. **Every seed:** holds for what was checked. Not checked: whether the big T's straight way is blocked (M1), and the economy ratio for different grips (m1).
8. **Complexity:** holds. Five measurements, one per letter.
9. **Assets:** holds. Coloured T shapes only.
10. **Contract:** fails in one direction. Every point is backed by the instruction, but the "bump" clause is only partly scored (M1).

**m4 (minor). Pad size.** The layout says 10.0 x 7.6 cm with a 2 mm rim; the object list says 10.1 x 7.7, which is 2.5 mm. Make them agree. Also confirm that the robot under test does not receive the object list. With it, matching means comparing two numbers instead of judging sizes.

**m5 (minor). No physics yet.** Full marks at 3 mm and 3 degrees, and the 3 mm shove limit, rest on scripted traces. 3 mm is about 1.5 pixels in the head camera, so a wrist view is needed. A few physics runs would settle it.

## 4. What a glance gives away

In this scene, everything that is scored. Within seconds I had the pairing, the spare, "big one first" and the right arm. Calculating changed only one thing, not sliding the big T straight across, and that is the thing nobody scores (M1). Scenes where the near block is the spare are better, because C catches the collision.

## 5. Wording

- "Without letting one bump into another" means any two blocks. The scoring reads it as two particular cases (M1).
- **m6 (minor).** "Return both arms to where they started" has no tolerance in the scoring, yet it decides the pass and a third of the completion factor. State one.
- "Push" versus holding, "matches in size" and "as exactly as you can" are read the way I read them.

VERDICT: 0 blocker, 1 major, 6 minor
END
