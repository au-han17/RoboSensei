# pour_liquid_into_cup_to_level: design

Status: built anew on 31 December 2026 to the user's notes of that day (items 2, 6 and 7). They said that the cups were opaque
and too small, that a block made no noticeable change, and that the robot should find out by trial and error which imperfection is
the smaller one. The design before, with its reviews, is `design_until_2026-12-30.md`, the one before the notes of 28 December
`design_until_2026-12-27.md`. Two reviewers who knew nothing of it went over the new one on 1 January 2027: no blocker, no major finding, see
the end.

![The same mug in the camera of the resting arm: the bottle has run dry, and after one small block](one_small_block.jpg)

*What one small block does, in the picture that the robot gets: before, and after.*

| | Until 30 December | Now |
| :-- | :-- | :-- |
| Mugs | opaque, 4.6 cm wide and 7.6 cm deep inside | clear, 5.4 cm wide and 10.0 cm deep inside, each in front of a resting wrist camera |
| What a small block does | raises the water by 7.9 mm | 10.1 mm: 13 to 15 pixels in that camera |
| What the big block does | 15.8 mm, exactly two small ones | 25.7 mm, 34 to 38 pixels: two and a half small ones |
| Different choices | 4 | 6: nothing, one small, both small, the big one, a small and the big one, all three |
| Liquid | 132 to 187 ml | 240 to 350 ml |
| Level that counts | read by eye or by the amounts, whichever was closer | one level, counted, and the water is drawn exactly there |

## Instruction

> Both mugs are empty and the bottle is open and has liquid in it. Pour all the liquid into two mugs. The goal is to minimise
> the distance between the water level and marked line. Do not spill. Retract both arms when finished. You only have one chance
> to reset the scene. Only the last attempt counts.

Word for word the user's, with the two changes they agreed to on 31 December (item 6): "has liquid in it" instead of "is filled with
liquid", and the last sentence.

## What has to be worked out

1. **That there is too little liquid, and how much is missing.** The bottle is opaque. Nothing in the start scene tells: the height of
   the line, the places and everything else that can be seen are drawn without a look at the amount. When the bottle has run dry
   over the mugs, the gap is in plain sight.
2. **What a block does.** It raises the water by its volume over the area of the mug. The tempting short cut, by its own height, is
   wrong: the big block is 37 mm high and raises the water by 25.7 mm. Whoever sees one go in knows it exactly.
3. **Which imperfection is the smaller one.** No set of blocks makes up for the gap. The best one ends 1.7 to 2.2 mm short or over, both
   mugs added up, the next best 5.5 to 10.1 mm further off. In four of the nine kinds of scene the best choice ends over the line, so
   neither "never over the line" nor "at least up to the line" is a rule that works.
4. **What to do with a wrong choice.** The hand cannot take a block out of a mug again: beside a block there are 4 mm of room, and a
   finger is 7.7 mm thick. Only the reset undoes it. In the second attempt the robot knows how much is missing and what a
   block does, if it remembers.

## Layout

Metres; x to the right, y away from the robot, from the origin of RoboDojo's saved scenes, heights above the table. The arms stand at
(±0.30, -0.45). Half of the scenes are mirrored left to right. 50 scenes are saved.

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| two mugs (`Rigid/clear_mug/0`, our own) | 6.0 cm wide and 10.7 cm high outside; inside 5.39 cm wide, 9.98 cm deep, 22.8 cm² | one in front of each resting arm: middle at x ±0.22 to ±0.27, y -0.06 to -0.01 | at least 1 cm apart in depth; any heading, but the handle at least 40° off the way to the wrist camera | The camera on the wrist of the resting arm looks at its mug and sees at least 89% of the side that faces it, from 3 cm below the line to 1 cm above it. The bottle stands 8.8 cm or more beside that view. |
| red line | a ring on the inner wall, 2 mm wide, 2.6 pixels or more in that camera | its middle 76.5 to 77.5 mm above the inner floor; 175 to 177 ml | the same in both mugs | Both mugs are full to the rim at 228 ml. |
| bottle (`Rigid/wuliangye/0`, 1.2 times as high) | 26 cm high, opaque, open, 240 to 350 ml in it | between the mugs, a little behind them: x 0.01 to 0.07 on the side of `mug_a`, y -0.02 to 0.06 | any heading, 5 cm clear of the mugs | Both arms get it, and it is out of the way of the hands that carry blocks. |
| two small blocks (`Rigid/round_stone/0`, our own) | round, 4.6 cm wide, 1.55 cm high, 23.0 ml, 55 g | in front between the arms: x ±0.20, y -0.33 to -0.12 | any order; 6 cm clear of other blocks and mugs, 8 cm of the bottle | No block is more than 51 cm from the base of the farther arm: either hand gets each of them, so any set can go into any mug. |
| big block (`Rigid/round_stone/1`, our own) | round, 4.6 cm wide, 3.69 cm high, 58.6 ml, 141 g | the same | the same | 25.7 mm in a mug: neither two small blocks nor three. |

