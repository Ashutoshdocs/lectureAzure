#!/usr/bin/env bash
set -euo pipefail

LOCATION="${LOCATION:-centralindia}"
RG="${RG:-rg-aci-csv-demo}"
ACR="${ACR:-}"
STORAGE="${STORAGE:-}"
IDENTITY="${IDENTITY:-id-aci-csv-job}"
INPUT_CONTAINER="${INPUT_CONTAINER:-input}"
OUTPUT_CONTAINER="${OUTPUT_CONTAINER:-processed}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

if [[ -z "$ACR" ]]; then
  echo "Set ACR to an existing globally unique Azure Container Registry name:"
  echo "  export ACR=<existing-acr-name>"
  exit 1
fi

if [[ -z "$STORAGE" ]]; then
  echo "Set STORAGE to a globally unique 3-24 character lowercase name:"
  echo "  export STORAGE=<unique-storage-name>"
  exit 1
fi

az group create --name "$RG" --location "$LOCATION" -o table
az acr show --name "$ACR" >/dev/null

echo "Creating StorageV2 account..."
az storage account create \
  --name "$STORAGE" \
  --resource-group "$RG" \
  --location "$LOCATION" \
  --sku Standard_LRS \
  --kind StorageV2 \
  --allow-blob-public-access false \
  -o table

STORAGE_ID="$(az storage account show -g "$RG" -n "$STORAGE" --query id -o tsv)"
STORAGE_URL="https://${STORAGE}.blob.core.windows.net"

echo "Creating private input and output containers..."
# Bootstrap uses the account key only for container creation.
STORAGE_KEY="$(az storage account keys list -g "$RG" -n "$STORAGE" --query '[0].value' -o tsv)"
az storage container create --name "$INPUT_CONTAINER" --account-name "$STORAGE" \
  --account-key "$STORAGE_KEY" --public-access off -o table
az storage container create --name "$OUTPUT_CONTAINER" --account-name "$STORAGE" \
  --account-key "$STORAGE_KEY" --public-access off -o table

echo "Creating user-assigned managed identity..."
az identity create -g "$RG" -n "$IDENTITY" -l "$LOCATION" -o table
IDENTITY_ID="$(az identity show -g "$RG" -n "$IDENTITY" --query id -o tsv)"
IDENTITY_PRINCIPAL="$(az identity show -g "$RG" -n "$IDENTITY" --query principalId -o tsv)"
IDENTITY_CLIENT="$(az identity show -g "$RG" -n "$IDENTITY" --query clientId -o tsv)"

echo "Granting Blob data access to the identity before any job starts..."
az role assignment create \
  --assignee-object-id "$IDENTITY_PRINCIPAL" \
  --assignee-principal-type ServicePrincipal \
  --role "Storage Blob Data Contributor" \
  --scope "$STORAGE_ID" \
  -o none

echo "Building reusable CSV processor image..."
az acr build --registry "$ACR" --image aci-csv-processor:v1 "$PROJECT_DIR/app"

cat > "$SCRIPT_DIR/lab.env" <<EOF
RG=$RG
ACR=$ACR
STORAGE=$STORAGE
IDENTITY=$IDENTITY
INPUT_CONTAINER=$INPUT_CONTAINER
OUTPUT_CONTAINER=$OUTPUT_CONTAINER
LOCATION=$LOCATION
EOF

echo
echo "Infrastructure ready."
echo "Storage account: $STORAGE"
echo "Storage URL: $STORAGE_URL"
echo "Input container: $INPUT_CONTAINER"
echo "Output container: $OUTPUT_CONTAINER"
echo "Managed identity: $IDENTITY"
echo "Reusable image: $ACR.azurecr.io/aci-csv-processor:v1"
echo
echo "Next: upload a CSV with scripts/upload-csv.sh, then run scripts/run-job.sh."
