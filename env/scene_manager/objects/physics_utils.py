"""USD physics authoring helpers shared by scene-object wrappers.

Object wrappers (``GeometryObject``, ``RigidObject``) translate the optional
``physics`` keys of an instance config into USD/PhysX schema attributes
through these helpers, so tasks only declare *what* they need (for example via
``SceneManager.set_physics_overrides``) instead of editing prims directly.

Supported ``physics`` keys:

``collision``       Enable the root collider and every authored collider below it.
``kinematic``       Give the prim an enabled, kinematic rigid body.  The object
                    stays fixed under contacts but participates in PhysX
                    contact queries (needed for GPU ``RigidContactView``).
``contact_report``  Apply ``PhysxContactReportAPI`` with a zero threshold.
``flat_top``        Collide with one box under the flat top of the mesh and with
                    the convex pieces the asset asks for only below it.  The
                    pieces are cut from voxels, so where they form the top it
                    is up to two millimetres uneven although it looks flat.
                    A colour (r, g, b) instead of ``True`` also paints the top.
"""

import numpy as np
from pxr import Gf, PhysxSchema, Sdf, Usd, UsdGeom, UsdPhysics, UsdShade


def get_or_apply_api(prim, api_cls):
    """Return an existing USD/PhysX schema API on ``prim``, applying it if absent."""
    return api_cls(prim) if prim.HasAPI(api_cls) else api_cls.Apply(prim)


def iter_collider_prims(root_prim):
    """Yield every prim under ``root_prim`` (inclusive) that has a CollisionAPI."""
    for prim in Usd.PrimRange(root_prim):
        if prim.HasAPI(UsdPhysics.CollisionAPI):
            yield prim


def enable_collision_tree(root_prim):
    """Enable collision on ``root_prim`` and every authored collider below it."""
    get_or_apply_api(root_prim, UsdPhysics.CollisionAPI).CreateCollisionEnabledAttr().Set(True)
    for prim in iter_collider_prims(root_prim):
        UsdPhysics.CollisionAPI(prim).CreateCollisionEnabledAttr().Set(True)


def flatten_top(root_prim, sunk=0.006, thickness=0.010, color=None):
    """Give every mesh collider below ``root_prim`` a level top where the mesh itself has one.

    An invisible box, ``thickness`` metres high, fills the outline of the highest points.  The mesh collider is cut off
    ``sunk`` metres below them, so that its uneven pieces end inside the box.  With a ``color``, a sheet that nothing
    collides with, 0.2 mm high, shows where the top is.
    """
    for prim in list(iter_collider_prims(root_prim)):
        plate_path = prim.GetPath().GetParentPath().AppendChild("flat_top")
        if not prim.IsA(UsdGeom.Mesh) or prim.GetStage().GetPrimAtPath(plate_path).IsValid():
            continue
        attribute = UsdGeom.Mesh(prim).GetPointsAttr()
        points = np.array(attribute.Get(), dtype=np.float32)
        top = points[:, 2].max()
        level = points[points[:, 2] > top - 0.0005]
        low, high = level[:, :2].min(0), level[:, :2].max(0)
        points[:, 2] = np.minimum(points[:, 2], top - sunk)
        attribute.Set(points)
        plate = UsdGeom.Cube.Define(prim.GetStage(), plate_path)
        plate.CreateSizeAttr(1.0)
        place = UsdGeom.XformCommonAPI(plate)
        place.SetTranslate(Gf.Vec3d(*((low + high) / 2).tolist(), float(top - thickness / 2)))
        place.SetScale(Gf.Vec3f(*(high - low).tolist(), thickness))
        plate.MakeInvisible()
        UsdPhysics.CollisionAPI.Apply(plate.GetPrim()).CreateCollisionEnabledAttr().Set(True)
        if color is not None:
            # Not beside the mesh: what assets collide with lies in a group that is hidden as a whole.
            sheet = UsdGeom.Cube.Define(prim.GetStage(), root_prim.GetPath().AppendChild("painted_top"))
            sheet.CreateSizeAttr(1.0)
            size = Gf.Matrix4d().SetScale(Gf.Vec3d(*(high - low).tolist(), 0.0002))
            place = Gf.Matrix4d().SetTranslate(Gf.Vec3d(*((low + high) / 2).tolist(), float(top) + 0.0001))
            to_root, _ = UsdGeom.XformCache().ComputeRelativeTransform(prim.GetParent(), root_prim)
            sheet.AddTransformOp().Set(size * place * to_root)
            _paint(sheet.GetPrim(), color)


def _paint(prim, color):
    """Bind a plain matt material of its own to ``prim``."""
    stage, path = prim.GetStage(), prim.GetPath().AppendChild("paint")
    material = UsdShade.Material.Define(stage, path)
    shader = UsdShade.Shader.Define(stage, path.AppendChild("surface"))
    shader.CreateIdAttr("UsdPreviewSurface")
    shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.8)
    material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
    UsdShade.MaterialBindingAPI.Apply(prim).Bind(material, UsdShade.Tokens.strongerThanDescendants)


def disable_nested_rigid_bodies(root_prim):
    """Disable and remove redundant ``RigidBodyAPI`` schemas on descendants of ``root_prim``.

    Some referenced rigid-body USD assets carry authored ``RigidBodyAPI``
    schemas on child prims (e.g. ``visual``, ``collision``, or mesh sub-nodes).
    When the wrapper also authors a root rigid body on ``root_prim``, PhysX
    rejects the hierarchy with ``missing xformstack reset``.  Removing the
    descendant rigid-body APIs lets all descendant colliders merge cleanly into
    the single root rigid body.
    """
    if root_prim is None or not root_prim.IsValid():
        return
    for prim in Usd.PrimRange(root_prim):
        if prim == root_prim or prim.IsInstanceProxy():
            continue
        if prim.HasAPI(UsdPhysics.RigidBodyAPI):
            UsdPhysics.RigidBodyAPI(prim).CreateRigidBodyEnabledAttr().Set(False)
            prim.RemoveAPI(UsdPhysics.RigidBodyAPI)


def set_kinematic_body(prim):
    """Author an enabled kinematic rigid body on ``prim``."""
    disable_nested_rigid_bodies(prim)
    rigid_body_api = get_or_apply_api(prim, UsdPhysics.RigidBodyAPI)
    rigid_body_api.CreateRigidBodyEnabledAttr().Set(True)
    rigid_body_api.CreateKinematicEnabledAttr().Set(True)


def enable_contact_report(root_prim, threshold=0.0, include_colliders=False):
    """Apply ``PhysxContactReportAPI`` to ``root_prim``.

    Args:
        root_prim: Object root prim.
        threshold: Contact report force threshold.
        include_colliders: Also apply the API to collider prims below the root.
            Static/kinematic geometry reports per collider shape, so geometry
            objects enable this; dynamic rigid bodies report on the body prim.
    """
    targets = [root_prim]
    if include_colliders:
        targets.extend(prim for prim in iter_collider_prims(root_prim) if prim != root_prim)
    for prim in targets:
        get_or_apply_api(prim, PhysxSchema.PhysxContactReportAPI).CreateThresholdAttr().Set(float(threshold))
