#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -f "$SCRIPT_DIR/lab.env" ]]; then
  # shellcheck disable=SC1091
  source "$SCRIPT_DIR/lab.env"
fi

FILE="${1:-}"
BLOB_NAME="${2:-$(basename "$FILE")}"
if [[ -z "$FILE" || ! -f "$FILE" ]]; then
  echo "Usage: $0 <local-csv-path> [blob-name]"
  exit 1
fi
: "${STORAGE:?Set up infrastructure first using deploy-infrastructure.sh}"
: "${INPUT_CONTAINER:=input}"

echo "Uploading $FILE to $STORAGE/$INPUT_CONTAINER/$BLOB_NAME"
az storage blob upload \
  --account-name "$STORAGE" \
  --container-name "$INPUT_CONTAINER" \
  --name "$BLOB_NAME" \
  --file "$FILE" \
  --auth-mode login \
  --overwrite true \
  -o table
