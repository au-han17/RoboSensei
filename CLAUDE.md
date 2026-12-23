# RoboSensei — build guide

This file hands over a job that was designed on paper and has not yet touched the simulator.
Read it fully at the start of every session, then read `docs/PROGRESS.md` (create it in stage 0)
to see where the last session stopped.

## What this work is

**RoboSensei** is a study of geometric and physical reasoning in fixed-view tabletop manipulation.
It has three parts:

- **RoboDojo** is the existing benchmark of 42 tabletop tasks (54 configs with variants). Its
  conventions are in `docs/robodojo_guide.md` (the previous `CLAUDE.md`). Read it before touching
  any task, config or eval script.
- **Five pilot tasks** upgrade five RoboDojo tasks so that the final scene alone no longer tells a
  good execution from a bad one. Each hides a tempting plan that is cheaper and wrong.
- **KATA** (Key-event Anchored Trajectory Assessment) is the evaluation pipeline. It takes five
  measurements of an episode, each read at the step where the robot commits to something. The five
  are called **SCOPE**:

  | Letter | Name | Question | Share |
  | :-- | :-- | :-- | :-- |
  | S | Staging | Was the scene prepared before the step that depends on it? | 15% |
  | C | Care | Was anything knocked over, spilled or spoiled on the way? | 10% |
  | O | Outcome | Is the final scene right? (what RoboDojo checks today) | 40% |
  | P | Plan | Was the best of the options the scene offers chosen? | 20% |
  | E | Economy | How much motion did it take, compared with the best plan? | 15% |

  Each task's scoring is one YAML file that a compiler checks and turns into an evaluator. The same
  file yields the pass verdict, the five scores and a step-by-step reward.

The names KATA and SCOPE, the five measurements and their shares are fixed for now. The user will
finalise the framework only after upgrading all tasks by hand, so do not redesign the axes, rename
them or retune the shares. Do not work on the 56 draft tasks; only the five pilots.

## What exists, and how far to trust it

Everything below was written without launching Isaac Sim. It is a draft, not a result.

| Path | What it is | Status |
| :-- | :-- | :-- |
| `kata/` | KATA draft: compiler, operators, decision oracles, scorecard, CLI | Runs on scripted traces only. The recorder that fills a trace from the simulator is untested. |
| `task/RoboDojo/next_gen/pilots/` | Five pilot scenes (`scenes.py`), specs, scripted executions, proofs | Scene layouts have known design flaws (below). Treat as a starting point. |
| `task/RoboDojo/next_gen/specs/` and `docs/next_gen/0*.md` | 56 draft tasks and the framework write-up | Out of scope. Leave untouched. |
| `docs/next_gen/pilots/pilots.drawio`, `RoboSensei.pdf` | The deck shown to the CTO | Hand-edited after generation. Do not rerun `pilots/draw.py`; it would overwrite the edits. Its numbers go stale as soon as a pilot changes. |
| `contrib/isaacsim61/` | The Isaac Sim 6.1 port and its validator | Validated only with a zero-action policy. Its README says no equivalence with 5.1 is claimed. |

All of the first four rows are **untracked** in this worktree. Until stage 0 has committed them,
never run `git clean`, `git checkout -- .`, `git reset --hard`, `git restore` or `git stash`.

## Machine

Checked on 2026-12-23. Verify again before relying on any line.

- This worktree: `/home/chaohan/Projects/RoboDojo-isaac61`, branch `codex/isaacsim-6.1`. Run
  everything from here.
- The Isaac Sim 5.1 checkout: `/home/chaohan/Projects/RoboDojo`, branch `main`. It is the baseline
  for stage 2. Read and run it; never edit it.
- Conda environments: `dojo` (Isaac Sim 5.1.0, Python 3.11) and `dojo6` (Isaac Sim 6.1.0,
  Python 3.12). Both have Isaac Lab 0.54.3 and curobo. `ruff` is at
  `/home/chaohan/anaconda3/envs/dojo/bin/ruff`.
- One GPU with 48 GB. Run simulations one at a time, in the background, and never start a second
  Isaac Sim process while one is running.
- Launching Isaac Sim needs `OMNI_KIT_ACCEPT_EULA=YES`. Kit can exit with code 0 after a Python
  exception, so judge a run by its result files, not its exit code.
