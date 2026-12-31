"""Process spec: the declarative description of an upgraded task and how its process is scored.

A spec is a YAML file.  This module loads it, checks its structure and expands the scene
vocabulary (assets, groups, frames, regions) that signals, events, stages, decisions and
metrics refer to.  Semantic checks (does every reference resolve, is every metric
well-typed) happen in :mod:`kata.compiler`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import Any

import yaml

from kata.errors import SpecError
from kata.trace import EE_ENTITIES, GRIPPER_BODIES, STATIC_BODIES, WILDCARD

AXES = ("outcome", "plan", "staging", "economy", "care")
DEFAULT_AXIS_WEIGHTS = {"outcome": 0.40, "plan": 0.20, "staging": 0.15, "economy": 0.15, "care": 0.10}
OPERATORS = ("lift", "choice", "staging", "coupling", "budget", "information")
DIMENSIONS = ("generalization", "memory", "precision", "long_horizon", "open", "planning")
KINDS = ("upgrade", "composite")
ROBOTS = ("dual_x5", "dual_x5_and_franka_competition")
SCENE_CONFIGS = ("default", "conveyor")
REGION_KINDS = ("support", "container", "slot", "zone")
ASSET_ROLES = ("target", "tool", "fixture", "support", "container", "distractor", "cue", "obstacle")
MOVABLE_ROLES = ("target", "tool", "distractor", "obstacle")

HOME_RADIUS = 0.15  # metres; the tolerance of all_robot_back_to_origin in the base tasks

# Signals every spec can use without defining them.
PRELUDE = {
    "arms_home": "both table arms are retracted: no hand is 15 cm or more further forward or in, or 5 cm lower, than it started",
    "hands_empty": "no object is grasped",
    "arm_travel": "total path length of the two table end-effectors so far (m)",
    "elapsed": "seconds since the episode started",
    "fallen": "how many target/tool objects are more than 10 cm below the table top",
}

# The 42 base tasks of the benchmark and the capability dimension each belongs to
# (mirrors DIMENSION_TASKS in scripts/internal/task_inventory.py).
BASE_TASKS: dict[str, str] = {
    **dict.fromkeys(
        (
            "stack_bowls",
            "push_T",
            "pack_objects_into_box",
            "fold_clothes",
            "hang_mugs",
            "sweep_blocks",
            "pour_liquid_into_cup",
            "make_toast",
            "arrange_largest_number",
            "sort_nesting_dolls_by_size",
            "store_laptop_and_headphones",
            "stack_blocks",
        ),
        "generalization",
    ),
    **dict.fromkeys(
        (
            "cover_blocks",
            "match_and_pick_from_conveyor",
            "swap_blocks",
            "swap_T",
            "press_by_number",
            "imitate_sorting_sequence",
        ),
        "memory",
    ),
    **dict.fromkeys(
        (
            "fasten_screws",
            "plug_in_charger",
            "insert_tubes",
            "pour_balls_into_vase",
            "play_Xylophone",
            "deposit_coin",
            "insert_key",
            "build_tower",
        ),
        "precision",
    ),
    **dict.fromkeys(
        (
            "fill_pen_holder",
            "classify_objects",
            "put_bottles_into_dustbin",
            "play_tic_tac_toe",
            "fill_egg_holder",
            "organize_table",
            "make_kong",
            "play_stacking_toy",
        ),
        "long_horizon",
    ),
    **dict.fromkeys(
        (
            "align_blocks",
            "general_pickup",
            "solve_equation",
            "stack_blocks_by_language",
            "classify_objects_by_language",
            "pick_from_conveyor_by_image",
            "store_tools_in_toolbox",
            "pour_by_language",
        ),
        "open",
    ),
}


class SpecLoader(yaml.SafeLoader):
    """YAML loader with YAML-1.2 booleans: only true/false are booleans.

    PyYAML follows YAML 1.1, where ``on``, ``off``, ``yes`` and ``no`` are booleans too.  The
    spec language uses ``on`` as a key (``regions.<name>.on``, ``layout.place[].on`` and the
    ``on`` operator), so those words must stay plain strings.
    """


SpecLoader.yaml_implicit_resolvers = {
    first: [(tag, pattern) for tag, pattern in resolvers if tag != "tag:yaml.org,2002:bool"]
    for first, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
SpecLoader.add_implicit_resolver(
    "tag:yaml.org,2002:bool", re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$"), list("tTfF")
)


def load_yaml(path: str | Path) -> Any:
    """Parse a spec file (see :class:`SpecLoader` for why this is not ``yaml.safe_load``)."""
    with Path(path).open(encoding="utf-8") as handle:
        return yaml.load(handle, Loader=SpecLoader)  # noqa: S506 - SpecLoader derives from SafeLoader


_ID_RE = re.compile(r"^[a-z][A-Za-z0-9_]*$")
_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_TOP_LEVEL_KEYS = {
    "id",
    "title",
    "kind",
    "base",
    "dimension",
    "operators",
    "robot",
    "scene_config",
    "step_lim",
    "instruction",
    "premise",
    "upgrade",
    "assets",
    "new_assets",
    "groups",
    "points",
    "frames",
    "regions",
    "layout",
    "params",
    "channels",
    "signals",
    "events",
    "stages",
    "decisions",
    "metrics",
    "rules",
    "success",
    "critical",
    "remembers",
    "weights",
    "shaping",
    "notes",
}
_REQUIRED_KEYS = (
    "id",
    "title",
    "kind",
    "base",
    "dimension",
    "operators",
    "step_lim",
    "instruction",
    "premise",
    "upgrade",
    "assets",
    "layout",
    "stages",
    "metrics",
    "success",
)


@dataclass(frozen=True)
class AssetEntry:
    label: str
    ref: str
    count: int | None
    role: str
    doc: str
    members: tuple[str, ...]
    cube: float | str | None = None  # edge length of a cube, or the $param that holds it; read as standing on any side


@dataclass(frozen=True)
class Region:
    """A named surface or volume, fixed in the table frame or riding on an entity."""

    name: str
    kind: str
    attach: str | None
    shape: str  # "box" | "disc" | "ellipse"
    half: tuple[float, float]
    offset: tuple[float, float]
    top: float
    yaw: float
    band: tuple[float, float]
    tag: str | None
    doc: str
    size_param: str | None = None  # the episode parameter that gives [sx, sy]; ``half`` is then its example

    @property
    def size(self) -> tuple[float, float]:
        return (2.0 * self.half[0], 2.0 * self.half[1])


@dataclass(frozen=True)
class Frame:
    """A point that rides on an object: a fixed offset, a functional-point tag or a keypoint."""

    name: str
    parent: str
    offset: tuple[float, float, float] | None
    tag: str | None
    keypoint: str | None
    nominal: tuple[float, float, float] | None = None  # where a tag / keypoint sits by design (parent frame)


@dataclass
class ProcessSpec:
    raw: dict[str, Any]
    path: Path | None
    id: str
    title: str
    kind: str
    base: list[str]
    dimension: str
    operators: list[str]
    robot: str
    scene_config: str
    step_lim: int
    instruction: str
    premise: str
    upgrade: str
    notes: str
    assets: dict[str, AssetEntry] = field(default_factory=dict)
    new_assets: list[dict[str, Any]] = field(default_factory=list)
    objects: set[str] = field(default_factory=set)
    cubes: dict[str, float | str] = field(
        default_factory=dict
    )  # edge length of the objects that are cubes, or a $param
    groups: dict[str, list[str]] = field(default_factory=dict)
    points: dict[str, Any] = field(default_factory=dict)
    frames: dict[str, Frame] = field(default_factory=dict)
    regions: dict[str, Region] = field(default_factory=dict)
    layout: dict[str, Any] = field(default_factory=dict)
    params: dict[str, dict[str, Any]] = field(default_factory=dict)
    channels: dict[str, dict[str, Any]] = field(default_factory=dict)
    signals: dict[str, Any] = field(default_factory=dict)
    events: dict[str, Any] = field(default_factory=dict)
    stages: list[dict[str, Any]] = field(default_factory=list)
    decisions: dict[str, dict[str, Any]] = field(default_factory=dict)
    metrics: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    rules: list[dict[str, Any]] = field(default_factory=list)
    success: dict[str, Any] = field(default_factory=dict)
    critical: tuple[str, ...] = ()  # axes that alone decide the verdict; the others count only in a run that passes
    remembers: tuple[str, ...] = ()  # signals whose last value a robot takes along when it resets the scene
    weights: dict[str, float] = field(default_factory=dict)
    shaping: dict[str, Any] = field(default_factory=dict)

    @property
    def has_support_arm(self) -> bool:
        return self.robot == "dual_x5_and_franka_competition"

    def ee_entities(self) -> tuple[str, ...]:
        names = [name for name, arm in EE_ENTITIES.items() if arm != "support" or self.has_support_arm]
        return tuple(names)

    def contact_bodies(self) -> set[str]:
        grippers = [g for g in GRIPPER_BODIES if g != "support_gripper" or self.has_support_arm]
        return set(self.objects) | set(grippers) | set(STATIC_BODIES) | {WILDCARD, "grippers"}

    def entity_names(self) -> set[str]:
        return set(self.objects) | set(self.ee_entities()) | set(self.points) | set(self.frames) | set(self.regions)

    def support_regions(self) -> list[str]:
        return [name for name, region in self.regions.items() if region.kind == "support"]

    def role_of(self, member: str) -> str:
        for entry in self.assets.values():
            if member in entry.members:
                return entry.role
        raise KeyError(member)

    def prelude_signals(self) -> dict[str, Any]:
        """Definitions of the built-in signals listed in :data:`PRELUDE`."""
        everything = sorted(self.objects)
        loose = sorted(m for entry in self.assets.values() if entry.role in ("target", "tool") for m in entry.members)
        fallen: Any = 0
        if loose:
            fallen = {"each": {"of": loose, "as": "it", "do": {"lt": [{"z": "it"}, -0.10]}, "reduce": "count"}}
        return {
            "arms_home": {
                "and": [
                    {"lt": [{"reached_out": "left_ee"}, HOME_RADIUS]},
                    {"lt": [{"reached_out": "right_ee"}, HOME_RADIUS]},
                ]
            },
            "hands_empty": {"le": [{"n_held": everything}, 0]},
            "arm_travel": {"sum_path": ["left_ee", "right_ee"]},
            "elapsed": {"duration": 1},
            "fallen": fallen,
        }

    def assets_ref(self, member: str) -> str:
        """Asset reference (``Kind/category/index``) behind an object label."""
        for entry in self.assets.values():
            if member in entry.members:
                return entry.ref
        return member


def load_spec(source: str | Path | dict[str, Any]) -> ProcessSpec:
    """Load a spec from a YAML path (or an already parsed mapping) and check its structure."""
    path: Path | None = None
    if isinstance(source, dict):
        raw = source
    else:
        path = Path(source)
        raw = load_yaml(path)
    if not isinstance(raw, dict):
        raise SpecError("a process spec must be a YAML mapping", where=str(path or "<spec>"))
    where = str(raw.get("id") or path or "<spec>")

    unknown = sorted(set(raw) - _TOP_LEVEL_KEYS)
    if unknown:
        raise SpecError(f"unknown top-level keys: {unknown}", where=where)
    missing = [key for key in _REQUIRED_KEYS if key not in raw and not (key == "success" and "critical" in raw)]
    if missing:
        raise SpecError(f"missing required keys: {missing}", where=where)

    spec_id = _text(raw, "id", where)
    if not _ID_RE.match(spec_id):
        raise SpecError("id must be snake_case (uppercase only where it mirrors an asset name)", where=where)
    if path is not None and path.stem != spec_id:
        raise SpecError(f"id {spec_id!r} must equal the file name {path.stem!r}", where=where)

    kind = _choice(raw, "kind", KINDS, where)
    base = raw["base"]
    if not isinstance(base, list) or not base or any(task not in BASE_TASKS for task in base):
        raise SpecError(f"base must list existing benchmark tasks, got {base!r}", where=where)
    if kind == "upgrade" and len(base) != 1:
        raise SpecError("an upgrade spec has exactly one base task", where=where)
    if kind == "composite" and len(base) < 2:
        raise SpecError("a composite spec combines at least two base tasks", where=where)
    operators = raw["operators"]
    if not isinstance(operators, list) or not operators or any(op not in OPERATORS for op in operators):
        raise SpecError(f"operators must be a non-empty subset of {OPERATORS}", where=where)
    step_lim = raw["step_lim"]
    if not isinstance(step_lim, int) or step_lim <= 0:
        raise SpecError("step_lim must be a positive integer", where=where)

    spec = ProcessSpec(
        raw=raw,
        path=path,
        id=spec_id,
        title=_text(raw, "title", where),
        kind=kind,
        base=list(base),
        dimension=_choice(raw, "dimension", DIMENSIONS, where),
        operators=list(operators),
        robot=_choice(raw, "robot", ROBOTS, where, default="dual_x5"),
        scene_config=_choice(raw, "scene_config", SCENE_CONFIGS, where, default="default"),
        step_lim=step_lim,
        instruction=_text(raw, "instruction", where),
        premise=_text(raw, "premise", where),
        upgrade=_text(raw, "upgrade", where),
        notes=str(raw.get("notes", "") or "").strip(),
    )
    _load_assets(spec, where)
    _load_points_and_frames(spec, where)
    _load_regions(spec, where)
    _load_groups(spec, where)
    _load_tables(spec, where)
    _check_unique_names(spec, where)
    return spec


# --------------------------------------------------------------------------------------
# helpers


def _text(raw: dict[str, Any], key: str, where: str) -> str:
    value = raw.get(key)
    if not isinstance(value, str) or not value.strip():
        raise SpecError(f"{key} must be a non-empty string", where=where)
    return " ".join(value.split())


def _choice(raw: dict[str, Any], key: str, allowed: tuple[str, ...], where: str, default: str | None = None) -> str:
    value = raw.get(key, default)
    if value not in allowed:
        raise SpecError(f"{key} must be one of {allowed}, got {value!r}", where=where)
    return value


def _mapping(raw: dict[str, Any], key: str, where: str) -> dict[str, Any]:
    value = raw.get(key) or {}
    if not isinstance(value, dict):
        raise SpecError(f"{key} must be a mapping", where=where)
    return value


def _check_name(name: Any, where: str) -> str:
    if not isinstance(name, str) or not _NAME_RE.match(name):
        raise SpecError(f"{name!r} is not a valid name (letters, digits, underscore)", where=where)
    return name


def _pair(value: Any, where: str, what: str) -> tuple[float, float]:
    if not isinstance(value, list | tuple) or len(value) != 2:
        raise SpecError(f"{what} must be a pair of numbers", where=where)
    return (float(value[0]), float(value[1]))


def _load_assets(spec: ProcessSpec, where: str) -> None:
    assets = _mapping(spec.raw, "assets", where)
    if not assets:
        raise SpecError("a spec needs at least one asset", where=where)
    for label, entry in assets.items():
        here = f"{where}.assets.{label}"
        _check_name(label, here)
        if not isinstance(entry, dict) or "ref" not in entry:
            raise SpecError("an asset needs a 'ref: Kind/category/index'", where=here)
        extra = set(entry) - {"ref", "count", "role", "doc", "cube"}
        if extra:
            raise SpecError(f"unknown asset keys {sorted(extra)}", where=here)
        count = entry.get("count")
        if count is not None and (not isinstance(count, int) or count < 1):
            raise SpecError("count must be a positive integer", where=here)
        role = entry.get("role", "target")
        if role not in ASSET_ROLES:
            raise SpecError(f"role must be one of {ASSET_ROLES}", where=here)
        cube = entry.get("cube")
        if isinstance(cube, str):
            if not cube.startswith("$") or cube[1:] not in (spec.raw.get("params") or {}):
                raise SpecError("cube is the edge length of a cube (m), or a declared $param that holds it", where=here)
        elif cube is not None and (not isinstance(cube, int | float) or isinstance(cube, bool) or cube <= 0):
            raise SpecError("cube is the edge length of a cube (m)", where=here)
        cube = float(cube) if isinstance(cube, int | float) else cube
        members = (label,) if count is None else tuple(f"{label}{i}" for i in range(count))
        spec.assets[label] = AssetEntry(
            label=label,
            ref=str(entry["ref"]),
            count=count,
            role=role,
            doc=str(entry.get("doc", "")),
            members=members,
            cube=cube,
        )
        for member in members:
            if cube is not None:
                spec.cubes[member] = cube
            if member in spec.objects:
                raise SpecError(f"object label {member!r} is defined twice", where=here)
            spec.objects.add(member)
        if count is not None:
            spec.groups[label] = list(members)
    new_assets = spec.raw.get("new_assets") or []
    if not isinstance(new_assets, list):
        raise SpecError("new_assets must be a list", where=where)
    spec.new_assets = list(new_assets)


def _load_groups(spec: ProcessSpec, where: str) -> None:
    for name, members in _mapping(spec.raw, "groups", where).items():
        here = f"{where}.groups.{name}"
        _check_name(name, here)
        if name in spec.groups or name in spec.objects:
            raise SpecError("group name collides with an asset, frame or region name", where=here)
        known = spec.objects | set(EE_ENTITIES) | set(spec.points) | set(spec.frames) | set(spec.regions)
        if not isinstance(members, list) or not members:
            raise SpecError("a group is a non-empty list of labels", where=here)
        flat: list[str] = []
        for member in members:
            if member in spec.groups:
                flat.extend(spec.groups[member])
            elif member in known:
                flat.append(member)
            else:
                raise SpecError(f"unknown group member {member!r}", where=here)
        spec.groups[name] = flat


def _load_points_and_frames(spec: ProcessSpec, where: str) -> None:
    for name, value in _mapping(spec.raw, "points", where).items():
        here = f"{where}.points.{name}"
        _check_name(name, here)
        if isinstance(value, dict):
            if set(value) != {"initial"} or value["initial"] not in spec.objects:
                raise SpecError("a point is [x, y, z] or {initial: <object label>}", where=here)
            spec.points[name] = {"initial": value["initial"]}
        elif isinstance(value, list) and len(value) == 3:
            spec.points[name] = [float(v) for v in value]
        else:
            raise SpecError("a point is [x, y, z] or {initial: <object label>}", where=here)

    for name, value in _mapping(spec.raw, "frames", where).items():
        here = f"{where}.frames.{name}"
        _check_name(name, here)
        if not isinstance(value, dict) or "of" not in value:
            raise SpecError("a frame needs 'of: <object or counted asset>'", where=here)
        extra = set(value) - {"of", "offset", "tag", "keypoint", "nominal", "doc"}
        if extra:
            raise SpecError(f"unknown frame keys {sorted(extra)}", where=here)
        given = [key for key in ("offset", "tag", "keypoint") if key in value]
        if len(given) != 1:
            raise SpecError("a frame needs exactly one of offset / tag / keypoint", where=here)
        offset = nominal = None
        for key in ("offset", "nominal"):
            if key in value and (not isinstance(value[key], list) or len(value[key]) != 3):
                raise SpecError(f"{key} must be [x, y, z]", where=here)
        if "offset" in value:
            if "nominal" in value:
                raise SpecError("nominal documents a tag / keypoint frame; an offset frame needs none", where=here)
            offset = tuple(float(v) for v in value["offset"])
        if "nominal" in value:
            nominal = tuple(float(v) for v in value["nominal"])
        parent = value["of"]
        if parent in spec.objects:
            parents, names = [parent], [name]
        elif parent in spec.assets and spec.assets[parent].count is not None:
            parents = list(spec.assets[parent].members)
            names = [f"{name}{i}" for i in range(len(parents))]
            spec.groups[name] = names
        else:
            raise SpecError(f"frame parent {parent!r} is not an object or counted asset", where=here)
        for frame_name, frame_parent in zip(names, parents, strict=True):
            spec.frames[frame_name] = Frame(
                name=frame_name,
                parent=frame_parent,
                offset=offset,
                tag=None if "tag" not in value else str(value["tag"]),
                keypoint=None if "keypoint" not in value else str(value["keypoint"]),
                nominal=nominal,
            )


def _load_regions(spec: ProcessSpec, where: str) -> None:
    spec.regions["table"] = Region(
        name="table",
        kind="support",
        attach=None,
        shape="box",
        half=(0.8, 0.6),
        offset=(0.0, 0.0),
        top=0.0,
        yaw=0.0,
        band=(-0.03, 0.15),
        tag=None,
        doc="the table top",
    )
    for name, value in _mapping(spec.raw, "regions", where).items():
        here = f"{where}.regions.{name}"
        _check_name(name, here)
        if name == "table":
            raise SpecError("'table' is built in", where=here)
        if not isinstance(value, dict):
            raise SpecError("a region is a mapping", where=here)
        allowed = {
            "on",
            "kind",
            "size",
            "radius",
            "shape",
            "offset",
            "top",
            "yaw",
            "band",
            "tag",
            "grid",
            "array",
            "doc",
        }
        extra = set(value) - allowed
        if extra:
            raise SpecError(f"unknown region keys {sorted(extra)}", where=here)
        kind = value.get("kind", "zone")
        if kind not in REGION_KINDS:
            raise SpecError(f"region kind must be one of {REGION_KINDS}", where=here)
        attach = value.get("on")
        parents: list[str | None] = [attach]
        if attach is not None and attach not in spec.objects:
            entry = spec.assets.get(attach)
            if entry is None or entry.count is None:
                raise SpecError(f"region is attached to unknown object {attach!r}", where=here)
            if "grid" in value or "array" in value:
                raise SpecError("a region on a counted asset cannot also be a grid or an array", where=here)
            parents = list(entry.members)
        if ("size" in value) == ("radius" in value):
            raise SpecError("a region needs exactly one of size: [sx, sy] or radius: r", where=here)
        size_param = None
        if "size" in value:
            size = value["size"]
            if isinstance(size, str) and size.startswith("$"):
                size_param = size[1:]
                declared = _mapping(spec.raw, "params", where).get(size_param)
                if not isinstance(declared, dict) or "example" not in declared:
                    raise SpecError(f"episode parameter {size} is not declared under params", where=here)
                size = declared["example"]
            size = _pair(size, here, "size")
            shape, half = value.get("shape", "box"), (0.5 * size[0], 0.5 * size[1])
            if shape not in ("box", "ellipse"):
                raise SpecError(f"a region with a size is a box or an ellipse, not {shape!r}", where=here)
        else:
            if "shape" in value:
                raise SpecError("a region with a radius is a disc: leave out shape", where=here)
            radius = float(value["radius"])
            shape, half = "disc", (radius, radius)
        if min(half) <= 0:
            raise SpecError("region extent must be positive", where=here)
        offset = _pair(value.get("offset", [0.0, 0.0]), here, "offset")
        band = _pair(value.get("band", [-0.03, 0.15]), here, "band")
        if band[0] >= band[1]:
            raise SpecError("band must be [low, high] with low < high", where=here)
        if "grid" in value and "array" in value:
            raise SpecError("use either grid or array, not both", where=here)

        centres: list[tuple[float, float]]
        if "grid" in value:
            grid = value["grid"]
            if not isinstance(grid, dict) or set(grid) != {"rows", "cols", "pitch"}:
                raise SpecError("grid needs rows, cols and pitch: [px, py]", where=here)
            rows, cols = int(grid["rows"]), int(grid["cols"])
            pitch = _pair(grid["pitch"], here, "grid pitch")
            # Row-major, row 0 farthest from the robot (largest y), column 0 leftmost.
            centres = [
                (
                    offset[0] + (col - 0.5 * (cols - 1)) * pitch[0],
                    offset[1] + (0.5 * (rows - 1) - row) * pitch[1],
                )
                for row in range(rows)
                for col in range(cols)
            ]
        elif "array" in value:
            array = value["array"]
            if not isinstance(array, dict) or set(array) != {"count", "step"}:
                raise SpecError("array needs count and step: [dx, dy]", where=here)
            count = int(array["count"])
            step = _pair(array["step"], here, "array step")
            centres = [
                (offset[0] + (i - 0.5 * (count - 1)) * step[0], offset[1] + (i - 0.5 * (count - 1)) * step[1])
                for i in range(count)
            ]
        else:
            centres = [offset]

        if len(parents) > 1:
            centres = centres * len(parents)
        else:
            parents = parents * len(centres)
        multiple = len(centres) > 1 or "grid" in value or "array" in value
        names = [f"{name}{i}" for i in range(len(centres))] if multiple else [name]
        if multiple:
            spec.groups[name] = names
        for region_name, centre, parent in zip(names, centres, parents, strict=True):
            spec.regions[region_name] = Region(
                name=region_name,
                kind=kind,
                attach=parent,
                shape=shape,
                half=half,
                offset=centre,
                top=float(value.get("top", 0.0)),
                yaw=float(value.get("yaw", 0.0)),
                band=band,
                tag=None if value.get("tag") is None else str(value["tag"]),
                doc=str(value.get("doc", "")),
                size_param=size_param,
            )


def _load_tables(spec: ProcessSpec, where: str) -> None:
    raw = spec.raw
    for name, value in _mapping(raw, "params", where).items():
        here = f"{where}.params.{name}"
        _check_name(name, here)
        if not isinstance(value, dict) or "example" not in value or "doc" not in value:
            raise SpecError("a param needs 'example' and 'doc'", where=here)
        spec.params[name] = value

    for name, value in _mapping(raw, "channels", where).items():
        here = f"{where}.channels.{name}"
        if not isinstance(value, dict) or "doc" not in value or "example" not in value:
            raise SpecError("a channel needs 'doc' and 'example'", where=here)
        extra = set(value) - {"doc", "example", "source", "unit", "for"}
        if extra:
            raise SpecError(f"unknown channel keys {sorted(extra)}", where=here)
        if "for" in value:
            members = spec.groups.get(value["for"])
            if members is None or "{it}" not in name:
                raise SpecError("a templated channel needs 'for: <group>' and '{it}' in its name", where=here)
            for member in members:
                spec.channels[name.replace("{it}", member)] = value
        else:
            spec.channels[name] = value

    spec.signals = _mapping(raw, "signals", where)
    spec.events = _mapping(raw, "events", where)
    for table_name in ("signals", "events"):
        for name in getattr(spec, table_name):
            _check_name(name, f"{where}.{table_name}.{name}")
    spec.decisions = _mapping(raw, "decisions", where)
    for name in spec.decisions:
        _check_name(name, f"{where}.decisions.{name}")

    stages = raw.get("stages")
    if not isinstance(stages, list) or not stages:
        raise SpecError("stages must be a non-empty list", where=where)
    seen: set[str] = set()
    for index, stage in enumerate(stages):
        here = f"{where}.stages[{index}]"
        if not isinstance(stage, dict) or "id" not in stage or "done" not in stage:
            raise SpecError("a stage needs 'id' and 'done'", where=here)
        extra = set(stage) - {"id", "after", "done", "progress", "weight", "doc"}
        if extra:
            raise SpecError(f"unknown stage keys {sorted(extra)}", where=here)
        _check_name(stage["id"], here)
        if stage["id"] in seen:
            raise SpecError(f"stage {stage['id']!r} is defined twice", where=here)
        after = stage.get("after")
        if after is not None and (not isinstance(after, list) or any(a not in seen for a in after)):
            raise SpecError("'after' must list stages defined earlier", where=here)
        seen.add(stage["id"])
    spec.stages = stages

    metrics = raw.get("metrics")
    if not isinstance(metrics, dict) or set(metrics) - set(AXES):
        raise SpecError(f"metrics must be a mapping over the axes {AXES}", where=where)
    for axis in AXES:
        entries = metrics.get(axis) or []
        if not isinstance(entries, list):
            raise SpecError(f"metrics.{axis} must be a list", where=where)
        spec.metrics[axis] = entries

    rules = raw.get("rules") or []
    if not isinstance(rules, list):
        raise SpecError("rules must be a list", where=where)
    rule_ids: set[str] = set()
    for index, rule in enumerate(rules):
        here = f"{where}.rules[{index}]"
        if not isinstance(rule, dict) or "id" not in rule or "never" not in rule:
            raise SpecError("a rule needs 'id' and 'never: <boolean signal>'", where=here)
        extra = set(rule) - {"id", "never", "budget", "grace", "from", "to", "doc"}
        if extra:
            raise SpecError(f"unknown rule keys {sorted(extra)}", where=here)
        _check_name(rule["id"], here)
        if rule["id"] in rule_ids:
            raise SpecError(f"rule {rule['id']!r} is defined twice", where=here)
        rule_ids.add(rule["id"])
    spec.rules = rules

    critical = raw.get("critical")
    if critical is not None:
        if not isinstance(critical, list) or not critical or set(critical) - set(AXES) or len(critical) == len(AXES):
            raise SpecError(f"critical lists some, not all, of the axes {AXES}", where=where)
        if "success" in raw:
            raise SpecError("critical axes decide the verdict: a spec that names them has no 'success'", where=where)
        spec.critical = tuple(axis for axis in AXES if axis in critical)
    remembers = raw.get("remembers") or []
    if not isinstance(remembers, list) or any(name not in spec.signals for name in remembers):
        raise SpecError("remembers lists signals of this spec", where=where)
    spec.remembers = tuple(remembers)

    success = {"all": []} if spec.critical else raw.get("success")
    keys = {"all", "events", "decisions"}
    if spec.critical:
        pass
    elif not isinstance(success, dict) or set(success) - keys or not any(success.get(key) for key in keys):
        raise SpecError(
            "success needs 'all: [boolean signals]', 'events: [event names]' and/or 'decisions: {id: minimum quality}'",
            where=where,
        )
    spec.success = success

    weights = _mapping(raw, "weights", where)
    if set(weights) - set(AXES):
        raise SpecError(f"weights may only name the axes {AXES}", where=where)
    merged = {**DEFAULT_AXIS_WEIGHTS, **{axis: float(value) for axis, value in weights.items()}}
    if any(value < 0 for value in merged.values()) or sum(merged.values()) <= 0:
        raise SpecError("axis weights must be non-negative and not all zero", where=where)
    spec.weights = merged

    spec.shaping = _mapping(raw, "shaping", where)
    if set(spec.shaping) - {"gamma", "scale"}:
        raise SpecError("shaping accepts only gamma and scale", where=where)

    layout = raw.get("layout")
    if not isinstance(layout, dict) or not isinstance(layout.get("place"), list) or not layout["place"]:
        raise SpecError("layout needs a non-empty 'place' list", where=where)
    if set(layout) - {"place", "randomize", "note"}:
        raise SpecError("layout accepts place, randomize and note", where=where)
    spec.layout = layout


def _check_unique_names(spec: ProcessSpec, where: str) -> None:
    """Objects, groups, points, frames, regions, signals and events share one namespace."""
    seen: dict[str, str] = {}
    reserved = set(EE_ENTITIES) | set(GRIPPER_BODIES) | set(STATIC_BODIES) | {WILDCARD, "grippers", "start", "end"}
    reserved |= set(PRELUDE)
    tables = (
        ("object", spec.objects),
        ("group", spec.groups),
        ("point", spec.points),
        ("frame", spec.frames),
        ("region", spec.regions),
        ("signal", spec.signals),
        ("event", spec.events),
        ("decision", spec.decisions),
    )
    for kind, names in tables:
        for name in names:
            if name in reserved and not (kind == "region" and name == "table"):
                raise SpecError(f"{kind} name {name!r} is reserved", where=where)
            previous = seen.get(name)
            if previous is not None:
                raise SpecError(f"name {name!r} is used for both a {previous} and a {kind}", where=where)
            seen[name] = kind
