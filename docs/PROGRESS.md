# RoboSensei progress

One section per stage of `CLAUDE.md`. Last updated 2026-12-26.

## Where things stand

| Stage | State |
| :-- | :-- |
| 0 Repository | done |
| 1 Quota alert | running, but it cannot send mail until you fill in your mail settings (question 1) |
| 2 RoboDojo on 6.1 | done, except for camera images against 5.1 (question 2) and a policy, of which no checkpoint is here |
| 3 Airtight pilots | the fifth round, for align, pack, push T and pour, found no blocker and eight major points; seven are answered, one is yours (question 4). No reviewer has seen the answers (question 5) |
| 4 KATA in the simulator | done |
| 5 Pilots and rollouts | being repeated: the 201 films of 25 December show the scenes before the fifth round, which only align still has |
| Coding agents on the pilots | asked for on 26 December; built in `src/agent_eval` and working: Codex has passed a pilot in the simulator. Claude Code needs you to sign in once (question 7) |

Before the fifth round the best plan of every pilot passed on every scene that was tried: push T on 14, the others on 20
each. The new scenes of pack, pour, push T and bowls are being played in the simulator now. Some executions exist on paper only, all listed on the pages `docs/pilots/<pilot>/rollouts.md`.

Next step: finish the replays and films of the new scenes, and film align again, whose stands have grey tops now. Once you have answered, a sixth round of reviews if you want one,
and after that the numbers in the deck, which are out of date since the pilots changed.

## For your review

| To look at | Where |
| :-- | :-- |
| Every execution as a video, with its score and its design | open `docs/pilots/review.html` in a browser |
| Instruction, layout, lures, equal solutions, scoring and what each review led to | `docs/pilots/<pilot>/design.md` |
| What the simulator confirmed, what came out differently, what exists on paper only | `docs/pilots/<pilot>/rollouts.md` |
| KATA on one page, with all 25 measurements side by side | `docs/kata.md` |
| The scoring as KATA reads it | `task/RoboDojo/next_gen/pilots/specs/<pilot>.yml` |
| All reviews, unedited | `docs/pilots/<pilot>/reviews/` |
| Letting Claude Code, Codex or Antigravity play a pilot | `docs/agents.md` |

To score something of your own, move the robot yourself: `python -m src.agent_eval.run <pilot> --agent none --port 8765`
opens a scene to any MCP client, records it and scores it.

## Open questions for the user

1. **Mail settings for the quota alert.** No email can be sent until this file exists. Copy the example,
   then fill it in: `install -D -m 600 tools/quota_alert.env.example ~/.config/robosensei/alert.env`
2. **Camera images on 5.1.** Isaac Sim 5.1 crashes as soon as it renders on this machine (driver 595.112.07). You asked
   whether Docker helps: tried on 26 December with NVIDIA's own image, and it crashes at the same place, because a
   container uses the driver of the machine (`docs/compat/isaacsim61.md`). It takes a machine with driver 580. Changing
   the driver here may break 6.1. Do you have a second machine, or shall the pictures of 5.1 stay uncompared? Everything
   else is compared without them.
3. **Changes that go beyond what you described for the pilots**, made because both reviewers found the choice
   solved at a glance. Work goes on with them; say if you want any of them back.
   - *Align:* which blocks start on which surface varies, so does the length of the small raised surface, and a big block
     weighs 1.5, 2 or 3 times as much as a small one, which the instruction says. The small surface is best in 20% of the
     scenes, the large one in 41%, the table in 39%. With one fixed arrangement, as you described it, "always the large
     surface" is right without any reasoning.
   - *Bowls:* the dolls differ by 12% instead of up to 44% in height, and in four of five scenes a doll of the row
     has to move by one mat before the dolls from the bowls find their places.
   - *Pack:* every scene has its own values, so the best load differs between five kinds of scene: toothbrush, hammer and
     power bank; toothbrush, car and power bank (a quarter each); shoe with power bank, hammer or car (a sixth each).
   - *Pour:* the amount of water and the height of the line vary. In a quarter of the scenes the water suffices, in 40% the
     smallest of three stone cubes makes up for what is missing, in 35% the middle one does. The largest does not go into a
     mug. The instruction asks for the smallest object that does it.
   - *Push T:* whether the small or the medium block fits, and whether it is the near or the far one, varies.
