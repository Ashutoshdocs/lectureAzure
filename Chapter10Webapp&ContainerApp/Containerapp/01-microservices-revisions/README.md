# Demo 1 — Microservices, Internal Ingress, Revisions and Traffic Splitting

## What it demonstrates
- Frontend has external HTTPS ingress.
- Backend API has internal ingress and is not exposed as a public endpoint.
- Frontend calls the backend over the Container Apps environment's internal network.
- Configuration update creates a new immutable revision.
- Multiple revisions can receive controlled traffic percentages.

## Architecture
```text
Internet -> HTTPS Frontend Container App (v1 / v2)
                         |
                    internal HTTP
                         v
             Backend API Container App
                   (internal ingress)
```

## Deploy
```bash
chmod +x scripts/*.sh
./scripts/deploy.sh
```
Open the printed frontend URL. It displays the frontend revision and backend replica hostname.

## Inspect ingress
```bash
source scripts/lab.env
az containerapp show -g "$RG" -n "$API" --query properties.configuration.ingress -o json
```
The backend is internal; the frontend is external.

## Create revision v2 and split traffic
```bash
./scripts/create-v2-and-split.sh
```
Refresh the frontend URL repeatedly. Both versions should appear over time; a short sample is not guaranteed to be exactly 50/50.

Inspect:
```bash
./scripts/status.sh
```
Send all traffic to v2:
```bash
source scripts/lab.env
az containerapp ingress traffic set -g "$RG" -n "$FE" --revision-weight "${FE}--v2=100"
```
Rollback to v1:
```bash
az containerapp ingress traffic set -g "$RG" -n "$FE" --revision-weight "${FE}--v1=100"
```

## Teaching points
Environment, external vs internal ingress, service-to-service calls, revisions, canary rollout, rollback, and the distinction between revisions and replicas.

## Cleanup
```bash
./scripts/cleanup.sh
```
