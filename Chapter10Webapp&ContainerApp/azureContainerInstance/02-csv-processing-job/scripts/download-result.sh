#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -f "$SCRIPT_DIR/lab.env" ]]; then
  # shellcheck disable=SC1091
  source "$SCRIPT_DIR/lab.env"
fi

BLOB_NAME="${1:-}"
LOCAL_FILE="${2:-$(basename "$BLOB_NAME")}"
if [[ -z "$BLOB_NAME" ]]; then
  echo "Usage: $0 <output-blob-name> [local-file]"
  exit 1
fi
: "${STORAGE:?Run deploy-infrastructure.sh first}"
: "${OUTPUT_CONTAINER:=processed}"

az storage blob download \
  --account-name "$STORAGE" \
  --container-name "$OUTPUT_CONTAINER" \
  --name "$BLOB_NAME" \
  --file "$LOCAL_FILE" \
  --auth-mode login \
  --overwrite true \
  -o table
echo "Downloaded to $LOCAL_FILE"
