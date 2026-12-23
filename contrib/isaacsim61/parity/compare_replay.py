"""Compare what identical joint commands did on Isaac Sim 5.1 and 6.1 (``run.py --replay``).

    ~/anaconda3/envs/dojo6/bin/python contrib/isaacsim61/parity/compare_replay.py --json out.json

For every task it reports, per part of the sequence, the largest gap between the versions in arm joints, arm
links, gripper opening and object positions, next to the same gap between two runs on one version. The second
number is the noise floor: a gap between the versions that is no larger says nothing about them. Rewards,
scores and contact readings are compared as sequences of changes.
"""

import argparse
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
JOINT_RAD, LINK_MM, GRIPPER, OBJECT_MM = 0.01, 2.0, 0.002, 5.0
PARTS, ARMS = ("start", "demo", "free", "left", "right"), ("left", "right")
CHANGE_STEPS = 3  # a reward or contact may change this many actions earlier or later


def load(folder):
    if not (folder / "done.json").exists():
        return None
    runs = []
    for path in sorted(folder.glob("*_layout*/replay.json"), key=lambda p: int(p.parent.name.split("_")[0])):
        run = json.loads(path.read_text())
        with np.load(path.with_suffix(".npz")) as arrays:
            run["arrays"] = {k: arrays[k] for k in arrays.files}
        run["layout"] = int(path.parent.name.split("layout")[1])
        runs.append(run)
    return runs


def changes(values):
    """Steps at which a series takes a new value, with that value."""
    values = np.round(np.asarray(values, dtype=float), 4)
    steps = np.flatnonzero(np.diff(values, prepend=np.nan) != 0)
    return [(int(i), float(values[i])) for i in steps]


def same_changes(a, b):
    if [v for _, v in a] != [v for _, v in b]:
        return False
    return all(abs(i - j) <= CHANGE_STEPS for (i, _), (j, _) in zip(a, b, strict=True))


def gaps(a, b):
    """Largest gap per part of the sequence."""
    count = min(len(a["parts"]), len(b["parts"]))
    parts = np.array(a["parts"][:count])
    one, two = a["arrays"], b["arrays"]
    if one["joints"].shape[1:] != two["joints"].shape[1:] or one["objects"].shape[1:] != two["objects"].shape[1:]:
        return {"shapes differ": True}
    series = {
        "joints_rad": np.abs(one["joints"][:count] - two["joints"][:count]).max(axis=1),
        "links_mm": 1000
        * np.linalg.norm(one["links"][:count, :, :3] - two["links"][:count, :, :3], axis=2).max(axis=1),
        "gripper": np.abs(one["grippers"][:count] - two["grippers"][:count]).max(axis=1),
        "objects_mm": 1000
        * np.linalg.norm(one["objects"][:count, :, :3] - two["objects"][:count, :, :3], axis=2).max(axis=1, initial=0),
    }
    return {
        part: {key: round(float(values[parts == part].max()), 4) for key, values in series.items()}
        for part in dict.fromkeys(parts)
    }


def outcome(a, b):
    """Rewards, scores and contact readings that did not change alike."""
    found = {}
    for index, name in enumerate(("reward", "score", "success", "ended")):
        one, two = (changes(run["arrays"]["reward"][:, index]) for run in (a, b))
        if not same_changes(one, two):
            found[name] = [one[:12], two[:12]]
    for index, name in enumerate(a["contacts"]):
        if name.startswith("largest force"):
            continue
        one, two = (changes(run["arrays"]["contacts"][:, index] > 0) for run in (a, b))
        if not same_changes(one, two):
            found[name] = [one[:12], two[:12]]
    if (a["final_reward"], a["final_score"]) != (b["final_reward"], b["final_score"]):
        found["final"] = [[a["final_reward"], a["final_score"]], [b["final_reward"], b["final_score"]]]
    return found


def lifts(run):
    """How far each arm raised something, in millimetres."""
    parts, height = np.array(run["parts"]), run["arrays"]["objects"][:, :, 2]
    if height.shape[1] == 0:
        return {}
    start = height[parts == "free"][-1] if (parts == "free").any() else height[0]
    return {arm: round(1000 * float((height[parts == arm] - start).max())) for arm in ARMS if (parts == arm).any()}


def merge(into, more):
    for part, values in more.items():
        if values is True:
            into[part] = True
            continue
        slot = into.setdefault(part, {})
        for key, value in values.items():
            slot[key] = max(slot.get(key, 0.0), value)


