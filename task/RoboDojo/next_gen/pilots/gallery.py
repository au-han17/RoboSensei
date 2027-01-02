"""One page with every recorded execution of the five pilots: ``docs/pilots/review.html``.

    python -m task.RoboDojo.next_gen.pilots.gallery

Open the page in a browser. It plays the head-camera videos that ``report.py`` stored next to it and shows what each
execution does, what the design predicted and what KATA measured. Run ``report.py`` first.
"""

from html import escape
from itertools import groupby
import json
import sys

from kata.scorecard import in_points
from task.RoboDojo.next_gen.pilots import layouts, run
from task.RoboDojo.next_gen.pilots.report import LETTERS, ROOT, verdict

FIRST = (
    "align_blocks_tri_plane",
    "pour_liquid_into_cup_to_level",
    "push_T_two_targets",
    "pack_objects_into_box_knapsack",
)
ORDER = {
    pilot: layouts.part(pilot).TITLE for pilot in sorted(layouts.PILOTS, key=lambda name: (*FIRST, name).index(name))
}
PURPOSE = {  # what the films of a script are there for: the heading over them, and the label at each name
    "good": ("Done well: the intended way, and others that count as equally good", "a script, done well"),
    "detour": (
        "Detours and slips on purpose: they still pass, and most of them cost points",
        "a script, with a detour or slip on purpose",
    ),
    "wrong": ("Wrong on purpose: mistakes that have to fail", "a script, wrong on purpose"),
}
STYLE = """
:root{--bg:#f6f7f8;--card:#fff;--ink:#1c2126;--soft:#5b6670;--line:#dde2e6;--pass:#1b7f4b;--fail:#b3402e;--bar:#3a6ea5}
@media(prefers-color-scheme:dark){:root{--bg:#15181b;--card:#1e2327;--ink:#e6eaed;--soft:#9aa6b0;--line:#323a41;
--pass:#57c08a;--fail:#e98371;--bar:#7aaede}}
*{box-sizing:border-box}html{scroll-padding-top:54px}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
main{max-width:1240px;margin:auto;padding:24px 16px 80px}h1{font-size:26px;margin:0 0 4px}h2{margin:48px 0 6px}
nav{position:sticky;top:0;background:var(--bg);border-bottom:1px solid var(--line);padding:10px 16px;z-index:2}
nav a{margin-right:18px}a{color:var(--bar)}.soft{color:var(--soft)}blockquote{margin:8px 0;padding:10px 14px;
background:var(--card);border-left:4px solid var(--bar)}article{background:var(--card);border:1px solid var(--line);
border-radius:8px;padding:12px 14px;margin:14px 0}h3{margin:30px 0 0;font-size:18px}h4{margin:0;font-size:16px}
h2,h4{overflow-wrap:anywhere}.tag{display:inline-block;font-size:12px;border:1px solid;border-radius:10px;padding:1px 8px;margin-left:8px}
.films{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:12px;margin-top:10px}
video{width:100%;aspect-ratio:4/3;background:#000;border-radius:4px;display:block}.pass{color:var(--pass)}
.fail{color:var(--fail)}.axes{display:flex;gap:8px;font-size:12px;margin-top:4px}.axes div{flex:1}
.axes i{display:block;height:5px;background:var(--line);border-radius:3px;overflow:hidden}
.axes b{display:block;height:100%;background:var(--bar)}label{margin-left:12px}
.wide{grid-column:1/-1}.wide video{aspect-ratio:8/3}
figure{margin:12px 0}figure img{max-width:100%;border-radius:4px}
"""
SCRIPT = """
const speed=document.getElementById('speed'),bar=document.querySelector('nav');
const run=()=>document.querySelectorAll('video').forEach(v=>{v.defaultPlaybackRate=v.playbackRate=+speed.value});
speed.onchange=run;addEventListener('pageshow',run); // a browser brings back the chosen speed, but not that of the films
// A film is fetched when it comes near the part in view. Some browsers stall when hundreds are asked for at once.
const near=new IntersectionObserver(seen=>seen.filter(s=>s.isIntersecting).forEach(({target})=>{
near.unobserve(target);target.preload='metadata'}),{rootMargin:'600px 0px'});
document.querySelectorAll('video').forEach(v=>near.observe(v));
const room=()=>{document.documentElement.style.scrollPaddingTop=bar.offsetHeight+8+'px'};
addEventListener('resize',room);room(); // no heading ends up behind the bar, however many lines it takes
const at=location.hash&&document.getElementById(location.hash.slice(1)),[came]=performance.getEntriesByType('navigation');
if(at&&came&&came.type=='navigate')at.scrollIntoView();
"""


def speeds(offered: tuple[float, ...]) -> str:
    """The box in the bar that sets the speed of all films; ``SCRIPT`` makes it work."""
    options = "".join(f"<option{' selected' if n == 1 else ''}>{n}</option>" for n in offered)
    return f"<label>speed <select id=speed>{options}</select></label>"


