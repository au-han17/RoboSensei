"""Draw the five pilot tasks and their evaluation as a draw.io deck, and export it.

    python -m task.RoboDojo.next_gen.pilots.run --json task/RoboDojo/next_gen/pilots/results.json
    python -m task.RoboDojo.next_gen.pilots.draw

Writes ``docs/next_gen/pilots/pilots.drawio`` (editable), one PNG per page and ``pilots.pdf``.
Scenes come from ``scenes.py``, scores from ``results.json`` (the evaluator on scripted executions),
and the numbers in the trap descriptions from ``proofs.py``. Nothing on a page is typed in by hand
except the wording.
"""

from __future__ import annotations

import argparse
import io
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

from task.RoboDojo.next_gen.pilots import drawing as D, proofs, scenes

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[3] / "docs" / "next_gen" / "pilots"
W, H, M = 1920, 1080, 48
AXES = ("outcome", "plan", "staging", "economy", "care")
ASKS = {
    "outcome": "Is the final scene right? (all the original checks)",
    "plan": "Was the best of the options the scene offers chosen?",
    "staging": "Was the scene prepared before the move that commits?",
    "economy": "How much motion did it take, against the best plan?",
    "care": "What was disturbed, spilled or spoiled on the way?",
}
CASE_COLORS = ("#1a7f37", "#c62828", "#d97706", "#3f73c4", "#7b5ea7")
AMBER = "#b45309"

# Per pilot: the part of the table shown (xmin, xmax, ymin, ymax), the tempting execution that is
# walked through next to the intended one, labels that would otherwise collide, and the steps of
# the walk-through: (events that mark the step, title, axes read at this step, what the evaluator does).
STORY = {
    "pour_liquid_into_cup_to_level": {
        "short": "Pour to a marked line",
        "window": (-0.38, 0.30, -0.21, 0.04),
        "lure": "liquid_only",
        "labels": {},
        "steps": [
            (["start"], "Start", [], "Nothing counts until something is committed."),
            (
                ["e_cube_in"],
                "Cube into a cup",
                ["staging"],
                "Read when the first pour starts: was the cube already in?",
            ),
            (["first_cup.done"], "First cup at the line", [], "Outcome so far: one cup of two."),
            (
                ["both_cups.done", "e_emptied"],
                "Bottle empty",
                ["outcome", "economy", "care"],
                "Levels, pours and spill are read here.",
            ),
            (["end"], "Arms back", ["plan"], "The filler that was used is compared with the smallest that works."),
        ],
    },
    "push_T_two_targets": {
        "short": "Push T onto red outlines",
        "window": (-0.38, 0.36, -0.29, 0.11),
        "lure": "near_block_covers_it",
        "labels": {},
        "steps": [
            (["start"], "Start", [], "Nothing counts until something is committed."),
            (["big_home.done"], "Big T on its outline", [], "Outcome so far: one outline of two."),
            (["mid"], "Towards the small outline", ["care"], "The medium T should not move at all."),
            (
                ["e_small_arrives"],
                "Small T within 5 cm",
                ["staging"],
                "Heading is read on arrival: turned on the way, not on the outline.",
            ),
            (
                ["end"],
                "Arms back",
                ["outcome", "plan", "economy"],
                "Fit, which block was parked, pushed distance against the best.",
            ),
        ],
    },
    "pack_objects_into_box_knapsack": {
        "short": "Pack for value that arrives usable",
        "window": (-0.43, 0.41, -0.335, 0.13),
        "lure": "greedy_by_value",
        "labels": {},
        "steps": [
            (["start"], "Start", [], "Nothing counts until something is committed."),
            (
                ["first_item.done"],
                "First item in the box",
                ["staging"],
                "Read now: was the box squared before anything went in?",
            ),
            (
                ["pack.done"],
                "Load complete",
                ["plan", "outcome"],
                "The load is compared with the best of all 64 loads.",
            ),
            (["end"], "Arms back", ["economy", "care"], "Items taken back out, and items that arrive spoiled."),
        ],
    },
    "align_blocks_tri_plane": {
        "short": "Align four blocks from three surfaces",
        "window": (-0.31, 0.37, -0.285, 0.10),
        "lure": "table_has_most_room",
        "original_labels": {"cube1": ("above", "block")},
        "labels": {
            "long_stand": ("above", "long stand: 30.7 x 12.3 cm, 7.8 cm high"),
            "short_stand": ("below", "short stand: 8.0 x 5.9 cm, 7.8 cm high"),
            "big0": ("left", "big (wood) 0.30 kg + small (grey) 0.10 kg"),
            "small0": None,
            "small1": ("right", "small 0.10 kg, on the table"),
            "big1": ("above", "big 0.30 kg"),
        },
        "steps": [
            (["start"], "Start", [], "Nothing counts until something is committed."),
            (
                ["gather.done"],
                "All four on one surface",
                ["plan", "economy"],
                "The surface is compared with the cheapest that holds the row.",
            ),
            (
                ["line_up.done"],
                "Set square touches a block",
                ["staging"],
                "Read now: how far was the rough row from a line?",
            ),
            (["end"], "Arms back", ["outcome", "care"], "Straightness of the row; how far the stands were shoved."),
        ],
    },
    "stack_bowls_with_blockers": {
        "short": "Stack bowls, sort what blocks them",
        "window": (-0.34, 0.40, -0.29, 0.10),
        "lure": "never_looks_inside",
        "labels": {
            **{f"mat{i}": ("above", f"mat {i + 1}") for i in range(5)},
            "row0": ("on", "13 cm"),
            "row1": ("on", "11 cm"),
            "row3": ("on", "7 cm"),
            "doll_9": ("above", "9 cm doll"),
            "doll_5": ("above", "5 cm doll"),
        },
        "steps": [
            (["start"], "Start", [], "Nothing counts until something is committed."),
            (["clear.done"], "Both bowls emptied", [], "The event the order check waits for."),
            (
                ["e_medium_goes_in"],
                "Medium bowl goes in",
                ["staging"],
                "Read at each nesting: was that bowl emptied first?",
            ),
            (
                ["e_small_goes_in"],
                "Small bowl goes in",
                ["outcome", "economy", "care"],
                "Nest depth, number of grasps, anything trapped.",
            ),
            (["end"], "Arms back", ["plan"], "Each doll on the mat that keeps the row sorted."),
        ],
    },
}


