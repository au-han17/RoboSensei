"""Record what a task looks like after reset, on whichever Isaac Sim the interpreter has.

Runs the project's own evaluation entry point with the policy connection stubbed out, so the
scene is built, settled and observed exactly as in an evaluation. Start it from the root of the
checkout to be measured; ``run.py`` does that for both versions.

    python capture.py --task stack_bowls --layouts 0,1,2,0 --out DIR --kit-args "..." [--experience KIT] [--cameras]

Without ``--cameras`` nothing is rendered: camera poses and lenses are recorded, images are not.

With ``--replay PLANS`` every reset is followed by the scripted actions of ``replay.py`` instead of the
idle reward. ``PLANS/layout<id>.json`` is written by the first run that needs it and repeated by all others.

With ``--nudge 0.0001`` the objects settle from 0.1 mm higher: how far that moves them within one version
says how much of a difference between versions means anything.

Each reset writes ``DIR/<n>_layout<id>/`` with ``state.json``, ``arrays.npz`` and one PNG per camera.
``DIR/done.json`` is written last and lists the resets, so its absence means the run failed.
"""

import argparse
import json
import os
from pathlib import Path
import sys
import time
import traceback
import types

import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument("--task", required=True)
parser.add_argument("--layouts", default="0,1,2,0")
parser.add_argument("--out", required=True)
parser.add_argument("--kit-args", default="")
parser.add_argument("--experience", default="")
parser.add_argument("--cameras", action="store_true")
parser.add_argument("--nudge", type=float, default=0.0, help="lift rigid objects by this many metres before settling")
parser.add_argument("--replay", default="", help="folder with one stored action plan per layout, see replay.py")
args = parser.parse_args()
OUT = Path(args.out).resolve()
OUT.mkdir(parents=True, exist_ok=True)
LAYOUTS = [int(x) for x in args.layouts.split(",")]
STARTED = time.time()

HERE = str(Path(__file__).resolve().parent)
sys.path.insert(0, os.getcwd())
os.environ["EVAL_NUM"] = str(len(LAYOUTS))
sys.argv = ["src/eval_client/main.py", "--task_name", args.task, "--env_cfg_type", "arx_x5", "--num_envs", "1"]
sys.argv += ["--headless", "--device_id", "0", "--policy_name", "demo_policy", "--port", "1"]
sys.argv += ["--additional_info", "parity", "--seed", "0", "--kit_args", args.kit_args]
if args.experience:
    sys.argv += ["--experience", args.experience]
if args.cameras:
    sys.argv += ["--enable_cameras"]

import src.eval_client.main as client  # launches the simulator


class NoPolicy:
    def __init__(self, **kwargs):
        pass

    def call(self, *args, **kwargs):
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


def plain(value):
    """Turn tensors, warp arrays and nested containers into JSON-friendly values."""
    if value is None or isinstance(value, bool | int | float | str):
        return value
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    if hasattr(value, "detach"):
        value = value.detach().cpu().numpy()
    elif hasattr(value, "numpy") and not isinstance(value, np.ndarray):
        value = value.numpy()
    if isinstance(value, np.ndarray | np.generic):
        return np.asarray(value).tolist()
    if isinstance(value, list | tuple | set | range):
        return [plain(v) for v in value]
    return str(value)


def read(target, **getters):
    """Store each getter's result; a getter that fails is recorded instead of hidden."""
    for name, getter in getters.items():
        try:
            target[name] = plain(getter())
        except Exception as error:
            target.setdefault("unreadable", {})[name] = f"{type(error).__name__}: {error}"[:200]


def pose_of(obj):
    position, orientation = obj.get_world_pose()
    return {"position": plain(position), "orientation": plain(orientation)}


def scene_objects(env):
    manager = env.scene_manager
    for kind, registry in (
        ("rigid", manager._rigid_and_dynamic_objects),
        ("articulation", manager._articulation_objects),
        ("garment", manager._garment_objects),
        ("geometry", manager._geometry_objects),
        ("fluid", manager._fluid_objects),
    ):
        for name, obj in registry[0].items():
            yield kind, name, obj
    if manager._tables[0] is not None:
        yield "table", "table", manager._tables[0]


def poses(env):
    result = {}
    for _, name, obj in scene_objects(env):
        read(result, **{name: lambda obj=obj: pose_of(obj)})
    return result


def collision_shapes(path):
    import omni.usd
    from pxr import Usd, UsdPhysics

    root = omni.usd.get_context().get_stage().GetPrimAtPath(path)
    shapes = []
    for prim in Usd.PrimRange(root, Usd.TraverseInstanceProxies()):
        if prim.HasAPI(UsdPhysics.CollisionAPI) and UsdPhysics.CollisionAPI(prim).GetCollisionEnabledAttr().Get():
            approximation = UsdPhysics.MeshCollisionAPI(prim).GetApproximationAttr().Get()
            shapes.append([str(prim.GetPath())[len(path) :], str(prim.GetTypeName()), str(approximation)])
    return sorted(shapes)


