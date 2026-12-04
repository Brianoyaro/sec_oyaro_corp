#!/usr/bin/env bash
set -Eeuo pipefail

ENVIRONMENT="${1:-}"
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BASE_DIR="/opt/sec-oyaro"

case "$ENVIRONMENT" in
  local)
    cd "$ROOT_DIR"
    COMPOSE=(docker compose -f "${ROOT_DIR}/docker-compose.yml")
    MIGRATION_DIR="${ROOT_DIR}/docs/migrations"
    ;;
  staging|production)
    ENV_DIR="${BASE_DIR}/${ENVIRONMENT}"
    ENCRYPTED_ENV_FILE="${ENV_DIR}/.env.enc"
    COMPOSE_FILE="${BASE_DIR}/docker-compose.production.yml"
    source "${BASE_DIR}/sops-env.sh"

    for file in "$ENCRYPTED_ENV_FILE" "$COMPOSE_FILE" \
      "${BASE_DIR}/schema_postgres.sql" "${BASE_DIR}/schema_clickhouse.sql"; do
      if [[ ! -f "$file" ]]; then
        echo "Required migration file not found: $file" >&2
        exit 1
      fi
    done

    decrypt_environment "$ENV_DIR"
    ENV_FILE="$DECRYPTED_ENV_FILE"
    trap cleanup_decrypted_environment EXIT

    COMPOSE=(
      docker compose
      --project-name "sec-oyaro-${ENVIRONMENT}"
      --env-file "$ENV_FILE"
      -f "$COMPOSE_FILE"
    )
    MIGRATION_DIR="${BASE_DIR}/migrations"
    ;;
  *)
    echo "Usage: $0 <local|staging|production>" >&2
    exit 2
    ;;
esac

if ! compgen -G "${MIGRATION_DIR}/*.sql" >/dev/null; then
  echo "No PostgreSQL migrations found in ${MIGRATION_DIR}." >&2
  exit 1
fi

run_postgres_migration() {
  local applied existing_tables

  "${COMPOSE[@]}" exec -T postgres psql \
    -X -v ON_ERROR_STOP=1 -U platform -d platform \
    -c "CREATE TABLE IF NOT EXISTS public.schema_migrations (
          version text PRIMARY KEY,
          applied_at timestamptz NOT NULL DEFAULT now()
        )"

  applied="$("${COMPOSE[@]}" exec -T postgres psql \
    -X -U platform -d platform -tAc \
    "SELECT CASE WHEN EXISTS (
       SELECT 1 FROM public.schema_migrations
       WHERE version = '001_documented_schema'
     ) THEN 1 ELSE 0 END")"
  applied="${applied//[[:space:]]/}"

  if [[ "$applied" != "1" ]]; then
    existing_tables="$("${COMPOSE[@]}" exec -T postgres psql \
      -X -U platform -d platform -tAc \
      "SELECT count(*) FROM pg_tables
       WHERE schemaname = 'public' AND tablename <> 'schema_migrations'")"
    existing_tables="${existing_tables//[[:space:]]/}"

    if [[ "$existing_tables" != "0" ]]; then
      echo "PostgreSQL has unversioned tables; refusing to apply the baseline over existing data." >&2
      echo "Back up and reconcile this database before recording or applying the schema migration." >&2
      return 1
    fi

    {
      printf '\\i /migrations/schema_postgres.sql\n'
      printf "INSERT INTO public.schema_migrations (version) VALUES ('001_documented_schema');\n"
    } | "${COMPOSE[@]}" exec -T postgres psql \
      -X -v ON_ERROR_STOP=1 --single-transaction -U platform -d platform

    echo "PostgreSQL baseline migration applied."
  else
    echo "PostgreSQL baseline migration already applied."
  fi

  local migration migration_file version
  for migration in "${MIGRATION_DIR}"/*.sql; do
    [[ -f "$migration" ]] || continue
    migration_file="$(basename "$migration")"
    version="${migration_file%.sql}"
    if [[ ! "$version" =~ ^[0-9]{3}_[a-z0-9_]+$ ]]; then
      echo "Invalid PostgreSQL migration filename: $migration" >&2
      return 1
    fi

    applied="$("${COMPOSE[@]}" exec -T postgres psql \
      -X -U platform -d platform -tAc \
      "SELECT CASE WHEN EXISTS (
         SELECT 1 FROM public.schema_migrations WHERE version = '${version}'
       ) THEN 1 ELSE 0 END")"
    applied="${applied//[[:space:]]/}"
    if [[ "$applied" == "1" ]]; then
      echo "PostgreSQL migration ${version} already applied."
      continue
    fi

    {
      printf '\\i /migrations/sql/%s\n' "$migration_file"
      printf "INSERT INTO public.schema_migrations (version) VALUES ('%s');\n" "$version"
    } | "${COMPOSE[@]}" exec -T postgres psql \
      -X -v ON_ERROR_STOP=1 --single-transaction -U platform -d platform
    echo "PostgreSQL migration ${version} applied."
  done
}

run_clickhouse_migration() {
  "${COMPOSE[@]}" exec -T clickhouse sh -ec \
    'clickhouse-client --user "$CLICKHOUSE_USER" --password "$CLICKHOUSE_PASSWORD" \
      --multiquery < /migrations/schema_clickhouse.sql'

  "${COMPOSE[@]}" exec -T clickhouse sh -ec \
    'clickhouse-client --user "$CLICKHOUSE_USER" --password "$CLICKHOUSE_PASSWORD" \
      --query "CREATE VIEW IF NOT EXISTS platform.events AS
        SELECT toString(tenant_id) AS tenant_id,
               event_action AS event_name,
               ts AS event_time
        FROM sec.events"'

  echo "ClickHouse schema applied."
}

run_postgres_migration
run_clickhouse_migration