4. **A failed run can score higher than a passed one**, in `align_blocks_tri_plane` for example: a run that moves one
   block more than necessary fails and still gets 97. Reviewers brought it up in every round, in the fifth as a major
   finding for push T: a run that shoves a block aside fails with 90, and a clean but inexact one passes with 91. Capping
   the score of failed runs, say at 60, would settle it, but that changes the framework, so nothing was done. Until you
   decide, read the verdict first and the score second.
5. **Should a sixth round of reviews look at the answers to the fifth?** You asked for the fifth on 26 December: two new
   reviewers for each of align, pack, push T and pour, who first planned blind and then attacked the scoring. All eight
   blind plans are the reference plan and score 100. No blocker. The major points and the answers:
   - *Align:* "the least weight" did not say whether the ruler counts. It says "block weight" now.
   - *Pack:* an item that leaned and was then pressed flat lost points; it does not any more. Nobody could know that the case
     of the power bank is plastic; the instruction says it.
   - *Push T:* the episode could end while the hand was about to correct a block. It ends now once both hands have rested for
     three seconds. The other point is question 4.
   - *Pour:* the instruction did not say that going to the other mug starts a new pour. And the largest stone that goes in was
     always good enough; now the smallest one that does it is asked for, and that habit passes 35% of the scenes instead of
     67%.

   Three reviewers also saw what four rounds and my own check had missed: hands at rest hid objects of which 70% was claimed
   to be visible. The outline of the arms that the check used lacked the open fingers. In 121 of 250 scenes something was
   hidden too much. All scenes of pack, pour, push T and bowls were drawn again with a correct outline.
6. **Pack: the muddy shoe does not look muddy.** The instruction says it, the picture does not show it. A muddy texture
   would be a new asset. Do you want one?
7. **Claude Code has to be signed in once** before a Claude model can play a pilot. The program that came with the desktop
   app is not signed in for use in a terminal. Run the runner with `--agent claude`; it prints the command to sign in with.

## Stage 0: repository — done

- `au-han17/RoboSensei` is private: before the first push it answered over SSH and returned 404 to an
  anonymous request. Local and remote hashes matched after the push.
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

## Stage 1: quota alert — running, but it cannot send mail yet

Done:

- `tools/quota_alert.sh` sends the email and prints the status line. `tools/quota_alert.env.example` is the
  settings template.
- `python3 tools/test_quota_alert.py` passes, 6 of 6, against a local TLS mail server: nothing at 94 or
  94.9, one email at 95, none at 99 for the same reset, a new one after the reset changes. It also covers
  parallel sessions, a cancelled status line, a failed send that is retried after 5 minutes, and a missing
  or readable-by-others settings file.
- The desktop app has a scheduled task, `weekly-usage-email-alert`, that runs every hour. It reads the
  weekly usage for all models and passes it to the script. The first run, on 2026-12-23 at 19:02, read 49%
  used, which is below the threshold, so it sent nothing. The task lives in the app, not in this repository.
- The script is also the `statusLine` in `~/.claude/settings.json`, for use in the terminal CLI.

Not confirmed:

- **No real email has been sent**, because `alert.env` does not exist (question 1).
- **The status line has not shown live numbers.** The desktop app did not run it within 80 s, and the only
  CLI on this machine is not logged in. The documentation lists the numbers for Pro, Max and Ultra; this
  account is on a Team plan.

Limits:

- The scheduled task only covers the weekly limit for all models. It does not cover the 5-hour limit or
  the weekly limit of a single model.
- It runs in the desktop app and uses a little of the quota each hour.

## Stage 2: RoboDojo on Isaac Sim 6.1 — done

The user accepted the Isaac Sim licence on 2026-12-23. The user's goal for this stage: a run on 6.1 is the same
run as in the original RoboDojo.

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
- 5.1 runs only with its viewport window disabled, because rendering crashes (question 2). Camera poses, lenses
  and observation layouts are recorded; images are not.
