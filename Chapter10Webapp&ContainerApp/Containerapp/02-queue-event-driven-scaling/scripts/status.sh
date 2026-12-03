#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"; source "$D/lab.env"
az containerapp show -g "$RG" -n "$APP" --query properties.template.scale -o json
az containerapp replica list -g "$RG" -n "$APP" -o table
az containerapp logs show -g "$RG" -n "$APP" --type console --tail 60
