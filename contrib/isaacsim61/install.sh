#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
cd "$ROOT"
ENV_PATH="${ROBODOJO61_ENV:-${CONDA_PREFIX:-$ROOT/.venv-isaac61}}"
if [[ -z "${ROBODOJO61_ENV:-}" && -n "${CONDA_PREFIX:-}" && "${CONDA_DEFAULT_ENV:-}" != dojo6 ]]; then
  echo "Activate dojo6 or set ROBODOJO61_ENV to a dedicated Python 3.12 environment." >&2
  exit 1
fi
if [[ ! -x "$ENV_PATH/bin/python" ]]; then
  python3.12 -m venv "$ENV_PATH"
fi
PY="$ENV_PATH/bin/python"
"$PY" -c 'import sys; assert sys.version_info[:2] == (3, 12), "Isaac Sim 6.1 needs Python 3.12"'
git submodule update --init third_party/IsaacLab third_party/curobo XPolicyLab
export PYTHONNOUSERSITE=1
"$PY" -m pip install -r "$HERE/constraints.txt" --extra-index-url https://pypi.nvidia.com
"$PY" "$HERE/prepare.py"
LAB="$ENV_PATH/opt/isaaclab61/source"
"$PY" -m pip install --no-deps --no-build-isolation \
  -e "$LAB/isaaclab" -e "$LAB/isaaclab_assets" -e "$LAB/isaaclab_tasks" \
  -e "$LAB/isaaclab_rl" -e "$LAB/isaaclab_mimic" -e third_party/curobo
"$PY" -m pip check
echo "Installed the Isaac Sim 6.1 stack in $ENV_PATH"
