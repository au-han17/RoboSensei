"""Let coding agents carry out a pilot in Isaac Sim and score them with KATA.

    export OMNI_KIT_ACCEPT_EULA=YES
    PY=~/anaconda3/envs/dojo6/bin/python
    $PY -m src.agent_eval.run push_T_two_targets --agent claude --model claude-fable-5-2 --seeds 0-2
    $PY -m src.agent_eval.run push_T_two_targets --agent codex --model gpt-6.3-astra --effort high
    $PY -m src.agent_eval.run push_T_two_targets --agent claude,codex,antigravity --seeds 0-9 --scenes 10
    $PY -m src.agent_eval.run push_T_two_targets --agent none --seeds 0     # connect any MCP client yourself
    $PY -m src.agent_eval.run push_T_two_targets --agent script             # no model: tests the way itself

``--scenes`` puts that many scenes side by side into one simulator. In each of them one episode follows the other, so
several agents play at the same time and none of them waits while another one thinks.

``rollouts/agents/<pilot>/<agent>_<model>/seed<k>_<n>/`` gets ``result.json``, the scorecard, the trace, the videos of
the three cameras, every call with its answer and pictures (``calls.jsonl``), the prompt and the agent's own record.
See ``report.py`` for a table and ``docs/agents.md`` for how to read it.
"""

import argparse
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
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

from contrib.isaacsim61.parity.run import ROOT, launch, room, simulators
from src.agent_eval import scripted
from src.agent_eval.agents import AGENTS, fair, limits, signed_in, start, strangers, surroundings
from task.RoboDojo.next_gen.pilots import layouts, variants
from task.RoboDojo.next_gen.pilots.blind_brief import ROBOT
from task.RoboDojo.next_gen.pilots.rollout import numbers, side_by_side

HERE = Path(__file__).resolve().parent
LAST_WORDS = 60  # seconds an agent has for its closing message once its episode is over
CALLS = 200  # tool calls in one episode, unless the file of the task names its own; a script needs many more
MINUTES = 120.0  # that an agent may think in one episode, unless the file of the task names its own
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
- Things that move by themselves move only while your robot moves or waits. "wait" with "every" shows what they did.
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


def status(url: str, episode: int) -> dict:
    try:
        with urlopen(f"{url}/status/{episode}", timeout=30) as answer:
            return json.loads(answer.read())
    except (URLError, OSError, ValueError):
        return {}


def post(url: str, about: dict | None = None) -> None:
    data = json.dumps(about or {}).encode()
    urlopen(Request(url, data, {"Content-Type": "application/json"}, method="POST"), timeout=60).read()


SILENCE = 900.0  # seconds without any answer after which a simulator counts as gone
GLANCE = 15.0  # seconds after which the record of a running agent is asked again what is left of its plan
PAUSE = 120.0  # seconds that an agent rests after its program could not get to work, doubled each time in a row
LEAST = {"memory": 8, "gpu": 2}  # GB that must stay free while simulators run
WATCH = 10.0  # seconds between two looks at how many simulators the machine runs
RUNNING: list = []  # sessions of this program whose simulator runs, the youngest last
FAILED: Counter = Counter()  # how often in a row that has happened to an agent


@dataclass
class Job:
    """One episode that is still to be played."""

    seed: int
    folder: Path
    agent: str
    model: str = ""
    effort: str = ""
    more: dict = field(default_factory=dict)  # what the simulator has to know besides

    @property
    def name(self) -> str:
        return f"{self.folder.parent.name}/{self.folder.name}"


