#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D/.."
L="${LOCATION:-centralindia}"; S="$(date +%s | tail -c 5)"
RG="${RG:-rg-aca-queue-$S}"; ACR="${ACR_NAME:-acaqueue$S}"; STG="${STORAGE_NAME:-acaqueue$S}"
ENV="aca-env-queue-$S"; LAW="law-aca-queue-$S"; APP="aca-queue-worker-$S"
az account show >/dev/null
az extension add --name containerapp --upgrade --yes >/dev/null
az group create -n "$RG" -l "$L" >/dev/null
az acr create -g "$RG" -n "$ACR" --sku Basic --admin-enabled true >/dev/null
az storage account create -g "$RG" -n "$STG" -l "$L" --sku Standard_LRS --kind StorageV2 >/dev/null
CONN=$(az storage account show-connection-string -g "$RG" -n "$STG" --query connectionString -o tsv)
az storage queue create -n work-items --connection-string "$CONN" >/dev/null
az monitor log-analytics workspace create -g "$RG" -n "$LAW" -l "$L" >/dev/null
WID=$(az monitor log-analytics workspace show -g "$RG" -n "$LAW" --query customerId -o tsv)
WKEY=$(az monitor log-analytics workspace get-shared-keys -g "$RG" -n "$LAW" --query primarySharedKey -o tsv)
az containerapp env create -g "$RG" -n "$ENV" -l "$L" --logs-workspace-id "$WID" --logs-workspace-key "$WKEY" >/dev/null
az acr build -r "$ACR" -t aca-queue-worker:v1 ./worker
SERVER=$(az acr show -n "$ACR" --query loginServer -o tsv)
ACR_USER=$(az acr credential show -n "$ACR" --query username -o tsv)
ACR_PASS=$(az acr credential show -n "$ACR" --query "passwords[0].value" -o tsv)
az containerapp create -g "$RG" -n "$APP" --environment "$ENV" --image "$SERVER/aca-queue-worker:v1" --registry-server "$SERVER" --registry-username "$ACR_USER" --registry-password "$ACR_PASS" --min-replicas 0 --max-replicas 10 --cpu 0.5 --memory 1Gi --secrets "queue-connection=$CONN" --env-vars "AZURE_STORAGE_CONNECTION_STRING=secretref:queue-connection" "QUEUE_NAME=work-items" "PROCESS_SECONDS=8" --scale-rule-name queue-work-items --scale-rule-type azure-queue --scale-rule-metadata "queueName=work-items" "queueLength=5" "accountName=$STG" "connectionFromEnv=AZURE_STORAGE_CONNECTION_STRING" --scale-rule-auth "connection=queue-connection" >/dev/null
cat > "$D/lab.env" <<EOF
RG="$RG"
STG="$STG"
ENV="$ENV"
APP="$APP"
CONN="$CONN"
EOF
echo "Worker: $APP | queue: work-items | min replicas: 0 | max replicas: 10 | target queue length: 5"
echo "Next: ./scripts/enqueue.sh 30"