def film(pilot: str, shot: dict) -> str:
    video = f"{pilot}/rollouts/{shot['script']}_seed{shot['seed']}.mp4"
    good, designed = verdict(shot["kata_success"]), shot["designed_total"]
    bars = "".join(
        f"<div title='{axis}'>{letter} {in_points(100 * shot['axes'][axis])}"
        f"<i><b style='width:{100 * shot['axes'][axis]:.0f}%'></b></i></div>"
        for axis, letter in LETTERS.items()
    )
    design = "" if designed is None else f", expected {in_points(designed)}"
    differs = designed is not None and abs(designed - shot["total"]) > 5
    text = f"<b class={good}>{good} {in_points(shot['total'])}</b><span class=soft>{design}{' &ne;' if differs else ''}"
    beside = "".join(f" &middot; {name}: {value}" for name, value in shot.get("told", {}).items())
    text += f" &middot; scene {shot['seed']}{beside} &middot; final state alone: {shot['original_score']:.0f}</span>"
    return f"<div{' class=wide' if shot.get('wide') else ''}><video controls muted preload=none src='{video}'></video>{text}<div class=axes>{bars}</div></div>"


def purpose(pilot: str, script: str) -> str:
    """Whether a script does the task well, passes with a detour or a slip, or makes a mistake that has to fail."""
    cases = run.cases_of(pilot)
    case = next((case for case in cases if case.name == script), None)
    if case is None or not case.success:
        return "wrong"
    return "good" if case.equal or case is cases[0] else "detour"


def section(pilot: str) -> str:
    folder = ROOT / "docs/pilots" / pilot
    path, spec = folder / "rollouts/manifest.json", run.compile_pilot(pilot).spec
    shots = json.loads(path.read_text()) if path.exists() else []
    about = {case.name: case.doc for case in run.cases_of(pilot)}
    text = f"<section id={pilot}><h2>{ORDER[pilot]} <span class=soft>{pilot}</span></h2>"
    text += f"<blockquote>{escape(spec.instruction)}</blockquote>"
    links = {"design": f"{pilot}/design.md", "table": f"{pilot}/rollouts.md", "reviews": f"{pilot}/reviews/"}
    text += "<p>" + " &middot; ".join(f"<a href='{link}'>{name}</a>" for name, link in links.items()) + "</p>"
    if picture := getattr(layouts.part(pilot), "PICTURE", None):  # a file beside the design, and what it shows
        text += f"<figure><img src='{pilot}/{picture[0]}' alt=''><figcaption class=soft>{escape(picture[1])}"
        text += "</figcaption></figure>"
    if shows := getattr(layouts.part(pilot), "FILMS_SHOW", ""):
        text += f"<p class=soft>{escape(shows)}</p>"
    text += "<p><b>Scripts play here, not a model.</b> They do the task well or make a mistake on purpose, to see"
    text += " whether the scoring tells the two apart.</p>"
    for kind, (heading, label) in PURPOSE.items():
        meant = [shot for shot in shots if purpose(pilot, shot["script"]) == kind]
        text += f"<h3>{heading}</h3>" if meant else ""
        colour = "fail" if kind == "wrong" else "pass"
        for script, some in groupby(meant, key=lambda shot: shot["script"]):
            films = "".join(film(pilot, shot) for shot in some)
            text += f"<article><h4>{script}<span class='tag {colour}'>{label}</span></h4>"
            text += f"<span class=soft>{escape(about.get(script, ''))}</span><div class=films>{films}</div></article>"
    if missing := [name for name in about if name not in {shot["script"] for shot in shots}]:
        listed = "; ".join(f"<b>{name}</b>: {escape(about[name])}" for name in missing)
        text += f"<p class=soft>Scored on paper only: {listed}</p>"
    return text + "</section>"


def main() -> int:
    shown = [pilot for pilot in ORDER if (ROOT / "docs/pilots" / pilot).is_dir()]  # what is written up there, no more
    links = "".join(f"<a href='#{pilot}'>{ORDER[pilot]}</a>" for pilot in shown)
    intro = "No model plays here: every execution was carried out by a script in Isaac Sim 6.1 and scored by KATA, the"
    intro += " mistakes on purpose. &ldquo;Expected&rdquo; is the score worked out on paper beforehand. The videos run at three"
    intro += " times the real speed. S staging (15%), C care (10%), O outcome (40%), P plan (20%), E economy (15%)."
    intro += " A run that fails gets the points of O and P alone, in align those of O alone, so it stays below every run that"
    intro += " passes. &ldquo;Final state alone&rdquo; is what RoboDojo's own check says, which looks at the last scene only."
    page = f"""<!doctype html><html lang=en><meta charset=utf-8><title>RoboSensei pilots</title>
<meta name=viewport content="width=device-width"><style>{STYLE}</style>
<nav>{links}{speeds((0.33, 1, 2, 4))}</nav>
<main><h1>The five pilots, execution by execution</h1><p class=soft>{intro}</p>
{"".join(map(section, shown))}</main><script>{SCRIPT}</script></html>
"""
    target = ROOT / "docs/pilots/review.html"
    target.write_text(page)
    print(f"{page.count('<video')} videos in {target.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
