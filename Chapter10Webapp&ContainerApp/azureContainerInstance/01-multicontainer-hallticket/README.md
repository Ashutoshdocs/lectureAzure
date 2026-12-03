# Practical 1 – ACI Multi-Container Group: Hall Ticket Generator

## Objective

Demonstrate a feature that makes Azure Container Instances useful for tightly-coupled containers: **multiple containers can run in one container group and share a volume and lifecycle**.

This practical deploys:
- `frontend`: Flask web application that accepts candidate details.
- `pdf-sidecar`: background worker that watches a shared directory and generates a PDF.
- `shared-data`: an ACI `emptyDir` volume mounted at `/shared` in both containers.

This is a teaching demo. The generated hall ticket is explicitly marked as a demonstration document, not an official credential.

## Architecture

```text
Browser
  |
  | HTTP :8080
  v
ACI Container Group (one group / shared lifecycle)
  |
  +-- frontend container (Flask)
  |       |
  |       | writes request file
  |       v
  |   shared-data volume (/shared)
  |       ^
  |       | reads request, writes PDF
  |       |
  +-- pdf-sidecar container (ReportLab worker)
          |
          +-- PDF appears in shared-data
                  |
                  +--> frontend returns PDF to browser
```

## Prerequisites

- Azure CLI and an Azure subscription
- Bash shell (Azure Cloud Shell Bash, Ubuntu, or WSL)
- `az login` and subscription selection completed

```bash
az login
az account show -o table
```

## Deploy

From this folder:

```bash
chmod +x scripts/*.sh
./scripts/deploy.sh
```

Defaults:
- Region: `centralindia`
- Resource group: `rg-aci-practicals`
- ACR name: generated with a timestamp
- Container group: `aci-hallticket-group`
- Public web port: `8080`

The script builds two images in ACR, creates an ACI YAML file with both containers, and deploys one container group. It enables the ACR admin account to simplify authentication for this classroom lab.

If the DNS label is already taken, set a different one before deployment:

```bash
export DNS_LABEL="my-unique-hallticket-<unique-suffix>"
./scripts/deploy.sh
```

If you change the ACR name, keep it globally unique and lowercase:

```bash
export ACR="myuniqueacrname123"
./scripts/deploy.sh
```

## Test the application

The deployment script prints the public FQDN. Open:

```text
http://<FQDN>:8080
```

Enter:
- Candidate name
- Batch
- Course / programme

Click **Generate hall ticket PDF**. The browser should download `hall_ticket.pdf`.

Health endpoint:

```bash
curl http://<FQDN>:8080/health
```

## Verify the container group

```bash
az container show \
  --resource-group rg-aci-practicals \
  --name aci-hallticket-group \
  --query "{State:instanceView.state,FQDN:ipAddress.fqdn,Containers:containers[].name}" \
  -o json
```

List the containers:

```bash
az container show -g rg-aci-practicals -n aci-hallticket-group \
  --query "containers[].{Name:name,Image: image,State:instanceView.currentState.state}" \
  -o table
```

## View logs per container

Frontend:

```bash
az container logs -g rg-aci-practicals -n aci-hallticket-group --container-name frontend
```

PDF sidecar:

```bash
az container logs -g rg-aci-practicals -n aci-hallticket-group --container-name pdf-sidecar
```

The sidecar log should show that it started watching `/shared` and later reports generated PDF output.

## Teach these ACI concepts

1. **Container group:** the deployment and lifecycle boundary for the containers.
2. **Multiple containers:** frontend and worker are defined in the same ACI group.
3. **Shared volume:** both containers mount the same `emptyDir` at `/shared`.
4. **Local communication / coordination:** containers coordinate through shared files.
5. **Resource allocation:** CPU and memory requests are configured per container.
6. **Public ingress:** the frontend port is exposed on the group.

The `emptyDir` volume is temporary storage associated with the container group. It is not durable storage; data should not be treated as persistent after the group is deleted or recreated.

## Compare with other Azure services

- **VM + Docker:** you would manage the VM, container runtime, patching, and container lifecycle.
- **Web App for Containers:** designed primarily for managed web application hosting; it is not a direct replacement for the ACI container-group model.
- **ACI:** a simple container-group execution primitive, including co-located containers and shared group resources.
- **Container Apps:** a higher-level application platform with revisions, ingress, and event-driven autoscaling.

## Troubleshooting

| Issue | Check |
|---|---|
| Image pull failure | ACR login server, image tags, and registry credentials |
| DNS label conflict | Choose a different globally unique label |
| Web page unavailable | Group provisioning state, public port 8080, and frontend logs |
| PDF times out | Sidecar logs and whether both containers mount `/shared` |
| Container group fails | `az container show ... --query instanceView` |

Useful diagnostics:

```bash
az container show -g rg-aci-practicals -n aci-hallticket-group -o json
az container logs -g rg-aci-practicals -n aci-hallticket-group --container-name frontend
az container logs -g rg-aci-practicals -n aci-hallticket-group --container-name pdf-sidecar
```

## Cleanup

The lab uses a shared resource group that is also used by Practical 2. If you still plan to run Practical 2, do not delete the resource group yet.

After both labs are complete:

```bash
az group delete --name rg-aci-practicals --yes --no-wait
```

Or run:

```bash
./scripts/cleanup.sh
```

## Production note

The script uses ACR admin credentials for simplicity. Do not use this shortcut in production. Prefer a managed identity with least-privilege registry access where supported, or an approved secret-based authentication approach. Do not commit credentials or generated deployment YAML containing credentials to source control.
