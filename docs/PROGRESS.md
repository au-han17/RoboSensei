# RoboSensei progress

One section per stage of `CLAUDE.md`. Last updated 2027-01-02. How things stood before your notes of 28 December, with the films and
the reviews of the designs of that time, is kept in `progress_until_2026-12-27.md`.

## Where things stand

| Stage | State |
| :-- | :-- |
| 0 Repository | done; public since 30 December. Working papers are kept on this machine only (stage 0 lists them) |
| 1 Quota alert | built and tested, but not running: the hourly check is gone from the app since 26 December, and it takes your mail settings to send anything |
| 2 RoboDojo on 6.1 | done, except for camera images against 5.1, which cannot be made on this computer, and a policy, of which no checkpoint is here |
| 3 Airtight pilots | all five rebuilt to your notes of 31 December; two new reviewers for each found no blocker. What they call major and only you can settle is listed for you |
| 4 KATA in the simulator | done; a failed run can no longer score higher than a passed one |
| 5 Pilots and rollouts | all five run in Isaac Sim 6.1 as they are now. All five have new films; the older ones are kept under their dates |
| Coding agents on the pilots | working. Ten scenes of each pilot are planned for each of Astra 6.3, Gemini Carbon and Fable 5.2. Astra has played all of them, the other two a part; the logs are on this machine |

**Next step: your decisions**, in `docs/pilots/open_decisions.html` (on this machine only). Everything is built with the choice that is described there, so nothing waits.

## The work of 31 December

Your notes of 31 December change all five pilots.

- **Two simulators at a time at most,** those of other projects counted. `contrib/isaacsim61/parity/run.py` keeps the places: a run waits
  until fewer than `SIMULATORS_AT_ONCE` of them are running (one, if that is not set) and until 24 GB of memory and 10 GB on the GPU
  are free. Tested with three runs started together: two ran side by side, the third waited for its place, and the six episodes of push T
  and align that ran at the same time all passed with 100, as they do alone.
- **Several scenes in one simulator, each with an agent of its own.** An agent spends most of its time thinking; now the other scenes move
  meanwhile, and a scene goes back to its start for the next agent without a new simulator. `--scenes` of `src.agent_eval.run` sets how many.
  Tested with the scripts through the agents' tools: six scenes of push T and four of
  bowls, each played twice while a second simulator ran, 20 of 20 with 100, the second round equal to the first in every measurement. A doll in
  a waiting hand moved by 0.02 mm in 40 s. The self-test of the tools: 24 of 24. Pour, whose liquid makes it slow, is still being tried.
- **Claude Code is signed in** since today. All three agents, Fable 5.2, Astra 6.3 and Gemini 4 Carbon, read a number out of a camera picture and
  used no other tool.
- **All scripts of a pilot in several scenes side by side.** `--scenes` of `rollout` sets how many; every scene plays its scripts one after the other
  and is filmed by its own cameras. Tested with nine scripts of align in four scenes at once: each got the points that it gets alone, to within
  0.02. `settle` now watches ten scenes come to rest at once (20 scenes of bowls in 82 s), and `look` takes the start pictures of five.
- **A file for every pilot.** What was one long file for all five is now `pilots/layouts/<pilot>.py`, `pilots/claims/<pilot>.py` and
  `pilots/acts/<pilot>.py`, so that several pilots can be rebuilt at the same time. All executions on paper and all strategies of the library give
  the same tables as before, letter for letter.
- **Objects of our own.** `shapes_of_our_own.py` writes simple shapes in the form of RoboDojo's assets to `task/RoboDojo/objects/`; the loader and KATA
  look there when the downloaded assets have nothing of that name. Tried with see-through mugs that hold liquid and a block without losing a
  particle.
- **Contacts are read faster.** With ten scenes in one simulator more than two thirds of the time went into the placement monitor, which built a numpy
  array for every single contact point. It now reads the three numbers as they are: twelve times as fast. In a run with both ways side by
  side, 11,659 pushes and 33,841 lists of contact points were the same to the last bit.
- **Many episodes in one go.** `src.agent_eval.campaign` plays pilots, scenes and agents in as many simulators as are allowed, goes on where it was
  stopped, plays again what broke off, and gives way when another project starts a simulator or memory runs short. A pilot can set its own limits
  for calls and minutes in its layout file. The agents can now watch: `wait` with `every` returns what the head camera saw meanwhile.
- **The evaluation logs are pages to look at.** `src.agent_eval.logbook` makes an overview, a page for every pilot and one for every episode: the films
  beside the five measurements over time, pictures of the decisive moments, and every step with what the agent said and saw. Every episode is scored from
  its recording with the rules as they are now, so a change of the scoring needs no new episodes.
- **KATA: blocks whose size differs from scene to scene.** `cube:` in a spec may name a parameter of the scene.

## The work of 1 January

The five pilots are rebuilt to your notes of 31 December, one after the other. Each comes here when its scenes, its scoring and its proofs are done and
two reviewers who knew nothing of it have found nothing major any more that could be mended without you. What they left for you is named. The films follow.

