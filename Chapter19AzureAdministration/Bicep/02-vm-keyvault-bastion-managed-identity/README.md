# Practical 2 – Existing Key Vault, VM managed identity, RBAC and Azure Bastion

## Objective

Deploy a private Ubuntu VM and Azure Bastion while using an **already existing Key Vault**. The workflow is:

1. Generate a random VM administrator password.
2. Save that password in the existing Key Vault.
3. Deploy the VM with a system-assigned managed identity enabled.
4. After the VM exists, retrieve its managed identity principal ID.
5. Assign **Key Vault Secrets User** to that identity at the Key Vault scope.
6. Connect to the VM through Bastion and use its managed identity to read the secret.

**The Bicep template does not create a Key Vault.** It creates the VM identity. The Bash script grants the identity permission only after deployment, because the system-assigned identity's principal ID does not exist before the VM is created.

## Architecture

```text
Operator workstation
   |
   | generator.sh: save VM password to existing Key Vault
   | deploy main.bicep
   v
Azure resource group
   |-- VNet and subnets
   |-- NSG and NIC
   |-- Ubuntu VM (no public IP; system-assigned identity)
   |-- Azure Bastion and public IP
   |
   | generator.sh reads VM principal ID after deployment
   v
Existing Key Vault
   |-- VM administrator password secret
   |-- Key Vault Secrets User role assigned to VM identity
   ^
   |
Private Ubuntu VM -- az login --identity --> read secret
```

## Files

- `main.bicep` – creates the VNet, NSG, NIC, private Ubuntu VM with system-assigned identity, and Bastion.
- `cloud-init.yaml` – installs Azure CLI in the VM.
- `generator.sh` – generates the password, writes it to the existing vault, deploys the Bicep template, then grants the VM identity secret-read permission.

Keep all three files in the same directory because Bicep loads `cloud-init.yaml` relative to `main.bicep`.

## Prerequisites

- Azure CLI and Bicep installed on the operator workstation.
- Bash, Python 3 and OpenSSL available.
- An existing lab resource group for the VM, VNet and Bastion.
- An existing Key Vault.
- The Key Vault must use the **Azure RBAC permission model** for the role assignment in this practical.
- The operator must have permission to set a secret in the vault (for example, **Key Vault Secrets Officer**) and permission to create role assignments at the vault scope (for example, **Role Based Access Control Administrator** or **Owner**).
- The operator must have permission to deploy the network, VM and Bastion resources in the lab resource group.

> If the vault uses the legacy access-policy permission model, the `Key Vault Secrets User` Azure RBAC assignment will not grant access. Use the equivalent secret `get` access policy instead, or change the vault to Azure RBAC according to your organization's policy.

## 1. Run the deployment script

```bash
chmod +x generator.sh
./generator.sh
```

Enter:
- Lab resource group name.
- Existing Key Vault name.
- Resource group containing the Key Vault.
- Secret name, or press Enter to use `bicep-vm-admin-password`.
- VM administrator username, or press Enter to use a generated username.

The script then:
- Generates a random password locally.
- Stores the password in the existing Key Vault.
- Passes the password to Bicep through a temporary parameter file with restrictive permissions.
- Deploys the VM, its system-assigned identity, VNet, NSG, NIC and Bastion.
- Reads the VM identity principal ID after deployment.
- Assigns **Key Vault Secrets User** to that principal at the existing vault scope.

The password is never printed. The temporary parameter file is removed when the script exits.

## 2. Understand the post-deployment role assignment

The VM identity is declared in `main.bicep`:

```bicep
identity: {
  type: 'SystemAssigned'
}
```

After the VM has been deployed, the script obtains the principal ID:

```bash
PRINCIPAL_ID=$(az vm show \
  --resource-group "<LAB_RESOURCE_GROUP>" \
  --name "vm-bicep-kv-bastion" \
  --query identity.principalId \
  --output tsv)
```

It then assigns the read-only secret role on the existing Key Vault:

