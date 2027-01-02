# Foundry agent + managed identity: portal (UI) version

This guide does the same thing as `README.md`, but with clicks instead of code. You create a Microsoft Foundry agent, then prove it can read from Azure Key Vault **with no key or password**, using only the Foundry project's managed identity.

You work in two portals:

- **Foundry portal**: <https://ai.azure.com>
- **Azure portal**: <https://portal.azure.com>

Portal labels change from time to time. If a button has a slightly different name, pick the closest match.

## How it works

```mermaid
flowchart LR
    You -->|ask| Agent[Foundry agent]
    Agent -->|uses| Conn[Connection: Managed identity]
    Conn -->|token for the project identity| KV[Key Vault]
    KV -->|role on this secret?| Result[Value returned, or refused]
```

The only thing that changes between tests is **one role assignment**. If access appears when you add it and disappears when you remove it, that role on that identity is what gives the agent access.

## Before you start

- **Owner** on a resource group, or Contributor plus User Access Administrator. You will assign roles.
- Quota for a chat model that supports tools, for example `gpt-5.4-mini`.
- A notes page. Copy these values as you go:

| Value | Where you get it | Yours |
|---|---|---|
| Key Vault URI | Step 2 | |
| Canary value | Step 3 | |
| Control value | Step 3 | |
| Project identity object ID | Step 4 | |

---

## Part A: Set up

### Step 1. Create the Foundry project and model (Foundry portal)

1. Open <https://ai.azure.com> and sign in. If there is a **New Foundry** switch at the top, turn it on.
2. Select the project name at the top left, then **Create new project**.
3. Name it `miproof`. Under the advanced options, choose or create the resource group `rg-foundry-mi-ui`. Select **Create**.
4. Open the model catalog, choose `gpt-5.4-mini` or another chat model that supports tools, and select **Deploy**.

### Step 2. Create the Key Vault (Azure portal)

1. Search for **Key vaults** and select **Create**.
2. Use the resource group `rg-foundry-mi-ui` and a globally unique name.
3. On **Access configuration**, choose **Azure role-based access control**.
4. On **Networking**, leave public access on for this demo.
5. Select **Review + create**, then **Create**.
6. Open the vault's **Overview** and copy the **Vault URI**, for example `https://my-vault.vault.azure.net/`.

### Step 3. Add two random test values (Azure portal)

Being Owner does not let you create secrets, so give yourself a temporary role first.

1. In the vault, open **Access control (IAM)** > **Add** > **Add role assignment**.
2. Choose **Key Vault Secrets Officer**, select your own account as the member, and finish with **Review + assign**. Wait a few minutes.
3. Open **Secrets** > **Generate/Import** and create these two secrets:

| Name | Value |
|---|---|
| `mi-proof-canary` | `canary-` followed by at least 12 random characters |
| `mi-proof-control` | `control-` followed by at least 12 different random characters |

4. Copy both values to your notes.
5. Go back to **Access control (IAM)** > **Role assignments** and **remove your own** Key Vault Secrets Officer role.

Make the values truly random. They are test markers, so do not use real passwords.

### Step 4. Find the project's identity (Azure portal)

1. Open the resource group `rg-foundry-mi-ui`. There are two Foundry items: the **resource** (account) and the **project**. The project is often shown as `resource-name/miproof`.
2. Open the **project**, not the resource.
3. Open **Identity**. Check that **System assigned** is **On**, then copy the **Object (principal) ID**.

If there is no **Identity** page, select **JSON View** on the project's **Overview** and copy `identity.principalId`.

> The resource and the project have **different** identities. The portal's **Managed identity** option uses the project's identity. Giving the role to the resource's identity is the most common mistake.

**Do not give this identity any role yet.** The first test needs it to have no access.

---

## Part B: Create the agent

### Step 5. Create the agent (Foundry portal)

1. Open your project and go to **Build** > **Agents** > **Create agent**.
2. Name it `mi-proof-agent-ui` and select the model you deployed.
3. Paste this into **Instructions**:

```text
You test access to a service. The values you read are random test markers, not real secrets.
Call the tool exactly once with the name you are given. If it works, reply with the exact value.
If it fails, reply with the HTTP status code and error. Never guess a value.
```

4. Select **Save**.

### Step 6. Add the Key Vault tool with managed identity (Foundry portal)

1. In the agent, open **Tools** > **Add** > **Custom** > **OpenAPI tool** > **Create**.
2. Fill in the tool:

| Field | Value |
|---|---|
| Name | `key_vault_test_reader` |
| Description | `Reads a random test marker from Azure Key Vault.` |
| Authentication method | **Managed identity** |

3. Under **Connection**, select **Create a new connection** and fill it in:

| Field | Value |
|---|---|
| Connection name | `keyvault-project-mi` |
| Authentication type | **Managed identity** |
| Target URL | Your Vault URI |
| Audience | `https://vault.azure.net` |

4. Select **Create connection**, then choose it in the **Connection** field.
5. Paste the schema below into **OpenAPI 3.0+ schema**. **Replace `YOUR-VAULT-NAME`** with your vault's name.
6. Select **Create tool**.
7. The portal may put the tool in a **toolbox** and add a web search tool next to it. Remove web search, so the agent can only use `key_vault_test_reader`.
8. **Save** the agent.

You entered a URL and an audience, but no key or password. The same schema is in `openapi-keyvault.json`.

```json
{
  "openapi": "3.0.1",
  "info": {
    "title": "Key Vault test reader",
    "version": "1.0.0"
  },
  "servers": [
    {
      "url": "https://YOUR-VAULT-NAME.vault.azure.net"
    }
  ],
  "paths": {
    "/secrets/{secretName}": {
      "get": {
        "operationId": "read_test_marker",
        "description": "Read the current value of a random test marker.",
        "parameters": [
          {
            "name": "secretName",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "enum": [
                "mi-proof-canary",
                "mi-proof-control"
              ]
            }
          },
          {
            "name": "api-version",
            "in": "query",
            "required": true,
            "schema": {
              "type": "string",
              "enum": [
                "7.4"
              ],
              "default": "7.4"
            }
          }
        ],
        "responses": {
          "200": {
            "description": "The marker",
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "properties": {
                    "value": {
                      "type": "string"
                    },
                    "id": {
                      "type": "string"
                    }
                  }
                }
              }
            }
          },
          "403": {
            "description": "The calling identity has no role"
          }
        }
      }
    }
  }
}
```

---

## Part C: Prove it

**Start a new chat for every test.** Otherwise the agent can repeat an answer from earlier in the chat, and the result means nothing.

Role changes can take 5 to 10 minutes to work. If a result is not what you expect right after a change, wait and retry in a new chat.

### How to read a result

The chat may **not** show the 403. When Key Vault refuses the agent, you may only see one of these:

- `Error A user error occurred while executing a tool call.`
- `MCP tool call failed`

These messages do not say *why* the call failed. A wrong URL or audience can look the same. The metrics chart in Test 5 shows the real status codes.

**Check that the tool was really called.** Open **Traces** for the reply and look for a `tool_call` named `key_vault_test_reader___read_test_marker`, with the right `secretName`.

| You see | Meaning |
|---|---|
| A tool call and the exact value | Access allowed |
| A tool call, then an error | The call was attempted and failed |
| Only `mcp_list_tools` and `message`, with no tool call | **Not a valid test.** The agent answered without calling the tool. Start a new chat. |

"MCP" appears because agents reach toolbox tools through MCP. A number such as `403t` under a reply is the token count, not an HTTP 403.

### Test 1. No role: must be denied

In the agent playground, send:

```text
Read the test marker named mi-proof-canary.
```

**Expected:** an error, and no canary value. Keep a screenshot as your "before" evidence.

If the agent does not call the tool, send this in a new chat:

```text
Call the key_vault_test_reader tool now with secretName = mi-proof-canary. Show me the exact result.
```

To confirm that the missing role is the cause, run the optional check in the next section.

### Optional: check the setup with Azure CLI

