"""A table of what the agents did: ``rollouts/agents/summary.md``.

~/anaconda3/envs/dojo6/bin/python -m src.agent_eval.report
"""

import argparse
import json
from pathlib import Path
import sys

from kata.scorecard import in_points
from src.agent_eval.agents import fair, strangers

ROOT = Path(__file__).resolve().parents[2]
AXES = {"staging": "S", "care": "C", "outcome": "O", "plan": "P", "economy": "E"}
HEAD = [
    "Pilot",
    "Agent",
    "Scene",
    "KATA",
    "Beside it",
    *AXES.values(),
    "Original check",
    "Calls",
    "Robot time",
    "Minutes",
]
HEAD += ["Ended"]


def row(path: Path) -> list[str]:
    r, record = json.loads(path.read_text()), path.parent / "agent.jsonl"
    if record.exists():  # judged again, in case the rule for what counts as a foreign tool has changed
        r["other_tools"] = strangers(record)
        r["valid"] = fair(r)
    verdict = f"{'pass' if r['kata_success'] else 'fail'} {in_points(r['total'])}"
    card = path.parent / "scorecard.json"  # some tasks tell more than the verdict, such as "right deal: yes"
    told = json.loads(card.read_text()).get("told", {}) if card.exists() else {}
    beside = "; ".join(f"{name}: {value}" for name, value in told.items())
    name = " ".join(filter(None, (r["agent"], r["model"], r["effort"])))
    ended = "; ".join(filter(None, (r["ended"], r.get("agent_error"))))
    if not r["valid"]:
        ended = f"**not valid:** {', '.join(r.get('other_tools') or []) or ended}"
    return [r["pilot"], name, path.parent.name, verdict, beside, *(f"{100 * r['axes'][axis]:.0f}" for axis in AXES)] + [
        f"{r['original_score']:.0f}",
        str(r["calls"]),
        f"{r['robot_seconds']:.0f} of {r['robot_seconds_allowed']:.0f} s"
        + (f", and {r['thinking_seconds']:.0f} s of thinking" if "thinking_seconds" in r else ""),
        str(r["agent_minutes"]),
        ended.replace("|", "/").replace("\n", " "),
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", default=str(ROOT / "rollouts/agents"))
    out = Path(parser.parse_args().out)
    rows = [row(path) for path in sorted(out.glob("*/*/seed*/result.json"))]
    lines = ["| " + " | ".join(cells) + " |" for cells in [HEAD, [":--"] * len(HEAD), *rows]]
    if rows:
        (out / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines) if rows else f"no results in {out}")
    return int(not rows)


if __name__ == "__main__":
    sys.exit(main())
