# Toolshop QA Automation

UI, API and database test framework for [Practice Software Testing](https://practicesoftwaretesting.com) (Toolshop), a practice e-commerce application.

The framework covers **login, product search/filtering, cart and checkout** across three layers (HTTP API, MariaDB, Playwright UI). It runs against a pinned version of the external app, in CI, and in parallel. It also includes a reproducible defect-filing exercise against the app's deliberately buggy `sprint5-with-bugs` variant.

> **AI agent disclosure:** This project was built by an AI agent (OpenCode) under Sandeep Elayath's direction. Each milestone was submitted as a pull request for owner review and merge; the owner reviewed and merged the PRs (see GitHub PR history for the actual review trail) and gave direction at the required check-in points. The owner did not hand-write the framework code.

## Architecture

```mermaid
flowchart LR
    subgraph Suite["pytest suite (32 tests)"]
        API["API tests (15)"]
        DB["DB tests (5)"]
        UI["UI tests (12)"]
    end

    subgraph Code["Framework code"]
        CFG["config/settings.py"]
        FACTORY["clients/data_factory.py"]
        APICLIENT["clients/api_client.py"]
        DBCLIENT["db/db_client.py"]
        PAGES["pages/ page objects"]
    end

    subgraph App["App under test — Docker, cloned outside this repo"]
        ANG["Angular UI :4200"]
        LAR["Laravel API :8091"]
        MAR[("MariaDB :3307")]
    end

    UI --> PAGES
    PAGES --> ANG
    PAGES --> APICLIENT
    API --> APICLIENT
    API --> FACTORY
    FACTORY --> APICLIENT
    DB --> DBCLIENT
    APICLIENT --> LAR
    ANG --> LAR
    LAR --> MAR
    DBCLIENT --> MAR
    CFG -.-> APICLIENT
    CFG -.-> DBCLIENT
    CFG -.-> PAGES
    CFG -.-> FACTORY
```

- **API tests** call the REST API through `clients/api_client.py`; shared helper code in `clients/data_factory.py` creates unique users, carts and checkouts.
- **DB tests** use `db/db_client.py` (PyMySQL) to verify rows written by the API (users, carts, invoices, payments, invoice items, products).
- **UI tests** use Playwright page objects in `pages/` with the app's `data-test` attributes (`pages/base_page.py` configures the test id attribute globally in `tests/conftest.py`).
- **Configuration** is environment-driven in `config/settings.py`; defaults match `scripts/start_app.sh`.
- **Every test creates or resolves its own data** (fresh throwaway users, carts, postcode lookups, in-stock products) and is safe to run alone, in any order and in parallel.

## Current status

| Milestone | Status | Summary |
|---|---|---|
| A1 — skeleton and smoke tests | merged (PR #1) | one-command startup at a pinned app commit; one smoke test per layer |
| A2 — test plan | merged (PR #2) | 32 prioritized cases across login, search/filtering, cart and checkout — [docs/test-plan.md](docs/test-plan.md) |
| A3 — API and DB tests | merged (PR #3) | 18 new API/DB tests (20 total) including checkout persistence checks |
| A4 — UI tests | merged (PR #4) | 11 new Playwright UI tests (12 total) with page objects; each mutation-proven able to fail — [docs/ui-failure-proofs.md](docs/ui-failure-proofs.md) |
| A5 — CI and Allure | merged (PR #5) | GitHub Actions on PRs/main, Allure report, traces/screenshots/videos/logs on failure; failing-branch proof — [docs/ci.md](docs/ci.md) |
| A6 — parallel runs and flakiness | merged (PR #7) | 4 xdist workers in CI; 10-run flakiness script; 1-vs-4-worker timings — [docs/flakiness.md](docs/flakiness.md) |
| A7 — buggy variant defects | merged (PR #24) | ran the suite against `sprint5-with-bugs`, triaged variant differences, reproduced and filed 16 issues (#8–#23) — [docs/defects.md](docs/defects.md) |
| A8 — README and handover | this PR | diagram, fresh-clone setup, measured results, limitations and [docs/walkthrough.md](docs/walkthrough.md) |

## Test inventory

**32 tests** total: **15 API**, **5 database**, **12 UI**.

| Layer | Tests | Coverage |
|---|---|---|
| API (`tests/api/`) | 15 | smoke/profile, login and token validation, product search/filter/sort, cart create/add/update/delete, guest and authenticated checkout, billing validation, payment check |
| DB (`tests/db/`) | 5 | seeded reference data, product referential integrity/price, cart and item persistence, guest and authenticated invoice/payment/line-item persistence |
| UI (`tests/ui/`) | 12 | login/logout, invalid login, search/no-results, category filter, price sort, cart details/quantity, guest address lookup, payment validation, guest cash-on-delivery checkout |

## Quick start (fresh clone)

### Prerequisites

- Python 3.12+
- Git
- Docker with Docker Compose v2 (daemon running)
- `curl` (used by the startup readiness check)
- A Chromium browser for Playwright (installed below)
- Network access to GitHub and the container registry on first run

### Steps

```bash
git clone https://github.com/sandeepelayath/toolshop-qa-automation.git
cd toolshop-qa-automation

# 1. Clone and start the app under test outside this repo (pinned commit)
./scripts/start_app.sh

# 2. Create the Python environment and install pinned dependencies
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
.venv/bin/playwright install chromium

# 3. Run the full suite (API + DB + UI)
./scripts/run_tests.sh -v
```

If Chromium cannot launch because system libraries are missing on Linux, run
`.venv/bin/playwright install --with-deps chromium` (may need `sudo`).

`scripts/start_app.sh` clones `testsmith-io/practice-software-testing` at pinned commit
`ad841089801f45233bc37338763f497362388e9c` into `../practice-software-testing` by default
(outside this repository, as its licence requires), builds the local amd64 web/cron
images, seeds the database and starts the stack. Override `PST_APP_DIR` to put the app
somewhere else. `scripts/stop_app.sh` stops the stack.

The start script prints the URLs it verified:

| Service | URL |
|---|---|
| UI | http://localhost:4200 |
| REST API | http://localhost:8091 |
| Swagger UI | http://localhost:8091/api/documentation |
| MariaDB (host mapping) | `127.0.0.1:3307` (user `user`, password `root`, database `toolshop`) |

`scripts/run_tests.sh` is a thin wrapper around `.venv/bin/pytest` that clears any
inherited `PYTHONPATH` (on the development machine, ROS packages were on `PYTHONPATH`
and leaked into pytest plugin loading). On a clean shell `.venv/bin/pytest -v` works
identically.

## Configuration

Defaults match `scripts/start_app.sh`; override with environment variables:

| Variable | Default |
|---|---|
| `PST_UI_BASE_URL` | `http://localhost:4200` |
| `PST_API_BASE_URL` | `http://localhost:8091` |
| `PST_DB_HOST` / `PST_DB_PORT` | `127.0.0.1` / `3307` |
| `PST_DB_USER` / `PST_DB_PASSWORD` / `PST_DB_NAME` | `user` / `root` / `toolshop` |
| `PST_CUSTOMER_EMAIL` / `PST_CUSTOMER_PASSWORD` | seeded demo customer |
| `PST_ADMIN_EMAIL` / `PST_ADMIN_PASSWORD` | seeded demo admin |
| `PST_APP_DIR` | `../practice-software-testing` |
| `PST_SPRINT` | `sprint5` (use `sprint5-with-bugs` only for defect reproduction) |
| `PST_DB_HOST_PORT` | `3307` (avoids host MySQL on 3306) |

## Measured results

Recorded on the development machine (Linux x86_64, 16 logical CPUs, 7.6 GiB RAM,
Python 3.12.3, pytest 9.2.0, pytest-xdist 3.9.0, Playwright 1.66.1) against the pinned
`sprint5` app commit, unless noted otherwise.

| Measurement | Command | Result |
|---|---|---|
| Fresh clone from this README | `git clone` → `./scripts/start_app.sh` → venv/pip/Playwright install → `./scripts/run_tests.sh -v` | **32 passed** in 30.64s (1 worker), verified 2027-01-02 |
| Full suite (local, 4 workers) | `./scripts/run_tests.sh -q -n 4` | **32 passed** |
| Full suite (CI, 4 workers) | GitHub Actions on PR #24 | **32 passed**, 4m8s — [run 53288653170](https://github.com/sandeepelayath/toolshop-qa-automation/actions/runs/53288653170) |
| 10-run flakiness | `FLAKINESS_OUTPUT_DIR=/tmp/opencode/a6_flake2 ./scripts/flakiness.sh 10 4` | **10/10 passed**, total 123.85s, avg **12.38s**, min 11.00s, max 14.15s |
| 1 vs 4 workers | `WORKER_TIMINGS_OUTPUT_DIR=/tmp/opencode/a6_timings2 ./scripts/worker_timings.sh` | 1 worker avg **27.39s** (26.56s, 28.23s); 4 workers avg **11.75s** (11.79s, 11.72s); ~**2.33×** speedup |
| UI failure proofs | mutation runs per test (A4) | all 11 new UI tests each proven to fail for the right reason — [docs/ui-failure-proofs.md](docs/ui-failure-proofs.md) |
| Buggy variant run | `PST_SPRINT=sprint5-with-bugs ./scripts/start_app.sh` then `./scripts/run_tests.sh -q --tb=short -rfE` | **17 failed, 11 passed, 4 errors** in 29.17s; triaged as structural/seed differences, not defects — [docs/defects.md](docs/defects.md) |
| Defects filed (A7) | manual browser/API/DB reproduction | **16 issues** filed: #8–#23 — [docs/defects.md](docs/defects.md) |

Detailed A6 numbers and the one unreproduced login flake are in
[docs/flakiness.md](docs/flakiness.md). Detailed CI runs and the deliberately failing
branch proof are in [docs/ci.md](docs/ci.md).

## Defects

- [`docs/defects.md`](docs/defects.md) lists every filed issue with reproduction steps,
  environment and expected vs actual.
- Issues are tracked on GitHub: [#8–#20](https://github.com/sandeepelayath/toolshop-qa-automation/issues/8)
  for the `sprint5-with-bugs` variant and
  [#21–#23](https://github.com/sandeepelayath/toolshop-qa-automation/issues/21) for
  earlier normal-`sprint5` candidates (overselling, OpenAPI status mismatch, silent
  long-search limit).
- **16 issues total**, all reproduced against the running app and approved by the owner
  before filing.

## Limitations and what was not verified

- **Scope:** only login, product search/filtering, cart and checkout. No load,
  performance, security, accessibility or mobile testing.
- **Normal app baseline:** the 32-test suite targets `sprint5`. The `sprint5-with-bugs`
  variant is structurally older/different (no `/carts` API, flat registration schema,
  hash routing, integer IDs, `stock` field, 26-product catalog), so the suite fails on
  that variant for compatibility reasons; A7 defects were reproduced manually instead
  of adapting the suite. A future extension could parameterize the suite for both
  variants.
- **Observed app behaviour:** invoice creation returns `201` while OpenAPI lists `200`
  (issue #22); API ordering can exceed stock (issue #21, stock decremented
  asynchronously by the app's cron/queue); UI search silently ignores >40-char queries
  (issue #23). Assertions match verified behaviour and are not weakened.
- **Data assumptions:** tests assume the app is freshly seeded (seeded demo customer and
  products). They create their own users, carts and addresses; UI checkout resolves an
  in-stock product at runtime because orders decrement stock.
- **One unreproduced flake:** a single 1-worker `login-form` visibility timeout occurred
  before tracing was enabled; it did not reproduce in 10 one-worker runs with
  tracing/screenshots or in 20 four-worker runs. It is documented, not hidden or retried.
- **Measurements:** wall-clock timings come from one local Docker/dev-server stack, not
  a controlled benchmark; CI duration includes virtualenv, Playwright and app startup.
- **GitHub Pages:** Allure reports are uploaded as CI artifacts. A public Pages report
  has not been published pending the owner's check of its contents (handoff
  requirement). Pages is not enabled on the repository.
- **Not tested/verified:** admin flows, rental products, social login, TOTP, payment
  gateway errors beyond validation, other browsers/viewports, production deployment.
- **Dependency warning:** pytest 9 emits a `PytestRemovedIn10Warning` from
  `pytest-playwright` about session-scoped fixture methods; it is a third-party
  deprecation warning and does not affect test results.

## Repository layout

```
config/               environment-driven settings
clients/              API client and self-contained test-data factory
db/                   PyMySQL database client
pages/                Playwright page objects (data-test selectors)
tests/api/            API tests (15)
tests/db/             database tests (5)
tests/ui/             browser tests (12)
scripts/              app lifecycle, test wrapper, flakiness and timing scripts
docs/                 test plan, environment, failure proofs, CI, flakiness, defects, walkthrough
.github/workflows/    GitHub Actions CI
```

## Documentation

| Document | Contents |
|---|---|
| [docs/walkthrough.md](docs/walkthrough.md) | architecture, key decisions, mistakes made/fixed and 10 interview questions with answers |
| [docs/test-plan.md](docs/test-plan.md) | 32 prioritized test cases and verified deviations |
| [docs/environment.md](docs/environment.md) | pinned app commit, image digests, environment deviations and verified behaviour |
| [docs/ui-failure-proofs.md](docs/ui-failure-proofs.md) | mutation proof that each new UI test can fail |
| [docs/ci.md](docs/ci.md) | CI workflow, artifacts, verified runs and failing-branch proof |
| [docs/flakiness.md](docs/flakiness.md) | flakiness runs, worker timings and the observed flake |
| [docs/defects.md](docs/defects.md) | A7 buggy-variant triage, evidence and issue links |

## App under test and licence

Practice Software Testing is cloned at run time at a pinned commit (recorded in
[docs/environment.md](docs/environment.md)) and is **not** part of this repository. Its
licence permits private, internal, non-commercial use only and forbids redistribution,
so its source, patches and tests must never be committed here.
