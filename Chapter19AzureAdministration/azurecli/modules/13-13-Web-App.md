# Module 13 – Deploy an Azure Web App using Azure CLI

## Objective

Use Azure CLI to create an App Service plan and Linux Web App, configure application settings, deploy a sample website, and inspect the running application.

This practical uses a small Python Flask application to serve the supplied `index.html`. This is deliberate: a bare HTML file uploaded to a Python runtime is not, by itself, a Python application. The ZIP package therefore contains `app.py`, `requirements.txt`, and `index.html`.

## Architecture

```text
Local computer / Azure Cloud Shell
             |
             | Azure CLI
             | ZIP deployment
             v
      Azure Resource Group
             |
      Linux App Service Plan
             |
       Linux Web App
        Python 3.12
             |
       Flask application
             |
         index.html
```

## 1. Prerequisites

- Azure subscription.
- Azure CLI installed.
- Bash or PowerShell.
- Permission to create App Service plans and Web Apps.
- The sample website files from this practical.

Sign in:

```bash
az login
az account show
```

Select the correct subscription if required:

```bash
az account set --subscription "<SUBSCRIPTION_ID>"
```

Confirm the resource group exists. Create it if it does not:

```bash
az group create \
  --name "rg-azcli-training" \
  --location "centralindia"
```

## 2. Define variables

### Bash

```bash
RG="rg-azcli-training"
LOCATION="centralindia"
PLAN="plan-azcli-demo"
WEBAPP="webazcli$(openssl rand -hex 4)"
```

### PowerShell

```powershell
$RG = "rg-azcli-training"
$LOCATION = "centralindia"
$PLAN = "plan-azcli-demo"
$WEBAPP = "webazcli$((New-Guid).ToString('N').Substring(0,8))"
```

The Web App name must be globally unique because it becomes part of the public hostname:

```text
https://<web-app-name>.azurewebsites.net
```

## 3. Check available Linux runtimes

Runtime availability changes over time. Check the runtimes available to your subscription and region:

```bash
az webapp list-runtimes --os linux --output table
```

This lab uses `PYTHON:3.12`. If it is not available in your environment, select a supported Python runtime from the command output and use it in the next step.

## 4. Create the Linux App Service plan

```bash
az appservice plan create \
  --name "$PLAN" \
  --resource-group "$RG" \
  --location "$LOCATION" \
  --sku B1 \
  --is-linux
```

Inspect the plan:

```bash
az appservice plan show \
  --name "$PLAN" \
  --resource-group "$RG" \
  --output table
```

**Teaching point:** The App Service plan defines the compute resources and pricing tier. Multiple Web Apps can share the same plan, subject to its limits.

## 5. Create the Linux Web App

```bash
az webapp create \
  --resource-group "$RG" \
  --plan "$PLAN" \
  --name "$WEBAPP" \
  --runtime "PYTHON:3.12"
```

Inspect the Web App:

```bash
az webapp show \
  --resource-group "$RG" \
  --name "$WEBAPP" \
  --output table
```

## 6. Configure application settings and build automation

Set application settings:

```bash
az webapp config appsettings set \
  --resource-group "$RG" \
  --name "$WEBAPP" \
  --settings ENVIRONMENT=Training COURSE=AzureCLI
```

Enable build automation for ZIP deployment of the Python application:

```bash
az webapp config appsettings set \
  --resource-group "$RG" \
  --name "$WEBAPP" \
  --settings SCM_DO_BUILD_DURING_DEPLOYMENT=true
```

The deployment build process reads `requirements.txt` and installs the Python dependencies.

## 7. Prepare the website package

The supplied files should be in one folder:

```text
website/
├── app.py
├── index.html
└── requirements.txt
```

The sample `app.py` uses Flask to serve `index.html` at `/`. The `/health` endpoint returns a simple health response.

If you downloaded the individual files, put them together in a folder named `website`.

## 8. Create the ZIP package

Run this from the directory containing the `website` folder.

### Bash

```bash
cd website
zip -r ../website.zip .
cd ..
```

Check the package:

```bash
unzip -l website.zip
```

The ZIP must contain `app.py`, `index.html`, and `requirements.txt` at its root. Do not ZIP the parent folder itself.

### PowerShell

```powershell
Compress-Archive `
  -Path ".\website\*" `
  -DestinationPath ".\website.zip" `
  -Force
