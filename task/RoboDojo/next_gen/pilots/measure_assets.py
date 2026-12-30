"""Measure how the pilots' assets lie on a surface and write ``asset_frames.json``.

    OMNI_KIT_ACCEPT_EULA=YES python -m task.RoboDojo.next_gen.pilots.measure_assets     # needs pxr, not the simulator

The rest frame of an asset has its longer side along x and its underside on z = 0, centred under its outline.
For each asset the file holds the rotation from the asset's own axes to the rest frame, where the asset's origin
lies in that frame, and the size of the outline. Layouts place assets with it and the recorder reads poses
back with it, so both speak of the same point of an object.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from pxr import Usd, UsdGeom

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parents[3] / "Assets/Object/RoboDojo"
OUTPUT = HERE / "asset_frames.json"
UPRIGHT = (1.0, 0.0, 0.0, 0.0)
QUARTER = (0.70710678, 0.0, 0.0, 0.70710678)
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


def mesh_points(asset: str) -> np.ndarray:
    kind, category, index = asset.split("/")
    folder = ASSETS / kind / category / f"{int(index):05d}"
    stage = Usd.Stage.Open(str(next(iter(sorted(folder.glob("object.usd*"))))))
    points = []
    for prim in stage.Traverse():
        if prim.IsA(UsdGeom.Mesh):
            local = UsdGeom.Mesh(prim).GetPointsAttr().Get()
            if local:
                matrix = np.array(UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0))
                points.append(np.array(local, dtype=float) @ matrix[:3, :3] + matrix[3, :3])
    return np.concatenate(points)


def main() -> None:
    frames = {}
    for asset, rotations in REST.items():
        turn = np.array(UPRIGHT)
        for step in rotations:
            turn = product(step, turn)
        points = rotate(turn, mesh_points(asset))
        low, high = points.min(axis=0), points.max(axis=0)
        frames[asset] = {
            "rotation": [round(float(v), 8) for v in turn],
            "origin": [round(float(v), 5) for v in (-(low[0] + high[0]) / 2, -(low[1] + high[1]) / 2, -low[2])],
            "size": [round(float(v), 5) for v in high - low],
        }
        print(f"{asset:32s} size {frames[asset]['size']} origin {frames[asset]['origin']}")
    OUTPUT.write_text(json.dumps(frames, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
