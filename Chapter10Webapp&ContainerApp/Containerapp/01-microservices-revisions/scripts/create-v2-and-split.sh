#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"; source "$D/lab.env"
az containerapp update -g "$RG" -n "$FE" --set-env-vars "BACKEND_URL=http://$BFQDN" "APP_VERSION=v2" --revision-suffix v2 >/dev/null
REV2="${FE}--v2"
az containerapp ingress traffic set -g "$RG" -n "$FE" --revision-weight "$REV1=50" "$REV2=50"
echo "Refresh https://$FFQDN repeatedly; responses should show v1 and v2."
echo "Rollback: az containerapp ingress traffic set -g $RG -n $FE --revision-weight $REV1=100"
