# RoboSensei progress

One section per stage of `CLAUDE.md`. Last updated 2026-12-24.

The user is away from 2026-12-23 and said to go ahead without asking, so open questions are recorded here and
work continues around them.

## Open questions for the user

1. **Mail settings for the quota alert.** No email can be sent until this file exists. Copy the example,
   then fill it in: `install -D -m 600 tools/quota_alert.env.example ~/.config/robosensei/alert.env`
2. **Camera images on 5.1.** Isaac Sim 5.1 crashes as soon as it renders on this machine (driver
   595.112.07). Comparing images needs another driver, for example 580, which NVIDIA tested 5.1 with.
   Whether to change the driver is the user's decision. Everything else is compared without it.
3. **Three changes that go beyond what you described for the pilots**, made because both reviewers found the choice
   solved at a glance. Work goes on with them; say if you want any of them back.
   - *Align:* which blocks start on which surface varies, and so does the length of the small raised surface. The small
     one is best in 30% of the scenes, the large one in 45%, the table in 25%. With one fixed arrangement, as you
     described it, "always the large surface" is right without any reasoning.
   - *Bowls:* the dolls differ by 12% instead of up to 44% in height, and in four of five scenes a doll of the row
     has to move by one mat before the dolls from the bowls find their places.
   - *Pack:* every scene has its own values, so the best load differs: toothbrush, hammer and power bank in half of
     the scenes, the shoe with the hammer or the power bank in the others. The tape is worth nothing.
   - *Pour:* the amount of water and the height of the line vary. In a third of the scenes the water suffices, in a third
     a small block makes up for what is missing, in a third only one of the larger ones does. Three of four blocks are on
     the table; one of the four is too wide for the mugs.
   - *Push T:* whether the small or the medium block fits, and whether it is the near or the far one, varies.
4. **A failed run can score higher than a passed one**, in `align_blocks_tri_plane` for example: a run that moves one
   block more than necessary fails and still gets 97. In bowls and pack every failure is below every pass since
   candidate 4. Reviewers brought it up in every round. Capping the score of failed runs
   would settle it, but that changes the framework, so nothing was done. Until you decide, read the verdict first and
   the score second.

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

## Stage 2: RoboDojo on Isaac Sim 6.1 — in progress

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
  the fix (`86b98f8`) 9% of the pixels change while the arms move, against none before (`moving_picture.py`, three tasks so
  far; all others follow).
- **Replays of identical joint commands: running** for all base tasks (`replay.py`, `compare_replay.py`). The first two
  agree: `stack_blocks` exactly, `imitate_sorting_sequence` with the same outcome and objects within 22 mm on the way.
- 5.1 runs only with its viewport window disabled, because rendering crashes (question 2). Camera poses, lenses
  and observation layouts are recorded; images are not.
- No policy checkpoint is available under `XPolicyLab/policy/`, so step 5 is skipped.

## Stage 3: airtight pilots — in progress

| Pilot | Scene and claims | Scoring on scripted traces | Reviews |
| :-- | :-- | :-- | :-- |
| align | candidate 4, hold on 200 seeds | as designed on 40 seeds | round 3 done, findings answered; round 4 to come |
| push T | candidate 4, hold on 200 seeds | as designed on 40 seeds | round 3 done, findings answered; round 4 to come |
| pack | candidate 4, hold on 200 seeds | as designed on 40 seeds | round 3 done, findings answered; round 4 to come |
| bowls | candidate 4, hold on 200 seeds | as designed on 40 seeds | round 3 done, findings answered; round 4 to come |
| pour | candidate 3, hold on 200 seeds | as designed on 40 seeds | round 2 done, findings answered; round 3 to come |

- No review found a blocker so far. The major findings and what was done about each are in the table at the end of each
  `design.md`; the reviews are saved unedited next to it.
- Each pilot is described in `docs/pilots/<pilot>/design.md`.
- One finding of round 3 showed a real hole in a proof: in pack, shoe, hammer and power bank did fit into the box when
  they were turned by 6 degrees. Two items are longer now, and the proof turns every item.
- Every object is at least 70% visible at the start. This is checked per seed against the outline of the arms in the
  rendered images (`sight.py`), and was looked at in the images of three seeds per pilot (`look.py`).
- The simulated water rises 6.9 mm per 1000 particles in a mug and none is lost, so levels can be computed like those of
  water.

## Stage 4: KATA in the simulator — started

- **Fixed on 23 December:** recorded headings of scaled static shapes were wrong, by up to 32 degrees for the small
  stand of the align pilot and 24 for the outlines of the push T pilot. RoboDojo reads the rotation off a matrix that
  still holds the scale. No original task scales such a shape (checked on 2690 saved layouts), so RoboDojo's reader was
  left as it is and the recorder reads these rotations itself. Align and push T scores from the simulator before this
  fix do not count.

- The evaluator is the top-level package `kata` and imports without Isaac Sim. `env.process_eval` remains as an
  alias for the draft tasks. 40 of 40 self-checks pass, and 320 scripted episodes of the 56 drafts.
- `env/environment/process_task.py` lets KATA score a running episode.
- **Test on an existing task, passed.** `push_T` was recorded with a script that solves it, one that stops short and
  one that lifts the block (`recorder_test.py`, spec in `specs_base/`). KATA and RoboDojo's own check gave the same
  verdict in all 6 episodes; three recordings of one seed scored 100 with a spread of 0.000; recorded poses lie within
  0.005 mm of the simulator's.
- **Fixed: recording changed RoboDojo's own score.** To see what a hand holds, the recorder switches on RoboDojo's
  placement monitor, which overwrites the poses that checks such as "was moved" compare with. The original check of
  align therefore said no to every good run. The monitor no longer does that for a recorder.
- Not done: a comparison of a recorded episode with its video.

## Stage 5: pilots and reference rollouts — in progress

Tasks, configs, saved layouts and robot scripts of all five pilots are in place. Episodes on 6.1, without cameras:

| Pilot | Reference in the simulator, current candidate | Before |
| :-- | :-- | :-- |
| pour | passes with 100 on all of seeds 0 to 5, and with RoboDojo's own check (1408 to 1592 commands) | the previous script failed on seed 0 (the arm knocked a mug over) and seed 1 (the bottle was let go too high and fell) |
| push T | not run yet | candidate 3 passed with 100 on seeds 1 and 3 |
| align | not run yet | candidate 2: 4 of 7 seeds passed with 100 |
| pack | not run yet | candidate 1 passed with 100 on seeds 0 and 1 |
| bowls | not run yet | candidate 1 passed with 100 on seed 0; on seed 1 the small bowl was released 3 cm off |

What the simulator taught about the scripts: a bottle has to be held round its body, not at the neck; the forearm sweeps
the table too, so rehearsals check it; a path that only grazes a mug knocks it over, so rehearsals leave 8 to 10 mm.
