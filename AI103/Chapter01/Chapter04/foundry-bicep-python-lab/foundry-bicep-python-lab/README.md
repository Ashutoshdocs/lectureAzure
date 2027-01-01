# Foundry Bicep + Python chat lab

Bicep creates an AI model deployment in Microsoft Foundry. Python then serves a chat page for it at **http://localhost** (port 80). You can do everything from VS Code.

## 1. Install the tools (once)

Windows, in a terminal:

```powershell
winget install Microsoft.VisualStudioCode
winget install Python.Python.3.13
winget install Microsoft.AzureCLI
```

On macOS or Linux, install VS Code, Python 3.10+ and Azure CLI from their websites, and type `python3` wherever this guide says `python`.

Close and reopen VS Code afterwards so it can find the new commands.

## 2. Open and set up the project

1. Unzip the project.
2. In VS Code choose **File > Open Folder** and pick `foundry-bicep-python-lab`, the folder that contains `lab.py`.
3. Accept the recommended extensions if VS Code offers them (Python, Python Debugger and Bicep).
4. Open **Terminal > New Terminal** and run:

```powershell
python lab.py setup
```

5. Press `Ctrl+Shift+P`, choose **Python: Select Interpreter**, and pick the one inside `.venv`.

## 3. Try the page without Azure (free)

```powershell
python lab.py run --demo
```

Your browser opens http://localhost. Demo mode has no AI: it only repeats what you typed, which proves the page works. Press `Ctrl+C` in the terminal to stop.

## 4. Deploy the model to Azure

You need an Azure subscription where you are **Owner**, or **Contributor** plus **User Access Administrator**. Model use is billed per token.

```powershell
az login
python lab.py deploy
```

The script shows which subscription it will use and asks before it creates anything. To change subscription first:

```powershell
az account list --output table
az account set --subscription "NAME_OR_ID"
```

Options: `--location swedencentral` for another region, `--group my-name` for another resource group.

## 5. Run the real chat

```powershell
python lab.py run
```

Or press **F5** in VS Code and choose **Web chat (localhost:80)**. F5 also lets you pause the code with breakpoints.

Ask these two questions and watch the right-hand panel, which shows what Python sends:

1. `How many wheels does a typical car have?`
2. `What was my previous question?`

The second answer works only because Python sent the first question again.

For the terminal version, run `python lab.py cli`.

## 6. Delete everything when finished

```powershell
python lab.py clean
```

It lists what will be deleted and asks you to type the group name. Deletion is permanent.

## All commands

| Command | What it does |
|---|---|
| `python lab.py setup` | Creates `.venv` and installs the packages |
| `python lab.py run --demo` | Opens the page without Azure |
| `az login` | Signs in to Azure |
| `python lab.py deploy` | Creates the Azure resources and writes `.env` |
| `python lab.py run` | Opens the chat at http://localhost |
| `python lab.py run --port 8080` | The same, on another port |
| `python lab.py cli` | Chats in the terminal |
| `python lab.py clean` | Deletes the Azure resources |

Setup, sign in, deploy and delete are also under **Terminal > Run Task** in VS Code.

## How the code works

Read the files in this order. Each Python file starts with a summary of its steps.

| File | What it teaches |
|---|---|
| `infra/main.bicep` | The Azure resources: a Foundry account, a project, a model deployment, and permission for you to call it |
| `infra/parameters/dev.bicepparam` | The values you can change, such as the model |
| `app/chat.py` | Signing in, sending messages, keeping the history. **The core of the lab** |
| `app/main.py` | Turning that into a web page on port 80 |
| `app/config.yaml` | The instructions given to the model. Edit them and restart |
| `app/cli.py` | The same chat in a terminal |
| `app/templates`, `app/static` | The page's HTML, CSS and JavaScript |
| `lab.py` | The setup, deploy, run and clean commands |
| `tests/test_app.py` | Checks that need no Azure |

Three names that are easy to mix up:

- **Model name** (`gpt-5.4-mini`): which AI model from the catalog.
- **Deployment name** (`chat-model`): your own label for it. Python sends this one.
- **Endpoint**: the web address Python sends requests to.

The chat history lives in the running Python program. It is lost when you stop it.

Run the tests with `.venv\Scripts\python -m unittest discover tests` (macOS/Linux: `.venv/bin/python`).

## Doing the deployment by hand

`lab.py` prints each Azure command it runs. These are the same steps in PowerShell:

```powershell
$RG = "rg-foundry-bicep-python-dev"
az group create --name $RG --location eastus --tags created-by=foundry-lab

$env:AZURE_PRINCIPAL_ID = az ad signed-in-user show --query id --output tsv

az deployment group create --resource-group $RG --name foundry-dev `
  --template-file .\infra\main.bicep `
  --parameters .\infra\parameters\dev.bicepparam

az deployment group show --resource-group $RG --name foundry-dev --query properties.outputs
```

Then copy `.env.example` to `.env` and fill in `endpoint` and `modelDeploymentName` from that output.

## Problems

**`python` is not recognized, or opens the Microsoft Store.** Use `py lab.py ...` instead. The Run Task menu uses `python`, so type the commands in the terminal.

**Port 80 is taken.** On Windows this is usually IIS. To see what is using it:

```powershell
Get-NetTCPConnection -LocalPort 80 -State Listen | Select-Object OwningProcess
```

If it is process 4, it is probably IIS. Stop it from a terminal opened as administrator with `Stop-Service W3SVC`. Or skip the problem with `python lab.py run --port 8080`.

**Port 80 needs permission (macOS and Linux).** The simplest fix is `--port 8080`. On Linux you can allow port 80 until the next restart with `sudo sysctl net.ipv4.ip_unprivileged_port_start=80`.

| Problem | Fix |
|---|---|
| `az` not found | Close and reopen VS Code after installing Azure CLI |
| VS Code says a module is missing | Select the `.venv` interpreter (step 2.5) |
| Access refused (401 or 403) in the chat | Wait 5 minutes after deploying, then resend |
| Deployment fails with `AuthorizationFailed` on `roleAssignments` | You cannot assign roles. Run `python lab.py deploy --skip-role`, then ask an admin to give you **Cognitive Services OpenAI User** on the Foundry account |
| Deployment fails on quota or model availability | Try another `--location` with a new `--group`, or change the model in `dev.bicepparam` |
| Rate limit (429) | Wait a minute, or raise `modelCapacity` and deploy again |
