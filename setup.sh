#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

echo "==> Setting up Movie Watchlist API..."

# 1. Install Python dependencies
if command -v uv >/dev/null 2>&1; then
  echo "==> Installing dependencies with uv..."
  uv sync --extra test
else
  echo "==> uv not found; creating virtual environment with python3..."
  python3 -m venv .venv
  # shellcheck disable=SC1091
  source .venv/bin/activate
  pip install --upgrade pip
  pip install -r requirements.txt
fi

# 2. Generate .env automatically with working local Postgres/Redis defaults
generate_secret() {
  if command -v openssl >/dev/null 2>&1; then
    openssl rand -hex 32
  else
    python3 -c "import secrets; print(secrets.token_hex(32))"
  fi
}

if [ ! -f .env ]; then
  echo "==> Generating .env with local Postgres/Redis defaults..."
  SECRET_KEY="$(generate_secret)"
  cat > .env <<EOF
DATABASE_HOSTNAME=localhost
DATABASE_PORT=5433
DATABASE_PASSWORD=postgres
DATABASE_NAME=watchlist
DATABASE_USERNAME=postgres
SECRET_KEY=${SECRET_KEY}
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
REDIS_HOSTNAME=localhost
REDIS_PORT=6379
CORS_ORIGINS=http://localhost:8000
OMDB_API_KEY=
EOF
else
  echo "==> .env already exists; ensuring local Postgres/Redis defaults are set..."
  ensure_var() {
    local key="$1" value="$2"
    if ! grep -q "^${key}=" .env; then
      printf '%s=%s\n' "$key" "$value" >> .env
    fi
  }
  ensure_var DATABASE_HOSTNAME "localhost"
  ensure_var DATABASE_PORT "5433"
  ensure_var DATABASE_PASSWORD "postgres"
  ensure_var DATABASE_NAME "watchlist"
  ensure_var DATABASE_USERNAME "postgres"
  ensure_var SECRET_KEY "$(generate_secret)"
  ensure_var ALGORITHM "HS256"
  ensure_var ACCESS_TOKEN_EXPIRE_MINUTES "60"
  ensure_var REDIS_HOSTNAME "localhost"
  ensure_var REDIS_PORT "6379"
  ensure_var CORS_ORIGINS "http://localhost:8000"
  ensure_var OMDB_API_KEY ""
fi

# Load .env so docker compose uses the exact same DB name/password
set -a
# shellcheck disable=SC1091
source .env
set +a

# 3. Start PostgreSQL & Redis via Docker Compose
if command -v docker >/dev/null 2>&1; then
  echo "==> Starting PostgreSQL and Redis containers..."
  docker compose -f docker-compose_prod.yml up -d postgres redis

  echo "==> Waiting for PostgreSQL to be ready..."
  for i in $(seq 1 30); do
    if docker compose -f docker-compose_prod.yml exec -T postgres pg_isready -U "${DATABASE_USERNAME:-postgres}" -d "${DATABASE_NAME:-watchlist}" >/dev/null 2>&1; then
      echo "    PostgreSQL is ready!"
      break
    fi
    if [ "$i" -eq 30 ]; then
      echo "Warning: PostgreSQL did not become ready in time." >&2
    fi
    sleep 1
  done
else
  echo "Warning: docker not found — make sure PostgreSQL and Redis are running manually." >&2
fi

chmod +x entrypoint.sh run.sh setup.sh 2>/dev/null || true

echo ""
echo "==> Setup complete! No manual Postgres/Redis config needed."
if [ -z "${OMDB_API_KEY:-}" ]; then
  echo "    Optional: add your OMDb API key (https://www.omdbapi.com/apikey.aspx) to OMDB_API_KEY in .env to enable /movies/search."
fi
echo "    Start the app with: ./run.sh (or ./run.sh --prod)"
