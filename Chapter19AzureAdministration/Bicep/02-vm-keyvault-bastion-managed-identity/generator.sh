#!/usr/bin/env bash
set -euo pipefail

# This practical requires an existing Key Vault configured to use Azure RBAC.
# The operator running this script needs permission to set secrets and create
# role assignments at the Key Vault scope (or an administrator must run that step).

read -r -p "Lab resource group (VM/network/Bastion): " LAB_RG
read -r -p "Existing Key Vault name: " VAULT_NAME
read -r -p "Key Vault resource group: " VAULT_RG
read -r -p "Secret name [bicep-vm-admin-password]: " SECRET_NAME
SECRET_NAME="${SECRET_NAME:-bicep-vm-admin-password}"
DEFAULT_USER="vmadmin$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')"
read -r -p "VM administrator username [$DEFAULT_USER]: " ADMIN_USER
ADMIN_USER="${ADMIN_USER:-$DEFAULT_USER}"

LOCATION="centralus"
VM_NAME="vm-bicep-kv-bastion"
PARAM_FILE="$(mktemp)"
chmod 600 "$PARAM_FILE"

cleanup() {
  unset VM_PASSWORD
  rm -f "$PARAM_FILE"
}
trap cleanup EXIT

az account show >/dev/null
az group show --name "$LAB_RG" >/dev/null
az keyvault show --name "$VAULT_NAME" --resource-group "$VAULT_RG" >/dev/null

# Generate a strong password locally. It is stored in the existing vault and
# passed to Bicep only through a protected temporary parameter file.
VM_PASSWORD="$(openssl rand -base64 36 | tr -d '\n' | tr '/+' 'XY' | cut -c1-28)Aa1!"

echo "Saving the VM administrator password in the existing Key Vault..."
az keyvault secret set \
  --vault-name "$VAULT_NAME" \
  --name "$SECRET_NAME" \
  --value "$VM_PASSWORD" \
  --output none

python3 - "$PARAM_FILE" "$ADMIN_USER" "$VM_PASSWORD" <<'PY'
import json, sys
path, username, password = sys.argv[1:]
data = {
    "$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentParameters.json#",
    "contentVersion": "1.0.0.0",
    "parameters": {
        "adminUsername": {"value": username},
        "adminPassword": {"value": password}
    }
}
with open(path, "w", encoding="utf-8") as f:
    json.dump(data, f)
PY

echo "Validating deployment..."
az deployment group validate \
  --resource-group "$LAB_RG" \
  --template-file main.bicep \
  --parameters @"$PARAM_FILE"

echo "Deploying private VM, managed identity, network and Bastion in Central US..."
az deployment group create \
  --name "deploy-vm-keyvault-bastion" \
  --resource-group "$LAB_RG" \
  --template-file main.bicep \
  --parameters @"$PARAM_FILE" \
  --output none

# The system-assigned identity is created with the VM. Only now does its
# principal ID exist, so grant it Key Vault Secrets User after deployment.
echo "Reading the VM system-assigned identity..."
PRINCIPAL_ID=""
for attempt in {1..12}; do
  PRINCIPAL_ID="$(az vm show \
    --resource-group "$LAB_RG" \
    --name "$VM_NAME" \
    --query identity.principalId \
    --output tsv 2>/dev/null || true)"
  if [[ -n "$PRINCIPAL_ID" && "$PRINCIPAL_ID" != "None" ]]; then
    break
  fi
  echo "Identity is not available yet (attempt $attempt/12); waiting 10 seconds..."
  sleep 10
done

if [[ -z "$PRINCIPAL_ID" || "$PRINCIPAL_ID" == "None" ]]; then
  echo "ERROR: Could not retrieve the VM managed identity principal ID." >&2
  echo "The VM may be deployed. Assign Key Vault Secrets User manually after checking the VM identity." >&2
  exit 1
fi

VAULT_ID="$(az keyvault show \
  --name "$VAULT_NAME" \
  --resource-group "$VAULT_RG" \
  --query id \
  --output tsv)"

echo "Checking whether the VM identity already has Key Vault Secrets User..."
EXISTING_ASSIGNMENT_COUNT="$(az role assignment list \
  --assignee-object-id "$PRINCIPAL_ID" \
  --scope "$VAULT_ID" \
  --query "[?roleDefinitionName=='Key Vault Secrets User'] | length(@)" \
  --output tsv)"

ROLE_ASSIGNED=false
if [[ "$EXISTING_ASSIGNMENT_COUNT" -gt 0 ]]; then
  echo "The required role assignment already exists; skipping creation."
  ROLE_ASSIGNED=true
else
  echo "Granting Key Vault Secrets User to the VM managed identity..."
  for attempt in {1..6}; do
    if az role assignment create \
        --assignee-object-id "$PRINCIPAL_ID" \
        --assignee-principal-type ServicePrincipal \
        --role "Key Vault Secrets User" \
        --scope "$VAULT_ID" \
        --output none; then
      ROLE_ASSIGNED=true
      break
    fi
    echo "Role assignment attempt $attempt/6 did not complete; retrying in 10 seconds..."
    sleep 10
  done
fi

if [[ "$ROLE_ASSIGNED" != true ]]; then
  echo "ERROR: VM deployed, but role assignment failed." >&2
  echo "Run the manual role assignment command in README.md using principal ID: $PRINCIPAL_ID" >&2
  exit 1
fi

echo
echo "Deployment and role assignment completed."
echo "VM: $VM_NAME"
echo "VM admin username: $ADMIN_USER"
echo "Existing Key Vault: $VAULT_NAME"
echo "Secret name: $SECRET_NAME"
echo "VM managed identity principal ID: $PRINCIPAL_ID"
echo "The password was not printed. Retrieve it from Key Vault only when needed."
echo "Allow a few minutes for Azure RBAC propagation before testing secret access from the VM."
