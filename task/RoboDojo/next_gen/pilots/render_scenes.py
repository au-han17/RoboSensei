"""Render the pilot scenes of ``scenes.json`` with Blender Cycles, from the benchmark's own assets.

Run it with Blender 5.x (it never starts Isaac Sim)::

    blender -b --factory-startup -P task/RoboDojo/next_gen/pilots/render_scenes.py -- \
        [pilot_id ...] [--which original|upgraded|both] [--samples N] [--out DIR] [--centre rest|turned]
        [--scenes FILE]

Without a pilot id every pilot is rendered. A scene gives ``<pilot_id>_<which>.png``, 1600 x 900, taken with
one camera for all scenes so that an original and its upgrade can be compared directly. An upgraded scene
also gives ``<pilot_id>_upgraded_top.png``, an orthographic view from straight above that is to scale.

Everything about a scene is read from ``scenes.json`` at run time; ``scenes.py`` explains the conventions.
An object is scaled in the frame of its asset and turned by ``lay`` (XYZ Euler). The bounding box it has then
is the one that ``size`` describes: the two are compared, and a line is printed for every object that is off
by more than the tolerance. The centre of that box goes to ``pos`` x, y and its underside to ``pos`` z, and
the object is turned by ``yaw`` about that centre. Nothing of this depends on where an asset has its origin.
``--centre turned`` centres the bounding box of the turned object on ``pos`` instead. The two differ for a
shape that does not fill its box evenly and is turned by an odd angle, such as a T block (up to 16 mm).

Materials: Blender converts ``UsdPreviewSurface`` on import. The MDL materials ``gltf_material`` and
``OmniPBR`` are rebuilt here from their inputs: base colour, base colour texture, roughness and metallic;
their other maps are ignored. Metallic is capped, because a metal has only the plain sky of these scenes to
reflect and looks black, and a base colour that is black is lifted to a very dark grey, so that the shape of
a black object can still be read. A material that cannot be resolved becomes mid-grey and is named at the
end of the run. A ``color`` in the scene file replaces all of this for its object.

Light: a plain sky and one wide sun, set so that a surface that lies flat comes out close to its own base
colour: the table top has the colour that the scene file gives it. The plan view has its own sun, almost
straight above, so that its shadows are short.
"""

from __future__ import annotations

import argparse
import contextlib
import ctypes
import itertools
import json
import math
import os
from pathlib import Path
import posixpath
import sys
import tempfile
import time
import traceback
import zipfile

import bpy
from mathutils import Euler, Matrix, Vector
import numpy as np
from pxr import Usd, UsdShade

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
ASSET_ROOT = REPO / "Assets" / "Object" / "RoboDojo"
SCENES = HERE / "scenes.json"
OUT_DIR = REPO / "docs" / "next_gen" / "pilots" / "renders"

# The camera of the perspective pictures looks along VIEW_FROM -> VIEW_AT. Where it stands is fitted to the
# objects of all scenes in the file, whichever of them are rendered, so every picture has the same camera.
VIEW_FROM, VIEW_AT = Vector((0.0, -1.05, 0.80)), Vector((0.0, -0.06, 0.02))
LENS = 45.0  # mm, on a 36 mm sensor
FRAME_MARGIN = 0.04  # free border around the objects, as a fraction of the picture
PICTURE = (1600, 900)
TOP_X, TOP_Y, TOP_WIDTH = (-0.50, 0.50), (-0.30, 0.13), 2000  # area of the plan view (m) and its width (px)

# Light: a plain sky and one sun. SUN is what the sun gives the table top (W/m2) wherever it stands. For a
# picture the sunlight comes from the front left. For the plan view it comes from almost straight above, so
# that the shadows stay close to the objects, and the sun is very wide: a small one would mirror itself in
# every glossy surface that lies flat. With these numbers, and with the roughness that principled() gives a
# plain colour, a surface that lies flat shows the plain colours of the scene file within 8/255 in a picture
# and within 3/255 in the plan view.
SKY, SUN = 0.55, 1.57
SUNLIGHT = {  # where the light travels, and the angle that the sun takes up in the sky
    "picture": (Vector((0.36, 0.42, -0.83)), math.radians(14.0)),
    "plan": (Vector((0.13, 0.15, -0.98)), math.radians(80.0)),
}
BACKDROP = "#eeeeec"

