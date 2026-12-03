#!/usr/bin/env bash
set -euo pipefail

LOCATION="${LOCATION:-centralindia}"
RG="${RG:-rg-aci-practicals}"
ACR="${ACR:-acipract$(date +%s)}"
GROUP="${GROUP:-aci-hallticket-group}"
DNS_LABEL="${DNS_LABEL:-aci-hallticket-$(date +%s)}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
GENERATED="$SCRIPT_DIR/aci.generated.yaml"

az account show >/dev/null
az group create -n "$RG" -l "$LOCATION" -o table

if ! az acr show -n "$ACR" -g "$RG" >/dev/null 2>&1; then
  az acr create -g "$RG" -n "$ACR" --sku Basic --admin-enabled true -o table
fi

az acr build -r "$ACR" -t hallticket-frontend:v1 "$PROJECT_DIR/frontend"
az acr build -r "$ACR" -t hallticket-sidecar:v1 "$PROJECT_DIR/sidecar"

ACR_USER="$(az acr credential show -n "$ACR" --query username -o tsv)"
ACR_PASS="$(az acr credential show -n "$ACR" --query 'passwords[0].value' -o tsv)"
LOGIN_SERVER="$(az acr show -n "$ACR" --query loginServer -o tsv)"

cat > "$GENERATED" <<EOF
apiVersion: '2019-12-01'
location: $LOCATION
name: $GROUP
properties:
  containers:
  - name: frontend
    properties:
      image: $LOGIN_SERVER/hallticket-frontend:v1
      ports:
      - port: 8080
      resources:
        requests:
          cpu: 1
          memoryInGb: 1
      volumeMounts:
      - name: shared-data
        mountPath: /shared
  - name: pdf-sidecar
    properties:
      image: $LOGIN_SERVER/hallticket-sidecar:v1
      resources:
        requests:
          cpu: 0.5
          memoryInGb: 0.5
      volumeMounts:
      - name: shared-data
        mountPath: /shared
  osType: Linux
  restartPolicy: Always
  ipAddress:
    type: Public
    dnsNameLabel: $DNS_LABEL
    ports:
    - protocol: tcp
      port: 8080
  volumes:
  - name: shared-data
    emptyDir: {}
  imageRegistryCredentials:
  - server: $LOGIN_SERVER
    username: $ACR_USER
    password: $ACR_PASS
EOF

echo "Creating ACI multi-container group..."
az container create -g "$RG" --file "$GENERATED" -o table

FQDN="$(az container show -g "$RG" -n "$GROUP" --query ipAddress.fqdn -o tsv)"
echo
echo "Open: http://$FQDN:8080"
echo "ACR: $ACR"
echo "Resource group: $RG"
echo "Container group: $GROUP"
echo "Keep these names for the practical and cleanup."