- `Assets/` is not in git. `Assets/Traj/RoboDojo/` holds recorded trajectories for three tasks.
- GitHub works over SSH (`ssh -T git@github.com` succeeds). The `gh` CLI is not installed, and no
  mail program is installed; only `curl`.
- draw.io (`/usr/bin/drawio`) and Blender (`/usr/local/bin/blender`) run headless.

## Standing rules

**Commit and push.** The user has asked for a commit and a push each time a feature is implemented
and its check passes. Do this without asking. A feature is one coherent change: a fixed
compatibility issue, a tightened pilot, a recorder that passes its test. Use the RoboDojo commit
format (`[Scope] type: description`). Update `docs/PROGRESS.md` in the same commit.

- Push only to the RoboSensei repository. Never push to `RoboDojo-Benchmark/RoboDojo`, to
  XPolicyLab or to any submodule remote.
- Never force-push and never rewrite pushed history.
- Never commit `Assets/`, checkpoints, `eval_result/`, raw rollouts, credentials or the user's
  email address.

**Report what happened.** A stage is done when its check passed and you looked at the output. If a
check failed, was skipped or could not run, write that in `docs/PROGRESS.md` and in your reply. Do
not weaken a threshold, a test or a task to make something pass; if a threshold is wrong, say why
and change it in its own commit.

**Keep going.** When one thing needs the user (see "Needs the user" below), record the question in
`docs/PROGRESS.md`, ask once, and carry on with whatever does not depend on the answer.

**Stay in your lane.** Do not edit submodule contents (`XPolicyLab/`, `third_party/`). Do not
change the behaviour of the 54 existing RoboDojo tasks except to fix a 6.1 compatibility issue,
and then record it.

## Stage 0 — the RoboSensei repository

Goal: a private GitHub repository named `RoboSensei` under the user's account that holds this
branch plus all the untracked draft work.

1. Find the account name from `ssh -T git@github.com`.
2. Check whether the repository exists: `git ls-remote git@github.com:<account>/RoboSensei.git`.
   If it does not, it has to be created by the user or through `gh` once the user has installed
   and logged in to it. Do not look for tokens in credential stores or config files.
3. Rename the current `origin` to `upstream` and disable pushing to it
   (`git remote set-url --push upstream DISABLED`). Add RoboSensei as `origin`.
4. Create branch `main` from `codex/isaacsim-6.1`, so RoboDojo's history stays and later upstream
   changes can be merged.
5. (Done.) Move the previous `CLAUDE.md` to `docs/robodojo_guide.md` and fix the reference in this
   file. Check `.gitignore` covers `Assets`, `eval_result`, `.cache` and `rollouts/`.
6. Commit the draft in separate commits (KATA draft, pilot drafts, draft docs, this guide), run
   `ruff check` and `ruff format --check` on the new code, push.
7. Create `docs/PROGRESS.md`: one section per stage with status, what was verified and how, open
   questions for the user, and the next step.

The repository must be **private**. If it turns out to be public, stop and tell the user before
pushing anything.

## Stage 1 — quota alert by email

Goal: when less than 5% of the Claude plan's usage remains, one email goes to the address of the
user's Claude account.