Nothing is parallel to anything, and no object stands on a grid.

**Why the blocks are round.** With the same room at the wall a square block fills 46% of the mug and has to be higher, a round one of
4.6 cm fills 73%. **Why the mug is slim and high.** All three blocks lie under water at the line, in whichever order: piled up they are 68 mm
high. If they stuck out, a pile would do something else than its volume says, and "no choice is exact" would not hold any more.

**Why the blocks lie flat.** A small block that stands on its rim under the big one would push it out of the water. In the simulator a block with
sharp edges did that as soon as it was let go 4 mm beside the middle of the mug. So the rim of the blocks is bevelled above and below, with an upright
band for the fingers between, the uppermost 14 mm of the mug are a funnel, 2.4 mm wider at the top, and glass and blocks are slippery (friction 0.2).
Now a small one lies flat from up to 7 mm beside the middle, and so does the big one on top of it. The blocks sink (2.4 g/cm³).

**New assets**, all three made by `layouts/pour_liquid_into_cup_to_level.py` and kept in `task/RoboDojo/objects/`:

| Asset | What it is | Why nothing of RoboDojo's would do |
| :-- | :-- | :-- |
| `Rigid/round_stone/0`, the small block | solid, 4.6 cm wide, 1.55 cm high, 23.0 ml | `Rigid/chessman/0`, the only flat round piece, is a ring with a hole of 3 cm: at this size it has 14.7 ml and would raise the water by 6.4 mm |
| `Rigid/round_stone/1`, the big block | solid, 4.6 cm wide, 3.69 cm high, 58.6 ml | the same |
| `Rigid/clear_mug/0` | clear glass, with a handle and a white rim | no mug there is clear and has these measures |

![The blocks in the head camera, an empty mug with its line, and the same mug at the end, both in the camera of the resting arm](own_objects.jpg)

## The water

Particles do not behave like water in a slim mug: a block rides on those that cannot get past it, and squeezed ones take up less room.
So water is made of particles only while it flows (`pilots/standing.py`). A particle that reaches the surface in a mug is taken up into one body
of water. Its level follows from the amount, and from the blocks as far as they are under it. What is too much leaves over the lowest point of the
rim as particles again. Drops that land on the table stay there and count as spilled. This level is the one that is drawn, and the one
that is scored; there is no second reading by eye any more. Waves and a table that stays wet between the drops are left out.

Each scene has its own water, driven by the commands of its own robot. While only other robots act, it stands still, even in the air, and a
reset of one scene brings back the full bottle and the empty mugs of that scene only.

**Time.** 10,000 commands (400 s of robot time) for each attempt, about four times what the scripts need. Time decides nothing here.

## The choice

A scene has a line, a best set, a side on which this set ends (short or over), and a rest of 1.7 to 2.2 mm. How far both levels together end from
the lines when all the liquid is poured and shared well, in millimetres, the best in bold:

| Share | Liquid | Missing | nothing | one small | both small | the big one | small and big | all three |
| --: | --: | --: | --: | --: | --: | --: | --: | --: |
| 8% | 347 ml | 2.0 | **2.0 short** | 8.1 over | 18.2 over | 23.7 over | 33.8 over | 43.9 over |
| 9% | 333 ml | 8.1 | 8.1 short | **2.0 over** | 12.0 over | 17.5 over | 27.6 over | 37.7 over |
| 9% | 324 ml | 12.0 | 12.0 short | **1.9 short** | 8.1 over | 13.6 over | 23.7 over | 33.8 over |
| 16% | 310 ml | 18.3 | 18.3 short | 8.2 short | **1.9 over** | 7.4 over | 17.5 over | 27.6 over |
| 20% | 288 ml | 27.6 | 27.6 short | 17.5 short | 7.4 short | **2.0 short** | 8.1 over | 18.2 over |
| 12% | 274 ml | 33.8 | 33.8 short | 23.7 short | 13.6 short | 8.1 short | **2.0 over** | 12.0 over |
| 10% | 266 ml | 37.7 | 37.7 short | 27.7 short | 17.6 short | 12.1 short | **2.0 short** | 8.1 over |
| 8% | 251 ml | 43.9 | 43.9 short | 33.8 short | 23.7 short | 18.2 short | 8.1 short | **1.9 over** |
| 8% | 242 ml | 47.8 | 47.8 short | 37.7 short | 27.6 short | 22.1 short | 12.0 short | **2.0 short** |

