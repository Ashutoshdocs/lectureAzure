#!/usr/bin/env bash
# Creates: Resource Group, Azure Container Registry, Storage Account + File Share
set -euo pipefail
source "$(dirname "$0")/.env.generated"

echo ">> Registering the ACI resource provider (one-time per subscription)"
az provider register --namespace Microsoft.ContainerInstance --wait

echo ">> Creating resource group $RG"
az group create --name "$RG" --location "$LOCATION" -o table

echo ">> Creating Azure Container Registry $ACR_NAME"
az acr create --resource-group "$RG" --name "$ACR_NAME" --sku Basic --admin-enabled true -o table

echo ">> Creating storage account $STORAGE_ACCOUNT"
az storage account create --resource-group "$RG" --name "$STORAGE_ACCOUNT" \
  --location "$LOCATION" --sku Standard_LRS --kind StorageV2 -o table

STORAGE_KEY=$(az storage account keys list -g "$RG" -n "$STORAGE_ACCOUNT" --query "[0].value" -o tsv)

echo ">> Creating file share $SHARE_NAME with input/ and output/ folders"
az storage share create --name "$SHARE_NAME" --account-name "$STORAGE_ACCOUNT" --account-key "$STORAGE_KEY" --quota 5
az storage directory create --share-name "$SHARE_NAME" --name input  --account-name "$STORAGE_ACCOUNT" --account-key "$STORAGE_KEY"
az storage directory create --share-name "$SHARE_NAME" --name output --account-name "$STORAGE_ACCOUNT" --account-key "$STORAGE_KEY"

echo "Infrastructure ready."
