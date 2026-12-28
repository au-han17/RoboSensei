# Pilot tasks

Five upgraded RoboDojo tasks whose final scene alone does not tell a good execution from a bad one. What each one
asks, why everything stands where it stands, how it is scored and what the reviewers found is in
`docs/pilots/<pilot>/design.md`; what happened in the simulator is in `docs/pilots/<pilot>/rollouts.md`. They are built to
the user's notes of 28 December 2026 (`docs/pilots/notes_2026-12-28.md`); the designs before that are the files
`*_until_2026-12-27.md` beside them.

## Without a simulator

| File | What it is |
| :-- | :-- |
| `layouts.py` | Draws the start scene of a pilot for any seed. As a command it writes the scene files the simulator loads. |
| `specs/<pilot>.yml` | The instruction and how it is scored; `kata` turns it into an evaluator. |
| `claims.py` | Checks every claim a design makes about its scenes over many seeds, without the evaluator. |
| `strategies/<pilot>.py` | Scripted traces of every execution in the design: the right ones and the wrong ones. |
| `seeds.py` | Scores those traces on many seeds and compares them with what the design expects. `--table` prints the table of `design.md`. |
| `sight.py` | How much of an object the three cameras show at the start. |
| `measure_assets.py` | Writes `asset_frames.json`: how big the assets are and how they lie. |
| `blind_brief.py` | What a reviewer of the first round gets: instruction, object list, abilities of the robot. |

```bash
P=~/anaconda3/envs/dojo6/bin/python; export PYTHONPATH=.
$P -m task.RoboDojo.next_gen.pilots.claims align_blocks_tri_plane --seeds 1000
$P -m task.RoboDojo.next_gen.pilots.seeds align_blocks_tri_plane --seeds 100
$P -m task.RoboDojo.next_gen.pilots.layouts align_blocks_tri_plane --seeds 0-9     # overwrites the scene files
```

## Robot scripts

| File | What it is |
| :-- | :-- |
| `acts/<pilot>.py` | The same executions as robot motion, computed from the scene, so that they work on any seed. |
| `moves.py`, `arm.py`, `touch.py` | Moving two hands, the arm's geometry, and what runs into what. A movement is rehearsed on paper first. |
| `dry.py` | Runs the scripts on paper: can the arms get everywhere, in how many steps, touching what. |

## In Isaac Sim 6.1

One simulator at a time; each of these waits for the one before it.

| File | What it is |
| :-- | :-- |
| `look.py` | Pictures of the start scenes from the three cameras. |
| `settle.py` | Resets many seeds and names every object that moves before the robot does. Run it after `layouts.py`. |
| `rollout.py` | Plays robot scripts, scores them with KATA and with the original final-state check, and records videos. |
| `film.py` | Lays the recorded poses over the video, to see whether the scorecard tells what happened. |
| `report.py` | Compares rollouts with the design and stores what belongs into git. |
| `gallery.py` | One page with every film, its score and what the design predicted: `docs/pilots/review.html`. Run it after `report.py`. |
| `recorder_test.py` | Tests the KATA recorder on RoboDojo's own `push_T`. |
| `liquid.py` | Measures how high the simulated water stands in a mug, with and without blocks in it. |
| `into_bottle.py` | Looks into the bottle from above: can a camera see how much is in it? |
| `steady.py` | Stacks the three bowls in every order, with and without dolls in them, and knocks against the stack. |
| `rest_test.py` | Checks that an episode ends three seconds after both hands have come to rest, and not while one still moves. |
| `pilot_task.py`, `world.py`, `kit.py`, `simulate.py`, `water.py` | Shared by the above: the task class of the pilots, the running scene as the robot scripts see it, starting an evaluation without a policy, the simulator half of `rollout.py`, and how high water stands. |

```bash
export OMNI_KIT_ACCEPT_EULA=YES   # accepts NVIDIA's licence
$P -m task.RoboDojo.next_gen.pilots.rollout align_blocks_tri_plane --seeds 0-2
$P -m task.RoboDojo.next_gen.pilots.film align_blocks_tri_plane heavy_first 0
$P -m task.RoboDojo.next_gen.pilots.report align_blocks_tri_plane && $P -m task.RoboDojo.next_gen.pilots.gallery
```

## From the presentations

`scenes.py`, `common.py`, `run.py`, `proofs.py`, `results.json`, `scenes.json`, `render_scenes.py`, `drawing.py`, `draw.py`
and `brief.py` made the deck in `docs/next_gen/pilots`. Its scenes and numbers are those of the first draft and no longer
match the pilots. **Do not run `draw.py`**: the slides were edited by hand afterwards and it would overwrite them.
`run.py` and `common.py` are still used, for the list of executions of each pilot.

`note.py` made the note of 29 December (`docs/pilots/note_2026-12-29`). It reads today's sizes from `layouts.py`, which
differ from those in the delivered note, so running it again would change the note: give it another folder with `--out`, as
was done for `docs/pilots/note_2026-12-29_updated`.