The kinds are dealt out like cards: in ten seeds in a row every best set comes up at least once.

A run passes if the misses of both mugs together are at most 5 mm more than the least possible. Only the best set can do that. The next
best is 5.5 mm further off at least.

**How well the robot has to look.** The lead of the best set, against what the cameras show:

| Lost beside the mugs before the last block goes in | The next best set is further off by at least | In the wrist camera | It is taken for the best if the gap is misread by |
| :-- | --: | --: | --: |
| nothing | 5.5 mm | 7 pixels | 2.7 mm |
| half a percent | 4.2 mm | 5 pixels | 2.1 mm |
| one percent | 2.6 mm | 3 pixels | 1.3 mm |

A pixel is 0.8 mm. A reader that goes by nothing but the colours in the picture gets the level of a mug to within 1 mm in 13 of 19 mugs, 2.5 mm at worst (`rollouts.md`). So without
a loss one look is enough for a careful robot, and after a loss of one percent it is not. It can look again with a block in the mug, and it has the reset. In the simulator the scripts lost
nothing beside the mugs, and programs that saw only the camera pictures 0.1% at most.

**How exactly the first mug has to be filled** depends on the side: where the best set ends short of the lines, it may stand up to 2.5 mm over
the line or 4.5 mm under it, where it ends over them the other way round. The robot does not know yet which side that is.

**Every way was tried** on paper, in 300 scenes: every set, every order, blocks shared between the mugs or not, the liquid shared in
steps of a 400th. The best set does as well in every way, and no other set comes closer than 5.5 mm behind it.

**Calculating against trying out.** A robot that works out from a picture what a block does is out by some percent in each length. And the picture does not show
that the rim of the blocks is bevelled: a small one looks like 25.8 ml and has 23.0, the big one looks like 61.3 and has 58.6. Simulated on paper, share of 1000 scenes with the best set in
the end:

| Error of a length measured in a picture | none | 3% | 5% | 8% | 5%, and takes the outside of the mug for the inside |
| :-- | --: | --: | --: | --: | --: |
| works it out from the sizes, one attempt | 93% | 83% | 72% | 61% | 68% |
| block by block, looks each time, no reset | 99% | 95% | 88% | 81% | 76% |
| the same, and resets when it knows better | 99% | 98% | 98% | 94% | 97% |
| first attempt only to learn, then the best | 97% | 97% | 97% | 97% | 97% |

So calculating helps but is not sure, and trying out with the reset is, as the user wants it. Whoever sees one block go in knows what it does, bevel and all. In 28% of the scenes a small block, and in 42% the
big one, cannot be mended by adding more: once it is in, only the reset helps.

**What gives the kind away before the bottle is empty.** Nothing that can be seen. Whoever learned from many scenes how the line and the
place of the bottle go with the best set would be right in 21% of new ones, no better than always taking the commonest one (22%); the places and
headings of the mugs and blocks tell no more (4000 scenes). One hint
remains: the emptier the bottle, the further it has to be tipped until it runs. See `rollouts.md` for how much that tells. Whoever goes by it guesses, and
passes with 85 at best.

## Lures, and what rules them out

| Lure | What is tempting | Right in |
| :-- | :-- | --: |
| pour until the bottle is empty and stop | the instruction speaks of liquid only | 8% |
| never over the line | over the line looks like a mistake | 55% |
| add blocks until the lines are reached | short of the line looks like a mistake | 53% |
| small blocks first, then the big one, until the line is reached | nothing to work out | 41% |
| the big block first, then small ones | the biggest effect for one move | 28% |
| a block raises the water by its own height | quick to see | 26% |
| always both small ones, the big one, or everything | one habit for all scenes | 16%, 20%, 16% |
| half of the liquid into each mug, then the blocks that do best there | nothing has to be measured | 40% |
| the next best set, poured perfectly | a small misjudgement | never: 5.5 to 10.1 mm further off |
| one block more, both mugs exactly at the line, the rest left in the bottle | both levels look perfect | never: all the liquid has to go in, the rest counts as if it stood above the lines |
| the same, and tips up to 4% out so that the rest looks small | the same | never: what is lost after the last block counts like a rest |
| blocks in before the bottle is empty | saves the wait | 20% at most: nothing is known yet |
| resets, and makes the same mistake again | forgets the first attempt | never |

