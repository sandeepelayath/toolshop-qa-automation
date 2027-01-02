# Continuous integration (Milestone A5)

Workflow: [`.github/workflows/ci.yml`](../.github/workflows/ci.yml)

## Triggers

- `pull_request` (all pull requests)
- `push` to `main`
- `workflow_dispatch` (manual)

## What the job does

1. Checks out this repository on `ubuntu-latest` with Python 3.12.
2. Creates `.venv`, installs the pinned `requirements.txt`, and installs Chromium
   with `playwright install --with-deps chromium`.
3. Clones and starts the app under test outside the repo using `scripts/start_app.sh`
   (pinned commit; `PST_APP_DIR` is set to `${{ github.workspace }}/../practice-software-testing`,
   i.e. outside the checked-out repository). The script starts only MariaDB and
   the API first, runs migrations/seeders and clears the cache, then starts the
   web, UI and cron containers. Readiness requires `/status`, the UI and a
   DB-backed `/products?page=1` request to succeed.
4. Runs the full API + DB + UI suite in parallel (`-n 4`, pytest-xdist) via
   `scripts/run_tests.sh` with:
   - `--alluredir=allure-results` (Allure raw results)
   - `--junitxml=test-results/junit.xml`
   - `--output=test-results/playwright` (kept separate because Playwright cleans
     its output directory at startup)
   - `--tracing=retain-on-failure --screenshot=only-on-failure --video=retain-on-failure`
   - stdout/stderr teed to `test-results/pytest.log`
5. On test failure, dumps container status/logs plus the Laravel log to
   `test-results/app-container.log` with `scripts/dump_logs.sh`, and uploads the
   `test-artifacts` artifact containing
   traces (`trace.zip`), screenshots, videos, JUnit XML, pytest log and container logs.
6. Always uploads `allure-results` and generates/uploads an `allure-report` artifact
   using Allure CLI `2.46.2` (Java 17 + Node 22) when results exist.

## Artifacts on a run page

| Artifact | When | Contents |
|---|---|---|
| `allure-report` | Always (when results exist) | Static Allure HTML report |
| `allure-results` | Always | Raw Allure result JSON/attachments |
| `test-artifacts` | On failure | Playwright traces, screenshots, videos (under `playwright/`), `pytest.log`, `junit.xml`, `app-container.log` (containers + Laravel log) |

## Local equivalent

```bash
mkdir -p test-results/playwright
./scripts/run_tests.sh \
  -n 4 \
  --alluredir=allure-results \
  --junitxml=test-results/junit.xml \
  --output=test-results/playwright \
  --tracing=retain-on-failure \
  --screenshot=only-on-failure \
  --video=retain-on-failure
./scripts/dump_logs.sh test-results/app-container.log
```

## Verified runs

| Run | Result | Link |
|---|---|---|
| PR #5 (`milestone/a5-ci`) | **success** — 32 passed | https://github.com/sandeepelayath/toolshop-qa-automation/actions/runs/53127342108 |
| Closed PR #6 (`test/a5-failing-proof`, deliberately failing UI assertion) | **failure** — 1 failed, 31 passed | https://github.com/sandeepelayath/toolshop-qa-automation/actions/runs/53127983135 |
| PR #7 (`milestone/a6-flakiness`, 4 workers) | **success** — 32 passed | https://github.com/sandeepelayath/toolshop-qa-automation/actions/runs/53131390234 |
| PR #24 (`milestone/a7-bugs`, 4 workers) | **success** — 32 passed, 4m8s | https://github.com/sandeepelayath/toolshop-qa-automation/actions/runs/53288653170 |

## Failing-branch proof (done criterion)

A temporary branch/PR (#6, closed without merging) flipped the expected login error
message in `test_invalid_login_shows_error` to `WRONG MESSAGE`. CI turned red
(`1 failed, 31 passed`) and uploaded:

- `test-artifacts/pytest.log` and `test-artifacts/junit.xml`
- `test-artifacts/app-container.log` (container status/logs + Laravel log)
- `test-artifacts/playwright/.../trace.zip`, `test-failed-1.png`, `video.webm`
- `allure-results` and `allure-report` (Allure report summary: 1 failed, 31 passed)

The temporary branch was deleted and the failing PR closed unmerged.

## Reliability notes

An initial fresh-stack CI run (before the startup ordering fix) returned 500 from
all database-backed API endpoints while migrations had reported success. No root
cause was captured at the time (the Laravel log was not yet included in failure
artifacts); subsequent runs passed. To make startup deterministic and diagnosable:

- `scripts/start_app.sh` now starts only MariaDB and the API, migrates/seeds and
  clears cache, then starts web/UI/cron so scheduler jobs cannot overlap seeding.
- Readiness requires `/status`, the UI, and a DB-backed `/products?page=1` request.
- Failure artifacts include the Laravel log (`scripts/dump_logs.sh`).
- Playwright output is written to `test-results/playwright` so it cannot delete
  `pytest.log` when it cleans its output directory.

## Not done in A5

- No GitHub Pages publishing yet: per the handoff, Pages publication may happen only
  after the repository is made public and the owner checks the report contents. The
  repository is public as of A8, but Pages is still not enabled/published; the Allure
  report is available as a CI run artifact.
- No dependency/cache optimisation for the Docker image build; the local amd64
  `web`/`cron` images are rebuilt from the pinned source on each run.
