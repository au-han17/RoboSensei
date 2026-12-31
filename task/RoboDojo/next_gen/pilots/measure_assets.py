"""Measure how the pilots' assets lie on a surface and write ``asset_frames.json``.

    OMNI_KIT_ACCEPT_EULA=YES python -m task.RoboDojo.next_gen.pilots.measure_assets     # needs pxr, not the simulator

The rest frame of an asset has its longer side along x and its underside on z = 0, centred under its outline.
For each asset the file holds the rotation from the asset's own axes to the rest frame, where the asset's origin
lies in that frame, and the size of the outline. Layouts place assets with it and the recorder reads poses
back with it, so both speak of the same point of an object.

    python -m task.RoboDojo.next_gen.pilots.measure_assets Rigid/cup/1 --lies over --as hollow

measures an asset for one task and writes it, with its shape for the check of what a hand touches (``touch.py``), to a file
of its own in ``measured/``. It is found there without any further entry.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from pxr import Usd, UsdGeom

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parents[3] / "Assets/Object/RoboDojo"
OWN = HERE.parents[1] / "objects"  # made by shapes_of_our_own.py
OUTPUT = HERE / "asset_frames.json"
UPRIGHT = (1.0, 0.0, 0.0, 0.0)
QUARTER = (0.70710678, 0.0, 0.0, 0.70710678)
LIES = {
    "upright": UPRIGHT,
    "quarter": QUARTER,
    "over": (0.0, 1.0, 0.0, 0.0),
    "side": (0.70710678, 0.70710678, 0.0, 0.0),
}
# asset: rotations (w, x, y, z) applied one after the other. A lying pose is the one of the saved base layouts.
REST = {
    "Rigid/block/7": [UPRIGHT],
    "Rigid/block/20": [UPRIGHT],
    "Rigid/minus/0": [UPRIGHT],
    "Rigid/triangular_prism/0": [UPRIGHT],
    "Geometry/laptop_stand/1": [UPRIGHT],
    "Rigid/t/0": [UPRIGHT],
    "Geometry/t_cushion/0": [UPRIGHT],
    "Rigid/box/0": [QUARTER],
    "Rigid/shoe/6": [UPRIGHT],
    "Rigid/electric_toothbrush/0": [(0.70710678, -0.70710678, 0.0, 0.0), QUARTER],
    "Rigid/car/8": [UPRIGHT],
    "Rigid/hammer/2": [QUARTER],
    "Rigid/power_bank/2": [QUARTER],
    "Rigid/correction_tape/0": [UPRIGHT],
    "Rigid/bowl/1": [UPRIGHT],
    "Rigid/bowl/2": [UPRIGHT],
    "Rigid/bowl/11": [UPRIGHT],
    "Rigid/matryoshka_dolls/0": [UPRIGHT],
    "Rigid/matryoshka_dolls/1": [UPRIGHT],
    "Rigid/matryoshka_dolls/2": [UPRIGHT],
    "Rigid/matryoshka_dolls/3": [UPRIGHT],
    "Rigid/matryoshka_dolls/4": [UPRIGHT],
    "Geometry/cube_cushion/1": [UPRIGHT],
    "Rigid/mug/15": [UPRIGHT],
    "Rigid/wuliangye/0": [UPRIGHT],
}


def product(a, b) -> np.ndarray:
    """Quaternion of rotation ``b`` followed by ``a``."""
    aw, av, bw, bv = a[0], np.array(a[1:]), b[0], np.array(b[1:])
    return np.array([aw * bw - av @ bv, *(aw * bv + bw * av + np.cross(av, bv))])


def rotate(q, points: np.ndarray) -> np.ndarray:
    w, v = q[0], np.array(q[1:])
    return points + 2.0 * np.cross(v, np.cross(v, points) + w * points)


def file_of(asset: str) -> Path:
    kind, category, index = asset.split("/")
    folders = [root / kind / category / f"{int(index):05d}" for root in (ASSETS, OWN)]
    return next(file for folder in folders for file in sorted(folder.glob("object.usd*")))


def mesh_points(asset: str) -> np.ndarray:
    stage, points = Usd.Stage.Open(str(file_of(asset))), []
    for prim in stage.Traverse():
        local = None
        if prim.IsA(UsdGeom.Mesh):
            local = UsdGeom.Mesh(prim).GetPointsAttr().Get()
        elif prim.IsA(UsdGeom.Cube):
            half = UsdGeom.Cube(prim).GetSizeAttr().Get() / 2
            local = [(x, y, z) for x in (-half, half) for y in (-half, half) for z in (-half, half)]
        if local:
            matrix = np.array(UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0))
            points.append(np.array(local, dtype=float) @ matrix[:3, :3] + matrix[3, :3])
    return np.concatenate(points)


def frame_of(asset: str, rotations) -> dict:
    turn = np.array(UPRIGHT)
    for step in rotations:
        turn = product(step, turn)
    points = rotate(turn, mesh_points(asset))
    low, high = points.min(axis=0), points.max(axis=0)
    return {
        "rotation": [round(float(v), 8) for v in turn],
        "origin": [round(float(v), 5) for v in (-(low[0] + high[0]) / 2, -(low[1] + high[1]) / 2, -low[2])],
        "size": [round(float(v), 5) for v in high - low],
    }


def for_one_task(asset: str, rotations, shape: str) -> Path:
    from task.RoboDojo.next_gen.pilots import touch

    found = {"frame": frame_of(asset, rotations)}
    if shape == "long":
        found["long"] = touch._long(asset, frame=found["frame"])
    elif shape != "box":
        found["round"] = touch._round(asset, shape == "hollow", found["frame"])
    kind, category, index = asset.split("/")
    file = HERE / "measured" / f"{kind}.{category}.{int(index)}.json"
    file.parent.mkdir(exist_ok=True)
    rows = ",\n".join(f' "{key}": {json.dumps(value)}' for key, value in found.items())
    file.write_text(f"{{\n{rows}\n}}\n", encoding="utf-8")
    return file


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("assets", nargs="*", help="for one task, such as Rigid/cup/1; none: the common table again")
    parser.add_argument(
        "--lies", default="upright", help="upright, quarter, over (upside down), side or w,x,y,z; a+b: b after a"
    )
    parser.add_argument("--as", dest="shape", choices=("box", "round", "hollow", "long"), default="box")
    args = parser.parse_args()
    steps = [LIES[step] if step in LIES else tuple(map(float, step.split(","))) for step in args.lies.split("+")]
    for asset in args.assets:
        file = for_one_task(asset, steps, args.shape)
        print(file.name, file.read_text(encoding="utf-8"))
    if args.assets:
        return
    frames = {}
    for asset, rotations in REST.items():
        frames[asset] = frame_of(asset, rotations)
        print(f"{asset:32s} size {frames[asset]['size']} origin {frames[asset]['origin']}")
    OUTPUT.write_text(json.dumps(frames, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
