"""The part of ``rollout.py`` that runs inside the simulator. Start it through ``rollout.py``.

It uses the project's evaluation entry point, so the scene is built, settled, controlled and judged as in an
evaluation; only the policy is replaced by a robot script. Scripts read object poses from the simulator, which a
policy cannot do: a rollout shows that an execution is possible and what it scores, not that it is easy to see.
"""

import json
from pathlib import Path
import subprocess
import threading
import time
import traceback

import numpy as np

from src.agent_eval.floor import Floor
from task.RoboDojo.next_gen.pilots import kit, layouts, run
from task.RoboDojo.next_gen.pilots.dry import acts_of
from task.RoboDojo.next_gen.pilots.moves import Hands, Unreachable
from task.RoboDojo.next_gen.pilots.seeds import problems_of
from task.RoboDojo.next_gen.pilots.world import Over, Simulator, judge, together

PILOT, OUT = kit.args.task, Path(kit.args.out)
FILM = 3  # commands per video frame: the videos run at three times the real speed
JOBS = kit.args.jobs.split(",") if kit.args.jobs else kit.EPISODES
EPISODES = [(act, int(seed)) for act, seed in (episode.split(":") for episode in JOBS)]


def commit() -> str:
    """The code that is about to run, asked here and not by ``rollout.py``, which may wait long for the simulator."""

    def git(*arguments) -> str:
        done = subprocess.run(["git", *arguments], cwd=Path(__file__).parent, capture_output=True, text=True)
        return done.stdout.strip()

    changed = git("status", "--porcelain", "--untracked-files=no", "--", ":/", ":(top,exclude)docs")  # pages do not run
    return git("rev-parse", "HEAD") + (" with uncommitted changes" if changed else "")


COMMIT = commit()


def play(world: Simulator, act: str, seed: int, folder: Path) -> dict:
    env, own, ask, note = world.env, world.index, world.ask, ""
    scene, most = layouts.sample(PILOT, seed), world.most or env.step_lim

    def places() -> dict:
        return {name: np.round(env.recorders[own].pose(name)[0], 4).tolist() for name in scene}

    begin, hands = ask(places), Hands(world)
    try:
        acts_of(PILOT)[act](hands, scene)
        hands.wait(0.4)
    except Over:
        if env.take_action_cnt[own] >= most:
            note = "step limit"
        elif not env.success[own]:
            note = "ended by a rule of the original check"
    except Unreachable as error:
        note = f"stopped: {error}"
    if not world.actions:
        raise RuntimeError(f"no action was sent; {note}")
    verdict, card = ask(lambda: judge(env, world, folder))
    case = next((c for c in run.cases_of(PILOT) if c.name == act), None)
    return {
        "pilot": PILOT,
        "script": act,
        "seed": seed,
        "commit": COMMIT,
        **verdict,
        "note": note,
        "unlike_the_design": problems_of(case, card) if case else ["no such case"],
        "start": begin,
        "designed_start": {name: np.round(item.pos, 4).tolist() for name, item in scene.items()},
        "end": ask(places),
        "hands": world.log,
        **({"water": ask(lambda: env.where_the_water_is(own))} if hasattr(env, "where_the_water_is") else {}),
        **({"over_the_line_mm": ask(lambda: env.levels_mm(own))} if hasattr(env, "levels_mm") else {}),
    }


def pictures(env, own: int, folder: Path) -> None:
    """What the three cameras see at the start."""
    from PIL import Image

    env.obs_manager.render_for_capture()
    for camera, data in env.obs_manager.get_obs(env_idx_list=[own])[own]["vision"].items():
        Image.fromarray(np.ascontiguousarray(data["color"])).save(folder / f"start_{camera}.png")


def ready(env) -> None:
    """The first look at the scenes, for KATA and for RoboDojo's own check."""
    for own in range(env.num_envs):
        env.locate(own)
    env.run_reward()
    if hasattr(env, "get_score"):
        env.get_score()


def record(world: Simulator, act: str, seed: int) -> None:
    env, own, begin, folder = world.env, world.index, time.time(), OUT / act / f"seed{seed}"
    folder.mkdir(parents=True, exist_ok=True)
    if kit.args.cameras:
        world.ask(lambda: pictures(env, own, folder))
    result = play(world, act, seed, folder)

    def films() -> None:
        for message in env.save_video(own, str(folder / "video.mp4"), "all") or []:
            print(message, flush=True)
        env._abort_video_writers([own])

    if kit.args.cameras:
        world.ask(films)
    result["seconds"] = round(time.time() - begin, 1)
    (folder / "result.json").write_text(json.dumps(result, indent=1))
    print(f"\n[rollout] {act} seed {seed}: {result['total']} {result['kata_success']} {result['note']}", flush=True)


def one_after_the_other(env, index: int) -> None:
    ready(env)
    record(Simulator(env, FILM if kit.args.cameras else 0), *EPISODES[index])


def side_by_side(env, _) -> None:
    """Every environment has a thread that plays all scripts for its scene, and all robots move at the same time."""
    ready(env)
    most, env.step_lim = env.step_lim, 10**9  # every episode has a limit of its own
    floor, tables = Floor(together(env, FILM if kit.args.cameras else 0)), [int(seed) for seed in kit.EPISODES]
    todo = {seed: [act for act, own in reversed(EPISODES) if own == seed] for seed in tables}

    def table(own: int) -> None:
        used = False
        while todo[tables[own]]:
            act = todo[tables[own]].pop()
            floor.begin(own)
            try:
                if used:
                    floor.ask(lambda: fresh(env, own))
                used, world = True, Simulator(env, 0, own, floor)
                world.most = most
                record(world, act, tables[own])
            except Exception as error:
                print(f"\n[rollout] {act} seed {tables[own]} failed: {type(error).__name__}: {error}", flush=True)
                traceback.print_exc()
            finally:
                floor.end(own)

    threads = [threading.Thread(target=table, args=(own,), daemon=True) for own in range(env.num_envs)]
    for thread in threads:
        thread.start()

    def leave() -> None:
        for thread in threads:
            thread.join()
        floor.leave()

    threading.Thread(target=leave, daemon=True).start()
    floor.serve()


def fresh(env, own: int) -> None:
    """The scene back at its start, and no picture left of what was there before."""
    env.restart(own)
    if kit.args.cameras:
        for _ in range(4):
            env.render()


if kit.args.scenes > 1:
    kit.run(side_by_side, [int(seed) for seed in kit.EPISODES])
else:
    kit.run(one_after_the_other, [seed for _, seed in EPISODES])
