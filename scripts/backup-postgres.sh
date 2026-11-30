#!/usr/bin/env bash
# Backup PostgreSQL for MAEP (Docker Compose or direct pg_dump).
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE_FILE="${COMPOSE_FILE:-$ROOT_DIR/docker/docker-compose.yml}"
BACKUP_DIR="${BACKUP_DIR:-$ROOT_DIR/backups}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_FILE="${BACKUP_DIR}/maep_${STAMP}.sql.gz"

mkdir -p "$BACKUP_DIR"

if [[ -f "$ROOT_DIR/.env" ]]; then
  # shellcheck disable=SC1091
  set -a
  # Prefer exporting only needed vars; ignore comments
  # shellcheck disable=SC1090
  source <(grep -E '^(POSTGRES_|DATABASE_URL=)' "$ROOT_DIR/.env" | sed 's/\r$//' || true)
  set +a
fi

POSTGRES_USER="${POSTGRES_USER:-maep}"
POSTGRES_DB="${POSTGRES_DB:-maep}"

echo "[backup] writing $OUT_FILE"

if command -v docker >/dev/null 2>&1 && docker compose -f "$COMPOSE_FILE" ps --status running 2>/dev/null | grep -q maep-postgres; then
  docker compose -f "$COMPOSE_FILE" --env-file "$ROOT_DIR/.env" exec -T postgres \
    pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --no-owner --no-acl \
    | gzip -c >"$OUT_FILE"
elif command -v pg_dump >/dev/null 2>&1; then
  HOST="${POSTGRES_HOST:-127.0.0.1}"
  PORT="${POSTGRES_PORT:-5432}"
  PGPASSWORD="${POSTGRES_PASSWORD:-}" pg_dump \
    -h "$HOST" -p "$PORT" -U "$POSTGRES_USER" -d "$POSTGRES_DB" \
    --no-owner --no-acl \
    | gzip -c >"$OUT_FILE"
else
  echo "[backup] neither docker compose postgres nor pg_dump is available" >&2
  exit 1
fi

# Keep last 14 dumps by default
KEEP="${BACKUP_KEEP:-14}"
ls -1t "$BACKUP_DIR"/maep_*.sql.gz 2>/dev/null | tail -n +"$((KEEP + 1))" | xargs -r rm -f

echo "[backup] done ($(du -h "$OUT_FILE" | awk '{print $1}'))"
echo "$OUT_FILE"
