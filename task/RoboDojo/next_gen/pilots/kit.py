"""Start the project's evaluation without a policy and hand every episode to a function.

The scene is built, settled, controlled and judged as in an evaluation. Only scripts that ``launch`` of
``contrib/isaacsim61/parity/run.py`` starts may import this module: importing it starts the simulator.
"""

import argparse
import os
import sys
import traceback
import types

parser = argparse.ArgumentParser()
parser.add_argument("--task", required=True)
parser.add_argument("--episodes", required=True, help="comma-separated, the meaning is up to the script")
parser.add_argument("--jobs", default="", help="what to do in them, if that is something else")
parser.add_argument("--out", required=True)
parser.add_argument("--note", default="", help="stored with the results")
parser.add_argument("--kit-args", default="")
parser.add_argument("--experience", default="")
parser.add_argument("--cameras", action="store_true")
parser.add_argument("--scenes", type=int, default=1, help="how many episodes stand side by side in one simulator")
args = parser.parse_args()
EPISODES = args.episodes.split(",")

sys.path.insert(0, os.getcwd())
os.environ["EVAL_NUM"] = str(len(EPISODES))
sys.argv = ["src/eval_client/main.py", "--task_name", args.task, "--env_cfg_type", "arx_x5"]
sys.argv += ["--num_envs", str(args.scenes), "--headless", "--device_id", "0", "--port", "1"]
sys.argv += ["--policy_name", "demo_policy", "--additional_info", "rollout", "--seed", "0"]
sys.argv += ["--kit_args", args.kit_args]
if args.experience:
    sys.argv += ["--experience", args.experience]
if args.cameras:
    sys.argv += ["--enable_cameras"]

import src.eval_client.main as client  # launches the simulator


class NoPolicy:
    def __init__(self, **kwargs):
        pass

    def call(self, *a, **k):
        return None

    def close(self):
        pass


class NoImages:
    """Stands in for TiledCaptureManager, which cannot be built without the renderer."""

    def __init__(self, num_envs, config, camera_manager, device):
        self.camera_manager = camera_manager

    def initialize(self, sim):
        pass

    reset = destroy = lambda self: None

    def step(self, env_ids=None):
        return [{} for _ in range(self.camera_manager.num_cams)]


sys.modules["src.eval_client.eval_env"].WsModelClient = NoPolicy
if not args.cameras:
    module = types.ModuleType("env.camera_manager.capture.tiled_capture_manager")
    module.TiledCaptureManager = NoImages
    sys.modules[module.__name__] = module


def run(play, layouts: list[int], files: dict[int, str] | None = None) -> None:
    """Call ``play(env, index)`` after the reset of each episode. ``layouts`` names a saved layout per episode;
    ``files`` replaces the saved layouts by other files. With ``--scenes`` above 1 each reset builds that many of the
    layouts side by side, and ``play`` is called once for all of them."""
    make_env, read_config = client.create_eval_env, client.process_config
    if args.scenes > 1:
        client._eval_batch_from_deploy = lambda name: True
    # A task's own number of episodes is its limit in an evaluation; here the caller says how many there are.
    client.process_config = lambda *given, **named: (read_config(*given, **named)[0], len(EPISODES))

    def create_eval_env(config, app, resume_state=None):
        env = make_env(config, app, resume_state=resume_state)
        if files:
            env.seed_manager.seed_info = {index: {"scene_layout": path} for index, path in files.items()}
        env.seed_manager.seed_list = list(layouts)
        env.seed_manager.ed_idx = len(layouts)
        env.persist_resume_manifest = lambda *a, **k: ""
        state, original_reset = {"index": -1}, env.reset

        def reset(seed=None, options=None):
            state["index"] += 1
            original_reset(seed=seed, options=options)

        def run_eval():
            play(env, state["index"])
            env.fail_nums += 1

        def failed(error, env_idxs=None):
            print(f"[rollout] episode {EPISODES[state['index']]} failed: {type(error).__name__}: {error}", flush=True)
            traceback.print_exception(error)
            env.fail_nums += 1

        env.reset, env.run_eval, env.record_batch_failure = reset, run_eval, failed
        return env

    def stop(env, message):
        raise SystemExit(f"[rollout] fatal simulator error: {message}")

    client.create_eval_env = create_eval_env
    client._restart_or_exit = client._exit_for_shell_restart = stop
    try:
        client.main()
    except BaseException:
        traceback.print_exc()
        sys.stdout.flush()
        os._exit(1)
