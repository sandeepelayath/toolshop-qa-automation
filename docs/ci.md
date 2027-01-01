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
4. Runs the full API + DB + UI suite via `scripts/run_tests.sh` with:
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
| `test-artifacts` | On failure | Playwright traces, screenshots, videos, `pytest.log`, `junit.xml`, `app-container.log` |

## Local equivalent

```bash
mkdir -p test-results/playwright
./scripts/run_tests.sh \
  --alluredir=allure-results \
  --junitxml=test-results/junit.xml \
  --output=test-results/playwright \
  --tracing=retain-on-failure \
  --screenshot=only-on-failure \
  --video=retain-on-failure
./scripts/dump_logs.sh test-results/app-container.log
```

## Failing-branch proof (done criterion)

The workflow was verified red on a temporary branch/PR containing a deliberately
failing assertion; see the A5 PR discussion and the closed PR for the failing run
link. Failure artifacts included the Playwright trace/screenshot/video and container
logs.

## Not done in A5

- No GitHub Pages publishing yet: per the handoff, Pages publication happens in A7
  only after the repository is made public and the owner checks the report contents.
- No dependency/cache optimisation for the Docker image build; the local amd64
  `web`/`cron` images are rebuilt from the pinned source on each run.
