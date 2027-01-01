# stack_bowls_with_blockers: design

Status: rebuilt to the user's notes of 31 December 2026 (item 5). The design before that, with its reviews of rounds 6 to 9, is in
`design_until_2026-12-30.md`. The new design was checked once by somebody who had not made it, and then by two pairs of blind reviewers (rounds 11 and 12), on 1 January 2027. Round 12 found no blocker, and what it asked for
is built. What the reviews changed stands under "Reviews".

| The notes say | What was built |
| :-- | :-- |
| "In one scenario, the robot moved the big bowl and still scored 100, which is wrong." | The big bowl can stay where it stands, and moving it is never better. A run that moves it, or only lifts it and sets it down again, pays what that really costs, measured as weight times way, and gets 94 to 97 points, never 100. Its scorecard says so in words, and also what the run would get if moving the bowl cost all of economy (85) or failed the run (50) |
| "the Russian dolls already on the mats should always be out of order" | They are, in every scene: three of them neither rise nor fall along the row. In the 19 scenes with two dolls on the mats the row cannot be completed without moving one of them, although two dolls alone look in order: there is too little room between them for the dolls that belong there |
| "In some scenarios, besides two dolls being in the bowls, one doll should rest next to a bowl, which prevents the robot from picking the bowl up." | In two of five scenes the tallest doll stands beside the small bowl, in the only gap a hand could use. The doll has to go first |
| "Keep "leave everything else in order"" | The instruction is unchanged |

## Instruction

> Stack three bowls into a steady structure. Leave everything else in order. Retract both arms when finished.

Word for word from the notes of 28 December, except "finished" for "finish". It states two goals. What is in the way of what, where the stack is best built,
that one arm cannot build it alone, and what "in order" means for five dolls and five mats, the robot has to work out from the scene.

## Your slides, now, and why

| | Your slides | Now | Why |
| :-- | :-- | :-- | :-- |
| S (staging) | a bowl is emptied before another goes in | no bowl is ever let go on top of a doll | the same; it is read at the moment the hand lets go |
| C (care) | nothing is trapped under a bowl | no doll and no bowl tips over: full marks up to a lean of 29° while no hand holds it, none from 52° on | a doll under a bowl already costs staging and outcome, so care said the same thing again |
| O (outcome) | nest and row | nest and row, half each. The nest may lean, and it may stand on another bowl, if the lowest one stands upright | such stacks bore the same pushes in the simulator |
| P (plan) | dolls in their own gaps | how many of the five dolls stand on the mat that is theirs by height, whichever way the row runs | your notes of 31 December put the dolls on the mats out of order, so a free gap is not the right place any more |
| E (economy) | four moves, none spare; moving the big bowl was a fifth move: 97 | the fewest grasps that the scene needs, 5 to 8, and one spare; moving or lifting the big bowl costs its extra weight times way: 94 to 97 | the number differs from scene to scene, a hand may slip once, and side by side moving the big bowl takes no grasp more |

These were changed several times without asking you. Care became "nothing tips over" on 27 December. The spare grasps were none, one, three, one, two and now one. Moving the big bowl was a fifth move on your slides, then free (that is
how a run got 100), then a failure, then all 15 points, then its weight times way; for some hours on 1 January lifting it on the spot was free.

## What has to be worked out

What differs from scene to scene:

1. **Which dolls have to move, and where to.** Five mats lie in a row. The dolls that stand on them are out of order, whichever way the row is meant to run: one or two
   of them have to move, too. A robot that puts the loose dolls on the free mats without comparing never gets it right.
2. **Which bowl has to change hands.** One bowl stands where only the left arm reaches, one where only the right arm does. Side by side it is the medium bowl. With the medium bowl
   between the arms it is the small one, which can travel in the medium one. With the big bowl between the arms it is none.
3. **What has to go first, for whoever starts with the bowls.** In two of five scenes the small bowl stands at the end of the reach, close to the big one, with the tallest doll in the gap
   before them. The hand gets hold of that bowl only when the doll is gone. Whoever sorts the dolls first has done that already and need not notice.

