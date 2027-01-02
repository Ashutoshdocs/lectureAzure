# Foundry agent + managed identity: create it, prove it, test it

This project creates a Microsoft Foundry agent and proves that it can reach another Azure resource (Key Vault) **with no key or password**, using only the Foundry project's managed identity.

## How it works

```mermaid
sequenceDiagram
    participant You
    participant Agent as Foundry agent
    participant Entra as Microsoft Entra ID
    participant KV as Key Vault
    You->>Agent: "Read the test marker"
    Agent->>Entra: Token for https://vault.azure.net, as the PROJECT identity
    Entra-->>Agent: Access token
    Agent->>KV: GET /secrets/mi-proof-canary + token
    KV->>KV: Does this identity have a role on this secret?
    KV-->>Agent: 200 + value, or 403
    Agent-->>You: Result
```

1. The Foundry **project** has a system-assigned managed identity, which is a service principal in Entra ID that Azure looks after.
2. A project **connection** with `authType: ProjectManagedIdentity` tells Foundry which service to call and which token audience to ask for. It holds no secret.
3. The agent has an **OpenAPI tool** that points to that connection.
4. Key Vault checks the identity's **role assignment** on every call.

### Use the right identity

| Identity | Used when | In this project |
|---|---|---|
| **Project** managed identity | The tool uses a connection with `ProjectManagedIdentity` | **Yes, this is the one being proved** |
| Account managed identity | The tool uses `auth.type: managed_identity`. This is legacy and not available to new subscriptions | No |
| Agent identity | MCP and A2A tools that use agent identity authentication | No |
| Your own login | You run the scripts | Only to manage resources and start the agent |

Giving the role to the account identity instead of the project identity is an easy mistake. The call then fails.

## What counts as proof

An agent replying "it worked" proves nothing, because a model can make that up. So each run writes a new random value to Key Vault, and only the role assignment changes between steps:

| # | Step | Expected | What it rules out |
|---|---|---|---|
| 1 | Call the agent with no role | Denied | The secret being open to everyone |
| 2 | Read the secret with your own login | HTTP 403 | The agent borrowing your access |
| 3 | Grant `Key Vault Secrets User` on **one secret**, then call again | Returns the random value | A made-up answer |
| 4 | Ask for a second secret that has no role | Denied | Access to the whole vault |
| 5 | Revoke the role, then call again | Denied | Access coming from anything except the role |
| 6 | Read Key Vault's audit log | Shows the project identity's object ID | Any other identity doing the read |

Step 6 is the strongest evidence, because Key Vault writes that log and the agent does not.

## Files

```text
infra/main.bicep        Foundry account, project, model, connection, Key Vault, audit logs
mi_proof.py             Creates the agent and runs the proof
tests/test_offline.py   16 tests, no Azure needed
tests/test_live.py      The full proof against real Azure
requirements.txt
```

## Before you start

- Python 3.10 or later, and the [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli)
- **Owner** on the resource group, or Contributor plus User Access Administrator. The project creates role assignments.
- Quota for the model in your region. The default is `gpt-5.4-mini`, version `2026-03-17`.

The model, Key Vault and log workspace cost a small amount while they exist. Clean up when you finish.

## 1. Install and run the offline tests

Commands are for Bash (Linux, macOS, WSL or Azure Cloud Shell).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest
```

Expected: `16 passed, 1 deselected`. The deselected test is the live one.

## 2. Deploy to Azure

```bash
az login

RG=rg-foundry-mi-proof
LOCATION=eastus2
az group create --name $RG --location $LOCATION

az deployment group create \
  --resource-group $RG \
  --name miproof \
  --template-file infra/main.bicep \
  --parameters developerPrincipalId=$(az ad signed-in-user show --query id -o tsv)

az deployment group show --resource-group $RG --name miproof \
  --query properties.outputs -o json > outputs.json
python mi_proof.py init-env outputs.json
```

To use another model, add `modelName=... modelVersion=... modelSku=...` to `--parameters`. List the choices with:

```bash
az cognitiveservices model list --location $LOCATION \
  --query "[?model.format=='OpenAI'].{name:model.name, version:model.version}" -o table
