"""Which stacks of the three bowls stand by themselves in Isaac Sim 6.1, and which survive a knock?

    OMNI_KIT_ACCEPT_EULA=YES ~/anaconda3/envs/dojo6/bin/python -m task.RoboDojo.next_gen.pilots.steady [--only dolls]
        [--limit 0.3]

"Steady" is a word of the instruction of the bowls pilot, so it is measured: every order of the bowls, every order with the
dolls left inside, and the big bowl across the rims of the two others, which stand side by side, is set up a few
millimetres off centre, let go, and then knocked harder and harder, by giving the lowest bowl a speed. No cameras, no robot
motion. Writes ``rollouts/steady/results.json``.

With ``--limit`` the simulator may push bowls and dolls that overlap apart by no more than that speed, in m/s, as in the
pack task: what falls then does not fall because the simulator shot it up. Writes ``results_<limit>.json``.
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
FELL_OFF = 40.0  # mm from the middle of the bowl below


def inside() -> None:
    import numpy as np
    import torch

    from task.RoboDojo.next_gen.pilots import kit

    files, out = kit.EPISODES, Path(kit.args.out)
    from env.scene_manager.layout_manager import LayoutManager  # only once ``kit`` has started the simulator

    if kit.args.note:
        from task.RoboDojo.next_gen.pilots import layouts

        own = {"max_depenetration_velocity": float(kit.args.note)}
        things = [n for n in layouts.sample("stack_bowls_with_blockers", 0) if n.startswith(("bowl", "doll"))]
        make_env = kit.client.create_eval_env

        def limited(*given, **named):
            env = make_env(*given, **named)
            known = env.scene_manager.physics_overrides
            env.scene_manager.set_physics_overrides(known | {n: known.get(n, {}) | own for n in things})
            return env

        kit.client.create_eval_env = limited

    check = LayoutManager.check_layout_stability

    def accepted(manager, env, **options):
        """RoboDojo discards a scene in which something topples while it settles. Here that is the answer."""
        check(manager, env, **options)
        env.success[0], env.end_flag[0] = True, False
        return True, []

    LayoutManager.check_layout_stability = accepted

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
        for number, speed in enumerate(KNOCKS if max(seen["settled"]["tilt"].values()) <= TOPPLED else ()):
            angle = 2.4 * number
            velocity = [speed * np.cos(angle), speed * np.sin(angle), 0.0, 0.0, 0.0, 0.0]
            lowest.set_velocities(torch.tensor([velocity], dtype=torch.float32, device=lowest._device))
            for _ in range(AFTER):
                env.sim_step(render=False)
            seen["knocks"].append({"speed": speed, **look()})
            if max(seen["knocks"][-1]["tilt"].values()) > TOPPLED:
                break
        known = json.loads(out.read_text()) if out.exists() else []
        known = [entry for entry in known if entry["file"] != seen["file"]]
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
        # As they would be stacked by someone who leaves the dolls where they are: a bowl comes down on the head of the doll
        # below it, or on the bowl, whichever is higher.
        inside = {"bowl_big": "doll_in_big", "bowl_medium": "doll_in_medium"}
        for order in permutations(layouts.BOWL_ASSET):
            items, height = dict(scene), 0.0005
            for place, name in enumerate(order):
                if place:
                    head = scene[doll].pos[2] + scene[doll].size[2] if (doll := inside.get(order[place - 1])) else 0.0
                    height += max(seat(name, order[place - 1]) + 0.003, head + 0.002)
                at = off() if place else middle
                items[name] = replace(scene[name], pos=(*at, height))
                if name in inside:
                    items[inside[name]] = replace(scene[inside[name]], pos=(*at, height + scene[inside[name]].pos[2]))
            written.append(("dolls", order, variant, items))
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


def verdict(entry: dict | None) -> str:
    """How a stack ended, in words. In a bridge the two lower bowls stand side by side, so only the tilt tells there."""
    if entry is None:
        return "no result"
    leans, bridge = max(entry["settled"]["tilt"].values()), entry["file"].startswith("bridge")
    fell = 0 if bridge else sum(off > FELL_OFF for off, _ in entry["settled"]["off_and_up_mm"])
    if leans > TOPPLED or fell:
        return f"does not stand: {fell} fell off, tilts {entry['settled']['tilt']}"
    toppled = [knock["speed"] for knock in entry["knocks"] if max(knock["tilt"].values()) > TOPPLED]
    return f"tilts {leans:.0f} deg, " + (f"topples at {toppled[0]} m/s" if toppled else f"stands {KNOCKS[-1]} m/s")


def main() -> int:
    from contrib.isaacsim61.parity.run import ROOT, launch

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--variants", type=int, default=4)
    parser.add_argument("--only", choices=("order", "dolls", "bridge"), help="try only these and keep what is known")
    parser.add_argument("--limit", default="", help="speed at which overlapping things are pushed apart at most, m/s")
    parser.add_argument("--show", action="store_true", help="try nothing, only say again what is known")
    args = parser.parse_args()
    if not args.show and os.environ.get("OMNI_KIT_ACCEPT_EULA") != "YES":
        sys.exit("Isaac Sim needs OMNI_KIT_ACCEPT_EULA=YES, which accepts NVIDIA's licence.")
    folder = ROOT / "rollouts/steady"
    (folder / "scenes").mkdir(parents=True, exist_ok=True)
    out = folder / (f"results_{args.limit}.json" if args.limit else "results.json")
    if not (args.only or args.show):
        out.unlink(missing_ok=True)
    files = [
        file for file in scenes(folder / "scenes", args.variants) if (args.only or "") in Path(file).stem.split("_")[0]
    ]
    if not args.show:
        arguments = ["--task", "stack_bowls_with_blockers", "--episodes", ",".join(files), "--out", str(out)]
        arguments += ["--note", args.limit] if args.limit else []
        launch("6.1", Path(__file__), arguments, folder / "log.txt", 1500, run_id="steady")
    found = {entry["file"]: entry for entry in (json.loads(out.read_text()) if out.exists() else [])}
    kinds: dict[str, list[str]] = {}
    for file in files:
        kind, order, _ = (stem := Path(file).stem).split("_")
        kinds.setdefault(f"{kind:6s} {order}", []).append(verdict(found.get(stem)))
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
