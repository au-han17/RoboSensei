"""Which stacks of the three bowls stand by themselves in Isaac Sim 6.1, and which survive a knock?

    OMNI_KIT_ACCEPT_EULA=YES ~/anaconda3/envs/dojo6/bin/python -m task.RoboDojo.next_gen.pilots.steady

"Steady" is a word of the instruction of the bowls pilot, so it is measured: every order of the bowls, the bowls on top of
the dolls, and the big bowl across the rims of the two others, which stand side by side, is set up a few millimetres off
centre, let go, and then knocked harder and harder, by giving the lowest bowl a speed. No cameras, no robot motion. Writes
``rollouts/steady/results.json``.
"""

import argparse
from itertools import permutations
import json
import os
from pathlib import Path
import sys

KNOCKS = (0.1, 0.2, 0.3, 0.4, 0.5)  # m/s
AFTER = 300  # steps of 4 ms that a stack gets to calm down after a knock
TOPPLED = 15.0  # degrees


def inside() -> None:
    import numpy as np
    import torch

    from task.RoboDojo.next_gen.pilots import kit

    files, out = kit.EPISODES, Path(kit.args.out)

    def play(env, index: int) -> None:
        manager = env.scene_manager.layout_manager
        order = Path(files[index]).stem.split("_")[1].split("-")
        names = {
            record["label"]: record["inst_name"]
            for record in manager.object_records_by_type["Rigid"].layout_records_by_env[0]
        }

        def look() -> dict:
            poses = {n: manager.get_instance_pose(env_idx=0, inst_name=names[f"bowl_{n}"]) for n in order}
            tilt = {
                n: float(np.degrees(np.arccos(np.clip(1 - 2 * (q[1] ** 2 + q[2] ** 2), -1, 1))))
                for n, (_, q) in poses.items()
            }
            steps = [
                [
                    round(1000 * float(np.hypot(*(poses[b][0] - poses[a][0])[:2])), 1),
                    round(1000 * float((poses[b][0] - poses[a][0])[2]), 1),
                ]
                for a, b in zip(order, order[1:], strict=False)
            ]
            return {"tilt": {n: round(v, 1) for n, v in tilt.items()}, "off_and_up_mm": steps}

        seen = {"file": Path(files[index]).stem, "settled": look(), "knocks": []}
        lowest = manager.get_scene_object(0, names[f"bowl_{order[0]}"])._rigid_prim_view
        for number, speed in enumerate(KNOCKS):
            angle = 2.4 * number
            velocity = [speed * np.cos(angle), speed * np.sin(angle), 0.0, 0.0, 0.0, 0.0]
            lowest.set_velocities(torch.tensor([velocity], dtype=torch.float32, device=lowest._device))
            for _ in range(AFTER):
                env.sim_step(render=False)
            seen["knocks"].append({"speed": speed, **look()})
            if max(seen["knocks"][-1]["tilt"].values()) > TOPPLED:
                break
        known = json.loads(out.read_text()) if out.exists() else []
        out.write_text(json.dumps([*known, seen], indent=1))

    kit.run(play, list(range(len(files))), dict(enumerate(files)))