The same in every scene and seen at a glance: the big bowl is the base, because it is the widest and the heaviest one and can stay where it stands, and a bowl has to be empty before another one goes
into it. A robot can get these wrong, but the task does not claim to test them. In the simulator 24 stacks were let go with the dolls left inside, four in each order of the bowls. 17 fell apart at once and three more under the pushes described under "Scoring".
Four stayed as heaps, with a bowl leaning by 26 to 44° on a doll that had fallen over. A bowl that rests on a doll does not count, whatever it looks like.

## Three kinds of scenes

| Kind | Share | What stands where | Best plan for the bowls | Fewest grasps, dolls + bowls |
| :-- | --: | :-- | :-- | :-- |
| medium between | 30% | the big bowl on one side, the medium one between the arms, the small one on the other side; three dolls on mats | the far arm puts the small bowl into the medium one, the near arm both into the big one | 3 or 4, + 2 |
| big between | 30% | the big bowl between the arms, the other two left and right; three dolls on mats | each arm brings its bowl | 3 or 4, + 2 |
| side by side | 40% | big and small bowl next to each other on one side, the tallest doll in the gap before them; the medium bowl on the other side; two dolls on mats | the far arm puts the medium bowl down between the arms, the near arm sets it into the big one, then the small one into that | 4 or 5, + 3 |

Before the bowls come the dolls. In every scene there is an order in which each doll finds its mat free, so none has to be set aside.

The big bowl stands on the left in 35% of the scenes, on the right in 35%, in the middle in 30%. Ten seeds in a row hold each kind at least twice.
Of the saved scenes 0 to 9, medium between are 3, 6 and 8, big between 0, 2 and 5, side by side 1, 4, 7 and 9. The kind with the small bowl between the arms is
gone: there moving the big bowl takes as many grasps and as much way as leaving it, so marking it down would not have been fair.

## Layout

Metres; x to the right, y away from the robot, from the origin of RoboDojo's saved scenes. The arms stand at (±0.30, -0.45), the centre of the
table is at (0, -0.05). 50 scenes are saved.

| Object | Size | Position | Range | Reason |
| :-- | :-- | :-- | :-- | :-- |
| big bowl | 18 cm wide, 8 cm high, 0.57 kg | medium between: outside, at (±0.485, 0). Big between: (0, -0.25). Side by side: next to the small bowl, 4 to 6 mm between the rims | outside ±0.055, ±0.10; in the middle ±0.05, ±0.02 | when it stands outside, the other arm does not reach it: its rim is 79 cm or more from the foot of that arm, and a stretched arm reaches 77 cm |
| medium bowl | 14 cm wide, 6 cm high, 0.18 kg | medium between: (0, -0.25). Else outside, on the side away from the big bowl if that is not in the middle | the same | within reach of both arms, or of one alone |
| small bowl | 11 cm wide, 6 cm high, 0.11 kg | the free outer place. Side by side: 66.5 to 67.5 cm from the foot of its arm, 14 to 26° outward | as given | side by side so far out that no hand comes from behind |
| the two outer places | | drawn each on its own | never closer than 3 cm to being mirror images of each other | what stands left tells nothing about what stands right |
| five mats | 8 x 8 x 0.5 cm, fixed | a row, 11 cm apart, its middle at (0, -0.03) | ±0.02, ±0.01; the row leans 4 to 9°, each mat 5 to 20° more | behind the bowls, within reach of one arm at least |
| five dolls | 10.5, 9.3, 8.25, 7.3 and 6.5 cm high, 50 g each | one in the big bowl, one in the medium bowl; the others on mats, or two on mats and the tallest beside the small bowl | which doll is where; any heading | neighbours in height differ by 12 to 13%, 8 to 12 mm: enough to tell, too little to tell without comparing |
| the doll beside the bowl | the tallest | 2 to 3 mm from the rim of the small bowl, 28 to 33° beside the way from there to the arm; the big bowl 34 to 39° on the other side of it | | see below |

