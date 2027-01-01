#!/usr/bin/env bash
# Measure full-suite wall time with 1 and 4 pytest-xdist workers.
#
# Usage: scripts/worker_timings.sh [repeats]
#   repeats  number of rounds per worker count (default: 2)
#
# Worker order alternates each round (1 worker first in odd rounds, 4 workers
# first in even rounds) to reduce ordering/warm-cache bias. The app must already
# be running (./scripts/start_app.sh). Exits non-zero if any run fails.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPEATS="${1:-2}"

case "$REPEATS" in ''|*[!0-9]*) echo "ERROR: repeats must be a positive integer." >&2; exit 2 ;; esac
[ "$REPEATS" -ge 1 ] || { echo "ERROR: repeats must be >= 1." >&2; exit 2; }

OUT_DIR="${WORKER_TIMINGS_OUTPUT_DIR:-$ROOT_DIR/test-results/worker-timings-$(date +%Y%m%d-%H%M%S)}"
mkdir -p "$OUT_DIR"
SUMMARY="$OUT_DIR/summary.tsv"
printf 'round\tworkers\tstatus\tduration_s\tlog\n' > "$SUMMARY"

failures=0
for round in $(seq 1 "$REPEATS"); do
  if [ $((round % 2)) -eq 1 ]; then
    order=(1 4)
  else
    order=(4 1)
  fi
  for workers in "${order[@]}"; do
    log="$OUT_DIR/round-$(printf '%02d' "$round")-workers-${workers}.log"
    start="$(date +%s.%N)"
    if "$ROOT_DIR/scripts/run_tests.sh" -q -n "$workers" >"$log" 2>&1; then
      status="passed"
    else
      status="failed"
      failures=$((failures + 1))
    fi
    end="$(date +%s.%N)"
    duration="$(awk -v s="$start" -v e="$end" 'BEGIN { printf "%.2f", e - s }')"
    printf '%d\t%d\t%s\t%s\t%s\n' "$round" "$workers" "$status" "$duration" "$log" >> "$SUMMARY"
    printf 'Round %02d/%02d workers=%s: %-6s %7ss\n' "$round" "$REPEATS" "$workers" "$status" "$duration"
  done
done

awk -F'\t' '
  NR > 1 {
    w = $2
    seen[w] = 1
    runs[w]++
    if ($3 == "passed") passed[w]++; else failed[w]++
    total[w] += $4
    if (min[w] == "" || $4 < min[w]) min[w] = $4
    if ($4 > max[w]) max[w] = $4
  }
  END {
    printf "Worker summary:\n"
    split("1 4", order, " ")
    for (i = 1; i <= 2; i++) {
      w = order[i]
      if (w in seen) {
        printf "  workers=%s runs=%d passed=%d failed=%d avg=%.2fs min=%.2fs max=%.2fs\n",
          w, runs[w], passed[w], failed[w], total[w] / runs[w], min[w], max[w]
      }
    }
  }
' "$SUMMARY"
echo "Summary file: $SUMMARY"

if [ "$failures" -gt 0 ]; then
  echo "ERROR: $failures timing runs failed." >&2
  exit 1
fi