```

The deployment gives the project identity **no** access to Key Vault. That is what step 1 of the proof relies on.

## 3. Create the agent

```bash
python mi_proof.py create-agent
python mi_proof.py ask
```

`ask` should print `DENIED`, because there is no role yet.

This is the part of `mi_proof.py` that connects the agent to the managed identity:

```python
auth=OpenApiProjectConnectionAuthDetails(
    security_scheme=OpenApiProjectConnectionSecurityScheme(
        project_connection_id=cfg.connection_id   # an ID, not a secret
    )
)
```

## 4. Prove it

```bash
python mi_proof.py prove
```

Role changes and audit logs take minutes to appear, so the script checks every 30 seconds, for up to about 15 minutes per step. A successful run has this shape:

```text
[PASS] 1. No role: agent is denied
[PASS] 2. Your own login cannot read the secret either
[PASS] 3. Role granted: agent reads the value
[PASS] 4. Secret without a role stays denied
[PASS] 5. Role revoked: agent is denied again
[PASS] 6. Key Vault audit log names the project identity

PROVEN
```

The exit code is 0 only if all six steps pass. The role is removed at the end, even if the run fails.

To run the same proof as a test, for example in CI:

```bash
pytest -m live -s
```

## 5. Check it yourself in the portal

Open the Log Analytics workspace, select **Logs**, and run:

```kusto
AZKVAuditLogs
| where OperationName == "SecretGet"
| project TimeGenerated, HttpStatusCode, RequestUri, Identity, CallerIpAddress
| order by TimeGenerated desc
```

Compare the object ID in `Identity` with `PROJECT_PRINCIPAL_ID` in `.env`. They should match.

## What the offline tests cover

- The real Azure SDK sends the project connection and no credentials.
- The prompt never contains the expected value.
- The role covers one secret, and revoke deletes exactly what grant created.
- The proof **fails** when it should: open secret, broken tool, vault-wide access, a revoke that does nothing, your login having access, or the wrong identity in the log.
- A 403 from Foundry (your access) is not confused with a 403 from Key Vault (the agent's access).

They use a simulated Azure, so they check the code and the proof logic. Only `prove` or `pytest -m live` proves the managed identity in your subscription.

## Troubleshooting

| Problem | Likely cause and fix |
|---|---|
| `You cannot call Foundry` | Your Foundry User role is missing or new. Wait a few minutes and retry. |
| Step 1 says `ALLOWED` | The project identity already has access from a higher scope. Remove that role. |
| Step 1 says `INCONCLUSIVE` | The tool call failed for another reason, or the agent does not exist. Read the detail line, and run `create-agent`. |
| A 401 in the detail line | Wrong token audience. It must be `https://vault.azure.net`. |
| Step 2 fails with HTTP 200 | Your login has a Key Vault data role, often inherited. Use a login without one. |
| Step 3 stays `DENIED` | The role is still propagating, or `PROJECT_PRINCIPAL_ID` is not the project's identity. |
| Step 6 finds nothing | The first audit records can be slow in a new workspace. Run the query in section 5 later. |
| Model deployment fails | No quota, or the model is not in that region. Change `LOCATION` or the model. |

## Before using this pattern for real work

The values read here are random test markers. **Do not let an agent read real secrets**, because whatever a tool returns goes to the model and may be stored in the conversation. For real work, point the connection at a business API or data service, and grant the smallest role on the narrowest scope.

The project identity is shared: every agent in the project that can use this connection gets the same access. Use separate projects when agents need different permissions.

## Clean up

This permanently deletes everything in the resource group:

```bash
python mi_proof.py delete-agent
az group delete --name $RG
```

Key Vault and the Foundry account stay recoverable for a time after deletion. To deploy again with the same group name, purge them first with `az keyvault purge` and `az cognitiveservices account purge`.

## References

- [Connect agents to OpenAPI tools](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/openapi)
- [Agent identity concepts](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/agent-identity)
- [Foundry role-based access control](https://learn.microsoft.com/en-us/azure/foundry/concepts/rbac-foundry)
- [AZKVAuditLogs table](https://learn.microsoft.com/en-us/azure/azure-monitor/reference/tables/azkvauditlogs)