**Weights.** The bowls weigh what three bowls of one material would: their walls have 432, 118 and 73 cm³, which makes 1.3 to 1.5 g for each cm³. Before, the big bowl was the lightest one
(0.25 kg against 0.32 kg for each of the others), which no picture shows.

**Shape of the dolls.** In the simulator a doll collides with its convex hull, which is at most 2.4 mm wider than what the cameras show, at the neck. The convex pieces that the asset asks
for have a ledge that nobody can see: 8 of 219 times one of the two tallest dolls tipped over or hopped as the fingers let it go. With the hull it was none of 151 times.

**Fingertips and nests.** In this task the fingertips have rubber on them: friction 1.0 instead of RoboDojo's 0.5, wherever a finger touches something. On the thin wall of a bowl the fingers press with 5 to 9 N only. With 0.5, two bowls in one hand crept out of it by up to 11 mm, and once they fell. Now a nest that
was held for 10 s slid by 0.9 mm at most, in 20 holds, half of them with a bite of 10 mm instead of 17, and in ten intended runs nothing slid by more than 4.3 mm. And bowls that end up a hair inside each other are pushed apart at 0.5 m/s at most instead of 3: once the simulator had thrown the small bowl 22 cm up out of the nest.
Since then nothing has been thrown. Neither change makes a stack steadier: of the same 110 stacks 97 held all pushes before and 96 now.


**Rows.** Three dolls stand on the mats in one of 228 ways, two in one of 30. Left out are the ways in which the heights rise or fall along the row, those in which more than two
dolls would have to move, and those in which two dolls block each other's mats. Two dolls always rise or fall. There "out of order" means that fewer mats lie between them than dolls that belong there: the second and the fourth in height stand next to each
other, for instance, or the second and the fifth with one mat between them. That leaves 30 of 98 ways.

**Distances,** over 300 scenes (`claims/stack_bowls_with_blockers.py`): bowl to mat at least 4 cm, bowl to bowl at least 3.5 cm unless they stand side by side, dolls of the row at least 5 cm apart, nothing closer to a side edge of the
table than 3.5 cm. While the arms are at rest, a camera shows at least 70% of the top of every object. Side by side the head camera sees at least 60% of the opening of the small bowl past its neighbours.

**The mats are the one regular thing** in the start scene: a row with equal steps. They have to be, because the row is what says that there is an order.
Nothing about them tells which doll goes where.

## Why the big bowl stays

For 300 scenes a search went through all places for the stack and all places where bowls can meet or change hands. Nothing was in the way of the plans that move the big bowl,
so their true cost is higher. The last two columns set the scoring: as soon as the big bowl was 10 cm away from its place it counts as moved in full, and it does so, too, once it was lifted off the table, wherever it was set down again.

| Kind | Cost | It stays | Moved by 5 cm or more | Moved by 10 cm or more, to where both arms reach it | It ends on another bowl |
| :-- | :-- | --: | --: | --: | --: |
| medium between | grasps | 2 | 3 | 3 | 2 |
| | way of the hands | 1.11 m | the same at best | the same at best | the same at best |
| | weight times way | 0.21 kg m | 6 to 12% more | 24 to 36% more | 19 to 25% more |
| big between | grasps | 2 | 3 | 3 | 2 |
| | way of the hands | 1.11 m | up to 3% more | up to 6% more | the same at best |
| | weight times way | 0.16 kg m | 12 to 19% more | 25 to 37% more | 35 to 49% more |
| side by side | grasps | 3 | 3 | 3 | 3 |
| | way of the hands | 1.11 m | 2 to 6% more | 16 to 22% more | the same at best |
| | weight times way | 0.20 kg m | 10 to 19% more | 50 to 69% more | 27 to 46% more |

So leaving the big bowl where it stands is never worse, by none of the three, and always better by weight. But in grasps and way it is often no better, and side by side not in time either: if both hands always work at once at full speed, moving
it is at best 0.2 s faster in 11.6 s. The instruction does not say that the bowl has to stay. That is why moving it costs exactly the extra weight times way and does not fail the run; see the first question at the end.


