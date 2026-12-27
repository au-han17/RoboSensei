"""Measure how the simulated liquid behaves in a cup: how exactly a level reads, and what a solid does to it.

    OMNI_KIT_ACCEPT_EULA=YES ~/anaconda3/envs/dojo6/bin/python -m task.RoboDojo.next_gen.pilots.liquid

For each case some of the bottle's particles are put into the mug and left to settle; then stones are dropped in
one after another. The level is the median, over 5 mm columns that no stone covers, of the highest particle.
Results go to ``rollouts/liquid/<case>.json`` and are printed next to what a volume of water would do.
"""

import json
import math
import os
from pathlib import Path
import sys

from task.RoboDojo.next_gen.pilots import layouts

HERE = Path(__file__).resolve().parent
# Name: the level that the water should have, or None for half of the bottle, the stones, and what the bottle holds.
CASES = {f"water_{mm}": (mm / 1000, (), max(layouts.WATER)) for mm in (15, 20, 25, 30, 38)}
CASES |= {f"half_{layers}": (None, (), layers) for layers in layouts.WATER}
CASES |= {  # what the second mug gets in every scene that is short of water, once the first is at the line
    f"line_{1000 * line:.1f}_{layers}_{stone}": (layouts.WATER[layers] - line, (layouts.STONES[stone],), 33)
    for _, line, layers in layouts.KINDS
    if 2 * line > layouts.WATER[layers]
    for stone in ("small_cube", "cylinder")
}
SHALLOW, PER_THOUSAND = 0.0020, 0.00687  # n thousand particles stand SHALLOW + n x PER_THOUSAND high in a mug (m)
PARTICLE = 18.75e-9  # volume that a particle takes up in the settled liquid (m3)
MUG, MUG_AT, AREA, FLOOR = 15, (0.0, -0.12), 26.42e-4, 0.0381 - 0.032214


def model(size) -> dict:
    """The asset a stone is made of in the scenes, and its scale."""
    asset = layouts.STONE_ASSET[next(name for name, own in layouts.STONES.items() if own == tuple(size))]
    full = (size[0], *size) if len(size) == 2 else size
    scale = [v / own for v, own in zip(full, layouts.FRAMES[asset]["size"], strict=True)]
    _, category, index = asset.split("/")
    return {"category": category, "category_idx": int(index), "scale": scale}


def layout_file(folder: Path, edges, layers: int) -> Path:
    base = Path(os.getcwd()) / "Assets/Eval_Layout/RoboDojo/arx_x5/0/pour_liquid_into_cup_0.json"
    layout = json.loads(base.read_text())
    mug = layout["Rigid"].pop("mug")[0]
    top = layout["Rigid"]["wuliangye"][0]["default_pos"][2] - 0.06
    mug.update(category="mug", category_idx=MUG, default_pos=[*MUG_AT, top + 0.0381], default_ori=[1.0, 0.0, 0.0, 0.0])
    layout["Rigid"]["mug"] = [mug]
    for i, edge in enumerate(edges):
        stone = mug | {"label": f"cube{i}"} | model(edge)
        stone["default_pos"] = [0.25 + 0.08 * i, -0.2, top + edge[-1] / 2]
        stone["physics"] = {"type": "rigid", "mass": layouts.SOLID_DENSITY * layouts.volume(edge)}
        layout["Rigid"].setdefault(stone["category"], []).append(stone)
    bottle = layout["Rigid"]["wuliangye"][0]["default_pos"]
    layout["Fluid"]["wuliangye"] = [layouts.column(entry, bottle, layers) for entry in layout["Fluid"]["wuliangye"]]
    path = folder / f"layout_{layers}_{'_'.join(str(round(1e6 * layouts.volume(e))) for e in edges) or 'none'}.json"
    path.write_text(json.dumps(layout))
    return path


def water(volume: float, edges) -> float:
    """Level of a real liquid with the solids standing on each other in the middle of the mug, in metres."""
    level = 0.0
    for _ in range(200):
        under, bottom = 0.0, 0.0
        for edge in edges:
            under += layouts.footprint(edge) * min(max(level - bottom, 0.0), edge[-1])
            bottom += edge[-1]
        level = (volume + under) / AREA
    return level


