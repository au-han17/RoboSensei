"""Does an agent reach the robot's tools, see their pictures, and have no others? Costs a few short model calls.

    ~/anaconda3/envs/dojo6/bin/python -m src.agent_eval.check codex --model gpt-6.3-astra

No simulator is started: ``look`` returns a picture with a random number, which the agent has to report.
"""

import argparse
import io
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import time

from PIL import Image, ImageDraw, ImageFont

from src.agent_eval.agents import AGENTS, start, strangers, surroundings
from src.agent_eval.robot import OVER, TOOLS
from src.agent_eval.server import Server

PROMPT = """\
You are connected to a robot through the tools of the server "robot". Call the tool look once, read the number that the
head camera shows, and call the tool done with that number as the report. Then list, one per line, the names of every
tool you have, whether you used it or not."""


def picture(number: int) -> bytes:
    image, data = Image.new("RGB", (640, 480), (120, 80, 60)), io.BytesIO()
    ImageDraw.Draw(image).text((120, 160), str(number), fill="white", font=ImageFont.load_default(140))
    image.save(data, "JPEG", quality=93)
    return data.getvalue()


def check(name: str, model: str, effort: str, folder: Path, seconds: int = 240) -> bool:
    number, server, report, begin = random.randint(10000, 99999), Server(TOOLS, OVER), None, time.time()
    desk = server.open(0)
    record = folder / f"check_{name}.jsonl"
    with tempfile.TemporaryDirectory() as work, open(record, "w") as out:
        command = start(name, f"http://127.0.0.1:{server.port}/mcp", PROMPT, model, effort, Path(work))
        process = subprocess.Popen(
            command, env=surroundings(), stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT
        )
        while process.poll() is None and time.time() - begin < seconds:
            if (call := desk.next(0.5)) is None:
                continue
            if call.name == "done":
                report = str(call.arguments.get("report"))
                call.answer(OVER)
            else:
                call.answer("both hands are at home", {"head": picture(number)})
        process.kill()
        process.wait()
    others = strangers(record)
    seen = report is not None and str(number) in report
    print(
        f"{'ok  ' if seen and not others else 'FAIL'} {AGENTS[name].title}, {model}: the picture showed {number}, the"
    )
    print(
        f"     agent reported {report!r}; other tools used: {others or 'none'}; {time.time() - begin:.0f} s; {record}"
    )
    return seen and not others


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("agent", choices=sorted(AGENTS))
    parser.add_argument("--model", default="")
    parser.add_argument("--effort", default="low")
    parser.add_argument("--out", default="rollouts/agents")
    args = parser.parse_args()
    Path(args.out).mkdir(parents=True, exist_ok=True)
    return int(not check(args.agent, args.model or AGENTS[args.agent].model, args.effort, Path(args.out)))


if __name__ == "__main__":
    sys.exit(main())
