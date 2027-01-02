# Microsoft Foundry + Azure VM AI Agent + Managed Identity + Azure Blob Storage

## Complete teaching README and hands-on lab

**Lab objective:** Run a Python AI agent application on an Azure Ubuntu
VM, use a model deployed in Microsoft Foundry for language understanding
and tool selection, and access Azure Blob Storage using the VM's
System-Assigned Managed Identity.

> **Important architecture distinction**
>
> In this lab, the **Azure VM hosts the Python agent application**.
> Microsoft Foundry hosts the model deployment. The VM's Managed
> Identity authenticates the Python Storage SDK to Azure Blob Storage.
>
> This is not the same as a Foundry-hosted Agent Service agent. If you
> create an agent in the Foundry portal, that agent runs in Foundry's
> managed service; it does not become a process running on your VM. You
> can instead expose a VM-hosted API as a tool to a Foundry-hosted
> agent. Both patterns are explained below.

------------------------------------------------------------------------

## 1. Learning objectives

By the end of this lab, students should be able to:

1.  Create a Microsoft Foundry resource and project.
2.  Select and deploy a model suitable for agent tool/function calling.
3.  Understand the difference between a model, model deployment, agent
    application, and Foundry-hosted agent.
4.  Create an Ubuntu VM and enable System-Assigned Managed Identity.
5.  Assign Azure RBAC permissions to the VM identity.
6.  Write Python code that lists and reads blobs without Storage Account
    keys.
7.  Connect an agent application to a Foundry model deployment.
8.  Register Python functions as tools and let the model choose when to
    call them.
9.  Test successful and denied Storage operations.
10. Explain why the VM identity and Foundry project/agent identity are
    different identities.

## 2. What are we building?

We will build a **Storage Assistant**. A user can ask:

-   "List all files in my container."
-   "Read demo.txt."
-   "What files are available in Blob Storage?"

The agent interprets the request using a Foundry model. When needed, it
calls Python functions running on the VM. Those functions use the VM's
Managed Identity to access Blob Storage.

### Architecture for this lab

``` text
                  User
                    |
                    v
        Python AI Agent on Azure VM
                    |
                    | Prompt / tool selection
                    v
       Microsoft Foundry Model Deployment
                    |
                    | Tool call decision
                    v
        Python Storage Tool on the VM
                    |
                    | System-Assigned Managed Identity
                    v
              Microsoft Entra ID
                    |
                    | Azure RBAC authorization
                    v
           Azure Blob Storage
```

There are **two separate authentication paths** in a production
implementation:

  -----------------------------------------------------------------------
  Connection                          Identity / authentication
  ----------------------------------- -----------------------------------
  VM-hosted Python app -\> Foundry    VM Managed Identity, if the
  model endpoint                      selected Foundry endpoint supports
                                      Entra authentication and the
                                      identity has the required Foundry
                                      inference role

  VM-hosted Python app -\> Blob       VM System-Assigned Managed Identity
  Storage                             with a Blob data role
  -----------------------------------------------------------------------

The VM's Storage role does not automatically grant permission to call
the Foundry model. Configure and test both permissions independently.

## 3. Which model should I choose?

### Recommended classroom model: GPT-4.1-mini

For this lab, start with **GPT-4.1-mini**, provided it is available for
deployment in your Foundry project and region.

Why this model?

-   It is a general-purpose chat model.
-   It supports tool/function calling in the documented model capability
    information.
-   It is a practical starting point for an agent that needs to choose
    between functions such as `list_blobs` and `read_blob`.
-   It is generally a more economical starting point than a larger
    model, although actual price depends on the deployment type, region,
    and usage.

**Alternative:** Choose GPT-4.1 if you want to compare a larger
general-purpose model. Use the model catalog and the Foundry project's
agent/model compatibility information to confirm availability and
supported tools.

Do not choose an embedding-only model such as `text-embedding-3-small`
or `text-embedding-3-large` for this conversational agent. Embedding
models create vectors; they are not the chat model that interprets user
requests and selects tools.

Do not assume every model listed in the catalog supports every Agent
Service tool. In particular, check the current tool-compatibility matrix
before choosing a reasoning or preview model.

