# RoboDojo with Isaac Sim 6.1

This branch adapts [RoboDojo PR #74 by SSS-Sunshine](https://github.com/RoboDojo-Benchmark/RoboDojo/pull/74)
at revision `538f838` to the newer task, contact-monitor and reward code. It keeps the
Isaac Lab 2.3.2 interface. The parent repository pins the submodule revisions.
The installer builds a patched copy of Isaac Lab in `$CONDA_PREFIX/opt/isaaclab61`.
The original submodule and any other checkout remain unchanged.

## Run one episode

Use the 6.1 worktree and its dedicated environment. On first use, review the
[NVIDIA Omniverse license](https://docs.omniverse.nvidia.com/platform/latest/common/NVIDIA_Omniverse_License_Agreement.html).
If you accept it, set `OMNI_KIT_ACCEPT_EULA=YES` for the launch.

```bash
conda activate dojo6
OMNI_KIT_ACCEPT_EULA=YES bash contrib/isaacsim61/run.sh --tasks align_blocks --gpu 0 --seed 0 --strict-layout
```

The default demo sends zero joint commands. A passing run verifies simulation,
observations, recording and reward evaluation. The demo does not try to solve the task.
Check `.cache/validation61/summary.json` for the result path, step count and camera
metadata. Videos live beside the corresponding `_result.json` in `eval_result/`.
The validator checks head, left wrist and right wrist RGB along with finite robot states.

## Install in a fresh checkout

Linux x86-64 requires a working NVIDIA Vulkan driver, FFmpeg and ffprobe on PATH,
and the usual RoboDojo simulation assets. This branch uses the installer below.
The top-level installer targets the original Isaac Sim 5.1 environment.

```bash
conda create -n dojo6 python=3.12 pip -y
conda activate dojo6
bash contrib/isaacsim61/install.sh
ln -s /data/Assets/Robodojo Assets  # only if Assets is absent
```

Reuse existing robot YAML files when the paths resolve. For a fresh asset set,
`python utils/update_embodiment_config_path.py` generates them in the assets
directory. This also affects any other checkout sharing those files.

## Additional validation options

```bash
# All 54 tasks on four rendering GPUs:
bash contrib/isaacsim61/run.sh --tasks all --gpus 0,1,2,3

# Run two consecutive episodes of the same task:
bash contrib/isaacsim61/run.sh --tasks fold_clothes --episodes 2 --gpu 0
```

GPU indices are physical indices used by `CUDA_VISIBLE_DEVICES`; each simulator
uses local CUDA device 0. The default demo policy is single-environment. A batch-capable test fixture
with `eval_batch: true` was used for the two-environment check.
Each GPU runs a separate process with a private loopback policy port.
`--seed` selects the layout set and `--output` selects the report directory.
`--resume` skips tasks already listed in the summary. Expected unstable
layouts follow upstream retry behavior; `--strict-layout` instead fails on the
first rejected layout. Unhandled runtime exceptions always fail validation.

Headless launch clears inherited X11/Wayland/Qt variables to avoid the desktop
`GLXBadFBConfig` failure. It still renders RTX cameras. A desktop editor is a
separate graphical launch. The validator checks new result files and complete
recordings because Kit can return shell exit code 0 after a Python exception.

## Compatibility changes

- Switch off `/physics/updateToUsd` in `RenderSync`. With PhysX writing poses to
  the stage every picture after the first one showed the start of the episode,
  which a policy with zero actions cannot reveal. Check it with
  `contrib/isaacsim61/parity/moving_picture.py`.
- Update Kit experiences and legacy core/camera extensions; select GPUs with
  `active_cuda_gpus` instead of the removed `active_gpu` setting.
- Update physics tensor imports and PhysX entry points, and retain the NVIDIA
  Apache-2.0 MDL material helper.
- Align local framework dependency metadata with the 6.1 engine. Unused Pink,
  DAQP, and dex-retargeting integrations remain an optional extra.
- Omit removed fluid drag/lift keywords only when unset/zero; reject unsupported
  nonzero values explicitly.
- Normalize nested rigid-body authoring for assets represented by one wrapper
  body, preserving child collision geometry. Use combined velocity resets on the
  GPU tensor pipeline.
- Adapt garment initialization, reset, native solver queries, and live skin
  vertex reads through Fabric. Reward landmark vertex indices are preserved.
- Add opt-in numerical audits and immediate error handling for validation.

Garment tasks currently require **one environment per process** because topology
reload rebinds the global physics stage. Multiple garment environments are
explicitly rejected to prevent an asynchronous reset from disturbing another
episode. Independent processes can run garment tasks in parallel across GPUs.

### Garment physics

Isaac Sim 6.1 removes the previous particle-cloth model. This recipe uses NVIDIA's
native **surface-deformable** workflow with automatic simulation-mesh cooking and
skinning onto the original rendering mesh. Solver nodes are queried through an
explicit stage-bound CUDA tensor view. The source mesh vertex order used by the
reward landmarks is retained; the simulation mesh is generated separately.
Live Fabric vertices are copied through Warp for GPU storage, or through owned
CPU values, before calculating rewards. See NVIDIA's [Fabric/USDRT documentation](https://docs.omniverse.nvidia.com/kit/docs/usdrt.scenegraph/latest/usd_fabric_usdrt.html).

The replacement physics model is **not numerically equivalent** to the previous
particle cloth. Explicit defaults are thickness 0.001 m, stretch stiffness 1000,
shear stiffness 100, bend stiffness 0.001, density 500 kg/m3, friction 0.5,
and damping 0.05. Asset `physics.surface_deformable61` may override these defaults.
They define this alternative environment and must be disclosed when reporting
results. An episode completing does not establish cloth manipulation quality.

## Scope

This configuration uses the RoboDojo Isaac Lab 2.3.2 fork with 6.1 compatibility patches.
No deterministic replay, physics/score equivalence with Isaac Sim 5.1, trained
policy quality, real-robot deployment, or official leaderboard approval is claimed.
Official score submissions still require the maintainers' evaluation process.
Deprecated-API and some asset/material warnings remain.
