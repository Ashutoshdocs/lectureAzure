#!/usr/bin/env bash
# Uploads the sample CSVs to the file share's input/ folder
set -euo pipefail
source "$(dirname "$0")/.env.generated"
DATA_DIR="$(cd "$(dirname "$0")/../data/input" && pwd)"

STORAGE_KEY=$(az storage account keys list -g "$RG" -n "$STORAGE_ACCOUNT" --query "[0].value" -o tsv)

echo ">> Uploading input files from $DATA_DIR"
az storage file upload-batch --destination "$SHARE_NAME/input" --source "$DATA_DIR" \
  --account-name "$STORAGE_ACCOUNT" --account-key "$STORAGE_KEY"

echo ">> Files now in $SHARE_NAME/input:"
az storage file list --share-name "$SHARE_NAME" --path input \
  --account-name "$STORAGE_ACCOUNT" --account-key "$STORAGE_KEY" -o table
