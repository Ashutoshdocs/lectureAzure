#!/usr/bin/env bash
set -euo pipefail

LOCATION="${LOCATION:-centralindia}"
RG="${RG:-rg-aci-practicals}"
ACR="${ACR:-}"
JOB="${JOB:-aci-csv-processing-job}"
STORAGE="${STORAGE:-acicsv$RANDOM$(date +%s | tail -c 5)}"
BLOB_CONTAINER="${BLOB_CONTAINER:-processed-results}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

if [[ -z "$ACR" ]]; then
  echo "Set ACR to the registry created by Practical 1:"
  echo "  export ACR=<your-acr-name>"
  exit 1
fi

az group show -n "$RG" >/dev/null
az acr show -n "$ACR" -g "$RG" >/dev/null

echo "Creating Storage Account: $STORAGE"
az storage account create \
  --name "$STORAGE" \
  --resource-group "$RG" \
  --location "$LOCATION" \
  --sku Standard_LRS \
  --kind StorageV2 \
  --allow-blob-public-access false \
  -o table

STORAGE_URL="https://${STORAGE}.blob.core.windows.net"

echo "Creating private Blob container..."
STORAGE_KEY="$(az storage account keys list -g "$RG" -n "$STORAGE" --query '[0].value' -o tsv)"
az storage container create \
  --name "$BLOB_CONTAINER" \
  --account-name "$STORAGE" \
  --account-key "$STORAGE_KEY" \
  --public-access off \
  -o table

echo "Building CSV processor image..."
az acr build -r "$ACR" -t employee-csv-processor:v2 "$PROJECT_DIR/app"

ACR_USER="$(az acr credential show -n "$ACR" --query username -o tsv)"
ACR_PASS="$(az acr credential show -n "$ACR" --query 'passwords[0].value' -o tsv)"
LOGIN_SERVER="$(az acr show -n "$ACR" --query loginServer -o tsv)"

# Delete previous group to make this practical repeatable.
az container delete -g "$RG" -n "$JOB" --yes >/dev/null 2>&1 || true

echo "Creating ACI job with a system-assigned managed identity..."
az container create \
  --resource-group "$RG" \
  --name "$JOB" \
  --image "$LOGIN_SERVER/employee-csv-processor:v2" \
  --registry-login-server "$LOGIN_SERVER" \
  --registry-username "$ACR_USER" \
  --registry-password "$ACR_PASS" \
  --os-type Linux \
  --cpu 1 \
  --memory 1.5 \
  --restart-policy Never \
  --assign-identity \
  --environment-variables \
      INPUT_CSV=/app/employees.csv \
      OUTPUT_DIR=/output \
      STORAGE_ACCOUNT_URL="$STORAGE_URL" \
      BLOB_CONTAINER="$BLOB_CONTAINER" \
      BLOB_NAME=employee_salary_analysis.csv \
  --location "$LOCATION" \
  -o table

PRINCIPAL_ID="$(az container show -g "$RG" -n "$JOB" --query identity.principalId -o tsv)"
STORAGE_ID="$(az storage account show -g "$RG" -n "$STORAGE" --query id -o tsv)"

echo "Granting Storage Blob Data Contributor to ACI managed identity..."
az role assignment create \
  --assignee-object-id "$PRINCIPAL_ID" \
  --assignee-principal-type ServicePrincipal \
  --role "Storage Blob Data Contributor" \
  --scope "$STORAGE_ID" \
  -o none

echo "Restarting job after role assignment so it can upload with its identity..."
az container restart -g "$RG" -n "$JOB"

echo
echo "Resources:"
echo "  Resource group: $RG"
echo "  ACR: $ACR"
echo "  Storage account: $STORAGE"
echo "  Blob container: $BLOB_CONTAINER"
echo "  ACI job: $JOB"
echo
echo "Check status:"
echo "  az container show -g $RG -n $JOB --query instanceView.state -o tsv"
echo "Read logs:"
echo "  az container logs -g $RG -n $JOB"
echo "Verify blob:"
echo "  az storage blob list --account-name $STORAGE --container-name $BLOB_CONTAINER --auth-mode login -o table"
