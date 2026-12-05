#!/usr/bin/env bash
set -euo pipefail

: "${HSM_NAME:?Set HSM_NAME first}"

az keyvault key create \
  --hsm-name "$HSM_NAME" \
  --name demo-managed-hsm-rsa \
  --kty RSA-HSM \
  --size 2048 \
  --ops encrypt decrypt \
  --output table

echo "Managed HSM key created."
