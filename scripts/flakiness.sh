#!/usr/bin/env bash
# Run the full test suite repeatedly to detect flaky tests.
#
# Usage: scripts/flakiness.sh [runs] [workers]
#   runs     number of identical suite runs (default: 10)
#   workers  pytest-xdist workers per run (default: 4)
#
# The app must already be running (./scripts/start_app.sh). Each run writes its
# pytest output to a separate log; a summary.tsv is written alongside the logs.
# The script exits non-zero if any run fails and never retries or restarts the
# app to hide a failure.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUNS="${1:-10}"
WORKERS="${2:-4}"

case "$RUNS" in ''|*[!0-9]*) echo "ERROR: runs must be a positive integer." >&2; exit 2 ;; esac
case "$WORKERS" in ''|*[!0-9]*) echo "ERROR: workers must be a positive integer." >&2; exit 2 ;; esac
[ "$RUNS" -ge 1 ] || { echo "ERROR: runs must be >= 1." >&2; exit 2; }
[ "$WORKERS" -ge 1 ] || { echo "ERROR: workers must be >= 1." >&2; exit 2; }

OUT_DIR="${FLAKINESS_OUTPUT_DIR:-$ROOT_DIR/test-results/flakiness-$(date +%Y%m%d-%H%M%S)}"
mkdir -p "$OUT_DIR"
SUMMARY="$OUT_DIR/summary.tsv"
printf 'run\tworkers\tstatus\tduration_s\tlog\n' > "$SUMMARY"

failures=0
for run in $(seq 1 "$RUNS"); do
  log="$OUT_DIR/run-$(printf '%02d' "$run").log"
  start="$(date +%s.%N)"
  if "$ROOT_DIR/scripts/run_tests.sh" -q -n "$WORKERS" >"$log" 2>&1; then
    status="passed"
  else
    status="failed"
    failures=$((failures + 1))
  fi
  end="$(date +%s.%N)"
  duration="$(awk -v s="$start" -v e="$end" 'BEGIN { printf "%.2f", e - s }')"
  printf '%d\t%d\t%s\t%s\t%s\n' "$run" "$WORKERS" "$status" "$duration" "$log" >> "$SUMMARY"
  printf 'Run %02d/%02d: %-6s %7ss (workers=%s)\n' "$run" "$RUNS" "$status" "$duration" "$WORKERS"
done

awk -F'\t' '
  NR > 1 {
    n++
    if ($3 == "passed") passed++; else failed++
    total += $4
    if (min == "" || $4 < min) min = $4
    if ($4 > max) max = $4
  }
  END {
    printf "Summary: %d runs, %d passed, %d failed, total %.2fs, avg %.2fs, min %.2fs, max %.2fs\n",
      n, passed, failed, total, total / n, min, max
  }
' "$SUMMARY"
echo "Summary file: $SUMMARY"

if [ "$failures" -gt 0 ]; then
  echo "ERROR: $failures of $RUNS runs failed." >&2
  exit 1
fi
