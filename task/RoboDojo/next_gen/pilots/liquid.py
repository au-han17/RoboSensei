"""Measure how the simulated liquid behaves in a cup: how exactly a level reads, and what a block does to it.

    OMNI_KIT_ACCEPT_EULA=YES ~/anaconda3/envs/dojo6/bin/python -m task.RoboDojo.next_gen.pilots.liquid [case,case]

A case can be given by how its name begins, as in ``second``.

For each case some of the bottle's particles are put into the mug and left to settle; then blocks are dropped in
one after another. The level is the median, over 5 mm columns that no block covers, of the highest particle.
Results go to ``rollouts/liquid/<case>.json``.
"""

import json
import math
import os
from pathlib import Path
import sys
import time

from task.RoboDojo.next_gen.pilots import layouts

HERE = Path(__file__).resolve().parent
SIZES = {kind: (layouts.BLOCK_SIDE, layouts.BLOCK_SIDE, height) for kind, height in layouts.BLOCK_HEIGHT.items()}
LINE = 0.0570  # about where the lines are


def case(water: float | None, layers: int, *kinds: str, dry: bool = False, **drop) -> dict:
    """``water`` is the level it should have by itself (None: half of the bottle), ``kinds`` the blocks from below. Dry
    means that they lie in the mug before the water comes. ``at`` and ``yaw`` say how each block is let go."""
    return {"water": water, "layers": layers, "blocks": [(kind, SIZES[kind]) for kind in kinds], "dry": dry} | drop


CASES = {f"half_{layers}": case(None, layers) for layers in range(23, 35)}
_SETS = (("small",), ("big",), ("small", "small"), ("small", "big"), ("big", "small"), ("small", "small", "big"))
CASES |= {  # every set of blocks that a mug can get, into standing water and under it, with the water ending near the line
    f"{'dry' if dry else 'wet'}_{'_'.join(kinds)}": case(
        LINE - sum(layouts.raises_by(SIZES[kind]) for kind in kinds), 34, *kinds, dry=dry
    )
    for dry in (False, True)
    for kinds in _SETS
}


def in_the_scenes() -> dict[str, dict]:
    """What the mugs of the scenes come to, for the amounts of water that occur there: the second mug, which got what was
    left when the first one was full, with every set of blocks that comes near the line. Where all three are needed, the
    two mugs with the blocks shared out and in before the water."""
    found, small = {}, layouts.raises_by(SIZES["small"])
    for _, short, layers in layouts.SHORT_BY:
        water = layouts.WATER_PER_LAYER * layers
        line = (water + short * small) / 2
        off = {
            name: abs(sum(layouts.raises_by(SIZES[block.split("_")[1]]) for block in blocks) - short * small)
            for name, blocks in layouts.BLOCK_SETS.items()
        }
        for name in sorted(off, key=off.get):
            if off[name] > (1.0 if short < 2.5 else 1.3) * small:
                continue
            kinds = [block.split("_")[1] for block in layouts.BLOCK_SETS[name]]
            found[f"second_{short:.2f}_{layers}_{name}"] = case(water - line, 34, *kinds, line=line)
        if short > 4:
            for kinds in (("big",), ("small", "small")):
                alone = line + (4 - short) * small / 2 - 2 * small
                found[f"shared_{short:.2f}_{layers}_{'_'.join(kinds)}"] = case(alone, 34, *kinds, dry=True, line=line)
    return found


CASES |= in_the_scenes()
CASES |= {  # let go that many millimetres beside the axis with a corner ahead, where it has the least room: 3.4 mm
    f"aside_{kind}_{off}": case(LINE - layouts.raises_by(SIZES[kind]), 34, kind, at=((0.0, off / 1000),), yaw=(45,))
    for kind in SIZES
    for off in (2, 3, 4, 5)
}
PARTICLE = 18.75e-9  # volume that a particle takes up in the settled liquid (m3)
MUG, MUG_AT = 15, (0.0, -0.12)


def model(kind: str, size) -> dict:
    """The asset a block is made of in the scenes, and its scale."""
    asset = layouts.BLOCK_ASSET[kind]
    scale = [v / own for v, own in zip(size, layouts.FRAMES[asset]["size"], strict=True)]
    _, category, index = asset.split("/")
    return {"category": category, "category_idx": int(index), "scale": scale}


def layout_file(folder: Path, name: str) -> Path:
    base = Path(os.getcwd()) / "Assets/Eval_Layout/RoboDojo/arx_x5/0/pour_liquid_into_cup_0.json"
    layout = json.loads(base.read_text())
    mug = layout["Rigid"].pop("mug")[0]
    top = layout["Rigid"]["wuliangye"][0]["default_pos"][2] - 0.06
    mug.update(category="mug", category_idx=MUG, default_ori=[1.0, 0.0, 0.0, 0.0], scale=list(layouts.MUG_SCALE))
    mug["default_pos"] = [*MUG_AT, top + layouts.MUG_ORIGIN]
    layout["Rigid"]["mug"] = [mug]
    for i, (kind, edge) in enumerate(CASES[name]["blocks"]):
        stone = mug | {"label": f"cube{i}"} | model(kind, edge)
        stone["default_pos"] = [0.25 + 0.08 * i, -0.2, top + edge[-1] / 2]
        density = CASES[name].get("density", layouts.BLOCK_DENSITY)
        stone["physics"] = {"type": "rigid", "mass": density * layouts.volume(edge)}
        layout["Rigid"].setdefault(stone["category"], []).append(stone)
    bottle = layout["Rigid"]["wuliangye"][0]["default_pos"]
    liquid = json.loads(layouts.LIQUID.read_text(encoding="utf-8"))
    layout["Fluid"]["wuliangye"] = [layouts.column(liquid, bottle, CASES[name]["layers"])]
    path = folder / f"layout_{name}.json"
    path.write_text(json.dumps(layout))
    return path


