# Module 01 – Install Azure PowerShell (Windows & Linux)

## Objective

Install PowerShell 7 and the Azure PowerShell (`Az`) module on Windows and Linux, verify the installation, and understand how Azure PowerShell modules are organized.

## Recommended Environment

| Environment | Recommendation |
|---|---|
| Windows | PowerShell 7 |
| Linux | Ubuntu 22.04 / 24.04 |
| Azure Module | Az |
| Repository | PowerShell Gallery (PSGallery) |
| Installation Scope | CurrentUser |

---

# Part 1 – Install Azure PowerShell on Windows

## Step 1: Open PowerShell

Open PowerShell 7 or Windows PowerShell.

Check the installed version:

```powershell
$PSVersionTable
```

To check specifically:

```powershell
$PSVersionTable.PSVersion
```

## Step 2: Configure Execution Policy

Run:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

This allows locally created scripts to run and requires downloaded scripts to be signed unless explicitly unblocked.

## Step 3: Install the Az Module

```powershell
Install-Module -Name Az -Repository PSGallery -Scope CurrentUser -Force -AllowClobber
```

If PowerShell asks whether to trust PSGallery, review the prompt and confirm according to your organization's policy.

## Step 4: Update the Az Module

```powershell
Update-Module -Name Az
```

Close and reopen PowerShell if commands are not recognized after installation.

## Step 5: Verify Installation

Check the installed Az version:

```powershell
Get-InstalledModule -Name Az
```

List available Az modules:

```powershell
Get-Module -Name Az -ListAvailable
```

Check Azure Accounts commands:

```powershell
Get-Command -Module Az.Accounts | Select-Object -First 10
```

Check the current Azure context:

```powershell
Get-AzContext
```

---

# Part 2 – Install PowerShell 7 on Linux (Ubuntu)

In this practical, we will install PowerShell 7 on an Ubuntu Linux VM.

**Important:** Run these commands in the Ubuntu Bash terminal, not inside PowerShell.

## Step 1: Update Ubuntu Packages

```bash
sudo apt-get update
```

## Step 2: Install Prerequisites

```bash
sudo apt-get install -y wget apt-transport-https software-properties-common
```

## Step 3: Download the Microsoft Repository Package

First, identify the Ubuntu version:

```bash
lsb_release -rs
```

Download the Microsoft repository package:

```bash
wget -q https://packages.microsoft.com/config/ubuntu/$(lsb_release -rs)/packages-microsoft-prod.deb
```

This downloads the Microsoft repository configuration package.

## Step 4: Register the Microsoft Repository

```bash
sudo dpkg -i packages-microsoft-prod.deb
```

Remove the downloaded package after installation:

```bash
rm packages-microsoft-prod.deb
```

## Step 5: Update Package Lists

```bash
sudo apt-get update
```

## Step 6: Install PowerShell 7

```bash
sudo apt-get install -y powershell
```

## Step 7: Start PowerShell

```bash
pwsh
```

You should now see a PowerShell prompt similar to:

```text
PS /home/azureuser>
```

## Step 8: Verify PowerShell Installation

Inside PowerShell, execute:

```powershell
$PSVersionTable
```

Check the PowerShell version:

```powershell
$PSVersionTable.PSVersion
```

Check the operating system:

```powershell
$PSVersionTable.OS
```

---

# Part 3 – Install the Azure Az Module on Linux

**Important:** Installing PowerShell does not automatically install the Azure Az module. We must install it separately.

Make sure you are inside the PowerShell terminal (`pwsh`).

## Step 1: Install Az

```powershell
Install-Module -Name Az -Repository PSGallery -Scope CurrentUser -Force -AllowClobber
```

If prompted to install the NuGet provider or trust the repository, review and confirm the prompts according to your environment's policy.

## Step 2: Import the Az Module

```powershell
Import-Module Az
```

## Step 3: Verify the Az Installation

```powershell
Get-InstalledModule -Name Az
```

List all available Az modules:

```powershell
Get-Module -Name Az* -ListAvailable
```

Check Azure Accounts commands:

```powershell
Get-Command -Module Az.Accounts | Select-Object -First 10
```

Check Azure Compute commands:

```powershell
Get-Command -Module Az.Compute
```

## Step 4: Update Az

```powershell
Update-Module -Name Az
```

Restart PowerShell if necessary.

---

# Part 4 – Understand Azure PowerShell Modules

Az is a rollup module that includes multiple individual Azure PowerShell modules.

| Module | Purpose |
|---|---|
| Az.Accounts | Authentication and Azure context |
| Az.Resources | Resource groups and ARM resources |
| Az.Compute | Virtual machines and disks |
| Az.Network | VNet, Subnet, NSG, Load Balancer |
| Az.Storage | Storage accounts and containers |
| Az.Websites | App Service and Web Apps |
| Az.Monitor | Azure Monitor resources |

## Install Individual Modules (Optional)

Instead of installing the complete Az rollup module, you can install individual modules.

