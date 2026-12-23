# Pilot tasks

Five upgraded tasks, tightened from the notes for the first presentation of the next-generation
evaluation. The brief and the slides are in [docs/next_gen/pilots](../../../../docs/next_gen/pilots/README.md).

Nothing here launches Isaac Sim and nothing here is part of the runnable task inventory.

| File | What it is |
| :-- | :-- |
| `scenes.py` | The five upgraded scenes and the five originals: every object, its asset, pose and size. The one place a layout is changed. Running it writes `scenes.json`. |
| `specs/<pilot>.yml` | How each pilot is scored: one measurement per axis, the pass conditions, and `base_score`, the original task's final-state conditions applied to the new scene. |
| `strategies/<pilot>.py` | Five scripted executions per pilot: the intended one first, then the ways of going wrong. |
| `common.py` | Helpers that turn a scene into a scripted execution. |
| `run.py` | Scores every execution and writes `results.json`. Fails if an intended execution does not reach 100 or an idle robot scores. |
| `proofs.py` | Enumerates each scene without the evaluator and asserts every claim made about it; `--against results.json` compares the two. |
| `drawing.py`, `draw.py` | Draw the slides as draw.io pages and export them. |
| `render_scenes.py` | Renders the scenes in Blender from the USD assets. |
| `brief.py` | Writes the brief from the same numbers. |

The pilots are being redesigned one by one. A redesigned pilot is described in `docs/pilots/<pilot>/design.md` and
no longer uses `scenes.py`, `proofs.py` or `results.json`, which keep the numbers of the deck. So far: all but pour.

| File | What it is |
| :-- | :-- |
| `layouts.py` | Draws the start scene for any seed and writes the layout file the simulator loads. |
| `claims.py` | Checks every claim about a redesigned scene over thousands of seeds, without the evaluator. |
| `measure_assets.py` | Writes `asset_frames.json`: size and resting pose of every asset the pilots use. |
| `measure_packing.py` | Writes `packing_sets.json`: the narrowest way each set of items can lie in the box. |
| `seeds.py` | Scores every scripted execution of a redesigned pilot on many seeds. |

## Rebuild everything

```bash
python task/RoboDojo/next_gen/pilots/scenes.py
python -m kata check task/RoboDojo/next_gen/pilots/specs
python -m task.RoboDojo.next_gen.pilots.run --json task/RoboDojo/next_gen/pilots/results.json
python -m task.RoboDojo.next_gen.pilots.proofs --against task/RoboDojo/next_gen/pilots/results.json
blender -b --factory-startup -P task/RoboDojo/next_gen/pilots/render_scenes.py
python -m task.RoboDojo.next_gen.pilots.draw
python -m task.RoboDojo.next_gen.pilots.brief
```

The renders need Blender and the assets under `Assets/`; the slides need the `drawio` command.
Without the renders the deck is built without its scene pages.

## Changing a pilot

Change the layout in `scenes.py`, then rerun the list above. `proofs.py` stops with the claim that
no longer holds, for example that the short stand cannot hold four blocks or that the medium T
covers the small outline. `run.py` stops if the intended execution no longer scores 100.

## Relation to the 56 draft tasks

Four pilots share their name with a draft task in `../specs/upgrade/`. The draft files are left as
they were; the pilots are the versions to carry forward. The fifth, `stack_bowls_with_blockers`,
replaces the note's `stack_bowls_tri_plane`, because all bowls now stand on the table.
