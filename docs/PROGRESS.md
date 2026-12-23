# RoboSensei progress

One section per stage of `CLAUDE.md`. Last updated 2026-12-23.

## Open questions for the user

1. **Create the repository.** `au-han17/RoboSensei` does not exist and `gh` is not installed. Create it
   empty (no README, licence or .gitignore) and **private**:
   <https://github.com/new?name=RoboSensei&visibility=private>
2. **Mail settings for the quota alert.** Copy the example, then fill it in:
   `install -D -m 600 tools/quota_alert.env.example ~/.config/robosensei/alert.env`
3. **How the alert should get its numbers.** The user works in the desktop app, which did not run the
   status line (see stage 1). Either log in to the terminal CLI and keep a session open there, or allow
   an hourly scheduled task in the desktop app that reads the usage and pipes it to the same script.
   The task costs a little usage on each run.

## Stage 0: repository — waiting for the user, nothing pushed

Done:

- `origin` is now `git@github.com:au-han17/RoboSensei.git`. The RoboDojo remote is `upstream`, with its
  push URL set to `DISABLED`. The 5.1 checkout shares this git configuration; its `main` now tracks
  `upstream/main`, and its files were not touched.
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

Next: once the repository exists, confirm it is private (it answers over SSH, and an anonymous request to
its page returns 404), then push.

## Stage 1: quota alert — script tested, not working live yet

Done:

- `tools/quota_alert.sh` prints the status line and sends the email. `tools/quota_alert.env.example` is the
  settings template.
- `python3 tools/test_quota_alert.py` passes, 6 of 6, against a local TLS mail server: nothing at 94 or
  94.9, one email at 95, none at 99 for the same reset, a new one after the reset changes. It also covers
  parallel sessions, a cancelled status line, a failed send that is retried after 5 minutes, and a missing
  or readable-by-others settings file.
- Registered as `statusLine` in `~/.claude/settings.json` with a 60 s refresh. No status line was
  configured before.

Not confirmed:

- **No real email has been sent.** `alert.env` does not exist yet.
- **The status line has not shown live numbers.** In the open desktop session it did not run within 80 s
  of being registered. A desktop session started after that has not been checked:
  `~/.cache/robosensei/last_seen.json` appears as soon as the status line runs anywhere.
- **The terminal CLI could not be tried.** The only copy is the one bundled with the desktop app
  (2.1.355), and it is not logged in.
- **The plan may not be covered.** The documentation lists `rate_limits` for Pro, Max and Ultra; this
  account is on a Team plan. If the numbers are missing, the line reads `no quota data`.

Limits:

- The alert only fires while a Claude Code session that runs the status line is open.
- It sees the 5-hour window and the weekly window for all models. Weekly limits of a single model are not
  in the status line data, so they never trigger an email.

## Stage 2: RoboDojo on Isaac Sim 6.1 — not started

## Stage 3: airtight pilots — not started

The align and pour flaws listed in `CLAUDE.md` are still in the committed drafts.

## Stage 4: KATA in the simulator — not started

## Stage 5: pilots and reference rollouts — not started
