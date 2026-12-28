"""Lay what KATA recorded over the head camera's video, to see whether the scorecard tells what happened.

    python -m task.RoboDojo.next_gen.pilots.film align_blocks_tri_plane gathers_where_least_is_moved 0

Picks the frames at which a hand grasped or let go, at which KATA counted a part of the job as done, and the last one.
Every object is drawn as a cloud of points at the pose in the trace, green while the trace says a hand holds it.
Where the scene was reset, the attempts follow one another. Writes ``film.png`` next to the rollout. If the points lie on the objects in the picture and the captions say what
the picture shows, the recording and the scorecard agree with the video.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np

from task.RoboDojo.next_gen.pilots import layouts, sight, touch
from task.RoboDojo.next_gen.pilots.moves import rotation_of

ROOT = Path(__file__).resolve().parents[4]
COMMAND = 0.04  # seconds per command
COLUMNS, SCALE = 4, 0.75


def moments(result: dict, cards: list[dict], starts: list[float]) -> list[tuple[float, str]]:
    """Seconds from the start, and what is said to have happened then. ``cards`` are the scorecards of the attempts, the
    last one at the end, and ``starts`` when each of them began."""
    found = [
        (note["action"] * COMMAND, " ".join((note.get("arm", ""), note["what"], note.get("object", ""))).strip())
        for note in result["hands"]
    ]
    found.append((0.0, "start"))
    for card, start, end in zip(cards, starts, [*starts[1:], None], strict=True):
        period = card["seconds"] / card["steps"]
        found += [
            (start + s["done_at"] * period, f"done: {s['id']}") for s in card["stages"] if s["done_at"] is not None
        ]
        last = start + card["seconds"] if end is None else end - 0.5
        found.append((last, f"end: {'pass' if card['success'] else 'fail'} {card['total']:.0f}"))
    merged: list[tuple[float, str]] = []
    for time, what in sorted(found):
        if merged and time - merged[-1][0] < 0.4:
            merged[-1] = (time, f"{merged[-1][1]}; {what}")
        else:
            merged.append((time, what))
    return merged


def decoded(video: Path) -> np.ndarray:
    """All frames; ffmpeg comes with the environment that runs Isaac Sim."""
    tool = shutil.which("ffmpeg", path=f"{Path(sys.executable).parent}:{os.environ.get('PATH', '')}")
    command = [tool, "-v", "error", "-i", str(video), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(command, check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, sight.SIZE[1], sight.SIZE[0], 3)


def sheet(pilot: str, script: str, seed: int, base: Path) -> Path:
    from PIL import Image, ImageDraw

    folder = base / pilot / script / f"seed{seed}"
    result, card = (json.loads((folder / name).read_text()) for name in ("result.json", "scorecard.json"))
    cards = [*card.get("earlier_attempts", ()), card]
    traces = [np.load(folder / f"trace_attempt{n}.npz", allow_pickle=True) for n in range(1, len(cards))]
    traces.append(np.load(folder / "trace.npz", allow_pickle=True))
    starts = [0.0, *(note["action"] * COMMAND for note in result["hands"] if note["what"] == "reset the scene")]
    scene = layouts.sample(pilot, seed)
    frames = [Image.fromarray(frame) for frame in decoded(folder / "video_cam_head_all.mp4")]
    seconds = result["actions"] * COMMAND
    chosen = moments(result, cards, starts)
    width, height = (int(SCALE * n) for n in sight.SIZE)
    whole = Image.new("RGB", (COLUMNS * width, -(-len(chosen) // COLUMNS) * (height + 18)), "white")
    pen = ImageDraw.Draw(whole)
    for i, (time, what) in enumerate(chosen):
        x, y = i % COLUMNS * width, i // COLUMNS * (height + 18)
        frame = frames[min(len(frames) - 1, round(time / seconds * (len(frames) - 1)))].copy()
        number = max(n for n, start in enumerate(starts) if start <= time)
        trace, period = traces[number], cards[number]["seconds"] / cards[number]["steps"]
        row = min(len(trace["grip::left"]) - 1, round((time - starts[number]) / period))
        dots = ImageDraw.Draw(frame)
        for name, item in scene.items():
            if f"pos::{name}" not in trace:
                continue
            points = touch.frame_of(item) @ rotation_of(trace[f"quat::{name}"][row]).T + trace[f"pos::{name}"][row]
            held = f"held::{name}" in trace and trace[f"held::{name}"][row] != 0
            for u, v in sight.project("cam_head", points):
                if np.isfinite(u) and 0 <= u < sight.SIZE[0] and 0 <= v < sight.SIZE[1]:
                    dots.ellipse((u - 1.5, v - 1.5, u + 1.5, v + 1.5), fill=(0, 255, 0) if held else (255, 0, 255))
        whole.paste(frame.resize((width, height)), (x, y + 18))
        pen.text((x + 4, y + 3), f"{time:.1f} s  {what}"[:78], fill="black")
    whole.save(folder / "film.png")
    return folder / "film.png"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pilot")
    parser.add_argument("script")
    parser.add_argument("seed", type=int)
    parser.add_argument("--base", type=Path, default=ROOT / "rollouts")
    args = parser.parse_args()
    print(sheet(args.pilot, args.script, args.seed, args.base))


if __name__ == "__main__":
    main()
