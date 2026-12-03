#!/usr/bin/env bash
# ------------------------------------------------------------------
# Shared settings for every script. Edit these, then run:  source scripts/00-variables.sh
# ------------------------------------------------------------------
export LOCATION="centralindia"                 # any region that supports ACI
export RG="rg-aci-batch-demo"

# Must be globally unique, lowercase letters/numbers only
export SUFFIX="${SUFFIX:-$RANDOM}"
export ACR_NAME="acibatchdemo${SUFFIX}"
export STORAGE_ACCOUNT="acibatchst${SUFFIX}"

export SHARE_NAME="batchdata"                  # Azure File Share holding input/ and output/
export IMAGE_NAME="sales-batch-job"
export IMAGE_TAG="v1"

export JOB_ID="sales-report-$(date +%Y%m%d-%H%M%S)"
export CONTAINER_NAME="aci-${JOB_ID}"          # container group name = one batch run

echo "RG=$RG  LOCATION=$LOCATION"
echo "ACR_NAME=$ACR_NAME  STORAGE_ACCOUNT=$STORAGE_ACCOUNT  SHARE_NAME=$SHARE_NAME"
echo "JOB_ID=$JOB_ID  CONTAINER_NAME=$CONTAINER_NAME"

# Persist so later scripts / new terminals reuse the same names
cat > "$(dirname "${BASH_SOURCE[0]}")/.env.generated" <<EOF
export LOCATION="$LOCATION"
export RG="$RG"
export SUFFIX="$SUFFIX"
export ACR_NAME="$ACR_NAME"
export STORAGE_ACCOUNT="$STORAGE_ACCOUNT"
export SHARE_NAME="$SHARE_NAME"
export IMAGE_NAME="$IMAGE_NAME"
export IMAGE_TAG="$IMAGE_TAG"
export JOB_ID="$JOB_ID"
export CONTAINER_NAME="$CONTAINER_NAME"
EOF
echo "Saved to scripts/.env.generated"
