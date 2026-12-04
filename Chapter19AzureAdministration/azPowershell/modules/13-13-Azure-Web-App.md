# Module 13 – Deploy an Azure Web App using Azure PowerShell

## Objective

In this practical, you will use Azure PowerShell to:

1. Create a Linux App Service plan.
2. Create a Linux Web App.
3. Configure the application runtime.
4. Configure application settings.
5. Prepare an HTML website.
6. Package the website into a ZIP file.
7. Deploy the ZIP package to Azure App Service.
8. Open the website and inspect the Web App configuration.

## Architecture

```text
Your computer
    |
    |  Azure PowerShell
    |  Create resources and deploy ZIP
    v
Azure Resource Group
    |
    +---- App Service Plan (Linux, Basic)
                |
                +---- Linux Web App
                         |
                         +---- index.html
                         +---- style.css (optional)
                         +---- script.js (optional)
```

The App Service plan provides the compute resources. The Web App is the application hosting resource that runs on that plan.

---

## 1. Prerequisites

- An Azure subscription.
- PowerShell 7 recommended (Windows PowerShell 5.1 can also be used).
- Azure PowerShell module (`Az`).
- Permission to create App Service plans and Web Apps.
- The sample `index.html` file included with this practical.

Install or update Azure PowerShell if required:

```powershell
Install-Module -Name Az -Repository PSGallery -Scope CurrentUser -Force
```

Sign in and select the subscription:

```powershell
Connect-AzAccount

Get-AzSubscription

Set-AzContext -SubscriptionId "<YOUR-SUBSCRIPTION-ID>"
```

Confirm the required resource group exists:

```powershell
$RG = "rg-azps-training"

Get-AzResourceGroup -Name $RG
```

If it does not exist, create it:

```powershell
$Location = "centralindia"

New-AzResourceGroup `
    -Name $RG `
    -Location $Location
```

## 2. Define variables

```powershell
$RG = "rg-azps-training"
$Location = "centralindia"
$Plan = "plan-azps-demo"
$WebApp = "webazps$((New-Guid).ToString('N').Substring(0,8))"

$SitePath = Join-Path $PWD "website"
$ZipPath = Join-Path $PWD "website.zip"
```

The Web App name must be globally unique because it becomes part of the public hostname:

```text
https://<web-app-name>.azurewebsites.net
```

## 3. Create a Linux App Service plan

```powershell
New-AzAppServicePlan `
    -Name $Plan `
    -ResourceGroupName $RG `
    -Location $Location `
    -Tier Basic `
    -NumberofWorkers 1 `
    -WorkerSize Small `
    -Linux
```

Inspect the plan:

```powershell
Get-AzAppServicePlan `
    -ResourceGroupName $RG `
    -Name $Plan |
    Format-List Name, Location, Sku, WorkerTier, NumberOfWorkers
```

**Teaching point:** The App Service plan defines the compute tier, pricing, and capacity. Multiple Web Apps can share one plan and its compute resources, subject to plan limits.

## 4. Create the Linux Web App

```powershell
New-AzWebApp `
    -Name $WebApp `
    -ResourceGroupName $RG `
    -Location $Location `
    -AppServicePlan $Plan
```

Inspect the newly created Web App:

```powershell
Get-AzWebApp `
    -ResourceGroupName $RG `
    -Name $WebApp |
    Format-List Name, State, DefaultHostName, ServerFarmId
```

## 5. Configure the runtime

For this lab, the website is static HTML. App Service still requires a supported Linux stack configuration for the app. The exact runtime stack options and PowerShell parameters depend on the installed `Az.Websites` version and current platform support.

Check the available examples and parameters:

```powershell
Get-Help Set-AzWebApp -Examples
Get-Help Set-AzWebApp -Full
```

You can inspect the current Linux runtime stack configuration with:

```powershell
(Get-AzWebApp -ResourceGroupName $RG -Name $WebApp).SiteConfig |
    Format-List LinuxFxVersion, DefaultDocuments
```

If you choose PHP as the runtime, confirm that the selected PHP version is currently supported for Linux App Service in your region and that your installed Az.Websites module exposes the appropriate configuration parameter before setting it. Do not assume that a Windows runtime parameter such as `-PhpVersion` is valid for every Linux Web App configuration.

## 6. Configure application settings

Application settings are exposed to the application as environment variables.

```powershell
$Settings = @{
    ENVIRONMENT = "Training"
    COURSE      = "AzurePowerShell"
}

Set-AzWebApp `
    -ResourceGroupName $RG `
    -Name $WebApp `
    -AppSettings $Settings
```

Inspect the Web App configuration:

```powershell
$WebAppDetails = Get-AzWebApp `
    -ResourceGroupName $RG `
    -Name $WebApp

$WebAppDetails.SiteConfig | Format-List *
```

