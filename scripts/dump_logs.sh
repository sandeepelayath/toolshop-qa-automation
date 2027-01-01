#!/usr/bin/env bash
# Write container status and logs from the app under test to a file for CI artifacts.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP_DIR="${PST_APP_DIR:-$ROOT_DIR/../practice-software-testing}"
OUT_FILE="${1:-app-container.log}"
case "$OUT_FILE" in
  /*) ;;
  *) OUT_FILE="$PWD/$OUT_FILE" ;;
esac

mkdir -p "$(dirname "$OUT_FILE")"

if [ ! -d "$APP_DIR" ]; then
  echo "App directory not found: $APP_DIR" > "$OUT_FILE"
  exit 0
fi

export DISABLE_LOGGING="${DISABLE_LOGGING:-false}"
cd "$APP_DIR"
{
  echo "== docker compose ps =="
  docker compose -f docker-compose.prod.yml -f docker-compose.local.yml ps 2>&1 || true
  echo
  echo "== laravel log =="
  docker compose -f docker-compose.prod.yml -f docker-compose.local.yml \
    exec -T laravel-api sh -c 'tail -n 300 storage/logs/laravel.log 2>/dev/null || echo "(no laravel.log)"' 2>&1 || true
  echo
  echo "== docker compose logs =="
  docker compose -f docker-compose.prod.yml -f docker-compose.local.yml logs --no-color 2>&1 || true
} > "$OUT_FILE"
