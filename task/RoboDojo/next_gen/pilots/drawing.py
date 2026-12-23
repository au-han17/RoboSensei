"""A small draw.io writer and a to-scale plan view of a pilot scene.

Everything on a page is an ordinary draw.io shape, so the file stays editable. The palette follows
the colours of the assets closely enough to recognise each object from the renders.
"""

from __future__ import annotations

import base64
import html
import math
from pathlib import Path

INK = "#1f2933"
MUTED = "#5f6c7b"
LINE = "#c5ccd6"
PANEL = "#f7f8fa"
GOOD = "#1a7f37"
BAD = "#c62828"
AXIS_COLOR = {"staging": "#6d4bd8", "care": "#00897b", "outcome": "#1f3a5f", "plan": "#d97706", "economy": "#4d7c0f"}
AXIS_NAME = {"staging": "STAGING", "care": "CARE", "outcome": "OUTCOME", "plan": "PLAN", "economy": "ECONOMY"}
TABLE_FILL, TABLE_LINE = "#f4ecdc", "#d9c9a3"

# fill, stroke by asset category (the part of the reference between the kind and the variant)
PALETTE = {
    "laptop_stand": ("#d5dde8", "#5f6c7b"),
    "block": ("#b07a45", "#6e4a22"),
    "cube": ("#e03fd8", "#8f1f8a"),
    "small_cube": ("#e03fd8", "#8f1f8a"),
    "triangular_prism": ("#f2c94c", "#9a7400"),
    "t": ("#d62839", "#7f1420"),
    "t_cushion": ("#4a4a4a", "#222222"),
    "box": ("#dcc09a", "#8a6a3a"),
    "shoe": ("#3f9a84", "#1f5a4c"),
    "electric_toothbrush": ("#4a5058", "#1f2933"),
    "car": ("#f4f4f2", "#55606e"),
    "hammer": ("#a08462", "#5c4630"),
    "power_bank": ("#2f3338", "#111418"),
    "correction_tape": ("#e9e6dc", "#8a8676"),
    "wuliangye": ("#b4b8bd", "#5f6c7b"),
    "cup": ("#ffffff", "#7a5c3a"),
    "bowl": ("#dcebea", "#2f6f73"),
    "matryoshka_dolls": ("#e06c75", "#8c2f39"),
    "cube_cushion": ("#d2b48c", "#8a6a3a"),
}