SIZE_TOLERANCE = (0.006, 0.08)  # a size may be off by 6 mm or by 8 %, whichever is more
SHEET, SHEET_LIFT = 1e-3, 5e-4  # an object thinner than SHEET lies SHEET_LIFT above its support
MAX_METALLIC, MIN_ROUGHNESS, MIN_ALBEDO = 0.2, 0.3, 0.05
SMOOTH_ANGLE = math.radians(40.0)  # faces that meet at more than this keep a sharp edge between them
GREY = "#808080"  # for a material that cannot be resolved
TABLE_THICKNESS = 0.04

POUR_PILOT, MARKED_CUPS = "pour_liquid_into_cup_to_level", ("cup_a", "cup_b")
MARK_TUBE, MARK_COLOR = 0.0011, "#ff2d2d"  # radius of the tube that draws the marked line (m)
CUP_RADIUS = 0.0306  # inner radius of the cup at the mark, used if the wall is not found (m)

unresolved: list[str] = []  # "asset:material" of every material that fell back to grey


@contextlib.contextmanager
def quiet():
    """Send what Blender itself writes to stdout (import and render progress) to the null device."""
    libc = ctypes.CDLL(None)  # Blender writes through C stdio, which has to be flushed around the switch
    sys.stdout.flush()
    libc.fflush(None)
    saved = os.dup(1)
    with open(os.devnull, "w") as null:
        os.dup2(null.fileno(), 1)
    try:
        yield
    finally:
        libc.fflush(None)
        os.dup2(saved, 1)
        os.close(saved)