def bounds(path, stop_at_bodies=False):
    """Extent of the object's geometry in its own frame, from the mesh points.

    BBoxCache is not used: it boxes the boxes of the parts, and depending on the USD version the
    result grows with the tilt of the object, which would look like a size difference.
    """
    import omni.usd
    from pxr import Usd, UsdGeom, UsdPhysics

    root = omni.usd.get_context().get_stage().GetPrimAtPath(path)
    cache, low, high = UsdGeom.XformCache(), [], []
    prims = Usd.PrimRange(root, Usd.TraverseInstanceProxies())
    for prim in prims:
        if stop_at_bodies and prim != root and prim.HasAPI(UsdPhysics.RigidBodyAPI):
            prims.PruneChildren()
            continue
        if not prim.IsA(UsdGeom.Boundable) or UsdGeom.Imageable(prim).ComputePurpose() not in ("default", "render"):
            continue
        points = UsdGeom.PointBased(prim).GetPointsAttr().Get() if prim.IsA(UsdGeom.PointBased) else None
        if points is None:
            extent = UsdGeom.Boundable.ComputeExtentFromPlugins(UsdGeom.Boundable(prim), Usd.TimeCode.Default())
            if not extent:
                continue
            points = [[extent[i][0], extent[j][1], extent[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)]
        if not len(points):
            continue
        matrix = np.array(cache.ComputeRelativeTransform(prim, root)[0])
        points = np.asarray(points, dtype=float) @ matrix[:3, :3] + matrix[3, :3]
        low.append(points.min(axis=0))
        high.append(points.max(axis=0))
    return [np.min(low, axis=0).tolist(), np.max(high, axis=0).tolist()] if low else None


def parts(path):
    """Every rigid body in the object: its own geometry in its own frame, and its pose in the simulation.

    The scene file is not enough: 6.1 does not write the motion of loose parts back to it, 5.1 does.
    """
    from omni.physx import get_physx_interface
    import omni.usd
    from pxr import Usd, UsdPhysics

    found = {}
    for prim in Usd.PrimRange(omni.usd.get_context().get_stage().GetPrimAtPath(path)):
        if prim.HasAPI(UsdPhysics.RigidBodyAPI):
            body = str(prim.GetPath())
            info = found[body[len(path) :]] = {"bounds": bounds(body, stop_at_bodies=True)}
            pose = get_physx_interface().get_rigidbody_transformation(body)
            if pose.get("ret_val"):
                info["position"], info["rotation"] = plain(list(pose["position"])), plain(list(pose["rotation"]))
    return found


def body_attributes(path):
    import omni.usd

    prim = omni.usd.get_context().get_stage().GetPrimAtPath(path)
    wanted = ("damping", "sleepThreshold", "Iteration", "enableCCD", "kinematic", "rigidBodyEnabled", "maxDepen")
    return {
        a.GetName(): plain(a.Get())
        for a in prim.GetAttributes()
        if any(w.lower() in a.GetName().lower() for w in wanted)
    }


def describe_object(kind, name, obj, arrays):
    path = getattr(obj, "usd_prim_path", None) or getattr(obj, "prim_path", None)
    info = {"kind": kind, "path": path}
    config = getattr(obj, "instance_config", None)
    if config is not None and hasattr(config, "get"):
        info["label"] = plain(config.get("label", None))
    if kind == "fluid":
        positions = np.asarray(obj.get_particle_positions()[0], dtype=float).reshape(-1, 3)
        arrays[f"fluid/{name}"], info["particles"] = positions, len(positions)
        return info
    read(
        info,
        pose=lambda: pose_of(obj),
        scale=lambda: obj.get_world_scale(),
        bounds=lambda: bounds(path),
        parts=lambda: parts(path),
        collision_shapes=lambda: collision_shapes(path),
        body=lambda: body_attributes(path),
    )
    if kind == "garment":
        arrays[f"garment/{name}"] = np.asarray(plain(obj.sample_mesh_vertices()[0]), dtype=float).reshape(-1, 3)
        info["vertices"] = len(arrays[f"garment/{name}"])
    view = getattr(obj, "_rigid_prim_view", None) if kind in ("rigid", "table") else None
    if view is not None:
        read(
            info,
            mass=lambda: view.get_masses(),
            inertia=lambda: view.get_inertias(),
            center_of_mass=lambda: view.get_coms(),
            friction=lambda: view._physics_view.get_material_properties(),
            contact_offsets=lambda: view._physics_view.get_contact_offsets(),
            rest_offsets=lambda: view._physics_view.get_rest_offsets(),
            velocity=lambda: view.get_velocities(),
        )
    if kind == "articulation":
        view = obj._articulation_view
        read(
            info,
            joints=lambda: view.dof_names,
            bodies=lambda: view.body_names,
            joint_positions=lambda: view.get_joint_positions(),
            joint_velocities=lambda: view.get_joint_velocities(),
            joint_limits=lambda: view.get_dof_limits(),
            joint_gains=lambda: view.get_gains(),
            joint_friction=lambda: view.get_friction_coefficients(),
            joint_armature=lambda: view.get_armatures(),
            joint_max_effort=lambda: view.get_max_efforts(),
            mass=lambda: view.get_body_masses(),
            inertia=lambda: view.get_body_inertias(),
            friction=lambda: view._physics_view.get_material_properties(),
        )
    return info


def describe_robots(env):
    result = []
    for key in {id(k): k for k in env.robot_manager.robot_key}.values():
        data, info = key.data, {}
        read(
            info,
            joints=lambda: key.joint_names,
            bodies=lambda: key.body_names,
            root_pose=lambda: data.root_link_pose_w,
            joint_positions=lambda: data.joint_pos,
            joint_velocities=lambda: data.joint_vel,
            joint_targets=lambda: data.joint_pos_target,
            joint_limits=lambda: data.joint_pos_limits,
            joint_stiffness=lambda: data.joint_stiffness,
            joint_damping=lambda: data.joint_damping,
            joint_armature=lambda: data.joint_armature,
            joint_friction=lambda: data.joint_friction_coeff,
            joint_effort_limits=lambda: data.joint_effort_limits,
            mass=lambda: key.root_physx_view.get_masses(),
            inertia=lambda: key.root_physx_view.get_inertias(),
            friction=lambda: key.root_physx_view.get_material_properties(),
            body_poses=lambda: data.body_link_pose_w,
        )
        result.append(info)
    return result


def describe_cameras(env):
    import omni.usd
    from pxr import Usd, UsdGeom

    stage, manager, result = omni.usd.get_context().get_stage(), env.camera_manager, {}
    for index, name in enumerate(manager.camera_names[0]):
        info = result.setdefault(name, {})
        read(
            info,
            intrinsics_from_config=lambda: manager.get_camera_intrinsics(index, 0),
            extrinsics=lambda: manager.get_camera_extrinsics(index, 0),
        )
        try:
            xform = manager.cameras_xform[0][index]
            root = stage.GetPrimAtPath(getattr(xform, "prim_path", None) or xform.prim_paths[0])
            for prim in Usd.PrimRange(root):
                if prim.IsA(UsdGeom.Camera):
                    lens = info.setdefault("lens", {}).setdefault(str(prim.GetPath()), {})
                    for attribute in prim.GetAttributes():
                        text = attribute.GetName()
                        if any(w in text.lower() for w in ("focal", "aperture", "clipping", "fstop", "projection")):
                            lens[text] = plain(attribute.Get())
        except Exception as error:
            info.setdefault("unreadable", {})["lens"] = str(error)[:200]
    return result


def engine_settings():
    """What the physics engine is told besides the scene: every attribute of the physics scene, of the robots' bodies,
    shapes and joints, and the settings under /physics. Read by hand, ``compare.py`` leaves it out."""
    import carb.settings
    import omni.usd
    from pxr import Usd

    stage, found = omni.usd.get_context().get_stage(), {}
    for prim in Usd.PrimRange(stage.GetPseudoRoot(), Usd.TraverseInstanceProxies()):
        path = str(prim.GetPath())
        robot = any(word in path.lower() for word in ("robot", "arm", "arx")) and any(
            schema.startswith(("Physics", "Physx", "Newton", "Omni")) for schema in prim.GetAppliedSchemas()
        )
        if prim.GetTypeName() == "PhysicsScene" or robot:
            found[path] = {a.GetName(): plain(a.Get()) for a in prim.GetAttributes() if "hysics" in a.GetName()}
            found[path] |= {a.GetName(): plain(a.Get()) for a in prim.GetAttributes() if "hysx" in a.GetName()}
    settings = carb.settings.get_settings()
    return {"prims": found, "settings": {key: plain(settings.get(key)) for key in ("/physics", "/persistent/physics")}}


def layout_of(value):
    """Keys, shapes and dtypes of an observation, without its content."""
    if isinstance(value, dict):
        return {str(k): layout_of(v) for k, v in value.items()}
    if isinstance(value, np.ndarray):
        return f"array{value.shape} {value.dtype}"
    if isinstance(value, list | tuple):
        return f"{type(value).__name__}[{len(value)}] of {type(value[0]).__name__ if len(value) else 'nothing'}"
    return type(value).__name__


def capture(env, record):
    from PIL import Image

    folder = OUT / f"{record['index']}_layout{record['layout']}"
    folder.mkdir(parents=True, exist_ok=True)
    arrays, state = {}, dict(record)
    env.obs_manager.render_for_capture()
    observation = env.obs_manager.get_obs(env_idx_list=[0])[0]
    state["observation"] = layout_of(observation)
    state["robot_state"] = plain(observation["state"])
    state["instruction"] = observation["instruction"]
    for camera, data in observation["vision"].items() if args.cameras else ():
        Image.fromarray(np.ascontiguousarray(data["color"])).save(folder / f"{camera}.png")
    state["objects"] = {name: describe_object(kind, name, obj, arrays) for kind, name, obj in scene_objects(env)}
    state["robots"] = describe_robots(env)
    state["cameras"] = describe_cameras(env)
    read(state, engine=engine_settings)
    physics = env.sim.sim.get_physics_context()
    read(state, gravity=physics.get_gravity, solver=physics.get_solver_type, physics_dt=physics.get_physics_dt)
    if record["stable"] and not args.replay:
        # The verdict and score of a robot that has not moved yet.
        try:
            env.run_reward()
            if hasattr(env, "get_score"):
                env.get_score()
            env.reward_manager.step(env_idx_list=[0])
            state["idle_reward"] = plain(env.reward_manager.get_reward(final_check=True, env_idx_list=[0]))
            state["idle_score"] = plain(env.reward_manager.get_score(reward_lst=[0.0]))
        except Exception as error:
            state["idle_reward_error"] = f"{type(error).__name__}: {error}"[:300]
    np.savez_compressed(folder / "arrays.npz", **arrays)
    (folder / "state.json").write_text(json.dumps(state))
    print(f"[parity] captured reset {record['index']} layout {record['layout']}", flush=True)


def create_eval_env(config, app, resume_state=None):
    env = make_env(config, app, resume_state=resume_state)
    env.seed_manager.seed_list = list(LAYOUTS)
    env.seed_manager.ed_idx = len(LAYOUTS)
    env.persist_resume_manifest = lambda *a, **k: ""
    records, original_reset = [], env.reset
    apply_saved_poses = env.scene_manager.apply_saved_poses

    def place(*a, **k):
        lifted = [obj for kind, _, obj in scene_objects(env) if kind == "rigid"] if args.nudge else []
        saved = [obj.default_pos for obj in lifted]
        for obj in lifted:
            obj.default_pos = np.array([float(v) for v in obj.default_pos]) + (0.0, 0.0, args.nudge)
        apply_saved_poses(*a, **k)
        for obj, position in zip(lifted, saved):
            obj.default_pos = position
        records[-1]["placed"] = poses(env)

    def reset(seed=None, options=None):
        begin = time.time()
        records.append({"index": len(records), "layout": int(seed[0]), "stable": True})
        try:
            original_reset(seed=seed, options=options)
        except client.UnStableError:
            records[-1]["stable"] = False
            capture(env, records[-1])
            env.fail_nums += 1
            raise
        finally:
            records[-1]["reset_seconds"] = round(time.time() - begin, 1)

    def run_eval():
        capture(env, records[-1])
        if args.replay:
            sys.path.append(HERE)
            from replay import Replay

            env.run_reward()
            if hasattr(env, "get_score"):
                env.get_score()
            env._stream_vision = lambda *a, **k: None
            folder = OUT / f"{records[-1]['index']}_layout{records[-1]['layout']}"
            plan = Path(args.replay) / f"layout{records[-1]['layout']}.json"
            Replay(env, scene_objects(env), folder, plan, bounds).run()
        env.fail_nums += 1

    def failed(error, env_idxs=None):
        records[-1]["error"] = f"{type(error).__name__}: {error}"[:500]
        env.fail_nums += 1

    env.scene_manager.apply_saved_poses = place
    env.reset, env.run_eval, env.record_batch_failure = reset, run_eval, failed
    client.parity_records = records
    return env


def stop(env, message):
    raise SystemExit(f"[parity] fatal simulator error: {message}")


make_env, client.create_eval_env = client.create_eval_env, create_eval_env
client._restart_or_exit = client._exit_for_shell_restart = stop
app = client.simulation_app


def finish():
    summary = [{k: v for k, v in r.items() if k != "placed"} for r in getattr(client, "parity_records", [])]
    (OUT / "done.json").write_text(json.dumps({"resets": summary, "seconds": round(time.time() - STARTED, 1)}))
    print("[parity] done", flush=True)


# main() ends by closing Kit, which may end the process, so the summary is written just before that.
close_app = app.close
app.close = lambda *a, **k: (finish(), close_app(*a, **k))
try:
    client.main()
except BaseException:
    traceback.print_exc()
    sys.stdout.flush()
    os._exit(1)