def inside() -> None:
    import numpy as np
    import torch

    from task.RoboDojo.next_gen.pilots import kit, water as waters
    from task.RoboDojo.next_gen.pilots.moves import rotation_of

    out = Path(kit.args.out)
    files = {i: str(layout_file(out, name)) for i, name in enumerate(kit.EPISODES)}

    def measure(env, index: int) -> None:
        name = kit.EPISODES[index]
        alone, edges = CASES[name]["water"], [size for _, size in CASES[name]["blocks"]]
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
        axis, floor = mug[:2] + layouts.MUG_AXIS, mug[2] - layouts.MUG_ORIGIN + layouts.MUG_FLOOR
        began, pitch = time.time(), PARTICLE ** (1 / 3)
        count = round(len(world) / 2 if alone is None else alone / layouts.PER_PARTICLE)
        room = layouts.MUG_RADIUS - 0.0025
        grid = np.arange(-math.floor(room / pitch), math.floor(room / pitch) + 1) * pitch
        rows = [(x, y) for x in grid for y in grid if math.hypot(x, y) < room]
        bottle = json.loads(Path(files[index]).read_text())["Rigid"]["wuliangye"][0]["default_pos"]
        beside = int((np.hypot(*(world[:, :2] - bottle[:2]).T) > 0.045).sum())
        inverse = np.linalg.inv(local)

        def drop(i: int) -> list:
            """Let go of a block above the mug, as a hand does, and see where it and those before it come to rest."""
            aside, yaw = CASES[name].get("at", ((0.0, 0.0),) * 3)[i], math.radians(CASES[name].get("yaw", (0, 0, 0))[i])
            height = floor + layouts.MUG_DEPTH + 0.002 + edges[i][-1] / 2
            start = torch.tensor([axis[0] + aside[0], axis[1] + aside[1], height], dtype=torch.float32)
            facing = torch.tensor([math.cos(yaw / 2), 0.0, 0.0, math.sin(yaw / 2)], dtype=torch.float32)
            things[f"cube{i}"].set_world_pose(position=start, orientation=facing)
            things[f"cube{i}"].set_linear_velocity(torch.zeros(3))
            things[f"cube{i}"].set_angular_velocity(torch.zeros(3))
            for _ in range(500):
                env.sim_step(render=False)
            found = []
            for j in range(i + 1):
                at, facing = things[f"cube{j}"].get_world_pose()
                at, facing = (np.asarray(v.cpu(), dtype=float).reshape(-1) for v in (at, facing))
                found.append((at - (*axis, floor), rotation_of(facing), edges[j]))
            return found

        def fill(cubes=()) -> None:
            """Put the water into the mug, around and above the blocks that lie there."""
            points = np.array([(x, y, 0.003 + k * pitch) for k in range(60) for x, y in rows])
            for centre, turned, size in cubes:
                points = points[(np.abs((points - centre) @ turned) > np.array(size) / 2 + 0.0015).any(axis=1)]
            world[:count] = points[:count] + (*axis, floor)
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

        corners = np.array([(x, y, z) for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (-0.5, 0.5)])

        def where(cubes) -> dict:
            return {
                "bottoms_mm": [round(1000 * (c[0][2] - c[2][-1] / 2), 1) for c in cubes],
                "off_axis_mm": [round(1000 * math.hypot(c[0][0], c[0][1]), 1) for c in cubes],
                "tops_mm": [
                    round(1000 * float((c[0] + corners @ np.diag(c[2]) @ c[1].T)[:, 2].max()), 1) for c in cubes
                ],
                "leans_deg": [round(math.degrees(math.acos(min(1.0, c[1][2, 2]))), 1) for c in cubes],
            }

        result = {"case": name, "particles": len(world), "moved": count, "spacing_mm": round(1000 * spacing, 2)}
        result |= {"beside_the_bottle": beside, "line_mm": round(1000 * CASES[name].get("line", LINE), 2)}
        cubes = []
        if CASES[name]["dry"]:
            for i in range(len(edges)):
                cubes = drop(i)
        fill(cubes)
        result["liquid"] = settle(cubes)
        for i in range(len(edges) if not CASES[name]["dry"] else 0):
            cubes = drop(i)
            result[f"with_{i + 1}"] = settle(cubes) | where(cubes)
        if CASES[name]["dry"]:
            result[f"with_{len(edges)}"] = result["liquid"] | where(cubes)
        alone = alone if CASES[name]["dry"] else result["liquid"]["level_mm"] / 1000
        result["raised_mm"] = [round(result[key]["level_mm"] - 1000 * alone, 2) for key in result if key[:5] == "with_"]
        rel = np.asarray(fluid.get_particle_positions()[0], dtype=float) @ local[:3, :3] + local[3, :3] - (*axis, floor)
        poses = {f"block{j}": np.concatenate([c[0], c[1].ravel(), c[2]]) for j, c in enumerate(cubes)}
        poured = rel[:count]
        np.savez_compressed(
            out / f"{name}.npz", water=rel[waters.inside(rel)], lost=poured[~waters.inside(poured)], **poses
        )
        result["took_s"] = round(time.time() - began, 1)
        (out / f"{name}.json").write_text(json.dumps(result, indent=1))
        print("[rollout]", json.dumps(result), flush=True)

    kit.run(measure, list(files), files)


def main() -> int:
    from contrib.isaacsim61.parity.run import ROOT, launch

    out = ROOT / "rollouts/liquid"
    out.mkdir(parents=True, exist_ok=True)
    wanted = tuple(sys.argv[1].split(",")) if len(sys.argv) > 1 else ("",)
    names = [name for name in CASES if name.startswith(wanted)]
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
