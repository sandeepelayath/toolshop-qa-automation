# Toolshop QA Automation

UI, API and database test framework for [Practice Software Testing](https://practicesoftwaretesting.com) (Toolshop).

> **AI agent disclosure:** This project was built by an AI agent (OpenCode) under Sandeep Elayath's direction. Each milestone is submitted as a pull request for owner review and merge; the owner's actual review and changes are recorded in the PR history.

## Current status

- **A1 — framework skeleton (merged):** one-command app startup at a pinned app commit, config-driven clients/page objects, and one smoke test per layer (API, database, UI).
- **A2 — test plan (merged):** 32 prioritized cases across login, product search/filtering, cart and checkout — see [docs/test-plan.md](docs/test-plan.md).
- **A3 — API and DB tests (merged):** 18 new API/DB tests (20 total with A1 smoke) covering login, search/filtering, cart and guest/authenticated checkout, including database persistence checks.
- **A4 — UI tests (merged):** 11 new Playwright tests (12 total with A1 smoke) with page objects for login, search/filter/sort, cart and guest COD checkout; each proven able to fail — see [docs/ui-failure-proofs.md](docs/ui-failure-proofs.md).
- **A5 — CI and Allure (merged):** GitHub Actions workflow on pull requests and `main`; runs all 32 tests against the pinned app, uploads Allure results/report and failure artifacts (traces, screenshots, videos, pytest and container logs) — see [docs/ci.md](docs/ci.md).
- **A6 — parallel runs and flakiness checks (merged):** CI runs the suite with 4 pytest-xdist workers; `scripts/flakiness.sh` runs the suite repeatedly and `scripts/worker_timings.sh` compares 1 vs 4 workers — see [docs/flakiness.md](docs/flakiness.md).
- **A7 — buggy variant and defect filing (PR open):** ran the suite against `sprint5-with-bugs` (17 failed, 11 passed, 4 errors — triaged as structural/seed differences), reproduced in-scope defects manually and filed 16 issues (#8–#23), including 3 earlier normal-version candidates — see [docs/defects.md](docs/defects.md).

## Prerequisites

- Python 3.12+
- Git
- Docker with Docker Compose v2 (daemon running)
- A browser for Playwright (installed by `playwright install chromium`)

## Quick start

```bash
# 1. Start the app under test (clones it outside this repo at a pinned commit)
./scripts/start_app.sh

# 2. Create the Python environment and install pinned dependencies
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/playwright install chromium

# 3. Run the smoke tests
./scripts/run_tests.sh -v
```

`scripts/run_tests.sh` is a thin wrapper around `.venv/bin/pytest` that clears any inherited `PYTHONPATH` (on the development machine, ROS packages are on `PYTHONPATH` and otherwise leak into pytest's plugin loading). On a clean shell `.venv/bin/pytest -v` works identically.

The start script prints the URLs it verified:

| Service | URL |
|---|---|
| UI | http://localhost:4200 |
| REST API | http://localhost:8091 |
| Swagger UI | http://localhost:8091/api/documentation |
| MariaDB (host mapping) | `127.0.0.1:3307` (user `user`, password `root`, database `toolshop`) |

Stop the app with `./scripts/stop_app.sh`.

## Layout

```
config/           environment-driven settings (URLs, DB, seeded accounts)
clients/          HTTP API client
db/               PyMySQL database client
pages/            Playwright page objects (data-test selectors)
tests/api/        API tests
tests/ui/         browser tests (pytest-playwright)
tests/db/         database tests
scripts/          app lifecycle scripts (clone/start/seed/stop)
docs/             environment record and working notes
.github/workflows/ CI workflows (added in milestone A5)
```

## Configuration

Defaults match `scripts/start_app.sh`; override with environment variables:

| Variable | Default |
|---|---|
| `PST_UI_BASE_URL` | `http://localhost:4200` |
| `PST_API_BASE_URL` | `http://localhost:8091` |
| `PST_DB_HOST` / `PST_DB_PORT` | `127.0.0.1` / `3307` |
| `PST_DB_USER` / `PST_DB_PASSWORD` / `PST_DB_NAME` | `user` / `root` / `toolshop` |
| `PST_CUSTOMER_EMAIL` / `PST_CUSTOMER_PASSWORD` | seeded demo customer |
| `PST_APP_DIR` | `../practice-software-testing` |
| `PST_SPRINT` | `sprint5` |

## App under test and licence

Practice Software Testing is cloned at run time at a pinned commit (recorded in `docs/environment.md`) and is **not** part of this repository. Its licence permits private, internal, non-commercial use only and forbids redistribution, so its source, patches and tests must never be committed here.
