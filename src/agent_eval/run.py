"""Let a coding agent carry out a pilot in Isaac Sim and score it with KATA.

    export OMNI_KIT_ACCEPT_EULA=YES
    PY=~/anaconda3/envs/dojo6/bin/python
    $PY -m src.agent_eval.run push_T_two_targets --agent claude --model claude-fable-5-2 --seeds 0-2
    $PY -m src.agent_eval.run push_T_two_targets --agent codex --model gpt-6.3-astra --effort high
    $PY -m src.agent_eval.run push_T_two_targets --agent antigravity --model gemini-4-carbon-high
    $PY -m src.agent_eval.run push_T_two_targets --agent none --seeds 0     # connect any MCP client yourself
    $PY -m src.agent_eval.run push_T_two_targets --agent script             # no model: tests the way itself

``rollouts/agents/<pilot>/<agent>_<model>/seed<k>_<n>/`` gets ``result.json``, the scorecard, the trace, the videos of
the three cameras, every call with its answer and pictures (``calls.jsonl``), the prompt and the agent's own record.
See ``report.py`` for a table and ``docs/agents.md`` for how to read it.
"""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from urllib.error import URLError
from urllib.request import Request, urlopen

from contrib.isaacsim61.parity.run import ROOT, launch
from src.agent_eval import scripted
from src.agent_eval.agents import AGENTS, fair, signed_in, start, strangers, surroundings
from task.RoboDojo.next_gen.pilots import layouts
from task.RoboDojo.next_gen.pilots.blind_brief import ROBOT
from task.RoboDojo.next_gen.pilots.rollout import numbers

HERE = Path(__file__).resolve().parent
LAST_WORDS = 60  # seconds an agent has for its closing message once its episode is over
CALLS = 200  # tool calls in one episode; a script pours in steps of a quarter of a second and needs many more
PROMPT = """\
You control a robot in a simulation through the tools of the server "robot". Carry out this instruction:

{instruction}

# The robot

{robot}

# Coordinates

Lengths are centimetres on the table: x to the robot's right, y away from the robot, z up from the table top. The arms
stand at (-30, -45) and (30, -45); the table reaches from -70 to 70 in x and from -60 to 50 in y. A hand is given by the
point between its fingertips and by tilt, yaw and roll, which the tool "move" explains.

# How to work

- {time} You may make {calls} calls, not counting "pixel_to_point".
- Nobody tells you what is on the table or where. Find out from the pictures; "pixel_to_point" turns a pixel into a
  place if you know how high up it is, and a wrist camera can be brought close to a thing.
- After a movement, check in a picture that what you wanted has happened.
- Only the tools of the robot work here. Commands, files and the web are switched off.
- Nobody can answer questions. Decide for yourself.
- When the job is done, bring both hands home and call "done". That ends the episode.
"""

FREE_THINKING = """\
The world stands still while you think and look; only movements and waiting use robot time. There are {seconds:.0f} s
  of it."""
LIMIT = """\
The instruction sets a time limit. The clock {starts}, and it runs while you think and while the robot moves; what the
  simulation takes to compute is not counted. Every answer tells you how much of the {seconds:.0f} s is left. After that
  the scene counts as it is, and only "go_home" still works, once, to bring your arms back."""


def status(url: str) -> dict:
    try:
        with urlopen(url + "/status", timeout=5) as answer:
            return json.loads(answer.read())
    except (URLError, OSError, ValueError):
        return {}


def playing(url: str, index: int) -> bool:
    now = status(url)
    return bool(now.get("open")) and now.get("episode") == index


