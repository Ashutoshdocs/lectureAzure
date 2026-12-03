#!/usr/bin/env bash
# Test the batch job on your own machine before going to Azure.
#   ./scripts/run-local.sh          -> uses Docker if available, otherwise plain Python
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$ROOT/local-output"

if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  docker build -t sales-batch-job:local "$ROOT/app"
  docker run --rm \
    -v "$ROOT/data/input:/mnt/data/input:ro" \
    -v "$ROOT/local-output:/mnt/data/output" \
    -e JOB_ID=local-test -e SIMULATED_WORK_SECONDS=1 \
    sales-batch-job:local
  echo "Container exit code: $?"
else
  JOB_ID=local-test INPUT_DIR="$ROOT/data/input" OUTPUT_DIR="$ROOT/local-output" SIMULATED_WORK_SECONDS=1 \
    python3 "$ROOT/app/batch_job.py"
  echo "Exit code: $?"
fi
echo "Results in: $ROOT/local-output/local-test/"
