# Project walkthrough

This document explains the Toolshop QA Automation framework: how it is structured,
why the main decisions were made, what went wrong and how it was fixed, and ten
questions an interviewer is likely to ask about it.

## 1. Architecture

The repository is a Python `pytest` framework with three test layers against an
external application under test (Practice Software Testing, cloned at a pinned commit
outside this repository):

```
tests/api/  ──► clients/api_client.py ──► Laravel REST API :8091 ──► MariaDB :3306 (host :3307)
tests/db/   ──► db/db_client.py ───────────────────────────────────► MariaDB
tests/ui/   ──► pages/*.py (Playwright) ──► Angular UI :4200 ──────► Laravel API
                      │
                      └──► clients/api_client.py (runtime data lookups in UI tests)
```

Supporting code:

- `config/settings.py` — environment-driven URLs, DB credentials, seeded demo accounts
  and HTTP timeout. Defaults match `scripts/start_app.sh`.
- `clients/api_client.py` — thin `requests.Session` wrapper for all API endpoints
  (auth, catalog, cart, checkout, invoices). Timeouts, headers, base URL and auth
  headers live in one place.
- `clients/data_factory.py` — self-contained data helpers: unique email generation,
  strong random passwords, throwaway user registration/login, runtime category IDs,
  in-stock product lookup, postcode lookup, cart and checkout payload builders.
- `db/db_client.py` — small PyMySQL wrapper returning dict rows with context-manager
  cleanup.
- `pages/` — Playwright page objects: `BasePage`, `Header`, `LoginPage`,
  `ProductListPage`, `ProductPage`, `CheckoutPage`. `tests/conftest.py` sets
  `data-test` as the Playwright test id attribute once per session.
- `tests/conftest.py` — fixtures for API client, DB client and `throwaway_user`
  (registers and logs in a fresh user for each requesting test).
- `scripts/` — app lifecycle (`start_app.sh`, `stop_app.sh`), test wrapper
  (`run_tests.sh`), failure log collection (`dump_logs.sh`), flakiness runner
  (`flakiness.sh`) and worker timing runner (`worker_timings.sh`).
- `.github/workflows/ci.yml` — GitHub Actions CI on pull requests, pushes to `main`
  and manual dispatch.

### How a test run works

1. `scripts/start_app.sh` clones the external app at the pinned commit into a sibling
   directory (never into this repo), writes the app's `.env` and a local compose
   override, starts MariaDB + Laravel API, waits for the DB, runs
   `migrate:fresh --seed`, clears the Laravel cache, starts the remaining containers
   (Angular UI, web, cron), and checks `/status`, UI `/` and DB-backed
   `/products?page=1`.
2. `scripts/run_tests.sh` runs `.venv/bin/pytest` with `PYTHONPATH` cleared, using
   `pytest.ini` (`testpaths = tests`, `pythonpath = .`, strict markers for
   `api`/`ui`/`db`).
3. Tests create or resolve their own data: unique throwaway users, fresh carts,
   postcode lookups, runtime in-stock products. No test depends on another test's
   state or on execution order, so the suite runs under `pytest-xdist` with `-n 4`.
4. UI tests drive the real Angular app with Playwright using `data-test` selectors and
   web-first assertions; API tests assert status codes and JSON shapes; DB tests
   query MariaDB with PyMySQL to verify persistence and referential integrity.

Test inventory: **32 tests** — 15 API, 5 DB, 12 UI. Coverage is limited by design to
login, product search/filtering, cart and checkout.

## 2. Key decisions

### 2.1 Pinned external app, never forked or committed

Practice Software Testing's licence forbids redistribution, so its source, patches and
tests are never copied into this repo. `scripts/start_app.sh` clones the upstream
repository at pinned commit `ad841089801f45233bc37338763f497362388e9c` at run time.
Image digests for `sprint5` and `sprint5-with-bugs` are recorded in
[docs/environment.md](environment.md), making runs reproducible.

### 2.2 One-command startup with deterministic ordering

The app needs database migrations/seed before the scheduler runs. `start_app.sh`
starts only MariaDB and the API first, runs `migrate:fresh --seed`, clears the
application cache, then starts UI/web/cron. Readiness requires the UI and a DB-backed
products response, not just `/status`. A local compose override maps MariaDB to host
port 3307 (host 3306 was occupied) and builds amd64 `web`/`cron` images because the
published ones were arm64-only on an amd64 host.

### 2.3 Thin clients and page objects

`ApiClient` and `DbClient` centralize transport/auth/cleanup. `data_factory.py`
centralizes test-data creation and live lookups so tests read cleanly. UI page objects
encapsulate selectors and interactions; tests assert on user-visible behaviour. The
suite uses the app's `data-test` hooks rather than brittle CSS/XPath, matching the
handoff requirement.

### 2.4 Self-contained, parallel-safe tests

Every test gets fresh data where mutation is possible: `throwaway_user` registers a
new user with a unique email and random password, checkout tests create fresh carts
and fetch a fresh postcode lookup, cart tests create new carts, and UI cart/checkout
tests resolve an in-stock product at runtime because orders mutate seeded stock.
Unique emails include random UUID fragments so parallel workers cannot collide.
`pytest-xdist` is used locally and in CI (`-n 4`), with measured ~2.33× speedup.