- **Pour: clear mugs, and a choice that can be seen.** The mugs are of glass, 5.4 cm wide and 10 cm deep inside, and stand before the resting wrist cameras. The blocks
  are round: a small one raises the water by 10.1 mm and the big one by 25.7 mm, which is 14 and 36 pixels in those pictures. There are six choices of blocks instead of four and nine kinds
  of scene with 240 to 350 ml. The best choice misses the lines by 1.7 to 2.2 mm, both mugs added up, and leads the next one by 5.5 mm or more. Whatever goes into a mug stays there, one reset is
  allowed, and only the last attempt counts. Two reviewers found no blocker and no major fault; their own plans pass with 100. 32 executions on paper have the verdict of the design, 36
  claims hold over 300 scenes, and the intended execution passed with 100 in ten scenes of the simulator. Mugs and blocks are objects of our own (`task/RoboDojo/objects/`), because
  RoboDojo has no clear mug and no solid disc that lies flat in one. Since noon, whoever pours what is too much onto the table on purpose fails, with 40 points at most; in the simulator that had brought
  both mugs exactly to their lines and 100 points. On purpose means that the mouth of the tipped bottle is more than 10 cm away from both mugs. An accident still costs care only, and none
  of 45 recorded games of language models changes its verdict or its points.
  The films are new as well: 39 runs, with both mugs in the picture beside the table. The intended way passes with 100 points in ten of ten scenes, and each of the 20 filmed mistakes fails
  within a point of the design. One run that should pass jammed, because a mug swings in the fingers; `rollouts.md` tells it.
- **Bowls: the big bowl is not worth moving, and the row is never in order.** In your film the big bowl was moved and the run still got 100. The scoring did not look at it at all. Now a run that
  moves it, or only lifts it and sets it down again, pays what that really costs, the extra weight times way: 94 to 97 points, never 100. Its scorecard also says what it would get if moving the bowl cost all of economy (85) or failed the run (50). The dolls that
  stand on the mats are out of order in every scene, so one or two of them have to move as well. Where only two stand there, those two alone look in order, but there is too little room between them for the dolls that belong there. In two of five scenes the tallest doll stands beside the small bowl, in the only gap a
  hand could use; in ten trials in the simulator no hand got hold of that bowl with the doll there. The bowls now weigh what bowls of their size weigh (before, the big one was the lightest). 31 executions on paper have the verdict of
  the design, 48 claims hold over 300 scenes, and the intended execution passed with 100 in ten scenes of the simulator. Two rounds with two new reviewers each found no blocker. One major point is left, and it is yours: "Leave everything else in
  order" does not say by what the dolls are ordered. A reviewer stacked the bowls well, stood all five dolls on the mats in any order, and got 45 points. You kept the sentence, so it stays; the scorecard
  of such a run says that it would get 100 if any row counted.
- **Push T: three red shapes for three blocks, and none that a block fills.** Of every red shape one part, its bar or its stem, has exactly the measures of a
  block's part; the other part is longer or shorter, and never evenly on both sides. Every block is needed, and the unmatched area of all three shapes adds up (red left showing plus block
  sticking out). There are six ways to deal out the blocks, and the best one leaves at least 20 cm² less than any other. In 24% of the scenes the three exact parts point to three different blocks; in
  the others they do not settle it, and somebody has to add up areas. The count of tries starts at ten points and loses two with every further try. A run passes if less stays unmatched than any other deal could leave at
  best; the tables also say whether the deal was right and whether every block lies within 7 mm and 7° of its best place. Two rounds with two new reviewers each: the last one found no blocker and no major fault. 38
  executions on paper have the verdict of the design, 76 claims hold over 600 scenes, and the intended execution passed with 100 in ten scenes of the simulator. The red of the shapes is an object of
  our own (`Geometry/red_square`), because three shapes with parts of any length cannot be made from RoboDojo's red T. The films follow.
- **Align: black tables with legs, and a small one that looks big enough.** In the film the robot stood all four blocks on the small surface. Now both surfaces are black oval tables on four legs.
  The small one is a narrow tray: along its middle it is just longer than the row (14.1 cm for a row of 14, 13.1 for one of 13), but its edge rises at both ends, and there the last block leans on it, about 2 cm too high.
  In the simulator none of 48 rows of four, in every order, stood flat there; only a heap in two rows did, and that is no straight row. A big block weighs 2.5 times as much as a small one, and in half of the scenes there is one big block and three small
  ones, so that the habit "big ones first" is sometimes wrong. A block may stand 4 mm off the line. The preparation is over when the ruler touches the first block; then the line through the middles of both big
  blocks counts, and the small ones shall stand a little over it, so that the ruler meets them first. Efficiency counts and is not mentioned. 43 executions on paper have the verdict of the design, 44
  claims hold over 200 scenes. In the simulator the intended execution passed with 99 to 100 points in nine of ten scenes; in the tenth the script's hand swept two blocks away on its way to the ruler. The hand now
  keeps its distance, and all ten scenes pass with 100 points. Two new reviewers found no blocker and no major fault. What they call major is yours to decide: no word says that moved
  weight counts, the large table is right in every scene, and small blocks that wait behind the big ones until those are straight get 85 instead of 100. The tables are objects of our own
  (`Geometry/oval_table`).
