#!/usr/bin/env bash
# Restore a MAEP PostgreSQL dump created by scripts/backup-postgres.sh
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE_FILE="${COMPOSE_FILE:-$ROOT_DIR/docker/docker-compose.yml}"

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <backup.sql.gz>" >&2
  exit 1
fi

DUMP="$1"
if [[ ! -f "$DUMP" ]]; then
  echo "[restore] file not found: $DUMP" >&2
  exit 1
fi

if [[ -f "$ROOT_DIR/.env" ]]; then
  # shellcheck disable=SC1090
  set -a
  source <(grep -E '^(POSTGRES_|DATABASE_URL=)' "$ROOT_DIR/.env" | sed 's/\r$//' || true)
  set +a
fi

POSTGRES_USER="${POSTGRES_USER:-maep}"
POSTGRES_DB="${POSTGRES_DB:-maep}"

echo "[restore] WARNING: this will DROP and recreate schema public in database '$POSTGRES_DB'"
read -r -p "Type YES to continue: " CONFIRM
if [[ "$CONFIRM" != "YES" ]]; then
  echo "[restore] aborted"
  exit 1
fi

SQL_RESET="DROP SCHEMA public CASCADE; CREATE SCHEMA public; GRANT ALL ON SCHEMA public TO \"$POSTGRES_USER\";"

if command -v docker >/dev/null 2>&1 && docker compose -f "$COMPOSE_FILE" ps --status running 2>/dev/null | grep -q maep-postgres; then
  docker compose -f "$COMPOSE_FILE" --env-file "$ROOT_DIR/.env" exec -T postgres \
    psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -c "$SQL_RESET"
  gunzip -c "$DUMP" | docker compose -f "$COMPOSE_FILE" --env-file "$ROOT_DIR/.env" exec -T postgres \
    psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1
elif command -v psql >/dev/null 2>&1; then
  HOST="${POSTGRES_HOST:-127.0.0.1}"
  PORT="${POSTGRES_PORT:-5432}"
  export PGPASSWORD="${POSTGRES_PASSWORD:-}"
  psql -h "$HOST" -p "$PORT" -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -c "$SQL_RESET"
  gunzip -c "$DUMP" | psql -h "$HOST" -p "$PORT" -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1
else
  echo "[restore] neither docker compose postgres nor psql is available" >&2
  exit 1
fi

echo "[restore] completed from $DUMP"
echo "[restore] restart API so Alembic/checkpointer reconnect: docker compose -f docker/docker-compose.yml restart api"
