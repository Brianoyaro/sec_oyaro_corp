
#!/usr/bin/env bash
set -Eeuo pipefail

ENVIRONMENT="${1:-}"
IMAGE_TAG="${2:-}"

BASE_DIR="/opt/sec-oyaro"
COMPOSE_FILE="${BASE_DIR}/docker-compose.production.yml"
source "${BASE_DIR}/sops-env.sh"

case "$ENVIRONMENT" in
  staging|production) ;;
  *)
    echo "Usage: $0 <staging|production> <40-character-commit-sha>" >&2
    exit 2
    ;;
esac

if [[ ! "$IMAGE_TAG" =~ ^[a-f0-9]{40}$ ]]; then
  echo "Error: IMAGE_TAG must be a full 40-character lowercase commit SHA." >&2
  exit 2
fi

ENV_DIR="${BASE_DIR}/${ENVIRONMENT}"
ENCRYPTED_ENV_FILE="${ENV_DIR}/.env.enc"
STATE_DIR="${ENV_DIR}/state"
LAST_TAG_FILE="${STATE_DIR}/last-deployed-tag"
PREVIOUS_TAG_FILE="${STATE_DIR}/previous-image-tag"
LOCK_FILE="${STATE_DIR}/deploy.lock"

for file in "$COMPOSE_FILE" "$ENCRYPTED_ENV_FILE"; do
  if [[ ! -f "$file" ]]; then
    echo "Required file not found: $file" >&2
    exit 1
  fi
done

mkdir -p "$STATE_DIR"
chmod 700 "$STATE_DIR"
decrypt_environment "$ENV_DIR"
ENV_FILE="$DECRYPTED_ENV_FILE"
trap cleanup_decrypted_environment EXIT

exec 9>"$LOCK_FILE"
echo "Waiting up to 10 minutes for the $ENVIRONMENT deployment lock..."
if ! flock --wait 600 9; then
  echo "Timed out waiting for the active $ENVIRONMENT deployment to finish." >&2
  exit 1
fi
echo "Deployment lock acquired for $ENVIRONMENT."

UI_PORT="$(sed -n 's/^UI_PORT=//p' "$ENV_FILE" | tail -n 1)"
if [[ ! "$UI_PORT" =~ ^[0-9]+$ ]]; then
  echo "UI_PORT is missing or invalid in $ENV_FILE" >&2
  exit 1
fi

PROJECT_NAME="sec-oyaro-${ENVIRONMENT}"

COMPOSE=(
  docker compose
  --project-name "$PROJECT_NAME"
  --env-file "$ENV_FILE"
  -f "$COMPOSE_FILE"
)

LAST_TAG=""
if [[ -f "$LAST_TAG_FILE" ]]; then
  LAST_TAG="$(cat "$LAST_TAG_FILE")"
fi

# The UI health check also verifies the API through the reverse-proxy route.
wait_for_health() {
  local attempts=30
  local count=1

  echo "Waiting for ${ENVIRONMENT} UI health check..."

  while (( count <= attempts )); do
    if curl --fail --silent \
      "http://127.0.0.1:${UI_PORT}/healthz" >/dev/null; then
      echo "Health check passed."
      return 0
    fi

    echo "Health check attempt ${count}/${attempts} failed."
    sleep 5
    ((count += 1))
  done

  return 1
}

# Reuse the same Compose project and health gate when recovering a failed release.
restore_previous() {
  local tag="$1"

  echo "Attempting to restore previous image: $tag"

  IMAGE_TAG="$tag" "${COMPOSE[@]}" pull &&
    IMAGE_TAG="$tag" "${COMPOSE[@]}" up -d --remove-orphans &&
    wait_for_health
}

echo "Deploying $ENVIRONMENT using image tag $IMAGE_TAG"

if ! IMAGE_TAG="$IMAGE_TAG" "${COMPOSE[@]}" pull; then
  echo "Image pull failed. Deployment cancelled." >&2
  exit 1
fi

if ! IMAGE_TAG="$IMAGE_TAG" "${COMPOSE[@]}" up -d --wait postgres clickhouse redis; then
  echo "Database services did not become healthy. Deployment cancelled." >&2
  exit 1
fi

if ! IMAGE_TAG="$IMAGE_TAG" "${BASE_DIR}/migrate.sh" "$ENVIRONMENT"; then
  echo "Database migration failed. Application deployment cancelled." >&2
  exit 1
fi

if [[ "$ENVIRONMENT" == "staging" ]]; then
  if ! IMAGE_TAG="$IMAGE_TAG" "${COMPOSE[@]}" run --rm --no-deps api \
    python -m scripts.seed; then
    echo "Staging demo data seeding failed. Application deployment cancelled." >&2
    exit 1
  fi
fi

if ! IMAGE_TAG="$IMAGE_TAG" "${COMPOSE[@]}" up -d --remove-orphans; then
  echo "Container startup failed." >&2

  if [[ -n "$LAST_TAG" ]]; then
    if restore_previous "$LAST_TAG"; then
      echo "Previous deployment restored."
    else
      echo "Automatic restoration failed. Manual investigation required." >&2
    fi
  else
    echo "No previous successful deployment is recorded." >&2
  fi

  exit 1
fi

if ! wait_for_health; then
  echo "Deployment health check failed." >&2

  # Replace state files atomically so an interrupted deploy cannot leave a partial tag.
  if [[ -n "$LAST_TAG" ]]; then
    if restore_previous "$LAST_TAG"; then
      echo "Previous deployment restored."
    else
      echo "Automatic restoration failed. Manual investigation required." >&2
    fi
  else
    echo "No previous successful deployment is recorded." >&2
  fi

  exit 1
fi

if [[ -n "$LAST_TAG" ]]; then
  printf '%s\n' "$LAST_TAG" > "${PREVIOUS_TAG_FILE}.tmp"
  mv "${PREVIOUS_TAG_FILE}.tmp" "$PREVIOUS_TAG_FILE"
fi

printf '%s\n' "$IMAGE_TAG" > "${LAST_TAG_FILE}.tmp"
mv "${LAST_TAG_FILE}.tmp" "$LAST_TAG_FILE"

echo "Deployment successful."
echo "Environment: $ENVIRONMENT"
echo "Image tag:   $IMAGE_TAG"