**Important:** Supplying `-AppSettings` sets the app settings collection. If the app already has settings that must be retained, retrieve and merge them before updating rather than unintentionally replacing them.

## 7. Prepare the website files

Create a folder named `website` in your current working directory:

```powershell
New-Item -ItemType Directory -Path $SitePath -Force
```

Download or copy the supplied `index.html` into that folder.

The minimum folder structure must be:

```text
website/
└── index.html
```

You can add CSS, JavaScript, and image files:

```text
website/
├── index.html
├── style.css
├── script.js
└── images/
    └── banner.png
```

The HTML file should be named `index.html`. It should be at the root of the ZIP package, not inside an extra nested folder.

## 8. Create the ZIP deployment package

Package the contents of the website folder:

```powershell
Compress-Archive `
    -Path "$SitePath\*" `
    -DestinationPath $ZipPath `
    -Force
```

Verify that the ZIP file exists:

```powershell
Test-Path $ZipPath
Get-Item $ZipPath | Format-List Name, Length, FullName
```

## 9. Deploy the website to Azure App Service

Use `Publish-AzWebApp` to publish the ZIP package:

```powershell
Publish-AzWebApp `
    -ResourceGroupName $RG `
    -Name $WebApp `
    -ArchivePath $ZipPath `
    -Force
```

The command uploads and deploys the website package to the selected Web App.

If deployment fails, check the command syntax supported by your installed module:

```powershell
Get-Command Publish-AzWebApp -Syntax
Get-Help Publish-AzWebApp -Full
```

## 10. Open the website

Get the default hostname:

```powershell
$App = Get-AzWebApp `
    -ResourceGroupName $RG `
    -Name $WebApp

$URL = "https://$($App.DefaultHostName)"

Write-Host "Website URL: $URL"

Start-Process $URL
```

Expected result: the browser displays the sample Cloud Learning Lab page from `index.html`.

## 11. Update the website

Make a change to `website\index.html`, then create a new ZIP package and deploy it again:

```powershell
Compress-Archive `
    -Path "$SitePath\*" `
    -DestinationPath $ZipPath `
    -Force

Publish-AzWebApp `
    -ResourceGroupName $RG `
    -Name $WebApp `
    -ArchivePath $ZipPath `
    -Force
```

Refresh the browser to verify the updated content.

## 12. Inspect the deployment

Get Web App details:

```powershell
Get-AzWebApp `
    -ResourceGroupName $RG `
    -Name $WebApp |
    Format-List Name, State, DefaultHostName, ServerFarmId
```

Get the App Service plan:

```powershell
Get-AzAppServicePlan `
    -ResourceGroupName $RG `
    -Name $Plan |
    Format-List Name, Location, Sku, NumberOfWorkers
```

List Web Apps in the resource group:

```powershell
Get-AzWebApp -ResourceGroupName $RG |
    Format-Table Name, State, DefaultHostName
```

## 13. Troubleshooting

| Problem | What to check |
|---|---|
| Web App name is unavailable | Generate another globally unique `$WebApp` name. |
| Runtime setting fails | Check `Get-Help Set-AzWebApp -Full` and the supported Linux runtime stacks. |
| ZIP deployment fails | Confirm the ZIP exists and `index.html` is at the ZIP root. |
| Default page is not displayed | Confirm `index.html` is deployed and configured as a default document. |
| Website shows an old version | Recreate the ZIP, redeploy, and refresh the browser. |
| Authorization error | Confirm the signed-in identity has permission to manage App Service resources. |

## 14. Lab tasks

1. Create an App Service plan using the Basic tier.
2. Create a Linux Web App.
3. Configure the `ENVIRONMENT` and `COURSE` app settings.
4. Deploy the supplied `index.html`.
5. Open the Web App URL.
6. Modify the page heading and deploy the updated ZIP.
7. Create a second Web App in the same App Service plan.
8. Compare the `ServerFarmId` values of both Web Apps.

## 15. Cleanup

When the practical is complete, delete the resources created for this lab.

If the resource group is dedicated to this practical:

```powershell
Remove-AzResourceGroup `
    -Name $RG `
    -Force
```

**Warning:** This deletes every resource inside the resource group. Do not run it if the resource group contains resources you want to keep.

---

## Key teaching points

- **App Service plan:** Defines the compute tier and pricing.
- **Web App:** The managed application hosting resource.
- **Runtime stack:** Provides the application runtime environment.
- **App settings:** Supplies environment-specific configuration.
- **ZIP deployment:** Publishes a packaged website or application.
- **Default document:** The page returned when a visitor opens the website root.
- **Shared plan:** Multiple Web Apps can run on the same App Service plan and share its compute resources.

A Web App is a managed App Service resource. It is different from Azure Container Instances and AKS, which are container hosting services.
