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

source "${BASE_DIR}/sops-env.sh"
ENV_DIR="${BASE_DIR}/${ENVIRONMENT}"
decrypt_environment "$ENV_DIR"
trap cleanup_decrypted_environment EXIT

COMPOSE=(
  docker compose
  --project-name "sec-oyaro-${ENVIRONMENT}"
  --env-file "$DECRYPTED_ENV_FILE"
  -f "${BASE_DIR}/docker-compose.production.yml"
)

"${COMPOSE[@]}" up -d --force-recreate --pull never --no-build \
  api worker postgres-exporter grafana

echo "Secret-dependent services recreated without pulling or rebuilding images."
