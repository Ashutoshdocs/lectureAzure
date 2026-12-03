#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -f "$SCRIPT_DIR/lab.env" ]]; then
  # shellcheck disable=SC1091
  source "$SCRIPT_DIR/lab.env"
fi
RG="${RG:-rg-aci-csv-demo}"
read -r -p "Delete resource group '$RG' and all resources? Type DELETE: " answer
if [[ "$answer" == "DELETE" ]]; then
  az group delete --name "$RG" --yes --no-wait
  echo "Deletion started."
else
  echo "Cancelled."
fi
