"""Compare recorded rollouts with the design and store what belongs into git.

    python -m task.RoboDojo.next_gen.pilots.report align_blocks_tri_plane --base rollouts/2026-12-28

Reads ``<base>/<pilot>/<script>/seed<k>/`` as written by ``rollout.py`` and scores the traces again with the present
spec, so that a rule that was corrected after a recording counts for it, too. Writes to ``docs/pilots/<pilot>/rollouts/``
the scorecard and the head-camera video of every rollout and ``manifest.json``, and puts the table into
``docs/pilots/<pilot>/rollouts.md`` between its two markers; the text around them is written by hand.

A recording names the commit it was made with. ``<base>/commits.json``, if there is one, gives the present names of commits
that were written again later.
"""

import argparse
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys

from kata.scorecard import in_points
from kata.trace import Trace
from task.RoboDojo.next_gen.pilots import layouts, run

ROOT = Path(__file__).resolve().parents[4]
BEGIN, END = "<!-- rollouts: begin -->", "<!-- rollouts: end -->"
KEEP = ("script", "seed", "commit", "actions", "kata_success", "total", "axes", "original_success", "original_score")
KEEP += ("original_conditions_open", "note", "unlike_the_design", "resets", "told")
LETTERS = {"staging": "S", "care": "C", "outcome": "O", "plan": "P", "economy": "E"}


def designed(pilot: str, script: str, seed: int):
    """The scripted trace of the same execution on the same scene."""
    case = next((case for case in run.cases_of(pilot) if case.name == script), None)
    if case is None:
        return None
    compiled = run.compile_pilot(pilot)
    return compiled.run(case.build(compiled, seed=seed)).scorecard


def told(pilot: str, compiled, trace, card) -> dict[str, str]:
    """What a task wants to see beside its verdicts, such as "right deal"; most have nothing."""
    tell = getattr(import_module(f"task.RoboDojo.next_gen.pilots.layouts.{pilot}"), "told", None)
    return tell(compiled, trace, card) if tell else {}


def verdict(success: bool) -> str:
    return "pass" if success else "fail"


def row(result: dict, card) -> str:
    axes = " ".join(f"{letter}{in_points(100 * result['axes'][axis])}" for axis, letter in LETTERS.items())
    design = f"{verdict(card.success)} {in_points(card.total)}" if card else "-"
    measured = f"{verdict(result['kata_success'])} {in_points(result['total'])}"
    same = card and card.success == result["kata_success"] and abs(card.total - result["total"]) <= 5
    notes = [result["note"], "" if same else "differs", "one reset" if result.get("resets") else ""]
    note = ", ".join(filter(None, notes))
    cells = [f"`{result['script']}`", str(result["seed"]), design, measured, *result.get("told", {}).values(), axes]
    cells += [f"{result['original_score']:.0f}", str(result["actions"]), note]
    return "| " + " | ".join(cells) + " |"


def shrink(folder: Path, copy: Path, beside: dict[str, tuple[int, int]]) -> None:
    """These go into git: three quarters of the width and stronger compression, a quarter of the size. ``beside`` names the
    cameras whose pictures stand on the right of the head camera's: the first column of the part that is shown, and its
    width in pixels (``BESIDE_THE_HEAD`` of a task)."""
    ffmpeg = Path(sys.executable).with_name("ffmpeg")
    videos = [part for camera in ("head", *beside) for part in ("-i", folder / f"video_cam_{camera}_all.mp4")]
    parts = [f"[{i}]crop={width}:in_h:{first}:0[v{i}];" for i, (first, width) in enumerate(beside.values(), 1)]
    row = "[0]" + "".join(f"[v{i}]" for i in range(1, len(parts) + 1)) + f"hstack=inputs={len(parts) + 1},"
    picture = "".join(parts) + (row if beside else "") + "scale=iw*3/4:-2"
    options = ["-filter_complex", picture, "-c:v", "libx264", "-crf", "30", "-preset", "slow", "-pix_fmt", "yuv420p"]
    subprocess.run([ffmpeg, "-v", "error", "-y", *videos, *options, copy], check=True)