def inside() -> None:
    import numpy as np
    import torch

    from task.RoboDojo.next_gen.pilots import kit, water as waters
    from task.RoboDojo.next_gen.pilots.moves import rotation_of

    out = Path(kit.args.out)
    files = {i: str(layout_file(out, *CASES[name][1:])) for i, name in enumerate(kit.EPISODES)}

    def measure(env, index: int) -> None:
        name = kit.EPISODES[index]
        height, edges, _ = CASES[name]
        manager = env.scene_manager
        fluid = next(iter(manager._fluid_objects[0].values()))
        things = {
            obj.instance_config["label"]: obj
            for obj in manager._rigid_and_dynamic_objects[0].values()
            if obj.instance_config.get("label")
        }
        points = np.asarray(fluid.get_particle_positions()[0], dtype=float)
        local = np.asarray(fluid.point_instancer.ComputeLocalToWorldTransform(0)) if points.size else np.eye(4)
        world = points @ local[:3, :3] + local[3, :3]
        near = np.sort(np.linalg.norm(world[:400, None] - world[None, :], axis=2), axis=1)[:, 1]
        spacing = float(np.median(near))
        mug = np.asarray(things["cup"].get_world_pose()[0].cpu(), dtype=float).reshape(-1)
        axis, floor = mug[:2] + (-0.0136, 0.0), mug[2] - 0.032214
        count = round(len(world) / 2 if height is None else 1000 * (height - SHALLOW) / PER_THOUSAND)
        pitch = PARTICLE ** (1 / 3)
        grid = np.arange(-0.0255, 0.0256, pitch)
        rows = [(x, y) for x in grid for y in grid if math.hypot(x, y) < 0.0262]
        lattice = [(axis[0] + x, axis[1] + y, floor + 0.003 + k * pitch) for k in range(60) for x, y in rows][:count]
        bottle = json.loads(Path(files[index]).read_text())["Rigid"]["wuliangye"][0]["default_pos"]
        beside = int((np.hypot(*(world[:, :2] - bottle[:2]).T) > 0.045).sum())
        world[:count] = lattice
        inverse = np.linalg.inv(local)
        fluid.set_particle_positions((world @ inverse[:3, :3] + inverse[3, :3]).astype(np.float32))

        def read(cubes) -> dict:
            now = np.asarray(fluid.get_particle_positions()[0], dtype=float) @ local[:3, :3] + local[3, :3]
            rel = now - (*axis, floor)
            within = rel[waters.inside(rel)]
            tops = waters.tops(within, cubes)
            return {
                "level": float(np.median(tops)),
                "spread": float(np.percentile(tops, 90) - np.percentile(tops, 10)),
                "inside": len(within),
            }

        def settle(cubes=(), rounds=8) -> dict:
            for _ in range(500):
                env.sim_step(render=False)
            found = []
            for _ in range(rounds):
                for _ in range(25):
                    env.sim_step(render=False)
                found.append(read(cubes))
            levels = [f["level"] for f in found]
            return {
                "level_mm": round(1000 * float(np.mean(levels)), 2),
                "level_varies_mm": round(1000 * float(np.ptp(levels)), 2),
                "surface_spread_mm": round(1000 * float(np.mean([f["spread"] for f in found])), 2),
                "particles_inside": int(np.mean([f["inside"] for f in found])),
            }

        result = {"case": name, "particles": len(world), "moved": count, "spacing_mm": round(1000 * spacing, 2)}
        result["beside_the_bottle"] = beside
        result["water_mm"] = [round(1000 * water(count * PARTICLE, edges[:i]), 1) for i in range(len(edges) + 1)]
        result["liquid"] = settle()
        cubes = []
        for i, edge in enumerate(edges):
            cube = things[f"cube{i}"]
            # The fingers do not fit into the mug beside a solid, so it falls the last centimetres.
            start = torch.tensor([*axis, floor + 0.0688 - 0.025 + 0.03 * i + edge[-1] / 2], dtype=torch.float32)
            cube.set_world_pose(position=start, orientation=torch.tensor([1.0, 0.0, 0.0, 0.0]))
            cube.set_linear_velocity(torch.zeros(3))
            cube.set_angular_velocity(torch.zeros(3))
            for _ in range(500):
                env.sim_step(render=False)
            cubes = []
            for j in range(i + 1):
                at, facing = things[f"cube{j}"].get_world_pose()
                at, facing = (np.asarray(v.cpu(), dtype=float).reshape(-1) for v in (at, facing))
                cubes.append((at - (*axis, floor), rotation_of(facing), edges[j]))
            result[f"with_{i + 1}_cubes"] = settle(cubes) | {
                "cube_bottoms_mm": [round(1000 * (c[0][2] - c[2][-1] / 2), 1) for c in cubes],
                "cube_off_axis_mm": [round(1000 * math.hypot(c[0][0], c[0][1]), 1) for c in cubes],
                "cube_leans_deg": [round(math.degrees(math.acos(min(1.0, c[1][2, 2]))), 1) for c in cubes],
            }
        (out / f"{name}.json").write_text(json.dumps(result, indent=1))
        print("[rollout]", json.dumps(result), flush=True)

    kit.run(measure, list(files), files)


def main() -> int:
    from contrib.isaacsim61.parity.run import ROOT, launch

    out = ROOT / "rollouts/liquid"
    out.mkdir(parents=True, exist_ok=True)
    names = sys.argv[1].split(",") if len(sys.argv) > 1 else list(CASES)
    for name in names:
        (out / f"{name}.json").unlink(missing_ok=True)
    arguments = ["--task", "pour_liquid_into_cup", "--episodes", ",".join(names), "--out", str(out)]
    launch("6.1", HERE / "liquid.py", arguments, out / "log.txt", 6000, run_id="liquid")
    for name in names:
        path = out / f"{name}.json"
        if not path.exists():
            print(f"MISSING {name}")
            continue
        print(json.dumps(json.loads(path.read_text())))
    return 0


if __name__ == "__main__":
    if "--episodes" in sys.argv:
        inside()
    else:
        sys.exit(main())
