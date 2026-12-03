#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"; source "$D/lab.env"
az containerapp revision list -g "$RG" -n "$FE" -o table
az containerapp ingress traffic show -g "$RG" -n "$FE" -o table
