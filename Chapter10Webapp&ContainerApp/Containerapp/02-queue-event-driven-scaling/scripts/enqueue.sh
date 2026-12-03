#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"; source "$D/lab.env"
N="${1:-30}"
for i in $(seq 1 "$N"); do
  az storage message put --queue-name work-items --content "task-$i-$(date +%s)" --connection-string "$CONN" >/dev/null
done
echo "Enqueued $N messages."
