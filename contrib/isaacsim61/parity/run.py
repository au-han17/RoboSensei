"""Capture tasks on Isaac Sim 5.1 and 6.1, one simulator at a time unless ``SIMULATORS_AT_ONCE`` says otherwise.

    OMNI_KIT_ACCEPT_EULA=YES python3 contrib/isaacsim61/parity/run.py --tasks stack_bowls,push_T
    OMNI_KIT_ACCEPT_EULA=YES python3 contrib/isaacsim61/parity/run.py --tasks all

Captures go to ``.cache/parity/state/<version>/<task>``. With ``--cameras`` the scenes are also
rendered and go to ``.cache/parity/cameras/...``. That does not work for 5.1 with driver 595.112.07 on an
RTX PRO 5000 Blackwell: the renderer crashes at start-up in librtx.scenedb. Others report the same for 595
drivers (isaac-sim/IsaacSim discussion 648); NVIDIA tested 5.1 with 580.65.06.

With ``--replay`` each reset is followed by scripted actions, captured in ``.cache/parity/replay/...``. The
version named first plans them and stores them in ``.cache/parity/plans``; the other one repeats them.

A task that was captured without an error is skipped, so an interrupted sweep can be started again. The
5.1 checkout is only read: bytecode and logs are written here. Set ROBODOJO51_ROOT, ROBODOJO51_ENV or
ROBODOJO61_ENV if they are elsewhere.
"""

import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ROOM = {"memory": 24, "gpu": 10}  # GB that have to be free before a simulator starts, which needs about 8 and 7
CONDA = Path.home() / "anaconda3/envs"
ROOT51 = Path(os.environ.get("ROBODOJO51_ROOT", ROOT.parent / "RoboDojo"))
ENV51 = Path(os.environ.get("ROBODOJO51_ENV", CONDA / "dojo"))
ENV61 = Path(os.environ.get("ROBODOJO61_ENV", CONDA / "dojo6"))
VERSIONS = {
    # The flags of scripts/eval_policy.sh and the experience Isaac Lab picks for them.
    "5.1": {
        "root": ROOT51,
        "env": ENV51,
        "experience": str(ROOT51 / "third_party/IsaacLab/apps/isaaclab.python.kit"),
        "kit_args": (
            "--enable isaacsim.replicator.behavior --enable isaacsim.sensors.camera --/crashreporter/enabled=false"
        ),
    },
    # The flags of contrib/isaacsim61/validate.py.
    "6.1": {
        "root": ROOT,
        "env": ENV61,
        "experience": str(ENV61 / "opt/isaaclab61/apps/isaaclab.python.headless.rendering.kit"),
        "kit_args": (
            "--/app/extensions/registryEnabled=false --/renderer/multiGpu/enabled=false "
            "--/crashreporter/enabled=false --/rtx/hydra/supportMultiTickRate=false "
            "--/plugins/carb.tasking.plugin/threadCount=16"
        ),
    },
}


def simulators() -> list[int]:
    """Processes on the GPU that have Isaac Sim loaded, whoever started them."""
    query = ["nvidia-smi", "--query-compute-apps=pid", "--format=csv,noheader"]
    found = []
    for pid in subprocess.run(query, capture_output=True, text=True).stdout.split():
        try:
            loaded = Path(f"/proc/{pid}/maps").read_text()
        except OSError:  # it has ended, or belongs to somebody else
            continue
        if "isaacsim" in loaded:
            found.append(int(pid))
    return found


def room(memory: float = ROOM["memory"], gpu: float = ROOM["gpu"]) -> bool:
    """Whether so many GB are free. Without numbers: enough for one more simulator, and still some to spare for whoever
    works at the machine."""
    available = next(line for line in Path("/proc/meminfo").read_text().splitlines() if "MemAvailable" in line)
    query = ["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"]
    free = subprocess.run(query, capture_output=True, text=True).stdout.split()
    return int(available.split()[1]) > memory * 2**20 and (not free or int(free[0]) > gpu * 2**10)


@contextmanager
def in_line(cache: Path):
    """A place in the line of those who wait for a simulator; gives a function that says whether nobody stands before.

    Whoever has waited longest comes first. ``SIMULATOR_PATIENCE`` is 2 unless it is set; those with less go before
    all who have more.
    """
    line, patience = cache / "simulator_line", float(os.environ.get("SIMULATOR_PATIENCE", "2"))
    line.mkdir(parents=True, exist_ok=True)
    ticket = line / f"{patience:08.3f}_{time.time():.3f}_{os.getpid()}_{threading.get_ident()}"
    ticket.touch()

    def first() -> bool:
        for other in sorted(line.iterdir()):
            if other == ticket:
                return True
            if Path("/proc", other.name.split("_")[2]).exists():
                return False
            other.unlink(missing_ok=True)  # that program ended without leaving the line
        return True

    try:
        yield first
    finally:
        ticket.unlink(missing_ok=True)