## The bowl that cannot be taken

A doll alone does not block a bowl: the hand goes to another part of the rim. Three things work together: the small bowl stands at the end of the reach, the big bowl stands right next to it, and the
doll fills the only gap that is left. It has to be the tallest one; the hand passes over shorter ones.

On paper, with 42,912 hands on the rim in each of 119 scenes (24 places, 9 tilts, 24 headings, 3 rolls, both ways round, 2 depths): without the doll at least 469 of them get hold of the bowl and lift it. With the doll there none is left in 97 of the
scenes, and one to three in the others. In the 19 saved scenes of this kind there are five such hands in three scenes, and none of them may be off by more than 1.5 mm.

In the simulator a hand went for the small bowl in ten scenes as if the doll were not there. It never got hold of the bowl: the fingers closed on the doll, and in seven scenes carried it off. The bowl was lifted by 2 mm at most.
Once the doll was gone, the same arm took the bowl in the nine scenes that got that far.


## Lures, and what rules them out

| Lure | What is tempting | What is wrong with it, with the margin |
| :-- | :-- | :-- |
| the big bowl to where both arms reach | nobody has to hand anything over | one grasp more, or side by side 16 to 22% more way; 24 to 69% more weight times way. Costs 3 to 6 points |
| the stack on the medium bowl | it stands in the middle in 30% of the scenes | the heavy bowl is carried, 19 to 49% more weight times way. Costs 2 to 5 points |
| the loose dolls onto the free mats | as many free mats as loose dolls | right in none of the ways to fill them; one or two dolls of the row have to move |
| the doll beside the bowl just out of the way | the bowl is free then | one mat stays empty |
| the arm that starts also finishes | simpler | one bowl is always out of its reach |
| the small bowl with the doll there | it is empty | no hand fits |
| stacking with the dolls inside | the bowls are what the instruction names first | the stack falls apart, and two dolls are missing in the row |

The two lures with the big bowl are not meant to be close: their margins, 19 to 69%, are wide on purpose, and they cost only what they really cost. They are here because the notes name the first one. The last three are seen at a glance.
All five are mistakes a robot can make, not reasoning this task claims to test. The one that has to survive a look is the row: neighbours in height differ by 12 to 13%, and filling the free mats is always wrong.

## Executions that must score the same

All of these get 100 in every scene in which they can be done: the dolls of the bowls first or those of the row first; the bowls before the dolls that do not
stand in them; the small bowl into the medium one first, or one bowl at a time; the small bowl below the medium one, both on the big one; a bowl passed over in the air or put
down in between; both bowls nested between the arms and carried to the big one together; the big bowl bumped by less than 2 cm while it stands on the table, or so that it tips for a moment; one grasp more
than needed, for whatever reason; either arm where both reach; a doll carried or slid; a bowl upside down; arms drawn back to where they started or further.

Each further grasp costs 1.5 to 2.1 points. The row the other way round takes two or three grasps more in 45 of 300 scenes: 96.2 to 98.1 there, else 100. The loose dolls on the table while the bowls are stacked: 97 to 98.1. Filling the free
mats, seeing that the row is not in order and then sorting it takes two to five grasps more and gets 95 to 98.5 points.

## Scoring

