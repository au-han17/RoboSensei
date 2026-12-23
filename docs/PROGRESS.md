# RoboSensei progress

One section per stage of `CLAUDE.md`. Last updated 2026-12-23.

The user is away from 2026-12-23 and said to go ahead without asking, so open questions are recorded here and
work continues around them.

## Open questions for the user

1. **Mail settings for the quota alert.** No email can be sent until this file exists. Copy the example,
   then fill it in: `install -D -m 600 tools/quota_alert.env.example ~/.config/robosensei/alert.env`
2. **Camera images on 5.1.** Isaac Sim 5.1 crashes as soon as it renders on this machine (driver
   595.112.07). Comparing images needs another driver, for example 580, which NVIDIA tested 5.1 with.
   Whether to change the driver is the user's decision. Everything else is compared without it.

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

- **Reset and observation:** all 54 configs were captured on both versions, three or more saved layouts each.
  40 show no difference within tolerance. Repeated runs on one version are identical.
- **What differs** in the others: objects that settle by rolling or tipping (coin, eggs, bread, balls, puppet,
  mallet, pokeball), and the cloth of `fold_clothes`, which uses another model on 6.1. A test on 5.1 alone, with
  every object started 0.1 mm higher, is running, to see whether 5.1 differs from itself as much.
- **One bug found and fixed:** the bottle of the liquid tasks had 6047 particles on 6.1 instead of 6072, because of
  rounding in a newer scipy. The fix is in `fluid.py`; it has not been measured on 6.1 yet.
- 5.1 runs only with its viewport window disabled, because rendering crashes (question 2). Camera poses, lenses
  and observation layouts are recorded; images are not.

Next: replay identical joint commands on both versions (`replay.py`, queued for its first run), look at the 6.1
camera images, write `docs/compat/isaacsim61.md`.

## Stage 3: airtight pilots — in progress

| Pilot | Scene and claims | Scoring on scripted traces | Reviews |
| :-- | :-- | :-- | :-- |
| align | redesigned, hold on 200 seeds | as designed on 20 seeds | none yet |
| pour | draft with the known flaw | draft | none yet |
| push T | redesigned, hold on 200 seeds | as designed on 20 seeds | none yet |
| pack | redesigned, hold on 200 seeds | as designed on 20 seeds | none yet |
| bowls | redesigned, hold on 200 seeds | as designed on 20 seeds | none yet |

- Redesigned pilots are described in `docs/pilots/<pilot>/design.md`. Before today's last changes the claims were
  checked on 1000 seeds and the scores on 50 or 100; the larger run is repeated once the scenes are final.
- The pour design depends on how the simulated liquid behaves, which has to be measured first (`liquid.py`): how
  exactly a level can be read, and whether a block dropped into a cup raises it.
- The blind review round needs start frames from the three real cameras, rendered on 6.1.

## Stage 4: KATA in the simulator — started

- The evaluator is the top-level package `kata` and imports without Isaac Sim. `env.process_eval` remains as an
  alias for the draft tasks. 38 of 38 self-checks pass, and 320 scripted episodes of the 56 drafts.
- `env/environment/process_task.py` lets KATA score a running episode. It has done so on 6.1 for four pilots, and
  recorded positions agree with the designed scenes to about 1 mm.
- Not done: a test on an existing RoboDojo task, the spread between repeated recordings, a comparison with video.

## Stage 5: pilots and reference rollouts — in progress

Tasks, configs and saved layouts of four pilots are in place; robot scripts exist for the reference and all lures
except `knocks_a_doll_over` (bowls) and `other_order_with_gaps` (align). First episodes on 6.1, without cameras:

| Pilot | Reference in the simulator |
| :-- | :-- |
| push T | passes with 100 points on seeds 0 and 1 |
| align | 100 points on seed 1; on seed 0 one block did not turn flush. The scene and the push were changed since |
| pack | does not pass yet: the fingers opened too little to let go. Corrected, to be rerun |
| bowls | does not pass yet: the small bowl swung out of the fingers. Carried more slowly now, to be rerun |
| pour | not built |

RoboDojo's own check did not accept the align run that KATA passed. The reason is not known yet; the runner now
records which conditions are open.
