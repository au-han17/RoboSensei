"""Write objects that RoboDojo's assets do not have, in the form in which its loader reads them.

    python -m task.RoboDojo.next_gen.pilots.shapes_of_our_own <pilot>     # needs pxr, not the simulator

runs ``own_objects()`` of the pilot's module in ``layouts/``, which puts its objects together from boxes, prisms and turned
shapes. ``save`` writes ``object.usd`` (as text) and ``metadata.json`` to ``task/RoboDojo/objects/<kind>/<category>/<index>``;
a saved layout names it like any other asset, and ``layouts.FRAMES`` knows its size. Lengths are metres; an object stands on
z = 0.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import shutil
import sys

import numpy as np
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdShade

FOLDER = Path(__file__).resolve().parents[2] / "objects"
SMOOTH = 96  # sides of a round thing to the eye
HULL = 32  # and to the simulator, whose convex shapes may have 64 corners on the GPU


def ring(length: float, depth: float, sides: int) -> np.ndarray:
    """Corners of an ellipse, counter-clockwise."""
    angles = 2 * np.pi * np.arange(sides) / sides
    return np.stack([length / 2 * np.cos(angles), depth / 2 * np.sin(angles)], axis=1)


class Shape:
    def __init__(self, kind: str, category: str, index: int = 0, *, contact: float | None = None):
        """``contact`` is the distance (m) from which the simulator looks for contacts with its solid parts, for thin
        things that others would otherwise pass through."""
        self.folder, self.contact = FOLDER / kind / category / f"{index:05d}", contact
        self.stage = Usd.Stage.CreateInMemory()
        root = UsdGeom.Xform.Define(self.stage, "/object")
        self.stage.SetDefaultPrim(root.GetPrim())
        UsdGeom.SetStageMetersPerUnit(self.stage, 1.0)
        UsdGeom.SetStageUpAxis(self.stage, UsdGeom.Tokens.z)
        UsdGeom.Scope.Define(self.stage, "/object/Looks")
        self.corners, self.textures, self.clear = [], [], set()

    # Looks ----------------------------------------------------------------------------------------------------

    def look(
        self,
        name: str,
        color,
        *,
        roughness: float = 0.6,
        metallic: float = 0.0,
        opacity: float = 1.0,
        picture: Path | None = None,
    ):
        """A plain coloured surface, or one with a picture on it. One that can be seen through casts no shadow: the
        renderer would give it a full one, and whatever stands in a clear cup would be in the dark."""
        path = f"/object/Looks/{name}"
        material = UsdShade.Material.Define(self.stage, path)
        shader = UsdShade.Shader.Define(self.stage, f"{path}/shader")
        shader.CreateIdAttr("UsdPreviewSurface")
        shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(roughness)
        shader.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(metallic)
        if opacity < 1:
            shader.CreateInput("opacity", Sdf.ValueTypeNames.Float).Set(float(opacity))
            self.clear.add(path)
        base = shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f)
        if picture is None:
            base.Set(Gf.Vec3f(*map(float, color)))
        else:
            reader = UsdShade.Shader.Define(self.stage, f"{path}/place")
            reader.CreateIdAttr("UsdPrimvarReader_float2")
            reader.CreateInput("varname", Sdf.ValueTypeNames.String).Set("st")
            texture = UsdShade.Shader.Define(self.stage, f"{path}/picture")
            texture.CreateIdAttr("UsdUVTexture")
            texture.CreateInput("file", Sdf.ValueTypeNames.Asset).Set(f"./{Path(picture).name}")
            texture.CreateInput("sourceColorSpace", Sdf.ValueTypeNames.Token).Set("sRGB")
            texture.CreateInput("st", Sdf.ValueTypeNames.Float2).ConnectToSource(
                reader.CreateOutput("result", Sdf.ValueTypeNames.Float2)
            )
            base.ConnectToSource(texture.CreateOutput("rgb", Sdf.ValueTypeNames.Float3))
            self.textures.append(Path(picture))
        material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
        return material

    def made_of(self, name: str, file: str, sub: str, **inputs):
        """A material of the simulator's own library, such as OmniGlass."""
        path = f"/object/Looks/{name}"
        material = UsdShade.Material.Define(self.stage, path)
        shader = UsdShade.Shader.Define(self.stage, f"{path}/shader")
        shader.GetImplementationSourceAttr().Set(UsdShade.Tokens.sourceAsset)
        shader.SetSourceAsset(file, "mdl")
        shader.SetSourceAssetSubIdentifier(sub, "mdl")
        for key, value in inputs.items():
            if isinstance(value, bool):
                shader.CreateInput(key, Sdf.ValueTypeNames.Bool).Set(value)
            elif isinstance(value, (int, float)):
                shader.CreateInput(key, Sdf.ValueTypeNames.Float).Set(float(value))
            else:
                shader.CreateInput(key, Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*map(float, value)))
        for purpose in ("surface", "displacement", "volume"):
            material.CreateOutput(f"mdl:{purpose}", Sdf.ValueTypeNames.Token).ConnectToSource(
                shader.ConnectableAPI(), "out"
            )
        return material

    # Parts ----------------------------------------------------------------------------------------------------

    def _place(self, prim, at, yaw: float, size=None) -> None:
        form = UsdGeom.Xformable(prim)
        form.AddTranslateOp().Set(Gf.Vec3d(*map(float, at)))
        if yaw:
            form.AddRotateZOp().Set(float(yaw))
        if size is not None:
            form.AddScaleOp().Set(Gf.Vec3f(*map(float, size)))

    def _finish(self, prim, look, solid) -> None:
        if solid:
            UsdPhysics.CollisionAPI.Apply(prim)
            if self.contact is not None:  # written by name: the schema itself comes with the simulator only
                prim.AddAppliedSchema("PhysxCollisionAPI")
                prim.CreateAttribute("physxCollision:contactOffset", Sdf.ValueTypeNames.Float, False).Set(self.contact)
                prim.CreateAttribute("physxCollision:restOffset", Sdf.ValueTypeNames.Float, False).Set(0.0)
        if solid and prim.IsA(UsdGeom.Mesh):
            UsdPhysics.MeshCollisionAPI.Apply(prim).CreateApproximationAttr("convexHull")
        if look is None:
            UsdGeom.Imageable(prim).CreateVisibilityAttr("invisible")
        else:
            UsdShade.MaterialBindingAPI.Apply(prim).Bind(look)
            if str(look.GetPath()) in self.clear:
                shadow = UsdGeom.PrimvarsAPI(prim).CreatePrimvar("doNotCastShadows", Sdf.ValueTypeNames.Bool)
                shadow.Set(True)

    def _reaches(self, points, at, yaw: float) -> None:
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        turn = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        self.corners.append(np.asarray(points, dtype=float) @ turn.T + np.asarray(at, dtype=float))

    def box(self, name: str, size, at, *, yaw: float = 0.0, look=None, solid: bool = True):
        """``at`` is the middle. Without a look it is there for the simulator only."""
        cube = UsdGeom.Cube.Define(self.stage, f"/object/{name}")
        cube.CreateSizeAttr(1.0)
        cube.CreateExtentAttr([Gf.Vec3f(-0.5), Gf.Vec3f(0.5)])
        self._place(cube, at, yaw, size)
        self._finish(cube.GetPrim(), look, solid)
        half = np.array(size, dtype=float) / 2
        self._reaches([half * (x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], at, yaw)
        return cube

    def mesh(self, name: str, points, faces, at=(0, 0, 0), *, yaw=0.0, look=None, solid=False, st=None, smooth=False):
        mesh = UsdGeom.Mesh.Define(self.stage, f"/object/{name}")
        points = np.asarray(points, dtype=float)
        mesh.CreatePointsAttr([Gf.Vec3f(*map(float, p)) for p in points])
        mesh.CreateFaceVertexCountsAttr([len(face) for face in faces])
        mesh.CreateFaceVertexIndicesAttr([int(i) for face in faces for i in face])
        mesh.CreateSubdivisionSchemeAttr("none")
        mesh.CreateExtentAttr([Gf.Vec3f(*map(float, points.min(axis=0))), Gf.Vec3f(*map(float, points.max(axis=0)))])
        if smooth:
            normals = np.zeros_like(points)
            for face in faces:
                a, b, c = points[face[0]], points[face[1]], points[face[2]]
                normals[list(face)] += np.cross(b - a, c - a)
            normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
            mesh.CreateNormalsAttr([Gf.Vec3f(*map(float, n)) for n in normals])
            mesh.SetNormalsInterpolation("vertex")
        if st is not None:
            primvar = UsdGeom.PrimvarsAPI(mesh).CreatePrimvar("st", Sdf.ValueTypeNames.TexCoord2fArray, "faceVarying")
            primvar.Set([Gf.Vec2f(*map(float, uv)) for uv in st])
        self._place(mesh, at, yaw)
        self._finish(mesh.GetPrim(), look, solid)
        self._reaches(points, at, yaw)
        return mesh

    def prism(self, name: str, outline, height: float, at=(0, 0, 0), *, yaw=0.0, look=None, solid=True):
        """A convex outline pulled up by ``height`` from ``at``."""
        outline, n = np.asarray(outline, dtype=float), len(outline)
        points = np.vstack([np.column_stack([outline, np.full(n, z)]) for z in (0.0, height)])
        sides = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
        faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n)), *sides]
        return self.mesh(name, points, faces, at, yaw=yaw, look=look, solid=solid)

    def disc(
        self, name: str, length: float, depth: float, height: float, at=(0, 0, 0), *, yaw=0.0, look=None, solid=True
    ):
        """An upright cylinder over an ellipse: round to the eye, with 32 sides to the simulator."""
        if look is not None:
            self.prism(f"{name}_seen", ring(length, depth, SMOOTH), height, at, yaw=yaw, look=look, solid=False)
        if solid:
            self.prism(f"{name}_felt", ring(length, depth, HULL), height, at, yaw=yaw)

    def turned(self, name: str, profile, *, look, at=(0, 0, 0)):
        """What a lathe makes of a closed profile of (radius, height); only to the eye."""
        profile, n = np.asarray(profile, dtype=float), len(profile)
        angles = 2 * np.pi * np.arange(SMOOTH) / SMOOTH
        points = [(r * math.cos(a), r * math.sin(a), z) for r, z in profile for a in angles]
        faces = []
        for j in range(n - 1):
            for k in range(SMOOTH):
                m = (k + 1) % SMOOTH
                faces.append((j * SMOOTH + k, j * SMOOTH + m, (j + 1) * SMOOTH + m, (j + 1) * SMOOTH + k))
        return self.mesh(name, points, faces, at, look=look)

    def wall(self, name: str, radius: float, low: float, high: float, *, staves: int = 24, thick: float = 0.006):
        """An upright round wall for the simulator: staves whose inner faces touch a circle of ``radius``."""
        wide = 2 * (radius + thick) * math.tan(math.pi / staves)
        for k in range(staves):
            angle = 360 * k / staves
            out = radius + thick / 2
            middle = (out * math.cos(math.radians(angle)), out * math.sin(math.radians(angle)), (low + high) / 2)
            self.box(f"{name}{k}", (thick, wide, high - low), middle, yaw=angle)

    # Files ----------------------------------------------------------------------------------------------------

    @property
    def bounds(self) -> tuple[np.ndarray, np.ndarray]:
        points = np.concatenate(self.corners)
        return points.min(axis=0), points.max(axis=0)

    def save(self, mass: float | None = None) -> Path:
        if self.folder.exists():
            shutil.rmtree(self.folder)
        self.folder.mkdir(parents=True)
        for picture in self.textures:
            shutil.copy(picture, self.folder / picture.name)
        low, high = self.bounds
        size = [round(float(v), 5) for v in high - low]
        box = [
            [round(float(v), 5) for v in (x, y, z)]
            for x in (low[0], high[0])
            for y in (low[1], high[1])
            for z in (low[2], high[2])
        ]
        about = {
            "geometry": {
                "aligned_bbox": {"vertices": box, "extents": size},
                "bbox": size,
                "center": [round(float(v), 5) for v in (low + high) / 2],
                "radius": round(float(np.linalg.norm(high[:2] - low[:2]) / 2), 5),
            },
            "physics": {"size": size, "mass": mass or 0.0},
            "frame": {  # as in asset_frames.json: how it lies on a surface, centred under its outline
                "rotation": [1.0, 0.0, 0.0, 0.0],
                "origin": [round(float(v), 5) for v in (*(-(low + high) / 2)[:2], -low[2])],
                "size": size,
            },
            "active": {},
            "passive": {},
        }
        (self.folder / "metadata.json").write_text(json.dumps(about, indent=1) + "\n")
        self.stage.GetRootLayer().Export(str(self.folder / "object.usda"))
        (self.folder / "object.usda").rename(self.folder / "object.usd")
        return self.folder


def main() -> None:
    from task.RoboDojo.next_gen.pilots import layouts

    for pilot in sys.argv[1:] or layouts.PILOTS:
        for shape in getattr(layouts.part(pilot), "own_objects", list)():
            print(f"{pilot}: {shape.relative_to(FOLDER)}")


if __name__ == "__main__":
    main()
