#!/usr/bin/env bash
set -euo pipefail
RG="${RG:-rg-aci-practicals}"
read -r -p "Delete resource group '$RG' and all resources inside it? Type DELETE: " answer
if [[ "$answer" == "DELETE" ]]; then
  az group delete -n "$RG" --yes --no-wait
  echo "Deletion started."
else
  echo "Cancelled."
fi
