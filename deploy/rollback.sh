
#!/usr/bin/env bash
set -Eeuo pipefail

ENVIRONMENT="${1:-}"
BASE_DIR="/opt/sec-oyaro"

case "$ENVIRONMENT" in
  staging|production) ;;
  *)
    echo "Usage: $0 <staging|production>" >&2
    exit 2
    ;;
esac

STATE_DIR="${BASE_DIR}/${ENVIRONMENT}/state"
PREVIOUS_TAG_FILE="${STATE_DIR}/previous-image-tag"

if [[ ! -f "$PREVIOUS_TAG_FILE" ]]; then
  echo "No previous successful deployment is recorded for $ENVIRONMENT." >&2
  exit 1
fi

PREVIOUS_TAG="$(cat "$PREVIOUS_TAG_FILE")"

if [[ ! "$PREVIOUS_TAG" =~ ^[a-f0-9]{40}$ ]]; then
  echo "Invalid previous image tag." >&2
  exit 1
fi

echo "Rolling back $ENVIRONMENT to $PREVIOUS_TAG"

# deploy.sh performs the pull, health check, state update, and deployment lock.
"${BASE_DIR}/deploy.sh" "$ENVIRONMENT" "$PREVIOUS_TAG"