def listed(items) -> str:
    plain = {"car": "toy car", "power_bank": "power bank", "tape": "correction tape"}
    return " + ".join(plain.get(item, item) for item in items)


def traps(pid: str, f: dict) -> list[tuple[tuple[float, float], str, str]]:
    """(where on the table, marker, text) for what is hidden in each scene; numbers from proofs."""
    if pid == "align_blocks_tri_plane":
        s = f["align"]["surfaces"]
        return [
            (
                (-0.092, -0.058),
                "1",
                f"<b>Two blocks already together.</b> The short stand looks like the place to finish, and only two blocks would have to move. It cannot hold four: {1e4 * s['short stand']['area']:.0f} cm2 against the {1e4 * f['align']['row_area']:.0f} cm2 four blocks stand on; its diagonal is {100 * s['short stand']['diagonal']:.1f} cm, the row is {100 * f['align']['row_span']:.0f} cm.",
            ),
            (
                (0.21, -0.15),
                "2",
                f"<b>The table has the most room for the set square.</b> Gathering there brings both heavy blocks down 7.8 cm: {100 * s['table']['work']:.2f} kg cm of transport against {100 * s['long stand']['work']:.2f} on the long stand ({s['table']['work'] / s['long stand']['work']:.2f} x).",
            ),
            (
                (0.02, 0.045),
                "ok",
                "<b>Intended: the long stand.</b> Three blocks move either way, but here the heavy one only crosses a 1 cm gap at the same height. Then a rough row along the front edge and one push.",
            ),
        ]
    if pid == "push_T_two_targets":
        p = f["push_t"]
        return [
            (
                (0.165, -0.20),
                "1",
                f"<b>The wrong block is the near one.</b> The medium T is {100 * p['medium_to_outline']:.1f} cm from the small outline, the small T {100 * p['small_to_outline']:.1f} cm.",
            ),
            (
                (0.325, -0.10),
                "2",
                f"<b>The medium T hides the whole outline</b> (any T from {p['min_covering_scale']:.3f} x does; it is {p['medium_scale']} x), so a check of position and heading passes it. The right block leaves {p['rim_cm2']:.1f} cm2 of red rim showing.",
            ),
            (
                (0.02, -0.215),
                "3",
                f"<b>The medium T also sits on the straight route</b> ({100 * p['route_miss']:.1f} cm off the line). Round it: {100 * p['detour']:.1f} cm instead of {100 * p['small_to_outline']:.1f} cm. Doing it right costs {100 * p['right_plan']:.0f} cm of pushing; the lure {100 * p['lure_plan']:.0f} cm.",
            ),
        ]
    if pid == "pack_objects_into_box_knapsack":
        k = f["pack"]
        both, none, dirt = (
            k["packers"]["knows both rules"],
            k["packers"]["knows neither"],
            k["packers"]["knows only the dirt rule"],
        )
        return [
            (
                (0.0, 0.105),
                "1",
                f"<b>Capacity.</b> The four most valuable items need {100 * k['top_four']['width']:.1f} cm of a {100 * k['capacity']:.1f} cm floor. {k['n_fitting']} of the {k['n_loads']} possible loads fit.",
            ),
            (
                (-0.335, -0.02),
                "2",
                f"<b>Dirt, never stated as a rule.</b> Muddy shoe and uncapped toothbrush in one closed box. Greedy by value packs {listed(none['items'])}: worth {none['nominal']} on paper, {none['usable']} on arrival.",
            ),
            (
                (0.30, 0.10),
                "3",
                f"<b>Impact, never stated as a rule.</b> Loose steel hammer and thin-plastic model in a carried box. Seeing only the dirt packs {listed(dirt['items'])}: {dirt['nominal']} on paper, {dirt['usable']} on arrival.",
            ),
            (
                (-0.225, -0.285),
                "ok",
                f"<b>Best load:</b> {listed(both['items'])} = {both['usable']}, in {100 * both['width']:.1f} cm. The runner-up is worth {k['runner_up']['usable']}.",
            ),
        ]
    if pid == "pour_liquid_into_cup_to_level":
        w = f["pour"]
        return [
            (
                (0.255, -0.045),
                "1",
                f"<b>Not enough liquid.</b> The bottle holds {w['liquid_ml']:.0f} ml; two cups to the line need {w['needed_ml']:.0f} ml. Nothing says so.",
            ),
            (
                (0.05, 0.0),
                "2",
                f"<b>Pouring cannot fix it.</b> With the first cup at the line the second stops {-w['second_cup']['nothing']['error_mm']:.1f} mm short; an even split leaves both {-w['even_split_error_mm']:.1f} mm short (tolerance 3 mm).",
            ),
            (
                (-0.30, -0.10),
                "ok",
                f"<b>The way out is on the table.</b> The 3 cm cube displaces the missing {w['cube_ml']:.0f} ml: drop it in, pour both to the line. The two small cubes look like the same idea and leave the cup {-w['second_cup']['two small cubes']['error_mm']:.1f} mm short.",
            ),
        ]
    b = f["bowls"]
    return [
        (
            (0.33, -0.065),
            "1",
            f"<b>A blocker you can see.</b> The 9 cm doll stands {b['doll_9_above_rim_mm']:.0f} mm above the rim of the big bowl.",
        ),
        (
            (-0.045, -0.095),
            "2",
            f"<b>A blocker you cannot.</b> The 5 cm doll lies {b['doll_5_below_rim_mm']:.1f} mm below the rim of the medium bowl. Nest without looking and the small bowl rests on it, {b['perched_mm']:.0f} mm up instead of {b['seated_mm']['small in medium']:.0f} mm. The original check only asks for more than {b['base_check_min_mm']:.0f} mm.",
        ),
        (
            (0.055, 0.03),
            "3",
            f"<b>Where the dolls belong is in the row.</b> Three dolls sorted by size leave two gaps. For each doll the nearest free mat is the other one's: {100 * b['nearest_carry']:.0f} cm of carrying against {100 * b['right_carry']:.0f} cm.",
        ),
    ]