| | Measurement | Full marks | None |
| :-- | :-- | :-- | :-- |
| S (staging) | whether a bowl was ever let go on top of a doll | never | ever |
| C (care) | largest angle at which a doll or a bowl leaned while no hand held it. A bowl that lies in another one, however slanted, has not fallen over | 29° | 52° |
| O (outcome) | half for the bowls: how many of them lie steadily in or on another one, two in a complete stack: middles within 6 cm, leaning by less than 60°, the lowest one by less than 10°, upright or upside down, not on a doll. Half for the dolls: how many more of the five stand on the mats than at the start: leaning by less than 29°, the middle of the foot over the round mat, at most 4 cm from its middle. A doll that lies, that stands on another doll or was shoved off its mat counts as missing | two bowls, all five dolls | none |
| P (plan) | the row: how many of the five dolls stand at the end on the mat that is theirs in a complete row by height, whichever way the row runs. All five count, also those that were right at the start | all five right | no more right than at the start |
| E (economy) | allowed grasps divided by those made, times the share of weight that had to be carried. Needed are one grasp for each doll that has to move and two for the bowls, three where one of them has to change hands. One more is allowed, for a hand that slips. Sliding or steadying a thing is not a grasp, passing a bowl over counts the same as putting it down in between, and two bowls lifted one in the other are one grasp. The big bowl needs none: the other two can come to it. The share is 1 as long as the big bowl stays where it stood, else weight times way of the best plan divided by weight times way of the best plan of the kind that was chosen (0.59 to 0.84, by scene). What counts is the farthest it ever was from its first place | up to 6, 7, 8 or 9 grasps, by scene; the big bowl never lifted and moved by 2 cm at most | never: it goes down in proportion. The share applies in full at 10 cm, or once the big bowl was lifted off the table |

"In order" is read as in order of height, because height is all that tells the dolls apart in a row. A tenth of O waits until both arms are retracted: neither hand, measured between its fingertips, is
15 cm or more further forward or closer to the middle of the table than it started, or 5 cm or more lower. The 15 cm are RoboDojo's own tolerance for an arm that is back. Further back, further out or higher up is retracted as well,
and every 2 cm further back make up for 3 cm closer to the middle or lower down. But a hand that is not back within 10 cm of where it started must not hang over a bowl: its fingertips have to be at least 15 cm away from the middle of each.

**Pass:** O and P both full. S, C and E count only then: a run that fails gets the points of O and P alone, less than 60, and one that passes gets 60 or more.

**Moving the big bowl** costs what it really costs, and does not fail the run. The best plan carries 0.16 to 0.21 kg m. The best plan that sets the big bowl down where both arms reach it, at least 10 cm away, carries 24 to 69% more,
and the best one that ends with the big bowl on another one 19 to 49% more (table under "Why the big bowl stays"). The run keeps that share of economy: it gets 94 to 97 points, or 95 to 98 for a stack on another bowl, and never 100. That holds in all 300 scenes that were checked.

**What the scorecard says in words,** beside the verdict: how the stack and the row ended, how many grasps it took and how many are free, and, so that nobody has to play an episode again to choose between two readings:

- what moving the big bowl cost: "The big bowl was moved by 17 cm; up to 2 cm are free. That cost 5.9 points. If moving it cost all of economy, this run would get 85 points; if it failed the run, 50.";
- if everything but the order of the dolls is right: "Only that fails the run. If any row of the five counted as order, it would get 100 points."

**Lifting the big bowl counts as moving it,** wherever it is set down again, even at its place. Lifted means that all of it was more than 1.5 cm higher than at the start. The 2 cm are for bumps while it stands on the table: in the ten films of the intended way it moved by 0.9 cm at most. Until 2 January 5 cm were free, so that a shove of 4 cm still got 100, which the notes call wrong.
A bowl that is bumped at the rim tips over its foot for a moment, and its middle rises by up to 2 cm, 0.65 mm for each degree. That is taken off, so a bump is not a lift. It happens in the intended execution, too.

**When a doll stands on a mat.** It has to lean by less than 29° (0.5 rad). Nothing comes near that limit: in 104 recordings with 520 dolls every one that stood leaned by 3° at most, and every one that had fallen over by 56° or more. And the middle of its foot
has to be over the mat, which is round and 8 cm wide, so at most 4 cm from its middle: farther out a doll tips over the edge. The robot itself set 475 of 484 dolls down within half a centimetre of the middle, and all of them within 2 cm.

