"""Snapshot of the existing RoboDojo asset library.

Process specs may only reference assets that already ship with the benchmark, or that this repository makes
itself (``task/RoboDojo/objects``).  The compiler enforces that against a frozen snapshot of
``Assets/Object/RoboDojo/**/metadata.json`` so the check also works where the (git-ignored) asset tree is absent.

Regenerate with::

    python -m kata inventory --assets-root Assets/Object/RoboDojo
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from kata.errors import SpecError

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INVENTORY_PATH = REPO_ROOT / "task" / "RoboDojo" / "next_gen" / "asset_inventory.json"
OWN_OBJECTS = REPO_ROOT / "task" / "RoboDojo" / "objects"
ASSET_KINDS = ("Rigid", "Geometry", "Articulation", "Garment", "Fluid", "Dynamic", "Clutter")


def build_inventory(assets_root: str | Path) -> dict[str, Any]:
    """Scan an asset tree and return ``{kind: {category: {index: record}}}``."""
    root = Path(assets_root)
    inventory: dict[str, Any] = {}
    for kind in ASSET_KINDS:
        kind_dir = root / kind
        if not kind_dir.is_dir():
            continue
        categories: dict[str, Any] = {}
        for category_dir in sorted(p for p in kind_dir.iterdir() if p.is_dir()):
            instances: dict[str, Any] = {}
            for instance_dir in sorted(p for p in category_dir.iterdir() if p.is_dir() and p.name.isdigit()):
                meta_path = instance_dir / "metadata.json"
                if not meta_path.is_file():
                    continue
                with meta_path.open(encoding="utf-8") as handle:
                    meta = json.load(handle)
                instances[str(int(instance_dir.name))] = _summarise(meta)
            if instances:
                categories[category_dir.name] = instances
        inventory[kind] = categories
    return inventory


def _summarise(meta: dict[str, Any]) -> dict[str, Any]:
    record: dict[str, Any] = {}
    extents = ((meta.get("geometry") or {}).get("aligned_bbox") or {}).get("extents")
    if extents:
        record["size"] = [round(float(v), 4) for v in extents]
    mass = (meta.get("physics") or {}).get("mass")
    if isinstance(mass, int | float):
        record["mass"] = round(float(mass), 4)
    passive = meta.get("passive") or {}
    active = meta.get("active") or {}
    support = {}
    for tag, value in (passive.get("support") or {}).items():
        centres = value.get("center", []) if isinstance(value, dict) else []
        support[tag] = len(centres)
    if support:
        record["support"] = support
    functional = sorted(set(passive.get("functional") or {}) | set(active.get("functional") or {}))
    if functional:
        record["functional"] = functional
    place = sorted(active.get("place") or {})
    if place and place != ["up"]:
        record["place"] = place
    return record


class AssetInventory:
    """Read-only lookup over an inventory snapshot."""

    def __init__(self, data: dict[str, Any]):
        self.data = data

    @classmethod
    def load(cls, path: str | Path | None = None) -> AssetInventory:
        target = Path(path) if path is not None else DEFAULT_INVENTORY_PATH
        with target.open(encoding="utf-8") as handle:
            data = json.load(handle)
        for kind, categories in build_inventory(OWN_OBJECTS).items():
            data[kind] = categories | data.get(kind, {})  # as the loader does, a downloaded category goes first
        return cls(data)

    def resolve(self, ref: str, *, where: str = "") -> tuple[str, str, list[int]]:
        """Validate ``Kind/category/index`` and return ``(kind, category, indices)``.

        ``index`` is an integer, a comma separated list (``2,3,4``) meaning "one of", or ``*``.
        """
        parts = str(ref).split("/")
        if len(parts) != 3:
            raise SpecError(f"asset ref {ref!r} must look like Kind/category/index", where=where)
        kind, category, index_text = parts
        categories = self.data.get(kind)
        if categories is None:
            raise SpecError(f"unknown asset kind {kind!r} in {ref!r}", where=where)
        instances = categories.get(category)
        if instances is None:
            raise SpecError(f"asset category {kind}/{category} does not exist in the asset library", where=where)
        available = sorted(int(key) for key in instances)
        if index_text == "*":
            return kind, category, available
        try:
            indices = [int(item) for item in index_text.split(",")]
        except ValueError as exc:
            raise SpecError(f"asset ref {ref!r} has a malformed index", where=where) from exc
        missing = [index for index in indices if index not in available]
        if missing:
            raise SpecError(
                f"{kind}/{category} has no instance {missing}; available: {_compact(available)}", where=where
            )
        return kind, category, indices

    def record(self, kind: str, category: str, index: int) -> dict[str, Any]:
        return self.data[kind][category][str(index)]

    def tags(self, kind: str, category: str, indices: list[int]) -> set[str]:
        """Support and functional tags shared by every listed instance."""
        shared: set[str] | None = None
        for index in indices:
            record = self.record(kind, category, index)
            tags = set(record.get("support", {})) | set(record.get("functional", []))
            shared = tags if shared is None else shared & tags
        return shared or set()

    def count(self) -> int:
        return sum(len(instances) for categories in self.data.values() for instances in categories.values())


def _compact(indices: list[int]) -> str:
    return ",".join(str(i) for i in indices[:24]) + ("..." if len(indices) > 24 else "")


def write_inventory(assets_root: str | Path, out_path: str | Path | None = None) -> Path:
    target = Path(out_path) if out_path is not None else DEFAULT_INVENTORY_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    inventory = build_inventory(assets_root)
    # One category per line keeps the snapshot diffable without ballooning it.
    lines = ["{"]
    kinds = sorted(inventory)
    for kind_pos, kind in enumerate(kinds):
        lines.append(f"{json.dumps(kind)}: {{")
        categories = sorted(inventory[kind])
        for cat_pos, category in enumerate(categories):
            instances = inventory[kind][category]
            ordered = {key: instances[key] for key in sorted(instances, key=int)}
            body = json.dumps(ordered, separators=(",", ":"))
            comma = "," if cat_pos < len(categories) - 1 else ""
            lines.append(f"{json.dumps(category)}: {body}{comma}")
        lines.append("}" + ("," if kind_pos < len(kinds) - 1 else ""))
    lines.append("}")
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return target
