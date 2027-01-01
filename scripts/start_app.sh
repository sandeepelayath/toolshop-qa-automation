#!/usr/bin/env bash
# Start the Practice Software Testing app under test at a pinned commit.
#
# The application is cloned OUTSIDE this repository at run time and is never
# copied into or committed to this repo (its licence forbids redistribution).
#
# Environment overrides:
#   PST_APP_DIR       where to clone/run the app (default: ../practice-software-testing)
#   PST_SPRINT        sprint image version (default: sprint5)
#   PST_DB_HOST_PORT  host port mapped to MariaDB (default: 3307)
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP_DIR="${PST_APP_DIR:-$ROOT_DIR/../practice-software-testing}"
APP_REPO="${PST_APP_REPO:-https://github.com/testsmith-io/practice-software-testing.git}"
APP_COMMIT="ad841089801f45233bc37338763f497362388e9c"
SPRINT="${PST_SPRINT:-sprint5}"
DB_HOST_PORT="${PST_DB_HOST_PORT:-3307}"
API_URL="${PST_API_BASE_URL:-http://localhost:8091}"
UI_URL="${PST_UI_BASE_URL:-http://localhost:4200}"

for required in git docker curl; do
  command -v "$required" >/dev/null 2>&1 || { echo "ERROR: '$required' is required but not installed." >&2; exit 1; }
done
docker info >/dev/null 2>&1 || { echo "ERROR: Docker daemon is not running." >&2; exit 1; }

echo "==> Preparing app under test at pinned commit $APP_COMMIT"
if [ ! -d "$APP_DIR/.git" ]; then
  mkdir -p "$(dirname "$APP_DIR")"
  git clone --quiet "$APP_REPO" "$APP_DIR"
fi

if ! git -C "$APP_DIR" cat-file -e "${APP_COMMIT}^{commit}" 2>/dev/null; then
  git -C "$APP_DIR" fetch --quiet origin "$APP_COMMIT"
fi
git -C "$APP_DIR" checkout --quiet --detach "$APP_COMMIT"

# The app reads SPRINT from its own .env file.
printf 'SPRINT=%s\n' "$SPRINT" > "$APP_DIR/.env"

# Local-only compose override (untracked in the app clone):
#  - MariaDB is published on 3307 to avoid clashing with a host MySQL on 3306.
#  - The published web/cron images are arm64-only; build equivalent amd64
#    images from the same pinned source commit's _docker directory.
cat > "$APP_DIR/docker-compose.local.yml" <<EOF
services:
  mariadb:
    ports: !override
      - "${DB_HOST_PORT}:3306"
  web:
    image: local/practice-software-testing-web:local
    build:
      context: ./_docker
      dockerfile: web.docker
  cron:
    image: local/practice-software-testing-cron:local
    build:
      context: ./_docker/cron
      dockerfile: Dockerfile
EOF

export DISABLE_LOGGING="${DISABLE_LOGGING:-false}"
cd "$APP_DIR"
compose() {
  docker compose -f docker-compose.prod.yml -f docker-compose.local.yml "$@"
}

echo "==> Starting database and API containers"
# Start only MariaDB and the API first so the cron scheduler cannot run
# scheduled jobs while the database is being migrated and seeded.
compose up -d --build --pull missing mariadb laravel-api

echo "==> Waiting for MariaDB"
db_ready=0
for _ in $(seq 1 60); do
  if compose exec -T mariadb sh -c 'mysqladmin ping -h 127.0.0.1 -uroot -proot --silent' >/dev/null 2>&1; then
    db_ready=1
    break
  fi
  sleep 2
done
[ "$db_ready" -eq 1 ] || { echo "ERROR: MariaDB did not become ready." >&2; exit 1; }

echo "==> Running migrations and seeders"
compose exec -T laravel-api php artisan migrate:fresh --seed >/dev/null

# migrate:fresh does not clear the file cache in the shared laravel-app-code
# volume; stale cached brand/category IDs would not match the freshly seeded
# product IDs.
echo "==> Clearing application cache"
compose exec -T laravel-api php artisan cache:clear >/dev/null

echo "==> Starting remaining containers (pulling missing images, building local web/cron)"
compose up -d --build --pull missing

echo "==> Waiting for API and UI"
for _ in $(seq 1 90); do
  if curl -fsS -m 3 "$API_URL/status" >/dev/null 2>&1 \
    && curl -fsS -m 3 -o /dev/null "$UI_URL/" \
    && curl -fsS -m 3 -o /dev/null "$API_URL/products?page=1"; then
    echo "App is ready:"
    echo "  UI:      $UI_URL"
    echo "  API:     $API_URL"
    echo "  Swagger: $API_URL/api/documentation"
    echo "  DB:      ${PST_DB_HOST:-127.0.0.1}:${DB_HOST_PORT} (user/${PST_DB_PASSWORD:-root}, database toolshop)"
    exit 0
  fi
  sleep 2
done

echo "ERROR: App did not become ready in time. Check 'docker compose -f docker-compose.prod.yml ps' in $APP_DIR." >&2
exit 1
