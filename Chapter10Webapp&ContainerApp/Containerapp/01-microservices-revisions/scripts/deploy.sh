#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D/.."
L="${LOCATION:-centralindia}"; S="$(date +%s | tail -c 5)"
RG="${RG:-rg-aca-micro-$S}"; ACR="${ACR_NAME:-acamicro$S}"
ENV="aca-env-micro-$S"; LAW="law-aca-micro-$S"; API="aca-backend-$S"; FE="aca-frontend-$S"
az account show >/dev/null
az extension add --name containerapp --upgrade --yes >/dev/null
az group create -n "$RG" -l "$L" >/dev/null
az acr create -g "$RG" -n "$ACR" --sku Basic --admin-enabled true >/dev/null
az monitor log-analytics workspace create -g "$RG" -n "$LAW" -l "$L" >/dev/null
WID=$(az monitor log-analytics workspace show -g "$RG" -n "$LAW" --query customerId -o tsv)
WKEY=$(az monitor log-analytics workspace get-shared-keys -g "$RG" -n "$LAW" --query primarySharedKey -o tsv)
az containerapp env create -g "$RG" -n "$ENV" -l "$L" --logs-workspace-id "$WID" --logs-workspace-key "$WKEY" >/dev/null
az acr build -r "$ACR" -t aca-backend:v1 ./api
az acr build -r "$ACR" -t aca-frontend:v1 ./frontend
SERVER=$(az acr show -n "$ACR" --query loginServer -o tsv)
ACR_USER=$(az acr credential show -n "$ACR" --query username -o tsv)
ACR_PASS=$(az acr credential show -n "$ACR" --query "passwords[0].value" -o tsv)
az containerapp create -g "$RG" -n "$API" --environment "$ENV" --image "$SERVER/aca-backend:v1" --registry-server "$SERVER" --registry-username "$ACR_USER" --registry-password "$ACR_PASS" --ingress internal --target-port 8000 --min-replicas 1 --max-replicas 3 --cpu 0.5 --memory 1Gi >/dev/null
BFQDN=$(az containerapp show -g "$RG" -n "$API" --query properties.configuration.ingress.fqdn -o tsv)
az containerapp create -g "$RG" -n "$FE" --environment "$ENV" --image "$SERVER/aca-frontend:v1" --registry-server "$SERVER" --registry-username "$ACR_USER" --registry-password "$ACR_PASS" --ingress external --target-port 8000 --min-replicas 1 --max-replicas 5 --cpu 0.5 --memory 1Gi --env-vars "BACKEND_URL=http://$BFQDN" "APP_VERSION=v1" --revision-mode multiple >/dev/null
FFQDN=$(az containerapp show -g "$RG" -n "$FE" --query properties.configuration.ingress.fqdn -o tsv)
cat > "$D/lab.env" <<EOF
RG="$RG"
ACR="$ACR"
ENV="$ENV"
API="$API"
FE="$FE"
BFQDN="$BFQDN"
FFQDN="$FFQDN"
REV1="${FE}--v1"
EOF
echo "Frontend: https://$FFQDN"
echo "Backend ingress is internal: $BFQDN"
echo "Next: ./scripts/create-v2-and-split.sh"