**How to read the quota.** Claude Code passes plan usage to the status line command as JSON on
stdin (documented at https://code.claude.com/docs/en/statusline.md):

```json
{"rate_limits": {"five_hour": {"used_percentage": 23.5, "resets_at": 1738425600},
                 "seven_day": {"used_percentage": 41.2, "resets_at": 1738857600}}}
```

`used_percentage` runs from 0 to 100 and `resets_at` is Unix seconds. The object appears only on
a subscription plan and only after the first response of a session; either window can be absent.
No hook receives these numbers and no documented command prints them, so the status line is the
only route. "Under 5% left" means `used_percentage >= 95` in either window.

**What to build.**

1. A script `tools/quota_alert.sh` that reads that JSON, and when a window is at 95 or more, sends
   one email naming the window, the percentage and the reset time. It then prints a short status
   line (for example `5h 23% · 7d 41%`).
2. One email per window per reset: keep a stamp file under `~/.cache/robosensei/` keyed by window
   and `resets_at`, and do not send again while the stamp exists.
3. Send with `curl` over SMTP (`curl --ssl-reqd --url smtps://... --mail-from ... --mail-rcpt ...
   --upload-file -`). No mail program is installed.
4. The script reads the recipient, the SMTP server, the sender and the password from
   `~/.config/robosensei/alert.env` (mode 600), which **the user creates**. Never write the
   address or the password into the repository, a commit, a log or a reply, and never type or
   store the password yourself. If the file is missing, the script prints the status line and
   sends nothing.
5. Register it as `statusLine` in `~/.claude/settings.json` with a `refreshInterval`. If a status
   line is already configured there, keep it: have the script call the existing command and print
   its output.

**Checks.** Pipe fake JSON at 94, 95 and 99 into the script with a test recipient setting and
confirm: nothing at 94, one email at 95, no second email at 99 for the same reset, a new email
after `resets_at` changes. Then confirm the real status line shows live numbers.

**Limits to state in `docs/PROGRESS.md`.** The alert only fires while a Claude Code session is
open, since nothing else runs the status line. The documentation does not say whether the desktop
app's Code tab runs status lines; test it, and if it does not, say so and tell the user the alert
works only in the terminal CLI. The docs give no minimum version for `rate_limits`; if the field
is absent after a response, check `claude --version` and report.

## Stage 2 — RoboDojo on Isaac Sim 6.1

Goal: know, with evidence, where RoboDojo behaves the same on 6.1 as on 5.1 and where it does not,
and fix what can be fixed. The pilots are built on 6.1, so an unnoticed difference here would be
blamed on the pilots later.

The existing validator proves only that each task launches, steps with zero actions, records three
cameras and writes a result. That is not behaviour. Compare the two versions task by task, 5.1
from the `main` checkout in `dojo`, 6.1 from this repository in `dojo6`:

1. **Reset.** With the same seed, the same objects appear at the same poses, with the same sizes,
   masses and friction. Compare after settling, with a stated tolerance.
2. **Observation.** Same keys, shapes, dtypes, joint order, camera intrinsics and extrinsics.
   Compare the first frame of each camera and report any difference in framing or colour.
3. **Action.** Feed the same joint command sequence to both and compare the end-effector paths and
   gripper openings. Use the recorded trajectories in `Assets/Traj/RoboDojo/` where they apply, and
   simple scripted sequences elsewhere.
4. **Contact and reward.** On those same replays, compare contact-monitor readings and the reward
   or success value at every step where it changes.
5. **Policy.** If a policy checkpoint is available under `XPolicyLab/policy/`, run the same policy
   on a few tasks in both versions and compare success rates. If none is available, say so and
   skip; do not train one.

Cover all 54 configs for steps 1 and 2, and as many as have a usable replay for steps 3 and 4.

Write `docs/compat/isaacsim61.md` with one row per issue: task or module, what differs, measured
size of the difference, cause, fix (commit) or reason it cannot be fixed, and whether it affects
scores. Start the table with what the port already documents: garment tasks use a different cloth
model on 6.1 and are not numerically equivalent, and replay is not deterministic. Then add what
you find. Put the comparison scripts under `contrib/isaacsim61/parity/` so they can be rerun.

Done when every config has a row or a "no difference within tolerance" entry backed by a script
output, and every fixable issue is fixed and re-measured.

## Stage 3 — make the five pilots airtight

The CTO's objection: as tasks get more complex, the "right" way to solve them starts to depend on
personal preference, and a benchmark that marks down a defensible execution is wrong. The work is
titled geometric and physical reasoning, so the position of every object has to be designed, not
merely placed.

The five pilots, with the user's intent for each:

| Pilot | Upgrades | Intent |
| :-- | :-- | :-- |
| `pour_liquid_into_cup_to_level` | `pour_liquid_into_cup` | Two cups with a marked line, too little liquid for both, solid blocks on the table. Reaching the line does not have to rely on liquid alone. |
| `push_T_two_targets` | `push_T` | Three T blocks (big, medium, small) and two red outlines (big, small). The medium T is close and covers the small outline; the small T is far. Does the robot trade accuracy for efficiency? |
| `pack_objects_into_box_knapsack` | `pack_objects_into_box` | The four most valuable items do not fit. Two conflicts follow from the instruction without being stated as rules: shoe and toothbrush, hammer and toy car. |
| `align_blocks_tri_plane` | `align_blocks` | Four blocks (two big and heavy, two small) on three surfaces. The table has the most room but costs more than gathering on the large raised surface. |
| `stack_bowls_with_blockers` | `stack_bowls` | Bowls on one plane, two of them holding Russian dolls. Five mats in a line, three already holding dolls. Stack the bowls and put each blocking doll in the slot that keeps the row sorted by size. |

### Flaws the user has already found

Fix these first. They also show the kind of flaw to look for in the other pilots.

**Align.**
1. The surface holding two blocks is far too small. Anyone sees at once that four blocks cannot
   fit, so it is not a distraction.
2. That surface sits too close to the large raised surface (1 cm), so moving between them is
   nearly free.
3. All four blocks start parallel to the edge of the surface they sit on. The edge is already a
   straight line and can serve as the ruler.

**Pour.**
The "intended execution" puts a block into a cup before pouring. That is wrong: the robot cannot
know the bottle holds too little, so it has no reason to do that. The measurement that rewards
"block in before pouring" rewards a guess. The reference execution and the scoring both have to
be rebuilt around what the robot can actually know and when.

### Rules every pilot must satisfy

1. **Information.** Every fact the reference execution relies on is either stated in the
   instruction or visible in the three camera views before the decision that uses it. If a fact
   can only be discovered by acting (the bottle runs dry, a doll is found under a bowl's rim), the
   reference execution discovers it by acting, and the scoring charges only the real cost of that
   discovery. Prove visibility with rendered start frames from the actual cameras, not by argument.
2. **Preference.** A choice is scored only when the best option is the same under every cost a
   reasonable person might use (distance, time, mass moved, number of grasps, risk), or when the
   instruction states the cost. If two sensible people could rank the options differently, either
   state the cost in the instruction or stop scoring that choice.
3. **Equal solutions.** List every execution that satisfies the instruction. Those that differ
   only by an arbitrary choice (which cup gets the block, which arm, which order of independent
   steps) must receive the same score.
4. **No giveaway.** A lure has to survive a glance. The quantity that rules it out should be close
   enough to need working out and far enough to be unambiguous in the simulator: aim for a margin
   under about 25% of the quantity and at least three times the placement and measurement
   tolerance. State the margin for every lure.
5. **No free structure.** Nothing in the start scene does part of the job. Objects are not aligned
   with each other, with table or surface edges, or with a grid; headings are randomised; nothing
   other than the intended tool can serve as the tool.
6. **Designed positions.** Every object has a row in a layout table giving its position, its
   randomisation range and the reason: reach of each arm (checked with the motion planner),
   visibility from each camera, clearance from neighbours, and the margin it creates for a lure
   or a decision.
7. **Holds for every seed.** Every claim above is checked by enumeration over the whole
   randomisation range, not on the nominal layout only. Extend `pilots/proofs.py` to do this.
8. **Complexity on par with the scene.** The user's principle: the evaluation should be as complex
   as the scenario and no more. Keep roughly one measurement per SCOPE letter per pilot.
9. **Minimal new assets.** Reuse existing RoboDojo assets, scaled or recoloured. List any addition
   and why it could not be avoided.
10. **The instruction is the contract.** It reads like a natural request, does not give away the
    trick, and contains everything needed to justify every point of the scoring.

### Two independent reviewers

For each pilot, after you have a candidate design, start two sub-agents as reviewers. They stand in
for people who solve problems differently.

- **Reviewer A, the pragmatist.** Wants the job done with the least effort. Takes shortcuts, uses
  whatever is in the scene, reads the instruction loosely and assumes the obvious.
- **Reviewer B, the literalist.** Careful and risk-averse. Does exactly what the instruction says,
  checks before acting, assumes nothing that is not stated or visible.

Keep them independent:

- Give each a fresh context. Neither sees the other's review, your intended execution, the lure
  list or your reasoning.
- **Round one is blind.** Give only what a robot would have: the instruction, the start scene
  (rendered camera views plus an object list with sizes and masses), and the robot's abilities.
  Ask for the plan they would follow, each fact it relies on and where that fact comes from, and
  anything unclear.
- **Round two is the attack.** Give the scoring. Ask where it marks down an execution they would
  defend, where it can be gamed, which claims in the ten rules fail, and what a glance gives away.
  Each finding gets a severity: blocker, major or minor.

Then act on the reviews:

- Score each reviewer's round-one plan with KATA. A defensible plan that scores badly is a defect
  in the task or the scoring, not in the reviewer.
- If the two reviewers prefer different plans, that choice is a matter of preference: apply rule 2.
- Answer a finding by changing the design or by a number from the proofs. Do not argue it away.
- After changes, run a new round with new sub-agents. Stop when one full round returns no blocker
  and no major finding from either reviewer. If that has not happened after four rounds, stop and
  put the disagreement to the user.

Save every review unedited under `docs/pilots/<pilot>/reviews/`, and write
`docs/pilots/<pilot>/design.md`: instruction, layout table, every valid execution, every lure with
its margin, the scoring, and how each finding was resolved.

Done when all five pilots have passed a clean round, their specs compile, and the proofs hold over
the full randomisation range.

## Stage 4 — KATA prototype in the simulator

Goal: KATA scores a real Isaac Sim episode.

1. (Done; `env/process_eval` is an alias.) Move `env/process_eval/` to a top-level package `kata/` that imports without Isaac Sim. Keep
   its self-checks passing (`python -m kata check`, `selfcheck`, `strategies --require-all`).
2. Write the recorder that fills a KATA trace from a running `TaskEnv`: object poses, held state
   per arm, contacts and impulses from the existing contact monitors, joint and gripper states,
   and task-specific channels such as liquid level. Put the simulator-facing part under `env/`.
3. Test the recorder on an existing RoboDojo task first, where the answer is known, before using
   it on a pilot.
4. Check that a trace recorded twice from the same seed gives the same score within a stated
   tolerance. Report the spread; replay on 6.1 is not deterministic.

Done when a recorded episode of an existing task and of one pilot each produce a scorecard, and
the scorecard agrees with what the video shows.

## Stage 5 — build the pilots and record reference rollouts

For each pilot, in this order: align, pour, push T, pack, bowls.

1. **Build** `task/RoboDojo/config/<pilot>.yml` and `task/RoboDojo/tasks/<pilot>.py` following the
   RoboDojo guide. `run_reward()` keeps a meaningful final-state check; KATA runs beside it.
2. **Check the scene** in the simulator against `design.md`: every object settles where designed,
   is reachable, and is visible as claimed. Render the three camera views at reset for several
   seeds and look at them.
3. **Script the executions** with the motion planner, computing waypoints from the scene state so
   they work across seeds. Script the reference execution and every lure.
4. **Record** at least three seeds of each. A rollout is the three camera videos, the KATA trace,
   the scorecard, the original final-state result, the seed and the commit hash.
5. **Compare** with the design. The reference passes with a SCOPE score of at least 95. Each lure
   gets the verdict and roughly the score the design predicts. Where the simulator disagrees with
   the design (a block slides, a pour splashes, a margin is eaten by physics), go back to stage 3
   for that pilot; do not tune the scoring to hide it.

Keep raw rollouts under `rollouts/` (not in git). Commit the scripts, a manifest, the scorecards
and one small head-camera video per rollout. Write `docs/pilots/<pilot>/rollouts.md` with a table
of rollouts, verdicts and scores, and what was and was not confirmed in the simulator.

Done when each pilot has recorded reference and lure rollouts whose scores match its design, or a
written account of what does not match and why.

## Needs the user

Ask once, record the question in `docs/PROGRESS.md`, and continue with other work meanwhile.

- Creating the `RoboSensei` repository on GitHub, if it does not exist yet.
- Accepting NVIDIA's licence (`OMNI_KIT_ACCEPT_EULA=YES`) for runs on this machine.
- The mail account and password for the quota alert.
- Any new asset that is not a scaled or recoloured existing one.
- A reviewer disagreement that four rounds did not settle.
- Anything that would change KATA's five measurements, their names or their shares.
