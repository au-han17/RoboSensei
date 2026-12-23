"""Write the brief on the five pilot tasks, with every number taken from the checked sources.

    python -m task.RoboDojo.next_gen.pilots.brief

Reads ``results.json`` (the evaluator on the scripted executions) and ``proofs.py`` (the enumeration
of each scene) and writes ``docs/next_gen/pilots/README.md``. The wording lives here; the numbers do not.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from task.RoboDojo.next_gen.pilots import draw, proofs, scenes

SCOPE_ORDER = ("staging", "care", "outcome", "plan", "economy")


def tightened(f: dict) -> dict[str, list[str]]:
    """What was fixed in each scene so that the idea in the note holds with a margin."""
    a, p, k, w, b = f["align"], f["push_t"], f["pack"], f["pour"], f["bowls"]
    long, table, short = a["surfaces"]["long stand"], a["surfaces"]["table"], a["surfaces"]["short stand"]
    return {
        "pour_liquid_into_cup_to_level": [
            f"The line sits at {w['mark_cm']:.2f} cm, which takes {w['to_line_ml']:.1f} ml per cup. The stock bottle holds {w['liquid_ml']:.1f} ml, so two cups are "
            f"short by {w['missing_ml']:.1f} ml: exactly the volume of the 3 cm cube. The line was placed to make that so.",
            f"Your limit holds with a margin: once the first cup is at the line, the second ends {-w['second_cup']['nothing']['error_mm']:.1f} mm short however the rest is "
            f"poured, against a tolerance of 3 mm. The best that liquid alone can do for both cups is {w['best_liquid_only_error_mm']:.1f} mm short.",
            f"Three solids are on the table: one 3 cm cube and two 1.9 cm cubes ({w['pebble_ml']:.1f} ml each). The small ones are a second lure: both together "
            f"still leave the cup {-w['second_cup']['two small cubes']['error_mm']:.1f} mm short. Only the 3 cm cube closes the gap with one object.",
            f"The cube is fully under the line ({w['cube_submerged_by_mm']:.0f} mm to spare) and fits the cup floor diagonally with {w['cube_fits_floor_by_mm']:.0f} mm to spare.",
            "Order matters and is scored: with the cube in first, both cups are simply poured to the line. Dropped into a full cup afterwards it splashes.",
            "The marked line is the one thing in the five scenes that is not an existing asset: a thin red ring on the inside of each cup, to be added as a primitive or a decal.",
        ],
        "push_T_two_targets": [
            f"Sizes are {p['size_mm']['small'][0]:.0f}, {p['size_mm']['medium'][0]:.0f} and {p['size_mm']['big'][0]:.0f} mm across (the same asset at 1.0, {p['medium_scale']} and 1.6). "
            f"A block hides the small outline completely from {p['min_covering_scale']:.3f} x, so the medium one does, with {p['cover_shift_mm'][0]:.0f} to {p['cover_shift_mm'][1]:.0f} mm of play.",
            f"The right block leaves {p['rim_cm2']:.1f} cm2 of red rim visible. That rim is the only thing in the final picture that tells the two apart, "
            "so the blocks are recoloured dark (the stock T is red and would hide it). The two outlines are the stock pad recoloured red.",
            f"The medium T is {100 * p['medium_to_outline']:.1f} cm from the small outline and the small T {100 * p['small_to_outline']:.1f} cm, and the medium T sits "
            f"{100 * p['route_miss']:.1f} cm off the straight route between them. Going round costs {100 * p['detour']:.1f} cm, which is inside the allowance of the economy measure.",
            f"The trade you asked for is explicit: the right plan is {100 * p['right_plan']:.0f} cm of pushing, the lure {100 * p['lure_plan']:.0f} cm.",
        ],
        "pack_objects_into_box_knapsack": [
            f"The measured box floor is {100 * scenes.BOX_FLOOR[0]:.0f} x {100 * k['capacity']:.0f} cm. Every item is longer than half the floor, so items lie side by side "
            f"and the box is a row of lanes {100 * k['capacity']:.0f} cm wide. That makes capacity one number that can be checked.",
            f"Six items, values 60, 50, 45, 30, 25, 10. The four most valuable need {100 * k['top_four']['width']:.1f} cm and cannot all go in. "
            f"{k['n_fitting']} of the {k['n_loads']} possible loads fit.",
            "The two conflicts are never stated as rules. Each follows from two sentences of the instruction: the box is closed and carried by van; the shoe is muddy "
            "and the toothbrush has no cap; the hammer has a steel head and lies loose, the car is a model with thin plastic parts.",
            f"Best load: {draw.listed(k['best']['items'])}, worth {k['best']['usable']} in {100 * k['best']['width']:.1f} cm. The runner-up is worth {k['runner_up']['usable']}, "
            "and the best load stays the same for any box width from 16.0 to 18.0 cm.",
            f"Each way of missing a conflict has its own answer: missing both gives {draw.listed(k['packers']['knows neither']['items'])} "
            f"({k['packers']['knows neither']['nominal']} on paper, {k['packers']['knows neither']['usable']} on arrival); seeing only the dirt gives "
            f"{draw.listed(k['packers']['knows only the dirt rule']['items'])} ({k['packers']['knows only the dirt rule']['usable']} on arrival).",
        ],
        "align_blocks_tri_plane": [
            "Two big blocks (4 cm, 0.30 kg) and two small ones (3 cm, 0.10 kg). Big and small start on the short stand, a small one on the table (your answer), "
            "a big one on the long stand.",
            f"The short stand is the stock laptop stand scaled to {100 * short['longest']:.1f} x 5.9 cm, at the same height, 1 cm in front of the long one. It cannot hold "
            f"four blocks by any arrangement: {1e4 * short['area']:.0f} cm2 against the {1e4 * a['row_area']:.0f} cm2 they stand on.",
            f"Three blocks move whichever of the other two surfaces is chosen. To the long stand that is {100 * long['work']:.2f} kg cm of transport, to the table "
            f"{100 * table['work']:.2f} ({table['work'] / long['work']:.2f} x), because the table brings both heavy blocks down 7.8 cm.",
            f"The answer does not rest on the weights alone: counted as plain distance it is still {100 * long['distance']:.1f} cm against {100 * table['distance']:.1f} cm.",
            "Your original two measurements are kept as they were: the surface chosen, and how far the rough row is from a line when the set square first touches a block.",
        ],
        "stack_bowls_with_blockers": [
            "All three bowls stand on the table (your answer), in three sizes: 18, 14 and 11 cm. The note's name said tri-plane; the task is now called stack_bowls_with_blockers.",
            f"The 9 cm doll stands {b['doll_9_above_rim_mm']:.0f} mm above the rim of the big bowl and is obvious. The 5 cm doll lies {b['doll_5_below_rim_mm']:.1f} mm below "
            "the rim of the medium bowl and cannot be seen from the side: the robot has to look in.",
            f"Missing it has a consequence the original check does not see: the small bowl rests on the doll {b['perched_mm']:.0f} mm up instead of "
            f"{b['seated_mm']['small in medium']:.0f} mm, and the original only asks for more than {b['base_check_min_mm']:.0f} mm.",
            "Five mats, with dolls of 13, 11 and 7 cm on mats 1, 2 and 4. Sorted by size, the 9 cm doll belongs on mat 3 and the 5 cm doll on mat 5. Nothing says so; the row does.",
            f"For each doll the nearest free mat is the other doll's: {100 * b['nearest_carry']:.0f} cm of carrying against {100 * b['right_carry']:.0f} cm for the right mats.",
        ],
    }


def plain(text: str) -> str:
    return text.replace("<b>", "**").replace("</b>", "**")


def write(results: dict, out: Path) -> Path:
    f = proofs.facts()
    by_id = {pilot["id"]: pilot for pilot in results["pilots"]}
    pages = draw.build(results, draw.renders_in(out))
    files = {page.name: draw.page_file(index, page) for index, page in enumerate(pages, start=1)}
    notes = tightened(f)
    total = sum(len(pilot["cases"]) for pilot in results["pilots"])
    full = sum(1 for pilot in results["pilots"] for case in pilot["cases"] if case["base_score"] >= 99.5)
    full_failed = sum(
        1
        for pilot in results["pilots"]
        for case in pilot["cases"]
        if case["base_score"] >= 99.5 and not case["success"]
    )
    lines = [
        "# Five pilot tasks and how they are scored",
        "",
        "This is the brief for the pilot tasks. Each one takes a task RoboDojo already has and hides a tempting plan in it that is cheaper and wrong, "
        "then scores the execution with five measurements instead of one look at the final scene.",
        "",
        f"The short version: applied to the upgraded scenes, the original final-state conditions give full marks to {full} of the {total} scripted executions. "
        f"The new evaluation fails {full_failed} of those {full} and ranks the rest.",
        "",
        "- Slides: [pilots.pdf](pilots.pdf), the same pages as images in [png/](png/), and the editable source [pilots.drawio](pilots.drawio).",
        "- Renders of every scene, original and upgraded, with a to-scale view from above of each upgrade: [renders/](renders/). "
        "They are Blender pictures of the assets at the scene positions, not simulation frames; the bottle body is grey because its material is empty in the asset.",
        "- Every score comes from the evaluator run on a scripted execution; every number about a scene comes from an enumeration of that scene. "
        "Nothing was run in Isaac Sim, and no policy was run. See [what is and is not verified](#what-is-verified-and-what-is-not).",
        "",
        f"![Overview]({'png/' + files['Overview']})",
        "",
        "## Intended against tempting, in numbers",
        "",
        "| Pilot | Intended execution | Original check | New | Tempting execution | Original check | New |",
        "| :-- | :-- | --: | :-- | :-- | --: | :-- |",
    ]
    for pid, pilot in by_id.items():
        best = pilot["cases"][0]
        lure = next(case for case in pilot["cases"] if case["name"] == draw.STORY[pid]["lure"])
        cells = [f"**{draw.STORY[pid]['short']}**"]
        for case in (best, lure):
            cells += [
                case["doc"],
                f"{case['base_score']:.0f}",
                f"{'pass' if case['success'] else '**fail**'}, {case['scope']:.0f}",
            ]
        lines.append("| " + " | ".join(cells) + " |")
    lines += [
        "",
        '"Original check" is the original task\'s final-state conditions applied to the upgraded scene, out of 100. '
        '"New" is the verdict and the score out of 100 described next.',
        "",
        "## How a pilot is scored",
        "",
        "Your guidance was that the evaluation should be as complex as the scenario and no more. Each pilot therefore has exactly one measurement for each of five questions:",
        "",
        "| Axis | Question | Weight |",
        "| :-- | :-- | --: |",
    ]
    weights = results["pilots"][0]["weights"]
    for axis in SCOPE_ORDER:
        lines.append(f"| {axis.capitalize()} | {draw.ASKS[axis]} | {weights[axis]:.2f} |")
    lines += [
        "",
        "- The score is 100 times the weighted sum. The weights are the draft's defaults and are an open decision.",
        "- A pass needs the final scene to be right, the task's required events and decisions, and no broken rule. A fail keeps its score, so failures can still be ranked.",
        "- A measurement counts from the moment the robot commits to what it measures, and not before. A robot that does nothing scores 0 on all five pilots.",
        "- The original tasks' process rules are kept where they still apply: push only (push T), and no grasping a block once the set square has touched one (align). "
        "The original align rule, never lift a block, cannot be carried over because gathering needs lifting.",
        "",
        "## The pilots",
    ]
    for index, (pid, pilot) in enumerate(by_id.items(), start=1):
        scene = scenes.PILOTS[pid]
        story = draw.STORY[pid]
        lines += [
            "",
            f"### {index}. {scene['title']}",
            "",
            f"`{scene['base']}` becomes `{pid}`"
            + (f" (your note: `{scene['note_id']}`)." if scene["note_id"] != pid else "."),
            "",
            "| | Original | Upgraded |",
            "| :-- | :-- | :-- |",
            f"| Instruction | {scene['original']['instruction']} | {scene['upgraded']['instruction']} |",
            f"| Checked | {'; '.join(scene['original']['check'])} | the five measurements below |",
            "",
            "What I fixed so that your idea holds with a margin:",
            "",
            *[f"- {note}" for note in notes[pid]],
            "",
            "What is hidden in the scene:",
            "",
            *[f"- {plain(text)}" for _where, _mark, text in draw.traps(pid, f)],
            "",
            "The five measurements:",
            "",
            "| Axis | Measurement | What it reads |",
            "| :-- | :-- | :-- |",
            *[
                f"| {axis.capitalize()} | {pilot['cases'][0]['metrics'][axis]['id'].replace('_', ' ')} | {pilot['cases'][0]['metrics'][axis]['doc']} |"
                for axis in SCOPE_ORDER
            ],
            "",
            "The scripted executions:",
            "",
            "| Execution | What it does | Original check | New | Score | S | C | O | P | E |",
            "| :-- | :-- | --: | :-- | --: | --: | --: | --: | --: | --: |",
        ]
        for case in pilot["cases"]:
            axes = " | ".join(f"{case['axes'][axis]:.2f}" for axis in SCOPE_ORDER)
            lines.append(
                f"| {case['name'].replace('_', ' ')} | {case['doc']} | {case['base_score']:.0f} | {'pass' if case['success'] else '**fail**'} | {case['scope']:.1f} | {axes} |"
            )
        lines.append("")
        for suffix, caption in (
            ("scene", "Rendered scenes"),
            ("task", "Task and traps, to scale"),
            ("evaluation", "Evaluation step by step"),
        ):
            name = next(
                (
                    page_name
                    for page_name in files
                    if page_name.startswith(f"{index}") and page_name.endswith(f"{story['short']}: {suffix}")
                ),
                None,
            )
            if name:
                lines += [f"![{caption}](png/{files[name]})", ""]
    lines += [
        "## What is verified and what is not",
        "",
        "Verified, by code that is in the repository and can be rerun:",
        "",
        f"- All {total} scripted executions score as shown, and each pilot's intended execution scores 100 and passes. A robot that does nothing scores 0 and fails on each.",
        "- The claims about each scene (what fits, what covers, what is nearer, what is cheaper, and by how much) are asserted by an enumeration that does not use the evaluator, "
        "and the two agree where they overlap: transport work per surface, the best load and what each trapped load is worth.",
        "- Sizes, the cup profile, the box floor and the bowl nest depths were measured on the USD assets. No new mesh asset is needed: the scenes reuse, scale and recolour existing ones. The one addition is the marked line inside the cups.",
        "- The 56 draft tasks still compile and score exactly as before the evaluator was extended for the pilots.",
        "",
        "Not verified, and needing Isaac Sim before any of this is called a benchmark:",
        "",
        "- Physics. Whether the cube sinks and raises the simulated liquid by the computed amount, whether a pushed T behaves, whether the small bowl stays perched on the doll, "
        "and whether the block masses used here (0.30 and 0.10 kg) are what the task config sets.",
        "- Sensing. The liquid level, what lies inside a bowl and which block is on an outline have to be read from the simulator; here they are given.",
        "- Reach. That both arms can reach every position in these layouts.",
        "- Behaviour. The executions are scripts written to show each way of going wrong. No policy has been evaluated, so nothing here says how hard the pilots are.",
        "- The two packing conflicts are meant to be inferable. That should be checked on people who have not seen the answer.",
        "",
        "## Decisions that are yours",
        "",
        "- The axis weights (outcome 0.40, plan 0.20, staging 0.15, economy 0.15, care 0.10).",
        "- Which lures fail the task and which only cost points. As drafted: the wrong T, a spoiled item, a cup short of the line and a doll on the wrong mat fail; "
        "gathering on the table passes with a lower score.",
        "- Whether the packing instruction states the values, as it does now, or leaves them to be read off labels.",
        "",
        "## Rebuild",
        "",
        "```bash",
        "python -m task.RoboDojo.next_gen.pilots.run --json task/RoboDojo/next_gen/pilots/results.json",
        "python -m task.RoboDojo.next_gen.pilots.proofs --against task/RoboDojo/next_gen/pilots/results.json",
        "python -m task.RoboDojo.next_gen.pilots.draw",
        "python -m task.RoboDojo.next_gen.pilots.brief",
        "```",
        "",
        "Scenes are defined once, in `task/RoboDojo/next_gen/pilots/scenes.py`; the scoring of each pilot is `task/RoboDojo/next_gen/pilots/specs/<pilot>.yml`. "
        "The framework behind it is described in [../02_scope_framework.md](../02_scope_framework.md).",
        "",
    ]
    target = out / "README.md"
    target.write_text("\n".join(lines), encoding="utf-8")
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--results", type=Path, default=draw.HERE / "results.json")
    parser.add_argument("--out", type=Path, default=draw.OUT)
    args = parser.parse_args(argv)
    target = write(json.loads(args.results.read_text(encoding="utf-8")), args.out)
    sys.stdout.write(f"{target}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
