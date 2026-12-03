#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -f "$SCRIPT_DIR/lab.env" ]]; then
  # shellcheck disable=SC1091
  source "$SCRIPT_DIR/lab.env"
fi

INPUT_BLOB="${1:-}"
OUTPUT_BLOB="${2:-}"
JOB="${3:-aci-csv-$(date +%s)}"

if [[ -z "$INPUT_BLOB" ]]; then
  echo "Usage: $0 <input-blob-name> [output-blob-name] [aci-job-name]"
  echo "Example: $0 employees.csv employees_processed.csv csv-job-001"
  exit 1
fi
: "${RG:?Run deploy-infrastructure.sh first}"
: "${ACR:?Run deploy-infrastructure.sh first}"
: "${STORAGE:?Run deploy-infrastructure.sh first}"
: "${IDENTITY:?Run deploy-infrastructure.sh first}"
: "${LOCATION:=centralindia}"
: "${INPUT_CONTAINER:=input}"
: "${OUTPUT_CONTAINER:=processed}"

OUTPUT_BLOB="${OUTPUT_BLOB:-${INPUT_BLOB%.*}_processed.csv}"

LOGIN_SERVER="$(az acr show --name "$ACR" --query loginServer -o tsv)"
ACR_USER="$(az acr credential show --name "$ACR" --query username -o tsv)"
ACR_PASS="$(az acr credential show --name "$ACR" --query 'passwords[0].value' -o tsv)"
STORAGE_URL="https://${STORAGE}.blob.core.windows.net"
IDENTITY_ID="$(az identity show -g "$RG" -n "$IDENTITY" --query id -o tsv)"
IDENTITY_CLIENT="$(az identity show -g "$RG" -n "$IDENTITY" --query clientId -o tsv)"

echo "Creating ACI job '$JOB' for input '$INPUT_BLOB'..."
az container create \
  --resource-group "$RG" \
  --name "$JOB" \
  --image "$LOGIN_SERVER/aci-csv-processor:v1" \
  --registry-login-server "$LOGIN_SERVER" \
  --registry-username "$ACR_USER" \
  --registry-password "$ACR_PASS" \
  --os-type Linux \
  --cpu 1 \
  --memory 1.5 \
  --restart-policy Never \
  --assign-identity "$IDENTITY_ID" \
  --environment-variables \
    STORAGE_ACCOUNT_URL="$STORAGE_URL" \
    AZURE_CLIENT_ID="$IDENTITY_CLIENT" \
    INPUT_CONTAINER="$INPUT_CONTAINER" \
    INPUT_BLOB="$INPUT_BLOB" \
    OUTPUT_CONTAINER="$OUTPUT_CONTAINER" \
    OUTPUT_BLOB="$OUTPUT_BLOB" \
  --location "$LOCATION" \
  -o table

echo
echo "Job created: $JOB"
echo "Check status:"
echo "  az container show -g $RG -n $JOB --query instanceView.state -o tsv"
echo "Read logs:"
echo "  az container logs -g $RG -n $JOB"
echo "Verify output:"
echo "  az storage blob list --account-name $STORAGE --container-name $OUTPUT_CONTAINER --auth-mode login -o table"
