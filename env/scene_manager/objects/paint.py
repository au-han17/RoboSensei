"""Colours for rigid objects: a coat of paint, or a line on the inner wall of a vessel."""

import math

from pxr import Gf, Sdf, UsdGeom, UsdShade

SIDES = 72


def _material(stage, path, color):
    material = UsdShade.Material.Define(stage, path)
    shader = UsdShade.Shader.Define(stage, path.AppendChild("shader"))
    shader.CreateIdAttr("UsdPreviewSurface")
    shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*(float(c) for c in color)))
    shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.8)
    material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
    return material


def _bind(prim, material):
    UsdShade.MaterialBindingAPI.Apply(prim).Bind(material, bindingStrength=UsdShade.Tokens.strongerThanDescendants)


def paint(stage, prim_path, color):
    """Cover the whole object in one colour instead of its own materials.

    Red, green and blue go from 0 to 1. The lights of RoboDojo's scenes are strong: 0.38 already looks white.
    """
    path = Sdf.Path(prim_path)
    _bind(stage.GetPrimAtPath(path), _material(stage, path.AppendChild("paint"), color))


def paint_line(stage, prim_path, *, centre, radius, height, width=0.004, color=(0.8, 0.02, 0.02)):
    """Draw the band as a child of ``prim_path``, so it moves with the vessel. It has no physics.

    ``centre`` is the axis of the cavity (x, y) and ``height`` the middle of the band along z, all in metres in
    the frame of the asset; ``radius`` should be a little less than that of the cavity.
    """
    path = Sdf.Path(prim_path).AppendChild("painted_line")
    points, counts, indices = [], [], []
    for i in range(SIDES):
        angle = 2 * math.pi * i / SIDES
        x, y = centre[0] + radius * math.cos(angle), centre[1] + radius * math.sin(angle)
        points += [Gf.Vec3f(x, y, height - width / 2), Gf.Vec3f(x, y, height + width / 2)]
        j = (i + 1) % SIDES
        counts.append(4)
        indices += [2 * i, 2 * j, 2 * j + 1, 2 * i + 1]
    band = UsdGeom.Mesh.Define(stage, path)
    band.CreatePointsAttr(points)
    band.CreateFaceVertexCountsAttr(counts)
    band.CreateFaceVertexIndicesAttr(indices)
    band.CreateDoubleSidedAttr(True)
    band.CreateSubdivisionSchemeAttr("none")
    band.CreateDisplayColorAttr([Gf.Vec3f(*color)])
    _bind(band.GetPrim(), _material(stage, path.AppendChild("paint"), color))