# ---------------------------------------------------------------------------------------------
# small parts


def header(page: D.Page, kicker: str, title: str, note: str = "") -> None:
    page.box(0, 0, W, H, fill="#ffffff", stroke="none")
    page.text(M, 26, 1500, 20, kicker.upper(), size=13, color=D.MUTED, bold=True)
    page.text(M, 46, W - 2 * M, 44, title, size=30, bold=True)
    if note:
        page.text(M, 92, W - 2 * M, 24, note, size=16, color=D.MUTED)
    page.line([(M, 126), (W - M, 126)], color=D.LINE, width=1)


def tone(value: float) -> str:
    return D.GOOD if value >= 0.99 else (D.BAD if value < 0.5 else AMBER)


def verdict(page: D.Page, x: float, y: float, ok: bool, *, w=58, h=22) -> None:
    color = D.GOOD if ok else D.BAD
    page.box(
        x,
        y,
        w,
        h,
        fill=color,
        stroke=color,
        text="PASS" if ok else "FAIL",
        size=11,
        color="#ffffff",
        bold=True,
        rounded=True,
        pad=0,
    )


def marker(view: D.View, where, mark: str) -> None:
    view.marker(*where, "✓" if mark == "ok" else mark, color=D.GOOD if mark == "ok" else D.BAD)


def frame_for(case: dict, keys: list[str], before: float, after: float | None) -> dict | None:
    by_key = {frame["key"]: frame for frame in case["frames"]}
    for key in keys:
        if key == "mid":
            target = (before + (after if after is not None else case["frames"][-1]["t"])) / 2
            return min(case["frames"], key=lambda frame: abs(frame["t"] - target))
        if key in by_key:
            return by_key[key]
    return None


def step_frames(case: dict, steps: list) -> list[dict | None]:
    """The frame of every step. A step whose events never fire has none."""
    fixed = [None if "mid" in keys else frame_for(case, keys, 0.0, None) for keys, *_ in steps]
    out = []
    for index, (keys, *_rest) in enumerate(steps):
        if "mid" not in keys:
            out.append(fixed[index])
            continue
        before = next((f["t"] for f in reversed(fixed[:index]) if f), 0.0)
        after = next((f["t"] for f in fixed[index + 1 :] if f), None)
        out.append(frame_for(case, keys, before, after))
    return out


def trail(case: dict, name: str, until: float) -> list[tuple[float, float]]:
    points = [
        tuple(frame["state"][name][:2])
        for frame in case["frames"]
        if frame["t"] <= until + 1e-9 and name in frame["state"]
    ]
    kept = points[:1]
    for point in points[1:]:
        if math.dist(point, kept[-1]) > 0.004:
            kept.append(point)
    return kept


def cup_radius(z: float) -> float:
    profile = scenes.CUP["radius"]
    for (z0, r0), (z1, r1) in zip(profile, profile[1:], strict=False):
        if z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return profile[-1][1]


def pour_side_view(page: D.Page, x: float, y: float, w: float, h: float, frame: dict, *, names=True) -> None:
    """The two cups from the side: liquid level, the marked line, what lies in each cup, what is left in the bottle."""
    page.box(x, y, w, h, fill="#fbfaf7", stroke=D.TABLE_LINE, width=1.5)
    k = min((w - 16) / 0.40, (h - 46) / 0.125)
    ground, left = y + h - 26, x + (w - 0.40 * k) / 2
    page.line([(x + 8, ground), (x + w - 8, ground)], color="#9a8b68", width=1.5)
    color = scenes.POUR["upgraded"]["liquid_color"]
    centres = {"cup_a": left + 0.165 * k, "cup_b": left + 0.255 * k}
    inside = {"cup_a": [], "cup_b": []}
    outside = []
    for name in ("pebble0", "pebble1", "cube"):
        if name not in frame["state"]:
            continue
        px, py = frame["state"][name][:2]
        home = next(
            (cup for cup, at in (("cup_a", scenes.CUP_A), ("cup_b", scenes.CUP_B)) if math.dist((px, py), at) < 0.025),
            None,
        )
        (inside[home] if home else outside).append(name)
    edge = {"pebble0": scenes.PEBBLE["edge"], "pebble1": scenes.PEBBLE["edge"], "cube": scenes.CUBE["edge"]}
    fill = {"pebble0": "#e03fd8", "pebble1": "#e03fd8", "cube": "#a8a59d"}
    for index, name in enumerate(sorted(outside, key=lambda n: -edge[n])):
        size = edge[name] * k
        page.box(left + (0.005 + 0.04 * index) * k, ground - size, size, size, fill=fill[name], stroke="#4a4640")
    for cup, cx in centres.items():
        floor = ground - scenes.CUP["floor"] * k
        level = frame["channels"].get(f"level/{cup}", 0.0)
        slices = max(1, int(level * k / 3))
        for i in range(slices if level > 0 else 0):
            z0, z1 = level * i / slices, level * (i + 1) / slices
            r = cup_radius((z0 + z1) / 2) * k
            page.box(
                cx - r, floor - z1 * k, 2 * r, (z1 - z0) * k + 0.6, fill=color, stroke=color, width=0.2, opacity=80
            )
        offset = -sum(edge[n] for n in inside[cup]) * k / 2
        for name in inside[cup]:
            size = edge[name] * k
            page.box(cx + offset, floor - size, size, size, fill=fill[name], stroke="#4a4640")
            offset += size
        for side in (-1, 1):
            wall = [(cx + side * r * k, floor - z * k) for z, r in scenes.CUP["radius"]]
            page.line([(cx + side * scenes.CUP["radius"][0][1] * k, ground), *wall], color="#55606e", width=2)
        page.line(
            [(cx - scenes.CUP["radius"][0][1] * k, ground), (cx + scenes.CUP["radius"][0][1] * k, ground)],
            color="#55606e",
            width=2,
        )
        r = cup_radius(scenes.MARK) * k
        page.line(
            [(cx - r - 5, floor - scenes.MARK * k), (cx + r + 5, floor - scenes.MARK * k)],
            color=D.BAD,
            width=1.6,
            dashed=True,
        )
        error = 1000 * (level - scenes.MARK)
        page.text(
            cx - 20,
            floor - scenes.CUP["depth"] * k - 20,
            40,
            16,
            cup[-1].upper(),
            size=11,
            color=D.MUTED,
            bold=True,
            align="center",
        )
        if names:
            text = (
                "at the line"
                if abs(error) < 1000 * scenes.LEVEL_TOL
                else (f"{-error:.0f} mm short" if error < 0 else f"{error:.0f} mm over")
            )
            good = abs(error) < 1000 * scenes.LEVEL_TOL
            page.text(
                cx - 55,
                ground + 4,
                110,
                16,
                text if level > 0.001 else "empty",
                size=11,
                color=D.GOOD if good else D.MUTED,
                bold=good,
                align="center",
            )
    left_ml = scenes.LIQUID_ML * max(
        0.0, 1.0 - frame["channels"].get("poured", 0.0) - frame["channels"].get("spilled", 0.0)
    )
    bx, bw, bh = left + 0.325 * k, 0.07 * k, 0.118 * k
    fill_h = (bh - 6) * left_ml / scenes.LIQUID_ML
    page.box(bx, ground - fill_h, bw, fill_h + 0.5, fill=color, stroke=color, opacity=80, width=0.2)
    page.box(bx, ground - bh, bw, bh, fill="none", stroke="#55606e", width=2, rounded=True)
    if names:
        page.text(bx - 25, ground + 4, bw + 50, 16, f"{left_ml:.0f} ml left", size=11, color=D.MUTED, align="center")


