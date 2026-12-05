#!/usr/bin/env bash
set -euo pipefail

: "${RG:?Set RG first}"
: "${LOCATION:=centralindia}"
: "${KV_NAME:?Set KV_NAME first}"
ADMIN_OBJECT_ID="${ADMIN_OBJECT_ID:-$(az ad signed-in-user show --query id -o tsv)}"

az keyvault create \
  --name "$KV_NAME" \
  --resource-group "$RG" \
  --location "$LOCATION" \
  --sku premium \
  --enable-rbac-authorization true \
  --output table

KV_ID="$(az keyvault show --name "$KV_NAME" --resource-group "$RG" --query id -o tsv)"

az role assignment create \
  --assignee-object-id "$ADMIN_OBJECT_ID" \
  --assignee-principal-type User \
  --role "Key Vault Crypto Officer" \
  --scope "$KV_ID" \
  --output none

echo "Wait a few minutes for RBAC propagation, then create both keys."

az keyvault key create \
  --vault-name "$KV_NAME" \
  --name demo-software-rsa \
  --kty RSA \
  --size 2048 \
  --ops encrypt decrypt \
  --output table

az keyvault key create \
  --vault-name "$KV_NAME" \
  --name demo-hsm-rsa \
  --kty RSA-HSM \
  --size 2048 \
  --ops encrypt decrypt \
  --output table

echo "Key Vault keys created."
