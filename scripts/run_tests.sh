#!/usr/bin/env bash
# Run the pytest suite with the project virtualenv.
# Clears PYTHONPATH so unrelated system packages (e.g. ROS on a dev machine)
# cannot leak into the test run; pytest.ini adds the repo root to sys.path.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTEST="$ROOT_DIR/.venv/bin/pytest"

if [ ! -x "$PYTEST" ]; then
  echo "ERROR: virtualenv not found. Run:" >&2
  echo "  python3 -m venv .venv && .venv/bin/pip install -r requirements.txt" >&2
  exit 1
fi

cd "$ROOT_DIR"
exec env -u PYTHONPATH "$PYTEST" "$@"
