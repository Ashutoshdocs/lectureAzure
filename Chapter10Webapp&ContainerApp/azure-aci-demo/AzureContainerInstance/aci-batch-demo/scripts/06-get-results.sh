#!/usr/bin/env bash
# Downloads the job's output from the Azure File Share. The output outlives the container.
set -euo pipefail
source "$(dirname "$0")/.env.generated"
DEST="$(dirname "$0")/../results/$JOB_ID"
mkdir -p "$DEST"

STORAGE_KEY=$(az storage account keys list -g "$RG" -n "$STORAGE_ACCOUNT" --query "[0].value" -o tsv)

echo ">> Output folders in the share (one per job run):"
az storage file list --share-name "$SHARE_NAME" --path output \
  --account-name "$STORAGE_ACCOUNT" --account-key "$STORAGE_KEY" -o table

echo ">> Downloading output/$JOB_ID -> $DEST"
az storage file download-batch --source "$SHARE_NAME" --pattern "output/$JOB_ID/*" \
  --destination "$DEST" --account-name "$STORAGE_ACCOUNT" --account-key "$STORAGE_KEY"

echo ">> summary.json:"
cat "$DEST/output/$JOB_ID/summary.json"
