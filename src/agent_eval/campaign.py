"""Play many tasks with several agents, in as many simulators at a time as the machine is allowed to run.

    export OMNI_KIT_ACCEPT_EULA=YES SIMULATORS_AT_ONCE=2
    ~/anaconda3/envs/dojo6/bin/python -m src.agent_eval.campaign push_T_two_targets,stack_bowls_with_blockers \\
        --agents claude,codex,antigravity --effort high --rounds 0-2,3-9 --out rollouts/tests

All tasks are played in the scenes of the first round before the second one starts, so what is there when time or a plan
runs out covers every task and agent alike. An agent whose plan is used up pauses, and the others go on. Whatever has a
``result.json`` is not played again: the same command goes on where it was stopped. Two of these programs may run at the
same time as long as they play different tasks.

A place in the simulator keeps its scene, so --scenes should be a multiple of the number of scenes in a round. With 16
places for ten scenes, four scenes have only one place, and everything waits for those.
"""

import argparse
import fcntl
import json
import os
from pathlib import Path
import sys
import threading
import time

from contrib.isaacsim61.parity.run import ROOT
from src.agent_eval.agents import AGENTS, signed_in
from src.agent_eval.run import Job, play_all
from task.RoboDojo.next_gen.pilots import layouts, variants
from task.RoboDojo.next_gen.pilots.rollout import numbers


class Plan:
    """What is still to be played, part by part. A part is one task with some scenes and goes to one simulator."""

    def __init__(self, args, tasks: list[str], out: Path, simulator=play_all, pause: float = 30):
        self.args, self.tasks, self.out, self.simulator, self.pause = args, tasks, out, simulator, pause
        self.tired: dict[str, float] = dict(getattr(args, "after", None) or {})
        self.lock, self.busy = threading.Lock(), set()
        self.tries: dict[tuple, int] = {}

    def jobs(self, task: str, scenes: str) -> list[Job]:
        found, only = [], getattr(self.args, "only", {})
        for scene in numbers(scenes):
            for name in self.args.agents:
                if scene not in only.get(name, [scene]):
                    continue
                model = AGENTS[name].model if name in AGENTS else ""
                folder = "_".join(filter(None, (name, model, self.args.effort)))
                for variant in self.args.variants:
                    more = {"variant": variant} if variant else {}
                    path = self.out / task / "_".join(filter(None, (folder, variant))) / f"seed{scene}_0"
                    if not (path / "result.json").exists():
                        found.append(Job(scene, path, name, model, self.args.effort, more))
        return found

    def next(self) -> tuple[str, str, list[Job]] | None:
        """The next part that somebody can play now, with those who can join within three hours. Waits if all who are
        left pause, but not longer than ``--leave``; None if nothing is left."""
        while True:
            left, soonest = False, float("inf")
            with self.lock:
                for scenes in self.args.rounds:
                    for task in self.tasks:
                        part = (task, scenes)
                        jobs = self.jobs(task, scenes)
                        if not jobs or self.tries.get(part, 0) >= 6:
                            continue
                        left = True
                        free = {job.agent: self.tired.get(job.agent, 0) for job in jobs}
                        soonest = min(soonest, *free.values()) if task not in self.busy else 0
                        able = [job for job in jobs if free[job.agent] < time.time()]
                        if able and task not in self.busy:  # one task at a time writes to one place
                            self.busy.add(task)
                            self.tries[part] = self.tries.get(part, 0) + (len(able) == len(jobs))
                            return task, scenes, [job for job in jobs if free[job.agent] < time.time() + 10800]
            if not left:
                return None
            if (leave := getattr(self.args, "leave", 0)) and soonest > time.time() + 60 * leave:
                print(f"nobody can play for {leave} minutes; the same command plays the rest later", flush=True)
                return None
            time.sleep(self.pause)

    def lane(self) -> None:
        """One simulator after the other."""
        while part := self.next():
            task, scenes, jobs = part
            left = len(self.jobs(task, scenes))
            try:
                logs = self.out / task / "sessions" / f"{scenes}_{time.time():.0f}"
                self.simulator(self.args, task, jobs, logs, self.tired)
            except Exception as error:
                print(f"{task}, scenes {scenes}: {type(error).__name__}: {error}", flush=True)
                time.sleep(self.pause)
            finally:
                with self.lock:
                    self.busy.discard(task)
                    if len(self.jobs(task, scenes)) < left:  # only tries that brought nothing count
                        self.tries[task, scenes] = 0


