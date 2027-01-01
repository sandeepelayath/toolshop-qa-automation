#!/usr/bin/env bash
# Stop the locally running app under test (data in the MariaDB container is discarded).
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP_DIR="${PST_APP_DIR:-$ROOT_DIR/../practice-software-testing}"

if [ ! -d "$APP_DIR" ]; then
  echo "App directory not found: $APP_DIR"
  exit 0
fi

export DISABLE_LOGGING="${DISABLE_LOGGING:-false}"
cd "$APP_DIR"
docker compose -f docker-compose.prod.yml -f docker-compose.local.yml down
