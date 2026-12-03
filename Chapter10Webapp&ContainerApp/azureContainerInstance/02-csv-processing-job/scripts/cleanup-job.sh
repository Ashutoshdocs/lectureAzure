#!/usr/bin/env bash
set -euo pipefail
RG="${RG:-rg-aci-practicals}"
JOB="${JOB:-aci-csv-processing-job}"
az container delete -g "$RG" -n "$JOB" --yes
echo "CSV job container group deleted."