class Jobs:
    """What is still to be played in a simulator, and which agents may play now.

    ``together`` is how many episodes of one agent may run at the same time, ``few`` the same for single agents. One
    whose plan is used up is ``tired`` until a certain time; what it still has to play is ``left`` over. ``first`` names
    scenes that an agent plays before its others: if its plan does not last for all, every task has the same ones.
    """

    def __init__(
        self,
        jobs: list[Job],
        together: int = 100,
        tired: dict[str, float] | None = None,
        first: dict[str, list[int]] | None = None,
        few: dict[str, int] | None = None,
    ):
        self.open, self.together, self.tired = list(jobs), together, {} if tired is None else tired
        self.first, self.few = first or {}, few or {}
        self.running: Counter = Counter()
        self.turn, self.stopped = threading.Condition(), threading.Event()

    def next(self, seed: int) -> Job | None:
        """The next episode for a scene, or None if nobody is left who could play it. While others still play, the scene
        waits for an agent whose plan is used up: it may go on before they are through."""
        with self.turn:
            while not self.stopped.is_set():
                able = [job for job in self.open if job.seed == seed and self.tired.get(job.agent, 0) < time.time()]
                if not able:
                    if not any(job.seed == seed for job in self.open) or not any(self.running.values()):
                        return None
                    self.turn.wait(5)
                    continue
                most = lambda agent: self.few.get(agent, self.together)  # noqa: E731
                free = [job for job in able if self.running[job.agent] < most(job.agent) and not self.later(job)]
                if free:
                    waiting = Counter(job.agent for job in self.open)
                    job = min(free, key=lambda job: (self.running[job.agent], -waiting[job.agent]))
                    self.open.remove(job)
                    self.running[job.agent] += 1
                    return job
                self.turn.wait(5)
        return None

    def later(self, job: Job) -> bool:
        """True if its agent still has scenes to begin that come first, and this is none of them."""
        first = self.first.get(job.agent, ())
        return job.seed not in first and any(other.agent == job.agent and other.seed in first for other in self.open)

    def played(self, job: Job, again: bool = False) -> None:
        with self.turn:
            self.running[job.agent] -= 1
            if again:
                self.open.append(job)
            self.turn.notify_all()