- **Pack: three kinds of scenes, and nothing as long as the box.** You said that all things still had the length of one edge of the box. Now no length comes closer to an edge than 1.6 cm, and there are three kinds of
  scenes, a third each. The prices, the instruction and the box, 20.6 x 22.6 cm inside, are as agreed on 30 December; only the sizes of the things change. In each kind another box is the best one: shoe, hammer, power bank and toothbrush (worth
  243 on average), toy car, shoe, hammer and toothbrush (230.25), shoe, tape, toy car and toothbrush (228). What has to stay out misses by 6 mm or more, and a search from more than a million starts found no way to lay it in. The box stands turned by a
  quarter, with its flaps on the long sides, because the hand would run into them on the others. "Whatever goes in has to lie flat on the bottom" and "Leave the flaps open" stand in the instruction. A toy car that falls 5 cm or more is broken and the
  run fails; a hand that has held the shoe soils the toothbrush, which the instruction does not say, as you decided. The five minutes count thinking and moving: the tools tell the time left with every answer, and when it is up, only going home works. 35
  executions on paper have the verdict of the design, 32 claims hold over 200 scenes. In the simulator the intended way passes with 100 in all three kinds, played through the same tools that the models get: about a hundred calls and 62 to 77 s
  of movement, which leaves about two seconds of thinking per call. Two new reviewers found no blocker; what one of them calls major is the soiled hand that nobody mentions, and that is yours to decide. The script of the movements still fails now and then
  (the shoe catches a flap, the toy car slips); it is being mended before the films are made.
- **The first page of the logs compares the models only on the same scenes.** As long as some have not played every scene, its last row and the table of costs count the scenes that all of them have
  played in the same version.
- **A page of an episode says in words what the scoring saw,** where a task offers it: in pour how far off the lines the water stands, how close it could have come, and which blocks lie
  in the mugs. A moment that falls into the last second, after the end of the film, is shown with the film's last picture. In the table of all episodes
  of a task, what does not count in a failed run is pale, and a sentence that differs from scene to scene stands beside each scene. So does what would have been right there, for example which blocks belong into the mugs.
- **Many scenes side by side run a third faster,** with the same results. Each command takes ten steps of the physics, and after every one of them all poses were written to the scene file
  for cameras that look at it once per command at most. The pilots now write them once, at the end (`reads_stage` in `env/environment/base_env.py`; RoboDojo's own tasks are left as they
  were). The pose of a thing that rests is not computed anew each time, and pictures lose their empty fourth channel on the graphics card. Measured with ten robots in pour as long as no water
  flows: 0.19 to 0.22 s per command instead of 0.30 to 0.32 s. All 6,420 poses and 3,210 pictures compared in the simulator are identical, and so are 12,000 control steps and the
  scores of all scripted executions on paper.
- **A false alarm in the test program.** It breaks a game off when the plan of a model is used up, and recognised that by words such as "quota" at the end of the model's
  record. The record also holds the pictures, written out as letters, and in one of them these five turned up by chance. So one game of Astra 6.3 was broken off for no reason; it is played
  again. Pictures are now cut out before the search, and the self-test has a case with these letters in a picture.
- **KATA has three more operators** and a mend, each with a test: what the things put into a region have in common (`kind_in`), the longest row of rising numbers (`longest_rise`), and whether a
  thing lies in the space between two others (`spanned`), which pack will use. Tools for agents may say something in every answer that a task wants known.
- **A frozen simulator ends by itself.** In push T's campaign the simulator stopped moving in the middle of a step (12:34), and the program waited 15 minutes before it began a new
  one; the games of that moment had to be played again. Now it ends after three minutes without a step and writes into `frozen.txt` of the session where each thread stands, which is
  how the cause can be found if it happens again. It is unknown so far. Self-test: 30 of 30.
- **Fable plays the same five scenes of every task first** (`--first claude:0-4` of `src.agent_eval.campaign`). One of its games with 200 calls takes almost 4% of a five-hour window of
  the plan, so about sixteen games fit into one window, and not all 160 will be there at once. The self-test has a check for the order (29 of 29 pass).
  With `--only claude:0-4` it plays nothing but these for now; the same command without it plays the rest later.
  `--few claude:5` lets five of its games run at a time. Without it ten began together at 66% of the window, and seven of them were broken off before the end.
  Gemini's plan was used up for the first time on 1 January at 13:14. Its program names the time at which it can go on, and the campaign now waits until then.
  An agent whose plan is reset while others still play joins them in the same simulator. With `--leave 30` a campaign ends when nobody can play for half an hour, so that the next one can begin by itself.
- **Twenty players may knock at the same moment.** When a simulator was ready, three of twenty games were turned away at the door and had to begin again, because
  the server let only five wait there. Now 128 may wait. The self-test has a check with sixty callers, which fails with the old setting (28 of 28 pass).
- **Two campaigns may run at the same time,** as long as they play different tasks, and no new episode of Claude starts once 70% of a window of its plan is used (80% before): the episodes that still run need
  the rest, and eight of them had to be broken off.
- **The tools told the models a wrong distance between the fingers.** Every answer names how far the fingers of each hand are apart. That number was too small for everything between shut and
  fully open: 3.5 cm for a hand that is 4.5 cm open, and 0.0 for anything thinner than 1.6 cm, such as the rim of a bowl. The tool had taken the measured share of the opening for a command to
  the gripper, and the stand-in of the self-test made the same mistake, so no test noticed. Both are mended since 1 January, 17:00, and the self-test now asks for five widths. The games before that
  time stand: no score uses this number, and in the 73 moments of the bowls games at which a full hand was called 0.0 cm, the models went by the pictures; twice they opened the hand at once.