### 2.5 Evidence-driven expectations, not weakened assertions

Where the running app differed from documentation or assumptions, the observed
behaviour was verified, documented and filed rather than hidden:

- Invoice creation returns `201` while OpenAPI lists `200` (issue #22); tests assert
  the observed `201` and document the mismatch.
- Stock is decremented asynchronously by the app's cron/queue; the DB test asserts
  referential integrity and positive prices, not `stock >= 0` (issue #21).
- Postcode lookup values are randomized per request, so tests use the response from a
  lookup performed immediately before checkout.
- The UI disables add-to-cart at zero stock, so UI tests pick an in-stock product at
  runtime instead of hardcoding Combination Pliers.
- UI search silently ignores queries longer than 40 characters (issue #23); documented
  in the test plan and filed, while the test uses a valid unique term.

No assertions were weakened, no sleeps were added to hide timing, and no retries were
added to mask failures.

### 2.6 CI artifacts and failure proof

CI runs the full API+DB+UI suite with 4 workers, generates Allure results, uploads an
Allure HTML report artifact, and on failure captures Playwright traces, screenshots,
videos, pytest log, JUnit XML, container status/logs and the Laravel log. To prove
failures are visible, a temporary branch/PR (#6, closed unmerged) flipped one UI
expected error text; CI went red and uploaded all artifacts — see
[docs/ci.md](ci.md).

### 2.7 Flakiness measured with scripts, not hidden

`scripts/flakiness.sh` runs the full suite repeatedly (default 10 runs × 4 workers)
and fails non-zero if any run fails. `scripts/worker_timings.sh` alternates
1-worker/4-worker order across rounds to reduce warm-cache bias. Results and the one
observed unreproduced login flake are in [docs/flakiness.md](flakiness.md).

### 2.8 A7 buggy-variant triage

The handoff required running the existing suite against `sprint5-with-bugs` before
reading the app's bug-hunting notes. The run returned 17 failed, 11 passed, 4 errors;
triage showed almost all failures came from structural differences (no `/carts` API,
flat registration schema, hash routing, `stock` vs `in_stock`, different catalog), not
specific product defects. The suite was left unchanged for the normal baseline.
Defects were reproduced directly with Playwright/HTTP/DB checks and filed as issues
#8–#23 with steps, expected vs actual and evidence; see [docs/defects.md](defects.md).
Earlier normal-version candidates (#21–#23) were also filed after owner approval.

## 3. Mistakes made and fixed

1. **Stale cache after re-seeding.** `migrate:fresh --seed` left cached brand/category
   IDs from the previous seed in the shared file cache, so category/brand filters
   returned empty results after re-seed. Fixed in A2 by running
   `php artisan cache:clear` in `scripts/start_app.sh` after seeding; tests also
   resolve category IDs at runtime instead of hardcoding ULIDs.
2. **Assumed stock was decremented immediately.** Early API tests expected stock
   changes right after invoice creation. Verification showed the decrement happens
   asynchronously via the app's cron/queue, and the API allows ordering beyond stock.
   Fixed the DB assertion to check referential integrity and `price > 0`, documented
   the overselling candidate and later filed issue #21.
3. **Hardcoded postcode lookup values.** Billing address validation requires the
   looked-up street/city/state/country/postcode; lookup responses vary per request.
   Fixed by using a fresh lookup response in each checkout test and UI flow.
4. **Fixed weak password for throwaway users.** The app rejects passwords found in
   data-leak lists. Fixed with a random strong password generator per user.
5. **Assumed single-click UI checkout.** The UI requires confirming payment validation
   before creating the invoice (`POST /payment/check` then invoice). Adjusted
   `CheckoutPage` and UI checkout tests to follow the observed two-step flow.
6. **Assumed Combination Pliers was always in stock.** Repeated checkouts drove its
   stock down and the UI disabled add-to-cart. Fixed by resolving a currently in-stock
   product via `GET /products` at runtime and deriving the expected price text from
   it.
7. **CI startup race / undiagnosable 500s.** An early CI run returned 500 from
   DB-backed endpoints after migrations reported success. Fixed by starting only
   MariaDB + API, migrating, clearing cache and then starting the rest; added
   `/products?page=1` readiness; added container/Laravel logs to failure artifacts.
8. **Playwright cleaned the output directory containing pytest logs.** Fixed by
   writing Playwright output to `test-results/playwright` with `--output=...`,
   separate from `test-results/pytest.log`.
9. **CI environment context error.** `PST_APP_DIR` used a runner context in job-level
   env where it is not allowed. Fixed by setting it to `${{ github.workspace }}/../practice-software-testing`
   at the workflow/job level after checking GitHub expression rules.
10. **One unreproduced 1-worker login flake.** A single 1-worker timing attempt timed
    out waiting for `login-form` visibility; no trace/screenshot was enabled on that
    run. It did not reproduce in 10 one-worker runs with tracing/screenshots or 20
    four-worker runs. Documented honestly in [docs/flakiness.md](flakiness.md) instead
    of hiding with retries or sleeps.
11. **Long search query silently ignored.** A 45-character UI query produced no
    results and no message (the form has a 40-character max length and no error
    display). Fixed the test to use a shorter valid unique term and filed issue #23.
12. **A7 suite vs variant incompatibility.** The suite's 404/422/timeout failures on
    `sprint5-with-bugs` were not filed as product bugs; triage separated structural
    and seed-data mismatches from genuine defects and reproduced the latter manually.
    This avoided diluting the issue tracker with false positives.
13. **`PYTHONPATH` leaking local packages.** A ROS `PYTHONPATH` on the dev machine
    interfered with pytest plugin loading. `scripts/run_tests.sh` clears `PYTHONPATH`
    and `pytest.ini` sets `pythonpath = .`.

## 4. Ten likely interview questions and answers

**Q1. How is this framework structured?**
It is a pytest suite split into API, DB and UI layers. `ApiClient` wraps requests,
`DbClient` wraps PyMySQL, `pages/` holds Playwright page objects, and
`clients/data_factory.py` creates reusable test data. `config/settings.py` is
environment-driven. Tests are 15 API, 5 DB and 12 UI (32 total) covering login,
search/filter, cart and checkout.

**Q2. How do you make tests independent, order-safe and parallel-safe?**
Each test creates or resolves its own data: unique throwaway users (UUID email, random
password), fresh carts, fresh postcode lookups, runtime in-stock products. Tests
don't rely on another test's state and don't share mutable fixtures. The suite runs
with `pytest-xdist -n 4`, and we measured 10 consecutive 4-worker runs with 10/10
passing.

**Q3. Why page objects and `data-test` selectors?**
Page objects keep selectors and interactions in one place, so test intent reads
clearly and UI changes are localized. `data-test` attributes are the app's stable
test contract and are less brittle than CSS classes or XPath. `conftest.py` sets
`data-test` as the Playwright test id attribute globally.

**Q4. How do you handle mutable or randomized data?**
Examples: postcode lookup responses vary per request, so tests use the fresh lookup
response immediately for billing; orders decrement stock asynchronously and the UI
disables add-to-cart at zero stock, so UI tests resolve an in-stock product at
runtime; user passwords must avoid leaked-password lists, so we generate strong
random passwords. Category IDs are fetched from `/categories/tree` at runtime.

**Q5. Why are some expectations different from the docs?**
We verify against the running app. `POST /invoices` returns `201` while OpenAPI lists
`200` (filed as #22); stock decrements asynchronously and overselling is possible
(filed as #21); the UI search silently ignores >40-character queries (filed as #23).
The tests assert verified behavior, and every mismatch is documented rather than
hidden or weakened.

**Q6. What do the DB tests verify that API tests do not?**
They query MariaDB directly to confirm side effects: seeded reference data, product
foreign-key references and positive prices, cart/cart-item rows, and invoice, payment
and invoice-item persistence for guest and authenticated checkouts, including
`user_id` linkage. They check the actual stored rows the API reports.

**Q7. How does CI report failures, and how do you know failures are visible?**
CI runs the suite with 4 workers and uploads Allure results/report plus, on failure,
Playwright traces, screenshots, videos, pytest log, JUnit XML and app container/Laravel
logs. We proved visibility with a temporary failing branch/PR (#6): CI went red and
uploaded all artifacts, then the branch was closed unmerged. See [docs/ci.md](ci.md).

**Q8. How did you measure flakiness and parallel speedup?**
`scripts/flakiness.sh` does 10 identical runs with 4 workers: 10/10 passed, average
12.38s (min 11.00s, max 14.15s). `scripts/worker_timings.sh` alternates order across
rounds: 1 worker averaged 27.39s, 4 workers 11.75s, about 2.33× faster. One earlier
1-worker login-visibility timeout did not reproduce in 10 one-worker runs with
tracing or 20 four-worker runs; it is documented, not retried away.

**Q9. What mistakes did you make and fix?**
Stale Laravel cache after re-seeding (added `cache:clear`), assuming immediate stock
decrement (learned it is async and overselling exists), hardcoded randomized postcode
values, weak throwaway passwords rejected by a leak list, assuming single-click
checkout (it validates payment first), assuming a product stays in stock (runtime
lookup), CI startup race/500s (ordered startup and added logs), Playwright wiping
pytest logs (separate output dir), and a long UI search query silently ignored
(documented and filed). [docs/walkthrough.md](walkthrough.md) section 3 has details.

**Q10. What are the limitations and what would you improve next?**
Scope is login/search/filter/cart/checkout only — no load, security, accessibility or
mobile. The suite targets the `sprint5` baseline; `sprint5-with-bugs` has incompatible
structure and routing, so A7 defects were reproduced manually. Timings are from one
local Docker/dev-server machine. Possible next steps: parameterize the suite for
multiple app variants, add contract/schema validation against OpenAPI, parallelize
further only if workers become a bottleneck, and publish the Allure Pages report once
the owner approves its contents. Project B (LLM test generator) extends this by
comparing hand-written tests with filtered LLM-generated tests on normal and buggy
versions.
