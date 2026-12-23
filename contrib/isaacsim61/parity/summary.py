"""Turn the comparison of all configs into the table of docs/compat/isaacsim61.md.

    python3 contrib/isaacsim61/parity/summary.py comparison.json [sensitivity.json]

``comparison.json`` comes from ``compare.py --json``. ``sensitivity.json`` is the same for ``--versions
5.1,5.1-nudged``: how far objects end up from where they would, on 5.1 alone, if they settle from 0.1 mm higher.
"""

import json
from pathlib import Path
import sys

POSES = ("settled position (mm)", "settled rotation (deg)")


def describe(quantity: str, row: dict) -> str:
    thing = row["where"].split(" ", 2)[-1]
    return f"{quantity} {row['size']:.3g} ({thing}, {row['count']} rows)"


def main() -> None:
    results = json.loads(Path(sys.argv[1]).read_text())
    nudged = json.loads(Path(sys.argv[2]).read_text()) if len(sys.argv) > 2 else {}
    print("| Config | Quantities | Largest settled difference | Outside tolerance | The same nudge on 5.1 alone |")
    print("| :-- | --: | :-- | :-- | :-- |")
    for task, rows in sorted(results.items()):
        if "missing" in rows:
            print(f"| `{task}` | - | - | no capture on {' and '.join(rows['missing'])} | |")
            continue
        largest = ", ".join(f"{rows[k]['size']:.2f} {k.split('(')[1][:-1]}" for k in POSES if k in rows)
        wrong = {k: v for k, v in rows.items() if v["differs"]}
        text = "; ".join(describe(k, v) for k, v in list(wrong.items())[:4]) or "none"
        if len(wrong) > 4:
            text += f"; and {len(wrong) - 4} more"
        spread = nudged.get(task, {})
        alone = ", ".join(f"{spread[k]['size']:.2f} {k.split('(')[1][:-1]}" for k in POSES if k in spread)
        print(f"| `{task}` | {len(rows)} | {largest} | {text} | {alone} |")


if __name__ == "__main__":
    main()