## The work of 2 January

- **A picture no longer stops the other robots.** Whenever a model asked for a picture, the simulator drew all scenes five times for it alone, and every robot stood still meanwhile. With twenty games side
  by side that was about 80% of the time. Now all who wait for a picture share the drawings, the frames of the films count too, and the other robots move on in between.
  Checked in the simulator on ten scenes of pour side by side: 1,200 pictures were taken both ways, one right after the other. They differ by 0.4 of 255 levels in the middle and by 0.95 at most, as a mean
  over a picture, and never in more than 0.1% of the pixels by more than 40 levels. The same was done with water running into the mugs, in five scenes: 1,218 pictures,
  0.3 to 0.6 levels in the middle and 0.91 at most, and the water stands equally high in both.
  The self-test has a check that nobody stands still for somebody else's picture (31 of 31 pass).
- **The films of align are new.** 33 runs on the black tables. The intended way passes with 100 points in ten of ten scenes: the widest gap under a ruler is 5.0 to 5.2 mm when the last block has been let go and
  0.01 to 0.08 mm at the end. The small table deceives, as you wanted: the fourth block slides off it as soon as it is let go, and a row of four on it gets 0 points. Who tries it and then builds on the large table
  gets 83 to 96 points, who then builds on the bare table 65. Each of the other runs got the verdict that it was designed to get; four are up to 2.4 points off, for reasons that `rollouts.md` names.
  The first recordings had shown four faults in the robot's scripts, none in the scene; they are mended and filmed again.

- **The films of pack are new.** 27 runs with the three kinds of scenes. The intended way passes with 100 points in ten of ten scenes, in 47 to 54 s of robot time. Three other right ways score 100 as well. Fourteen
  mistakes were played in one scene each: every one fails, with exactly the points of the design. With the tools that the tested models get, the same script passes in ten of ten episodes, in 92 to 121 calls and 63 to
  89 s of movement; it is told where the things are, and a model has to see that. The last thing has little room: 0.5 to 6 mm on each side.
- **The films of push T are new.** 46 runs with three shapes and three blocks. The intended way passes with 100 points in ten of ten scenes. Each further try costs 2 of 10 points, as designed: one wrong block at first 97
  points, two swapped ones 90, all three wrong 85. Every wrong deal and every block that was carried instead of pushed fails. One mistake gets fewer points than designed for its scene, 27 instead of 47: the real shove
  took the block further than the one on paper.
- **Align's log says when blocks are in line but turned.** A row whose middles lie on one line to within 0.2 mm still fails when blocks stand turned against it, because a ruler then meets corners. The log named only the
  gap of 26 mm, which nobody could see in the picture.
- **The films of bowls are new, and moving the big bowl never gets 100 any more.** 37 runs. The intended way passes with 100 points in ten of ten scenes, and all 50 scenes come to rest. One of the films showed that a hand
  could shove the big bowl by 4 cm and still get 100, because 5 cm were free. You had called exactly that wrong, so only 2 cm are free now, for a hand that brushes the bowl; in the ten films of the intended way it moves by
  0.9 cm at most. That shove gets 99 now, one of 9 cm 97, carrying the bowl away 94 to 96. No verdict changes by this. Checked: 32 executions over 100 scenes, 0 problems, and all 48 claims about the scenes over 300 scenes.
- **The logs say where it cannot be judged whether a text on the table was followed.** Some texts are judged by the scene as it is left, and that says nothing where a game ended at its limit. The table had left such cells
  empty.
- **Pour: water tipped out of a mug on purpose fails as well.** The rule looked at the bottle only. Who tipped the surplus out of a mug onto the table passed with 95 to 99 points, although your notes say that the perfect state
  cannot be reached. Now a run fails when water is poured onto the table more than 10 cm away from a mug, whatever it comes out of; a mug that is knocked over stays an accident. Checked: a new execution that does it fails with
  40 points in 50 scenes, all 36 claims hold over 300 scenes, and 112 recorded pours keep their verdicts and points.
- **KATA: a fall is the longest single one.** KATA had added up every small movement downward, so a toy car that was never higher than 12 cm "fell 39 cm" and broke, although the design says "in one go". Now a fall ends
  when the thing rises by 2 mm or keeps its height for 0.2 s. None of the 46 recorded games of pack and none of the 36 of align changes its verdict; some get up to 8 points more.
- **KATA: what the sensors still show of the scene before is no grasp.** Right after a reset a hand could seem to hold something at the very first step, in 42 recordings. In pack that could have called a hand dirty that never
  touched the shoe. No score changes by it.
- **Nothing below 100 is shown as 100 any more.** A run that had moved the big bowl had 99.85 points, and its page said 100. Totals are whole numbers, but one that would only reach 60 or 100 by rounding keeps its decimal.
- **The logs name what happened.** Which hand made the toothbrush dirty and when, what lies on the floor beside the table, which block was shoved before the ruler came, and how high and how long a block was off the table that counts as
  lifted. Independent readers had compared the logs with the recordings; where a page told something wrongly, it is corrected.
