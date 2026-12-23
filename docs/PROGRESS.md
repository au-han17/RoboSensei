# RoboSensei progress

One section per stage of `CLAUDE.md`. Last updated 2026-12-23.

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

The user accepted the Isaac Sim licence on 2026-12-23.

- `contrib/isaacsim61/parity/run.py` runs a task's normal evaluation entry point on 5.1 and 6.1 and records
  the scene after reset; `compare.py` compares the two.
- 5.1 runs only with its viewport window disabled, because rendering crashes (question 2). Camera poses,
  lenses and observation layouts are still recorded; images are not.

## Stage 3: airtight pilots — not started

The align and pour flaws listed in `CLAUDE.md` are still in the committed drafts.

## Stage 4: KATA in the simulator — not started

## Stage 5: pilots and reference rollouts — not started
