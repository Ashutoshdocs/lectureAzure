# Azure Container Instances – Two Practical Demos

This project contains two independent hands-on labs that demonstrate useful ACI capabilities:

1. **Multi-container group:** a Flask hall-ticket web app and a PDF-generation sidecar share an `emptyDir` volume inside one ACI container group.
2. **Run-to-completion job:** an ACI container reads an employee CSV, calculates summary statistics, writes a processed CSV, prints results to logs, and exits with restart policy `Never`.

Both demos use Azure Container Registry (ACR) to store the container images. Each practical has its own README and deployment/cleanup scripts.

## Prerequisites

- Azure subscription with permission to create resource groups, ACR, and container groups
- Azure CLI installed
- Bash shell (Azure Cloud Shell Bash, Ubuntu, or WSL)
- `az login` completed and the intended subscription selected

```bash
az login
az account show -o table
az account set --subscription "<SUBSCRIPTION_ID_OR_NAME>"
```

## Folder structure

```text
aci-two-practical-demos/
├── 01-multicontainer-hallticket/
│   ├── frontend/
│   ├── sidecar/
│   ├── scripts/
│   └── README.md
└── 02-csv-processing-job/
    ├── app/
    ├── scripts/
    └── README.md
```

## Suggested classroom sequence

- Start with Practical 1 to teach ACI container groups, multiple containers, shared volumes, and a public endpoint.
- Continue with Practical 2 to teach run-to-completion workloads, restart policies, logs, and batch processing.

## Cost and cleanup

ACI compute is billed while the container group is allocated/running, according to the selected resources and region. ACR can continue to incur charges while it exists. Delete the resource group after the lab if it is no longer needed:

```bash
az group delete --name rg-aci-practicals --yes --no-wait
```

The individual practical READMEs contain deployment, verification, troubleshooting, and cleanup steps.