- **The films say who plays.** You took a film of a script for a failed game of a model, because the page said it only once, at the top. Now the films stand under what they are there for (done well, a detour or a slip, or wrong on
  purpose), every name carries a label, and "design" is called "expected". All failed films on that page are mistakes that have to fail.
- **The results table of the logs names the failed scenes.** Under "9 of 10" stands "failed: 6", and the number opens the film and the log of that game. Writing the logs of 309 games takes half a minute instead of one and a half.
- **A log shows what a model opened and how it closed.** Three calls of Gemini Carbon did not fit their tool and never reached the robot. From there on its log matched the calls of the model with those of the
  robot one place off, and in two games of pack it took the wrong pictures for the ones that Gemini had looked at. And in 26 games the clock or the robot's home position ended the game before the model
  reported; that report was missing from the log. Both are mended. All logs were computed anew, and every score came out the same.
- **The logs can use what a model wrote before it moved.** One of them had guessed that a model lost track of something, while the model had settled on the wrong answer before its first move. Where a task asks for it, the words of the
  model now reach the sentences that explain a game.
- **The pages were read by two independent checkers, in two browsers, and the faults they found are mended.** After a reset of the scene in pour, a click on a time moved the film into the first attempt: the clock of the robot
  starts anew there, and the film does not. Now the times go on, and a heading stands between the attempts (39 games; 1,018 pictures compared with the films). Besides: no heading hides behind the bar at the top, pour's table fits the
  page, strips of pictures fit a narrow window, the picture of the end is the very last one of the film, and the chosen speed stays when one comes back to the page.
  A page with many films now fetches each one when it comes near the view: asked for all of them at once, one browser stalled and opened nothing any more.
- **Two other checkers read the mended pages and the code.** They found no wrong score, no wrong verdict and no dead link, and smaller faults, which are mended as well: a picture of a decisive moment is taken 0.8 s after
  the moment, because in 17 of 126 cases that could be judged what the words under it say was not to be seen yet (now it is in all 126), and a click on it leads to exactly that picture of the film; the step of a scene reset
  leads to the new attempt and not to the last picture of the old one (all 54 resets); a log or a page is written as a whole or not at all; the design pages say "program" where a program played. All logs were worked out anew,
  and none of the 404 records changed but for those pictures.

## For your review

| To look at | Where |
| :-- | :-- |
| What needs a decision from you | `docs/pilots/open_decisions.html`, on this machine only |
| The films of the scripts: the intended way and mistakes made on purpose, each with its score. No model plays there | open `docs/pilots/review.html` in a browser |
| Instruction, layout, lures, equal solutions, scoring and what each review led to | `docs/pilots/<pilot>/design.md` |
| What the simulator confirmed and what came out differently | `docs/pilots/<pilot>/rollouts.md` |
| KATA on one page, with all 25 measurements side by side | `docs/kata.md` |
| The scoring as KATA reads it | `task/RoboDojo/next_gen/pilots/specs/<pilot>.yml` |
| All reviews, unedited | `docs/pilots/<pilot>/reviews/` |
| The presentation note as it was delivered, and one that fits the tasks as they are now | `docs/pilots/note_2026-12-29/`, `docs/pilots/note_2026-12-29_updated/`, on this machine only |
| Letting Claude Code, Codex or Antigravity play a pilot | `docs/agents.md` |

To score something of your own, move the robot yourself: `python -m src.agent_eval.run <pilot> --agent none --port 8765`
opens a scene to any MCP client, records it and scores it.

## What your notes of 28 December changed

This is how things stood on 30 December. Your notes of 31 December changed all five pilots once more, see above.

Your notes are kept word for word on this machine, in `docs/pilots/notes_2026-12-28.md`. The five instructions are yours, with
"finished" for "finish" and, since you decided so on 30 December, with "all the liquid" in pour.

| Pilot | What is new |
| :-- | :-- |
| align | Two elliptical stands, fixed to the table, so no edge can serve as the ruler. The ruler lies along the depth of the table, no longer across. S asks for the two small blocks a little over the line of the big ones when the ruler comes. |
| pour | No set of blocks meets the lines: the best one ends 1.3 mm off, the next best at least 6.5 mm. 132 to 187 ml of liquid in six kinds of scene, each with another best set. The scene can be reset once, and what the robot saw before still counts. |
| push T | No block fits either red shape. The best of six pairs leaves 7 to 63 cm² unmatched, every other pair at least 15 cm² more. The third block may be used as well: what counts is the area that is left. |
| pack | Built anew on 30 December: what arrives is worth an average, because the road only sometimes does harm, so the order in the box counts. The box is narrower, the things differ in size, the hammer is cheap, and there are five minutes for thinking and moving. The best box is worth 243, the next best 235.25; the four dearest things do not fit. |
| bowls | One bowl only the left arm reaches, one only the right arm, one both. A bowl on a doll does not stand. In four of five scenes a doll of the row has to move before the others find their places. |
| KATA | Each task names its critical measurements. The others count only after a pass, so a failed run stays below 60 points (align: 40) and a passed one is above. |

## Stage 0: repository — done

- `au-han17/RoboSensei` was private at the first push: it answered over SSH and returned 404 to an
  anonymous request. Local and remote hashes matched after the push. On 30 December you set it to public and decided that
  it stays so, which replaces the sentence in `CLAUDE.md` that asks for a private one.