@contextmanager
def place(cache: Path):
    """Wait until one more simulator may run on this machine, and keep that place until the block ends.

    ``SIMULATORS_AT_ONCE`` says how many may run together, those of other projects included; without it, one. The block
    gets a function to call with the new process: until that shows up on the GPU, nobody else may count and start.
    """
    most, turn, door = max(1, int(os.environ.get("SIMULATORS_AT_ONCE", "1"))), None, None
    names = ["simulator.lock", *(f"simulator{n}.lock" for n in range(2, most + 1))]

    def shown(process) -> None:
        begin = time.time()
        while process.poll() is None and time.time() - begin < 180 and process.pid not in simulators():
            time.sleep(1)
        door.close()

    try:
        with in_line(cache) as first:
            while turn is None:
                for name in names if first() else ():
                    file = open(cache / name, "w")
                    try:
                        fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
                        turn = file
                        break
                    except BlockingIOError:
                        file.close()
                else:
                    time.sleep(1)
        told = False
        while door is None:
            door = open(cache / "simulator_door.lock", "w")
            fcntl.flock(door, fcntl.LOCK_EX)
            running = len(simulators())  # another project does not know these locks
            if running < most and room():
                break
            door.close()  # whoever may run more of them than this one need not wait here
            door = None
            if not told:
                why = f"{running} simulators are running" if running >= most else "too little memory is free"
                print(f"waiting: {why}", file=sys.stderr, flush=True)
                told = True
            time.sleep(5)
        yield shown
    finally:
        for file in filter(None, (door, turn)):
            file.close()


def launch(version, script, arguments, log, timeout, *, cameras=False, run_id="parity", stop=None):
    """Run a script that starts the simulator, with the flags and environment an evaluation has. It is ended after
    ``timeout`` seconds, or as soon as ``stop`` is set, a ``threading.Event`` of whoever watches it."""
    setup = VERSIONS[version]
    python, cache = setup["env"] / "bin/python", ROOT / ".cache"
    env = {k: v for k, v in os.environ.items() if not k.startswith(("QT_", "ROBODOJO", "CONDA"))}
    for name in ("DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY"):
        env.pop(name, None)
    env.update(
        PATH=f"{python.parent}:{env['PATH']}",
        PYTHONPATH=f"{setup['root']}:{setup['root'] / 'XPolicyLab'}",
        PYTHONPYCACHEPREFIX=str(cache / f"pycache-{version}"),
        PYTHONNOUSERSITE="1",
        PYTHONUNBUFFERED="1",
        CUDA_VISIBLE_DEVICES="0",
        OMP_NUM_THREADS="16",
        OPENBLAS_NUM_THREADS="16",
        MPLBACKEND="Agg",
        ROBODOJO_RUN_ID=run_id,
    )
    # Kit may load the system C++ runtime before conda's, which newer conda libraries then reject.
    if (setup["env"] / "lib/libstdc++.so.6").exists():
        env["LD_PRELOAD"] = str(setup["env"] / "lib/libstdc++.so.6")
    if version == "6.1":
        env["XDG_CACHE_HOME"] = str(cache / "xdg61")
    # Without a viewport window the renderer never starts, which is what lets 5.1 run on a 595 driver.
    no_window = "" if cameras else " --/exts/omni.kit.viewport.window/startup/disableWindowOnLoad=true"
    command = [str(python), "-u", str(script), *arguments, f"--kit-args={setup['kit_args']}{no_window}"]
    command += ["--experience", setup["experience"]]
    if cameras:
        command.append("--cameras")
    cache.mkdir(exist_ok=True)
    # Being stopped must also end the simulator, which runs in its own process group.
    if threading.current_thread() is threading.main_thread():
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    if os.environ.get("SIMULATOR_CPUS"):  # threads of its own, such as "14-31", where the caller keeps to others
        command = ["taskset", "-c", os.environ["SIMULATOR_CPUS"], *command]
    with place(cache) as started, open(log, "w") as out:
        process = subprocess.Popen(
            command, cwd=setup["root"], env=env, stdout=out, stderr=subprocess.STDOUT, start_new_session=True
        )
        try:
            started(process)
            end = time.time() + timeout
            while stop is not None and process.poll() is None and time.time() < end and not stop.wait(1):
                pass
            process.wait(timeout=0 if stop is not None and stop.is_set() else max(0, end - time.time()))
        except BaseException as error:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
            if not isinstance(error, subprocess.TimeoutExpired):
                raise


