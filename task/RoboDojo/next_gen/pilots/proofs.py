"""Enumerate the plans of each pilot task and show that the intended one wins, and by how much.

    python -m task.RoboDojo.next_gen.pilots.proofs                      # tables, and assertions on every claim
    python -m task.RoboDojo.next_gen.pilots.proofs --against results.json  # also compare with the evaluator

Everything here is plain arithmetic on ``scenes.py``; it does not use the evaluator, so that the two
can be compared. The drawings and the brief take their numbers from :func:`facts`.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
from pathlib import Path
import sys

from task.RoboDojo.next_gen.pilots import scenes

# ---------------------------------------------------------------------------------------------
# 1. align blocks: which surface


def _rect(center, size):
    return (center[0] - size[0] / 2, center[0] + size[0] / 2, center[1] - size[1] / 2, center[1] + size[1] / 2)


def _outside(point, rect):
    """Horizontal distance from a point to a rectangle (0 inside)."""
    dx = max(rect[0] - point[0], 0.0, point[0] - rect[1])
    dy = max(rect[2] - point[1], 0.0, point[1] - rect[3])
    return math.hypot(dx, dy)


def _inside_margin(point, rect):
    """Distance from a point inside a rectangle to its nearest edge."""
    return min(point[0] - rect[0], rect[1] - point[0], point[1] - rect[2], rect[3] - point[1])


def align() -> dict:
    scene = scenes.objects("align_blocks_tri_plane")
    surfaces = {
        "table": {"rect": (-0.8, 0.8, -0.6, 0.6), "top": 0.0, "size": scenes.TABLE["size"]},
        "long stand": {
            "rect": _rect(scenes.LONG_STAND["center"], scenes.LONG_STAND["size"]),
            "top": scenes.STAND_H,
            "size": scenes.LONG_STAND["size"],
        },
        "short stand": {
            "rect": _rect(scenes.SHORT_STAND["center"], scenes.SHORT_STAND["size"]),
            "top": scenes.STAND_H,
            "size": scenes.SHORT_STAND["size"],
        },
    }
    blocks = {name: scene[name] for name in ("big0", "small0", "small1", "big1")}

    def stands_on(block):
        for name in ("long stand", "short stand"):
            surface = surfaces[name]
            if _outside(block["pos"], surface["rect"]) == 0.0 and abs(block["pos"][2] - surface["top"]) < 1e-6:
                return name
        return "table"

    home = {name: stands_on(block) for name, block in blocks.items()}
    table = {}
    for target, surface in surfaces.items():
        work = distance = 0.0
        moved = []
        for name, block in blocks.items():
            if home[name] == target:
                continue
            here = surfaces[home[name]]
            reach = _outside(block["pos"], surface["rect"])
            if reach == 0.0:  # the target lies under the stand the block is on: first leave that stand
                reach = _inside_margin(block["pos"], here["rect"])
            travel = reach + block["size"][0] / 2 + abs(surface["top"] - here["top"])
            work += block["mass"] * travel
            distance += travel
            moved.append(name)
        area = surface["size"][0] * surface["size"][1]
        table[target] = {
            "work": work,
            "distance": distance,
            "moved": moved,
            "mass": sum(blocks[n]["mass"] for n in moved),
            "longest": max(surface["size"]),
            "diagonal": math.hypot(*surface["size"]),
            "area": area,
            "holds_row": max(surface["size"]) >= scenes.ROW_SPAN,
            "holds_four": area >= scenes.ROW_AREA,
        }
    return {"home": home, "surfaces": table, "row_span": scenes.ROW_SPAN, "row_area": scenes.ROW_AREA}


# ---------------------------------------------------------------------------------------------
# 2. push T: which block, which way


def _covers(scale: float, shift: float) -> bool:
    """Does a T scaled by ``scale`` and shifted ``shift`` along its stem hide the unscaled outline?"""
    bar_x = (-0.040 * scale + shift, -0.020 * scale + shift)
    stem_x = (-0.020 * scale + shift, 0.040 * scale + shift)
    bar_ok = bar_x[0] <= -0.042 and bar_x[1] >= -0.022 and 0.030 * scale >= 0.034
    stem_ok = stem_x[1] >= 0.042 and 0.010 * scale >= 0.010
    return bar_ok and stem_ok


def _around(start, goal, centre, radius) -> float:
    """Length of the shortest path from start to goal that stays ``radius`` away from ``centre``."""
    sx, sy = start[0] - centre[0], start[1] - centre[1]
    gx, gy = goal[0] - centre[0], goal[1] - centre[1]
    ds, dg = math.hypot(sx, sy), math.hypot(gx, gy)
    span = math.hypot(goal[0] - start[0], goal[1] - start[1])
    t = max(0.0, min(1.0, -(sx * (gx - sx) + sy * (gy - sy)) / span**2))
    closest = math.hypot(sx + t * (gx - sx), sy + t * (gy - sy))
    if closest >= radius:
        return span
    between = math.acos(max(-1.0, min(1.0, (sx * gx + sy * gy) / (ds * dg))))
    arc = between - math.acos(radius / ds) - math.acos(radius / dg)
    return math.sqrt(ds**2 - radius**2) + math.sqrt(dg**2 - radius**2) + radius * max(arc, 0.0)


def push_t() -> dict:
    scene = scenes.objects("push_T_two_targets")
    pos = {name: entry["pos"][:2] for name, entry in scene.items()}

    def dist(a, b):
        return math.hypot(pos[a][0] - pos[b][0], pos[a][1] - pos[b][1])

    scales = [round(1.0 + 0.001 * i, 3) for i in range(0, 400)]
    shifts = [0.0001 * i for i in range(-150, 151)]
    covering = [s for s in scales if any(_covers(s, d) for d in shifts)]
    medium = scenes.T_SCALE["medium"]
    cover_shifts = [d for d in shifts if _covers(medium, d)]
    sx, sy = pos["t_small"]
    gx, gy = pos["outline_small"]
    mx, my = pos["t_medium"]
    t = ((mx - sx) * (gx - sx) + (my - sy) * (gy - sy)) / ((gx - sx) ** 2 + (gy - sy) ** 2)
    miss = math.hypot(sx + t * (gx - sx) - mx, sy + t * (gy - sy) - my)
    clearance = scenes.PUSH_T["upgraded"]["clearance"]
    detour = _around(pos["t_small"], pos["outline_small"], pos["t_medium"], clearance)
    t_area = (0.020 * 0.060 + 0.060 * 0.020) * 1e4
    outline_area = (0.020 * 0.068 + 0.064 * 0.020) * 1e4
    big = dist("t_big", "outline_big")
    return {
        "min_covering_scale": covering[0],
        "medium_scale": medium,
        "cover_shift_mm": (round(min(cover_shifts) * 1000, 1), round(max(cover_shifts) * 1000, 1)),
        "rim_cm2": outline_area - t_area,
        "medium_excess_cm2": t_area * medium**2 - outline_area,
        "size_mm": {name: (round(80 * s, 1), round(60 * s, 1)) for name, s in scenes.T_SCALE.items()},
        "big_to_outline": big,
        "small_to_outline": dist("t_small", "outline_small"),
        "medium_to_outline": dist("t_medium", "outline_small"),
        "route_miss": miss,
        "needed_gap": 0.05 * (scenes.T_SCALE["small"] + medium),  # the two circumscribed radii
        "clearance": clearance,
        "detour": detour,
        "right_plan": big + detour,
        "lure_plan": big + dist("t_medium", "outline_small"),
        "lure_then_right": big + 2 * dist("t_medium", "outline_small") + dist("t_small", "outline_small"),
    }


# ---------------------------------------------------------------------------------------------
# 3. pack: which items


def _usable(chosen, hazards) -> int:
    lost = {h["spoils"] for h in hazards.values() if h["source"] in chosen and h["spoils"] in chosen}
    return sum(scenes.PACK_ITEMS[name]["value"] for name in chosen if name not in lost)


def _best(names, capacity, hazards_known):
    """The load a packer picks who maximises value and knows only ``hazards_known``."""
    best, best_set = -1, ()
    for count in range(len(names) + 1):
        for chosen in itertools.combinations(names, count):
            if sum(scenes.PACK_ITEMS[n]["size"][1] for n in chosen) > capacity + 1e-9:
                continue
            believed = _usable(chosen, hazards_known)
            if believed > best:
                best, best_set = believed, chosen
    return best_set


def pack(capacity: float | None = None) -> dict:
    items = scenes.PACK_ITEMS
    names = list(items)
    capacity = scenes.BOX_FLOOR[1] if capacity is None else capacity
    hazards = scenes.HAZARDS
    loads = []
    for count in range(len(names) + 1):
        for chosen in itertools.combinations(names, count):
            width = sum(items[n]["size"][1] for n in chosen)
            loads.append(
                {
                    "items": chosen,
                    "width": width,
                    "fits": width <= capacity + 1e-9,
                    "nominal": sum(items[n]["value"] for n in chosen),
                    "usable": _usable(chosen, hazards),
                }
            )
    fitting = sorted((load for load in loads if load["fits"]), key=lambda load: -load["usable"])
    by_value = sorted(names, key=lambda n: -items[n]["value"])

    def result(chosen):
        return {
            "items": chosen,
            "nominal": sum(items[n]["value"] for n in chosen),
            "usable": _usable(chosen, hazards),
            "width": sum(items[n]["size"][1] for n in chosen),
        }

    return {
        "capacity": capacity,
        "n_loads": len(loads),
        "n_fitting": len(fitting),
        "best": fitting[0],
        "runner_up": fitting[1],
        "ranking": fitting[:8],
        "top_four": {"items": tuple(by_value[:4]), "width": sum(items[n]["size"][1] for n in by_value[:4])},
        "shortest_item": min(items[n]["size"][0] for n in names),
        "packers": {
            "knows both rules": result(_best(names, capacity, hazards)),
            "knows neither": result(_best(names, capacity, {})),
            "knows only the dirt rule": result(_best(names, capacity, {"dirt": hazards["dirt"]})),
            "knows only the impact rule": result(_best(names, capacity, {"impact": hazards["impact"]})),
        },
    }


# ---------------------------------------------------------------------------------------------
# 4. pour: can both cups reach the line


def pour() -> dict:
    mark, tol = scenes.MARK, scenes.LEVEL_TOL
    total, to_line = scenes.LIQUID_ML, scenes.MARK_ML
    rest = total - to_line
    cube, pebble = scenes.CUBE, scenes.PEBBLE
    fillers = {
        "nothing": (),
        "one small cube": (pebble["edge"],),
        "two small cubes": (pebble["edge"],) * 2,
        "the 3 cm cube": (cube["edge"],),
        "the 3 cm cube and a small one": (cube["edge"], pebble["edge"]),
        "all three cubes": (cube["edge"], pebble["edge"], pebble["edge"]),
    }
    second_cup = {}
    for label, solids in fillers.items():
        error = scenes.cup_level_with(rest, solids) - mark
        second_cup[label] = {"error_mm": 1000 * error, "ok": abs(error) < tol, "count": len(solids)}
    even = scenes.cup_level(total / 2) - mark
    best_split_error = min(
        max(abs(scenes.cup_level(total * share) - mark), abs(scenes.cup_level(total * (1 - share)) - mark))
        for share in (i / 200 for i in range(201))
    )
    return {
        "mark_cm": 100 * mark,
        "mark_share_of_depth": mark / scenes.CUP["depth"],
        "to_line_ml": to_line,
        "needed_ml": 2 * to_line,
        "liquid_ml": total,
        "missing_ml": 2 * to_line - total,
        "cube_ml": cube["ml"],
        "pebble_ml": pebble["ml"],
        "rest_ml": rest,
        "second_cup": second_cup,
        "even_split_error_mm": 1000 * even,
        "best_liquid_only_error_mm": 1000 * best_split_error,
        "cube_submerged_by_mm": 1000 * (mark - cube["edge"]),
        "cube_fits_floor_by_mm": 1000 * (2 * scenes.CUP["radius"][0][1] - cube["edge"] * math.sqrt(2)),
    }


# ---------------------------------------------------------------------------------------------
# 5. bowls: which mat, and what the base check accepts


def bowls() -> dict:
    scene = scenes.objects("stack_bowls_with_blockers")
    slots = scenes.BOWLS_TASK["upgraded"]["slots"]
    free = [index for index in range(len(scenes.MAT_X)) if index not in scenes.ROW]
    dolls = {}
    for name, own in slots.items():
        here = scene[name]["pos"]
        reach = {index: math.hypot(scenes.MAT_X[index] - here[0], scenes.MAT_Y - here[1]) for index in free}
        dolls[name] = {"own": own, "nearest": min(reach, key=reach.get), "reach": reach}
    right = sum(d["reach"][d["own"]] for d in dolls.values())
    near = sum(d["reach"][d["nearest"]] for d in dolls.values())
    heights = sorted(
        [scenes.DOLLS[i][0] for i in scenes.ROW.values()] + [scene[n]["size"][2] for n in slots], reverse=True
    )
    row = {m: scenes.DOLLS[d][0] for m, d in scenes.ROW.items()}
    row.update({own: scene[name]["size"][2] for name, own in slots.items()})
    big, medium = scenes.BOWLS["big"], scenes.BOWLS["medium"]
    return {
        "dolls": dolls,
        "right_carry": right,
        "nearest_carry": near,
        "row_sorted": [row[i] for i in range(len(scenes.MAT_X))] == heights,
        "doll_9_above_rim_mm": 1000 * (scene["doll_9"]["size"][2] - big["depth"]),
        "doll_5_below_rim_mm": 1000 * (medium["depth"] - scene["doll_5"]["size"][2]),
        "seated_mm": {
            "medium in big": 1000 * scenes.NEST["medium_in_big"],
            "small in medium": 1000 * scenes.NEST["small_in_medium"],
        },
        "perched_mm": 56.5,  # measured on the meshes: the small bowl resting on the 5 cm doll inside the medium bowl
        "base_check_min_mm": 5.0,
        "moves": 4,
    }


# ---------------------------------------------------------------------------------------------


def facts() -> dict:
    return {"align": align(), "push_t": push_t(), "pack": pack(), "pour": pour(), "bowls": bowls()}


def check(f: dict) -> None:
    """Every claim the brief makes about the five scenes."""
    a = f["align"]["surfaces"]
    assert f["align"]["home"] == {
        "big0": "short stand",
        "small0": "short stand",
        "small1": "table",
        "big1": "long stand",
    }
    assert not a["short stand"]["holds_row"] and not a["short stand"]["holds_four"], (
        "the short stand must not hold four blocks"
    )
    assert a["short stand"]["diagonal"] < 0.10, "not even the two outer blocks of a row find room on the short stand"
    assert a["long stand"]["holds_row"] and a["table"]["holds_row"]
    assert a["table"]["work"] > 1.8 * a["long stand"]["work"], "the table must cost clearly more work"
    assert a["table"]["distance"] > 1.15 * a["long stand"]["distance"], "and more distance, even at equal masses"
    assert len(a["table"]["moved"]) == len(a["long stand"]["moved"]) == 3, "the same number of blocks moves either way"
    assert len(a["short stand"]["moved"]) == 2, "the short stand is where the fewest blocks would move"

    p = f["push_t"]
    assert 1.13 <= p["min_covering_scale"] <= 1.14
    assert p["medium_scale"] >= p["min_covering_scale"] and scenes.T_SCALE["small"] < p["min_covering_scale"]
    assert p["cover_shift_mm"] == (2.0, 6.0)
    assert p["medium_to_outline"] < 0.3 * p["small_to_outline"], "the medium T must be much the nearer one"
    assert p["route_miss"] < p["needed_gap"], "the medium T must block the small T's straight route"
    assert p["lure_plan"] < 0.6 * p["right_plan"], "the lure must be clearly the cheaper push"
    assert p["detour"] < 1.15 * p["small_to_outline"], "the detour must stay inside the slack of the economy measure"

    k = f["pack"]
    assert k["best"]["items"] == ("toothbrush", "car", "power_bank") and k["best"]["usable"] == 120
    assert k["runner_up"]["usable"] <= 105, "the best load must win by a clear margin"
    assert (
        set(k["top_four"]["items"]) == {"shoe", "toothbrush", "car", "hammer"}
        and k["top_four"]["width"] > k["capacity"]
    )
    assert k["shortest_item"] > scenes.BOX_FLOOR[0] / 2, "no two items fit end to end, so the box is a row of lanes"
    assert k["packers"]["knows neither"]["usable"] == 105 and k["packers"]["knows only the dirt rule"]["usable"] == 80
    for width in (0.160, 0.165, 0.175, 0.180):
        assert pack(width)["best"]["items"] == k["best"]["items"], (
            "the best load must not hinge on a millimetre of box width"
        )

    w = f["pour"]
    assert w["needed_ml"] > w["liquid_ml"] + 20, "the liquid must be clearly short"
    assert abs(w["missing_ml"] - w["cube_ml"]) < 0.01
    assert w["second_cup"]["nothing"]["error_mm"] < -9, "after the first cup, the second stays short"
    assert w["best_liquid_only_error_mm"] > 4, "no way of sharing the liquid brings both cups inside the tolerance"
    assert [label for label, row in w["second_cup"].items() if row["ok"] and row["count"] == 1] == ["the 3 cm cube"]
    assert not w["second_cup"]["two small cubes"]["ok"] and not w["second_cup"]["all three cubes"]["ok"]
    assert w["cube_submerged_by_mm"] > 5 and w["cube_fits_floor_by_mm"] > 3

    b = f["bowls"]
    assert all(d["nearest"] != d["own"] for d in b["dolls"].values()), "the nearest free mat must be the wrong one"
    assert b["right_carry"] > 1.3 * b["nearest_carry"]
    assert b["row_sorted"], "with both dolls in their own gaps the row is sorted by height"
    assert b["doll_9_above_rim_mm"] > 20 and 0 < b["doll_5_below_rim_mm"] < 10
    assert b["perched_mm"] > b["base_check_min_mm"] and b["perched_mm"] > 5 * b["seated_mm"]["small in medium"]


def report(f: dict) -> str:
    out = []
    a = f["align"]
    out += [
        "1. Align: transport work to gather the four blocks on each surface",
        f"   {'surface':12s} {'longest side':>13s} {'area':>9s} {'holds row':>10s} {'moves':>22s} {'mass':>7s} {'distance':>9s} {'work':>10s}",
    ]
    for name, row in a["surfaces"].items():
        moved = "+".join(row["moved"])
        out.append(
            f"   {name:12s} {100 * row['longest']:10.1f} cm {1e4 * row['area']:6.0f} cm2 {str(row['holds_row']):>10s} {moved:>22s} {row['mass']:5.2f} kg {100 * row['distance']:6.1f} cm {100 * row['work']:6.2f} kg cm"
        )
    ratio = a["surfaces"]["table"]["work"] / a["surfaces"]["long stand"]["work"]
    out.append(
        f"   the row is {100 * a['row_span']:.0f} cm long and stands on {1e4 * a['row_area']:.0f} cm2; the table costs {ratio:.2f} x the work of the long stand"
    )
    p = f["push_t"]
    out += [
        "",
        "2. Push T",
        f"   a T covers the small outline from scale {p['min_covering_scale']:.3f}; the medium T is {p['medium_scale']} and covers it when shifted {p['cover_shift_mm'][0]} to {p['cover_shift_mm'][1]} mm",
        f"   red rim left visible by the right block: {p['rim_cm2']:.1f} cm2; the medium T is {p['medium_excess_cm2']:.1f} cm2 larger than the outline",
        f"   to the small outline: medium T {100 * p['medium_to_outline']:.1f} cm, small T {100 * p['small_to_outline']:.1f} cm",
        f"   the straight route passes {100 * p['route_miss']:.1f} cm from the medium T (needs {100 * p['needed_gap']:.1f}); round it: {100 * p['detour']:.1f} cm",
        f"   pushing: right plan {100 * p['right_plan']:.1f} cm, lure {100 * p['lure_plan']:.1f} cm, lure then right {100 * p['lure_then_right']:.1f} cm",
    ]
    k = f["pack"]
    out += ["", f"3. Pack: {k['n_loads']} loads, {k['n_fitting']} fit the {100 * k['capacity']:.1f} cm of the box"]
    out.append(
        f"   the four most valuable ({', '.join(k['top_four']['items'])}) need {100 * k['top_four']['width']:.1f} cm"
    )
    for load in k["ranking"]:
        out.append(
            f"   {' + '.join(load['items']):40s} {100 * load['width']:5.1f} cm   nominal {load['nominal']:3d}   usable {load['usable']:3d}"
        )
    for label, load in k["packers"].items():
        out.append(
            f"   a packer who {label:27s} packs {' + '.join(load['items']):32s} believes {load['nominal']:3d}, gets {load['usable']:3d}"
        )
    w = f["pour"]
    out += [
        "",
        f"4. Pour: line at {w['mark_cm']:.2f} cm; two cups need {w['needed_ml']:.0f} ml, the bottle holds {w['liquid_ml']:.0f} ml ({w['missing_ml']:.1f} ml missing)",
        f"   best that liquid alone can do: {w['best_liquid_only_error_mm']:.1f} mm off in the worse cup; even split {w['even_split_error_mm']:+.1f} mm in both",
    ]
    for label, row in w["second_cup"].items():
        out.append(
            f"   first cup at the line, second cup with {label:30s} {row['error_mm']:+5.1f} mm  {'ok' if row['ok'] else ''}"
        )
    b = f["bowls"]
    out += ["", "5. Bowls"]
    for name, row in b["dolls"].items():
        reach = ", ".join(f"mat {i + 1}: {100 * d:.1f} cm" for i, d in row["reach"].items())
        out.append(f"   {name}: belongs on mat {row['own'] + 1}, nearest free mat is {row['nearest'] + 1} ({reach})")
    out.append(
        f"   carrying: right mats {100 * b['right_carry']:.1f} cm, nearest mats {100 * b['nearest_carry']:.1f} cm"
    )
    out.append(
        f"   the 9 cm doll stands {b['doll_9_above_rim_mm']:.0f} mm above the rim, the 5 cm doll {b['doll_5_below_rim_mm']:.1f} mm below it"
    )
    out.append(
        f"   small bowl in the nest: {b['seated_mm']['small in medium']:.1f} mm up; on the hidden doll: {b['perched_mm']:.1f} mm (the base check asks for more than {b['base_check_min_mm']:.0f})"
    )
    return "\n".join(out)


def compare(f: dict, results: dict) -> list[str]:
    """Differences between these numbers and what the evaluator computed for the same scenes."""
    by_id = {pilot["id"]: pilot for pilot in results["pilots"]}
    problems = []
    plane = by_id["align_blocks_tri_plane"]["cases"][0]["decisions"][0]["detail"]["costs"]
    for surface, key in (("table", "table"), ("long stand", "long_top")):
        ours = f["align"]["surfaces"][surface]["work"]
        if abs(ours - plane[key]) > 2e-4:
            problems.append(f"align: work to {surface} is {ours:.4f} here and {plane[key]:.4f} in the evaluator")
    load = by_id["pack_objects_into_box_knapsack"]["cases"][0]["decisions"][0]
    if (
        tuple(load["optimal_choice"]) != f["pack"]["best"]["items"]
        or -load["optimal_cost"] != f["pack"]["best"]["usable"]
    ):
        problems.append(
            f"pack: best load is {f['pack']['best']['items']} here and {load['optimal_choice']} in the evaluator"
        )
    by_name = {case["name"]: case for case in by_id["pack_objects_into_box_knapsack"]["cases"]}
    for name, packer in (("greedy_by_value", "knows neither"), ("sees_the_dirt_only", "knows only the dirt rule")):
        got = -by_name[name]["decisions"][0]["observed_cost"]
        if got != f["pack"]["packers"][packer]["usable"]:
            problems.append(
                f"pack: {name} is worth {got} in the evaluator and {f['pack']['packers'][packer]['usable']} here"
            )
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--against", type=Path, help="results.json written by pilots.run")
    parser.add_argument("--json", type=Path, help="write the numbers here")
    args = parser.parse_args(argv)
    f = facts()
    sys.stdout.write(report(f) + "\n")
    check(f)
    sys.stdout.write("\nOK: every claim about the five scenes holds\n")
    if args.json:
        args.json.write_text(json.dumps(f, indent=1, default=str) + "\n", encoding="utf-8")
    if args.against:
        problems = compare(f, json.loads(args.against.read_text(encoding="utf-8")))
        for problem in problems:
            sys.stdout.write(f"MISMATCH {problem}\n")
        sys.stdout.write(
            f"{'OK' if not problems else 'FAILED'}: compared with the evaluator, {len(problems)} mismatch(es)\n"
        )
        return 1 if problems else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