def clock(text: str) -> float:
    """The time of day "16:21" as a moment: the nearest one, which may be yesterday's or tomorrow's."""
    hour, minute = map(int, text.split(":"))
    now = time.localtime()
    days = (time.mktime((now.tm_year, now.tm_mon, now.tm_mday + day, hour, minute, 0, 0, 0, -1)) for day in (-1, 0, 1))
    return min(days, key=lambda moment: abs(moment - time.time()))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("tasks", help="comma-separated, or all")
    parser.add_argument("--agents", default=",".join(AGENTS))
    parser.add_argument("--variants", default="", help="of the tasks; an empty name is the task itself, as in ,name")
    parser.add_argument(
        "--rounds", default="0-2,3-9", help="scenes, such as 0-2,3-9 for a round of three and one of seven"
    )
    parser.add_argument(
        "--first", default="", help="scenes that an agent plays before its others, such as claude:0-4, for a small plan"
    )
    parser.add_argument("--only", default="", help="all scenes that an agent plays this time, such as claude:0-4")
    parser.add_argument("--effort", default="high")
    parser.add_argument("--scenes", type=int, default=10, help="how many scenes stand side by side in one simulator")
    parser.add_argument("--together", type=int, default=5, help="episodes of one agent at the same time per simulator")
    parser.add_argument(
        "--few",
        default="",
        help="the same for single agents, such as claude:5. What begins below 70%% of its plan should end below 90%%",
    )
    parser.add_argument(
        "--after", default="", help="an agent that plays only from a certain time on, such as claude:16:21"
    )
    parser.add_argument(
        "--leave",
        type=float,
        default=0,
        help="end if nobody who is left can play for so many minutes; 0: wait",
    )
    parser.add_argument(
        "--minutes", type=float, default=0, help="that an agent may think; the default is the task's own"
    )
    parser.add_argument("--calls", type=int, default=0, help="tool calls in an episode; the default likewise")
    parser.add_argument("--time-factor", type=float, default=2.0)
    parser.add_argument("--out", default=str(ROOT / "rollouts/tests"))
    args = parser.parse_args()
    if os.environ.get("OMNI_KIT_ACCEPT_EULA") != "YES":
        sys.exit("Isaac Sim needs OMNI_KIT_ACCEPT_EULA=YES, which accepts NVIDIA's licence.")
    args.agents, args.variants, args.rounds = (
        getattr(args, key).split(",") for key in ("agents", "variants", "rounds")
    )
    args.port = 0
    args.after = {
        name: clock(when) for name, _, when in (part.partition(":") for part in args.after.split(",") if part)
    }
    args.few = {name: int(most) for name, _, most in (part.partition(":") for part in args.few.split(",") if part)}
    args.first, args.only = (
        {name: numbers(scenes) for name, _, scenes in (part.partition(":") for part in text.split(",") if part)}
        for text in (args.first, args.only)
    )
    for name in args.agents:
        if name in AGENTS and not signed_in(name):
            sys.exit(f"{AGENTS[name].title} is not signed in.")
    tasks = sorted(layouts.PILOTS) if args.tasks == "all" else args.tasks.split(",")
    if unknown := [f"{task} {name!r}" for task in tasks for name in args.variants if not variants.knows(name, task)]:
        sys.exit(f"There is no such variant: {', '.join(unknown)}")
    plan = Plan(args, tasks, Path(args.out).resolve())
    plan.out.mkdir(parents=True, exist_ok=True)
    locks = []  # one for each task, held until this program ends, however it ends
    for task in tasks:
        (plan.out / task).mkdir(exist_ok=True)
        locks.append(open(plan.out / task / "campaign.lock", "w"))
        try:
            fcntl.flock(locks[-1], fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            sys.exit(f"Another campaign plays {task} in {plan.out}.")
        (plan.out / task / "campaign.json").write_text(json.dumps(vars(args), indent=1))
    lanes = [threading.Thread(target=plan.lane) for _ in range(int(os.environ.get("SIMULATORS_AT_ONCE", "1")))]
    for lane in lanes:
        lane.start()
        time.sleep(5)
    for lane in lanes:
        lane.join()
    missing = [job.name for task in tasks for scenes in args.rounds for job in plan.jobs(task, scenes)]
    print(f"done; without a result: {missing or 'none'}", flush=True)
    return int(bool(missing))


if __name__ == "__main__":
    sys.exit(main())
