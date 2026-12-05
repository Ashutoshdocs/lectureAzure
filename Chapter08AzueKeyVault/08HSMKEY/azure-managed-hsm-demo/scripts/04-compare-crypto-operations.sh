#!/usr/bin/env bash
set -euo pipefail

: "${KV_NAME:?Set KV_NAME first}"
: "${HSM_NAME:?Set HSM_NAME first}"

MESSAGE="Managed HSM classroom demonstration"
VALUE="$(printf '%s' "$MESSAGE" | base64 | tr -d '\n')"

run_kv_test() {
  local key_name="$1"
  echo
  echo "=== Key Vault key: ${key_name} ==="
  local cipher
  cipher="$(az keyvault key encrypt \
    --vault-name "$KV_NAME" \
    --name "$key_name" \
    --algorithm RSA-OAEP \
    --value "$VALUE" \
    --query result -o tsv)"
  local plain_b64
  plain_b64="$(az keyvault key decrypt \
    --vault-name "$KV_NAME" \
    --name "$key_name" \
    --algorithm RSA-OAEP \
    --value "$cipher" \
    --query result -o tsv)"
  printf 'Recovered plaintext: '
  printf '%s' "$plain_b64" | base64 --decode
  echo
}

run_hsm_test() {
  echo
  echo "=== Managed HSM key: demo-managed-hsm-rsa ==="
  local cipher
  cipher="$(az keyvault key encrypt \
    --hsm-name "$HSM_NAME" \
    --name demo-managed-hsm-rsa \
    --algorithm RSA-OAEP \
    --value "$VALUE" \
    --query result -o tsv)"
  local plain_b64
  plain_b64="$(az keyvault key decrypt \
    --hsm-name "$HSM_NAME" \
    --name demo-managed-hsm-rsa \
    --algorithm RSA-OAEP \
    --value "$cipher" \
    --query result -o tsv)"
  printf 'Recovered plaintext: '
  printf '%s' "$plain_b64" | base64 --decode
  echo
}

run_kv_test "demo-software-rsa"
run_kv_test "demo-hsm-rsa"
run_hsm_test

echo
echo "All three operations completed. The private key material was not exported."
