"""Compare the captures of Isaac Sim 5.1 and 6.1 written by run.py.

    ~/anaconda3/envs/dojo6/bin/python contrib/isaacsim61/parity/compare.py --json out.json --markdown out.md

It needs numpy but no simulator, so it can run while run.py is still capturing.

Every quantity gets one row per task with its largest difference between the versions and, for poses,
the largest difference between two resets of the same layout within one version (the repeatability).
A row counts as a difference when it exceeds the tolerance below.
"""

import argparse
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
# Settled poses: well below the 5 mm and 5 degree margins that the tightest task checks use.
POSITION_MM, ANGLE_DEG, JOINT = 2.0, 1.0, 0.01
LENGTH_M, RELATIVE = 1e-4, 1e-2
IDENTITY = ("kind", "label", "scale", "collision_shapes", "body", "joints", "bodies")


def load(folder):
    if not (folder / "done.json").exists():
        return None
    if any(reset.get("error") for reset in json.loads((folder / "done.json").read_text())["resets"]):
        return None
    resets = []
    for path in sorted(folder.glob("*_layout*/state.json"), key=lambda p: int(p.parent.name.split("_")[0])):
        state = json.loads(path.read_text())
        with np.load(path.parent / "arrays.npz") as arrays:
            state["arrays"] = {k: arrays[k] for k in arrays.files}
        resets.append(state)
    return resets


def flat(value):
    return np.asarray(value, dtype=float).reshape(-1)


def angle(a, b):
    a, b = flat(a), flat(b)
    if not a.size or not np.linalg.norm(a) or not np.linalg.norm(b):
        return math.nan
    dot = abs(float(a @ b)) / (np.linalg.norm(a) * np.linalg.norm(b))
    return math.degrees(2 * math.acos(min(1.0, dot)))


def matrix_angle(a, b):
    cosine = (np.trace(np.asarray(a)[:3, :3].T @ np.asarray(b)[:3, :3]) - 1) / 2
    return math.degrees(math.acos(max(-1.0, min(1.0, cosine))))


def numbers_differ(a, b, absolute, relative):
    """Largest difference and whether it is outside both tolerances; shapes must match."""
    a, b = flat(a), flat(b)
    if a.shape != b.shape:
        return math.inf, True
    if not a.size:
        return 0.0, False
    both_infinite = np.isinf(a) & (a == b)
    gap = np.where(both_infinite, 0.0, np.abs(np.where(both_infinite, 0, a) - np.where(both_infinite, 0, b)))
    outside = gap > absolute + relative * np.maximum(np.abs(a), np.abs(b))
    return float(np.nanmax(gap)), bool(outside.any() or np.isnan(a).any() != np.isnan(b).any())


class Report:
    def __init__(self):
        self.rows = {}

    def add(self, quantity, size, differs, where, detail=""):
        row = self.rows.setdefault(quantity, {"size": 0.0, "differs": False, "where": "", "detail": "", "count": 0})
        row["count"] += bool(differs)
        if (differs, size) > (row["differs"], row["size"]) or not row["where"]:
            row.update(size=size, differs=bool(differs), where=where, detail=detail)


def stray(points, reach=0.05):
    """Which particles are further than ``reach`` from the middle of the liquid, i.e. no longer in its container."""
    return np.abs(points - np.median(points, axis=0)).max(axis=1) > reach