def linear(hex_color: str) -> tuple[float, float, float, float]:
    """Linear RGBA of an sRGB hex colour such as ``#c9a97a``."""
    channels = [int(hex_color.lstrip("#")[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels), 1.0)


# ---------------------------------------------------------------------------------------------
# materials


def principled(material, color, roughness=0.7, metallic=0.0, image=None, tint=True, placement=None) -> None:
    """Give ``material`` one Principled BSDF. With an image the base colour is the image, times ``color`` if
    ``tint``; ``placement`` is the offset, rotation and scale of the image on the surface as glTF gives them."""
    tree = material.node_tree
    tree.nodes.clear()
    bsdf = tree.nodes.new("ShaderNodeBsdfPrincipled")
    tree.links.new(bsdf.outputs["BSDF"], tree.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = min(max(roughness, MIN_ROUGHNESS), 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    if image is None:
        return
    texture = tree.nodes.new("ShaderNodeTexImage")
    texture.image = image
    if placement:
        (shift_u, shift_v), angle, (scale_u, scale_v) = placement
        mapping = tree.nodes.new("ShaderNodeMapping")
        # glTF counts v from the top of the image, Blender from the bottom
        turned = (shift_u + scale_v * math.sin(angle), 1.0 - shift_v - scale_v * math.cos(angle), 0.0)
        mapping.inputs["Location"].default_value = turned
        mapping.inputs["Rotation"].default_value = (0.0, 0.0, angle)
        mapping.inputs["Scale"].default_value = (scale_u, scale_v, 1.0)
        tree.links.new(tree.nodes.new("ShaderNodeTexCoord").outputs["UV"], mapping.inputs["Vector"])
        tree.links.new(mapping.outputs["Vector"], texture.inputs["Vector"])
    source = texture.outputs["Color"]
    if tint and tuple(color[:3]) != (1.0, 1.0, 1.0):
        mix = tree.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        sockets = {s.identifier: s for s in (*mix.inputs, *mix.outputs)}
        sockets["Factor_Float"].default_value = 1.0
        sockets["B_Color"].default_value = color
        tree.links.new(source, sockets["A_Color"])
        source = sockets["Result_Color"]
    tree.links.new(source, bsdf.inputs["Base Color"])


def flat_material(name: str, hex_color: str):
    material = bpy.data.materials.new(name)
    principled(material, linear(hex_color))
    return material


def tame(material) -> bool:
    """Cap the metallic input of a material and lift a base colour that is darker than MIN_ALBEDO towards grey,
    whether they are constants or come from a texture. False if the material has no Principled BSDF, as with
    a material that Blender did not convert."""
    tree = material.node_tree
    bsdf = next((node for node in tree.nodes if node.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return False
    metallic, color = bsdf.inputs["Metallic"], bsdf.inputs["Base Color"]
    if metallic.is_linked:
        source = metallic.links[0].from_socket
        cap = tree.nodes.new("ShaderNodeMath")
        cap.operation = "MINIMUM"
        cap.inputs[1].default_value = MAX_METALLIC
        tree.links.new(source, cap.inputs[0])
        tree.links.new(cap.outputs[0], metallic)
    else:
        metallic.default_value = min(metallic.default_value, MAX_METALLIC)
    if color.is_linked:  # what the brightest channel lacks to MIN_ALBEDO is added to all three
        source = color.links[0].from_socket
        split, lift, add = (tree.nodes.new(f"ShaderNode{kind}") for kind in ("SeparateColor", "Math", "VectorMath"))
        split.mode = "HSV"
        lift.operation, lift.use_clamp = "SUBTRACT", True
        lift.inputs[0].default_value = MIN_ALBEDO
        add.operation = "ADD"
        tree.links.new(source, split.inputs["Color"])
        tree.links.new(split.outputs["Blue"], lift.inputs[1])  # in HSV mode this output is the value
        tree.links.new(source, add.inputs[0])
        tree.links.new(lift.outputs[0], add.inputs[1])
        tree.links.new(add.outputs[0], color)
    else:
        lift = max(0.0, MIN_ALBEDO - max(color.default_value[:3]))
        color.default_value = (*(channel + lift for channel in color.default_value[:3]), 1.0)
    return True


def _value(shader, name, default):
    shader_input = shader.GetInput(name)
    value = shader_input.Get() if shader_input else None
    return default if value is None else value


def _texture(shader, name) -> tuple[str | None, tuple | None]:
    """The texture behind a shader input, directly or through a lookup shader: its path inside the usdz and,
    if the lookup shader moves it, its offset, rotation and scale."""
    shader_input, placement = shader.GetInput(name), None
    if shader_input and shader_input.HasConnectedSource():
        lookup = UsdShade.Shader(shader_input.GetConnectedSources()[0][0].source.GetPrim())
        shader_input = lookup.GetInput("texture")
        offset, scale = _value(lookup, "offset", (0.0, 0.0)), _value(lookup, "scale", (1.0, 1.0))
        placement = (tuple(offset), float(_value(lookup, "rotation", 0.0)), tuple(scale))
        if placement == ((0.0, 0.0), 0.0, (1.0, 1.0)):
            placement = None
    asset = shader_input.Get() if shader_input else None
    if asset is None or not getattr(asset, "path", ""):
        return None, None
    resolved = asset.resolvedPath  # ".../object.usdz[SubUSDs/textures/name.jpg]"
    member = resolved[resolved.index("[") + 1 : -1] if resolved.endswith("]") else posixpath.normpath(asset.path)
    return member, placement


def mdl_looks(usdz: Path) -> dict[str, dict]:
    """What the MDL materials of an asset look like, by material name."""
    looks = {}
    stage = Usd.Stage.Open(str(usdz))  # the prims are only valid while the stage is referenced
    for prim in stage.Traverse():
        if not prim.IsA(UsdShade.Material):
            continue
        for child in Usd.PrimRange(prim):
            kind = child.GetAttribute("info:mdl:sourceAsset:subIdentifier")
            kind = kind.Get() if kind else None
            shader = UsdShade.Shader(child)
            if kind == "gltf_material":  # base colour = factor x texture
                texture, placement = _texture(shader, "base_color_texture")
                looks[prim.GetName()] = {
                    "color": _value(shader, "base_color_factor", (1.0, 1.0, 1.0)),
                    "texture": texture,
                    "placement": placement,
                    "tint": True,
                    "roughness": _value(shader, "roughness_factor", 1.0),
                    "metallic": _value(shader, "metallic_factor", 1.0),
                }
            elif kind == "OmniPBR":  # base colour = texture if there is one, else the constant
                texture, placement = _texture(shader, "diffuse_texture")
                looks[prim.GetName()] = {
                    "color": _value(shader, "diffuse_color_constant", (0.2, 0.2, 0.2)),
                    "texture": texture,
                    "placement": placement,
                    "tint": False,
                    "roughness": _value(shader, "reflection_roughness_constant", 0.5),
                    "metallic": _value(shader, "metallic_constant", 0.0),
                }
    return looks


def load_texture(usdz: Path, member: str, name: str):
    """Load a texture from inside a usdz and pack it; None if it is not there. The materials are opaque, so
    a pixel that is transparent in the file counts with the colour it has there."""
    try:
        with zipfile.ZipFile(usdz) as archive, tempfile.TemporaryDirectory() as folder:
            image = bpy.data.images.load(archive.extract(member, folder))
            image.pack()
    except (KeyError, RuntimeError):
        return None
    image.name = name
    image.filepath_raw = f"//{name}"
    image.alpha_mode = "NONE"  # otherwise Blender multiplies the colour by the alpha: transparent white is black
    return image


def resolve_materials(materials, usdz: Path, ref: str) -> None:
    """Make every material of a freshly imported asset renderable and give it a name of its own."""
    looks = mdl_looks(usdz)
    for material in materials:
        if not tame(material):
            look = looks.get(material.name)
            image = None
            if look and look["texture"]:
                image = load_texture(usdz, look["texture"], f"{ref}:{posixpath.basename(look['texture'])}")
            if look and (image or not look["texture"]):
                color = (*look["color"], 1.0)
                principled(material, color, look["roughness"], look["metallic"], image, look["tint"], look["placement"])
            else:
                principled(material, linear(GREY))
                unresolved.append(f"{ref}:{material.name}")
            tame(material)
        material.name = f"{ref}:{material.name}"


# ---------------------------------------------------------------------------------------------
# assets and placement


def normals_fit(mesh) -> bool:
    """Whether the shading normals of a mesh go with its faces. They do not if, on more than a twentieth of the
    surface, they lean more than 60 degrees away from the face they belong to."""
    count = len(mesh.polygons)
    faces, first, area = np.empty(count * 3, np.float32), np.empty(count, np.int32), np.empty(count, np.float32)
    mesh.polygons.foreach_get("normal", faces)
    mesh.polygons.foreach_get("loop_start", first)
    mesh.polygons.foreach_get("area", area)
    shading = np.empty(len(mesh.loops) * 3, np.float32)
    mesh.corner_normals.foreach_get("vector", shading)
    cosine = (shading.reshape(-1, 3)[first] * faces.reshape(-1, 3)).sum(axis=1)  # at one corner of every face
    return area[cosine < 0.5].sum() <= 0.05 * area.sum()


def import_asset(ref: str) -> list:
    """Import asset ``Kind/category/index``. Returns its mesh objects with the asset frame as their own."""
    kind, category, index = ref.split("/")
    usdz = ASSET_ROOT / kind / category / f"{int(index):05d}" / "object.usdz"
    if not usdz.is_file():
        raise FileNotFoundError(f"asset {ref}: {usdz} does not exist")
    known = {key: set(getattr(bpy.data, key).keys()) for key in ("objects", "materials", "images")}
    with quiet():
        bpy.ops.wm.usd_import(
            filepath=str(usdz),
            import_textures_mode="IMPORT_PACK",
            tex_name_collision_mode="OVERWRITE",
            import_subdivision=True,  # gives a subdivision surface a modifier, by which it is known below
            import_cameras=False,
            import_lights=False,
            create_world_material=False,
            set_frame_range=False,
        )
    bpy.context.view_layer.update()
    new = {key: [item for item in getattr(bpy.data, key) if item.name not in known[key]] for key in known}
    parts = [obj for obj in new["objects"] if obj.type == "MESH"]
    for part in parts:  # bake the transform of the hierarchy into the mesh
        to_asset = part.matrix_world.copy()
        part.parent = None
        part.data.transform(to_asset)
        part.matrix_world = Matrix.Identity(4)
        if part.modifiers or not normals_fit(part.data):
            # Blender shades with the normals that the file gives, and for some assets those are not usable.
            # Many are subdivision surfaces: a USD renderer, the simulator's too, works out the normals of
            # one by itself, and the ones in these files are turned by 90 degrees against the geometry. Such
            # normals are replaced by normals from the geometry. The surface is not refined: it is drawn as
            # the mesh that is in the file.
            part.modifiers.clear()
            if "custom_normal" in part.data.attributes:
                part.data.attributes.remove(part.data.attributes["custom_normal"])
            part.data.shade_smooth()
            part.data.set_sharp_from_angle(angle=SMOOTH_ANGLE)
    for obj in new["objects"]:
        if obj.type != "MESH":
            bpy.data.objects.remove(obj)
    # Blender finds an image that it already has by its file path, and the file names of the textures repeat
    # from asset to asset: without a path of its own, the next asset would get the textures of this one.
    for image in new["images"]:
        image.name = f"{ref}:{image.name}"
        image.filepath_raw = f"//{image.name}"
    resolve_materials(new["materials"], usdz, ref)
    return parts


def bounds(parts, matrix: Matrix) -> tuple[np.ndarray, np.ndarray]:
    """Lowest and highest corner of the bounding box of ``parts`` (in their asset frame) after ``matrix``."""
    transform = np.array(matrix)
    lows, highs = [], []
    for part in parts:
        points = np.empty(len(part.data.vertices) * 3, dtype=np.float32)
        part.data.vertices.foreach_get("co", points)
        points = points.reshape(-1, 3).astype(np.float64) @ transform[:3, :3].T + transform[:3, 3]
        lows.append(points.min(axis=0))
        highs.append(points.max(axis=0))
    return np.min(lows, axis=0), np.max(highs, axis=0)


def place(parts, spec: dict, centre: str = "rest") -> np.ndarray:
    """Pose the parts of one object as its entry in the scene file says. Returns its size before yaw."""
    lay = Euler([math.radians(angle) for angle in spec["lay"]], "XYZ").to_matrix().to_4x4()
    rest = lay @ Matrix.Diagonal((*spec["scale"], 1.0))
    yaw = Matrix.Rotation(math.radians(spec["yaw"]), 4, "Z")
    low, high = bounds(parts, rest)
    size = high - low
    x, y, z = spec["pos"]
    if size[2] < SHEET:
        z += SHEET_LIFT
    if centre == "turned":  # the box of the turned object is centred on pos
        low, high = bounds(parts, yaw @ rest)
        pose = Matrix.Translation((x - (low[0] + high[0]) / 2, y - (low[1] + high[1]) / 2, z - low[2])) @ yaw @ rest
    else:  # the box of the object at rest is centred on pos, and the object turns about that centre
        to_centre = Matrix.Translation((-(low[0] + high[0]) / 2, -(low[1] + high[1]) / 2, -low[2]))
        pose = Matrix.Translation((x, y, z)) @ yaw @ to_centre @ rest
    for part in parts:
        part.matrix_world = pose
    return size


def paint(parts, material) -> None:
    """Use ``material`` on these objects only (other objects from the same asset keep theirs)."""
    for part in parts:
        if not part.material_slots:
            part.data.materials.append(None)
        for slot in part.material_slots:
            slot.link = "OBJECT"
            slot.material = material


def size_problem(spec: dict, size: np.ndarray) -> str | None:
    absolute, relative = SIZE_TOLERANCE
    if all(abs(m - d) <= max(absolute, relative * d) for m, d in zip(size, spec["size"], strict=True)):
        return None
    measured = ", ".join(f"{m:.4f}" for m in size)
    return f"{spec['name']} ({spec['asset']}): size in the file {spec['size']}, measured [{measured}]"


# ---------------------------------------------------------------------------------------------
# scene


def add_table(table: dict) -> None:
    width, depth = table["size"]
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, -TABLE_THICKNESS / 2))
    slab = bpy.context.object
    slab.name = "table"
    slab.scale = (width, depth, TABLE_THICKNESS)
    slab.data.materials.append(flat_material("table", table["color"]))


def add_light(scene):
    """Soft daylight: a plain sky, one wide sun and a light backdrop for the camera. Returns the sun."""
    world = bpy.data.worlds.new("daylight")
    scene.world = world
    tree = world.node_tree
    tree.nodes.clear()
    sky, backdrop = tree.nodes.new("ShaderNodeBackground"), tree.nodes.new("ShaderNodeBackground")
    sky.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    sky.inputs["Strength"].default_value = SKY
    backdrop.inputs["Color"].default_value = linear(BACKDROP)
    mix = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(tree.nodes.new("ShaderNodeLightPath").outputs["Is Camera Ray"], mix.inputs[0])
    tree.links.new(sky.outputs[0], mix.inputs[1])
    tree.links.new(backdrop.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], tree.nodes.new("ShaderNodeOutputWorld").inputs["Surface"])

    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    scene.collection.objects.link(sun)
    return sun


def point_sun(sun, travels: Vector, angle: float) -> None:
    """Turn the sun so that its light travels along ``travels``; the table top keeps getting SUN from it."""
    travels = travels.normalized()
    sun.rotation_euler = travels.to_track_quat("-Z", "Y").to_euler()
    sun.data.energy = SUN / -travels.z
    sun.data.angle = angle


def add_line(name: str, spec: dict) -> None:
    """The red line in a mug, as its entry gives it: ``mark`` has the middle of the opening in the frame of the
    mug's outline, the height above the underside, and the radius of the wall there."""
    mark = spec["mark"]
    yaw = Matrix.Rotation(math.radians(spec["yaw"]), 3, "Z")
    middle = Vector(spec["pos"]) + yaw @ Vector((*mark["middle"], mark["height"]))
    bpy.ops.mesh.primitive_torus_add(
        location=middle, major_radius=mark["radius"], minor_radius=MARK_TUBE, major_segments=96
    )
    ring = bpy.context.object
    ring.name = f"{name}:mark"
    ring.data.materials.append(flat_material("mark", MARK_COLOR))
    ring.data.shade_smooth()


def add_level_marks(scene, placed: dict, pour: dict) -> None:
    """The marked line: a thin ring on the inner wall of each marked cup."""
    material = flat_material("mark", MARK_COLOR)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for name in MARKED_CUPS:
        if name not in placed:
            continue
        low, high = bounds(placed[name], placed[name][0].matrix_world)
        height = low[2] + pour["cup_floor"] + pour["mark_height"]
        centre = Vector(((low[0] + high[0]) / 2, (low[1] + high[1]) / 2, height))
        walls = []
        for step in range(12):  # distance from the axis of the cup to its inner wall
            direction = Matrix.Rotation(step * math.tau / 12, 3, "Z") @ Vector((1.0, 0.0, 0.0))
            hit, where, _normal, _face, obj, _matrix = scene.ray_cast(depsgraph, centre, direction, distance=0.2)
            if hit and obj.original in placed[name]:
                walls.append((where - centre).length)
        wall = float(np.median(walls)) if walls else CUP_RADIUS
        # the tube lies against the wall from inside; it must not come out on the other side of a thin wall
        radius = wall - 0.7 * MARK_TUBE
        bpy.ops.mesh.primitive_torus_add(
            location=centre, major_radius=radius, minor_radius=MARK_TUBE, major_segments=96
        )
        ring = bpy.context.object
        ring.name = f"{name}:mark"
        ring.data.materials.append(material)
        ring.data.shade_smooth()


def build_scene(data: dict, pilot_id: str, which: str, centre: str = "rest") -> list[str]:
    """Start from an empty file and build one scene. Returns the size problems that were found."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    add_table(data["table"])
    assets: dict[str, list] = {}  # asset -> the objects of its first use, which later uses copy
    placed: dict[str, list] = {}
    problems = []
    for spec in data["pilots"][pilot_id][which]["objects"]:
        if spec["asset"] in assets:
            parts = [part.copy() for part in assets[spec["asset"]]]
            for part in parts:
                scene.collection.objects.link(part)
                for slot in part.material_slots:
                    slot.link = "DATA"  # the asset's own material, whatever colour the first use was given
        else:
            parts = assets[spec["asset"]] = import_asset(spec["asset"])
        for part in parts:
            part.name = spec["name"]
        if "color" in spec:
            paint(parts, flat_material(f"{spec['name']}:color", spec["color"]))
        problem = size_problem(spec, place(parts, spec, centre))
        if problem:
            problems.append(problem)
        placed[spec["name"]] = parts
        if "mark" in spec:
            add_line(spec["name"], spec)
    bpy.context.view_layer.update()
    if pilot_id == POUR_PILOT and which == "upgraded" and "pour" in data:
        add_level_marks(scene, placed, data["pour"])
    return problems


# ---------------------------------------------------------------------------------------------
# cameras and rendering


def declared_corners(data: dict):
    """Corners of the box that the file declares for every object of every scene, and their mirror images
    in x (the mirror images keep the camera on the centre line of the table)."""
    for pilot in data["pilots"].values():
        for which in ("original", "upgraded"):
            for spec in pilot[which]["objects"]:
                (x, y, z), (sx, sy, sz) = spec["pos"], spec["size"]
                cos, sin = math.cos(math.radians(spec["yaw"])), math.sin(math.radians(spec["yaw"]))
                for u, v, w in itertools.product((-sx / 2, sx / 2), (-sy / 2, sy / 2), (0.0, sz)):
                    px, py = x + u * cos - v * sin, y + u * sin + v * cos
                    yield from ((px, py, z + w), (-px, py, z + w))


def add_perspective_camera(scene, data: dict):
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.collection.objects.link(camera)
    camera.data.lens = LENS
    camera.location = VIEW_FROM
    camera.rotation_euler = (VIEW_AT - VIEW_FROM).to_track_quat("-Z", "Y").to_euler()
    scene.render.resolution_x, scene.render.resolution_y = PICTURE
    bpy.context.view_layer.update()
    # fit with a narrower field of view, so that the border stays free in the real one
    camera.data.sensor_width *= 1.0 - 2.0 * FRAME_MARGIN
    corners = [value for corner in declared_corners(data) for value in corner]
    camera.location = camera.camera_fit_coords(bpy.context.evaluated_depsgraph_get(), corners)[0]
    camera.data.sensor_width /= 1.0 - 2.0 * FRAME_MARGIN
    return camera


def add_top_camera(scene):
    camera = bpy.data.objects.new("top", bpy.data.cameras.new("top"))
    scene.collection.objects.link(camera)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = TOP_X[1] - TOP_X[0]
    camera.location = (sum(TOP_X) / 2, sum(TOP_Y) / 2, 3.0)  # looks down; image up is +y, away from the robot
    return camera


def setup_cycles(scene, samples: int) -> None:
    scene.render.engine = "CYCLES"
    preferences = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            preferences.compute_device_type = backend
        except TypeError:
            continue
        preferences.get_devices()
        devices = [device for device in preferences.devices if device.type == backend]
        if devices:
            for device in preferences.devices:
                device.use = device in devices
            scene.cycles.device = "GPU"
            break
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"


def render(scene, camera, size: tuple[int, int], path: Path) -> None:
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.filepath = str(path)
    with quiet():
        bpy.ops.render.render(write_still=True)


def main() -> None:
    parser = argparse.ArgumentParser(prog="render_scenes.py", description="Render the pilot scenes of scenes.json.")
    parser.add_argument("pilots", nargs="*", help="pilot ids; all pilots if none is given")
    parser.add_argument("--which", choices=("original", "upgraded", "both"), default="both")
    parser.add_argument("--samples", type=int, default=128)
    parser.add_argument("--out", type=Path, default=OUT_DIR, help=f"output folder (default {OUT_DIR})")
    parser.add_argument("--scenes", type=Path, default=SCENES, help="scene file (default: the one of the old deck)")
    parser.add_argument(
        "--centre",
        choices=("rest", "turned"),
        default="rest",
        help="the bounding box that is centred on pos: of the object before yaw (default) or after yaw",
    )
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    data = json.loads(args.scenes.read_text(encoding="utf-8"))
    unknown = [pilot_id for pilot_id in args.pilots if pilot_id not in data["pilots"]]
    if unknown:
        parser.error(f"unknown pilot id {', '.join(unknown)}; the file has {', '.join(data['pilots'])}")
    args.out.mkdir(parents=True, exist_ok=True)
    top_size = (TOP_WIDTH, round(TOP_WIDTH * (TOP_Y[1] - TOP_Y[0]) / (TOP_X[1] - TOP_X[0])))

    for pilot_id in args.pilots or data["pilots"]:
        for which in ("original", "upgraded") if args.which == "both" else (args.which,):
            started = time.monotonic()
            problems = build_scene(data, pilot_id, which, args.centre)
            scene = bpy.context.scene
            sun = add_light(scene)
            setup_cycles(scene, args.samples)
            views = [("picture", add_perspective_camera(scene, data), PICTURE, args.out / f"{pilot_id}_{which}.png")]
            if which == "upgraded":
                views.append(("plan", add_top_camera(scene), top_size, args.out / f"{pilot_id}_upgraded_top.png"))
            for view, camera, size, path in views:
                point_sun(sun, *SUNLIGHT[view])
                render(scene, camera, size, path)
            names = ", ".join(path.name for _view, _camera, _size, path in views)
            print(f"{pilot_id} {which}: {names} ({time.monotonic() - started:.0f} s)", flush=True)
            for problem in problems:
                print(f"  size differs: {problem}", flush=True)
    for name in dict.fromkeys(unresolved):
        print(f"material not resolved, rendered mid-grey: {name}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