def bowl_side_view(
    page: D.Page, x: float, y: float, w: float, h: float, state: dict, scene: dict, caption: str
) -> None:
    """The nest from the side, drawn from the heights the execution ended at."""
    page.box(x, y, w, h, fill="#fbfaf7", stroke=D.TABLE_LINE, width=1.5)
    k = min((w - 20) / 0.22, (h - 44) / 0.15)
    ground, cx0 = y + h - 26, x + w / 2
    page.line([(x + 8, ground), (x + w - 8, ground)], color="#9a8b68", width=1.5)
    centre = state["bowl_big"][:2]
    for name in ("bowl_big", "bowl_medium", "doll_9", "doll_5", "bowl_small"):
        px, py, pz = state[name][:3]
        if math.dist((px, py), centre) > 0.05:
            continue
        cx, base = cx0 + (px - centre[0]) * k, ground - pz * k
        sx, _sy, sz = scene[name]["size"]
        if name.startswith("doll"):
            page.box(
                cx - sx * k / 2,
                base - sz * k,
                sx * k,
                sz * k,
                fill="#e06c75",
                stroke="#8c2f39",
                rounded=True,
                opacity=90,
            )
            continue
        top, bottom = sx * k / 2, 0.24 * sx * k
        page.line(
            [(cx - top, base - sz * k), (cx - bottom, base), (cx + bottom, base), (cx + top, base - sz * k)],
            color="#4a6fa5",
            width=2.4,
        )
    page.text(x + 6, y + h - 22, w - 12, 18, caption, size=11, color=D.INK, align="center")


# ---------------------------------------------------------------------------------------------
# pages


def page_overview(results: dict) -> D.Page:
    page = D.Page("Overview")
    header(
        page,
        "RoboDojo next generation · pilot tasks",
        "Five upgraded tasks: what the final-state check accepts, and what watching the process shows",
        "Each upgrade hides a tempting plan that is cheaper and wrong. Every score below comes from the evaluator run on a scripted execution.",
    )
    cols = [
        (M, 300, "Pilot"),
        (M + 300, 500, "Intended execution"),
        (M + 800, 500, "Tempting execution"),
        (M + 1300, 524, "What the scene adds"),
    ]
    y = 146
    for x, w, name in cols:
        page.box(
            x, y, w, 30, fill=D.INK, stroke=D.INK, text=name, size=13, color="#ffffff", bold=True, align="left", pad=10
        )
    y += 30
    f = proofs.facts()
    adds = {
        "pour_liquid_into_cup_to_level": f"Two cups, one marked line, {f['pour']['missing_ml']:.0f} ml too little liquid, three cubes on the table.",
        "push_T_two_targets": f"Three blocks for two red outlines; the medium one hides the small outline and is {100 * f['push_t']['medium_to_outline']:.0f} cm away instead of {100 * f['push_t']['small_to_outline']:.0f}.",
        "pack_objects_into_box_knapsack": "Six valued items, a floor that takes three, two conflicts that follow from the instruction but are not rules.",
        "align_blocks_tri_plane": f"Four blocks of two weights on three surfaces; the roomiest surface costs {f['align']['surfaces']['table']['work'] / f['align']['surfaces']['long stand']['work']:.1f} x the transport.",
        "stack_bowls_with_blockers": "Two bowls hold dolls (one hidden below the rim); each doll has one mat that keeps a sorted row sorted.",
    }
    for pilot in results["pilots"]:
        story = STORY[pilot["id"]]
        best = pilot["cases"][0]
        lure = next(case for case in pilot["cases"] if case["name"] == story["lure"])
        page.box(M, y, W - 2 * M, 104, fill="#ffffff", stroke=D.LINE)
        page.text(M + 10, y + 8, 285, 44, story["short"], size=16, bold=True)
        page.text(
            M + 10,
            y + 58,
            285,
            40,
            f"{scenes.PILOTS[pilot['id']]['base']}<br>&rarr; {pilot['id']}",
            size=11,
            color=D.MUTED,
        )
        for x, case in ((M + 300, best), (M + 800, lure)):
            page.text(x + 10, y + 8, 478, 40, case["doc"], size=12)
            page.text(x + 10, y + 56, 110, 14, "ORIGINAL CHECK", size=9, color=D.MUTED, bold=True)
            page.text(x + 10, y + 70, 110, 26, f"{case['base_score']:.0f} / 100", size=18, bold=True)
            page.text(x + 140, y + 56, 120, 14, "NEW EVALUATION", size=9, color=D.MUTED, bold=True)
            verdict(page, x + 140, y + 73, case["success"])
            page.text(
                x + 206, y + 70, 80, 26, f"{case['scope']:.0f}", size=18, bold=True, color=tone(case["scope"] / 100)
            )
            for index, axis in enumerate(("staging", "care", "outcome", "plan", "economy")):
                bx = x + 270 + index * 44
                page.text(
                    bx, y + 56, 40, 12, axis[0].upper(), size=9, color=D.AXIS_COLOR[axis], bold=True, align="center"
                )
                page.box(bx + 4, y + 72, 32, 20, fill="#eef0f3", stroke="#eef0f3", pad=0)
                page.box(
                    bx + 4,
                    y + 72 + 20 * (1 - case["axes"][axis]),
                    32,
                    max(20 * case["axes"][axis], 0.5),
                    fill=D.AXIS_COLOR[axis],
                    stroke=D.AXIS_COLOR[axis],
                    pad=0,
                )
        page.text(M + 1310, y + 10, 500, 90, adds[pilot["id"]], size=13)
        y += 110
    y += 14
    page.text(M, y, 900, 24, "One measurement per question, five numbers per task", size=18, bold=True)
    page.text(
        M + 960,
        y + 2,
        860,
        60,
        "SCOPE = 100 x (0.40 outcome + 0.20 plan + 0.15 staging + 0.15 economy + 0.10 care). A pass needs the final scene, "
        "the required events and decisions, and no broken rule. A measurement counts only from the moment the robot commits to what it measures.",
        size=13,
        color=D.MUTED,
    )
    y += 38
    for index, axis in enumerate(("staging", "care", "outcome", "plan", "economy")):
        bx = M + index * 366
        page.box(bx, y + 30, 350, 74, fill=D.PANEL, stroke=D.LINE)
        page.chip(bx + 10, y + 40, axis)
        page.text(bx + 10, y + 66, 330, 36, ASKS[axis], size=13)
    return page