def compare_poses(report, prefix, a, b, where):
    for name in sorted(set(a["objects"]) & set(b["objects"])):
        one, two = a["objects"][name], b["objects"][name]
        if one.get("pose") and two.get("pose") and one["kind"] != "garment":
            millimetres = 1000 * float(np.linalg.norm(flat(one["pose"]["position"]) - flat(two["pose"]["position"])))
            degrees = angle(one["pose"]["orientation"], two["pose"]["orientation"])
            report.add(f"{prefix}position (mm)", millimetres, millimetres > POSITION_MM, f"{where} {name}")
            report.add(f"{prefix}rotation (deg)", degrees, degrees > ANGLE_DEG, f"{where} {name}")
        for part in sorted(set(one.get("parts") or {}) & set(two.get("parts") or {})):
            ends = [x["parts"][part] for x in (one, two)]
            if part and all("position" in end for end in ends):
                millimetres = 1000 * float(np.linalg.norm(flat(ends[0]["position"]) - flat(ends[1]["position"])))
                report.add(f"{prefix}parts (mm)", millimetres, millimetres > POSITION_MM, f"{where} {name}{part}")
        if one.get("joint_positions") is not None and two.get("joint_positions") is not None:
            gap, outside = numbers_differ(one["joint_positions"], two["joint_positions"], JOINT, 0)
            report.add(f"{prefix}object joints (rad or m)", gap, outside, f"{where} {name}")
    for index, (one, two) in enumerate(zip(a["robots"], b["robots"])):
        gap, outside = numbers_differ(one["joint_positions"], two["joint_positions"], JOINT, 0)
        report.add(f"{prefix}robot joints (rad or m)", gap, outside, f"{where} robot{index}")
        ends_a, ends_b = np.asarray(one["body_poses"])[0], np.asarray(two["body_poses"])[0]
        if ends_a.shape == ends_b.shape:
            millimetres = 1000 * float(np.linalg.norm(ends_a[:, :3] - ends_b[:, :3], axis=1).max())
            report.add(f"{prefix}robot links (mm)", millimetres, millimetres > POSITION_MM, f"{where} robot{index}")
    for key in sorted(set(a["arrays"]) & set(b["arrays"])):
        one, two = a["arrays"][key], b["arrays"][key]
        kind = key.split("/")[0]
        if len(one) and len(two):
            millimetres = 1000 * float(np.linalg.norm(one.mean(axis=0) - two.mean(axis=0)))
            report.add(f"{prefix}{kind} centre (mm)", millimetres, millimetres > POSITION_MM, f"{where} {key}")
            if kind == "fluid":  # a few droplets land somewhere else on every run, so they are counted instead
                strays = [100 * float(np.mean(stray(points))) for points in (one, two)]
                gap = abs(strays[0] - strays[1])
                detail = f"{strays[0]:.2f}% -> {strays[1]:.2f}%"
                report.add(f"{prefix}fluid strays (% of particles)", gap, gap > 1.0, f"{where} {key}", detail)
                one, two = (np.percentile(points, (2.5, 97.5), axis=0) for points in (one, two))
            extent = 1000 * float(np.abs(np.ptp(one, axis=0) - np.ptp(two, axis=0)).max())
            report.add(f"{prefix}{kind} extent (mm)", extent, extent > POSITION_MM, f"{where} {key}")


def compare_properties(report, a, b, where):
    def same(quantity, one, two, place):
        report.add(quantity, 0.0 if one == two else 1.0, one != two, place, "" if one == two else f"{one} -> {two}")

    def near(quantity, one, two, place, absolute, relative=0.0):
        if one is None or two is None:
            same(quantity, one, two, place)
            return
        gap, outside = numbers_differ(one, two, absolute, relative)
        detail = f"{np.round(flat(one), 6).tolist()[:6]} -> {np.round(flat(two), 6).tolist()[:6]}" if outside else ""
        report.add(quantity, gap, outside, place, detail)

    same("layout accepted as stable", a["stable"], b["stable"], where)
    same("instruction", a["instruction"], b["instruction"], where)
    same("observation layout", a["observation"], b["observation"], where)
    for key in ("gravity", "solver", "physics_dt"):
        same(f"simulation {key}", a[key], b[key], where)
    same("object names", sorted(a["objects"]), sorted(b["objects"]), where)
    for key in ("idle_reward", "idle_score", "idle_reward_error"):
        if key in a or key in b:
            same(key.replace("_", " "), a.get(key), b.get(key), where)
    for name in sorted(set(a["objects"]) & set(b["objects"])):
        one, two, place = a["objects"][name], b["objects"][name], f"{where} {name}"
        for key in IDENTITY:
            if key in ("scale", "body"):
                continue
            same(f"object {key.replace('_', ' ')}", one.get(key), two.get(key), place)
        for key in sorted(set(one.get("body") or {}) | set(two.get("body") or {})):
            same(f"object attribute {key}", (one.get("body") or {}).get(key), (two.get("body") or {}).get(key), place)
        same("object unreadable values", one.get("unreadable"), two.get("unreadable"), place)
        if "scale" in one or "scale" in two:
            near("object scale", one.get("scale"), two.get("scale"), place, LENGTH_M)
        if one.get("parts") and two.get("parts"):
            same("object parts", sorted(one["parts"]), sorted(two["parts"]), place)
            for part in sorted(set(one["parts"]) & set(two["parts"])):
                boxes = one["parts"][part]["bounds"], two["parts"][part]["bounds"]
                near("object size (m)", *boxes, f"{place}{part}", LENGTH_M, 1e-3)
        elif "bounds" in one or "bounds" in two:
            near("object size (m)", one.get("bounds"), two.get("bounds"), place, LENGTH_M, 1e-3)
        for key in ("particles", "vertices"):
            if key in one or key in two:
                same(f"object {key}", one.get(key), two.get(key), place)
        if "mass" in one or "mass" in two:
            near("object mass (kg)", one.get("mass"), two.get("mass"), place, 1e-6, 1e-3)
            near("object inertia (kg m2)", one.get("inertia"), two.get("inertia"), place, 1e-9, RELATIVE)
        if one.get("center_of_mass") and two.get("center_of_mass"):
            near("object centre of mass (m)", one["center_of_mass"][0], two["center_of_mass"][0], place, LENGTH_M)
        if one.get("friction") and two.get("friction"):
            values = [sorted({tuple(np.round(r, 4)) for r in np.reshape(x["friction"], (-1, 3))}) for x in (one, two)]
            same("object friction and restitution", *[[list(map(float, r)) for r in v] for v in values], place)
            shapes = [int(np.size(x["friction"]) / 3) for x in (one, two)]
            same("object collision pieces", *shapes, place)
        for key in ("limits", "gains", "friction", "armature", "max_effort"):
            if f"joint_{key}" in one or f"joint_{key}" in two:
                near(f"object joint {key}", one.get(f"joint_{key}"), two.get(f"joint_{key}"), place, 1e-5, 1e-3)
    same("robot count", len(a["robots"]), len(b["robots"]), where)
    for index, (one, two) in enumerate(zip(a["robots"], b["robots"])):
        place = f"{where} robot{index}"
        same("robot joint order", one["joints"], two["joints"], place)
        same("robot link order", one["bodies"], two["bodies"], place)
        for key in ("limits", "stiffness", "damping", "armature", "friction", "effort_limits"):
            near(f"robot joint {key}", one.get(f"joint_{key}"), two.get(f"joint_{key}"), place, 1e-5, 1e-3)
        near("robot mass (kg)", one.get("mass"), two.get("mass"), place, 1e-6, 1e-3)
        near("robot inertia (kg m2)", one.get("inertia"), two.get("inertia"), place, 1e-9, RELATIVE)
    same("camera names", list(a["cameras"]), list(b["cameras"]), where)
    for name in sorted(set(a["cameras"]) & set(b["cameras"])):
        one, two, place = a["cameras"][name], b["cameras"][name], f"{where} {name}"
        near("camera intrinsics (px)", one["intrinsics_from_config"], two["intrinsics_from_config"], place, 1e-6)
        extrinsics = np.asarray(one["extrinsics"]), np.asarray(two["extrinsics"])
        millimetres = 1000 * float(np.linalg.norm(extrinsics[0][:3, 3] - extrinsics[1][:3, 3]))
        report.add("camera position (mm)", millimetres, millimetres > POSITION_MM, place)
        degrees = matrix_angle(*extrinsics)
        report.add("camera rotation (deg)", degrees, degrees > ANGLE_DEG, place)
        lenses = [next(iter((x.get("lens") or {}).values()), {}) for x in (one, two)]
        for key in sorted(set(lenses[0]) & set(lenses[1])):
            same(f"camera {key}", lenses[0][key], lenses[1][key], place)


