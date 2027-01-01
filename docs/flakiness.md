# Parallel runs and flakiness checks (Milestone A6)

## Tools

- [`scripts/flakiness.sh`](../scripts/flakiness.sh) — runs the full suite N times
  (default **10** runs, **4** xdist workers), saves each run's pytest log and a
  `summary.tsv`, prints min/avg/max duration, and exits non-zero if any run fails.
  It does not retry, restart the app, or change assertions between runs.
- [`scripts/worker_timings.sh`](../scripts/worker_timings.sh) — times the full suite
  with **1** and **4** workers. Default is 2 rounds per worker count with alternating
  order (1 then 4 in odd rounds, 4 then 1 in even rounds) to reduce warm-cache bias.
  Each run's log and `summary.tsv` are saved; any failure makes the script exit non-zero.

Both scripts require the app to be running (`./scripts/start_app.sh`) and use
`scripts/run_tests.sh`, so they run the same suite as CI. Results are written under
`test-results/` (gitignored) unless an output directory environment variable is set.

```bash
# 10 identical runs with 4 workers (defaults)
./scripts/flakiness.sh

# 1 vs 4 workers, 2 alternating rounds each (defaults)
./scripts/worker_timings.sh

# Examples of overrides
./scripts/flakiness.sh 10 1
FLAKINESS_OUTPUT_DIR=/tmp/flake ./scripts/flakiness.sh
```

CI (`.github/workflows/ci.yml`) runs the suite with `-n 4`.

## Measured results

Environment: 2027-01-01, Linux x86_64, 16 logical CPUs, 7.6 GiB RAM, Python
3.12.3, pytest 9.2.0, pytest-xdist 3.9.0, Playwright 1.66.1, app commit
`ad841089801f45233bc37338763f497362388e9c` (`sprint5`), API image digest
`sha256:881cb7ecd76477994728648c0c16f6e9d2beed0f0217734843a32a7bb92553f0`.
The app was freshly seeded before the timing run; the flakiness run followed
immediately on the same app instance (no re-seed between runs).

### 10-run flakiness script (4 workers)

Command:

```bash
FLAKINESS_OUTPUT_DIR=/tmp/opencode/a6_flake2 ./scripts/flakiness.sh 10 4
```

| Run | Result | Wall time |
|---|---|---|
| 1 | passed | 12.17s |
| 2 | passed | 11.03s |
| 3 | passed | 12.35s |
| 4 | passed | 14.15s |
| 5 | passed | 12.58s |
| 6 | passed | 12.90s |
| 7 | passed | 12.07s |
| 8 | passed | 12.55s |
| 9 | passed | 13.05s |
| 10 | passed | 11.00s |

Summary: **10/10 passed**; total 123.85s, average 12.38s, min 11.00s, max
14.15s.

### 1 vs 4 worker timings

Command:

```bash
WORKER_TIMINGS_OUTPUT_DIR=/tmp/opencode/a6_timings2 ./scripts/worker_timings.sh
```

| Round | Workers | Result | Wall time |
|---|---|---|---|
| 1 | 1 | passed | 26.56s |
| 1 | 4 | passed | 11.79s |
| 2 | 4 | passed | 11.72s |
| 2 | 1 | passed | 28.23s |

Summary: **1 worker** 2/2 passed, average **27.39s** (min 26.56s, max 28.23s);
**4 workers** 2/2 passed, average **11.75s** (min 11.72s, max 11.79s). Parallel
speed-up is about **2.33×** on this machine for the full 32-test suite.

### Observed flake (reported, not hidden)

On the first attempt at the 1-vs-4 timing run, one 1-worker round failed at
`tests/ui/test_smoke_ui.py::test_customer_can_log_in_through_ui`: after
`goto("/auth/login", wait_until="networkidle")`, the `login-form` locator was not
visible within Playwright's 5s expect timeout (`1 failed, 31 passed`; 31.78s).
No screenshot/trace was enabled on that run. It did not reproduce in 10
consecutive 1-worker full-suite runs with tracing/screenshot enabled (10/10
passed) nor in 20 consecutive 4-worker runs (10/10 in each of two flakiness
runs), and the assertions/timeouts were left unchanged. Root cause was not
captured because that diagnostic run did not have trace/screenshot capture
enabled; the failure output above is quoted from the saved pytest log.

## Limitations

- Measurements are from one local machine and one app startup; they are wall-clock
  durations, not controlled benchmarks.
- The app is a fresh-seeded local Docker stack (`sprint5`) and the Angular UI runs
  through its development server (`ng serve`), which adds browser/compile overhead
  compared with a production build.
- The flakiness runs do not re-seed between runs, so they also exercise repeated use
  of the same app instance (each test creates its own users/carts/orders).
