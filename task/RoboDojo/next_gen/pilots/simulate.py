"""The part of ``rollout.py`` that runs inside the simulator. Start it through ``rollout.py``.

It uses the project's evaluation entry point, so the scene is built, settled, controlled and judged as in an
evaluation; only the policy is replaced by a robot script. Scripts read object poses from the simulator, which a
policy cannot do: a rollout shows that an execution is possible and what it scores, not that it is easy to see.
"""

import json
from pathlib import Path
import subprocess
import time

import numpy as np

from task.RoboDojo.next_gen.pilots import kit, layouts, run
from task.RoboDojo.next_gen.pilots.dry import acts_of
from task.RoboDojo.next_gen.pilots.moves import Hands, Unreachable
from task.RoboDojo.next_gen.pilots.seeds import problems_of
from task.RoboDojo.next_gen.pilots.world import Over, Simulator, conditions

PILOT, OUT = kit.args.task, Path(kit.args.out)
FILM = 3  # commands per video frame: the videos run at three times the real speed
EPISODES = [(act, int(seed)) for act, seed in (episode.split(":") for episode in kit.EPISODES)]


def commit() -> str:
    """The code that is about to run, asked here and not by ``rollout.py``, which may wait long for the simulator."""

    def git(*arguments) -> str:
        done = subprocess.run(["git", *arguments], cwd=Path(__file__).parent, capture_output=True, text=True)
        return done.stdout.strip()

    changed = git("status", "--porcelain", "--untracked-files=no")
    return git("rev-parse", "HEAD") + (" with uncommitted changes" if changed else "")


COMMIT = commit()


def play(env, act: str, seed: int) -> dict:
    env.locate(0)
    env.run_reward()
    if hasattr(env, "get_score"):
        env.get_score()
    world, note = Simulator(env, FILM if kit.args.cameras else 0), ""
    scene = layouts.sample(PILOT, seed)
    begin = {name: np.round(env.recorders[0].pose(name)[0], 4).tolist() for name in scene}
    hands = Hands(world)
    try:
        acts_of(PILOT)[act](hands, scene)
        hands.wait(0.4)
    except Over:
        if env.take_action_cnt[0] >= env.step_lim:
            note = "step limit"
        elif not env.success[0]:
            note = "ended by a rule of the original check"
    except Unreachable as error:
        note = f"stopped: {error}"
    if not world.actions:
        raise RuntimeError(f"no action was sent; {note}")
    parts = conditions(env)
    final = env.reward_manager.get_reward(final_check=True, env_idx_list=[0])[0]
    success = bool(env.success[0]) and bool(env.end_flag[0]) or final > 1 - 1e-3
    original = 100.0 if success else 0.0
    if hasattr(env, "get_score"):  # the base tasks without one have no partial score
        original = env.reward_manager.get_score(reward_lst=[1.0 if success else float(final)])[0]
    recorder = env.recorders[0]
    trace = recorder.finish()
    card = env.compiled.evaluate(trace)
    folder = OUT / act / f"seed{seed}"
    folder.mkdir(parents=True, exist_ok=True)
    trace.save(folder / "trace.npz")
    (folder / "scorecard.json").write_text(json.dumps(card.to_dict(), indent=1))
    case = next((c for c in run.cases_of(PILOT) if c.name == act), None)
    return {
        "pilot": PILOT,
        "script": act,
        "seed": seed,
        "commit": COMMIT,
        "actions": world.actions,
        "kata_success": bool(card.success),
        "total": round(float(card.total), 2),
        "axes": {name: round(float(value), 4) for name, value in card.axes.items()},
        "original_success": success,
        "original_score": round(float(original), 2),
        "original_conditions_open": parts,
        "note": note,
        "unlike_the_design": problems_of(case, card) if case else ["no such case"],
        "start": begin,
        "designed_start": {name: np.round(item.pos, 4).tolist() for name, item in scene.items()},
        "end": {name: np.round(recorder.pose(name)[0], 4).tolist() for name in scene},
        "hands": world.log,
        **({"water": env.where_the_water_is(0)} if hasattr(env, "where_the_water_is") else {}),
    }


def episode(env, index: int) -> None:
    act, seed = EPISODES[index]
    begin = time.time()
    folder = OUT / act / f"seed{seed}"
    folder.mkdir(parents=True, exist_ok=True)
    if kit.args.cameras:
        from PIL import Image

        env.obs_manager.render_for_capture()
        for camera, data in env.obs_manager.get_obs(env_idx_list=[0])[0]["vision"].items():
            Image.fromarray(np.ascontiguousarray(data["color"])).save(folder / f"start_{camera}.png")
    result = play(env, act, seed)
    if kit.args.cameras:
        for message in env.save_video(0, str(folder / "video.mp4"), "all") or []:
            print(message, flush=True)
        env._abort_video_writers()
    result["seconds"] = round(time.time() - begin, 1)
    (folder / "result.json").write_text(json.dumps(result, indent=1))
    print(f"[rollout] {act} seed {seed}: {result['total']} {result['kata_success']} {result['note']}", flush=True)


kit.run(episode, [seed for _, seed in EPISODES])