def report(pilot: str, base: Path) -> int:
    source, docs = base / pilot, ROOT / "docs/pilots" / pilot
    order = [case.name for case in run.cases_of(pilot)]
    found = [json.loads(path.read_text()) | {"folder": path.parent} for path in source.glob("*/seed*/result.json")]
    if not found:
        print(f"{pilot}: no rollouts in {source}")
        return 1
    found.sort(key=lambda r: (order.index(r["script"]) if r["script"] in order else len(order), r["seed"]))
    target = docs / "rollouts"
    target.mkdir(parents=True, exist_ok=True)
    lines, manifest, compiled = [], [], run.compile_pilot(pilot)
    beside_the_head = getattr(layouts.part(pilot), "BESIDE_THE_HEAD", {})
    names = base / "commits.json"
    names = json.loads(names.read_text()) if names.exists() else {}
    for result in found:
        folder, name = result.pop("folder"), f"{result['script']}_seed{result['seed']}"
        attempts = [Trace.load(path) for path in sorted(folder.glob("trace_attempt*.npz"))]
        last = Trace.load(folder / "trace.npz")
        now, then = compiled.evaluate([*attempts, last]), result["total"]
        result |= {"kata_success": now.success, "total": now.total, "axes": now.to_dict()["axes"]}
        result |= {"told": told(pilot, compiled, last, now)}
        (target / f"{name}.json").write_text(json.dumps(now.to_dict() | {"told": result["told"]}, indent=1))
        video = folder / "video_cam_head_all.mp4"
        if video.exists():
            shrink(folder, target / f"{name}.mp4", beside_the_head)
        card = designed(pilot, result["script"], result["seed"])
        lines.append(row(result, card))
        kept = {key: result[key] for key in KEEP if key in result}
        made_with, *rest = kept["commit"].split(" ", 1)
        kept["commit"] = " ".join([names.get(made_with, made_with), *rest])
        if abs(now.total - then) > 0.05:
            print(f"{name}: scored {then} when it was recorded, {now.total:.2f} now")
            kept["total_when_recorded"] = then
        manifest.append(kept | {"designed_total": round(card.total, 2) if card else None, "video": video.exists()})
        manifest[-1] |= {"wide": True} if beside_the_head else {}
    beside = [name.capitalize() for name in found[0]["told"]]
    head = ["Execution", "Scene", "Designed", "In the simulator", *beside, "Points in percent", "Original check"]
    kinds = [":--", "--:", ":--", ":--", *[":--"] * len(beside), ":--", "--:", "--:", ":--"]
    lines[:0] = ["| " + " | ".join(cells) + " |" for cells in ([*head, "Commands", "Note"], kinds)]
    named = {f"{result['script']}_seed{result['seed']}" for result in found}
    for old in target.glob("*_seed*"):
        if old.stem not in named:  # a rollout of earlier scenes or scripts, which git still has
            old.unlink()
    acts = import_module(f"task.RoboDojo.next_gen.pilots.acts.{pilot}").ACTS
    recorded = {script: sum(result["script"] == script for result in found) for script in order if script in acts}
    few = ", ".join(f"`{script}` ({count})" for script, count in recorded.items() if count < 3)
    if few:
        lines += ["", f"Of the executions that the robot can carry out, fewer than three rollouts: {few}."]
    else:
        lines += ["", "Every execution that the robot can carry out was recorded in three scenes or more."]
    (target / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    page = docs / "rollouts.md"
    text = page.read_text() if page.exists() else f"# {pilot}: rollouts\n\n{BEGIN}\n{END}\n"
    head, rest = text.split(BEGIN)
    page.write_text(head + BEGIN + "\n" + "\n".join(lines) + "\n" + END + rest.split(END)[1])
    print(f"{pilot}: {len(found)} rollouts, table in {page.relative_to(ROOT)}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pilots", nargs="*", default=sorted(layouts.PILOTS))
    parser.add_argument("--base", type=Path, default=ROOT / "rollouts", help="the folder that rollout.py wrote to")
    args = parser.parse_args()
    return max(report(pilot, args.base) for pilot in args.pilots)


if __name__ == "__main__":
    sys.exit(main())