```bash
VAULT_ID=$(az keyvault show \
  --resource-group "<VAULT_RESOURCE_GROUP>" \
  --name "<KEY_VAULT_NAME>" \
  --query id \
  --output tsv)

az role assignment create \
  --assignee-object-id "$PRINCIPAL_ID" \
  --assignee-principal-type ServicePrincipal \
  --role "Key Vault Secrets User" \
  --scope "$VAULT_ID"
```

This is the key sequence for the lesson: **create VM identity first, then grant that identity permission**. The script performs these steps automatically.

## 3. Connect to the VM using Bastion

In Azure Portal:

1. Open `vm-bicep-kv-bastion`.
2. Select **Connect → Bastion**.
3. Use the VM administrator username printed by the script.
4. Retrieve the administrator password from the existing Key Vault secret.
5. Connect.

The VM has no public IP. Bastion is the entry point for the administrative session.

To retrieve the password when needed:

```bash
az keyvault secret show \
  --vault-name "<KEY_VAULT_NAME>" \
  --name "<SECRET_NAME>" \
  --query value \
  --output tsv
```

Do not paste the password into shared terminals, recordings or lecture slides.

## 4. Read the secret from inside the VM using managed identity

Allow a few minutes for Azure RBAC role-assignment propagation. Connect through Bastion, then run inside the Ubuntu VM:

```bash
az login --identity
```

Read the secret:

```bash
az keyvault secret show \
  --vault-name "<KEY_VAULT_NAME>" \
  --name "<SECRET_NAME>" \
  --query value \
  --output tsv
```

This command uses the VM's system-assigned managed identity. No client secret, service-principal password or interactive user login is required.

If the command returns `Forbidden`, check:
- The role assignment exists at the correct Key Vault scope.
- The role is `Key Vault Secrets User`.
- The Key Vault uses Azure RBAC rather than legacy access policies.
- Role-assignment propagation has completed.
- Key Vault firewall/network rules allow the VM to reach the vault endpoint.

## 5. Verify deployment and role assignment

From the operator workstation:

```bash
az vm show \
  --resource-group "<LAB_RESOURCE_GROUP>" \
  --name "vm-bicep-kv-bastion" \
  --query "{identity:identity,publicIP:publicIps,privateIP:privateIps}" \
  --output json
```

Get the principal ID:

```bash
PRINCIPAL_ID=$(az vm show \
  -g "<LAB_RESOURCE_GROUP>" \
  -n "vm-bicep-kv-bastion" \
  --query identity.principalId \
  -o tsv)
```

Check role assignments for that identity:

```bash
VAULT_ID=$(az keyvault show \
  -g "<VAULT_RESOURCE_GROUP>" \
  -n "<KEY_VAULT_NAME>" \
  --query id -o tsv)

az role assignment list \
  --assignee "$PRINCIPAL_ID" \
  --scope "$VAULT_ID" \
  --query "[].{role:roleDefinitionName,scope:scope,principalId:principalId}" \
  --output table
```

Check Bastion:

```bash
az network bastion show \
  --resource-group "<LAB_RESOURCE_GROUP>" \
  --name "bastion-bicep-lab" \
  --query "{name:name,state:provisioningState,sku:sku.name}" \
  --output json
```

## Security notes

- The Key Vault is pre-existing and is not deleted by this practical.
- The VM receives only secret-read permission through **Key Vault Secrets User**. It does not receive permission to create, update or delete secrets.
- The operator needs separate permission to write the initial password secret and create the role assignment.
- Password-based SSH is enabled for this teaching lab so the VM can be accessed with the generated username/password through Bastion. For production, prefer SSH keys or Microsoft Entra SSH login and disable password authentication.
- Bastion and its public IP incur charges while provisioned. Review pricing and remove lab resources when finished.

## Cleanup

Delete only the dedicated lab resource group. Do **not** delete the existing Key Vault:

```bash
az group delete --name "<LAB_RESOURCE_GROUP>" --yes --no-wait
```

The role assignment is scoped to the existing Key Vault, so deleting the lab resource group does not remove that assignment. If you want to clean it up too, remove the role assignment for the VM principal before deleting the VM or record the principal ID first.
