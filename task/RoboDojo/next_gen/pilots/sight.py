"""How much of an object the three cameras show while the arms are at rest.

    python -m task.RoboDojo.next_gen.pilots.sight align_blocks_tri_plane --seeds 200

The head camera looks down between the arms, which hide a part of the table at the start of an episode. Object
outlines are projected into each camera and compared with ``arms_at_rest.png``: head, left and right wrist side by
side, white where the start images show something other than the table. ``--mask rollouts/look`` makes it from the images of
``look.py``: the median of many scenes shows the arms without the objects. What one object hides of another is not
counted.
"""

from __future__ import annotations

import argparse
from functools import lru_cache
from pathlib import Path

import numpy as np

from task.RoboDojo.next_gen.pilots import layouts

MASK = Path(__file__).with_name("arms_at_rest.png")
SIZE = (640, 480)
# Focal length in pixels, position above the table's frame, and how far the camera looks below the horizontal.
CAMERAS = {
    "cam_head": (288.13, (0.0, -0.41, 0.543), 60.0),
    "cam_left_wrist": (397.04, (-0.2996, -0.2675, 0.2074), 30.0),
    "cam_right_wrist": (397.04, (0.2996, -0.2675, 0.2074), 30.0),
}


@lru_cache(maxsize=1)
def hidden() -> dict[str, np.ndarray]:
    from PIL import Image

    whole = np.asarray(Image.open(MASK).convert("L")) > 127
    return {name: whole[:, i * SIZE[0] : (i + 1) * SIZE[0]] for i, name in enumerate(CAMERAS)}


def project(camera: str, points: np.ndarray) -> np.ndarray:
    """Pixels (column, row) of points in the frame of the pilots; NaN behind the camera."""
    focal, position, below = CAMERAS[camera]
    c, s = np.cos(np.radians(below)), np.sin(np.radians(below))
    x, y, z = (np.asarray(points, dtype=float) - position).T
    ahead, up = c * y - s * z, s * y + c * z
    ahead = np.where(ahead > 0.02, ahead, np.nan)
    return np.stack([SIZE[0] / 2 + focal * x / ahead, SIZE[1] / 2 - focal * up / ahead], axis=1)


def _top(item: layouts.Item) -> np.ndarray:
    """Points spread over the top of an object, which for flat things is all there is to see."""
    points = []
    for part in item.parts:
        low, high = part.min(axis=0), part.max(axis=0)
        grid = np.stack(np.meshgrid(*(np.linspace(a, b, 15) for a, b in zip(low, high, strict=True))), axis=-1)
        points.append(grid.reshape(-1, 2)[layouts._within(grid.reshape(-1, 2), part)])
    flat = np.concatenate(points)
    return np.column_stack([flat, np.full(len(flat), item.top)])


def shown(item: layouts.Item, beyond: float = -1.0) -> dict[str, float]:
    """Share of the object's top that each camera sees. ``beyond=0.25`` looks at the last quarter of its length only."""
    points, found = _top(item), {}
    points = points[(points[:, :2] - np.array(item.pos[:2])) @ item.rotation[:, 0] > beyond * item.size[0]]
    for camera, mask in hidden().items():
        pixels = project(camera, points)
        with np.errstate(invalid="ignore"):
            inside = (pixels >= 0).all(axis=1) & (pixels[:, 0] < SIZE[0]) & (pixels[:, 1] < SIZE[1])
        rows, columns = pixels[inside, 1].astype(int), pixels[inside, 0].astype(int)
        found[camera] = float((~mask[rows, columns]).sum()) / len(points)
    return found


def make_mask(folder: Path) -> None:
    from PIL import Image
    from scipy import ndimage

    whole = Image.new("1", (SIZE[0] * len(CAMERAS), SIZE[1]))
    for i, camera in enumerate(CAMERAS):
        images = [np.asarray(Image.open(path).convert("RGB")) for path in sorted(folder.glob(f"*/seed*_{camera}.png"))]
        if len(images) < 20:
            raise SystemExit(f"{folder}: {len(images)} images of {camera}, too few to tell the arms from the objects")
        pixels = np.median(images, axis=0).astype(int)
        grey = pixels.max(axis=2) - pixels.min(axis=2) < 28  # the table is brown; arms, floor and walls are grey
        mask = ndimage.binary_closing(ndimage.binary_opening(np.pad(grey, 8, mode="edge")), iterations=4)[8:-8, 8:-8]
        whole.paste(Image.fromarray(mask), (i * SIZE[0], 0))
    whole.save(MASK, optimize=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pilots", nargs="*", default=sorted(layouts.PILOTS))
    parser.add_argument("--seeds", type=int, default=100)
    parser.add_argument("--mask", type=Path, help="folder of look.py to make the mask from")
    args = parser.parse_args()
    if args.mask:
        make_mask(args.mask)
    for pilot in args.pilots:
        print(f"{pilot}: share of each object that at least one camera shows at the start, {args.seeds} seeds")
        scenes = [layouts.sample(pilot, seed) for seed in range(args.seeds)]
        for name in scenes[0]:
            best = np.array([max(shown(scene[name]).values()) for scene in scenes])
            head = np.array([shown(scene[name])["cam_head"] for scene in scenes])
            print(
                f"  {name:16s} worst {best.min():.2f}, below 0.6 on {(best < 0.6).mean():4.0%} of seeds"
                f" (head camera alone: worst {head.min():.2f}, below 0.6 on {(head < 0.6).mean():4.0%})"
            )


if __name__ == "__main__":
    main()