```

## 9. Deploy the ZIP package

### Bash

```bash
az webapp deploy \
  --resource-group "$RG" \
  --name "$WEBAPP" \
  --src-path "website.zip" \
  --type zip
```

### PowerShell

```powershell
az webapp deploy `
  --resource-group $RG `
  --name $WEBAPP `
  --src-path ".\website.zip" `
  --type zip
```

Wait for deployment to complete before opening the site.

## 10. Open the website

### Bash

```bash
az webapp browse \
  --resource-group "$RG" \
  --name "$WEBAPP"
```

Or print the URL:

```bash
echo "https://${WEBAPP}.azurewebsites.net"
```

### PowerShell

```powershell
az webapp browse `
  --resource-group $RG `
  --name $WEBAPP
```

Expected result: the browser displays the Cloud Learning Lab page with the Module 13 heading and App Service information.

## 11. View application logs

Enable filesystem application logging:

```bash
az webapp log config \
  --resource-group "$RG" \
  --name "$WEBAPP" \
  --application-logging filesystem \
  --level information
```

Stream logs:

```bash
az webapp log tail \
  --resource-group "$RG" \
  --name "$WEBAPP"
```

Use `Ctrl+C` to stop streaming logs.

## 12. Update the website

Edit `website/index.html`, create a new ZIP package, and deploy it again.

Bash:

```bash
cd website
zip -r ../website.zip .
cd ..

az webapp deploy \
  --resource-group "$RG" \
  --name "$WEBAPP" \
  --src-path "website.zip" \
  --type zip
```

PowerShell:

```powershell
Compress-Archive -Path ".\website\*" -DestinationPath ".\website.zip" -Force

az webapp deploy `
  --resource-group $RG `
  --name $WEBAPP `
  --src-path ".\website.zip" `
  --type zip
```

Refresh the browser to verify the changes. You do not need to recreate the App Service plan or Web App for a content-only update.

## 13. Inspect configuration

Show Web App details:

```bash
az webapp show \
  --resource-group "$RG" \
  --name "$WEBAPP" \
  --output json
```

Show app settings:

```bash
az webapp config appsettings list \
  --resource-group "$RG" \
  --name "$WEBAPP" \
  --output table
```

Show the App Service plan:

```bash
az appservice plan show \
  --resource-group "$RG" \
  --name "$PLAN" \
  --output table
```

List Web Apps in the resource group:

```bash
az webapp list \
  --resource-group "$RG" \
  --output table
```

## 14. Troubleshooting

| Problem | What to check |
|---|---|
| Web App name is unavailable | Generate another globally unique name. |
| Runtime is rejected | Run `az webapp list-runtimes --os linux --output table` and choose an available stack. |
| ZIP deployment fails | Confirm the ZIP exists and its root contains all three application files. |
| Dependencies are missing | Confirm `requirements.txt` is at the ZIP root and build automation is enabled. |
| Website returns an error | Run `az webapp log tail` and inspect application startup logs. |
| Website shows old content | Rebuild the ZIP, redeploy, and refresh the browser. |
| Authorization error | Verify the signed-in identity has permission to manage App Service resources. |

## 15. Lab tasks

1. Create an App Service plan using the Basic B1 tier.
2. Create a Linux Web App with a supported Python runtime.
3. Configure `ENVIRONMENT=Training` and `COURSE=AzureCLI`.
4. Deploy the sample website using ZIP deployment.
5. Open the Web App URL.
6. Modify the heading in `index.html` and deploy the updated ZIP.
7. Enable application logging and inspect the logs.
8. Create a second Web App in the same App Service plan.
9. Compare the `serverFarmId` values of both Web Apps.

## 16. Cleanup

If this resource group is dedicated to this practical, delete it when finished:

```bash
az group delete \
  --name "$RG" \
  --yes \
  --no-wait
```

**Warning:** This deletes every resource inside the resource group. Do not run it if the group contains resources you want to keep.

## Teaching points

- **App Service plan:** Defines compute resources and pricing tier.
- **Web App:** The managed application hosting resource.
- **Runtime stack:** Defines the language runtime used by the application.
- **App settings:** Supplies environment-specific configuration.
- **ZIP deployment:** Publishes the packaged application files.
- **Application logs:** Help troubleshoot startup and runtime issues.
- **Shared plan:** Multiple Web Apps can share one App Service plan, subject to plan limits.

A Web App is an Azure App Service resource. It is different from Azure Container Instances and Azure Kubernetes Service.
