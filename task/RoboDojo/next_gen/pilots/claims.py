"""Check what each pilot's design claims about its scene, over many seeds and without the evaluator.

    python -m task.RoboDojo.next_gen.pilots.claims align_blocks_tri_plane --seeds 2000

``facts`` returns the numbers a claim rests on for one seed. ``CLAIMS`` lists the claims. The report gives the
worst value over all seeds, and the command fails if any seed breaks a claim.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import os
import sys

import numpy as np

from task.RoboDojo.next_gen.pilots.layouts import gap, inset, sample, turn

# align_blocks_tri_plane -----------------------------------------------------------------------------------

BLOCKS = ("big0", "small0", "small1", "big1")
SURFACES = ("small_stand", "large_stand", "table")
ALIGN_TOLERANCE = 0.005  # what a placed block and a measured edge may be off by, together


def row_room(length: float, depth: float, blocks: list[float]) -> float:
    """Largest spare length for a straight row of square blocks lying fully on a ``length`` x ``depth`` top.

    The row may be turned by any angle and the blocks may come in any order, flush on one face or centred;
    negative means that even the shortest row sticks out by that much.
    """
    angles = np.radians(np.arange(0.0, 90.01, 0.25))
    cos, sin = np.cos(angles), np.sin(angles)
    span, best = sum(blocks), -np.inf
    # Lower bound of the space a row needs: its centre line of length ``span`` with the smallest block at both
    # ends, so no order or offset of the blocks can need less.
    end = min(blocks)
    along = (length - end * sin) / np.maximum(cos, 1e-9)
    across = (depth - end * cos) / np.maximum(sin, 1e-9)
    best = float(np.minimum(along, across).max())
    return best - span


def align_facts(scene: dict) -> dict:
    blocks = {name: scene[name] for name in BLOCKS}
    edges = [block.size[0] for block in blocks.values()]
    stands = {name: scene[name] for name in ("small_stand", "large_stand")}
    lifted = {s: sum(b.mass for b in blocks.values() if b.on != s) for s in SURFACES}
    lifts = {s: sum(b.on != s for b in blocks.values()) for s in SURFACES}
    small, large = stands["small_stand"], stands["large_stand"]
    room = {name: row_room(*stand.size[:2], edges) for name, stand in stands.items()}
    others = [*blocks.values(), scene["ruler"]]
    on_table = [scene["small1"], scene["ruler"], small, large]
    return {
        "row_cm": 100 * sum(edges),
        "small_stand_short_by_cm": -100 * room["small_stand"],
        "small_stand_short_by_share": -room["small_stand"] / sum(edges),
        "large_stand_spare_cm": 100 * room["large_stand"],
        "small_stand_area_share": small.size[0] * small.size[1] / sum(e * e for e in edges),
        "table_extra_weight": lifted["table"] / lifted["large_stand"] - 1,
        "large_extra_weight_over_small": lifted["large_stand"] / lifted["small_stand"] - 1,
        "lifts_large": lifts["large_stand"],
        "lifts_table": lifts["table"],
        "stand_gap_cm": 100 * gap(small.corners, large.corners),
        "block_to_edge_deg": min(turn(b.yaw, stands[b.on].yaw) for b in blocks.values() if b.on != "table"),
        "table_block_to_others_deg": min(turn(scene["small1"].yaw, o.yaw) for o in (small, large, scene["ruler"])),
        "stand_to_table_edge_deg": min(turn(stand.yaw) for stand in stands.values()),
        "block_inset_cm": 100 * min(inset(b, stands[b.on]) for b in blocks.values() if b.on != "table"),
        "clearance_on_table_cm": 100
        * min(gap(a.corners, b.corners) for i, a in enumerate(on_table) for b in on_table[i + 1 :]),
        "x_reach_cm": 100 * max(abs(o.pos[0]) for o in others),
    }


# name: (fact, comparison, limit, what it means)
CLAIMS = {
    "align_blocks_tri_plane": [
        ("small_stand_short_by_cm", ">=", 100 * 3 * ALIGN_TOLERANCE, "the row does not fit on the small stand"),
        ("small_stand_short_by_share", "<=", 0.25, "but only just, so it has to be worked out"),
        ("small_stand_area_share", ">=", 1.5, "and the blocks would fit there as a cluster"),
        ("large_stand_spare_cm", ">=", 5.0, "the row fits on the large stand with room to work"),
        ("table_extra_weight", ">=", 0.10, "the table needs clearly more weight lifted than the large stand"),
        ("table_extra_weight", "<=", 0.2501, "but not so much more that a glance settles it"),
        ("large_extra_weight_over_small", ">=", 0.10, "the small stand is the tempting one: least weight"),
        ("stand_gap_cm", ">=", 10.0, "crossing between the stands is a real move"),
        ("block_to_edge_deg", ">=", 11.99, "no block starts parallel to an edge of its stand"),
        ("table_block_to_others_deg", ">=", 11.99, "nor the table block to anything near it"),
        ("stand_to_table_edge_deg", ">=", 8.0, "no stand is parallel to the table"),
        ("block_inset_cm", ">=", 0.79, "every block starts fully on its stand"),
        ("clearance_on_table_cm", ">=", 2.49, "a gripper fits between the things on the table"),
    ],
}
FACTS = {"align_blocks_tri_plane": align_facts}


def measure(task: tuple[str, int]) -> dict:
    pilot, seed = task
    return FACTS[pilot](sample(pilot, seed))


def check(pilot: str, seeds: int) -> dict:
    with ProcessPoolExecutor(min(16, os.cpu_count() or 1)) as pool:
        rows = list(pool.map(measure, [(pilot, seed) for seed in range(seeds)], chunksize=16))
    report = {"pilot": pilot, "seeds": seeds, "claims": []}
    for fact, comparison, limit, meaning in CLAIMS[pilot]:
        values = np.array([row[fact] for row in rows], dtype=float)
        worst = float(values.min() if comparison == ">=" else values.max())
        broken = int((values < limit).sum() if comparison == ">=" else (values > limit).sum())
        report["claims"].append(
            {
                "fact": fact,
                "worst": round(worst, 4),
                "limit": f"{comparison} {limit:g}",
                "broken": broken,
                "claim": meaning,
            }
        )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pilots", nargs="*", default=sorted(CLAIMS))
    parser.add_argument("--seeds", type=int, default=2000)
    parser.add_argument("--json")
    args = parser.parse_args()
    reports = [check(pilot, args.seeds) for pilot in args.pilots]
    for report in reports:
        print(f"{report['pilot']}: {report['seeds']} seeds")
        for row in report["claims"]:
            mark = f"BROKEN for {row['broken']} seeds" if row["broken"] else "holds"
            print(f"  {mark:6s} {row['claim']}: {row['fact']} {row['limit']}, worst {row['worst']}")
    if args.json:
        with open(args.json, "w") as file:
            json.dump(reports, file, indent=1)
    return int(any(row["broken"] for report in reports for row in report["claims"]))


if __name__ == "__main__":
    sys.exit(main())
