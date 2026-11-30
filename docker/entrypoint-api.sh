#!/bin/sh
set -eu

echo "[maep-api] waiting for database…"
python3 - <<'PY'
import os, time, sys
import psycopg

url = os.environ.get("DATABASE_URL", "")
# psycopg wants postgresql:// not postgresql+psycopg://
dsn = url.replace("postgresql+psycopg://", "postgresql://", 1)
deadline = time.time() + int(os.environ.get("DB_WAIT_SECONDS", "60"))
last = None
while time.time() < deadline:
    try:
        with psycopg.connect(dsn, connect_timeout=3) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        print("[maep-api] database is ready")
        sys.exit(0)
    except Exception as exc:  # noqa: BLE001
        last = exc
        time.sleep(2)
print(f"[maep-api] database not ready: {last}", file=sys.stderr)
sys.exit(1)
PY

echo "[maep-api] running alembic migrations…"
alembic upgrade head

echo "[maep-api] starting uvicorn on ${APP_HOST:-0.0.0.0}:${APP_PORT:-8741}"
exec uvicorn backend.api.main:app \
  --host "${APP_HOST:-0.0.0.0}" \
  --port "${APP_PORT:-8741}" \
  --proxy-headers \
  --forwarded-allow-ips="*"
