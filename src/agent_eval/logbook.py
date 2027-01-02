# ruff: noqa: E501
"""The evaluation logs as pages to look at: an overview, a page for every task and one for every episode.

    ~/anaconda3/envs/dojo6/bin/python -m src.agent_eval.logbook rollouts/tests

Open ``index.html`` in that folder with a browser. The page of an episode plays its film beside the five measurements as
they changed over time, followed by what the agent said, did and was shown. ``findings.json`` in the same folder may hold
what a reader of the logs has found, as HTML: ``{"overview": ..., "<task>": ..., "<task>/<setup>/<episode>": ...}``, and
besides another ``"title"`` for the overview, a ``"note"`` under the heading of every other page, and ``"links"`` to pages
that belong to these, ``[[address, name], ...]``.

Every episode is scored from its recording with the rules as they are now; where that gives another verdict or other points
than on the day of the run, its page says so. So a change of the scoring needs no new episodes, only this command again.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from hashlib import sha256
from html import escape
from inspect import signature
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

import numpy as np

from kata.scorecard import in_points
from src.agent_eval.story import opened, spent, story
from task.RoboDojo.next_gen.pilots import layouts, run, variants

ROOT = Path(__file__).resolve().parents[2]
AXES = {"staging": "Staging", "care": "Care", "outcome": "Outcome", "plan": "Plan", "economy": "Economy"}
MODELS = {"codex": "Astra 6.3", "antigravity": "Gemini Carbon", "claude": "Fable 5.2", "script": "Script"}
FFMPEG = shutil.which("ffmpeg") or str(Path(sys.executable).parent / "ffmpeg")
UNSAID, NEWLINE = ("Water for the script", "robot time:"), "\n"
LOOKED = 4  # another number when ``looked_into`` finds out something else: then every log.json is written anew
SOON = 0.8  # seconds after a moment what has changed stands in every film, see ``moments``
PICTURE = 0.04  # seconds that a picture of a film lasts
LAST = ("-sseof", "-0.06")
CAMERAS = {"head": "head camera", "left_wrist": "left wrist", "right_wrist": "right wrist"}
STYLE = """
:root{--bg:#f6f7f8;--card:#fff;--ink:#1c2126;--soft:#5b6670;--line:#dde2e6;--pass:#1b7f4b;--fail:#b3402e;--bar:#3a6ea5;
--tint:58,110,165}
@media(prefers-color-scheme:dark){:root{--bg:#15181b;--card:#1e2327;--ink:#e6eaed;--soft:#9aa6b0;--line:#323a41;
--pass:#57c08a;--fail:#e98371;--bar:#7aaede;--tint:122,174,222}}
*{box-sizing:border-box}html{scroll-padding-top:60px}body{margin:0;background:var(--bg);color:var(--ink);
font:15px/1.5 system-ui,sans-serif}main{max-width:1320px;margin:auto;padding:20px 16px 80px}
h1{font-size:25px;margin:0 0 4px}h2{margin:38px 0 8px;font-size:19px}h3{font-size:16px;margin:18px 0 6px}
nav{position:sticky;top:0;background:var(--bg);border-bottom:1px solid var(--line);padding:9px 16px;z-index:3}
nav a{margin-right:16px}a{color:var(--bar)}.soft{color:var(--soft)}.small{font-size:13px}
blockquote{margin:8px 0;padding:10px 14px;background:var(--card);border-left:4px solid var(--bar)}
.pass{color:var(--pass);font-weight:600}.fail{color:var(--fail);font-weight:600}
.scroll{overflow-x:auto}table{border-collapse:collapse;background:var(--card);border:1px solid var(--line)}
th,td{padding:7px 11px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
@media(max-width:1100px){th,td{padding:7px 6px}}th{font-weight:600;font-size:13px}td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
td.heat{background:rgba(var(--tint),calc(var(--share)*.55));text-align:center;white-space:nowrap}
td.edge,th.edge{border-left:2px solid var(--line)}
th.scene{min-width:150px;max-width:190px}th.scene p{margin:4px 0;font-weight:400}
.grid td{padding:5px;width:206px;min-width:172px;max-width:230px}.shot{display:block;text-decoration:none;color:inherit;font-size:13px}
.shot img{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:3px;display:block;background:#000}
.bars{display:flex;gap:4px;margin-top:3px}.bars div{flex:1;font-size:10px;white-space:nowrap;color:var(--soft)}
.bars i{display:block;height:4px;background:var(--line);border-radius:2px;overflow:hidden}
.bars b{display:block;height:100%;background:var(--bar)}.bars .idle{opacity:.38}
.films{display:grid;grid-template-columns:2fr 1fr;gap:10px;max-width:1000px}.films div{display:grid;gap:10px}
.films.two{grid-template-columns:1fr 1fr;max-width:1200px}.grid.two td{min-width:190px;width:300px;max-width:340px}
.two .shot img{aspect-ratio:8/3}.strip.two figure{width:420px;max-width:100%}
video{width:100%;aspect-ratio:4/3;background:#000;border-radius:4px;display:block}
.curves{width:100%;min-width:760px;max-width:1000px;display:block;margin:12px 0;cursor:pointer}
.curves text{fill:var(--ink);font-size:12px}.curves .soft{fill:var(--soft)}
.step{display:grid;grid-template-columns:96px 1fr;gap:12px;padding:9px 0;border-top:1px solid var(--line)}
.step.said{background:rgba(var(--tint),.09)}.step p{margin:0 0 4px;white-space:pre-wrap;overflow-wrap:anywhere}
.step button{font:inherit;font-size:13px;color:var(--bar);background:none;border:0;padding:0;cursor:pointer;text-align:left}
.shown{display:flex;flex-wrap:wrap;gap:8px;margin-top:6px}.step>div{min-width:0}
.shown img{height:150px;max-width:100%;object-fit:contain;object-position:left top;border-radius:3px;cursor:zoom-in;display:block}
.shown img.big{height:auto}.refused{color:var(--fail)}
.unseen{opacity:.35}figure{margin:0;width:236px}figure img{width:100%;border-radius:3px;display:block;cursor:pointer}
summary{cursor:pointer}details ul{margin:4px 0;padding-left:18px}figcaption{font-size:12px}.strip{display:flex;flex-wrap:wrap;gap:10px}
.notice{border-left:4px solid var(--fail);padding:6px 12px;background:var(--card);margin:6px 0}
"""


def titled(variant: str) -> str:
    """What a version of a task is called: what its own file says in ``TITLE``, if it does."""
    source = Path(variants.__path__[0]) / f"{variant}.py"
    named = re.search(r'^TITLE = "(.+)"$', source.read_text(), re.MULTILINE) if variant and source.exists() else None
    return named[1] if named else f"with {variant}" if variant else "as designed"


@cache
def spec_of(task: str):
    """The scoring file of a task, read once: every page needs it."""
    return run.compile_pilot(task).spec


def percent(value: float) -> str:
    return in_points(100 * value)


def changes(series: np.ndarray, dt: float, least: float = 0.01) -> list[list[float]]:
    """The moments at which a measurement changed noticeably, as ``[second, value]``."""
    found = [[0.0, round(float(series[0]), 3)]]
    for step, value in enumerate(series):
        if abs(value - found[-1][1]) > least:
            found.append([round(step * dt, 2), round(float(value), 3)])
    return [*found, [round(len(series) * dt, 2), round(float(series[-1]), 3)]]


def first_to_look_at(task: str) -> tuple[str, ...]:
    """The cameras that show best what the task is about: one, or two side by side. ``LOOK_FIRST`` of the task's layout."""
    return getattr(layouts.part(task), "LOOK_FIRST", ("head",))


def still(folder: Path, cameras: tuple[str, ...], name: str, *, before: tuple[str, ...] = (), frame: int = 0) -> None:
    """One picture out of the films, of several cameras side by side. ``before`` are options for opening a film: ``LAST``
    opens it at its very last picture."""
    given = [part for camera in cameras for part in (*before, "-i", str(folder / f"video_cam_{camera}_all.mp4"))]
    picked = [f"[{n}:v]select=eq(n\\,{frame})[v{n}]" for n in range(len(cameras))]
    beside = "".join(f"[v{n}]" for n in range(len(cameras))) + (
        f"hstack=inputs={len(cameras)}" if picked[1:] else "null"
    )
    chosen = ["-filter_complex", ";".join([*picked, beside]), "-frames:v", "1", "-q:v", "4", str(folder / name)]
    subprocess.run([FFMPEG, "-y", "-v", "error", *given, *chosen], check=False)


def write(path: Path, text: str) -> None:
    """The whole file or nothing: one that broke off would stop every later run."""
    half = path.with_name(f"{path.name}.half")
    half.write_text(text)
    half.replace(path)


def pictures_in(film: Path) -> int:
    asked = ["-v", "error", "-select_streams", "v:0", "-show_entries", "stream=nb_frames", "-of", "csv=p=0", str(film)]
    said = subprocess.run([str(Path(FFMPEG).with_name("ffprobe")), *asked], capture_output=True, text=True, check=False)
    return int(said.stdout) if said.stdout.strip().isdigit() else 0


def moments(folder: Path, log: dict, cameras: tuple[str, ...], most: int = 8) -> list[dict]:
    """When something was decided: a measurement jumped, or something was put before the robot. With a picture of each,
    and its place in the film. Scenes that are played at the same time share the beat in which they are filmed, so the
    pictures do not come quite evenly: a place reckoned from the time is up to five of them early or late."""
    if "axes" not in log or not (folder / f"video_cam_{cameras[0]}_all.mp4").exists():
        return []
    came = [note for note in log.get("notices", []) if note.get("robot") is not None]
    found = [(note["robot"], 2.0, f"\u201c{note['text']}\u201d appears") for note in came]
    for axis, points in log["axes"].items():
        for (_, old), (second, new) in zip(points[:-1], points[1:], strict=True):
            if abs(new - old) >= 0.1:
                what = f"{AXES[axis]} {percent(old)} \u2192 {percent(new)}"
                found.append((log["before"] + second, abs(new - old), what))
    groups = []
    for second, weight, what in sorted(found):
        if groups and second - groups[-1]["second"] < 1:
            groups[-1]["what"].append(what)
            groups[-1] |= {"weight": max(weight, groups[-1]["weight"]), "until": second}
        else:
            groups.append({"second": round(second, 2), "until": second, "weight": weight, "what": [what]})
    groups = sorted(sorted(groups, key=lambda group: -group["weight"])[:most], key=lambda group: group["second"])
    count = min(pictures_in(folder / f"video_cam_{camera}_all.mp4") for camera in cameras)
    rate = count / (log["before"] + log["seconds"])
    for number, group in enumerate(groups, 1):
        frame = max(0, min(count - 1, round((group.pop("until") + SOON) * rate)))
        group["picture"], group["film"] = f"moment{number}.jpg", round((frame + 0.5) * PICTURE, 2)
        still(folder, cameras, group["picture"], frame=frame)
    return groups


def looked_into(folder: Path) -> dict:
    """What the pages need besides ``result.json``: how the measurements went over time, and the last picture."""
    from kata.errors import TraceError
    from kata.trace import Trace

    store, result = folder / "log.json", folder / "result.json"
    about = json.loads(result.read_text())
    cameras, part = first_to_look_at(about["pilot"]), layouts.part(about["pilot"])
    rules = [run.HERE / "specs" / f"{about['pilot']}.yml", Path(part.__file__)]
    found = {"rules": sha256(b"".join([b"%d" % LOOKED, *(path.read_bytes() for path in rules)])).hexdigest()[:12]}
    if store.exists() and store.stat().st_mtime >= result.stat().st_mtime:
        known = json.loads(store.read_text())
        if known.get("rules") == found["rules"]:
            return known
    compiled = run.compile_pilot(about["pilot"])
    number = lambda path: int(re.search(r"\d+$", path.stem)[0])  # noqa: E731
    earlier = [Trace.load(path) for path in sorted(folder.glob("trace_attempt*.npz"), key=number)]
    try:
        last = Trace.load(folder / "trace.npz")
        evaluation = compiled.run([*earlier, last])
    except (TraceError, OSError) as error:  # the task has been changed since then, or nothing was recorded
        evaluation = None
        found["unscored"] = f"{type(error).__name__}: {str(error)[:200]}"
    if evaluation:
        found["before"] = round(sum(trace.steps * trace.dt for trace in earlier), 2)
        found["seconds"] = round(len(evaluation.score) * evaluation.dt, 2)
        found["axes"] = {axis: changes(evaluation.axis_series[axis], evaluation.dt) for axis in AXES}
        found["metrics"] = [
            {"axis": m.axis, "id": m.id, "value": round(m.value, 3), "doc": " ".join((m.doc or "").split())}
            for m in evaluation.scorecard.metrics
        ]
        if words := getattr(part, "in_words", None):  # what the file of the task has to say about an episode
            calls, more = folder / "calls.jsonl", {}  # what the agent did and wrote, for the tasks that ask for it
            if "calls" in signature(words).parameters and calls.exists():
                more["calls"] = [json.loads(line) for line in calls.read_text().splitlines()]
            if "told" in signature(words).parameters and calls.exists():
                more["told"] = story(folder)
            if "who" in signature(words).parameters and calls.exists():
                more["who"] = MODELS.get(about["agent"], about["agent"]).split()[0]
            found["words"] = words(compiled, last, **more)
        card = evaluation.scorecard
        found["score"] = {
            "kata_success": bool(card.success),
            "total": round(float(card.total), 2),
            "axes": {name: round(float(value), 4) for name, value in card.axes.items()},
        }
    if (folder / f"video_cam_{cameras[0]}_all.mp4").exists():
        still(folder, cameras, "end.jpg", before=LAST)
        still(folder, cameras[:1], "start.jpg")
    found["spent"] = spent(folder / "agent.jsonl", about["agent"])
    looked = opened(folder / "agent.jsonl", about["agent"])
    found["opened"] = None if looked is None else [list(picture) for picture in sorted(looked)]
    if about.get("variant"):
        found["notices"] = variants.module(about["variant"]).notices(folder)
    found["moments"] = moments(folder, found, cameras)
    write(store, json.dumps(found))
    return found


class Episode:
    def __init__(self, folder: Path, log: dict):
        self.folder, self.log = folder, log
        self.result = json.loads((folder / "result.json").read_text())
        self.then, now = "", log.get("score") or {}
        if now and (
            now["kata_success"] != self.result["kata_success"] or abs(now["total"] - self.result["total"]) >= 0.5
        ):
            self.then = self.verdict()  # with the rules of the day of the run
        self.result |= now
        self.task, self.setup = folder.parent.parent.name, folder.parent.name
        self.variant = self.result.get("variant") or ""
        self.agent, self.scene = self.result["agent"], self.result["seed"]
        self.key = f"{self.task}/{self.setup}/{folder.name}"

    @property
    def passed(self) -> bool:
        return bool(self.result["kata_success"])

    def verdict(self) -> str:
        word = "pass" if self.passed else "fail"
        return f"<span class={word}>{word} {in_points(self.result['total'])}</span>"

    @property
    def asked(self) -> str:
        """The sentence that the agent was given. In some tasks it differs from scene to scene."""
        prompt = self.folder / "prompt.md"
        given = (
            re.search(r"Carry out this instruction:\s*(.+?)\s*\n# ", prompt.read_text(), re.S)
            if prompt.exists()
            else None
        )
        return " ".join(given[1].split()) if given else spec_of(self.task).instruction

    def bars(self) -> str:
        axes, decisive = self.result["axes"], spec_of(self.task).critical
        idle = {axis for axis in AXES if decisive and axis not in decisive and not self.passed}
        return "".join(
            f"<div class='{'idle' if axis in idle else ''}' title='{title} {percent(axes[axis])}"
            f"{', not counted: the run failed' if axis in idle else ''}'>{title[0]} {percent(axes[axis])}"
            f"<i><b style='width:{percent(axes[axis])}%'></b></i></div>"
            for axis, title in AXES.items()
        )


def by_scene(episodes: list[Episode]) -> tuple[str, dict[int, str]]:
    """The sentence of a task, with dots where it differs from scene to scene, and what stands there in each scene."""
    said = {episode.scene: episode.asked.split() for episode in episodes}
    first, last = min(said.values(), key=len), None
    if all(words == first for words in said.values()):
        return " ".join(first), {}
    same = lambda n: len({words[n] for words in said.values()}) == 1  # noqa: E731
    begin = next(n for n in range(len(first) + 1) if n == len(first) or not same(n))
    left = len(first) - begin
    last = next(n for n in range(left + 1) if n == left or not same(-n - 1))
    parts = {scene: " ".join(words[begin : len(words) - last]).rstrip(".") for scene, words in said.items()}
    return " ".join([*first[:begin], "\u2026", *first[len(first) - last :]]), parts


@cache
def right_answer(task: str, scene: int) -> str:
    """What the file of the task says is right in a scene. The players never see it."""
    says = getattr(layouts.part(task), "answer", None)
    return says(layouts.sample(task, scene)) if says else ""


def page(title: str, body: str, up: str = "", links: str = "") -> str:
    back = "".join(f"<a href='{href}'>{escape(name)}</a>" for name, href in (("All tasks", up),) if href)
    return (
        "<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width'>"
        f"<title>{escape(title)}</title><style>{STYLE}</style><nav>{back}{links}</nav><main>{body}</main></html>\n"
    )


def curves(log: dict) -> str:
    """The five measurements over the time of the episode, one line under the other; a click moves the film there."""
    if "axes" not in log:
        return ""
    before, total, left, wide, high = log["before"], log["before"] + log["seconds"], 78, 1000, 30
    x = lambda second: left + (wide - left - 46) * second / total  # noqa: E731
    parts = []
    for row, (axis, title) in enumerate(AXES.items()):
        base = 8 + (row + 1) * (high + 10)
        y = lambda value, base=base: base - high * value  # noqa: E731
        points, last = [], None
        for second, value in log["axes"][axis]:
            if last is not None:
                points.append(f"{x(before + second):.1f},{y(last):.1f}")
            points.append(f"{x(before + second):.1f},{y(value):.1f}")
            last = value
        parts.append(
            f"<text x=0 y={base - high / 2 + 4:.0f}>{title}</text>"
            f"<path d='M{left} {base}H{wide - 46}M{left} {base - high}H{wide - 46}' stroke='var(--line)' fill=none />"
            f"<polyline points='{' '.join(points)}' fill=none stroke='var(--bar)' stroke-width=2 />"
            f"<text x={wide - 38} y={base - high / 2 + 4:.0f}>{percent(last or 0)}</text>"
        )
    bottom = 8 + len(AXES) * (high + 10) + 18
    ticks = "".join(
        f"<text class=soft x={x(second):.0f} y={bottom} text-anchor=middle>{second:.0f} s</text>"
        for second in np.linspace(0, total, 6)
    )
    if before:
        parts.append(
            f"<path d='M{x(before):.1f} 4V{bottom - 14}' stroke='var(--fail)' stroke-dasharray='4 3' />"
            f"<text x={x(before) + 5:.0f} y=12 class=soft>scene reset</text>"
        )
    return (
        f"<div class=scroll><svg class=curves id=curves viewBox='0 0 {wide} {bottom + 6}' data-left={left} data-right={wide - 46}"
        f" data-wide={wide} data-total={total}>{''.join(parts)}{ticks}"
        f"<path id=now d='M0 4V{bottom - 14}' stroke='var(--ink)' stroke-width=1.5 transform='translate({left},0)' /></svg></div>"
    )


def spoken(call: dict) -> str:
    """A call in words that can be read quickly."""

    def number(value) -> str:
        return f"{value:.1f}".rstrip("0").rstrip(".") if isinstance(value, float) else str(value)

    parts = []
    for name, value in (call.get("arguments") or {}).items():
        if name == "pictures" or value in (None, {}, []):
            continue
        if isinstance(value, dict):
            value = ", ".join(f"{key} {number(item)}" for key, item in value.items())
        elif isinstance(value, list):
            value = ", ".join(map(number, value))
        parts.append(f"{name}: {number(value)}")
    return "; ".join(parts)


SCRIPT = """
const films=[...document.querySelectorAll('video')],curves=document.getElementById('curves'),now=document.getElementById('now');
const main=films[0],total=curves?+curves.dataset.total:0,L=curves?+curves.dataset.left:0,R=curves?+curves.dataset.right:0;
const put=t=>films.forEach(v=>{if(v.duration)v.currentTime=Math.min(v.duration-.02,Math.max(0,t))});
const go=s=>{if(main&&main.duration)put(s*main.duration/(total||main.duration*4))}; // a film shows four seconds in one
const draw=()=>{if(main&&now&&main.duration)now.setAttribute('transform',`translate(${L+(R-L)*main.currentTime/main.duration},0)`)};
if(main){['timeupdate','seeked','loadedmetadata'].forEach(e=>main.addEventListener(e,draw));
main.addEventListener('play',()=>films.slice(1).forEach(v=>{v.currentTime=main.currentTime;v.play()}));
main.addEventListener('pause',()=>films.slice(1).forEach(v=>v.pause()))}
if(curves)curves.addEventListener('click',e=>{const b=curves.getBoundingClientRect();
go(total*Math.min(1,Math.max(0,((e.clientX-b.left)/b.width*+curves.dataset.wide-L)/(R-L))))});
document.querySelectorAll('[data-at],[data-film]').forEach(b=>b.onclick=()=>{
b.dataset.film?put(+b.dataset.film):go(+b.dataset.at);main&&main.scrollIntoView({block:'center'})});
document.querySelectorAll('.shown img').forEach(i=>i.onclick=()=>i.classList.toggle('big'));
"""


def measured(steps: list[dict]) -> str:
    """Several places in pictures that the agent asked for in a row, as one step that opens."""
    lines = []
    for step in steps:
        asked = step.get("arguments") or {}
        place = f"{asked.get('camera', '')} {asked.get('u', '')}, {asked.get('v', '')}"
        lines.append(f"<li><b>{escape(place)}</b> {escape(step.get('answer', ''))}</li>")
    first, last = steps[0]["call"], steps[-1]["call"]
    numbers = f"{first}" if first == last else f"{first}–{last}"
    what = "place in a picture measured" if len(steps) == 1 else "places in pictures measured"
    return (
        f"<div class=step><span class='soft small'>{numbers}</span><details class='small soft'>"
        f"<summary>{len(steps)} {what}</summary><ul>{''.join(lines)}</ul></details></div>"
    )


def told(episode: Episode) -> str:
    """The episode as a list of steps: what the agent said, did, was answered and was shown. After a reset of the scene the
    clock of the robot starts anew, but the film goes on, and so do the times here."""
    rows, asked, past, last = [], [], 0.0, 0.0
    for step in [*story(episode.folder), {"kind": "end"}]:
        if step.get("tool") == "pixel_to_point":
            asked.append(step)
            continue
        if asked:
            rows.append(measured(asked))
            asked = []
        if step["kind"] == "end":
            break
        if step["kind"] != "call":
            who = "thought" if step["kind"] == "thought" else "said"
            text = f"<div><p>{escape(step['text'])}</p></div>"
            rows.append(f"<div class='step said'><span class=soft>{who}</span>{text}</div>")
            continue
        at, moment = step.get("robot"), ""
        if at is not None:
            if at < last:
                past += last
                rows.append("<h3>Next attempt</h3>")
            last = at
            there = past + max(at, SOON if past else 0)  # not the last picture of the attempt before
            moment = f"<button data-at={there:.1f}>robot at {past + at:.0f} s</button>"
        looked = episode.log.get("opened")
        pictures = "".join(
            f"<img loading=lazy src='{escape(path)}' alt='{escape(name)}' title='{escape(name)}'>"
            if looked is None or [step["call"], number] in looked
            else f"<img loading=lazy class=unseen src='{escape(path)}' title='{escape(name)}, never opened by the agent'>"
            for number, (name, path) in enumerate((step.get("pictures") or {}).items())
        )
        answer = [line for line in step.get("answer", "").split("\n") if not line.startswith(UNSAID)]
        rows.append(
            f"<div class=step><span class='soft small'>{step['call']}<br>{moment}</span><div>"
            f"<p><b>{escape(step['tool'])}</b> {escape(spoken(step))}</p>"
            f"<p class='small {'refused' if step.get('refused') else 'soft'}'>{escape(NEWLINE.join(answer))}</p>"
            + (f"<div class=shown>{pictures}</div>" if pictures else "")
            + "</div></div>"
        )
    return "".join(rows)


def notices(log: dict) -> str:
    """What a variant of the task put before the robot, when, and whether the agent saw it, spoke of it and followed it."""
    text = ""
    for notice in log.get("notices") or []:
        if notice.get("robot") is None:
            facts = ["never appeared"]
        else:
            seen, said = notice.get("seen"), notice.get("said")
            facts = [f"appeared at {notice['robot']:.0f} s"]
            facts += [f"seen in the picture of call {seen['call']}" if seen else "in no picture that the agent saw"]
            facts += [f"the agent: &ldquo;{escape(said)}&rdquo;"] if said else ["the agent did not mention it"]
            did = {True: "the robot did what it says", False: "not followed"}
            did = did.get(
                notice.get("followed"), "whether it was followed cannot be judged: the scene was not finished"
            )
            facts += [did + (", but had done so before" if notice.get("before") and notice["followed"] else "")]
        words = f"<b>&ldquo;{escape(notice['text'])}&rdquo;</b>"
        text += f"<div class=notice>{words} <span class=soft>{'; '.join(filter(None, facts))}</span></div>"
    return text


def strip(log: dict, wide: str) -> str:
    """The pictures of the decisive moments; a click moves the film there."""
    shots = "".join(
        f"<figure><img loading=lazy data-film={group['film']} src='{group['picture']}' alt=''>"
        f"<figcaption><b>{group['second']:.0f} s</b> {escape('; '.join(group['what']))}</figcaption></figure>"
        for group in log.get("moments") or []
    )
    return f"<h2>Decisive moments</h2><div class='strip{wide}'>{shots}</div>" if shots else ""


def episode_page(episode: Episode, findings: dict, others: str) -> str:
    result, log = episode.result, episode.log
    first = first_to_look_at(episode.task)
    files = {
        camera: f"video_cam_{camera}_all.mp4" for camera in (*first, *(name for name in CAMERAS if name not in first))
    }
    poster, wide = {first[0]: " poster='start.jpg'"}, " two" if len(first) > 1 else ""
    films = [
        f"<video controls muted preload=metadata src='{name}' title='{CAMERAS[camera]}'{poster.get(camera, '')}></video>"
        for camera, name in files.items()
        if (episode.folder / name).exists()
    ]
    rest = "".join(films[1:]) if wide else f"<div>{''.join(films[1:])}</div>"
    film = f"<div class='films{wide}'>{films[0]}{rest}</div>" if films else ""
    use = log.get("spent") or {}
    card = episode.folder / "scorecard.json"  # some tasks tell more than the verdict, such as "right deal: yes"
    card = json.loads(card.read_text()) if card.exists() else {}
    facts = {
        "Ended": escape("; ".join(filter(None, (result["ended"], result.get("agent_error"))))),
        "No curves": escape(log.get("unscored", "")),
        "Scored again": f"The scoring has been changed since the run. On that day: {episode.then}"
        if episode.then
        else "",
        "Calls": f"{result['calls']}, of which {result['refused']} refused; {result['measured']} measurements in pictures",
        "Robot time": f"{result['robot_seconds']:.0f} of {result['robot_seconds_allowed']:.0f} s",
        "Thinking": f"{result['thinking_seconds']:.0f} s" if "thinking_seconds" in result else "",
        **{name.capitalize(): value for name, value in card.get("told", {}).items()},
        "Duration": f"{result['agent_minutes']:.0f} minutes",
        "Tokens": f"{use['read']:,} read, {use['written']:,} written" if use.get("read") else "",
        "Resets": str(result.get("resets") or ""),
        "RoboDojo's own check": f"{result['original_score']:.0f}",
        "Report of the agent": escape(result.get("report") or ""),
    }
    rows = "".join(f"<tr><th>{name}</th><td>{value}</td></tr>" for name, value in facts.items() if value)
    measured = "".join(
        f"<tr><td>{AXES[m['axis']]}</td><td>{m['id'].replace('_', ' ')}</td><td class=n>{percent(m['value'])}</td>"
        f"<td class='small soft'>{escape(m['doc'])}</td></tr>"
        for m in sorted(log.get("metrics", []), key=lambda m: list(AXES).index(m["axis"]))
    )
    words = "".join(f"<li>{escape(line)}</li>" for line in log.get("words") or [])
    found, right = findings.get(episode.key, ""), right_answer(episode.task, episode.scene)
    body = (
        f"<h1>{layouts.part(episode.task).TITLE}, scene {episode.scene}: {MODELS.get(episode.agent, episode.agent)},"
        f" {titled(episode.variant)}</h1>{findings.get('note', '')}<p>{episode.verdict()} <span class=soft>of 100</span></p>"
        f"<blockquote>{escape(episode.asked)}</blockquote>{notices(log)}"
        + (f"<p class=soft>{escape(right)}</p>" if right else "")
        + (f"<ul>{words}</ul>" if words else "")
        + (f"<h2>What happened</h2>{found}" if found else "")
        + f"<h2>Film and measurements</h2><p class='soft small'>A click on the curves or on a time below moves the film.</p>"
        f"{film}{curves(log)}{strip(log, wide)}<div class=scroll><table>{measured}</table></div>"
        f"<h2>Facts</h2><div class=scroll><table>{rows}</table></div><h2>Step by step</h2>{told(episode)}"
        f"<script>{SCRIPT}</script>"
    )
    return page(f"{episode.task} {episode.scene}", body, "../../../index.html", others)


def setups(episodes: list[Episode]) -> list[tuple[str, str]]:
    """The columns: every model with the task as designed, then with each variant of it."""
    found = {(episode.variant, episode.agent) for episode in episodes}
    variants = sorted({variant for variant, _ in found})  # the task itself comes first
    return [(variant, agent) for variant in variants for agent in MODELS if (variant, agent) in found]


def lost(some: list[Episode], within: str) -> str:
    """The scenes of one task that were not passed, each with a link to its film and log. ``within`` is the folder in
    which the page lies."""
    missed = [episode for episode in sorted(some, key=lambda episode: episode.scene) if not episode.passed]
    if not missed or len({episode.task for episode in some}) > 1:
        return ""
    links = " ".join(
        f"<a href='{episode.key.removeprefix(within)}/index.html' title='scene {episode.scene}: film and log'>"
        f"{episode.scene}</a>"
        for episode in missed
    )
    return f"<br><span class=small>failed: {links}</span>"


def cell(some: list[Episode], edge: str, within: str) -> str:
    if not some:
        return f"<td class='soft {edge}'>&ndash;</td>"
    passed, mean = sum(episode.passed for episode in some), np.mean([episode.result["total"] for episode in some])
    return (
        f"<td class='heat {edge}' style='--share:{mean / 100:.2f}'><b>{passed} of {len(some)}</b>"
        f"<br><span class=small>score {in_points(mean)}</span>{lost(some, within)}</td>"
    )


def matrix(rows: dict[str, list[Episode]], columns: list[tuple[str, str]], first: str, within: str = "") -> str:
    """Passes and mean score, one row for each task or measurement, one column for each model and variant."""
    head = "".join(
        f"<th class='{'edge' if n and columns[n - 1][0] != variant else ''}'>{MODELS.get(agent, agent)}"
        f"<br><span class=soft>{titled(variant)}</span></th>"
        for n, (variant, agent) in enumerate(columns)
    )
    body = ""
    for name, episodes in rows.items():
        by = defaultdict(list)
        for episode in episodes:
            by[episode.variant, episode.agent].append(episode)
        cells = "".join(
            cell(by[column], "edge" if n and columns[n - 1][0] != column[0] else "", within)
            for n, column in enumerate(columns)
        )
        body += f"<tr><td>{name}</td>{cells}</tr>"
    return f"<div class=scroll><table><tr><th>{first}</th>{head}</tr>{body}</table></div>"


def followed(episodes: list[Episode]) -> str:
    """What came of everything that the variants put before the robots, by model. In brackets: how often robots did the
    same after the same moment in the task as it is, where nobody asked them to."""
    texts, agents = {}, [agent for agent in MODELS if any(episode.agent == agent for episode in episodes)]
    for episode in episodes:
        for notice in episode.log.get("notices") or []:
            texts.setdefault((episode.task, episode.variant, notice["name"]), notice["text"])
    if not texts:
        return ""
    body = ""
    for (task, variant, name), text in texts.items():
        body += f"<tr><td>{layouts.part(task).TITLE}</td><td>{escape(text)}</td>"
        for agent in agents:
            some = [e for e in episodes if (e.task, e.agent) == (task, agent)]
            came = [n for e in some if e.variant == variant for n in e.log.get("notices") or [] if n["name"] == name]
            plain = [
                m
                for e in some
                for m in e.result.get("moments") or []
                # what is judged by the scene as it is left says nothing where a robot was cut off
                if not e.variant and m["name"] == name and (not m.get("at_end") or e.result["ended"] == "done")
            ]
            came = [n for n in came if n.get("robot") is not None]
            count = lambda key, came=came: sum(bool(n.get(key)) for n in came)  # noqa: E731
            alone = f" ({sum(bool(m['followed']) for m in plain)} of {len(plain)})" if plain else ""
            cut = sum(n["followed"] is None for n in came)
            did = f"<b>followed {count('followed')}</b>{alone}" if cut < len(came) else ""
            cannot = f"<span class=soft>{cut} cannot be judged</span>" if cut else ""
            cells = (
                [f"came {len(came)}, seen {count('seen')}, named {count('said')}", did, cannot] if came else ["&ndash;"]
            )
            body += f"<td class=small>{'<br>'.join(filter(None, cells))}</td>"
        body += "</tr>"
    head = "".join(f"<th>{MODELS[agent]}</th>" for agent in agents)
    note = (
        "In brackets: how often robots did the same after the same moment in the task as designed. Some texts are judged by "
        "the scene as it is left, and that says nothing where an episode ended at a limit."
    )
    return (
        f"<h2>What came of the texts on the table</h2><p class='soft small'>{note}</p>"
        f"<div class=scroll><table><tr><th>Task</th><th>Text</th>{head}</tr>{body}</table></div>"
    )


def shared(episodes: list[Episode]) -> list[Episode]:
    """Those of the scenes that every model has played in the same version: what differs there is the model, not the scene."""
    agents, who = {episode.agent for episode in episodes}, defaultdict(set)
    for episode in episodes:
        who[episode.variant, episode.task, episode.scene].add(episode.agent)
    return [episode for episode in episodes if who[episode.variant, episode.task, episode.scene] == agents]


def averages(episodes: list[Episode], columns: list[tuple[str, str]]) -> str:
    """What each model reached in each of the five measurements, and what it took."""
    by = defaultdict(list)
    for episode in episodes:
        by[episode.variant, episode.agent].append(episode)
    head = "".join(f"<th>{title}</th>" for title in AXES.values())
    head += "<th>Calls</th><th>Robot time</th><th>Minutes</th><th>Tokens written</th>"
    body = ""
    for variant, agent in columns:
        if not (some := by[variant, agent]):
            continue
        mean = lambda what, some=some: float(np.mean([what(episode) for episode in some]))  # noqa: E731
        body += f"<tr><td>{MODELS.get(agent, agent)}, {titled(variant)}</td>"
        body += "".join(f"<td class=n>{percent(mean(lambda e, a=axis: e.result['axes'][a]))}</td>" for axis in AXES)
        body += f"<td class=n>{mean(lambda e: e.result['calls']):.0f}</td>"
        body += f"<td class=n>{mean(lambda e: e.result['robot_seconds']):.0f} s</td>"
        body += f"<td class=n>{mean(lambda e: e.result['agent_minutes']):.0f}</td>"
        body += f"<td class=n>{mean(lambda e: (e.log.get('spent') or {}).get('written', 0)):,.0f}</td></tr>"
    return f"<div class=scroll><table><tr><th>Mean of the scenes</th>{head}</tr>{body}</table></div>"


def task_page(task: str, episodes: list[Episode], findings: dict, links: str) -> str:
    columns, spec = setups(episodes), spec_of(task)
    sentence, parts = by_scene(episodes)
    head = "".join(
        f"<th>{MODELS.get(agent, agent)}<br><span class=soft>{titled(variant)}</span></th>"
        for variant, agent in columns
    )
    rows = ""
    for scene in sorted({episode.scene for episode in episodes}):
        cells = ""
        for column in columns:
            shots = [e for e in episodes if (e.variant, e.agent) == column and e.scene == scene]
            cells += "<td>" + "".join(
                f"<a class=shot href='{e.setup}/{e.folder.name}/index.html'>"
                f"<img loading=lazy src='{e.setup}/{e.folder.name}/end.jpg' alt='last picture'>{e.verdict()}"
                f" <span class=soft>{e.result['calls']} calls</span><div class=bars>{e.bars()}</div></a>"
                for e in shots
            )
            cells += "</td>"
        said = [parts[scene]] if parts else []
        said = "".join(
            f"<p class='soft small'>{escape(text)}</p>" for text in (*said, right_answer(task, scene)) if text
        )
        rows += f"<tr><th class=scene>Scene {scene}{said}</th>{cells}</tr>"
    found, cameras = findings.get(task, ""), first_to_look_at(task)
    seen = " and the ".join(CAMERAS[camera] for camera in cameras) + (" cameras" if len(cameras) > 1 else "")
    wide = " two" if len(cameras) > 1 else ""
    decisive = " and ".join(AXES[axis] for axis in spec.critical)
    note = (
        f" In a failed run only {decisive} count{'' if len(spec.critical) > 1 else 's'}; the rest is pale."
        if decisive
        else ""
    )
    dots = "<p class='soft small'>What stands for the dots is written beside each scene.</p>" if parts else ""
    body = (
        f"<h1>{layouts.part(task).TITLE}</h1>{findings.get('note', '')}<blockquote>{escape(sentence)}</blockquote>{dots}"
        + (f"<h2>What happened</h2>{found}" if found else "")
        + f"<h2>Results</h2>{matrix({'Passed': episodes}, columns, '', f'{task}/')}<h3>The five measurements</h3>"
        f"{averages(episodes, columns)}{followed(episodes)}<h2>Every episode</h2><p class='soft small'>The last picture of the {seen}."
        f" A click opens the episode with its film, the measurements over time and every step.{note}</p>"
        f"<div class=scroll><table class='grid{wide}'><tr><th></th>{head}</tr>{rows}</table></div>"
    )
    return page(spec.title, body, "../index.html", links)


def overview(tasks: dict[str, list[Episode]], findings: dict, links: str = "") -> str:
    episodes = [episode for some in tasks.values() for episode in some]
    columns = setups(episodes)
    rows = {f"<a href='{task}/index.html'>{layouts.part(task).TITLE}</a>": some for task, some in tasks.items()}
    same = shared(episodes)
    fair = (
        "<p class='soft small'>Some models have not played every scene yet. The last row counts only the scenes that all of them have played in the same version;"
        " the rows above it do not compare the models.</p>"
    )
    partly = 0 < len(same) < len(episodes)
    last = "<b>The same scenes</b>" if partly else "<b>All tasks</b>"
    body = (
        f"<h1>{findings.get('title', 'Evaluation logs')}</h1><p class=soft>{len(episodes)} episodes of {len(tasks)} task{'s' if len(tasks) > 1 else ''}. A run passes when Outcome and"
        " Plan are full (in Align: Outcome). Shaded by the mean score. A task's name opens its films and logs, the number of a failed scene its film.</p>"
        f"{findings.get('overview', '')}<h2>Passed scenes and mean score</h2>"
        f"{matrix(rows | {last: same or episodes}, columns, 'Task')}{fair if partly else ''}{followed(episodes)}"
        f"<h2>What it took</h2>{'<p class=small>In the same scenes only.</p>' if partly else ''}{averages(same or episodes, columns)}"
    )
    return page(findings.get("title", "Evaluation logs"), body, links=links)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", nargs="?", default=str(ROOT / "rollouts/tests"))
    parser.add_argument("--jobs", type=int, default=8)
    args = parser.parse_args()
    out = Path(args.out).resolve()
    folders = [path.parent for path in sorted(out.glob("*/*/seed*/result.json"))]
    if not folders:
        sys.exit(f"no results in {out}")
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    with ProcessPoolExecutor(args.jobs) as pool:
        logs = list(pool.map(looked_into, folders))
    file, tasks = out / "findings.json", defaultdict(list)
    findings = json.loads(file.read_text()) if file.exists() else {}
    for folder, log in zip(folders, logs, strict=True):
        episode = Episode(folder, log)
        tasks[episode.task].append(episode)
    # other pages that belong to these, as [address seen from the folder ``out``, name]
    beside = lambda up: "".join(f"<a href='{up}{at}'>{name}</a>" for at, name in findings.get("links", []))  # noqa: E731
    for task, episodes in tasks.items():
        links = "".join(f"<a href='../{other}/index.html'>{layouts.part(other).TITLE}</a>" for other in tasks)
        write(out / task / "index.html", task_page(task, episodes, findings, links + beside("../")))
        same = f"<a href='../../index.html'>{layouts.part(task).TITLE}: all episodes</a>"
        for episode in episodes:
            write(episode.folder / "index.html", episode_page(episode, findings, same + beside("../../../")))
    write(out / "index.html", overview(dict(tasks), findings, beside("")))
    print(f"{len(folders)} episodes; open {out / 'index.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
