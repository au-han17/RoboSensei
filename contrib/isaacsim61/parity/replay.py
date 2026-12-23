"""Feed one joint command sequence to both simulators and record every step.

The sequence is planned once, by executing it on one version, and stored; every other run repeats the
stored commands. It goes through ``take_action`` like a policy's output, so interpolation, control and
reward run as in an evaluation. Three parts, in this order:

* ``demo``: hold still while the support arm plays its recorded trajectory (tasks that have one);
* ``free``: both arms and grippers move above the table, touching nothing;
* ``left`` and ``right``: that arm picks the nearest reachable object from above, lifts and releases it.

The picks are not attempts at the task. They create the same contacts in both versions.
"""

import json
import math
from pathlib import Path

import numpy as np
import transforms3d as t3d

MAX_JOINT_STEP = 0.06  # rad per action at 25 actions per second
FREE_STEPS = 30
FREE_SWING = np.array([0.4, 0.5, 0.5, 0.3, 0.3, 0.6])
FINGERTIP = 0.1576  # from the commanded link to the ends of the fingers, along its x axis
HOVER, LIFT, RELEASE = 0.12, 0.12, 0.04
SIDES = ("left", "right")


def to_array(value):
    if hasattr(value, "detach"):
        value = value.detach().cpu().numpy()
    elif hasattr(value, "numpy") and not isinstance(value, np.ndarray):
        value = value.numpy()
    return np.asarray(value, dtype=float)