def compare_task(old, new, versions):
    report = Report()
    for a, b in zip(old, new):
        assert a["layout"] == b["layout"]
        where = f"layout {a['layout']}"
        compare_properties(report, a, b, where)
        compare_poses(report, "settled ", a, b, where)
    for version, resets in zip(versions, (old, new)):
        first = {}
        for state in resets:
            if state["layout"] in first:
                compare_poses(report, f"repeat {version} ", first[state["layout"]], state, f"layout {state['layout']}")
            first.setdefault(state["layout"], state)
    return report.rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--captures", default=str(ROOT / ".cache/parity/state"))
    parser.add_argument("--versions", default="5.1,6.1", help="two folders in it; 5.1,5.1-nudged shows sensitivity")
    parser.add_argument("--tasks", default="")
    parser.add_argument("--json")
    parser.add_argument("--markdown")
    args = parser.parse_args()
    base, versions = Path(args.captures), args.versions.split(",")
    names = sorted({p.name for v in versions for p in (base / v).glob("*") if p.is_dir()})
    names = [n for n in names if not args.tasks or n in args.tasks.split(",")]
    results, lines = {}, []
    for task in names:
        old, new = (load(base / version / task) for version in versions)
        if not old or not new:
            missing = [v for v, r in zip(versions, (old, new)) if not r]
            results[task] = {"missing": missing}
            lines += [f"## {task}", "", f"No capture on {' and '.join(missing)}.", ""]
            continue
        rows = compare_task(old, new, versions)
        results[task] = rows
        differing = {k: v for k, v in rows.items() if v["differs"]}
        lines += [
            f"## {task}",
            "",
            f"{len(old)} and {len(new)} resets, {len(differing)} of {len(rows)} quantities differ.",
            "",
        ]
        if differing:
            lines += ["| Quantity | Largest | Rows | Where | 5.1 -> 6.1 |", "| :-- | --: | --: | :-- | :-- |"]
            lines += [
                f"| {k} | {v['size']:.4g} | {v['count']} | {v['where']} | {v['detail'][:160].replace('|', '/')} |"
                for k, v in differing.items()
            ]
            lines.append("")
    if args.json:
        Path(args.json).write_text(json.dumps(results, indent=1))
    if args.markdown:
        Path(args.markdown).write_text("\n".join(["# Reset comparison, Isaac Sim 5.1 and 6.1", "", *lines]))
    if not args.json and not args.markdown:
        print("\n".join(lines))
    sys.exit(0)


if __name__ == "__main__":
    main()
