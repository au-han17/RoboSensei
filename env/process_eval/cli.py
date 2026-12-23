"""Command line for the process-evaluation framework.

Run from the repository root::

    python -m env.process_eval check      # compile every spec, check coverage of the 42 base tasks
    python -m env.process_eval dry-run    # execute every spec on synthetic episodes (idle audit)
    python -m env.process_eval strategies # scripted expert and flawed episodes, with expectations
    python -m env.process_eval demo       # worked example: four strategies on one task
    python -m env.process_eval describe align_blocks_tri_plane
    python -m env.process_eval score align_blocks_tri_plane trace.npz
    python -m env.process_eval catalog    # regenerate docs/next_gen/03_task_catalog.md
    python -m env.process_eval vocab      # list operators, oracles and metric primitives
    python -m env.process_eval selfcheck  # run the built-in tests

Nothing here starts Isaac Sim.
"""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from env.process_eval.compiler import CompiledSpec, compile_spec, load_inventory
from env.process_eval.errors import SpecError, TraceError
from env.process_eval.inventory import DEFAULT_INVENTORY_PATH, REPO_ROOT, write_inventory
from env.process_eval.spec import BASE_TASKS, DIMENSIONS, OPERATORS

SPEC_ROOT = REPO_ROOT / "task" / "RoboDojo" / "next_gen" / "specs"
CATALOG_PATH = REPO_ROOT / "docs" / "next_gen" / "03_task_catalog.md"


def _emit(text: str = "") -> None:
    sys.stdout.write(text + "\n")


def spec_paths(selection: list[str] | None = None) -> list[Path]:
    """Spec files named on the command line (ids, files or directories); default: all of them."""
    if not selection:
        return sorted(SPEC_ROOT.rglob("*.yml"))
    paths: list[Path] = []
    for item in selection:
        candidate = Path(item)
        if candidate.is_dir():
            paths.extend(sorted(candidate.rglob("*.yml")))
        elif candidate.is_file():
            paths.append(candidate)
        else:
            matches = sorted(SPEC_ROOT.rglob(f"{item}.yml"))
            if not matches:
                raise SystemExit(f"no spec named {item!r} under {SPEC_ROOT}")
            paths.extend(matches)
    return paths


def compile_all(paths: list[Path]) -> tuple[list[CompiledSpec], list[str]]:
    inventory = load_inventory()
    compiled, errors = [], []
    for path in paths:
        try:
            compiled.append(compile_spec(path, inventory=inventory))
        except SpecError as exc:
            errors.append(f"{path.relative_to(REPO_ROOT) if path.is_relative_to(REPO_ROOT) else path}: {exc}")
    return compiled, errors


def coverage(compiled: list[CompiledSpec]) -> dict[str, object]:
    upgrades = [c for c in compiled if c.spec.kind == "upgrade"]
    composites = [c for c in compiled if c.spec.kind == "composite"]
    upgraded = Counter(c.spec.base[0] for c in upgrades)
    return {
        "specs": len(compiled),
        "upgrades": len(upgrades),
        "composites": len(composites),
        "base_tasks_without_upgrade": sorted(set(BASE_TASKS) - set(upgraded)),
        "base_tasks_upgraded_twice": sorted(task for task, count in upgraded.items() if count > 1),
        "base_tasks_used_by_composites": len({task for c in composites for task in c.spec.base}),
        "dimensions": {dim: sum(c.spec.dimension == dim for c in compiled) for dim in DIMENSIONS},
        "operators": {op: sum(op in c.spec.operators for c in compiled) for op in OPERATORS},
        "oracles": dict(sorted(Counter(node.oracle for c in compiled for node in c.decisions).items())),
        "new_assets": sum(len(c.spec.new_assets) for c in compiled),
    }


def cmd_check(args: argparse.Namespace) -> int:
    compiled, errors = compile_all(spec_paths(args.specs))
    for compiled_spec in compiled:
        for warning in compiled_spec.warnings:
            _emit(f"warning  {compiled_spec.id}: {warning}")
    for error in errors:
        _emit(f"ERROR    {error}")
    summary = coverage(compiled)
    _emit(json.dumps(summary, indent=2))
    complete = not args.specs
    missing = summary["base_tasks_without_upgrade"] if complete else []
    if errors or missing:
        _emit(f"FAILED: {len(errors)} spec error(s), {len(missing)} base task(s) without an upgrade")
        return 1
    _emit(f"OK: {len(compiled)} spec(s) compile")
    return 0


def cmd_dry_run(args: argparse.Namespace) -> int:
    from env.process_eval.synthetic import dry_run

    compiled, errors = compile_all(spec_paths(args.specs))
    failures = len(errors)
    for error in errors:
        _emit(f"ERROR    {error}")
    for compiled_spec in compiled:
        try:
            result = dry_run(compiled_spec, seeds=tuple(range(args.seeds)))
        except (SpecError, TraceError) as exc:
            failures += 1
            _emit(f"ERROR    {compiled_spec.id}: {exc}")
            continue
        scores = " ".join(f"{card.total:5.1f}" for card in result.random)
        problems = result.problems()
        failures += bool(problems)
        _emit(
            f"{'ok  ' if not problems else 'FAIL'} {compiled_spec.id:<44} idle {result.idle.total:4.1f}   random {scores}"
        )
        for problem in problems:
            _emit(f"       {problem}")
    _emit(f"{'FAILED' if failures else 'OK'}: {len(compiled)} spec(s) executed, {failures} problem(s)")
    return 1 if failures else 0


