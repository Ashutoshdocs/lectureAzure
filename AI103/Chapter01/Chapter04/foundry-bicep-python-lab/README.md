# Foundry Bicep + Python Client-Side Orchestration Lab

This starter project demonstrates deploying a Microsoft Foundry account, project, and model deployment with Bicep, then calling the deployment from a local Python chat program.

## Project layout

```text
foundry-bicep-python-lab/
|
+-- infra/
|   +-- main.bicep
|   +-- parameters/
|       +-- dev.bicepparam
|
+-- app/
|   +-- main.py
|   +-- config.yaml
|
+-- requirements.txt
+-- .gitignore
+-- README.md
```

## Important before deployment

The model name, model version, deployment SKU, capacity, API version, and regional availability can change. The sample values are placeholders/examples, not a guarantee that the model configuration is available to your subscription. Verify them in the Microsoft Foundry model catalog and current Azure documentation. The Bicep resource API version must also be supported in your cloud.

## 1. Prerequisites

- Azure subscription and permissions to create these resources.
- Azure CLI and Bicep.
- Python 3.10+ recommended.
- A region and model supported by your subscription.

```powershell
az login
az account list --output table
az account set --subscription "<SUBSCRIPTION_ID_OR_NAME>"
az bicep install
az bicep upgrade
```

## 2. Edit parameters

Update `infra/parameters/dev.bicepparam`:
- Replace `REPLACE_WITH_UNIQUE_NAME` with a globally unique account name.
- Select a region that supports the Foundry resource and chosen model.
- Verify model name, version, deployment SKU and capacity in the model catalog.

## 3. Create Resource Group

PowerShell:

```powershell
$RG_NAME = "rg-foundry-bicep-python-dev"
$LOCATION = "eastus"
az group create --name $RG_NAME --location $LOCATION
```

Keep the `location` in the parameter file aligned with the chosen region.

## 4. Validate and deploy

Run from the project root:

```powershell
az deployment group validate `
  --resource-group $RG_NAME `
  --template-file .\infra\main.bicep `
  --parameters .\infra\parameters\dev.bicepparam
```

```powershell
az deployment group create `
  --resource-group $RG_NAME `
  --template-file .\infra\main.bicep `
  --parameters .\infra\parameters\dev.bicepparam `
  --name foundry-dev
```

The template describes a Foundry account, project, and model deployment. If validation/deployment fails, inspect the full Azure error. Common causes include unsupported API/resource properties, naming rules, model or version availability, SKU, quota, capacity, or region.

View outputs:

```powershell
az deployment group show `
  --resource-group $RG_NAME `
  --name foundry-dev `
  --query properties.outputs `
  --output json
```

## 5. Set up Python

Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install packages:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 6. Configure endpoint and deployment

Set values from the deployment outputs (or copy the endpoint and deployment name from the Foundry resource).

PowerShell example:

```powershell
$outputs = az deployment group show `
  --resource-group $RG_NAME `
  --name foundry-dev `
  --query properties.outputs `
  --output json | ConvertFrom-Json

$env:AZURE_OPENAI_ENDPOINT = $outputs.endpoint.value
$env:AZURE_OPENAI_DEPLOYMENT = $outputs.modelDeploymentName.value
$env:AZURE_OPENAI_API_VERSION = "<SUPPORTED_API_VERSION>"
```

Use the API version documented for the endpoint and SDK mode exposed by your resource. Do not add a chat-completions route to the endpoint unless the SDK documentation explicitly instructs you to.

## 7. Authentication

The sample uses `DefaultAzureCredential` and a Microsoft Entra token provider. For local development, `az login` can supply a developer credential. The signed-in identity still needs the appropriate model invocation/data-plane permission.

For an Azure-hosted app, enable a managed identity on the hosting resource and grant it the required access. A local laptop does not automatically have a managed identity.

## 8. Run the chat program

From the project root:

```powershell
python .\app\main.py
```

Try:

```text
You: How many wheels does a typical car have?
You: What was my previous question?
You: quit
```

The program appends each user message and assistant response to a Python list and sends the full list on each request. This is client-side orchestration. History exists only in memory and disappears when the process exits.

## 9. Cleanup

Confirm the Resource Group contains only resources you intend to delete:

```powershell
az group delete --name $RG_NAME --yes --no-wait
az group exists --name $RG_NAME
```

Some resource types support soft delete. Inspect current CLI help and provider documentation before purging anything; purge can be irreversible.

Remove the local environment:

```powershell
deactivate
Remove-Item -Recurse -Force .venv
```

## Troubleshooting

| Problem | Check |
|---|---|
| `az` not found | Install Azure CLI and reopen terminal. |
| Bicep unavailable | Run `az bicep install` and `az bicep upgrade`. |
| Deployment fails | Check full error, model availability, region, SKU, quota, names and API schema. |
| Python module missing | Activate `.venv`; run `python -m pip install -r requirements.txt`. |
| Credential error | Run `az login`; check tenant/subscription and identity permissions. |
| HTTP 401 | Check token acquisition, scope, endpoint and auth mode. |
| HTTP 403 | Check data-plane role and network/policy access. |
| HTTP 404 | Check endpoint and deployment name. |
| HTTP 429 | Check quota, capacity and request rate. |
| No follow-up context | Confirm the full `messages` list is sent and previous turns are appended. |

## What this lab teaches

1. Python virtual environments and dependencies.
2. Azure CLI authentication.
3. Bicep-based Infrastructure as Code.
4. Deployment outputs as application configuration.
5. Microsoft Entra authentication from Python.
6. Client-side conversation history and chat-completions requests.

This is a learning starter, not a production chatbot. It does not include persistent memory, a web API, tools/MCP, production monitoring, or comprehensive retry/error handling. The code uses the Azure OpenAI-compatible chat-completions API; confirm that your Foundry endpoint supports this API mode.