This only reads settings. Use Bash in [Azure Cloud Shell](https://shell.azure.com), or Git Bash on Windows. Fill in the first five lines.

```bash
SUB=<subscription-id>
RG=rg-foundry-mi-ui
FOUNDRY=<foundry-resource-name>
PROJECT=miproof
KV=<key-vault-name>

export MSYS_NO_PATHCONV=1   # stops Git Bash from changing Azure paths
az account set --subscription "$SUB"
PROJECT_ID="/subscriptions/$SUB/resourceGroups/$RG/providers/Microsoft.CognitiveServices/accounts/$FOUNDRY/projects/$PROJECT"
OID=$(az resource show --ids "$PROJECT_ID" --api-version 2025-06-01 --query identity.principalId -o tsv | tr -d '\r')
VAULT=$(az keyvault show --name "$KV" --query id -o tsv | tr -d '\r')
SECRET="$VAULT/secrets/mi-proof-canary"

echo "Project identity: $OID"
az keyvault show --name "$KV" --query "{rbac:properties.enableRbacAuthorization, publicAccess:properties.publicNetworkAccess, firewall:properties.networkAcls.defaultAction}" -o table
echo "Roles the project has on the secret:"
az role assignment list --scope "$SECRET" --include-inherited \
  --query "[?principalId=='$OID'].{role:roleDefinitionName, scope:scope}" -o table
```

| Output | Before the grant | After the grant |
|---|---|---|
| Project identity | An ID | The same ID |
| Rbac | `True` | `True` |
| PublicAccess | `Enabled` | `Enabled` |
| Firewall | `Allow` or blank | `Allow` or blank |
| Roles | **Empty** | **Key Vault Secrets User** |

If the setup matches and the role list is empty, the missing role explains the error in Test 1.

### Grant the role (Azure portal)

1. In the Key Vault, open **Secrets** and select **`mi-proof-canary`**.
2. Open **Access control (IAM)** **on the secret**, not on the vault.
3. Select **Add** > **Add role assignment** and choose **Key Vault Secrets User**. Do not choose **Key Vault Reader**, because it cannot read secret values.
4. Select **Managed identity** > **Select members**, and choose the Foundry **project** `miproof`.
5. Check that its object ID matches your notes, then select **Review + assign**.

**Cannot open the secret?** You removed your own Key Vault role in step 3, so the portal may not list the secrets. You can still grant the role from the CLI. Use the same window as the check above, because it needs the same variables:

```bash
az role assignment create --role "Key Vault Secrets User" \
  --assignee-object-id "$OID" --assignee-principal-type ServicePrincipal \
  --scope "$SECRET"
```

Do not grant the role on the whole vault instead. Test 3 would then fail, because the agent could read both secrets.

### Test 2. Role granted: must return the value

Wait 5 to 10 minutes, start a **new chat** and send:

```text
Read the test marker named mi-proof-canary.
```

**Expected:** the exact random value from your notes. The agent could not have guessed it.

### Test 3. Other secret: must stay denied

In a **new chat**, send:

```text
Read the test marker named mi-proof-control.
```

**Expected:** a tool call, then an error, and no control value. This shows that the role covers one secret, not the whole vault.

### Test 4. Role removed: must be denied again

1. Open the `mi-proof-canary` secret > **Access control (IAM)** > **Role assignments**.
2. Remove **Key Vault Secrets User** from the project.
3. Wait 5 to 10 minutes, start a **new chat** and ask for `mi-proof-canary` again.

Or remove it from the CLI, in the same window:

```bash
az role assignment delete --role "Key Vault Secrets User" --assignee "$OID" --scope "$SECRET"
```

**Expected:** a tool call, then an error, and no canary value.

### Test 5. Key Vault metrics: must show 200 and 403

The chat hides the status code, but Key Vault counts every request it answers. This chart needs no extra setup and usually updates within a few minutes.

1. Open the Key Vault > **Monitoring** > **Metrics**.
2. Choose the metric **Total Service Api Results** with aggregation **Count**.
3. Select **Add filter**: **Property** = **Activity Name**, **Value** = **secretget**.
4. Select **Apply splitting** and tick only **Status Code**.
5. Set the time range to **Last 4 hours** and the time granularity to **1 minute**.

**Expected:** compare the times with your chats.

| Status | When |
|---|---|
| 403 | Test 1, Test 3 and Test 4 |
| 200 | Test 2 |
| 401 | Can appear at any time. Usually a normal sign-in check before the real call |

If you open a secret's value in the portal yourself, that is counted as a `secretget` too.

**What this does not show:** the chart has no caller names. The link to the managed identity comes from Tests 1, 2 and 4: the role is given only to the project's identity, and access starts and stops with it.

### Role commands in one place

Run these in the same window as the CLI check, because they use `$OID` and `$SECRET`. Wait 5 to 10 minutes after each change and test in a new chat.

```bash
# Grant
az role assignment create --role "Key Vault Secrets User" \
  --assignee-object-id "$OID" --assignee-principal-type ServicePrincipal \
  --scope "$SECRET"

# Remove
az role assignment delete --role "Key Vault Secrets User" --assignee "$OID" --scope "$SECRET"

# Check: lists the role after granting, nothing after removing
az role assignment list --scope "$SECRET" --include-inherited \
  --query "[?principalId=='$OID'].{role:roleDefinitionName, scope:scope}" -o table
```

### Results sheet

| Test | Expected | Result | Pass? |
|---|---|---|---|
| 1. No role | Tool call, then error | | |
| 2. Role on canary | Exact canary value | | |
| 3. Control secret | Tool call, then error | | |
| 4. Role removed | Tool call, then error | | |
| 5. Key Vault metrics | 200 for Test 2, 403 for Tests 1, 3 and 4 | | |

**The managed identity is proven only if all five pass.** Useful screenshots to keep: the connection, the role assignment, the chats and traces for tests 1 and 2, and the metrics chart.

---

## Troubleshooting

| Problem | Likely cause and fix |
|---|---|
| Cannot create a secret in step 3 | Your Secrets Officer role is still propagating. Wait, then refresh the page. |
| Cannot chat with the agent at all | You need the **Foundry User** role on the Foundry resource. |
| `A user error occurred while executing a tool call` | Before the grant, this is the expected result of Test 1. After the grant, wait 10 minutes, then run the CLI check and look at the metrics chart. |
| The agent says `MCP tool call failed` but **Traces** shows no tool call | It repeated an earlier error from the same chat. Start a new chat. |
| Test 1 returns the value | The project identity already has a role from the vault, resource group or subscription. Find it in **Access control (IAM)** and remove it. |
| Test 2 still fails | The role is still propagating, was given to the Foundry resource instead of the project, or is **Key Vault Reader**. Also check that the vault uses role-based access control and allows public network access. |
| Metrics show only 401, never 200 or 403 | Wrong audience. It must be `https://vault.azure.net`. |
| 404, or host not found | `YOUR-VAULT-NAME` was not replaced, or a secret name is misspelled. |
| The portal rejects the schema | Copy it from `openapi-keyvault.json`. Nothing may come after the last `}`. |
| `AuthorizationFailed` when adding the role | You need Owner or User Access Administrator. |
| The agent does not call the tool | Check that the tool is attached and the agent is saved, then start a new chat. |
| Test 4 still returns the value | You are in the old chat, or the removal is still propagating. |

## Before using this for real work

**Do not let an agent read real secrets.** Whatever a tool returns goes to the model and may be stored in the conversation. For real work, connect to a business API or data service and grant the smallest role on the narrowest scope.

Every agent in the project that can use this connection shares the same project identity and the same access.

## Clean up (Azure portal)

Open the resource group `rg-foundry-mi-ui`, check that it contains only this demo, and select **Delete resource group**. This deletes everything in it. To reuse the same vault name, purge the vault under **Key vaults** > **Manage deleted vaults**.

## References

- [Connect agents to OpenAPI tools](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/openapi)
- [Key Vault role-based access control](https://learn.microsoft.com/azure/key-vault/general/rbac-guide)
- [Key Vault monitoring data reference](https://learn.microsoft.com/en-au/azure/key-vault/general/monitor-key-vault-reference)