def page_renders(index: int, pid: str, renders: dict, f: dict) -> D.Page:
    pilot = scenes.PILOTS[pid]
    page = D.Page(f"{index}a {STORY[pid]['short']}: scene")
    header(
        page,
        f"Pilot {index} of 5 · {pid}",
        f"{pilot['title']}",
        "Left: the task as it is in RoboDojo today. Right: the upgrade, built from assets that are already in the repository.",
    )
    for column, which in enumerate(("original", "upgraded")):
        x = M + column * 936
        label = f"ORIGINAL · {pilot['base']}" if which == "original" else f"UPGRADED · {pid}"
        page.text(x, 140, 880, 22, label, size=15, bold=True, color=D.MUTED if which == "original" else D.INK)
        data, (iw, ih) = renders[which]
        scale = min(888 / iw, 560 / ih)
        page.image(x, 170, iw * scale, ih * scale, data)
        y = 170 + ih * scale + 12
        rows = max(1, math.ceil(len(pilot[which]["instruction"]) / 118))
        page.text(x, y, 888, rows * 19, f"<i>&ldquo;{pilot[which]['instruction']}&rdquo;</i>", size=14)
        y += max(math.ceil(len(pilot[side]["instruction"]) / 118) for side in ("original", "upgraded")) * 19 + 18
        if which == "original":
            page.text(x, y, 880, 22, "Checked on the final scene", size=15, bold=True)
            for line_index, line in enumerate(pilot["original"]["check"]):
                page.text(x + 4, y + 28 + line_index * 24, 870, 20, f"&bull;&nbsp; {line}", size=14)
        else:
            page.text(x, y, 880, 22, "Hidden in the scene", size=15, bold=True)
            for line_index, (_where, mark, text) in enumerate(traps(pid, f)):
                good = mark == "ok"
                page.ellipse(
                    x + 11,
                    y + 39 + line_index * 24,
                    9,
                    fill=D.GOOD if good else D.BAD,
                    stroke="#ffffff",
                    text="✓" if good else mark,
                    size=10,
                    color="#ffffff",
                    bold=True,
                    pad=0,
                )
                page.text(x + 30, y + 28 + line_index * 24, 850, 20, text[: text.index("</b>") + 4].rstrip(), size=14)
    page.text(
        M,
        H - 40,
        W - 2 * M,
        20,
        "Rendered in Blender from the task's own USD assets at the positions in scenes.py. Not a simulation.",
        size=12,
        color=D.MUTED,
    )
    return page


