#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

MODE="dev"
MIGRATE=true

for arg in "$@"; do
  case "$arg" in
    --prod) MODE="prod" ;;
    --no-migrate) MIGRATE=false ;;
    -h|--help)
      echo "Usage: ./run.sh [--prod] [--no-migrate]"
      echo "  --prod        Run in production mode (no reload, binds 0.0.0.0)"
      echo "  --no-migrate  Skip 'alembic upgrade head'"
      echo "Env overrides: HOST, PORT, WORKERS"
      exit 0
      ;;
    *)
      echo "Unknown option: $arg" >&2
      exit 1
      ;;
  esac
done

if [ ! -f .env ]; then
  echo "Error: .env not found. Run ./setup.sh first and configure your .env." >&2
  exit 1
fi

set -a
# shellcheck disable=SC1091
source .env
set +a

if [ -d .venv ]; then
  # shellcheck disable=SC1091
  source .venv/bin/activate
  RUN_PREFIX=()
elif command -v uv >/dev/null 2>&1; then
  RUN_PREFIX=(uv run)
else
  echo "Error: No .venv or uv found. Run ./setup.sh first." >&2
  exit 1
fi

if [ "$MIGRATE" = true ]; then
  echo "==> Running database migrations..."
  ${RUN_PREFIX[@]+"${RUN_PREFIX[@]}"} alembic upgrade head
fi

if [ "$MODE" = "prod" ]; then
  HOST="${HOST:-0.0.0.0}"
  PORT="${PORT:-8000}"
  WORKERS="${WORKERS:-4}"
  echo "==> Starting Movie Watchlist API in production mode on ${HOST}:${PORT}..."
  if command -v gunicorn >/dev/null 2>&1 || [ "${#RUN_PREFIX[@]}" -gt 0 ]; then
    exec ${RUN_PREFIX[@]+"${RUN_PREFIX[@]}"} gunicorn app.main:app \
      --bind "${HOST}:${PORT}" \
      --worker-class uvicorn.workers.UvicornWorker \
      --workers "$WORKERS"
  else
    exec ${RUN_PREFIX[@]+"${RUN_PREFIX[@]}"} uvicorn app.main:app --host "$HOST" --port "$PORT"
  fi
else
  HOST="${HOST:-127.0.0.1}"
  PORT="${PORT:-8000}"
  echo "==> Starting Movie Watchlist API in dev mode on http://${HOST}:${PORT}..."
  exec ${RUN_PREFIX[@]+"${RUN_PREFIX[@]}"} uvicorn app.main:app --reload --host "$HOST" --port "$PORT"
fi