- No policy checkpoint is available under `XPolicyLab/policy/`, so step 5 is skipped.

## Stage 3: airtight pilots — five rounds done, waiting for your decision

| Pilot | Scene and claims | Scoring on scripted traces | Last round of reviews (blocker / major) |
| :-- | :-- | :-- | :-- |
| bowls | candidate 4, new scenes, hold on 200 seeds | as designed on 50 seeds | round 4: 0/0 and 0/0, **clean**; one rule stricter and all scenes drawn again since |
| align | candidate 6, hold on 200 seeds | as designed on 50 seeds | round 5: 0/1 and 0/0, answered, not reviewed again |
| pack | candidate 6, hold on 200 seeds | as designed on 50 seeds | round 5: 0/1 and 0/1, answered, not reviewed again |
| push T | candidate 6, hold on 200 seeds | as designed on 50 seeds | round 5: 0/1 and 0/1, one answered, the other is question 4 |
| pour | candidate 7, hold on 200 seeds | as designed on 40 seeds | round 5: 0/2 and 0/2, answered, not reviewed again |

- All ten reviewers of the fourth round and all eight of the fifth, working blind, chose the reference plan, and all these
  plans score 100.
- The guide asks to stop after four rounds and put the rest to you. You asked for the fifth.
- Every pilot has 50 saved scenes, about as many as an original task.
- No review found a blocker. The major findings and what was done about each are in the table at the end of each
  `design.md`; the reviews are saved unedited next to it.
- Each pilot is described in `docs/pilots/<pilot>/design.md`.
- One finding of round 3 showed a real hole in a proof: in pack, shoe, hammer and power bank did fit into the box when
  they were turned by 6 degrees. Two items are longer now, and the proof turns every item.
- Every object is at least 70% visible at the start. This is checked per seed against the outline of the arms in the
  rendered images (`sight.py`). Until 26 December that outline lacked the open fingers, see question 5.
- The simulated water rises 6.9 mm per 1000 particles in a mug and none is lost, so levels can be computed like those of
  water.

## Stage 4: KATA in the simulator — done

- **Fixed on 23 December:** recorded headings of scaled static shapes were wrong, by up to 32 degrees for the small
  stand of the align pilot and 24 for the outlines of the push T pilot. RoboDojo reads the rotation off a matrix that
  still holds the scale. No original task scales such a shape (checked on 2690 saved layouts), so RoboDojo's reader was
  left as it is and the recorder reads these rotations itself. Align and push T scores from the simulator before this
  fix do not count.

- The evaluator is the top-level package `kata` and imports without Isaac Sim. `env.process_eval` remains as an
  alias for the draft tasks. 42 of 42 self-checks pass, and 320 scripted episodes of the 56 drafts.
- `env/environment/process_task.py` lets KATA score a running episode.
- **Test on an existing task, passed.** `push_T` was recorded with a script that solves it, one that stops short and
  one that lifts the block (`recorder_test.py`, spec in `specs_base/`). KATA and RoboDojo's own check gave the same
  verdict in all 6 episodes; three recordings of one seed scored 100 with a spread of 0.000; recorded poses lie within
  0.005 mm of the simulator's.
- **Fixed: recording changed RoboDojo's own score.** To see what a hand holds, the recorder switches on RoboDojo's
  placement monitor, which overwrites the poses that checks such as "was moved" compare with. The original check of
  align therefore said no to every good run. The monitor no longer does that for a recorder.
- **Compared with the video, agrees.** `film.py` draws every object at its recorded pose over the frames of the head
  camera at which a hand grasped or let go or KATA counted a step as done. For `push_T_two_targets` (`right_blocks`,
  seed 1) the outlines lie on the blocks in every frame, and what the captions say is what the picture shows.
- Which fingertips touch an object is recorded too, from the same contacts RoboDojo uses to see a grasp. Push T needs it
  to tell a block that is shoved by another one from a block that a hand moves.

## Stage 5: pilots and reference rollouts — being repeated for the scenes of the fifth round