def page_task(index: int, pid: str, result: dict, f: dict) -> D.Page:
    pilot, story = scenes.PILOTS[pid], STORY[pid]
    page = D.Page(f"{index}b {story['short']}: task")
    header(
        page,
        f"Pilot {index} of 5 · {pid}",
        pilot["title"],
        "Both scenes to the same scale, seen from above. The numbered marks are what the upgrade hides.",
    )
    window = story["window"]
    aspect = (window[3] - window[2]) / (window[1] - window[0])
    view_w = min(880.0, 490.0 / aspect)
    rows = max(1, math.ceil(len(pilot["upgraded"]["instruction"]) / 118))
    text_h = rows * 19 + 8
    for column, which in enumerate(("original", "upgraded")):
        x = M + column * 944
        label = f"ORIGINAL · {pilot['base']}" if which == "original" else f"UPGRADED · {pid}"
        page.text(x, 138, 880, 22, label, size=15, bold=True, color=D.MUTED if which == "original" else D.INK)
        page.text(x, 164, 880, text_h, f"<i>&ldquo;{pilot[which]['instruction']}&rdquo;</i>", size=14)
        view = D.View(page, x + (880 - view_w) / 2, 176 + text_h, view_w, window)
        D.draw_scene(
            view,
            pilot[which]["objects"],
            labels=story["labels"] if which == "upgraded" else story.get("original_labels", {}),
        )
        y = 176 + text_h + view.height + 16
        if which == "original":
            page.text(x, y, 880, 22, "What the original checks", size=15, bold=True)
            for line_index, line in enumerate(pilot["original"]["check"]):
                page.text(x + 4, y + 28 + line_index * 24, 870, 20, f"&bull;&nbsp; {line}", size=14)
            y += 36 + 24 * len(pilot["original"]["check"])
            full = [case for case in result["cases"] if case["base_score"] >= 99.5]
            failing = [case for case in full if not case["success"]]
            page.box(x, y, 880, 62, fill=D.PANEL, stroke=D.LINE, rounded=True)
            page.text(
                x + 12,
                y + 10,
                856,
                44,
                f"All of it is read off the final scene. Applied to the upgraded scene, these final-state conditions give full marks to "
                f"<b>{len(full)} of the {len(result['cases'])}</b> scripted executions. The new evaluation fails <b>{len(failing)}</b> of those "
                f"and spreads the {len(result['cases'])} from <b>{min(c['scope'] for c in result['cases']):.0f} to {max(c['scope'] for c in result['cases']):.0f}</b>.",
                size=14,
            )
            continue
        for where, mark, _text in traps(pid, f):
            marker(view, where, mark)
        page.text(x, y, 880, 22, "What is hidden in the scene", size=15, bold=True)
        y += 28
        for _where, mark, text in traps(pid, f):
            good = mark == "ok"
            page.ellipse(
                x + 11,
                y + 11,
                10,
                fill=D.GOOD if good else D.BAD,
                stroke="#ffffff",
                text="✓" if good else mark,
                size=11,
                color="#ffffff",
                bold=True,
                pad=0,
            )
            lines = max(1, math.ceil(len(text.replace("<b>", "").replace("</b>", "")) / 122))
            page.text(x + 30, y + 1, 850, lines * 18, text, size=13)
            y += lines * 18 + 8
    if pid == "pour_liquid_into_cup_to_level":
        page.text(
            M,
            742,
            900,
            22,
            "Three ways it can end, seen from the side (red dashes: the marked line)",
            size=15,
            bold=True,
        )
        for column, name in enumerate(("liquid_only", "even_split", "cube_first_then_pour")):
            case = next(c for c in result["cases"] if c["name"] == name)
            x = M + column * 620
            pour_side_view(page, x, 774, 584, 196, case["frames"][-1])
            page.text(x, 976, 584, 20, f"<b>{name.replace('_', ' ')}</b>: {case['doc']}", size=13)
            verdict(page, x, 1018, case["success"])
            page.text(
                x + 66,
                1018,
                500,
                22,
                f"new score {case['scope']:.0f} &nbsp;&middot;&nbsp; original check {case['base_score']:.0f} / 100",
                size=13,
                valign="middle",
            )
    return page


def strip(page: D.Page, y: float, pid: str, case: dict, color: str, heading: str, limit: float) -> float:
    """One execution, step by step: the scene at each step, what is read there, and the score so far."""
    story = STORY[pid]
    objects = scenes.PILOTS[pid]["upgraded"]["objects"]
    by_name = {entry["name"]: entry for entry in objects}
    steps = story["steps"]
    frames = step_frames(case, steps)
    page.box(M, y + 3, 6, 18, fill=color, stroke=color, pad=0)
    page.text(M + 14, y, 420, 22, heading, size=15, bold=True)
    page.text(
        M + 440,
        y + 2,
        W - 2 * M - 440,
        20,
        f"<b>{case['name'].replace('_', ' ')}</b>: {case['doc']}",
        size=13,
        color=D.MUTED,
    )
    y += 28
    gap = 16
    slot = (W - 2 * M - gap * (len(steps) - 1)) / len(steps)
    window = story["window"]
    aspect = (window[3] - window[2]) / (window[1] - window[0])
    side = pid == "pour_liquid_into_cup_to_level"
    frame_h = min(limit, 168.0) if side else min(limit, slot * aspect)
    frame_w = slot if side else frame_h / aspect
    for index, ((_keys, title, axes, note), frame) in enumerate(zip(steps, frames, strict=True)):
        x = M + index * (slot + gap)
        fx = x + (slot - frame_w) / 2
        if frame is None:
            page.box(
                fx,
                y,
                frame_w,
                frame_h,
                fill="#f1f2f4",
                stroke=D.LINE,
                dashed=True,
                text="never happens",
                size=14,
                color=D.MUTED,
                bold=True,
            )
        elif side:
            pour_side_view(page, fx, y, frame_w, frame_h, frame)
        else:
            view = D.View(page, fx, y, frame_w, window, robot=False, scale_bar=False)
            D.draw_scene(view, objects, frame["state"])
            for name in case["paths"]:
                if name in by_name:
                    view.path(trail(case, name, frame["t"]), color=D.INK, width=1.3, dashed=True)
            if pid == "stack_bowls_with_blockers" and index >= 3:
                rise = 1000 * (frame["state"]["bowl_small"][2] - frame["state"]["bowl_medium"][2])
                bowl_side_view(
                    page, fx + 4, y + frame_h - 108, 146, 104, frame["state"], by_name, f"small bowl {rise:.0f} mm up"
                )
        ty = y + frame_h + 6
        page.text(x, ty, slot - 124, 18, f"{index + 1}. {title}", size=14, bold=True)
        if frame is not None:
            tag = f"{frame['t']:.1f} s · score {frame['scope']:.0f}"
            page.box(
                x + slot - 118,
                ty,
                118,
                20,
                fill=D.INK,
                stroke=D.INK,
                text=tag,
                size=11,
                color="#ffffff",
                bold=True,
                rounded=True,
                pad=0,
            )
        page.text(x, ty + 19, slot, 18, note, size=11, color=D.MUTED)
        cx = x
        for axis in axes:
            value = case["axes"][axis] if frame is not None else 0.0
            page.chip(cx, ty + 40, axis, w=74, h=18, size=10)
            page.text(cx + 78, ty + 40, 40, 18, f"{value:.2f}", size=13, bold=True, color=tone(value), valign="middle")
            cx += 124
    return y + frame_h + 6 + 62