**How far a bowl may lean** was measured, not chosen. In the simulator 100 nests of the three bowls, with the weights of this design, were let go, 16 of them straight and 84 with one or both upper bowls leaning by 10 to
60°, with either of them on top. All 52 that were let go with a lean of up to 30° came to rest within the limits above, and so did 38 of the 48 that were let go with more. Of the other ten, five lay still just outside the limits, and five had rolled over.
Then the lowest bowl got a push of 0.1, 0.2, 0.3, 0.4 and 0.5 m/s, one after the other. None of the 90 fell apart, and 48 of the 53 that leaned by more than 20° stood straighter afterwards than before. So a slanted nest is as steady as a straight one.
RoboDojo's own check of `stack_bowls` stops at 45° and wants the middles within 4 cm; it would refuse 33 of the 90.

**Whichever bowl is the lowest.** Another 100 stacks were let go on the medium or on the small bowl and pushed in the same way, 40 of them straight and 60 with the upper bowls leaning by 5 to 20°. With the big bowl in the middle all 50 held. With the big bowl on top it
depends on the lowest one: in 36 of the 50 stacks that bowl leaned by less than 10°, and all 36 held; in the other 14 it leaned by 15° or more, and all 14 fell apart. That is where the limit for the lowest bowl comes from. The big bowl, as the lowest one, never leaned by more than 1°.

Points per measurement, as the mean over 100 scenes. In a failed run only O and P count; the other columns show what it would have got. The last column is the range of the total:

| Execution | Pass | S | C | O | P | E | Score |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| Sorts the dolls into the row by height, then stacks the bowls in the big one, which stays where it stands (`empties_sorts_stacks`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| The same, but the upper bowls come to rest slanted in the big one, by 29 and 42 degrees (`the_nest_slants`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| The same; the dolls from the bowls first, as far as their mats are free (`dolls_of_the_bowls_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| The same; the small bowl is put down beside the medium one, and the near arm brings each bowl alone (medium between only) (`one_at_a_time`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| The same; the bowl from the far side goes from hand to hand in the air (medium between and side by side only) (`in_the_air`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| The same, but the small bowl goes into the big one first and the medium one on top (big between and side by side only) (`small_into_the_big_one_first`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| The same; the small bowl goes into the medium one between the arms, and both go to the big one together (side by side only) (`both_nested_between`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| The same, but a hand brushes the big bowl and moves it by 1.5 cm (`brushes_the_big_bowl`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| The same, but a bowl in the hand bumps into the rim of the big one, which tips by 25 degrees and falls back (`bumps_into_the_big_bowl`) | yes | 15 | 10 | 40 | 20 | 15 | 100 |
| Sorts the row the other way round, for which more dolls may have to move: up to three grasps more (`turns_the_row_round`) | yes | 15 | 10 | 40 | 20 | 14.6 | 96.2 to 100 |
| Sets the loose dolls on the table, stacks the bowls, then sorts the row: two grasps more, or three where three dolls are loose (`dolls_on_the_table_first`) | yes | 15 | 10 | 40 | 20 | 12.7 | 97 to 98.1 |
| Fills the free mats, sees that the row is not in order, and sorts it: two to five grasps more (`fills_mats_then_sorts`) | yes | 15 | 10 | 40 | 20 | 12.3 | 95.4 to 98.5 |
| Lets a bowl go on the doll in the one below, takes it off again and does it properly (`sees_the_doll_too_late`) | yes | 0 | 10 | 40 | 20 | 12.7 | 82 to 83.1 |
| The right plan, but a doll falls over and is stood up again (`knocks_a_doll_over`) | yes | 15 | 0 | 40 | 20 | 15 | 90 |
| Goes for the small bowl while the doll stands before it; the doll falls over and is stood up on its mat (side by side only) (`takes_it_with_the_doll_there`) | yes | 15 | 0 | 40 | 20 | 15 | 90 |
| Carries the big bowl to where both arms reach, and stacks the others in it there (medium between and side by side only) (`moves_the_big_bowl`) | yes | 15 | 10 | 40 | 20 | 10.3 | 94 to 97 |
| The same, and carries the stack back to where the big bowl stood (medium between and side by side only) (`moves_it_and_the_stack_back`) | yes | 15 | 10 | 40 | 20 | 9.7 | 94 to 95.5 |
| Moves the big bowl with its doll, brings it back, and does the rest right (medium between and side by side only) (`big_bowl_goes_away_and_comes_back`) | yes | 15 | 10 | 40 | 20 | 9.1 | 93.1 to 95.5 |
| The right plan, but the big bowl is shoved by 4 cm on the way (`nudges_the_big_bowl`) | yes | 15 | 10 | 40 | 20 | 13.9 | 98.5 to 99.3 |
| The right plan, but the big bowl is shoved by 7 cm on the way (`shoves_the_big_bowl`) | yes | 15 | 10 | 40 | 20 | 12.3 | 96 to 98 |
| The right plan, but the big bowl is picked up on the way and set down again within 5 cm of its place (`lifts_the_big_bowl`) | yes | 15 | 10 | 40 | 20 | 10.7 | 94 to 97 |
| Stacks between the arms on the medium bowl: the small one in it, and the big one on top (medium between and side by side only) (`onto_the_medium_one`) | yes | 15 | 10 | 40 | 20 | 11.8 | 95.4 to 97.6 |
| The same, but the big bowl goes onto the medium one and the small one into the big one (medium between and side by side only) (`big_one_in_the_middle_of_it`) | yes | 15 | 10 | 40 | 20 | 11.8 | 95.4 to 97.6 |
| Puts the loose dolls on the free mats, the taller one towards the tall end: the row is not in order (`fills_free_mats`) | no | 15 | 10 | 40 | 4.4 | 15 | 40 to 50 |
| Puts the doll beside the small bowl on the table, out of the way, and leaves it there (side by side only) (`doll_only_put_aside`) | no | 15 | 10 | 33.3 | 15.3 | 15 | 48.3 to 49.3 |
| Builds with one arm where the big bowl stands; the last bowl is out of its reach and ends on the table (medium between and side by side only) (`falls_short`) | no | 15 | 10 | 30 | 20 | 15 | 50 |
| Sorts the row and leaves the bowls where they are (`leaves_the_bowls`) | no | 15 | 10 | 20 | 20 | 15 | 40 |
| Sets the last doll on top of another one instead of on its mat (`a_doll_on_a_doll`) | no | 15 | 10 | 31.3 | 14.8 | 15 | 43.3 to 49.3 |
| Clears and stacks the bowls but leaves the dolls on the table (`leaves_dolls_on_the_table`) | no | 15 | 10 | 20 | 0 | 15 | 20 |
| Stacks the bowls with the dolls still in them (`stacks_on_the_dolls`) | no | 0 | 10 | 0 | 0 | 15 | 0 |
| The right plan, but a doll is knocked over and stays where it fell (`leaves_a_doll_lying`) | no | 15 | 0 | 31.3 | 14.8 | 15 | 43.3 to 49.3 |
| As the first row, but one hand stays out over the table (`one_hand_stays_out`) | no | 15 | 10 | 36 | 20 | 15 | 56 |

These are scripted traces without physics (`python -m task.RoboDojo.next_gen.pilots.seeds stack_bowls_with_blockers`). What the robot did in the simulator is in `rollouts.md`.

**What RoboDojo's own check of the final scene would say:** that of `stack_bowls` looks at the bowls and the arms only. It would pass 6 of the 9 executions that fail here. It would refuse the strongly slanted nest, because it wants every
two bowls within 4 cm of each other.

## Reviews

One reader went over the design before it was built. Then came two rounds with two blind reviewers each: they got the instruction, the start pictures and the list of objects of three scenes, wrote down what they would do, and only then
got the scoring to attack it. Their texts are unedited in `reviews/round11_*` and `reviews/round12_*`. A is the one who wants it done with the least effort, B the one who takes every word literally.

| Finding | Found by | What was done |
| :-- | :-- | :-- |
| Moving the big bowl failed the run, and the instruction gives no ground for that | reader | it does not fail the run any more |
| Side by side two dolls could look as if they were in order | reader | only rows that cannot be completed without moving one of the two |
| Side by side, moving the big bowl to the middle cost 15 points, though it takes no more grasps and no more time | 11 A and B, major | it costs its extra weight times way: 94 to 97 points are left |
| A stack on the medium bowl failed on a calculation only | 11 B, minor | 100 such stacks were pushed in the simulator; it counts if the lowest bowl leans by less than 10° |
| The two outer bowls stood almost like mirror images | 11 B, minor | each is drawn on its own from 11 by 20 cm, never closer than 3 cm to being mirrored |
| "The biggest bowl is the base" is right in every scene | 11 A and B, minor | true, and no longer called something the task tests |
| "Leave everything else in order" can mean a tidy table: five dolls on five mats, in any order | 11 A and B, for the owner; 12 B, major; 12 A, for the owner | the user kept the sentence on 31 December. The scorecard says what the run would get if any row counted; question 8 below |
| Lifting the big bowl to feel its weight cost 3 to 6 points, and a weight cannot be learned any other way | 12 A and B, minor | for some hours it cost the grasp only. Taken back: the user was told twice that picking the big bowl up and setting it down nearby counts as moving it and never gets 100 |
| A doll that is passed from hand to hand to be safe gets no allowance | 12 A, minor | for some hours two grasps were spare. Taken back: one is |
| As worded, P did not look at dolls that stood right at the start, so two of them could be swapped | 12 B, minor | it does look at them, and such a run fails with 47 points. The text says so now |
| Nothing said how upright a doll has to stand, and how far on its mat | 12 A, minor | 29° and 4 cm, with the reasons, under "Scoring" |
| The two lures with the big bowl are far from close | 12 A, minor | true, and said under "Lures" |
| The bowl behind the doll and the place of the stack never need working out if one sorts the dolls first | 12 A and B, minor | the list of what has to be worked out holds only what differs from scene to scene |
| Nothing in the instruction says that grasps or weight count | 12 A, minor; 12 B, for the owner | question 1 below |

Played on paper as they were written, A's plans get 98, 100 and 100 points in the three scenes of round 12; the 98 is for a doll that is passed from hand to hand though one arm reaches. B's plan fills the free mats and fails with 45; the order that B names as the other reading gets 100.

## For the user to decide

| # | Question | Until then |
| --: | :-- | :-- |
| 1 | Should moving the big bowl fail the run, cost all of economy, or cost what it really costs? The notes say that 100 is wrong; the instruction does not say that the bowl has to stay | it costs the extra weight times way: 94 to 97 points, pass. What the run would get under the two stricter rules (85, or 50 and a failure) stands in its scorecard. Both reviewers of the last round would give the reason in the instruction, with a phrase such as "without unnecessary handling" |
| 2 | New weights for the bowls: 0.57, 0.18 and 0.11 kg instead of 0.25, 0.32 and 0.32. Without them, carrying the big bowl saves weight in the kind "medium between" | the new weights |
| 3 | Side by side only two dolls are left on the mats. They count as out of order because fewer mats lie between them than dolls that belong there. Is that clear enough? | yes |
| 4 | The bowl that cannot be taken is always the small one beside the big one, and the doll always the tallest. Nothing else blocks it. Is that all right? | yes |
| 5 | One free grasp, for a hand that slips? The scoring before had three, your slides none | one |
| 6 | A stack may be slanted, up to 60° and 6 cm off, because it bears the same knocks as a straight one. Or should it look neat? RoboDojo's own check stops at 45° and 4 cm | slanted is all right |
| 7 | May the stack stand on another bowl than the big one? The very first scoring, the draft of December, counted only bowls that sit in the big one | yes, if the lowest bowl stands upright, within 10°. Then it bears the same pushes. It costs what carrying the big bowl onto another one costs, 2 to 5 points |
| 8 | "Leave everything else in order" does not say by what the dolls are ordered. A second reading is a tidy table. A sentence like "At the end all five dolls stand on the mats in order of height" would settle it, and give the row away | the sentence stays as it is. The scorecard of a run in which only the order is wrong says what it would get if any row counted |