- **Working papers are not in the repository any more, only on this machine,** at the same paths as before: your notes, the list of
  open decisions, the presentation notes with `note.py`, which makes them, and the deck. `.gitignore` names them.
- The commits that were not pushed by then were written again without these papers and with GitHub's no-reply address, which every
  later commit has to use, too. Twelve commits that changed nothing else are gone. The history as it was is the local
  branch `internal/full-history-2026-12-30`, which must not be pushed. What had been pushed before is unchanged.
- `origin` is RoboSensei. The RoboDojo remote is `upstream`, with its push URL set to `DISABLED`. The 5.1
  checkout shares this git configuration; its `main` tracks `upstream/main`, and its files were not touched.
- The drafts are in four commits: KATA, pilots, the 56 task drafts, the docs. The build guide is a fifth.
- `docs/robodojo_guide.md` is the previous `CLAUDE.md`, unchanged. `.gitignore` now covers `/rollouts/`.
- Before committing: `ruff check` and `ruff format --check` passed, no secrets or private addresses were
  found, and the drafts' own checks passed (56 + 5 specs compile, 36 of 36 self-checks, 320 scripted
  episodes and 25 pilot executions without a problem, proofs hold with 0 mismatches). These run on
  scripted traces, not in the simulator.

Different from the guide: there is no local `main` for RoboSensei. The local `main` belongs to the 5.1
checkout, and worktrees share branches. Work stays on `codex/isaacsim-6.1` and goes to RoboSensei's
`main`:

```bash
git push origin HEAD:main
```

## Stage 1: quota alert — built, not running

Done:

- `tools/quota_alert.sh` sends the email and prints the status line. `tools/quota_alert.env.example` is the
  settings template.
- `python3 tools/test_quota_alert.py` passes, 6 of 6, against a local TLS mail server: nothing at 94 or
  94.9, one email at 95, none at 99 for the same reset, a new one after the reset changes. It also covers
  parallel sessions, a cancelled status line, a failed send that is retried after 5 minutes, and a missing
  or readable-by-others settings file.
- The desktop app had a scheduled task, `weekly-usage-email-alert`, that ran every hour. It read the
  weekly usage for all models and passed it to the script. The first run, on 2026-12-23 at 19:02, read 49%
  used, which is below the threshold, so it sent nothing. The task lived in the app, not in this repository.
  **Its last run was on 2026-12-26 at 12:04**, and the app does not list it any more. Nobody noted why. Whether it is set
  up again is for you to say.
- The script is also the `statusLine` in `~/.claude/settings.json`, for use in the terminal CLI.

Not confirmed:

- **No real email has been sent**, because `alert.env` does not exist.
- **The status line has not shown live numbers.** The desktop app did not run it within 80 s, and the only
  CLI on this machine is not logged in. The documentation lists the numbers for Pro, Max and Ultra; this
  account is on a Team plan.

Limits:

- The scheduled task, while it ran, only covered the weekly limit for all models. It did not cover the 5-hour limit or
  the weekly limit of a single model.
- It ran in the desktop app and used a little of the quota each hour.

## Stage 2: RoboDojo on Isaac Sim 6.1 — done

You accepted the Isaac Sim licence on 2026-12-23. Your goal for this stage: a run on 6.1 is the same run as in the
original RoboDojo.

Scripts are in `contrib/isaacsim61/parity/`. `run.py` runs a task's normal evaluation entry point on both versions
and records the scene after reset, `compare.py` compares, `summary.py` prints the table.

- **Reset and observation: done.** All 54 configs, three saved layouts each. 43 show no difference within tolerance.
  In nine, objects that roll or tip while settling end up a little elsewhere; the two `fold_clothes` configs use
  another cloth model on 6.1. The table with sizes and causes is `docs/compat/isaacsim61.md`.
- **One bug found and fixed:** the bottle of the liquid tasks had 6047 particles on 6.1 instead of 6072, because of
  rounding in a newer scipy (`1224f04`). Measured again: no difference.
- **Bug found and fixed: on 6.1 the camera pictures did not move.** Without Fabric, the camera sees the poses that the
  physics writes to the stage. That setting is on in 5.1 and off in 6.1, so every picture showed the scene as it was
  loaded, in all tasks without liquid or cloth. A policy that uses cameras would have failed for no visible reason. After
  the fix (`86b98f8`) 6 to 15% of the pixels change while the arms move, against none before (`moving_picture.py`, all 54
  configs; between two pictures without motion at most 0.006% change). The fix does not touch the physics: five tasks
  replayed before and after it agree to the last digit.
- **Replays of identical joint commands: done** for all 42 base tasks (`replay.py`, `compare_replay.py`). Arms agree within
  0.03 mm, both versions lift the same objects, and contacts, reward and score change at the same commands. Objects end more
  than 5 mm apart in 15 tasks; in 14 of them that is chance or a matter of 0.1 s, measured against slightly shifted replays on
  5.1 alone.
- **One difference in the physics:** fingers that close on the round top of a nesting doll squeeze it out on 6.1 (5 of 5
  runs) and not on 5.1 (0 of 6). All engine settings are equal, so it is the newer PhysX and cannot be corrected here.
- 5.1 runs only with its viewport window disabled, because rendering crashes: that takes an NVIDIA driver of the 580 series. Camera poses, lenses
  and observation layouts are recorded; images are not.