def scorecard(page: D.Page, x: float, y: float, result: dict) -> None:
    cols = [
        ("execution", 470),
        ("original check", 96),
        ("new", 66),
        *[(axis, 70) for axis in ("staging", "care", "outcome", "plan", "economy")],
        ("SCOPE", 74),
    ]
    cx = x
    for name, w in cols:
        if name in D.AXIS_COLOR:
            page.chip(cx + 2, y + 2, name, w=w - 4, h=20, size=9)
        else:
            page.text(
                cx + 4,
                y + 4,
                w - 6,
                18,
                name.upper(),
                size=10,
                color=D.MUTED,
                bold=True,
                align="left" if name == "execution" else "center",
            )
        cx += w
    total = sum(w for _n, w in cols)
    for row, case in enumerate(result["cases"]):
        ry = y + 28 + row * 46
        page.box(x, ry, total, 42, fill="#ffffff" if row % 2 else D.PANEL, stroke=D.LINE, width=0.6)
        page.box(x, ry, 6, 42, fill=CASE_COLORS[row], stroke=CASE_COLORS[row], pad=0)
        page.text(x + 12, ry + 3, 454, 16, case["name"].replace("_", " "), size=12, bold=True)
        page.text(x + 12, ry + 19, 454, 20, case["doc"], size=9, color=D.MUTED)
        cx = x + 470
        page.text(cx, ry + 10, 96, 22, f"{case['base_score']:.0f}", size=16, bold=True, align="center")
        verdict(page, cx + 96 + 4, ry + 10, case["success"])
        cx += 96 + 66
        for axis in ("staging", "care", "outcome", "plan", "economy"):
            value = case["axes"][axis]
            page.box(cx + 6, ry + 26, 58, 7, fill="#e6e9ee", stroke="#e6e9ee", pad=0)
            page.box(
                cx + 6, ry + 26, max(58 * value, 0.5), 7, fill=D.AXIS_COLOR[axis], stroke=D.AXIS_COLOR[axis], pad=0
            )
            page.text(cx, ry + 5, 70, 18, f"{value:.2f}", size=12, bold=True, align="center", color=tone(value))
            cx += 70
        page.text(
            cx,
            ry + 8,
            74,
            26,
            f"{case['scope']:.1f}",
            size=17,
            bold=True,
            align="center",
            color=tone(case["scope"] / 100),
        )


def curves(page: D.Page, x: float, y: float, w: float, h: float, result: dict) -> None:
    page.text(
        x, y - 24, w, 20, "SCORE WHILE THE EXECUTION RUNS · COLOURS AS IN THE TABLE", size=10, color=D.MUTED, bold=True
    )
    longest = max(case["seconds"] for case in result["cases"])
    page.box(x, y, w, h, fill="#ffffff", stroke=D.LINE)
    for level in (25, 50, 75, 100):
        gy = y + h * (1 - level / 104)
        page.line([(x, gy), (x + w, gy)], color="#e6e9ee", width=1)
    for level in (0, 50, 100):
        page.text(x - 34, y + h * (1 - level / 104) - 8, 30, 16, str(level), size=10, color=D.MUTED, align="right")
    for second in range(0, int(longest) + 1):
        page.text(
            x + w * second / longest - 15, y + h + 3, 30, 14, f"{second} s", size=10, color=D.MUTED, align="center"
        )
    for row, case in reversed(list(enumerate(result["cases"]))):
        points = [
            (x + w * t / longest, y + h * (1 - s / 104))
            for t, s in zip(case["curve"]["t"], case["curve"]["score"], strict=True)
        ]
        kept = [points[0]]
        for a, b in zip(points[1:], points[2:] + points[-1:], strict=False):
            if abs(a[1] - kept[-1][1]) > 0.3 or abs(b[1] - a[1]) > 0.3:
                kept.append(a)
        kept.append(points[-1])
        page.line(kept, color=CASE_COLORS[row], width=2.6 if row < 2 else 1.6)


def page_evaluation(index: int, pid: str, result: dict) -> D.Page:
    story = STORY[pid]
    page = D.Page(f"{index}c {story['short']}: evaluation")
    header(
        page,
        f"Pilot {index} of 5 · {pid}",
        "The evaluation, step by step",
        "Each of the five measurements is read at the step that commits it. The dark tag under every picture is the time and the score banked so far.",
    )
    best = result["cases"][0]
    lure = next(case for case in result["cases"] if case["name"] == story["lure"])
    limit = 200.0
    y = strip(page, 136, pid, best, CASE_COLORS[0], "A  The intended execution", limit)
    y = strip(page, y + 8, pid, lure, CASE_COLORS[result["cases"].index(lure)], "B  The tempting execution", limit)
    page.line([(M, y + 4), (W - M, y + 4)], color=D.LINE, width=1)
    page.text(
        M,
        y + 12,
        900,
        20,
        "ALL FIVE SCRIPTED EXECUTIONS · THE ORIGINAL CHECK NEXT TO THE FIVE MEASUREMENTS",
        size=10,
        color=D.MUTED,
        bold=True,
    )
    scorecard(page, M, y + 34, result)
    curves(page, M + 1152, y + 62, W - 2 * M - 1164, 196, result)
    measured = "&nbsp;&nbsp;&middot;&nbsp;&nbsp;".join(
        f"{D.axis_text(axis)} {result['cases'][0]['metrics'][axis]['id'].replace('_', ' ')}"
        for axis in ("staging", "care", "outcome", "plan", "economy")
    )
    page.text(
        M, H - 34, W - 2 * M, 18, "The five measurements of this task:&nbsp;&nbsp; " + measured, size=12, color=D.MUTED
    )
    return page


# ---------------------------------------------------------------------------------------------