```powershell
Install-Module Az.Accounts -Scope CurrentUser -Repository PSGallery
Install-Module Az.Resources -Scope CurrentUser -Repository PSGallery
Install-Module Az.Compute -Scope CurrentUser -Repository PSGallery
Install-Module Az.Network -Scope CurrentUser -Repository PSGallery
Install-Module Az.Storage -Scope CurrentUser -Repository PSGallery
```

---

# Part 5 – Connect to Azure

Once the Az module is installed, connect to your Azure subscription.

## Step 1: Authenticate

```powershell
Connect-AzAccount
```

On Linux, if browser-based authentication is unavailable, use:

```powershell
Connect-AzAccount -UseDeviceAuthentication
```

Follow the displayed authentication instructions.

## Step 2: View Azure Context

```powershell
Get-AzContext
```

## Step 3: List Subscriptions

```powershell
Get-AzSubscription
```

## Step 4: Select a Subscription

```powershell
Set-AzContext -SubscriptionId "<SUBSCRIPTION-ID>"
```

Verify:

```powershell
Get-AzContext
```

---

# Part 6 – Useful Azure PowerShell Commands

| Command | Description |
|---|---|
| Get-AzContext | View current Azure context |
| Connect-AzAccount | Connect to Azure |
| Disconnect-AzAccount | Disconnect from Azure |
| Get-AzSubscription | List subscriptions |
| Get-AzResourceGroup | List resource groups |
| Get-AzVM | List virtual machines |
| Get-AzStorageAccount | List storage accounts |
| Get-AzVirtualNetwork | List virtual networks |

## Explore PowerShell Help

Get help for a cmdlet:

```powershell
Get-Help Get-AzVM
```

View examples:

```powershell
Get-Help Get-AzVM -Examples
```

Update PowerShell help:

```powershell
Update-Help -Force
```

---

# Part 7 – Troubleshooting

### Problem 1: Install-Module command not found

Check whether PowerShellGet is available:

```powershell
Get-Module PowerShellGet -ListAvailable
```

### Problem 2: PSGallery repository is not trusted

Check the repository:

```powershell
Get-PSRepository
```

If permitted by your organization's policy, configure PSGallery as trusted:

```powershell
Set-PSRepository -Name PSGallery -InstallationPolicy Trusted
```

### Problem 3: Az module is not recognized

Import it manually:

```powershell
Import-Module Az
```

Check the installation:

```powershell
Get-Module Az -ListAvailable
```

### Problem 4: Permission denied during Linux installation

Use `sudo` for APT and repository registration commands.

For PowerShell module installation, use:

```powershell
Install-Module Az -Scope CurrentUser
```

You normally do not need to run `pwsh` as root to install the Az module.

### Problem 5: Authentication does not open a browser on Linux

Use device authentication:

```powershell
Connect-AzAccount -UseDeviceAuthentication
```

---

# Part 8 – Important Teaching Points

1. PowerShell is a command-line shell and scripting language.
2. PowerShell 7 is cross-platform and works on Windows and Linux.
3. `pwsh` starts PowerShell on Linux.
4. `Az` is Microsoft's modern Azure PowerShell module family.
5. `AzureRM` is the legacy Azure PowerShell module family. Do not mix AzureRM and Az in the same PowerShell session.
6. `Install-Module` installs PowerShell modules from repositories such as PSGallery.
7. `Connect-AzAccount` authenticates with Azure.
8. `Get-AzContext` displays the currently selected Azure account and subscription.
9. Azure PowerShell cmdlets generally follow the Verb-Noun naming convention.

---

# Part 9 – Lab Exercises

### Lab 1: Windows Installation

- Install PowerShell 7.
- Install the Az module.
- Verify the installed version.
- List available Az modules.

### Lab 2: Linux Installation

- Create or access an Ubuntu 24.04 VM.
- Install PowerShell 7.
- Launch PowerShell using `pwsh`.
- Install the Az module.
- Verify the installation.

### Lab 3: Azure Authentication

- Connect to Azure using `Connect-AzAccount`.
- Display the current Azure context.
- List all subscriptions.
- Select a subscription.
- List available resource groups.

### Lab 4: Module Exploration

Find all commands available in Az.Compute:

```powershell
Get-Command -Module Az.Compute
```

Find only commands related to virtual machines:

```powershell
Get-Command -Module Az.Compute -Noun *VM*
```

---

# Expected Outcome

After completing this module, students should be able to:

- Install PowerShell 7 on Windows and Ubuntu Linux.
- Install and update Azure Az modules.
- Understand the structure of Azure PowerShell modules.
- Authenticate to Azure.
- Select and verify an Azure subscription.
- Explore Azure PowerShell cmdlets using Get-Command and Get-Help.

---

# Official Microsoft Documentation

1. [Install Azure PowerShell](https://learn.microsoft.com/powershell/azure/install-azure-powershell)
2. [Install PowerShell on Ubuntu](https://learn.microsoft.com/en-us/powershell/scripting/install/install-ubuntu)
3. [Azure PowerShell Documentation](https://learn.microsoft.com/powershell/azure/)
4. [PowerShell Gallery](https://www.powershellgallery.com/)
