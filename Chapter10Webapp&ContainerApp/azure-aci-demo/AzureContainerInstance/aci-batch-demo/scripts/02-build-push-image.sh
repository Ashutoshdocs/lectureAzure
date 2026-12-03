#!/usr/bin/env bash
# Builds the image IN AZURE (ACR Tasks) - no local Docker needed.
set -euo pipefail
source "$(dirname "$0")/.env.generated"
APP_DIR="$(cd "$(dirname "$0")/../app" && pwd)"

echo ">> Building $IMAGE_NAME:$IMAGE_TAG in ACR $ACR_NAME"
az acr build --registry "$ACR_NAME" --image "$IMAGE_NAME:$IMAGE_TAG" "$APP_DIR"

echo ">> Images in registry:"
az acr repository show-tags --name "$ACR_NAME" --repository "$IMAGE_NAME" -o table

# Alternative with local Docker:
#   az acr login --name $ACR_NAME
#   docker build -t $ACR_NAME.azurecr.io/$IMAGE_NAME:$IMAGE_TAG app/
#   docker push $ACR_NAME.azurecr.io/$IMAGE_NAME:$IMAGE_TAG
