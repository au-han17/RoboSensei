"""What happened while time passed, as one picture: frames of the head camera side by side, in the order they came in.

A frame keeps the size it has in ``look``, so what can be read there can be read here. Only the strip below the near
edge of the table is cut off, where the robot's own arms begin.
"""

from __future__ import annotations

import io

import numpy as np
from PIL import Image, ImageDraw, ImageFont

WIDE, HIGH = 2048, 768  # a picture of this size reaches a model as it is; larger ones may be shrunk on the way
ROWS = 360  # of a frame of 480: from the wall behind the table to 33 cm in front of its middle
BAR, GAP = 18, 4  # strip with number and time above each frame, and the white line between frames
FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"


def pick(seen: list[tuple[float, np.ndarray]], every: float) -> list[tuple[float, np.ndarray]]:
    """One frame per ``every`` seconds, counted from the first one, and the last in any case."""
    begin, end, chosen = seen[0][0], seen[-1][0], []
    for k in range(1, int((end - begin) / every + 0.5) + 1):
        chosen.append(min(range(len(seen)), key=lambda i: abs(seen[i][0] - begin - k * every)))
    return [seen[i] for i in dict.fromkeys([*chosen[: -1 if chosen else None], len(seen) - 1])]


def layout(width: int, height: int = ROWS) -> tuple[int, int]:
    """How many frames fit side by side, and how many rows of them."""
    return max(1, (WIDE + GAP) // (width + GAP)), max(1, (HIGH + GAP) // (height + BAR + GAP))


def sheets(frames: list[tuple[float, np.ndarray]]) -> list[tuple[int, int, np.ndarray]]:
    """Number of the first and the last frame, and the picture; frames go from left to right, then in the next row."""
    width, height = frames[0][1].shape[1], min(ROWS, frames[0][1].shape[0])
    across, down = layout(width, height)
    font, found = ImageFont.truetype(FONT, 14), []
    for first in range(0, len(frames), across * down):
        part = frames[first : first + across * down]
        size = min(across, len(part)) * (width + GAP) - GAP, -(-len(part) // across) * (height + BAR + GAP) - GAP
        page = Image.new("RGB", size, "white")
        draw = ImageDraw.Draw(page)
        for k, (second, frame) in enumerate(part):
            x, y = k % across * (width + GAP), k // across * (height + BAR + GAP)
            draw.rectangle([x, y, x + width - 1, y + BAR - 1], fill="black")
            draw.text((x + 6, y + 1), f"{first + k + 1}   {second:.1f} s", font=font, fill="white")
            page.paste(Image.fromarray(np.ascontiguousarray(frame[:height])), (x, y + BAR))
        found.append((first + 1, first + len(part), np.asarray(page)))
    return found


def pages(frames: list[tuple[float, np.ndarray]]) -> dict[str, bytes]:
    """The same as files, by the words that announce them to the agent."""
    found = {}
    for first, last, page in sheets(frames):
        data = io.BytesIO()
        Image.fromarray(page).save(data, "JPEG", quality=93)
        found[f"head camera, frames {first} to {last}"] = data.getvalue()
    return found


def cut(page: np.ndarray, width: int = 640, rows: int = 480) -> list[np.ndarray]:
    """The frames of such a picture again, each as high as the camera's own; what is missing below is black."""
    height, frames = min(ROWS, rows), []
    for y in range(0, page.shape[0] - height, height + BAR + GAP):
        for x in range(0, page.shape[1] - width + 1, width + GAP):
            if page[y : y + BAR, x : x + 40].mean() < 128:  # the black strip of a frame; without one the place is empty
                frame = np.zeros((rows, width, 3), np.uint8)
                frame[:height] = page[y + BAR : y + BAR + height, x : x + width]
                frames.append(frame)
    return frames