def capture(version, task, layouts, out, timeout, cameras, plans, nudge):
    out.mkdir(parents=True, exist_ok=True)
    arguments = ["--task", task, "--layouts", layouts, "--out", str(out)]
    if plans:
        arguments += ["--replay", str(plans)]
    if nudge:
        arguments += ["--nudge", str(nudge)]
    launch(version, HERE / "capture.py", arguments, out / "log.txt", timeout, cameras=cameras, run_id=f"parity-{task}")
    return problems_of(out)


def turned(plans: Path, folder: Path, turn: float) -> Path:
    """A copy of a task's plans with the first joint of both arms turned by ``turn``, eased in over ten commands."""
    folder.mkdir(parents=True, exist_ok=True)
    for file in plans.glob("*.json"):
        plan = json.loads(file.read_text())
        for i, action in enumerate(plan["actions"]):
            for side in ("left", "right"):
                action[f"{side}_arm_joint_state"][0] += turn * min(1.0, (i + 1) / 10)
        (folder / file.name).write_text(json.dumps(plan))
    return folder


def problems_of(out: Path) -> str:
    """Why the capture in ``out`` cannot be used, or an empty string."""
    if not (out / "done.json").exists():
        return "it did not finish"
    resets = json.loads((out / "done.json").read_text())["resets"]
    if errors := [reset["error"] for reset in resets if reset.get("error")]:
        return f"{len(errors)} of {len(resets)} resets failed: {errors[0][:150]}"
    return "" if resets else "it has no resets"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tasks", default="all")
    parser.add_argument("--versions", default="5.1,6.1")
    parser.add_argument("--layouts", default="0,1,2,0")
    parser.add_argument("--timeout", type=int, default=900)
    parser.add_argument("--out", default=str(ROOT / ".cache/parity"))
    parser.add_argument("--cameras", action="store_true", help="also render")
    parser.add_argument("--replay", action="store_true", help="also run the scripted actions of replay.py")
    parser.add_argument("--nudge", type=float, default=0.0, help="metres, see capture.py; goes to <version>-nudged")
    parser.add_argument(
        "--turn", type=float, default=0.0, help="replay with both shoulders turned (rad); goes to <version>-turned<rad>"
    )
    parser.add_argument("--redo", action="store_true", help="capture again even if a result exists")
    args = parser.parse_args()
    if os.environ.get("OMNI_KIT_ACCEPT_EULA") != "YES":
        sys.exit("Isaac Sim needs OMNI_KIT_ACCEPT_EULA=YES, which accepts NVIDIA's licence.")
    # The 5.1 checkout knows the original configs only, not the pilots.
    configs = sorted(p.stem for p in (ROOT51 / "task/RoboDojo/config").glob("*.yml") if not p.stem.startswith("_"))
    tasks = configs if args.tasks == "all" else args.tasks.split(",")
    unknown = set(tasks) - set(configs)
    if unknown:
        sys.exit(f"Unknown tasks: {sorted(unknown)}")
    failed = []
    for task in tasks:
        for version in args.versions.split(","):
            kind = "replay" if args.replay else "cameras" if args.cameras else "state"
            folder = f"{version}-nudged" if args.nudge else version
            folder += f"-turned{args.turn:g}" if args.turn else ""
            out = Path(args.out).resolve() / kind / folder / task
            plans = Path(args.out).resolve() / "plans" / task if args.replay else None
            if not args.redo and not problems_of(out):
                continue
            if args.turn:
                plans = turned(plans, Path(args.out).resolve() / f"plans-turned{args.turn:g}" / task, args.turn)
            if out.exists():
                shutil.rmtree(out)
            begin = time.time()
            problems = capture(version, task, args.layouts, out, args.timeout, args.cameras, plans, args.nudge)
            print(
                f"{'FAIL' if problems else 'ok  '} {version} {task} {time.time() - begin:.0f} s {problems}", flush=True
            )
            if problems:
                failed.append(f"{version}/{task}")
    print(f"finished, {len(failed)} failed: {failed}", flush=True)
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
