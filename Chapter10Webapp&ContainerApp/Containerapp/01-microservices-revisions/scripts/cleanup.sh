#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"; source "$D/lab.env"
az group delete -n "$RG" --yes --no-wait
echo "Deletion submitted for $RG"