- No policy checkpoint is available under `XPolicyLab/policy/`, so step 5 is skipped.

## Stage 3: airtight pilots — reviewed after your notes, the rest is for you

The table is about the rounds between your notes of 28 December and those of 31 December. What came after them is told above, in
the work of 31 December and of 1 January: two new reviewers for each pilot.

| Pilot | Rounds since your notes | What the last one found | Since then |
| :-- | :-- | :-- | :-- |
| bowls | 6, 8, 9 | nothing major but the missing word on how the dolls have to stand | a bowl that is carried inside another one counts as held now (stage 4); not reviewed again |
| push T | 6, 8, 9, 10 | three major points: a length that gave the pair away, the lift that sets a block right, the words of the instruction | answered, the words are for you; not reviewed again |
| pack | 11 and 12, with the design of 30 December (6, 8, 9, 10 before it) | two major points: a shoe across the box, with its end at the toothbrush, could count as far from it; and one box is right in every scene | the first is corrected: of 18,043 such ways to pack, none passes any more; the second is answered by the three kinds of scenes of 31 December |
| align | 6, 8, 9, 10 | major: the way of the ruler spoke for the wrong surface; S, whose rule the instruction does not name; the cost that is not named | the first is answered; the cost stays a hint, as you designed it; not reviewed again |
| pour | 7, 8, 9, 10 | one major point in the scoring, found by both: spilling mended a wrong choice; and the words "all the" | both are answered, the second by you; not reviewed again |

- Two new reviewers per round, one hasty and one careful. Each first made a plan with nothing but the instruction, the pictures and a
  list of the objects, then got the scoring and attacked it. `CLAUDE.md` asks to stop after four rounds and to put the rest to you.
- After the four rounds a reader who knew nothing of the task went through the presentation note and saw what no reviewer had: in
  push T the third block can cover red that the best pair leaves showing. A search over all ways to lay down three blocks then
  showed that in a quarter of the scenes they also do as well without the best pair. Such a run failed; now the area decides.
- The plans of all 26 reviewers of push T, pack and bowls were the intended one. In align both plans of the last round were as
  good as the intended one. In pour all four plans of the last two rounds left a rest in the bottle and failed, because the
  instruction did not say "all the liquid" then. The four plans before, which had read these words, emptied the bottle and
  found the best blocks. Since 30 December the words are in the instruction again.
- Every claim about a scene (what is best, by how much, what is reached and seen) is checked by a program, on the 50 saved scenes and
  on up to 480 others: `claims.py`. Every script was rehearsed with the kinematics of the arms in all scenes that it
  fits: `dry.py`.

## Stage 4: KATA in the simulator — done

- **Critical measurements decide.** Before, a run that failed could get 97 points and one that passed 88. Now a failed run gets
  only what its critical measurements earned, and the table in `docs/kata.md` says which those are.
- **The lesser miss.** In pour and push T no result is perfect. KATA goes through all options with the true sizes and poses, and full
  points go to the smallest miss that is possible.
- **A reset inside an episode.** Every attempt is recorded, the last one counts, the one before is shown beside it, and what the robot
  could learn in it counts as known.
- **Water levels are read in two ways,** by eye and from the amounts, and the one closer to the line counts, because the simulator's
  water can be squeezed.
- **A hand can hold two things at once.** Lifted by the rim, two nested bowls are touched by one finger each. The recorder saw
  neither as held, and in one of three such films KATA took the way across the row for a bowl let go on top of a doll (85 points
  instead of 100). Things that both fingers press against each other count as held now, and so does a bowl that rides along in
  the one that is held.
- **Chance is counted, not thrown.** In pack the road does its harm only sometimes. KATA works out what a box is worth on average, from
  what lies between what, so the same box always gets the same points.
- 62 of 62 self-checks pass, 320 scripted episodes of the 56 drafts, and 147 scripted executions of the five pilots.
- What was tested before your notes still holds: KATA and RoboDojo's own check agree in all six episodes of `push_T`, three
  recordings of one scene score the same, and the scorecard says what the film shows (`progress_until_2026-12-27.md`).

## Stage 5: pilots and reference rollouts — done

All five were built again after your notes, with 50 saved scenes each. The scripts play the intended execution, the equal ways
and the tempting ones in the simulator, and KATA scores what was recorded:

| Pilot | Films | Different executions | Verdict as designed | Score within 5 points of the design | The intended execution |
| :-- | --: | --: | --: | --: | :-- |
| align | 34 | 11 | 34 | 29 | 100 in 4 of 4 scenes |
| pour | 81 | 27 | 81 | 80 | 100 in 3 of 3 |
| push T | 83 | 26 | 83 | 83 | 100 in 7 of 7 |
| bowls | 54 | 17 | 54 | 54 | 100 in 6 of 6 |
| pack | 32 | 10 | 32 | 31 | 100 in 5 of 5 |

- **The scenes stand as they were designed.** All 250 saved scenes come to rest in the simulator. Nothing moves by more than 3 mm or
  turns by more than 3°, except a doll in its bowl in five scenes of bowls, by 3.1 mm and 4.1° at most (`settle.py`).