Everything below this line up to the end was recorded up to 25 December, on the scenes before the fifth round.

Tasks, configs, saved layouts and robot scripts of all five pilots are in place. Episodes on 6.1, without cameras:

| Pilot | Reference in the simulator |
| :-- | :-- |
| push T | passes with 100 on 14 of 14 seeds (0 to 3, and 10 to 19 added on 24 December), and so do its equals: big T aside first, on 4 of 4, and pushing with a hand that leans by 25 degrees, on 4 of 4 |
| bowls | passes with 100 on 20 of 20 seeds, after dolls that tipped over by themselves (seed 14) and a wrist that turned full circle (seed 18) had been corrected |
| align | passes with 100 on 10 of 10 seeds. Seed 4 had failed twice, because the ruler was lifted before the fingers had closed; the hands now wait for their fingers. Repeated on 24 December after the stands were made level: 10 of 10 again, and 10 of 10 on seeds 10 to 19, one of them only after a rule of the scoring was corrected: a push counts if the ruler is lower than 28 mm on a block, not 20 |
| pack | passes with 100 on 20 of 20 seeds (10 to 19 added on 24 December). Before two corrections in the script it was 2 of 5: the hammer had dragged the box along, or the shoe had slid out of a fast hand. Its first film failed all the same, on seed 0: wherever three items go in, a finger pressed up to 1.4 mm into the wall of the box, which the rehearsal let pass, and the box tipped. The fingers keep 2 mm off it now. Repeated on 24 December: 10 of 10, and the box moves by 1 mm at most |
| pour | passes with 99 to 100 on 20 of 20 seeds. On seeds 0 to 9 the water ended at most 2.1 mm from the line where 3.3 are allowed. Seeds 10 to 19 were added on 24 December, and seed 10 failed at first: the arm could not tip the bottle past a band of a few degrees, and after that was solved the other hand knocked the standing bottle over. The script now checks its reach for every degree and has ways round and above the bottle. Before that, two faults of the scene had to go: the cube that is too wide for a mug was not, and up to 10% of the water started outside the bottle, so that it held up to 6 mm less than designed (candidate 6) |

Up to three rollouts of every robot script were filmed on 24 and 25 December, fewer where a script fits fewer scenes. For
most lures it was the first time in the simulator, and the films and the runs without cameras showed faults of the
pilots, not of the lures:

- **The stands of align were uneven.** They look flat, but their collision shape lay up to 2 mm off the visible top, and a
  block that caught on it was tipped off. Both have a level top now (align `design.md`).
- **Episodes ended too early.** RoboDojo stops as soon as its own final-state check passes, which in the pilots is weaker
  on purpose. A robot that had pushed the wrong T onto the pad could not correct that. The pilots go on until KATA passes
  the episode, too, or until the step limit. RoboDojo's verdict is still taken as before.

| Pilot | Filmed | Result |
| :-- | :-- | :-- |
| push T | 34 rollouts, 24 December | 32 as on paper. Two of the paper versions had to be corrected first; `shoves_the_big_one` costs more than designed on two of four seeds (`docs/pilots/push_T_two_targets/rollouts.md`) |
| bowls | 30 rollouts, 25 December | all as on paper. Filmed again after the dolls had been set right; before that, two corrections: the hand let go of a nested bowl too widely, and the scoring took a doll lying across its mat for a standing one (`docs/pilots/stack_bowls_with_blockers/rollouts.md`) |
| pour | 63 rollouts, 24 December | 59 as on paper. The jet and splashes had been taken for standing water, which is corrected. Water splashes off the post, so with it the stone is safer in last (`docs/pilots/pour_liquid_into_cup_to_level/rollouts.md`) |
| pack | 42 rollouts, 24 December | 40 as on paper, two failures differ in their points. "Flat" had to be stricter, and the paper versions now pack in the robot's order (`docs/pilots/pack_objects_into_box_knapsack/rollouts.md`) |
| align | 32 rollouts, 24 December | 29 as on paper. A block fell off a stand that is too short, and twice the script could not go on after the blocks had been pushed off (`docs/pilots/align_blocks_tri_plane/rollouts.md`) |

