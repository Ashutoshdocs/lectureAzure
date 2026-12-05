#!/usr/bin/env bash
set -euo pipefail

: "${RG:?Set RG first}"
: "${HSM_NAME:?Set HSM_NAME first}"

echo "WARNING: deleting the resource group does not necessarily stop Managed HSM billing."
echo "A soft-deleted Managed HSM can continue to be billed until it is purged."
read -r -p "Type DELETE-AND-PURGE to continue: " CONFIRM
[[ "$CONFIRM" == "DELETE-AND-PURGE" ]] || { echo "Cancelled."; exit 1; }

az group delete --name "$RG" --yes --no-wait

echo "Resource group deletion requested."
echo "After deletion completes, attempt to purge the soft-deleted HSM:"
echo "  az keyvault purge --hsm-name \"$HSM_NAME\""
echo "If purge protection is enabled, immediate purge may be blocked until retention expires."
echo "Verify the HSM is fully purged and check Cost Management."