def scenes(folder: Path, variants: int) -> list[str]:
    from dataclasses import replace

    import numpy as np

    from task.RoboDojo.next_gen.pilots import layouts, touch

    shape = {name: touch.shapes()["round"][asset].T for name, asset in layouts.BOWL_ASSET.items()}

    def seat(upper: str, lower: str) -> float:
        """Least height of a bowl over the one below, both centred, at which they do not overlap."""
        (up, _, outer), (low, inner, _) = shape[upper], shape[lower]
        points = np.linspace(0, up[-1], 200)
        for height in np.arange(0.0, 0.12, 0.0002):
            at = points[points + height <= low[-1]]
            if (np.interp(at, up, outer) <= np.interp(at + height, low, inner) + 1e-9).all():
                return float(height)
        raise ValueError(f"{upper} does not rest on {lower}")

    written, rng = [], np.random.default_rng(1)
    for variant in range(variants):
        scene = layouts.sample("stack_bowls_with_blockers", variant)
        own = layouts.own_mats(scene)
        row = {name: replace(scene[name], pos=(*scene[f"mat{own[name]}"].pos[:2], layouts.MAT_HEIGHT)) for name in own}
        middle = np.array([0.0, -0.25])

        def off() -> np.ndarray:
            angle = rng.uniform(0, 2 * np.pi)
            return middle + rng.uniform(0.002, 0.008) * np.array([np.cos(angle), np.sin(angle)])

        for order in permutations(layouts.BOWL_ASSET):
            items, height = {**scene, **row}, 0.0005
            for place, name in enumerate(order):
                height += seat(name, order[place - 1]) + 0.003 if place else 0.0
                items[name] = replace(scene[name], pos=(*(off() if place else middle), height))
            written.append(("order", order, variant, items))
        # As they would be stacked by someone who leaves the dolls where they are.
        items, base = dict(scene), 0.0005
        for name, doll in (("bowl_big", "doll_in_big"), ("bowl_medium", "doll_in_medium"), ("bowl_small", None)):
            place = off() if base > 0.01 else middle
            items[name] = replace(scene[name], pos=(*place, base))
            if doll:
                stands = scene[doll].pos[2]
                items[doll] = replace(scene[doll], pos=(*place, base + stands))
                above = {"bowl_big": "bowl_medium", "bowl_medium": "bowl_small"}[name]
                base += stands + scene[doll].size[2] - layouts.BOWL_FLOOR[above] + 0.002
        written.append(("dolls", tuple(layouts.BOWL_ASSET), variant, items))
        # A bridge: the medium and the small bowl, which are equally high, with 2 to 14 mm between their rims.
        items, gap = {**scene, **row}, 0.002 + 0.004 * variant
        reach = {name: scene[name].size[0] / 2 for name in ("bowl_medium", "bowl_small")}
        for name, side in (("bowl_medium", -1), ("bowl_small", 1)):
            items[name] = replace(scene[name], pos=(middle[0] + side * (gap / 2 + reach[name]), middle[1], 0.0005))
        rim = max(scene[name].size[2] for name in reach)
        items["bowl_big"] = replace(scene["bowl_big"], pos=(*off(), 0.0005 + rim + 0.003))
        written.append(("bridge", ("bowl_medium", "bowl_small", "bowl_big"), variant, items))
    paths = []
    for kind, order, variant, items in written:
        path = folder / f"{kind}_{'-'.join(name[5:] for name in order)}_{variant}.json"
        path.write_text(json.dumps(layouts.to_layout(items)))
        paths.append(str(path))
    return paths


def main() -> int:
    from contrib.isaacsim61.parity.run import ROOT, launch

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--variants", type=int, default=4)
    args = parser.parse_args()
    if os.environ.get("OMNI_KIT_ACCEPT_EULA") != "YES":
        sys.exit("Isaac Sim needs OMNI_KIT_ACCEPT_EULA=YES, which accepts NVIDIA's licence.")
    folder = ROOT / "rollouts/steady"
    (folder / "scenes").mkdir(parents=True, exist_ok=True)
    out = folder / "results.json"
    out.unlink(missing_ok=True)
    files = scenes(folder / "scenes", args.variants)
    arguments = ["--task", "stack_bowls_with_blockers", "--episodes", ",".join(files), "--out", str(out)]
    launch("6.1", Path(__file__), arguments, folder / "log.txt", 1500, run_id="steady")
    found = {entry["file"]: entry for entry in (json.loads(out.read_text()) if out.exists() else [])}
    kinds: dict[str, list[str]] = {}
    for file in files:
        kind, order, _ = (stem := Path(file).stem).split("_")
        entry = found.get(stem)
        if entry is None:
            told = "does not stand"
        elif max(entry["settled"]["tilt"].values()) > TOPPLED:
            told = "topples by itself"
        else:
            fell = [k["speed"] for k in entry["knocks"] if max(k["tilt"].values()) > TOPPLED]
            told = f"tilts {max(entry['settled']['tilt'].values()):.0f} deg, " + (
                f"topples at {fell[0]} m/s" if fell else f"stands {KNOCKS[-1]} m/s"
            )
        kinds.setdefault(f"{kind:5s} {order}", []).append(told)
    for kind, told in kinds.items():
        print(kind)
        for line in told:
            print("   ", line)
    return int(len(found) == 0)


if __name__ == "__main__":
    if "--episodes" in sys.argv:
        inside()
    else:
        sys.exit(main())