Microsoft documentation: - [Foundry model
catalog](https://learn.microsoft.com/en-us/azure/ai-foundry/foundry-models/concepts/models) -
[Featured model capabilities, including tool
calling](https://learn.microsoft.com/en-us/azure/machine-learning/concept-models-featured) -
[Foundry Agent Service model
support](https://learn.microsoft.com/en-us/azure/ai-services/agents/concepts/model-region-support)

### Portal workflow: deploy the model first

1.  Open the Microsoft Foundry portal.
2.  Open your Foundry resource and project.
3.  Open the model catalog or Models + endpoints / Deployments
    experience (the label can vary).
4.  Search for **GPT-4.1-mini**.
5.  Open the model details.
6.  Confirm that the model is available in your subscription and
    selected region.
7.  Select the deployment option.
8.  Choose an available deployment type and configuration.
9.  Create the deployment.
10. Wait until its status is ready.
11. Record the deployment name and endpoint details.

Example deployment name:

``` text
gpt-41-mini-agent
```

The deployment name is the name you will reference from your
application. It is not necessarily identical to the model catalogue
name.

### If you specifically want to create an agent in the Foundry portal

After deploying the model:

1.  Open the Agents experience in the project.
2.  Select **New agent**.
3.  Enter `StorageAssistant`.
4.  Select the GPT-4.1-mini deployment, if offered by that agent
    experience.
5.  Add instructions.
6.  Add tools supported by that agent experience.
7.  Save and test.

If GPT-4.1-mini does not appear in the agent's model picker, do not
select an unrelated model just to proceed. Check the current
model/region/tool compatibility for the specific Agent Service
experience, project type, and deployment type. The model catalogue and
the agent model picker can have different eligibility rules.

**Important:** A Foundry portal agent is hosted by Foundry. It does not
run on the Azure VM. To keep the agent runtime on the VM, use the
VM-hosted Python agent pattern in this README and call the Foundry model
deployment from that application.

## 4. Resource plan

Use these example names; Azure names must meet naming rules and may need
to be globally unique.

  Resource              Example
  --------------------- -----------------------
  Resource group        `AIAgentStorageRG`
  Foundry resource      `FoundryStorageLab`
  Foundry project       `StorageAgentProject`
  Model                 `GPT-4.1-mini`
  Model deployment      `gpt-41-mini-agent`
  Azure VM              `AgentVM`
  VM operating system   Ubuntu 24.04 LTS
  Storage Account       `aistorage<unique>`
  Blob container        `agentfiles`
  Sample blob           `demo.txt`

Keep the Foundry model deployment and VM in supported regions. Check
model availability, quota, and endpoint compatibility before creating
resources.

## 5. Step 1 --- Create the Storage Account and container

1.  Open Azure Portal.
2.  Search for **Storage accounts** and select **Create**.
3.  Select resource group `AIAgentStorageRG`.
4.  Enter a globally unique Storage Account name.
5.  Select a supported region.
6.  Choose Standard performance and LRS redundancy for this lab.
7.  Create the Storage Account.
8.  Open **Data storage -\> Containers**.
9.  Create a private container named `agentfiles`.
10. Upload a text file named `demo.txt`.

Sample content:

``` text
Welcome to Microsoft Foundry.

This file is stored in Azure Blob Storage.
The Python AI agent will read it using the
Azure VM System-Assigned Managed Identity.
```

Keep anonymous/public container access disabled.

## 6. Step 2 --- Create the Azure Ubuntu VM

Create an Ubuntu 24.04 LTS VM in Azure Portal.

Suggested lab configuration:

-   Name: `AgentVM`
-   Image: Ubuntu Server 24.04 LTS
-   Size: a small general-purpose size suitable for Python development
-   Authentication: SSH key
-   Inbound access: SSH from your trusted public IP only
-   Public IP: optional, depending on your lab network design

Connect to the VM:

``` bash
ssh azureuser@<VM_PUBLIC_IP>
```

Do not expose the Python agent service publicly without authentication,
TLS, and network restrictions.

## 7. Step 3 --- Enable System-Assigned Managed Identity on the VM

### Portal

1.  Open Virtual Machines.
2.  Select `AgentVM`.
3.  Open **Identity**.
4.  Under **System assigned**, set Status to **On**.
5.  Select **Save**.
6.  Record the Principal ID (also called the service principal object
    ID).

### Azure CLI alternative

Run from an authenticated administrator workstation or Cloud Shell:

``` bash
az vm identity assign \
  --resource-group AIAgentStorageRG \
  --name AgentVM
```

Get the VM identity's principal ID:

``` bash
VM_PRINCIPAL_ID=$(az vm show \
  --resource-group AIAgentStorageRG \
  --name AgentVM \
  --query identity.principalId -o tsv)

echo "$VM_PRINCIPAL_ID"
```

This is the identity that the application running on this VM will use
for Azure resource access. It is not the Foundry project identity and it
is not a Foundry agent ID.

## 8. Step 4 --- Assign Storage RBAC to the VM identity

For the first exercise, assign **Storage Blob Data Reader**. It permits
reading/listing blob data at the assigned scope.

``` bash
STORAGE_ACCOUNT="yourstorageaccount"

STORAGE_SCOPE=$(az storage account show \
  --resource-group AIAgentStorageRG \
  --name "$STORAGE_ACCOUNT" \
  --query id -o tsv)

az role assignment create \
  --assignee-object-id "$VM_PRINCIPAL_ID" \
  --assignee-principal-type ServicePrincipal \
  --role "Storage Blob Data Reader" \
  --scope "$STORAGE_SCOPE"
```

For upload/update/delete exercises, change to **Storage Blob Data
Contributor** only when required. Contributor is more powerful and
includes blob data modification and deletion.

The human or automation identity creating the role assignment must
itself have permission to create role assignments at the selected scope,
such as an appropriately scoped Role Based Access Control Administrator
or User Access Administrator assignment.

Allow time for role assignment propagation.

## 9. Step 5 --- Install Python on Ubuntu

``` bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip

mkdir -p ~/foundry-storage-agent
cd ~/foundry-storage-agent

python3 -m venv .venv
source .venv/bin/activate
```

Create `requirements.txt`:

``` text
azure-identity
azure-storage-blob
openai
python-dotenv
```

Install:

``` bash
pip install -r requirements.txt
```

Pin and test package versions before using this lab in a production
environment.

## 10. Step 6 --- Test VM Managed Identity to Blob Storage first

Before involving the AI model, prove that the VM can access Storage
independently.

Create `test_storage.py`:

``` python
import os

from azure.identity import ManagedIdentityCredential
from azure.storage.blob import BlobServiceClient

storage_account = os.environ["STORAGE_ACCOUNT"]
container_name = os.getenv("CONTAINER_NAME", "agentfiles")

credential = ManagedIdentityCredential()

account_url = (
    f"https://{storage_account}.blob.core.windows.net"
)

service = BlobServiceClient(
    account_url=account_url,
    credential=credential
)

container = service.get_container_client(container_name)

print("Managed Identity authentication succeeded.")
print("Blobs in container:")

for blob in container.list_blobs():
    print("-", blob.name)
```

Set environment variables:

``` bash
export STORAGE_ACCOUNT="yourstorageaccount"
export CONTAINER_NAME="agentfiles"
```

Run:

``` bash
python test_storage.py
```

Expected result:

``` text
Managed Identity authentication succeeded.
Blobs in container:
- demo.txt
```

If this fails, troubleshoot VM identity, RBAC, container name,
DNS/network access, and Storage firewall settings before adding the
agent/model layer.

### Why use ManagedIdentityCredential here?

This code is running on a known Azure VM with a System-Assigned Managed
Identity. `ManagedIdentityCredential()` explicitly requests that
identity. It avoids accidentally succeeding with a developer's local
Azure CLI credentials.

For local development on a laptop, use `DefaultAzureCredential()` with
an appropriate developer login. Do not confuse a successful local
developer login with a successful VM Managed Identity test.

Microsoft reference: [Authenticate Azure-hosted Python apps with a
system-assigned managed
identity](https://learn.microsoft.com/en-us/azure/developer/python/sdk/authentication-azure-hosted-apps).

## 11. Step 7 --- Build the Storage functions

Create `storage_tools.py`:

``` python
import os

from azure.identity import ManagedIdentityCredential
from azure.storage.blob import BlobServiceClient

STORAGE_ACCOUNT = os.environ["STORAGE_ACCOUNT"]
CONTAINER_NAME = os.getenv("CONTAINER_NAME", "agentfiles")

credential = ManagedIdentityCredential()

service = BlobServiceClient(
    account_url=(
        f"https://{STORAGE_ACCOUNT}.blob.core.windows.net"
    ),
    credential=credential
)

container = service.get_container_client(CONTAINER_NAME)


def list_blobs():
    """Return blob names in the configured container."""
    return [blob.name for blob in container.list_blobs()]


def read_blob(blob_name: str):
    """Read a UTF-8 text blob."""
    blob = container.get_blob_client(blob_name)
    data = blob.download_blob().readall()
    return data.decode("utf-8")
```

The key lines are:

``` python
credential = ManagedIdentityCredential()
```

and:

``` python
BlobServiceClient(account_url=..., credential=credential)
```

There is no Storage Account key, connection string, client secret, or
hard-coded password.

## 12. Step 8 --- Connect the VM-hosted agent application to Foundry

The VM-hosted agent needs to call the deployed Foundry model. Configure:

-   Foundry model endpoint
-   Model deployment name (`gpt-41-mini-agent`)
-   Supported API version / SDK configuration for the endpoint
-   Authentication method
-   The VM identity's required Foundry inference permission, if using
    Entra authentication

**Do not assume the Storage role authorizes model inference.** It does
not.

For a Foundry endpoint that supports Microsoft Entra authentication, use
the endpoint-specific Microsoft documentation and grant the VM identity
the required inference role at the appropriate Foundry resource/project
scope. A common Azure OpenAI inference role is
`Cognitive Services OpenAI User`, but verify the exact role and scope
for the endpoint type you deployed.

If your project provides a current **Code / View code / Call model**
sample, use that sample as the source of truth for the endpoint, API
version, and client initialization. Foundry has multiple endpoint/API
experiences; do not mix a project endpoint with an Azure OpenAI resource
endpoint.

Set non-secret configuration as environment variables, for example:

``` bash
export FOUNDRY_MODEL_DEPLOYMENT="gpt-41-mini-agent"
export FOUNDRY_ENDPOINT="<endpoint-from-your-project-or-model-deployment>"
```

If the selected endpoint requires an API key rather than Entra
authentication, do not put the key in source code or commit it to Git.
Store it in a protected secret store. For this passwordless lab, prefer
a supported Entra-authenticated endpoint and VM identity.

## 13. Step 9 --- Agent tool-calling logic

The agent's job is to interpret the user's natural-language request and
decide whether to call a Storage function.

Register the functions `list_blobs` and `read_blob` as tools using the
tool/function-calling interface supported by the selected Foundry model
endpoint and SDK.

Conceptual tool definitions:

``` python
tools = [
    {
        "type": "function",
        "function": {
            "name": "list_blobs",
            "description": "List files in the configured Blob container.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_blob",
            "description": "Read a text file from Blob Storage.",
            "parameters": {
                "type": "object",
                "properties": {
                    "blob_name": {
                        "type": "string",
                        "description": "Name of the blob to read"
                    }
                },
                "required": ["blob_name"]
            }
        }
    }
]
```

The application must implement the tool-calling loop:

1.  Send the user's message and tool definitions to the Foundry model
    deployment.
2.  If the model returns a tool call, validate the requested function
    and arguments.
3.  Execute only an allow-listed Python function.
4.  Send the tool result back to the model.
5.  Return the final model response to the user.

**Important:** The model does not directly receive the VM's Managed
Identity token. The Python process executes the Storage function, and
the Azure Storage SDK obtains the token through the VM identity.

For a complete implementation, use the current code sample and SDK
version for your selected Foundry endpoint. SDK APIs and agent
frameworks evolve; do not mix code examples from different SDK
generations.

### Suggested system instructions

``` text
You are an Azure Storage Assistant.

You can help users inspect files in the configured
Azure Blob Storage container.

Rules:
1. Use list_blobs when the user asks to list files.
2. Use read_blob when the user asks to read a file.
3. Do not invent file names or file contents.
4. Never claim a tool operation succeeded unless
   the tool returned a successful result.
5. Never ask for or expose Storage Account keys.
6. If access is denied, explain that the application
   may not have the required Azure permissions.
7. Do not perform upload or delete operations unless
   those tools have been deliberately enabled.
```

## 14. Step 10 --- Test the agent

Try these prompts:

  Prompt                           Expected tool
  -------------------------------- --------------------------
  List all files in my container   `list_blobs`
  Read demo.txt                    `read_blob`
  What does demo.txt say?          `read_blob`
  What is the capital of France?   No Storage tool required

Expected file listing:

``` text
demo.txt
```

Expected read result:

``` text
Welcome to Microsoft Foundry.

This file is stored in Azure Blob Storage.
The Python AI agent will read it using the
Azure VM System-Assigned Managed Identity.
```

## 15. Step 11 --- Optional upload demonstration

Only add upload after the read-only exercise works.

Change the VM identity's Storage role to **Storage Blob Data
Contributor** at the intended scope.

Add this function:

``` python
def upload_blob(blob_name: str, content: str):
    blob = container.get_blob_client(blob_name)

    blob.upload_blob(
        content.encode("utf-8"),
        overwrite=True
    )

    return {
        "status": "success",
        "blob_name": blob_name
    }
```

Register it as a tool with a `blob_name` and `content` argument. Add an
explicit instruction that upload requires a clear user request.

Test:

``` text
Create report.txt with the content:
AI Agent Managed Identity Demo
```

Verify the new blob in Azure Portal:

Storage Account -\> Containers -\> agentfiles -\> report.txt

For a classroom security exercise, remove Contributor and restore
Reader. The upload should fail while read operations continue to work.

## 16. Optional architecture: Foundry portal agent + VM-hosted tool API

If the requirement is specifically to create and save an agent in the
**Foundry portal**, use this alternative:

``` text
User
 |
 v
Foundry-hosted Agent (GPT-4.1-mini deployment)
 |
 | OpenAPI / supported custom tool
 v
Secured API hosted on Azure VM
 |
 v
VM System-Assigned Managed Identity
 |
 v
Azure Blob Storage
```

In this design:

-   The agent is hosted by Foundry.
-   The VM hosts an API that performs Storage operations.
-   The API uses the VM's System-Assigned Managed Identity.
-   Assign `Storage Blob Data Reader` or Contributor to the VM identity,
    not automatically to the Foundry agent identity.
-   Secure the API with Entra authentication, TLS, network restrictions,
    and appropriate caller authorization.
-   Configure the Foundry agent's supported OpenAPI/custom tool
    connection to call the API.

This is a good architecture when students must use the Foundry portal's
agent creation, save/version, and publishing experiences while keeping
the Storage integration code on an Azure VM.

## 17. Troubleshooting

  -----------------------------------------------------------------------
  Problem                             What to check
  ----------------------------------- -----------------------------------
  Model does not appear in agent      Check model/agent compatibility,
  picker                              region, deployment type, project
                                      type, quota, and permissions

  Model deployment fails              Check quota, region availability,
                                      deployment type, and subscription
                                      access

  Model call returns 401/403          Check endpoint authentication and
                                      VM identity's Foundry inference
                                      permissions

  Storage returns 403                 Check VM principal ID, Blob data
                                      role, scope, network rules, and
                                      RBAC propagation

  Storage returns 404                 Check Storage Account, container,
                                      and blob names

  Works locally but fails on VM       Local developer credentials are not
                                      the VM identity; check VM identity
                                      and role assignment

  Agent answers without calling a     Check tool definitions,
  tool                                tool-calling support, tool-choice
                                      configuration, and instructions

  Tool call is returned but no        Check the application's tool
  Storage operation happens           dispatch loop and function
                                      allow-list

  Foundry agent cannot reach VM API   Check DNS, firewall, TLS, API
                                      authentication, network routing,
                                      and OpenAPI configuration
  -----------------------------------------------------------------------

## 18. Security best practices

-   Use System-Assigned Managed Identity for the VM when appropriate.
-   Assign the narrowest practical Storage scope.
-   Start with `Storage Blob Data Reader`.
-   Use Contributor only when write operations are required.
-   Never store Storage Account keys or connection strings in source
    code.
-   Do not expose the VM's tool API publicly without authentication and
    TLS.
-   Validate all tool arguments.
-   Allow-list tool names; never execute arbitrary model-generated code
    or shell commands.
-   Require confirmation/approval for destructive operations.
-   Do not log access tokens or secrets.
-   Monitor application and Storage activity.
-   Keep the VM patched and restrict SSH access.
-   Separate the identity used for Foundry inference from the identity
    used for Storage if the architecture requires it.

## 19. Knowledge check

1.  Is the Azure VM itself an AI model?
2.  What component runs the Python agent application?
3.  What is the purpose of the Foundry model deployment?
4.  Why is GPT-4.1-mini a suitable starting choice for this tool-calling
    lab?
5.  Why should an embedding model not be selected as the conversational
    agent model?
6.  What does the VM System-Assigned Managed Identity identify?
7.  Which identity receives Storage Blob Data Reader?
8.  Does Storage Blob Data Reader permit uploading blobs?
9.  Does the Storage RBAC role grant permission to call the Foundry
    model?
10. Does a Foundry-hosted agent run inside the VM?
11. What is the difference between the VM-hosted agent pattern and a
    Foundry-hosted agent with a VM API tool?
12. Why should the application validate tool calls?

### Suggested answers

1.  No. The VM is compute/hosting infrastructure.
2.  The Python application on the VM.
3.  It makes the selected model available for inference.
4.  It supports general chat and function/tool calling, subject to the
    current deployment and endpoint compatibility.
5.  Embedding models produce vectors rather than conversational tool
    decisions.
6.  The workload running on the VM.
7.  The VM's managed identity principal.
8.  No. Reader is read-only.
9.  No. Foundry inference permissions must be configured separately.
10. No. A Foundry-hosted agent runs in Foundry's managed service.
11. In the VM-hosted pattern, the agent runtime is on the VM. In the
    alternative, Foundry hosts the agent and calls an API on the VM.
12. To prevent unsafe or unintended operations and restrict execution to
    approved functions.

## 20. Final revision

Remember these five concepts:

1.  **Model:** Understands the user's request and selects tools.
2.  **Model deployment:** Makes the model available through an inference
    endpoint.
3.  **Agent application:** Coordinates prompts, tool calls, and
    responses.
4.  **Managed Identity:** Authenticates the VM-hosted application to
    Azure.
5.  **Azure RBAC:** Authorizes the identity to read or modify Blob data.

### Trainer's closing question

A user asks the agent to upload a file to Blob Storage. The agent
understands the request, but the upload fails.

What should you check?

Expected discussion:

-   Is the upload function registered and enabled?
-   Is the Python application running on the intended VM?
-   Is the VM's System-Assigned Managed Identity enabled?
-   Does that identity have `Storage Blob Data Contributor` at the
    correct scope?
-   Are Storage network rules allowing the VM's request?
-   Is the application handling the tool call and errors correctly?

**Key lesson:** The model decides when a tool is needed. The Python
application executes the tool. The VM Managed Identity authenticates to
Azure. Azure RBAC determines what the application is allowed to do.

------------------------------------------------------------------------

## Microsoft documentation

-   [Microsoft Foundry model
    catalog](https://learn.microsoft.com/en-us/azure/ai-foundry/foundry-models/concepts/models)
-   [Featured model capabilities and tool
    calling](https://learn.microsoft.com/en-us/azure/machine-learning/concept-models-featured)
-   [Foundry Agent Service model
    support](https://learn.microsoft.com/en-us/azure/ai-services/agents/concepts/model-region-support)
-   [Azure-hosted Python apps and Managed
    Identity](https://learn.microsoft.com/en-us/azure/developer/python/sdk/authentication-azure-hosted-apps)
-   [Azure Blob Storage Python quickstart and passwordless
    authentication](https://learn.microsoft.com/en-us/azure/storage/blobs/storage-quickstart-blobs-python)
