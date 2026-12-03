#!/usr/bin/env bash
# THE KEY STEP: launch the batch job as an ACI container group.
#   --restart-policy Never  -> run once; when the process exits, the container stops for good
#   (OnFailure would retry only on non-zero exit; Always is for long-running services, NOT batch)
set -euo pipefail
source "$(dirname "$0")/.env.generated"

ACR_SERVER=$(az acr show -n "$ACR_NAME" --query loginServer -o tsv)
ACR_USER=$(az acr credential show -n "$ACR_NAME" --query username -o tsv)
ACR_PASS=$(az acr credential show -n "$ACR_NAME" --query "passwords[0].value" -o tsv)
STORAGE_KEY=$(az storage account keys list -g "$RG" -n "$STORAGE_ACCOUNT" --query "[0].value" -o tsv)
RESTART_POLICY="${RESTART_POLICY:-Never}"

echo ">> Creating container group $CONTAINER_NAME (restart policy: $RESTART_POLICY)"
az container create \
  --resource-group "$RG" \
  --name "$CONTAINER_NAME" \
  --image "$ACR_SERVER/$IMAGE_NAME:$IMAGE_TAG" \
  --os-type Linux \
  --cpu 1 --memory 1.5 \
  --restart-policy "$RESTART_POLICY" \
  --registry-login-server "$ACR_SERVER" \
  --registry-username "$ACR_USER" \
  --registry-password "$ACR_PASS" \
  --azure-file-volume-account-name "$STORAGE_ACCOUNT" \
  --azure-file-volume-account-key "$STORAGE_KEY" \
  --azure-file-volume-share-name "$SHARE_NAME" \
  --azure-file-volume-mount-path /mnt/data \
  --environment-variables \
      JOB_ID="$JOB_ID" \
      INPUT_DIR=/mnt/data/input \
      OUTPUT_DIR=/mnt/data/output \
      SIMULATED_WORK_SECONDS=5 \
      FORCE_FAIL="${FORCE_FAIL:-false}" \
  --no-wait

echo "Job submitted. Watch it with: ./scripts/05-monitor-job.sh"
