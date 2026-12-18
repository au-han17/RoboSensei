#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
export ROBODOJO61_ENV="${ROBODOJO61_ENV:-${CONDA_PREFIX:-$ROOT/.venv-isaac61}}"
if [[ ! -f "$ROBODOJO61_ENV/opt/isaaclab61/apps/isaaclab.python.headless.rendering.kit" ]]; then
  echo "Activate dojo6 or set ROBODOJO61_ENV to your prepared 6.1 environment." >&2
  exit 1
fi
export PATH="$ROBODOJO61_ENV/bin:$PATH"
for name in ffmpeg ffprobe; do
  command -v "$name" >/dev/null || { echo "Missing $name on PATH" >&2; exit 1; }
done
# On Ubuntu 22.04 Kit may load the system C++ runtime before Conda's libraries.
if [[ -f "$ROBODOJO61_ENV/lib/libstdc++.so.6" ]]; then
  export LD_PRELOAD="$ROBODOJO61_ENV/lib/libstdc++.so.6${LD_PRELOAD:+:$LD_PRELOAD}"
fi
export PYTHONNOUSERSITE=1
ulimit -c 0
exec "$ROBODOJO61_ENV/bin/python" "$HERE/validate.py" "$@"
