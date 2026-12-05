#!/usr/bin/env bash
set -euo pipefail

: "${RG:?Set RG first}"
: "${LOCATION:=centralindia}"
: "${HSM_NAME:?Set HSM_NAME first}"
ADMIN_OBJECT_ID="${ADMIN_OBJECT_ID:-$(az ad signed-in-user show --query id -o tsv)}"

echo "This provisions billable, always-on Managed HSM capacity."
read -r -p "Type CREATE-HSM to continue: " CONFIRM
[[ "$CONFIRM" == "CREATE-HSM" ]] || { echo "Cancelled."; exit 1; }

az keyvault create \
  --hsm-name "$HSM_NAME" \
  --resource-group "$RG" \
  --location "$LOCATION" \
  --administrators "$ADMIN_OBJECT_ID" \
  --retention-days 7 \
  --output table

echo
echo "Provisioned. The HSM is NOT ready for keys until you complete Security Domain activation."
echo "Follow Part B in README.md. Keep the Security Domain and private guardian keys secure."
