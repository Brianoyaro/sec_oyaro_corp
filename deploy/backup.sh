#!/usr/bin/env bash
set -Eeuo pipefail

ENVIRONMENT="${1:-}"
BASE_DIR="/opt/sec-oyaro"
COMPOSE_FILE="${BASE_DIR}/docker-compose.production.yml"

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
ENV_FILE="$DECRYPTED_ENV_FILE"
trap cleanup_decrypted_environment EXIT

set -a
# The file is SOPS-encrypted and maintained by the operator.
source "$ENV_FILE"
set +a
WORK_DIR=""

notify_failure() {
  local exit_code=$?
  if (( exit_code != 0 )); then
    echo "Backup failed for $ENVIRONMENT (exit $exit_code)." >&2
    if [[ -n "${BACKUP_HEARTBEAT_URL:-}" ]]; then
      curl --fail --silent --show-error --max-time 10 \
        "${BACKUP_HEARTBEAT_URL%/}/fail" >/dev/null || true
    fi
  fi
  if [[ -n "$WORK_DIR" ]]; then
    rm -rf -- "$WORK_DIR"
  fi
  if [[ -n "${CLICKHOUSE_CONTAINER:-}" && -n "${BACKUP_NAME:-}" ]]; then
    docker exec "$CLICKHOUSE_CONTAINER" \
      rm -rf -- "/var/lib/clickhouse/backups/${BACKUP_NAME}" >/dev/null 2>&1 || true
  fi
  cleanup_decrypted_environment
  return "$exit_code"
}
trap notify_failure EXIT

for name in RESTIC_REPOSITORY RESTIC_PASSWORD BACKUP_HEARTBEAT_URL; do
  if [[ -z "${!name:-}" ]]; then
    echo "Required backup setting $name is missing from ${ENV_DIR}/.env.enc." >&2
    exit 1
  fi
done

if [[ -n "${2:-}" && "$2" != "--init" ]]; then
  echo "Usage: $0 <staging|production> [--init]" >&2
  exit 2
fi

for command in docker restic curl tar ssh sftp; do
  if ! command -v "$command" >/dev/null 2>&1; then
    echo "Required backup command not found: $command" >&2
    exit 1
  fi
done

if [[ "${2:-}" == "--init" ]]; then
  echo "Initializing the Restic repository..."
  restic init
fi

PROJECT_NAME="sec-oyaro-${ENVIRONMENT}"
COMPOSE=(
  docker compose
  --project-name "$PROJECT_NAME"
  --env-file "$ENV_FILE"
  -f "$COMPOSE_FILE"
)
BACKUP_TAG="sec-oyaro-${ENVIRONMENT}"
BACKUP_NAME="sec_oyaro_${ENVIRONMENT}_$(date -u +%Y%m%dT%H%M%SZ)"
WORK_DIR="$(mktemp -d "/var/tmp/${BACKUP_TAG}.XXXXXX")"
CLICKHOUSE_CONTAINER=""

echo "Creating PostgreSQL dump for $ENVIRONMENT..."
"${COMPOSE[@]}" exec -T postgres \
  pg_dump --username platform --dbname platform --format=custom \
  > "${WORK_DIR}/postgres.dump"
test -s "${WORK_DIR}/postgres.dump"

echo "Creating ClickHouse backup $BACKUP_NAME..."
"${COMPOSE[@]}" exec -T clickhouse clickhouse-client \
  --user platform --password "$CLICKHOUSE_PASSWORD" \
  --query "BACKUP DATABASE sec TO Disk('backups', '${BACKUP_NAME}')"

CLICKHOUSE_CONTAINER="$("${COMPOSE[@]}" ps -q clickhouse)"
if [[ -z "$CLICKHOUSE_CONTAINER" ]]; then
  echo "Unable to resolve the ClickHouse container." >&2
  exit 1
fi
docker cp \
  "${CLICKHOUSE_CONTAINER}:/var/lib/clickhouse/backups/${BACKUP_NAME}" \
  "$WORK_DIR/"
test -d "${WORK_DIR}/${BACKUP_NAME}"
tar -C "$WORK_DIR" -czf "${WORK_DIR}/clickhouse.tar.gz" "$BACKUP_NAME"
test -s "${WORK_DIR}/clickhouse.tar.gz"
rm -rf -- "${WORK_DIR}/${BACKUP_NAME}"

cat > "${WORK_DIR}/manifest.txt" <<EOF
environment=${ENVIRONMENT}
created_at_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)
clickhouse_backup=${BACKUP_NAME}
EOF

restic backup --host "$ENVIRONMENT" --tag "$BACKUP_TAG" "$WORK_DIR"
restic check
restic forget --tag "$BACKUP_TAG" \
  --keep-daily 7 --keep-weekly 5 --keep-monthly 12 --prune

docker exec "$CLICKHOUSE_CONTAINER" \
  rm -rf -- "/var/lib/clickhouse/backups/${BACKUP_NAME}"

curl --fail --silent --show-error --max-time 10 \
  "$BACKUP_HEARTBEAT_URL" >/dev/null
echo "Backup completed and verified for $ENVIRONMENT."
