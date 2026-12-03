#!/usr/bin/env bash
set -Eeuo pipefail

ENVIRONMENT="${1:-}"
SNAPSHOT="${2:-latest}"
BASE_DIR="/opt/sec-oyaro"
RESTORE_COMPOSE="${BASE_DIR}/docker-compose.restore.yml"

case "$ENVIRONMENT" in
  staging|production) ;;
  *)
    echo "Usage: $0 <staging|production> [restic-snapshot-id|latest]" >&2
    exit 2
    ;;
esac

source "${BASE_DIR}/sops-env.sh"
ENV_DIR="${BASE_DIR}/${ENVIRONMENT}"
decrypt_environment "$ENV_DIR"
ENV_FILE="$DECRYPTED_ENV_FILE"
trap cleanup_decrypted_environment EXIT

set -a
source "$ENV_FILE"
set +a
for name in RESTIC_REPOSITORY RESTIC_PASSWORD; do
  if [[ -z "${!name:-}" ]]; then
    echo "Required backup setting $name is missing from ${ENV_DIR}/.env.enc." >&2
    exit 1
  fi
done

WORK_DIR="$(mktemp -d "/var/tmp/sec-oyaro-restore-${ENVIRONMENT}.XXXXXX")"
CLICKHOUSE_RESTORE_DIR="${WORK_DIR}/clickhouse"
mkdir -p "$CLICKHOUSE_RESTORE_DIR"
PROJECT_NAME="sec-oyaro-restore-${ENVIRONMENT}-$$"
RESTORE_PASSWORD="$(openssl rand -hex 32)"
export RESTORE_PASSWORD CLICKHOUSE_RESTORE_DIR
COMPOSE=(
  docker compose
  --project-name "$PROJECT_NAME"
  -f "$RESTORE_COMPOSE"
)

cleanup() {
  local exit_code=$?
  "${COMPOSE[@]}" down --volumes --remove-orphans >/dev/null 2>&1 || true
  rm -rf -- "$WORK_DIR"
  cleanup_decrypted_environment
  return "$exit_code"
}
trap cleanup EXIT

STARTED_AT="$(date +%s)"
echo "Restoring $ENVIRONMENT snapshot '$SNAPSHOT' into isolated empty containers..."
restic restore "$SNAPSHOT" --tag "sec-oyaro-${ENVIRONMENT}" --target "$WORK_DIR/restored"

POSTGRES_DUMP="$(find "$WORK_DIR/restored" -type f -name postgres.dump -print -quit)"
CLICKHOUSE_ARCHIVE="$(find "$WORK_DIR/restored" -type f -name clickhouse.tar.gz -print -quit)"
MANIFEST="$(find "$WORK_DIR/restored" -type f -name manifest.txt -print -quit)"
if [[ -z "$POSTGRES_DUMP" || -z "$CLICKHOUSE_ARCHIVE" || -z "$MANIFEST" ]]; then
  echo "The selected snapshot is missing required database backup artifacts." >&2
  exit 1
fi

CLICKHOUSE_BACKUP_NAME="$(sed -n 's/^clickhouse_backup=//p' "$MANIFEST")"
if [[ ! "$CLICKHOUSE_BACKUP_NAME" =~ ^sec_oyaro_${ENVIRONMENT}_[0-9]{8}T[0-9]{6}Z$ ]]; then
  echo "Invalid ClickHouse backup name in snapshot manifest." >&2
  exit 1
fi

tar -xzf "$CLICKHOUSE_ARCHIVE" -C "$CLICKHOUSE_RESTORE_DIR"
"${COMPOSE[@]}" up -d --wait
"${COMPOSE[@]}" exec -T postgres \
  pg_restore --username platform --dbname platform --no-owner --no-acl \
  < "$POSTGRES_DUMP"
"${COMPOSE[@]}" exec -T clickhouse clickhouse-client \
  --user platform --password "$RESTORE_PASSWORD" \
  --query "RESTORE DATABASE sec FROM Disk('backups', '${CLICKHOUSE_BACKUP_NAME}')"

POSTGRES_TENANTS="$("${COMPOSE[@]}" exec -T postgres psql \
  -U platform -d platform -tAc 'SELECT count(*) FROM public.tenants')"
CLICKHOUSE_EVENTS="$("${COMPOSE[@]}" exec -T clickhouse clickhouse-client \
  --user platform --password "$RESTORE_PASSWORD" \
  --query 'SELECT count() FROM sec.events')"
POSTGRES_TENANTS="${POSTGRES_TENANTS//[[:space:]]/}"
CLICKHOUSE_EVENTS="${CLICKHOUSE_EVENTS//[[:space:]]/}"
ELAPSED_SECONDS="$(( $(date +%s) - STARTED_AT ))"

printf 'Restore drill passed for %s snapshot %s\n' "$ENVIRONMENT" "$SNAPSHOT"
printf 'PostgreSQL tenants restored: %s\n' "$POSTGRES_TENANTS"
printf 'ClickHouse events restored: %s\n' "$CLICKHOUSE_EVENTS"
printf 'Elapsed seconds: %s\n' "$ELAPSED_SECONDS"
