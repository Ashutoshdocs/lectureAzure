# Azure Container Apps — Two Practical Demos

Two independent end-to-end labs. Images are built remotely using `az acr build`; local Docker is not required.

1. **Microservices and revisions:** public frontend, internal-only API, service discovery, revisions, and 50/50 traffic splitting.
2. **Event-driven scaling:** background worker consumes Azure Storage Queue messages and uses KEDA to scale from zero to multiple replicas.

Prerequisites: Azure CLI, `az login`, Bash (Ubuntu/WSL/Azure Linux VM/Git Bash), and subscription permissions to create resource groups, ACR, Storage, Log Analytics, and Container Apps. Default region is `centralindia`; override with `LOCATION=eastus`.

Run `scripts/deploy.sh` inside either demo folder. Follow that folder's README. Each lab creates billable resources; run its `scripts/cleanup.sh` when finished. Generated `scripts/lab.env` files contain connection details; do not commit them publicly.