def tint(color: str, share: float) -> str:
    """The colour mixed with white."""
    channels = [int(color[i : i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(c + (255 - c) * share):02x}" for c in channels)


def category(entry: dict) -> str:
    return entry["asset"].split("/")[1]


def colors(entry: dict) -> tuple[str, str]:
    fill, stroke = PALETTE.get(category(entry), ("#dddddd", "#666666"))
    if entry.get("color"):
        fill = entry["color"]
        stroke = entry["color"]
    if category(entry) == "block" and entry["size"][0] < 0.035:
        fill, stroke = "#a8a59d", "#5f5c55"  # the small block is the grey stone one, the big block the wooden one
    return fill, stroke


class Page:
    """One draw.io page: a list of cells with absolute geometry."""

    def __init__(self, name: str, width: int = 1920, height: int = 1080):
        self.name, self.width, self.height = name, width, height
        self.cells: list[str] = []
        self._next = 2

    def _id(self) -> str:
        self._next += 1
        return f"c{self._next}"

    def _vertex(self, value: str, style: str, x: float, y: float, w: float, h: float) -> None:
        self.cells.append(
            f'<mxCell id="{self._id()}" value="{html.escape(value, quote=True)}" style="{style}" vertex="1" parent="1">'
            f'<mxGeometry x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" as="geometry"/></mxCell>'
        )

    def box(
        self,
        x,
        y,
        w,
        h,
        *,
        fill="#ffffff",
        stroke=INK,
        text="",
        size=12,
        color=INK,
        bold=False,
        align="center",
        valign="middle",
        rounded=False,
        dashed=False,
        width=1.0,
        rotation=0.0,
        opacity=100,
        shadow=False,
        shape="",
        pad=4,
    ) -> None:
        style = (
            f"{shape}rounded={int(rounded)};whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};strokeWidth={width};"
            f"fontSize={size};fontColor={color};fontStyle={int(bold)};align={align};verticalAlign={valign};"
            f"dashed={int(dashed)};rotation={rotation:.1f};opacity={opacity};shadow={int(shadow)};spacing={pad};arcSize=6;"
        )
        self._vertex(text, style, x, y, w, h)

    def ellipse(self, cx, cy, rx, ry=None, **kw) -> None:
        ry = rx if ry is None else ry
        self.box(cx - rx, cy - ry, 2 * rx, 2 * ry, shape="ellipse;", **kw)

    def text(self, x, y, w, h, text, *, size=13, color=INK, bold=False, align="left", valign="top") -> None:
        style = (
            f"text;html=1;whiteSpace=wrap;overflow=visible;fontSize={size};fontColor={color};fontStyle={int(bold)};"
            f"align={align};verticalAlign={valign};spacing=0;spacingLeft=2;spacingRight=2;"
        )
        self._vertex(text, style, x, y, w, h)

    def line(self, points, *, color=INK, width=1.5, dashed=False, arrow=False, back=False, curved=False) -> None:
        end = "block" if arrow else "none"
        start = "block" if back else "none"
        style = (
            f"endArrow={end};startArrow={start};endFill=1;startFill=1;html=1;rounded=0;curved={int(curved)};"
            f"strokeColor={color};strokeWidth={width};dashed={int(dashed)};endSize=5;startSize=5;"
        )
        (x0, y0), (x1, y1) = points[0], points[-1]
        mid = "".join(f'<mxPoint x="{x:.1f}" y="{y:.1f}"/>' for x, y in points[1:-1])
        middle = f'<Array as="points">{mid}</Array>' if mid else ""
        self.cells.append(
            f'<mxCell id="{self._id()}" value="" style="{style}" edge="1" parent="1"><mxGeometry relative="1" as="geometry">'
            f'<mxPoint x="{x0:.1f}" y="{y0:.1f}" as="sourcePoint"/><mxPoint x="{x1:.1f}" y="{y1:.1f}" as="targetPoint"/>{middle}'
            "</mxGeometry></mxCell>"
        )

    def image(self, x, y, w, h, data: bytes, kind: str = "jpeg") -> None:
        encoded = base64.b64encode(data).decode("ascii")
        style = f"shape=image;imageAspect=0;aspect=fixed;verticalLabelPosition=bottom;verticalAlign=top;image=data:image/{kind},{encoded};"
        self._vertex("", style, x, y, w, h)

    def chip(self, x, y, axis: str, *, w=86, h=20, size=11) -> None:
        self.box(
            x,
            y,
            w,
            h,
            fill=AXIS_COLOR[axis],
            stroke=AXIS_COLOR[axis],
            text=AXIS_NAME[axis],
            size=size,
            color="#ffffff",
            bold=True,
            rounded=True,
            pad=0,
        )

    def xml(self, index: int) -> str:
        body = "".join(self.cells)
        return (
            f'<diagram id="p{index}" name="{html.escape(self.name, quote=True)}"><mxGraphModel dx="1200" dy="800" grid="0" gridSize="10" guides="1" '
            f'tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{self.width}" pageHeight="{self.height}" '
            f'math="0" shadow="0" background="#ffffff"><root><mxCell id="0"/><mxCell id="1" parent="0"/>{body}</root></mxGraphModel></diagram>'
        )


def write(pages: list[Page], path: Path) -> None:
    body = "".join(page.xml(index) for index, page in enumerate(pages))
    path.write_text(f'<mxfile host="app.diagrams.net" type="device">{body}</mxfile>\n', encoding="utf-8")


def axis_text(axis: str) -> str:
    return f'<b><font color="{AXIS_COLOR[axis]}">{AXIS_NAME[axis]}</font></b>'


# ---------------------------------------------------------------------------------------------
# plan view


class View:
    """A top view of the table, to scale. x runs to the right, y away from the robot (up the page)."""

    def __init__(
        self, page: Page, x: float, y: float, width: float, window, *, border=True, robot=True, scale_bar=True
    ):
        self.page, self.x, self.y, self.width = page, x, y, width
        self.xmin, self.xmax, self.ymin, self.ymax = window
        self.k = width / (self.xmax - self.xmin)
        self.height = (self.ymax - self.ymin) * self.k
        page.box(x, y, width, self.height, fill=TABLE_FILL, stroke=TABLE_LINE if border else TABLE_FILL, width=1.5)
        if robot:
            page.text(
                x + width / 2 - 60,
                y + self.height - 17,
                120,
                16,
                "robot side",
                size=10,
                color="#9a8b68",
                align="center",
            )
        if scale_bar:
            bar = 0.10 * self.k
            page.line([(x + 12, y + 14), (x + 12 + bar, y + 14)], color="#9a8b68", width=2)
            page.text(x + 12, y + 16, max(bar, 50), 14, "10 cm", size=10, color="#9a8b68")

    def at(self, wx: float, wy: float) -> tuple[float, float]:
        return self.x + (wx - self.xmin) * self.k, self.y + (self.ymax - wy) * self.k

    def inside(self, wx: float, wy: float) -> bool:
        return self.xmin <= wx <= self.xmax and self.ymin <= wy <= self.ymax

    def _rect(self, wx, wy, sx, sy, yaw, **kw) -> None:
        cx, cy = self.at(wx, wy)
        w, h = sx * self.k, sy * self.k
        self.page.box(cx - w / 2, cy - h / 2, w, h, rotation=-yaw, **kw)

    def _part(self, wx, wy, yaw, lx, ly, sx, sy, **kw) -> None:
        """A rectangle given in the frame of an object at (wx, wy) with heading yaw."""
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        self._rect(wx + c * lx - s * ly, wy + s * lx + c * ly, sx, sy, yaw, **kw)

    def obj(self, entry: dict, state=None, *, faded=False, emphasis=False) -> None:
        """Draw one object of ``scenes.py`` at its own pose or at ``state`` = [x, y, z, yaw]."""
        wx, wy, wz, yaw = state if state is not None else (*entry["pos"], entry["yaw"])
        if not self.inside(wx, wy):
            return
        fill, stroke = colors(entry)
        shape, (sx, sy, _sz) = entry["shape"], entry["size"]
        kw = {"fill": fill, "stroke": stroke, "opacity": 45 if faded else 100, "width": 2.5 if emphasis else 1.2}
        scale = entry["scale"][0]
        if shape == "t":
            self._part(wx, wy, yaw, -0.030 * scale, 0.0, 0.020 * scale, 0.060 * scale, **kw)
            self._part(wx, wy, yaw, 0.010 * scale, 0.0, 0.060 * scale, 0.020 * scale, **kw)
        elif shape == "pad":
            light = {"fill": tint(stroke, 0.74), "stroke": stroke, "opacity": kw["opacity"], "width": 1.6}
            self._part(wx, wy, yaw, -0.032 * scale, 0.0, 0.020 * scale, 0.068 * scale, **light)
            self._part(wx, wy, yaw, 0.010 * scale, 0.0, 0.064 * scale, 0.020 * scale, **light)
        elif shape in ("disc", "ring", "mat"):
            cx, cy = self.at(wx, wy)
            self.page.ellipse(cx, cy, sx * self.k / 2, **kw)
            if shape == "ring":
                self.page.ellipse(
                    cx, cy, sx * self.k / 2 * 0.72, fill="#ffffff", stroke=stroke, opacity=kw["opacity"], width=0.8
                )
        elif shape == "box_open":
            self._rect(
                wx, wy, sx, sy, yaw, fill="#efe2cb", stroke=stroke, dashed=True, opacity=kw["opacity"], width=1.0
            )
            self._rect(wx, wy, 0.19, 0.17, yaw, fill=fill, stroke=stroke, opacity=kw["opacity"], width=2.0)
        elif shape == "surface":
            self._rect(wx, wy, sx, sy, yaw, shadow=True, **kw)
        else:
            self._rect(wx, wy, sx, sy, yaw, **kw)

    def label(self, wx, wy, text, *, where="below", gap=0.0, size=11, color=INK, bold=False, w=250) -> None:
        cx, cy = self.at(wx, wy)
        g = gap * self.k + 3
        if where == "below":
            self.page.text(cx - w / 2, cy + g, w, 16, text, size=size, color=color, bold=bold, align="center")
        elif where == "above":
            self.page.text(
                cx - w / 2, cy - g - 16, w, 16, text, size=size, color=color, bold=bold, align="center", valign="bottom"
            )
        elif where == "on":
            self.page.text(
                cx - w / 2, cy - 9, w, 18, text, size=size, color=color, bold=bold, align="center", valign="middle"
            )
        elif where == "right":
            self.page.text(cx + g, cy - 9, w, 18, text, size=size, color=color, bold=bold, valign="middle")
        else:
            self.page.text(
                cx - g - w, cy - 9, w, 18, text, size=size, color=color, bold=bold, align="right", valign="middle"
            )

    def path(self, points, *, color=GOOD, width=2.0, dashed=False) -> None:
        pts = [self.at(px, py) for px, py in points if self.inside(px, py)]
        if (
            len(pts) >= 2
            and math.dist(pts[0], pts[-1]) + sum(math.dist(a, b) for a, b in zip(pts, pts[1:], strict=False)) > 12
        ):
            self.page.line(pts, color=color, width=width, dashed=dashed, arrow=True)

    def marker(self, wx, wy, text, *, color=BAD, r=11) -> None:
        cx, cy = self.at(wx, wy)
        self.page.ellipse(
            cx, cy, r, fill=color, stroke="#ffffff", text=text, size=12, color="#ffffff", bold=True, width=1.5, pad=0
        )


def draw_scene(
    view: View, objects: list[dict], state: dict | None = None, *, labels: dict | None = None, faded=()
) -> None:
    """Draw a whole scene, flat things first. ``labels`` maps a name to (where, text) or to None."""
    order = {"pad": 0, "mat": 0, "surface": 1, "box_open": 1}
    for entry in sorted(objects, key=lambda e: (order.get(e["shape"], 2), (state or {}).get(e["name"], e["pos"])[2])):
        view.obj(entry, None if state is None else state.get(entry["name"]), faded=entry["name"] in faded)
    for entry in objects:
        spec = (labels or {}).get(entry["name"], ("below", entry.get("label", entry["name"])))
        if labels is None or spec is None:
            continue
        where, text = spec
        if where == "on":
            wx, wy = (state or {}).get(entry["name"], entry["pos"])[:2]
            view.label(wx, wy, text, where="on", color="#ffffff", bold=True)
            continue
        wx, wy = (state or {}).get(entry["name"], entry["pos"])[:2]
        yaw = math.radians((state or {}).get(entry["name"], [0, 0, 0, entry["yaw"]])[3])
        sx, sy = entry["size"][:2]
        reach = (abs(sx * math.sin(yaw)) + abs(sy * math.cos(yaw))) / 2  # half the height of the turned footprint
        if where in ("left", "right"):
            reach = (abs(sx * math.cos(yaw)) + abs(sy * math.sin(yaw))) / 2
        view.label(wx, wy, text, where=where, gap=reach)
