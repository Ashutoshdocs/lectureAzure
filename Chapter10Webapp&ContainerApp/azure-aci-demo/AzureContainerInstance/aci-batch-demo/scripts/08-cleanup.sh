#!/usr/bin/env bash
# Option A: delete just finished container groups (keeps ACR + storage for the next run)
# Option B: delete everything (resource group)
set -euo pipefail
source "$(dirname "$0")/.env.generated"

MODE="${1:-containers}"

if [[ "$MODE" == "all" ]]; then
  echo ">> Deleting the whole resource group $RG (ACR, storage, all containers)"
  az group delete --name "$RG" --yes --no-wait
  echo "Deletion started."
else
  echo ">> Deleting terminated container groups in $RG (results in the file share are kept)"
  for CG in $(az container list -g "$RG" --query "[?instanceView.state=='Succeeded' || instanceView.state=='Failed'].name" -o tsv); do
    echo "   deleting $CG"
    az container delete -g "$RG" -n "$CG" --yes -o none
  done
  echo "Done. Run './scripts/08-cleanup.sh all' to remove everything."
fi
