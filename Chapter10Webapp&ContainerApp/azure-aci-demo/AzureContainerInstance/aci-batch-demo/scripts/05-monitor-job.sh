#!/usr/bin/env bash
# Polls the container group until the batch job finishes, then prints logs and exit code.
set -euo pipefail
source "$(dirname "$0")/.env.generated"

QUERY='{group_state:instanceView.state, provisioning:provisioningState, container_state:containers[0].instanceView.currentState.state, detail:containers[0].instanceView.currentState.detailStatus, exit_code:containers[0].instanceView.currentState.exitCode, started:containers[0].instanceView.currentState.startTime, finished:containers[0].instanceView.currentState.finishTime, restarts:containers[0].instanceView.restartCount}'

echo ">> Watching $CONTAINER_NAME (Ctrl+C to stop watching - the job keeps running)"
while true; do
  STATE=$(az container show -g "$RG" -n "$CONTAINER_NAME" --query "containers[0].instanceView.currentState.state" -o tsv 2>/dev/null || echo "Pending")
  echo "$(date +%H:%M:%S)  container state: ${STATE:-Pending}"
  if [[ "$STATE" == "Terminated" ]]; then break; fi
  sleep 10
done

echo
echo "================ JOB FINISHED - FINAL STATUS ================"
az container show -g "$RG" -n "$CONTAINER_NAME" --query "$QUERY" -o yaml

echo
echo "================ CONTAINER LOGS (stdout) ================"
az container logs -g "$RG" -n "$CONTAINER_NAME"

echo
echo "================ EVENTS (pull, start, stop) ================"
az container show -g "$RG" -n "$CONTAINER_NAME" \
  --query "containers[0].instanceView.events[].{time:lastTimestamp, event:name, message:message}" -o table

EXIT_CODE=$(az container show -g "$RG" -n "$CONTAINER_NAME" --query "containers[0].instanceView.currentState.exitCode" -o tsv)
if [[ "$EXIT_CODE" == "0" ]]; then
  echo ">> SUCCESS: exit code 0. Compute has stopped and billing for it has stopped. Fetch results with 06-get-results.sh"
else
  echo ">> FAILED: exit code $EXIT_CODE. Check the logs above."
fi
