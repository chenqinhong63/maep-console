#!/usr/bin/env bash
# Linux cloud / server deploy helper for MAEP Compose stack.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE_FILE="$ROOT_DIR/docker/docker-compose.yml"
ENV_FILE="$ROOT_DIR/.env"

cd "$ROOT_DIR"

if ! command -v docker >/dev/null 2>&1; then
  echo "[deploy] docker not found. Install Docker Engine + Compose plugin first." >&2
  exit 1
fi

if [[ ! -f "$ENV_FILE" ]]; then
  cp "$ROOT_DIR/.env.example" "$ENV_FILE"
  echo "[deploy] created .env from .env.example — edit secrets before production use."
fi

# Basic production guardrails
if grep -q 'change-me-to-a-long-random-string\|dev-only-change-me' "$ENV_FILE"; then
  echo "[deploy] WARNING: APP_SECRET_KEY still looks like a placeholder." >&2
fi
if grep -q 'change-me-postgres-password\|maep_dev_password' "$ENV_FILE"; then
  echo "[deploy] WARNING: POSTGRES_PASSWORD still looks like a development default." >&2
fi

mkdir -p "$ROOT_DIR/backups"

echo "[deploy] building and starting stack…"
docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" up -d --build

echo "[deploy] waiting for API health…"
for _ in $(seq 1 60); do
  if curl -fsS "http://127.0.0.1:${APP_PORT:-8741}/health" >/dev/null 2>&1; then
    echo "[deploy] API healthy"
    break
  fi
  sleep 2
done

echo "[deploy] services:"
docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" ps

echo
echo "Web:  http://127.0.0.1:${FRONTEND_PORT:-3847}/login"
echo "API:  http://127.0.0.1:${APP_PORT:-8741}/docs"
echo "Backup: ./scripts/backup-postgres.sh"