def cmd_describe(args: argparse.Namespace) -> int:
    for path in spec_paths([args.spec]):
        _emit(json.dumps(compile_spec(path).describe(), indent=2))
    return 0


def cmd_score(args: argparse.Namespace) -> int:
    from env.process_eval.trace import Trace

    (path,) = spec_paths([args.spec])
    compiled = compile_spec(path)
    card = compiled.evaluate(Trace.load(args.trace))
    _emit(json.dumps(card.to_dict(), indent=2) if args.json else card.format())
    return 0


def cmd_demo(args: argparse.Namespace) -> int:
    from env.process_eval import demo

    results = demo.run()
    _emit(demo.format_table(results))
    if args.detail:
        for card, _ in results.values():
            _emit()
            _emit(card.format())
    return 0


def cmd_catalog(args: argparse.Namespace) -> int:
    from env.process_eval.catalog import render_catalog

    compiled, errors = compile_all(spec_paths(None))
    if errors:
        for error in errors:
            _emit(f"ERROR    {error}")
        return 1
    out = Path(args.out) if args.out else CATALOG_PATH
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_catalog(compiled), encoding="utf-8")
    _emit(f"wrote {out} ({len(compiled)} tasks)")
    return 0


def cmd_vocab(args: argparse.Namespace) -> int:
    from env.process_eval.catalog import render_vocabulary

    _emit(render_vocabulary())
    return 0


def cmd_inventory(args: argparse.Namespace) -> int:
    root = Path(args.assets_root)
    if not root.is_dir():
        raise SystemExit(f"asset root {root} does not exist")
    out = write_inventory(root, Path(args.out) if args.out else DEFAULT_INVENTORY_PATH)
    _emit(f"wrote {out}")
    return 0


def cmd_strategies(args: argparse.Namespace) -> int:
    from env.process_eval import strategies

    compiled, errors = compile_all(spec_paths(args.specs))
    for error in errors:
        _emit(f"ERROR    {error}")
    results, missing = strategies.run_all(compiled)
    if args.detail:
        for spec_results in results.values():
            for result in spec_results:
                if result.card is not None:
                    _emit(f"--- {result.spec} / {result.case.name}: {result.case.doc}")
                    _emit(result.card.format())
    _emit(strategies.render_text(results))
    if args.out:
        titles = {item.id: item.spec.title for item in compiled}
        Path(args.out).write_text(strategies.render_markdown(results, titles), encoding="utf-8")
        _emit(f"wrote {args.out}")
    found = strategies.problems(results)
    cases = sum(len(spec_results) for spec_results in results.values())
    if missing and (args.specs or args.require_all):
        _emit("no strategy file: " + ", ".join(missing))
    failed = bool(found or errors or (missing and args.require_all))
    _emit(
        f"{'FAILED' if failed else 'OK'}: {len(results)} of {len(compiled)} spec(s) have scripted strategies, "
        f"{cases} episode(s), {len(found)} problem(s)"
    )
    return 1 if failed else 0


def cmd_selfcheck(args: argparse.Namespace) -> int:
    from env.process_eval import selfcheck

    return selfcheck.main()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m env.process_eval", description=__doc__.split("\n", 1)[0])
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="compile specs and report coverage")
    check.add_argument("specs", nargs="*", help="spec ids, files or directories (default: all)")
    check.set_defaults(run=cmd_check)

    dry = sub.add_parser("dry-run", help="execute specs on synthetic episodes (idle audit + random)")
    dry.add_argument("specs", nargs="*")
    dry.add_argument("--seeds", type=int, default=3, help="number of random episodes per spec")
    dry.set_defaults(run=cmd_dry_run)

    describe = sub.add_parser("describe", help="print what a spec compiles to")
    describe.add_argument("spec")
    describe.set_defaults(run=cmd_describe)

    score = sub.add_parser("score", help="score a recorded trace (.npz) against a spec")
    score.add_argument("spec")
    score.add_argument("trace")
    score.add_argument("--json", action="store_true")
    score.set_defaults(run=cmd_score)

    strategies = sub.add_parser("strategies", help="score the scripted expert and flawed episodes of each spec")
    strategies.add_argument("specs", nargs="*")
    strategies.add_argument("--detail", action="store_true", help="print the full scorecard of every episode")
    strategies.add_argument("--out", help="also write the result tables as Markdown")
    strategies.add_argument("--require-all", action="store_true", help="fail when a spec has no strategy file")
    strategies.set_defaults(run=cmd_strategies)

    demo = sub.add_parser("demo", help="worked example: four strategies for align_blocks_tri_plane")
    demo.add_argument("--detail", action="store_true")
    demo.set_defaults(run=cmd_demo)

    catalog = sub.add_parser("catalog", help="write the task catalog (Markdown) from the specs")
    catalog.add_argument("--out")
    catalog.set_defaults(run=cmd_catalog)

    vocab = sub.add_parser("vocab", help="list signal operators, oracles and metric primitives")
    vocab.set_defaults(run=cmd_vocab)

    inventory = sub.add_parser("inventory", help="regenerate the asset snapshot from Assets/")
    inventory.add_argument("--assets-root", default=str(REPO_ROOT / "Assets" / "Object" / "RoboDojo"))
    inventory.add_argument("--out")
    inventory.set_defaults(run=cmd_inventory)

    selfcheck = sub.add_parser("selfcheck", help="run the framework's built-in tests")
    selfcheck.set_defaults(run=cmd_selfcheck)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.run(args))