def compare_task(old, new):
    row = {"between": {}, "within 5.1": {}, "within 6.1": {}, "outcome": [], "outcome within": [], "picks": []}
    for a, b in zip(old, new):
        assert a["layout"] == b["layout"]
        merge(row["between"], gaps(a, b))
        if found := outcome(a, b):
            row["outcome"].append({"layout": a["layout"]} | found)
        row["picks"].append([lifts(a), lifts(b)])
        row.setdefault("steps", []).append([len(a["parts"]), len(b["parts"])])
    for version, runs in (("5.1", old), ("6.1", new)):
        first = {}
        for run in runs:
            if run["layout"] in first:
                merge(row[f"within {version}"], gaps(first[run["layout"]], run))
                if found := outcome(first[run["layout"]], run):
                    row["outcome within"].append({"version": version, "layout": run["layout"]} | found)
            first.setdefault(run["layout"], run)
    limits = {"joints_rad": JOINT_RAD, "links_mm": LINK_MM, "gripper": GRIPPER, "objects_mm": OBJECT_MM}
    row["outside"] = sorted(
        f"{part} {key}"
        for part, values in row["between"].items()
        if values is not True
        for key, value in values.items()
        if value > limits[key] and value > 2 * row["within 6.1"].get(part, {}).get(key, 0.0)
    )
    return row


def largest(row, parts, key):
    return max((v[key] for part, v in row["between"].items() if part in parts and v is not True), default=0.0)


def markdown(result, alone):
    """One line per task; ``alone`` is the same comparison between two runs on 5.1."""
    lines = [
        "| Task | Commands | Arm links, moving freely | Arm links, handling objects | Objects, largest gap | The same "
        "on 5.1 alone | Raised by left, right arm on 5.1 and 6.1 | Contacts, reward and score |",
        "| :-- | --: | --: | --: | --: | --: | :-- | :-- |",
    ]
    for name, row in result.items():
        old, new = row["picks"][0]
        raised = ", ".join(f"{old[arm]} and {new.get(arm, 0)} mm" if arm in old else "-" for arm in ARMS)
        chance = f"{largest(alone[name], PARTS, 'objects_mm'):.1f} mm" if name in alone else ""
        gap = " | ".join(
            f"{largest(row, *what):.2f} mm" for what in ((("free",), "links_mm"), (("demo", *ARMS), "links_mm"))
        )
        same = "the same" if not row["outcome"] else "; ".join(k for o in row["outcome"] for k in o if k != "layout")
        cells = [f"`{name}`", str(row["steps"][0][0] - 1), gap, f"{largest(row, PARTS, 'objects_mm'):.1f} mm"]
        lines.append("| " + " | ".join([*cells, chance, raised, same]) + " |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--captures", default=str(ROOT / ".cache/parity/replay"))
    parser.add_argument("--versions", default="5.1,6.1", help="two folders in it; 5.1,5.1-nudged shows sensitivity")
    parser.add_argument("--tasks", default="")
    parser.add_argument("--json", default="")
    parser.add_argument("--markdown", default="", help="write a table")
    parser.add_argument("--alone", default="", help="for the table: json of --versions 5.1,5.1-nudged")
    args = parser.parse_args()
    base = Path(args.captures)
    first, second = args.versions.split(",")
    names = args.tasks.split(",") if args.tasks else sorted(p.name for p in (base / second).glob("*") if p.is_dir())
    result = {}
    for name in names:
        old, new = load(base / first / name), load(base / second / name)
        if not old or not new:
            print(f"{name}: not complete on {first if not old else second}")
            continue
        row = result[name] = compare_task(old, new)
        parts = "; ".join(
            f"{part}: arm {v['links_mm']:.2f} mm, objects {v['objects_mm']:.1f} mm "
            f"(noise {row['within 6.1'].get(part, {}).get('objects_mm', math.nan):.1f})"
            for part, v in row["between"].items()
            if v is not True
        )
        print(f"{name}: {parts}; outcome {'same' if not row['outcome'] else [list(o)[1:] for o in row['outcome']]}")
    if args.json:
        Path(args.json).write_text(json.dumps(result, indent=1))
    if args.markdown:
        alone = json.loads(Path(args.alone).read_text()) if args.alone else {}
        Path(args.markdown).write_text(markdown(result, alone))


if __name__ == "__main__":
    main()