class Session:
    """One simulator with some scenes of a pilot, and the agents that play in them."""

    def __init__(self, args, pilot: str, scenes: list[int], jobs: Jobs, out: Path):
        self.args, self.pilot, self.scenes, self.jobs, self.out = args, pilot, scenes, jobs, out
        self.over, self.hung, self.url = threading.Event(), threading.Event(), ""
        self.numbers, self.lock = iter(range(1, 10**6)), threading.Lock()
        self.faults = 0

    def until(self, ready: Callable, seconds: float = float("inf")):
        begin = time.time()
        while not (found := ready()):
            if self.over.is_set() or time.time() - begin > seconds:
                return None
            time.sleep(0.5)
        return found

    def run(self) -> None:
        """Start the simulator and play until nothing is left that anybody could play."""
        self.out.mkdir(parents=True, exist_ok=True)
        for name in ("server.json", "log.txt"):
            (self.out / name).unlink(missing_ok=True)
        settings = {"port": self.args.port, "time_factor": self.args.time_factor}
        arguments = ["--task", self.pilot, "--episodes", ",".join(map(str, self.scenes)), "--out", str(self.out)]
        arguments += ["--scenes", str(len(self.scenes)), "--note", json.dumps(settings)]
        threading.Thread(target=self.direct, daemon=True).start()
        threading.Thread(target=self.give_way, daemon=True).start()
        number = len(self.jobs.open)
        print(f"{self.pilot}: {number} episodes; starting the simulator, log in {self.out / 'log.txt'}", flush=True)
        try:
            minutes = 24 * 60 if any(job.agent == "none" for job in self.jobs.open) else self.args.minutes
            limit = 1800 + number * (60 * minutes + 600)
            log, stage = self.out / "log.txt", HERE / "stage.py"
            run_id = f"agent-{self.pilot}-{os.getpid()}"  # several simulators may run at the same time
            launch("6.1", stage, arguments, log, limit, cameras=True, run_id=run_id, stop=self.hung)
        finally:
            self.over.set()

    def give_way(self) -> None:
        """The machine may run ``SIMULATORS_AT_ONCE`` simulators, and other projects start theirs without asking. If
        there are too many for more than a moment, or memory runs short, the youngest one of this program ends at
        once. What has no result yet is played again as soon as there is a place."""
        if self.until((self.out / "log.txt").exists) is None:  # it is written from the moment the simulator starts
            return
        RUNNING.append(self)
        most, before = int(os.environ.get("SIMULATORS_AT_ONCE", "1")), False
        try:
            while not self.over.wait(WATCH):
                running = len(simulators())
                now = running > most or not room(**LEAST)
                if now and before and RUNNING[-1] is self:
                    why = f"{running} simulators are running" if running > most else "memory runs short"
                    print(f"{self.pilot}: {why}; this one ends and goes on when there is a place", flush=True)
                    self.hung.set()
                    self.over.wait()  # until it is gone nobody else needs to give way
                before = now
        finally:
            RUNNING.remove(self)

    def direct(self) -> None:
        file = self.out / "server.json"
        if self.until(file.exists) is None:
            return
        time.sleep(0.2)
        self.url = f"http://127.0.0.1:{json.loads(file.read_text())['port']}"
        players = [threading.Thread(target=self.player, args=item, daemon=True) for item in enumerate(self.scenes)]
        for player in players:
            player.start()
        for player in players:
            player.join()
        try:
            post(f"{self.url}/play/0", {"leave": True})
        except OSError:  # it is gone already
            pass

    def player(self, index: int, seed: int) -> None:
        """Whoever sits at one scene."""
        while not self.over.is_set() and self.faults < 3 and (job := self.jobs.next(seed)):
            again = True
            try:
                again = not self.play(index, job)
            except (URLError, OSError) as error:  # the simulator is gone
                print(f"{job.name}: {type(error).__name__}: {error}", flush=True)
                self.over.wait(10)
            finally:
                self.jobs.played(job, again)

    def play(self, index: int, job: Job) -> bool:
        """True if the episode has a result now, False if it has to be played again."""
        with self.lock:
            episode = next(self.numbers)
        if job.folder.exists():
            shutil.rmtree(job.folder)
        job.folder.mkdir(parents=True)
        done = job.folder / "stage.json"
        order = {"episode": episode, "folder": str(job.folder), "agent": job.agent, "calls": self.args.calls}
        post(f"{self.url}/play/{index}", order | job.more)
        self.until(lambda: done.exists() or status(self.url, episode).get("open"))
        now, begin = status(self.url, episode), time.time()
        about = {"agent": job.agent, "model": job.model, "effort": job.effort, **job.more}
        if now.get("open"):
            starts = "starts with your first call" if job.agent == "none" else "has started"
            clock = (LIMIT if now["limit"] else FREE_THINKING).format(seconds=now["seconds"], starts=starts)
            prompt = PROMPT.format(robot=ROBOT, instruction=now["instruction"], time=clock, calls=self.args.calls)
            (job.folder / "prompt.md").write_text(prompt)
            print(f"{job.name}: the scene is ready", flush=True)
            about |= self.let_play(episode, prompt, job, now["tools"])
            try:
                post(f"{self.url}/finish/{episode}")
            except (URLError, OSError):
                pass
        about["agent_minutes"] = round((time.time() - begin) / 60, 1)
        if self.until(done.exists, 900) is None:
            if not self.over.is_set():
                print(f"{job.name}: the simulator does not answer any more and is stopped", flush=True)
                self.hung.set()
            return False
        if about.pop("cut", False) or (about.pop("broke", False) and self.broken(job)):
            return False
        FAILED[job.agent] = 0
        return self.store(job, about)

    def broken(self, job: Job) -> bool:
        """The program of an agent has ended with an error before the episode was over, as when its provider cannot be
        reached. True if the episode is to be played again: always if the robot was never used, twice if it was. The
        agent rests a while. What was recorded is kept in a folder ``broken`` beside the episode."""
        kept = job.folder.parent / "broken"
        used = json.loads((job.folder / "stage.json").read_text()).get("calls", 0)
        if used and len(list(kept.glob(f"{job.folder.name}_after*"))) >= 2:
            return False
        kept.mkdir(exist_ok=True)
        job.folder.rename(kept / f"{job.folder.name}_after{used}calls_{time.time():.0f}")
        if self.jobs.tired.get(job.agent, 0) < time.time():  # of several that fail at the same time, one counts
            self.jobs.tired[job.agent] = time.time() + PAUSE * 2 ** min(FAILED[job.agent], 4)
            FAILED[job.agent] += 1
        until = time.strftime("%H:%M:%S", time.localtime(self.jobs.tired[job.agent]))
        print(
            f"{job.name}: the program of {job.agent} broke off after {used} calls; it pauses until {until}", flush=True
        )
        return True

    def let_play(self, episode: int, prompt: str, job: Job, tools: list[str]) -> dict:
        about: dict = {}
        playing = lambda: status(self.url, episode).get("open")  # noqa: E731
        if job.agent == "none":
            print(
                f"\nConnect an MCP client to {self.url}/mcp/{episode} and give it this prompt:\n\n{prompt}", flush=True
            )
            self.until(lambda: not playing())
            return about
        address = f"{self.url}/mcp/{episode}"  # its own for each episode: late calls must not reach the next one
        if job.agent == "script":
            try:
                scripted.play(address, self.pilot, job.seed)
            except Exception as error:  # what the simulator made of it is worth storing all the same
                about["agent_error"] = f"{type(error).__name__}: {error}"
            return about
        record = job.folder / "agent.jsonl"
        with tempfile.TemporaryDirectory() as work, open(record, "w") as out:
            command = start(job.agent, address, prompt, job.model, job.effort, Path(work), tools)
            process = subprocess.Popen(
                command, env=surroundings(), stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT
            )
            begin = looked = heard = time.time()
            closing, late = float("inf"), False
            while process.poll() is None and time.time() < closing and not late and not self.over.is_set():
                time.sleep(1)
                now = status(self.url, episode)  # empty if a busy simulator did not answer in time, which means nothing
                heard = time.time() if now else heard
                if closing == float("inf") and (now.get("open") is False or time.time() - heard > SILENCE):
                    closing = time.time() + LAST_WORDS
                # What the simulation takes is not the agent's fault. One that never asks for its tools must stop too.
                late = bool(now) and (now.get("thought") or time.time() - begin) > 60 * self.args.minutes
                if time.time() - looked > GLANCE:
                    looked = time.time()
                    if limits(job.agent, record).get("cut"):  # nobody has agreed to pay for more
                        break
            if process.poll() is None:
                if late:
                    about["agent_error"] = f"stopped after {self.args.minutes:g} minutes of thinking"
                process.kill()
            about["agent_exit"] = process.wait()
        found = limits(job.agent, record)
        if found.get("until"):
            self.jobs.tired[job.agent] = max(found["until"], self.jobs.tired.get(job.agent, 0))
            until = time.strftime("%d %B, %H:%M", time.localtime(self.jobs.tired[job.agent]))
            print(f"{job.name}: the plan of {job.agent} is used up or nearly so; it pauses until {until}", flush=True)
        unfinished = playing() is not False  # if the episode is still open, something stopped the program in the middle
        about["cut"] = unfinished and bool(found.get("cut"))
        about["broke"] = unfinished and about["agent_exit"] != 0 and "agent_error" not in about
        return about | {"other_tools": strangers(record), "usage": found.get("usage", {})}

    def store(self, job: Job, about: dict) -> bool:
        folder, record = job.folder, job.folder / "agent.jsonl"
        result = {**about, **json.loads((folder / "stage.json").read_text())}
        if "total" not in result:  # something of ours broke
            self.faults += 1
            print(f"{job.name}: {result['ended']}", flush=True)
            return False
        self.faults = 0
        if not result["calls"]:
            last = record.read_text(errors="replace").strip().splitlines()[-1:] if record.exists() else []
            why = result.get("agent_error") or "".join(last)[-300:] or "no output"
            result["agent_error"] = f"it never used the robot: {why}"
        # Only what an agent did with the robot counts as its performance.
        result["valid"] = fair(result)
        (folder / "result.json").write_text(json.dumps(result, indent=1))
        (folder / "stage.json").unlink()
        axes = " ".join(f"{name[0].upper()}{100 * value:.0f}" for name, value in result["axes"].items())
        verdict = f"{'pass' if result['kata_success'] else 'fail'} {result['total']:.1f} [{axes}]"
        print(f"{job.name}: KATA {verdict}, {result['calls']} calls, {result['ended']}", flush=True)
        if result.get("agent_error"):
            print(f"  {result['agent_error']}", flush=True)
        if not result["valid"]:
            print(f"  NOT VALID, other tools: {', '.join(result.get('other_tools') or []) or 'none'}", flush=True)
        return True