class Driver(threading.Thread):
    """Waits for each episode of the simulator and lets the agent play it."""

    def __init__(self, args, episodes: list[tuple[int, str]], out: Path):
        super().__init__(daemon=True)
        self.args, self.episodes, self.out, self.stopped = args, episodes, out, threading.Event()

    def until(self, ready, seconds: float = float("inf")):
        begin = time.time()
        while not (found := ready()):
            if self.stopped.is_set() or time.time() - begin > seconds:
                return None
            time.sleep(0.5)
        return found

    def run(self) -> None:
        file = self.out / "server.json"
        if self.until(file.exists) is None:
            return
        time.sleep(0.2)
        url = f"http://127.0.0.1:{json.loads(file.read_text())['port']}"
        for index, (seed, name) in enumerate(self.episodes):
            if self.until(lambda index=index: playing(url, index)) is None:
                return
            now = status(url)
            folder, begin = self.out / name, time.time()
            starts = "starts with your first call" if self.args.agent == "none" else "has started"
            clock = (LIMIT if now["limit"] else FREE_THINKING).format(seconds=now["seconds"], starts=starts)
            prompt = PROMPT.format(robot=ROBOT, instruction=now["instruction"], time=clock, calls=self.args.calls)
            (folder / "prompt.md").write_text(prompt)
            print(f"{name}: the scene is ready", flush=True)
            about = self.let_play(url, index, prompt, seed, folder)
            try:
                urlopen(Request(f"{url}/finish/{index}", b"", method="POST"), timeout=30).read()
            except (URLError, OSError):
                pass
            about["agent_minutes"] = round((time.time() - begin) / 60, 1)
            if self.until((folder / "stage.json").exists, 300) is not None:
                time.sleep(0.2)
                self.store(folder, about)

    def let_play(self, url: str, index: int, prompt: str, seed: int, folder: Path) -> dict:
        args, about = self.args, {"agent": self.args.agent, "model": self.args.model, "effort": self.args.effort}
        if args.agent == "none":
            print(f"\nConnect an MCP client to {url}/mcp and give it this prompt:\n\n{prompt}", flush=True)
            self.until(lambda: not playing(url, index))
            return about
        address = f"{url}/mcp/{index}"  # its own for each episode: late calls must not reach the next one
        if args.agent == "script":
            try:
                scripted.play(address, args.pilot, seed)
            except Exception as error:  # what the simulator made of it is worth storing all the same
                about["agent_error"] = f"{type(error).__name__}: {error}"
            return about
        record = folder / "agent.jsonl"
        with tempfile.TemporaryDirectory() as work, open(record, "w") as out:
            command = start(args.agent, address, prompt, args.model, args.effort, Path(work))
            process = subprocess.Popen(
                command, env=surroundings(), stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT
            )
            deadline = time.time() + 60 * args.minutes
            closing = float("inf")
            while process.poll() is None and time.time() < min(deadline, closing) and not self.stopped.is_set():
                time.sleep(1)
                if closing == float("inf") and not playing(url, index):
                    closing = time.time() + LAST_WORDS
            if process.poll() is None:
                if time.time() >= deadline:
                    about["agent_error"] = f"stopped after {args.minutes:g} minutes"
                process.kill()
            about["agent_exit"] = process.wait()
        return about | {"other_tools": strangers(record)}

    def store(self, folder: Path, about: dict) -> None:
        result = {**about, **json.loads((folder / "stage.json").read_text())}
        if not result["calls"]:
            record = folder / "agent.jsonl"
            last = record.read_text(errors="replace").strip().splitlines()[-1:] if record.exists() else []
            why = result.get("agent_error") or "".join(last)[-300:] or "no output"
            result["agent_error"] = f"it never used the robot: {why}"
        # Only what an agent did with the robot counts as its performance.
        result["valid"] = fair(result)
        (folder / "result.json").write_text(json.dumps(result, indent=1))
        (folder / "stage.json").unlink()
        axes = " ".join(f"{name[0].upper()}{100 * value:.0f}" for name, value in result["axes"].items())
        verdict = f"{'pass' if result['kata_success'] else 'fail'} {result['total']:.1f} [{axes}]"
        print(f"{folder.name}: KATA {verdict}, {result['calls']} calls, {result['ended']}", flush=True)
        if result.get("agent_error"):
            print(f"  {result['agent_error']}", flush=True)
        if not result["valid"]:
            print(f"  NOT VALID, other tools: {', '.join(result.get('other_tools') or []) or 'none'}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pilot", choices=sorted(layouts.PILOTS))
    parser.add_argument("--agent", required=True, choices=[*AGENTS, "none", "script"])
    parser.add_argument(
        "--model", default="", help="as the agent's own program calls it; the default is its frontier model"
    )
    parser.add_argument("--effort", default="", help="how hard the model thinks, in the agent's own terms")
    parser.add_argument("--seeds", default="0", help="which saved scenes, such as 0-4 or 3,7")
    parser.add_argument("--repeat", type=int, default=1, help="how often each scene is played")
    parser.add_argument("--minutes", type=float, default=60, help="that an agent may take for one episode")
    parser.add_argument("--calls", type=int, default=0, help="tool calls in one episode, without pixel_to_point")
    parser.add_argument(
        "--time-factor", type=float, default=2.0, help="robot time, as a multiple of what a policy gets"
    )
    parser.add_argument("--port", type=int, default=0, help="of the robot's server; the default is any free one")
    parser.add_argument("--out", default=str(ROOT / "rollouts/agents"))
    parser.add_argument("--redo", action="store_true", help="also play what has a result")
    args = parser.parse_args()
    if os.environ.get("OMNI_KIT_ACCEPT_EULA") != "YES":
        sys.exit("Isaac Sim needs OMNI_KIT_ACCEPT_EULA=YES, which accepts NVIDIA's licence.")
    args.calls = args.calls or (100 * CALLS if args.agent == "script" else CALLS)
    if args.agent in AGENTS:
        args.model = args.model or AGENTS[args.agent].model
        if AGENTS[args.agent].program() is None:
            sys.exit(f"{AGENTS[args.agent].title} is not installed.")
        if not signed_in(args.agent):
            agent = AGENTS[args.agent]
            sys.exit(f"{agent.title} is not signed in. Do that once with: {agent.program()} {agent.login}")
    out = Path(args.out).resolve() / args.pilot / "_".join(filter(None, (args.agent, args.model, args.effort)))
    out.mkdir(parents=True, exist_ok=True)
    episodes = []
    for seed in numbers(args.seeds):
        for turn in range(args.repeat):
            folder = out / f"seed{seed}_{turn}"
            if (folder / "result.json").exists() and not args.redo:
                continue
            if folder.exists():
                shutil.rmtree(folder)
            episodes.append((seed, folder.name))
    if not episodes:
        print("nothing to do; --redo plays again what has a result")
        return 0
    (out / "server.json").unlink(missing_ok=True)
    settings = {
        "port": args.port,
        "time_factor": args.time_factor,
        "most_calls": args.calls,
        "script": args.agent == "script",
        "by_hand": args.agent == "none",
    }
    arguments = ["--task", args.pilot, "--episodes", ",".join(f"{seed}:{name}" for seed, name in episodes)]
    arguments += ["--out", str(out), "--note", json.dumps(settings)]
    driver = Driver(args, episodes, out)
    driver.start()
    print(f"{len(episodes)} episodes; starting the simulator, log in {out / 'log.txt'}", flush=True)
    minutes = 24 * 60 if args.agent == "none" else args.minutes
    try:
        limit = 900 + len(episodes) * (60 * minutes + 600)
        launch("6.1", HERE / "stage.py", arguments, out / "log.txt", limit, cameras=True, run_id="agent")
        driver.join(20)
    finally:
        driver.stopped.set()
    missing = [name for _, name in episodes if not (out / name / "result.json").exists()]
    if missing:
        print(f"without a result: {missing}; see {out / 'log.txt'}")
    return int(bool(missing))


if __name__ == "__main__":
    sys.exit(main())
