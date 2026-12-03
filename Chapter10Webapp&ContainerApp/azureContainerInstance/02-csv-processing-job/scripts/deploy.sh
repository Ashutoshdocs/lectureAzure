#!/usr/bin/env bash
set -euo pipefail

LOCATION="${LOCATION:-centralindia}"
RG="${RG:-rg-aci-practicals}"
ACR="${ACR:-}"
JOB="${JOB:-aci-csv-processing-job}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

if [[ -z "$ACR" ]]; then
  echo "Set ACR to the registry created by Practical 1:"
  echo "  export ACR=<your-acr-name>"
  exit 1
fi

az acr show -n "$ACR" -g "$RG" >/dev/null
az acr build -r "$ACR" -t employee-csv-processor:v1 "$PROJECT_DIR/app"

ACR_USER="$(az acr credential show -n "$ACR" --query username -o tsv)"
ACR_PASS="$(az acr credential show -n "$ACR" --query 'passwords[0].value' -o tsv)"
LOGIN_SERVER="$(az acr show -n "$ACR" --query loginServer -o tsv)"

# Remove a previous run with the same name so the lab can be repeated.
az container delete -g "$RG" -n "$JOB" --yes >/dev/null 2>&1 || true

echo "Starting one-off CSV processing container..."
az container create \
  --resource-group "$RG" \
  --name "$JOB" \
  --image "$LOGIN_SERVER/employee-csv-processor:v1" \
  --registry-login-server "$LOGIN_SERVER" \
  --registry-username "$ACR_USER" \
  --registry-password "$ACR_PASS" \
  --os-type Linux \
  --cpu 1 \
  --memory 1.5 \
  --restart-policy Never \
  --environment-variables INPUT_CSV=/app/employees.csv OUTPUT_DIR=/output \
  --location "$LOCATION" \
  -o table

echo
echo "Container created. Wait for it to finish, then inspect its state and logs:"
echo "  az container show -g $RG -n $JOB --query instanceView.state -o tsv"
echo "  az container logs -g $RG -n $JOB"
