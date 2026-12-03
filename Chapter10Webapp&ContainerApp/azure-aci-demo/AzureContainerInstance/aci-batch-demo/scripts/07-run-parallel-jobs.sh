#!/usr/bin/env bash
# BONUS: fan-out pattern. Launch one container group per input file, all in parallel.
# Each one processes a single month and exits. This is how ACI scales batch work horizontally.
set -euo pipefail
source "$(dirname "$0")/.env.generated"

ACR_SERVER=$(az acr show -n "$ACR_NAME" --query loginServer -o tsv)
ACR_USER=$(az acr credential show -n "$ACR_NAME" --query username -o tsv)
ACR_PASS=$(az acr credential show -n "$ACR_NAME" --query "passwords[0].value" -o tsv)
STORAGE_KEY=$(az storage account keys list -g "$RG" -n "$STORAGE_ACCOUNT" --query "[0].value" -o tsv)

for MONTH in 2026-09 2026-10 2026-11; do
  NAME="aci-month-${MONTH}"
  # Put one month's file in its own folder so each container sees only its slice
  az storage directory create --share-name "$SHARE_NAME" --name "parallel-in" --account-name "$STORAGE_ACCOUNT" --account-key "$STORAGE_KEY" >/dev/null
  az storage directory create --share-name "$SHARE_NAME" --name "parallel-in/$MONTH" --account-name "$STORAGE_ACCOUNT" --account-key "$STORAGE_KEY" >/dev/null
  az storage file upload --share-name "$SHARE_NAME" --source "$(dirname "$0")/../data/input/sales_${MONTH}.csv" \
     --path "parallel-in/$MONTH/sales_${MONTH}.csv" --account-name "$STORAGE_ACCOUNT" --account-key "$STORAGE_KEY" >/dev/null

  echo ">> Launching $NAME"
  az container create -g "$RG" -n "$NAME" \
    --image "$ACR_SERVER/$IMAGE_NAME:$IMAGE_TAG" --os-type Linux --cpu 1 --memory 1 \
    --restart-policy Never \
    --registry-login-server "$ACR_SERVER" --registry-username "$ACR_USER" --registry-password "$ACR_PASS" \
    --azure-file-volume-account-name "$STORAGE_ACCOUNT" --azure-file-volume-account-key "$STORAGE_KEY" \
    --azure-file-volume-share-name "$SHARE_NAME" --azure-file-volume-mount-path /mnt/data \
    --environment-variables JOB_ID="month-$MONTH" INPUT_DIR="/mnt/data/parallel-in/$MONTH" OUTPUT_DIR=/mnt/data/output SIMULATED_WORK_SECONDS=5 \
    --no-wait
done

echo ">> All launched. Check their states:"
echo "   az container list -g $RG --query \"[].{name:name, state:instanceView.state}\" -o table"