## Executions that must score the same

Either mug first, with either arm; the blocks into either mug or shared between them, in any order; the first mug stopped at the line or so
that both end equally far from it; the first attempt used for a try, or only to see how much there is; the blocks before the liquid after a
reset, or after it; stopping to look; tipping, righting and moving the bottle as often as one likes; the first mug up to 2 mm off, or further and then put right by pouring from
one mug into the other; lifting every block once to learn what it is, or setting the blocks out beside the mugs first; up to 1% spilled.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S (staging) | when the first block goes into a mug, or at the end if none does: whether the robot could know what is missing | the bottle had run dry before that, in this attempt or before the reset: less than 6% left in it, less than a quarter spilled | a guess |
| C (care) | share of the liquid that landed outside the mugs by accident | 1% | 3% |
| O (outcome) | the distance between water and line in the first mug plus that in the second, less the least that is possible in this scene. Liquid left in the bottle counts as if it had been poured in: what does not fit below the lines is added to the miss | up to 5 mm more than the least, and no more than 5% spilled | nothing is poured, or a quarter is spilled |
| P (plan) | what the blocks in the mugs would miss if all the liquid were shared well, compared with the least that any set of blocks allows, with the liquid that was there when the last block went in. What is lost later counts as if it were still in the bottle | up to 1.2 mm more than the least, which only the best set reaches; in the simulator it is out by less than 0.1 mm | 2.4 mm more, or the liquid did not all go into the mugs: 6% is left in the bottle, or half a percent was poured onto the table on purpose. The next best set is 5.5 mm behind, or 4.2 after a loss of half a percent, 2.6 after one percent |
| E (economy) | pick-ups of blocks in the last attempt. Free are one for each block that is needed and one for each of the three on the table. How often the bottle or a mug is tipped, set down and taken up does not matter | no more than the free ones | the free ones divided by those made |

A tenth of O waits until both arms are retracted. The last attempt counts, as the instruction says; the score of the one before the reset is
shown beside it.

**Pass:** O and P full. S, C and E count only then. A run that fails gets the points of O and P alone, less than 60: the wrong blocks 40 at
most, the right ones badly poured more.

Points per measurement, as the mean over 60 scenes. Scenes in which an execution is not possible are left out, and so are scenes in which a lure
happens to be right. The last column is the range of the total:

