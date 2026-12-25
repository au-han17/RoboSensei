#!/bin/bash
# Does Isaac Sim 5.1 render in NVIDIA's container on this machine? Usage: test.sh [folder for the log and the picture]
# Running it accepts NVIDIA's licence for Isaac Sim. Do not start it while another simulator runs.
image=nvcr.io/nvidia/isaac-sim:5.1.0
here=$(cd "$(dirname "$0")" && pwd)
out=$(realpath -m "${1:-rollouts/docker51}")
mkdir -p "$out" && chmod 777 "$out"
docker run --rm --gpus all --entrypoint nvidia-smi $image --query-gpu=name,driver_version --format=csv
timeout 900 docker run --rm --gpus all --network host -e ACCEPT_EULA=Y -e OMNI_KIT_ACCEPT_EULA=YES \
    -v "$here/render.py:/render.py:ro" -v "$out:/out" --entrypoint /isaac-sim/python.sh $image /render.py \
    >"$out/log.txt" 2>&1
echo "exit $?"
grep -E "MARK|Fatal|Segmentation|Driver Version|librtx" "$out/log.txt" | head -20
if [ -f "$out/render.png" ]; then echo "rendered $out/render.png"; else echo "no picture"; fi