- **A falling jet read as a full mug.** The level is read from the highest particles, and for one or two steps after the
  jet reached a dry mug these were the jet's. A run that never got near the line in the second mug was once credited with
  having reached both lines (63 instead of 54, still a failure). Water counts as a surface now once it covers half of the
  free floor. The splash of a stone did the same, so a mug has reached the line only after half a second there. Six of
  63 films scored about 8 points less with this rule, now within 5 points of their design; no verdict changed.

- **A leaning item counted as lying flat.** In pack, "flat" allowed 2 cm, and a car that leaned on the tape passed as flat.
  It is 5 mm now; items that are packed properly end at most 2 mm up, leaning ones 11 mm or more. Two of 50 runs lose 5 and
  15 points, both failures before and after.

- **A cube on another side failed a perfect row.** In align, KATA read place and heading in the frame of the block, whose
  origin is the middle of one side. A block set down on another side, which the instruction does not forbid, turned 100
  points into 54 or 85 and a failure. KATA reads a cube now as standing on whichever side is down (`cube` in the assets
  of a spec). None of the 45 recorded runs changes, no paper score does, and pour was never affected. RoboDojo's own check
  takes any side for the heading, but the place from the origin of the block, up to 2 cm off its middle; left as it is.

- **A push high on a block did not count.** In align, the ruler had to be lower than 20 mm on a block. On seed 19 it was at
  20.9 mm, moved all four and left a perfect row: 57.5 points and a failure. The limit is 28 mm now, just below the top of
  the small blocks. Of 58 recorded runs only this one changes, to 100.
- **Dolls started inside the wall of their bowl.** In bowls, the three tallest dolls do not fit onto the flat floor, but
  they started at its height, up to 1.3 mm inside the wall. The simulator threw them out, and on three of 50 seeds the
  tallest one tipped by 27 to 31 degrees before the robot had moved; RoboDojo rejected one of these scenes. All 50 have
  been written again with the dolls at the height at which they rest. A new check, `settle.py`, resets the saved scenes
  of the pilots. After the scenes were drawn again on 26 December it rejected one of 200 (align is as before): seed 28 of
  bowls, where the tallest doll falls at one heading, 2 degrees wide. That heading is not drawn any more, and the four scenes
  that this changed come to rest.

What the simulator taught about the scripts: a bottle has to be held round its body, not at the neck; the forearm sweeps
the table too, so rehearsals check it; a path that only grazes a mug knocks it over, so rehearsals leave 8 to 10 mm. A hammer has to
be rehearsed in its real shape: as one box as wide as its head, every grasp looked like a collision and the real one went
unnoticed. A shoe slides out of a hand that swings at 0.8 m/s. A hand turned the other way round closes more slowly, so
it has to look whether its fingers stand still before it lifts. What is let go falls the last millimetres: in rehearsal it
had stayed hanging, so a finger seemed to pass over the wall of the box that it came down on, and points on the surface of
a finger missed a wall 3 mm thick. Both are corrected, and every script of the five pilots was rehearsed again.

## Coding agents on the pilots — working, Claude Code not signed in

Asked for on 26 December: can a frontier model play the pilots through Claude Code, Codex or Antigravity?

- **What was there.** Something similar, but not this. `XPolicyLab/policy/GPT_6_Astra_Direct_EEF` lets one model
  play the original RoboDojo tasks with an API key and a written recipe per task, `XPolicyLab/policy/physicalRSI` lets a
  model choose among skills, and `src/vlm_rubric` only judges videos. None of them connects a coding agent or knows the
  pilots.
- **What was built.** `src/agent_eval`: the simulator offers the robot's hands and cameras as tools (MCP), a coding agent
  plays with them in a sandbox that hides this repository, and KATA scores the episode. How to use it, what an agent is
  told and what has been tested: `docs/agents.md`.
- **What a run costs.** It uses the plan with which the agent is signed in. One Codex episode of push T read 0.8 million
  tokens, 96% of them from the cache, and wrote 2,500.