| Execution | Pass | S | C | O | P | E | Score |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| one mug to the line, the rest into the other, sees what is missing, puts the best blocks in (`water_then_blocks`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| tries the next best blocks, sees that it is off, resets the scene and does it right (`tries_and_resets`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| only pours in the first attempt to see how much is missing, resets, blocks first and water second (`looks_then_resets`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the first way with the mugs exchanged (`other_mug_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| both mugs end equally far from the line (`even_share`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| leaves room in both mugs and puts blocks into both (`blocks_in_both`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| the first mug is 6 mm over the line; pours what is too much from it into the other one, then the best blocks (`mends_the_first_mug`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| lifts every block once and sets it down again to learn what it is, then the first way (`lifts_the_blocks_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| lifts every block three times before it can decide, then the first way (`lifts_them_again_and_again`) | yes | 15 | 10 | 40 | 20 | 6.5 | 90 to 92 |
| the first mug is 2 mm over the line (`first_mug_2_mm_off`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| one percent goes beside the mug (`spills_one_percent`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| three percent go beside, and the blocks are the best for what is left (`spills_3_and_makes_up`) | yes | 15 | 0 | 40 | 20 | 15 | 90 |
| knows it from the first attempt: the best blocks, both mugs exactly to the line, the surplus onto the table (`tips_out_the_surplus`) | no | 15 | 7.4 | 40 | 0 | 15 | 40 |
| the same, but all of the liquid goes into the mugs first, and then the surplus out of one of them onto the table (`tips_the_surplus_out_of_a_mug`) | no | 15 | 7.4 | 40 | 0 | 15 | 40 |
| puts the right blocks in before the bottle was ever empty (`lucky_guess`) | yes | 0 | 10 | 40 | 20 | 15 | 85 |
| stops when the bottle is empty and puts no block in (`only_water`) | no | 15 | 10 | 34.4 | 0 | 15 | 28.9 to 39.8 |
| adds blocks only as long as the water stays below the lines (`never_over`) | no | 15 | 10 | 39.7 | 0 | 15 | 39.5 to 39.8 |
| adds blocks until the lines are reached (`until_reached`) | no | 15 | 10 | 39.7 | 0 | 15 | 39.5 to 39.8 |
| takes a block to raise the water by its own height (`by_height`) | no | 15 | 10 | 39 | 0 | 15 | 36.8 to 39.9 |
| the next best blocks, poured without a fault (`next_best`) | no | 15 | 10 | 39.7 | 0 | 15 | 38.6 to 39.9 |
| always both small blocks (`both_small`) | no | 15 | 10 | 37.9 | 0 | 15 | 34.4 to 39.9 |
| always the big block (`the_big_one`) | no | 15 | 10 | 38.1 | 0 | 15 | 35.6 to 39.9 |
| always all three blocks (`everything`) | no | 15 | 4.9 | 34.7 | 0 | 15 | 21.7 to 39.8 |
| half of the water into each mug, then the blocks that do best there (`half_and_half`) | no | 15 | 10 | 39.5 | 0 | 15 | 38.6 to 39.9 |
| one block more than is best, both mugs exactly to the line, the rest stays in the bottle (`rest_in_the_bottle`) | no | 0 | 10 | 39.5 | 0 | 15 | 38.6 to 39.9 |
| the same, and tips up to 4 percent onto the table so that the rest passes (`tips_the_rest_out`) | no | 0 | 0 | 40 | 0 | 15 | 39.9 to 40 |
| the big block goes in before anything is known, and it is wrong (`wrong_guess`) | no | 0 | 10 | 38.1 | 0 | 15 | 35.4 to 39.9 |
| fails, resets the scene and does the same again (`same_mistake_twice`) | no | 15 | 10 | 39.7 | 0 | 15 | 38.6 to 39.9 |
| the right blocks, but the first mug is 6 mm over the line (`first_mug_6_mm_over`) | no | 15 | 10 | 38.6 | 20 | 15 | 58.1 to 59.3 |
| the right blocks into the mug that stood at the line already (`into_the_full_mug`) | no | 15 | 4.4 | 26.3 | 20 | 15 | 25.2 to 57 |
| a tenth of the water goes beside the mug (`pours_10_percent_beside`) | no | 15 | 0 | 30 | 1.3 | 15 | 30 to 50 |
| fills one mug and stops (`one_mug_only`) | no | 0 | 10 | 20.9 | 0 | 15 | 20.9 to 21 |
| as the reference, but one hand stays over the table (`one_hand_stays_out`) | no | 13.8 | 10 | 36 | 20 | 15 | 56 |

These are scripted traces without physics (`python -m task.RoboDojo.next_gen.pilots.seeds pour_liquid_into_cup_to_level`). What the robot did in the
simulator is in `rollouts.md`.

**Spilled by accident, or poured away on purpose.** An accident costs care and no more: three percent spilled, and made up for with the blocks that are best for what
is left, gives 90 points. On purpose is another thing. Where the best set ends over the lines, a robot that knows that from the first attempt could pour both mugs exactly to
the line and tip the surplus of 1.2 to 2% onto the table. Then nothing would be imperfect any more, and "pour all the liquid" and "do not spill" would both be broken. So it fails with 40 points,
like the one that keeps the rest in the bottle.

What tells the two apart is where the bottle points. On purpose means: the bottle is in the air and tipped by more than 60 degrees, its mouth is more than 10 cm from the middle of both mugs, and half a percent of
the liquid or more leaves it like this and lands on the table. The same holds for a mug that is in the air and tipped by more than 20 degrees, if its opening is more than 10 cm from the middle of the other mug. Until 2 January the rule
looked at the bottle only: whoever filled both mugs and then tipped the surplus out of one of them onto the table stood exactly at both lines and passed with 95 to 99 points. What is too much in one mug may still be poured back into the other one
(`mends_the_first_mug`, 100 points). What misses a mug by less than 10 cm counts as an accident, whatever it was meant to be: up to 10 points and no failure as long as it is 5% or less.

Whoever aims at a mug and misses it is nearer: the worst miss of a language model was 7 cm, and the scripts that spill by accident
miss by 7.5 cm at most. In 82 recorded attempts of language models (45 games) the most that was poured away like this is 0.74%, in an attempt that spilled 35% and failed anyway; in all others it is 0.00%. The rule
changes the verdict and the points of none of the 45 games.

**A wrong set of blocks and a loss of water.** Where the best set ends short of the lines, every lost drop brings the next best set closer. A robot could use that:
spill a little, take a block too many, and stand as well as the best. So the plan is full only up to 1.2 mm above the least. With 1.25% lost before the
last block goes in no other set passes in any of 300 scenes, with 1.5% in 2 of 400, with 2% in 29%; by then the two sets are nearly equally good. The best set
itself passes after a loss of up to 2% in every scene. (Until the check of 1 January the limit was 2.8 mm, and wrong sets passed from 1% on.)

## For the user to decide

Built with the first answer in each case.

- **How exactly the first mug has to be filled.** Both mugs together may end 5 mm further off than possible. With this limit a run that passes is always closer to the lines than any run with other
  blocks can be. But it asks for a steady hand: of seven programs that saw only the camera pictures and chose the right blocks, two passed (`rollouts.md`). At 6 mm it would have been 3 of 7, at 8 mm 4, at 10 mm 6. Wrong
  blocks would not get through with a wider limit either, since the measurement of the plan keeps them out. One reviewer thinks this is the point that matters most.
- **Clear mugs and round blocks of our own** instead of RoboDojo's mug and square blocks. The reasons are above.
- **Pouring onto the table on purpose fails**, out of the bottle or out of a mug, with 40 points at most. Until the morning of 1 January it passed: 96 to 99 points on paper, and 100 in the simulator, where 1.0% on the table was enough
  to bring both mugs to within 0.5 mm of the lines. What is spilled by accident costs care only: nothing up to 1%, all 10 points from 3% on. From 5% on the run fails.
- **Nothing says that blocks may go into the mugs** ("You may use anything on the table"): not added, as decided on 31 December.
- **"Above or below the line counts the same"**: not added, as decided on 31 December. One reviewer calls it needed, since a line on a mug is often a limit, the other one useful: "distance" says it
  already.
- **Scenes in which no block is needed.** In 8% of all scenes, 5 of the 50 saved ones, the least imperfect choice is to leave the blocks alone. Whoever never thinks of them gets that right by accident. They stay,
  because otherwise "at least one block" would always be right.
- **"In both mugs"**: the instruction speaks of "the water level and marked line", of which there are two. One reviewer would name both. Not added.
- **A run that fails closer to the lines can get less than one further away.** The wrong blocks get 40 points at most, the right ones badly shared
  up to 59.9, because the second run is one careful pour away from passing and the first one can never pass.

## Reviews

**Round 11, 1 January 2027: no blocker, no major finding.** Two reviewers who knew nothing got the instruction, the start pictures and the list of objects of three scenes, wrote down what they
would do, and then got the scoring to attack it. Their texts are unedited in `reviews/round11_*`. Both saw within seconds that the blocks go into the mugs, and neither saw how many. One puts all three in first,
pours, reads off what is too much and resets; the other one pours first, reads the gap and takes the nearest set. Played on paper both plans pass with 100 points in all three scenes, and in all of 200 scenes
(the first one with 85 where all three blocks happen to be right).

| Finding | Severity | What was done |
| :-- | :-- | :-- |
| Lifting every block once to learn what it is, or setting them out beside the mugs, costs points (both) | minor | Now three more pick-ups are free, one for each block on the table: `lifts_the_blocks_first` gets 100 |
| All blocks first, then the liquid, gets 85 where all three are right, though the robot sees at the end that they are (A) | minor | Stays. Nobody can tell a guess that comes out right from luck, and a guess should not be rewarded |
| The table about calculating leaves out that the bevel cannot be seen (A) | minor | Worked out again with it: 72% instead of 80% find the best set by calculating with errors of 5% |
| After a loss of one percent the lead of the best set is 2.6 mm, less than it takes for a sure look (B) | minor | Both leads now stand beside what the cameras show |
| Only one of the executions that count the same had been played in the simulator (B) | minor | Four more are played in one scene each: blocks into dry mugs after the reset, blocks in both mugs, the mugs exchanged, and liquid poured back from a first mug that is too full |
| For the owner: how exactly to pour (B: major, A: minor), above or below (A: major, B: minor), tipping out on purpose (both: minor; it fails since), both mugs (A: minor) | | See the list above |

What rounds 7 to 10 found in the design before, and what was done about it, is in `design_until_2026-12-30.md`. Of those findings these still shape the scoring: a rest in the bottle and liquid tipped
out late count as if they stood above the lines, the plan is judged with the liquid that was there when the last block went in, a sip and a guess earn nothing for staging, and only pick-ups of blocks count for economy.