class Replay:
    def __init__(self, env, objects, folder, plan_file, bounds):
        self.env, self.folder, self.plan_file, self.bounds = env, Path(folder), Path(plan_file), bounds
        self.movable = [(k, n, o) for k, n, o in objects if k in ("rigid", "articulation")]
        self.robots = {
            robot.arm_name.split("_")[0]: robot for robot in env.robot_manager.robot_list if robot.type == "target"
        }
        self.keys = list({id(k): k for k in env.robot_manager.robot_key}.values())
        self.actions, self.parts, self.rows, self.notes = [], [], [], []
        self.command = {side: self.measured(side) for side in SIDES}
        self.grip = dict.fromkeys(SIDES, 1.0)

    def measured(self, side):
        return to_array(self.env.robot_manager.get_joint(self.robots[side], env_idx_list=[0])[0])

    # Commands -------------------------------------------------------------------------------------

    @property
    def over(self):
        return bool(self.env.end_flag[0]) or self.env.take_action_cnt[0] >= self.env.step_lim

    def send(self, part):
        if self.over:
            return
        action = {}
        for side in SIDES:
            action[f"{side}_arm_joint_state"] = [float(x) for x in self.command[side]]
            action[f"{side}_ee_joint_state"] = [float(self.grip[side])]
        self.play(action, part)

    def play(self, action, part):
        self.env.take_action(action)
        self.actions.append(action)
        self.parts.append(part)
        self.rows.append(self.measure())

    def move(self, side, target, part, grip=None):
        start, begin = self.command[side].copy(), self.grip[side]
        count = max(4, math.ceil(np.abs(target - start).max() / MAX_JOINT_STEP))
        for i in range(1, count + 1):
            self.command[side] = start + (target - start) * i / count
            if grip is not None:
                self.grip[side] = begin + (grip - begin) * i / count
            self.send(part)

    # Planning -------------------------------------------------------------------------------------

    def solve(self, side, tip, pitch, across):
        """Joints that put the fingertips at ``tip``, pitched down, opening along x or y."""
        forward = np.array([0.0, math.cos(pitch), -math.sin(pitch)])
        if across == "x":
            opening = np.array([-1.0, 0.0, 0.0])
        else:
            if pitch < math.radians(89):
                return None
            opening = np.array([0.0, 1.0, 0.0])
        rotation = np.column_stack([forward, opening, np.cross(forward, opening)])
        pose = [*(np.asarray(tip) - FINGERTIP * forward), *t3d.quaternions.mat2quat(rotation)]
        result = self.env.robot_manager.solve_ik(target_pose=pose, env_idx=0, robot=self.robots[side])
        if result["status"] != "Success":
            return None
        joints = to_array(result["joint_value"])
        # The shortest way round: these joints may exceed one turn.
        return self.command[side] + (joints - self.command[side] + math.pi) % (2 * math.pi) - math.pi

    def candidates(self, side):
        found = []
        for kind, name, obj in self.movable:
            path = getattr(obj, "usd_prim_path", None) or getattr(obj, "prim_path", None)
            box = self.bounds(path)
            if box is None:
                continue
            low, high = np.array(box)
            position, orientation = (to_array(v).reshape(-1) for v in obj.get_world_pose())
            scale = to_array(obj.get_world_scale()).reshape(-1)
            rotation = t3d.quaternions.quat2mat(orientation)
            corners = np.array(
                [[x, y, z] for x in (low[0], high[0]) for y in (low[1], high[1]) for z in (low[2], high[2])]
            )
            corners = corners * scale @ rotation.T + position
            low, high = corners.min(axis=0), corners.max(axis=0)
            centre, size = (low + high) / 2, high - low
            reach = float(np.linalg.norm(centre[:2] - np.array([-0.3 if side == "left" else 0.3, -0.45])))
            if reach > 0.6 or high[2] < 0.7:
                continue
            # A wide object is taken at its nearer rim, which also makes contact.
            across = "x" if size[0] <= size[1] else "y"
            axis = 0 if across == "x" else 1
            if size[axis] > 0.08:
                centre[axis] = low[axis] if side == "left" or axis == 1 else high[axis]
            depth = max(low[2] + 0.012, high[2] - 0.035)
            found.append((reach, name, np.array([centre[0], centre[1], depth]), across))
        return sorted(found, key=lambda item: item[0])

    def pick(self, side):
        for _, name, point, across in self.candidates(side):
            for pitch, opening in ((90, across), (90, "y" if across == "x" else "x"), (65, "x"), (45, "x")):
                angle = math.radians(pitch)
                up = np.array([0.0, 0.0, 1.0])
                above = self.solve(side, point + HOVER * up, angle, opening)
                grasp = self.solve(side, point, angle, opening) if above is not None else None
                lifted = self.solve(side, point + LIFT * up, angle, opening) if grasp is not None else None
                lowered = self.solve(side, point + RELEASE * up, angle, opening) if lifted is not None else None
                if lowered is None:
                    continue
                before = {n: to_array(o.get_world_pose()[0]).reshape(-1) for _, n, o in self.movable}
                home = self.command[side].copy()
                self.move(side, above, side)
                self.move(side, grasp, side)
                self.move(side, self.command[side], side, grip=0.0)
                self.move(side, self.command[side], side)
                self.move(side, lifted, side)
                now = dict((n, to_array(o.get_world_pose()[0]).reshape(-1)) for _, n, o in self.movable)[name]
                self.notes.append(
                    {
                        "arm": side,
                        "object": name,
                        "pitch": pitch,
                        "raised_mm": round(1000 * float((now - before[name])[2]), 1),
                    }
                )
                self.move(side, lowered, side)
                self.move(side, self.command[side], side, grip=1.0)
                self.move(side, home, side)
                return
        self.notes.append({"arm": side, "object": None, "reason": "no reachable object"})

    def plan(self):
        support = getattr(self.env, "support_arm_action", None)
        if support is not None:
            self.send("demo")
            while len(support[0]) and not self.over:
                self.send("demo")
            for _ in range(5):
                self.send("demo")
        home = {side: self.command[side].copy() for side in SIDES}
        for i in range(1, FREE_STEPS + 1):
            swing = (1 - math.cos(2 * math.pi * i / FREE_STEPS)) / 2
            for side in SIDES:
                self.command[side] = home[side] + swing * FREE_SWING
                self.grip[side] = 1 - swing
            self.send("free")
        for side in SIDES:
            self.pick(side)

    # Recording ------------------------------------------------------------------------------------

    def measure(self):
        env = self.env
        row = {
            "joints": np.concatenate([to_array(k.data.joint_pos)[0] for k in self.keys]),
            "links": np.concatenate([to_array(k.data.body_link_pose_w)[0] for k in self.keys]),
            "grippers": np.concatenate(
                [
                    to_array(env.robot_manager.get_end_effector_real_val(self.robots[s], env_idx_list=[0])[0])
                    for s in SIDES
                ]
            ),
            "objects": np.zeros((len(self.movable), 7)),
        }
        moving = []
        for index, (kind, _, obj) in enumerate(self.movable):
            position, orientation = obj.get_world_pose()
            row["objects"][index] = np.concatenate([to_array(position).reshape(-1), to_array(orientation).reshape(-1)])
            if kind == "articulation":
                moving.append(to_array(obj._articulation_view.get_joint_positions()).reshape(-1))
        row["object_joints"] = np.concatenate(moving) if moving else np.zeros(0)
        reward = env.reward_manager.get_reward(final_check=False, env_idx_list=[0])[0]
        score = env.reward_manager.get_score(reward_lst=[float(reward)])[0]
        row["reward"] = np.array([float(reward), float(score), float(env.success[0]), float(env.end_flag[0])])
        row["contacts"] = self.contacts()
        return row

    def contact_names(self):
        names = []
        if self.env.contact_monitor is not None:
            names += [f"contacted {a} / {b}" for a, b in self.env.contact_monitor.contact_pairs]
            names += [f"largest force {a} / {b}" for a, b in self.env.contact_monitor.contact_pairs]
        if self.env.placement_monitor is not None:
            for item, support in self.env.placement_monitor.item_supports.items():
                names += [f"held {item}", f"support points {item} / {support}"]
        return names

    def contacts(self):
        values, monitor = [], self.env.contact_monitor
        if monitor is not None:
            values += [float(monitor.has_contacted(0, a, b)) for a, b in monitor.contact_pairs]
            for a, b in monitor.contact_pairs:
                samples = monitor.get_contact_samples(0, a, b, after_step=monitor.current_step - 10)
                values.append(max([float(np.abs(s["forces"]).max()) for s in samples if len(s["forces"])], default=0.0))
        monitor = self.env.placement_monitor
        if monitor is not None:
            for item, support in monitor.item_supports.items():
                values += [float(monitor.is_held(0, item)), float(len(monitor.get_support_points(0, item, support)))]
        return np.array(values)

    def run(self):
        stored = self.plan_file.exists()
        self.rows.append(self.measure())
        self.parts.append("start")
        if stored:
            plan = json.loads(self.plan_file.read_text())
            self.notes = plan["notes"]
            for action, part in zip(plan["actions"], plan["parts"][1:]):
                if self.over:
                    break
                self.play(action, part)
        else:
            self.plan()
            self.plan_file.parent.mkdir(parents=True, exist_ok=True)
            self.plan_file.write_text(json.dumps({"actions": self.actions, "parts": self.parts, "notes": self.notes}))
        final = self.env.reward_manager.get_reward(final_check=True, env_idx_list=[0])[0]
        arrays = {key: np.stack([row[key] for row in self.rows]) for key in self.rows[0]}
        self.folder.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(self.folder / "replay.npz", **arrays)
        summary = {
            "planned_here": not stored,
            "parts": self.parts,
            "notes": self.notes,
            "objects": [name for _, name, _ in self.movable],
            "contacts": self.contact_names(),
            "final_reward": float(final),
            "final_score": float(self.env.reward_manager.get_score(reward_lst=[float(final)])[0]),
            "ended_early": bool(self.env.end_flag[0]),
        }
        (self.folder / "replay.json").write_text(json.dumps(summary))
        print(f"[parity] replayed {len(self.actions)} actions, {self.notes}", flush=True)