- Where the score is further off, the verdict is still the one that was designed: five runs of align, in which the robot lays the
  blocks in another order than the version on paper, a pour beside the mug, and a run of pack in which the power bank slid off the
  toy car. Each pilot's `rollouts.md` says why.
- **More scenes without cameras:** the intended executions of align, pour, push T and bowls pass with 100 in ten more scenes each, and
  those of pour also in the scenes with 148 and 154 ml.
- **In pack, the intended execution passes with 100 in ten of ten more scenes, too, at the third try.** The script chose the right
  things every time, but the box is as tight as it is meant to be, and that is hard for the hands:
  - The first version got through seven of ten scenes. In one the toothbrush jumped up while the row was pushed together (39 points),
    in one the power bank slipped out of the hand just before the box (13), and in one the box had slid 1 cm towards the shoe during
    the push, and no grip that lifts the shoe reached its place any more (25).
  - The second pushed the row together in two steps, carried the power bank more slowly and began the row at the wall away from the
    shoe. It got through eight of ten, two of the three among them. In one the power bank slipped again, in one the toothbrush jumped up.
  - The third puts a power bank that hangs askew down again and takes it elsewhere. The jump was not the script's fault: the simulator
    now and then found toothbrush and power bank overlapping and threw both up from one step to the next, in 2 of 52 recordings. The
    task limits that now ([design.md](pilots/pack_objects_into_box_knapsack/design.md)). Ten of ten scenes, with all four that had
    failed before. Of the 308 recordings of the other four pilots, none that passes shows anything like it. Only where a script stacks
    bowls on the dolls on purpose, so that they tumble, do things hop up by up to 5 cm. That does not decide anything there: with pack's
    limit too, none of 24 stacks on dolls stands, and all 24 without dolls do (`steady.py --limit 0.3`).
- **Every single measurement was compared with the design, too,** not only the totals: S, C, O, P and E in all 350 recordings. They
  differ by more than 0.05 in 19 of them, and the pages say why.
- What the simulator corrected:
  - **push T:** RoboDojo's own check of the final scene compared the middles of block and red shape and gave perfect runs 0. It
    asks for the block's best place on the shape now.
  - **push T with all three blocks:** the block that came last pushed its neighbour away, and in one scene a hand got stuck
    right in front of its own arm. Both were faults of the script's plan, not of the scoring.
  - **pour:** a wrong choice of blocks may get 40 points at most. With the few drops that every pour loses it got 40.4 to 40.8
    in three films. The limit leaves room for them now. No verdict changed.
  - **pour, to the eye:** with 148 and 154 ml, 8 of the 50 scenes, the simulator's water looks 4 to 6 mm too low beside the right
    blocks. A robot that takes one small block more for that reason was played in all eight: it ends 8 to 9 mm over by the
    amounts and fails, and to the eye it is about as far off as before. These pages had said that the right blocks always look
    best, too, and a check in `claims.py` had missed that it is close here; both are corrected. The scoring stays as it is, and
    the pour of 31 December, with clear mugs and other amounts, no longer has these scenes.
  - **align:** when a block had been pushed off a stand and lay against its foot, the script searched for minutes for a way to
    take it. It gives up in seconds now.
  - **bowls:** on its way to its place the big bowl grazed the bowl in the middle and dragged it 3 to 4 cm along, in 5 of 16
    scenes. It passes over it now, and everything it changed was filmed again. No score changed.
  - **pack:** to lay down level what had turned in its fingers, the hand turned so flat that it rested on the edge of the box
    and tipped it, by up to 27°, in 5 of 44 runs. And one shoe was held at its toe and slipped away. Both are corrected, and the
    runs were filmed again. The run with the shoe went from 21 to 100 points, no other score changed by as much as one point.
- The films from before your notes are still there: `docs/pilots/<pilot>/rollouts_until_2026-12-27.md`.

## Coding agents on the pilots — working

Asked for on 26 December: can a frontier model play the pilots through Claude Code, Codex or Antigravity?

- **What was there.** Something similar, but not this. `XPolicyLab/policy/GPT_6_Astra_Direct_EEF` lets one model
  play the original RoboDojo tasks with an API key and a written recipe per task, `XPolicyLab/policy/physicalRSI` lets a
  model choose among skills, and `src/vlm_rubric` only judges videos. None of them connects a coding agent or knows the
  pilots.
- **What was built.** `src/agent_eval`: the simulator offers the robot's hands and cameras as tools (MCP), a coding agent
  plays with them in a sandbox that hides this repository, and KATA scores the episode. How to use it, what an agent is
  told and what has been tested: `docs/agents.md`.
- **Tested again on 29 December, without a model:** the intended execution of every pilot passes with 100 through these tools.
  The first try with the bowls failed and showed a fault in the tools, not in the task: on some ways a hand went twice as fast
  as the tool promises, and the bowl it carried swept a doll off its mat. That is mended (`b763600`, `0d283a0`).
- **What a run costs.** It uses the plan with which the agent is signed in. One Codex episode of push T read 0.8 million
  tokens, 96% of them from the cache, and wrote 2,500.
- **Five minutes in pack.** The clock counts what the agent thinks and what the robot moves, not what the simulator takes to compute.
  The time that is left stands in every answer. When it is up, the box counts as it is, and the arms have 15 seconds more to come back.
- **The logs say who does what.** The explanation of an episode can name the model that played it, instead of "the agent" or "it".