def with_limits(args, pilot: str) -> argparse.Namespace:
    """The settings for one task: limits that nobody asked for are those of the task."""
    given, part = argparse.Namespace(**vars(args)), layouts.part(pilot)
    given.calls = args.calls or getattr(part, "CALLS", CALLS)
    given.minutes = args.minutes or getattr(part, "MINUTES", MINUTES)
    return given


def play_all(args, pilot: str, jobs: list[Job], out: Path, tired: dict[str, float] | None = None) -> list[Job]:
    """Play the episodes in as many simulators, one after the other, as it takes. Returns those without a result."""
    args = with_limits(args, pilot)
    rounds = 0
    while jobs and rounds < 4:
        rounds += 1
        queue = Jobs(jobs, args.together, tired, getattr(args, "first", None), getattr(args, "few", None))
        scenes = side_by_side([job.seed for job in jobs], args.scenes)
        Session(args, pilot, scenes, queue, out / f"session{rounds}").run()
        left = [job for job in jobs if not (job.folder / "result.json").exists()]
        if left and all(queue.tired.get(job.agent, 0) > time.time() for job in left):
            return left
        if len(left) == len(jobs):
            break
        jobs = left
    return jobs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pilot", choices=sorted(layouts.PILOTS))
    parser.add_argument("--agent", required=True, help=f"{', '.join(AGENTS)}, or several of these; none; script")
    parser.add_argument(
        "--model", default="", help="as the agent's own program calls it; the default is its frontier model"
    )
    parser.add_argument("--effort", default="", help="how hard the model thinks, in the agent's own terms")
    parser.add_argument("--seeds", default="0", help="which saved scenes, such as 0-4 or 3,7")
    parser.add_argument("--repeat", type=int, default=1, help="how often each scene is played")
    parser.add_argument(
        "--minutes", type=float, default=0, help="that an agent may think; the default is the task's own"
    )
    parser.add_argument("--calls", type=int, default=0, help="tool calls without pixel_to_point; the default likewise")
    parser.add_argument(
        "--time-factor", type=float, default=2.0, help="robot time, as a multiple of what a policy gets"
    )
    parser.add_argument("--port", type=int, default=0, help="of the robot's server; the default is any free one")
    parser.add_argument("--scenes", type=int, default=1, help="how many scenes stand side by side in the simulator")
    parser.add_argument("--variant", default="", choices=["", *variants.names()], help="of the task")
    parser.add_argument("--together", type=int, default=100, help="episodes of one agent at the same time")
    parser.add_argument("--out", default=str(ROOT / "rollouts/agents"))
    parser.add_argument("--redo", action="store_true", help="also play what has a result")
    args = parser.parse_args()
    if os.environ.get("OMNI_KIT_ACCEPT_EULA") != "YES":
        sys.exit("Isaac Sim needs OMNI_KIT_ACCEPT_EULA=YES, which accepts NVIDIA's licence.")
    names = args.agent.split(",")
    if unknown := set(names) - {*AGENTS, "none", "script"}:
        sys.exit(f"no agent {', '.join(sorted(unknown))}")
    args.calls = args.calls or (100 * CALLS if args.agent == "script" else 0)
    for agent in (AGENTS[name] for name in names if name in AGENTS):
        if agent.program() is None:
            sys.exit(f"{agent.title} is not installed.")
    for name in (name for name in names if name in AGENTS and not signed_in(name)):
        sys.exit(
            f"{AGENTS[name].title} is not signed in. Do that once with: {AGENTS[name].program()} {AGENTS[name].login}"
        )
    out, jobs = Path(args.out).resolve() / args.pilot, []
    for name in names:
        model = args.model or (AGENTS[name].model if name in AGENTS else "")
        for seed in numbers(args.seeds):
            for turn in range(args.repeat):
                folder = out / "_".join(filter(None, (name, model, args.effort, args.variant))) / f"seed{seed}_{turn}"
                if (folder / "result.json").exists():
                    if not args.redo:
                        continue
                    (folder / "result.json").unlink()
                jobs.append(Job(seed, folder, name, model, args.effort, {"variant": args.variant}))
    if not jobs:
        print("nothing to do; --redo plays again what has a result")
        return 0
    missing = play_all(args, args.pilot, jobs, out / "sessions" / "_".join(names))
    if missing:
        print(f"without a result: {[job.name for job in missing]}; see {out / 'sessions'}")
    return int(bool(missing))


if __name__ == "__main__":
    sys.exit(main())