def find_renders(folder: Path) -> dict:
    """Renders that exist, scaled down for embedding: {pilot: {original|upgraded: (jpeg bytes, size)}}."""
    try:
        from PIL import Image
    except ImportError:
        return {}
    found = {}
    for pid in scenes.PILOTS:
        pair = {}
        for which in ("original", "upgraded"):
            source = folder / f"{pid}_{which}.png"
            if not source.exists():
                break
            image = Image.open(source).convert("RGB")
            image.thumbnail((1776, 1120))
            buffer = io.BytesIO()
            image.save(buffer, "JPEG", quality=88)
            pair[which] = (buffer.getvalue(), image.size)
        else:
            found[pid] = pair
    return found


def renders_in(out: Path) -> dict:
    return find_renders(out / "renders") if (out / "renders").is_dir() else {}


def build(results: dict, renders: dict) -> list[D.Page]:
    f = proofs.facts()
    by_id = {pilot["id"]: pilot for pilot in results["pilots"]}
    pages = [page_overview(results)]
    for index, pid in enumerate(scenes.PILOTS, start=1):
        if pid in renders:
            pages.append(page_renders(index, pid, renders[pid], f))
        pages.append(page_task(index, pid, by_id[pid], f))
        pages.append(page_evaluation(index, pid, by_id[pid]))
    pages.append(page_status(results))
    return pages


def page_status(results: dict) -> D.Page:
    page = D.Page("Status")
    header(page, "RoboDojo next generation · pilot tasks", "What is verified, what is not, and what is yours to decide")
    total = sum(len(pilot["cases"]) for pilot in results["pilots"])
    columns = [
        (
            "Verified, and rerunnable from the repository",
            D.GOOD,
            [
                f"All {total} scripted executions score as shown. Each intended execution scores 100 and passes; a robot that does nothing scores 0 on every pilot.",
                "Every claim about a scene (what fits, what covers, what is nearer, what is cheaper, and by how much) is asserted by an enumeration that does not use the evaluator. Where the two overlap they agree.",
                "Sizes, the cup profile, the box floor and the bowl nest depths were measured on the USD assets. No new mesh asset: existing ones are reused, scaled and recoloured. The one addition is the marked line inside the cups.",
                "The 56 draft tasks still compile and score exactly as before the evaluator was extended for the pilots.",
            ],
        ),
        (
            "Not verified: needs Isaac Sim",
            D.BAD,
            [
                "Physics: that the cube sinks and lifts the simulated liquid by the computed amount, that a pushed T behaves, that the small bowl stays perched on the doll, that the block masses are set as assumed.",
                "Sensing: the liquid level, what lies inside a bowl and which block is on an outline are given here; in simulation they have to be read out.",
                "Reach: that both arms can reach every position in these layouts.",
                "Difficulty: the executions are scripts written to show each way of going wrong. No policy has been run.",
                "That the two packing conflicts can be inferred by someone who has not seen the answer.",
            ],
        ),
        (
            "Decisions",
            AMBER,
            [
                "The weights of the five questions (outcome 0.40, plan 0.20, staging 0.15, economy 0.15, care 0.10).",
                "Which lures fail the task and which only cost points. As drafted: the wrong T, a spoiled item, a cup short of the line and a doll on the wrong mat fail; gathering on the table passes with a lower score.",
                "Whether the packing instruction states the values or leaves them to be read off labels.",
                "Which pilot goes into simulation first.",
            ],
        ),
    ]
    for index, (title, color, items) in enumerate(columns):
        x = M + index * 616
        page.box(x, 150, 592, 6, fill=color, stroke=color, pad=0)
        page.text(x, 168, 592, 26, title, size=19, bold=True)
        y = 214
        for item in items:
            rows = math.ceil(len(item) / 70)
            page.text(x, y, 20, 22, "&bull;", size=16, color=color, bold=True)
            page.text(x + 22, y, 566, rows * 22, item, size=16)
            y += rows * 22 + 16
    return page


def page_file(index: int, page: D.Page) -> str:
    slug = "".join(ch if ch.isalnum() else "_" for ch in page.name.lower()).strip("_")
    while "__" in slug:
        slug = slug.replace("__", "_")
    return f"{index:02d}_{slug}.png"


def export(drawio: Path, pages: list[D.Page], out: Path) -> list[str]:
    tool = shutil.which("drawio")
    if not tool:
        return ["drawio is not installed: the .drawio file was written, nothing was exported"]
    problems = []
    png = out / "png"
    png.mkdir(exist_ok=True)
    for old in png.glob("*.png"):
        old.unlink()
    jobs = [
        (
            [
                tool,
                "--export",
                "--format",
                "pdf",
                "--all-pages",
                "--crop",
                "--output",
                str(out / "pilots.pdf"),
                str(drawio),
            ],
            out / "pilots.pdf",
        )
    ]
    for index, page in enumerate(pages, start=1):
        target = png / page_file(index, page)
        jobs.append(
            (
                [tool, "--export", "--format", "png", "--page-index", str(index), "--output", str(target), str(drawio)],
                target,
            )
        )
    for command, target in jobs:
        done = subprocess.run(command, capture_output=True, text=True, timeout=300, check=False)
        if done.returncode != 0 or not target.exists():
            problems.append(f"export of {target.name} failed: {done.stderr.strip()[-200:]}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--results", type=Path, default=HERE / "results.json")
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--no-export", action="store_true", help="write the .drawio file only")
    args = parser.parse_args(argv)
    results = json.loads(args.results.read_text(encoding="utf-8"))
    args.out.mkdir(parents=True, exist_ok=True)
    pages = build(results, renders_in(args.out))
    drawio = args.out / "pilots.drawio"
    D.write(pages, drawio)
    sys.stdout.write(
        f"{drawio}: {len(pages)} page(s), {sum(1 for page in pages if page.name.endswith(': scene'))} with renders\n"
    )
    problems = [] if args.no_export else export(drawio, pages, args.out)
    for problem in problems:
        sys.stdout.write(f"PROBLEM {problem}\n")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
