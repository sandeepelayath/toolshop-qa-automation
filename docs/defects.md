# Milestone A7 — defect reproduction report

Milestone A7 runs the existing 32-test suite against the `sprint5-with-bugs`
variant and files each reproduced defect as a GitHub issue. No application source,
tests or bug notes from the app repository were read before the suite was run.

## Environment

| Item | Value |
|---|---|
| App repository | `testsmith-io/practice-software-testing` (cloned outside this repo) |
| Pinned commit | `ad841089801f45233bc37338763f497362388e9c` (2026-12-27) |
| Variant | `SPRINT=sprint5-with-bugs` (started with `PST_SPRINT=sprint5-with-bugs ./scripts/start_app.sh`) |
| API image | `testsmith/practice-software-testing-sprint5-with-bugs-api@sha256:20f0de5742ad0f27bf414058b040ee56d4c85016858fef01b53c2de88adf55dd` |
| UI image | `testsmith/practice-software-testing-sprint5-with-bugs-ui@sha256:033eb581fdd7466b7ed78f3553cfa93f00867fa010fba281f3a007043919deb4` |
| UI | `http://localhost:4200` (hash routing: `#/...`) |
| API | `http://localhost:8091` |
| DB | `127.0.0.1:3307`, `user/root`, database `toolshop` |
| Seeded customer | `customer@practicesoftwaretesting.com` / `welcome01` |

The normal `sprint5` app remains the default for `./scripts/start_app.sh`; its
environment is recorded in [environment.md](environment.md).

## Existing suite run against `sprint5-with-bugs`

Command:

```bash
PST_SPRINT=sprint5-with-bugs ./scripts/start_app.sh
./scripts/run_tests.sh -q --tb=short -rfE
```

Result: **17 failed, 11 passed, 4 errors** in 29.17s.

The failures were triaged before filing defects. Most were caused by structural
differences between `sprint5-with-bugs` and the normal `sprint5` app that the suite
was written against, not by a specific product bug:

| Failure group | Count | Cause |
|---|---|---|
| `throwaway_user` fixture setup errors | 4 errors | `sprint5-with-bugs` requires flat registration fields (`address`, `city`, `country` strings); the suite sends the `sprint5` nested/structured schema and gets `422`. |
| Cart/checkout API and DB tests | 7 failed | `sprint5-with-bugs` has no `/carts` API (`POST /carts` → `404 {"message":"Resource not found"}`), so cart setup/helpers fail before checkout assertions run. |
| Cart/checkout UI tests | 5 failed | The UI cart is `sessionStorage`-based, `/products` returns `stock` instead of `in_stock`, and checkout steps differ. |
| Login UI and smoke UI tests | 3 failed | `sprint5-with-bugs` uses hash routing (`/#/auth/login`) and a different header (`nav-sign-in`/`nav-user-menu` instead of `nav-menu`); path-based `/auth/login` lands on the home page. |
| Price-range API test | 1 failed | Seed data differs: the buggy variant has a 26-product catalog and `between=price,10,30` returns 14, not the normal `sprint5` 22. |
| UI sort test | 1 failed | Seed data differs: the expected first price `$89.55` is from the normal catalog; the buggy catalog's maximum is `$125.23`, and the UI order was actually descending. |

The remaining tests passed (product search/filter/category/sort API, API smoke
profile, unauthenticated `/users/me`, 3 UI search tests, DB product reference/smoke
tests). The suite was left unchanged for this milestone; no assertions were weakened
and no retries/sleeps were added. This run does **not** count the structural
differences as defects.

## Reproduced and filed defects

All issues below were reproduced directly against the running app with browser
(Playwright) and/or HTTP/DB checks, and include steps, expected vs actual and evidence.
The buggy-variant issues (#8–#20) come from the `sprint5-with-bugs` run; #21–#23 are
previously recorded candidates from the normal `sprint5` app, filed here for the
first time.

| Issue | Title | Layer | Evidence |
|---|---|---|---|
| [#8](https://github.com/sandeepelayath/toolshop-qa-automation/issues/8) | Checkout line price always displays `$00.00` | UI | Unit `$14.15` × qty 2 → total `$28.30`, line price `$00.00` |
| [#9](https://github.com/sandeepelayath/toolshop-qa-automation/issues/9) | Checkout remove/trash control does not remove the cart item | UI | Clicking `.btn-danger` leaves row, quantity and total intact; anchor has no click binding |
| [#10](https://github.com/sandeepelayath/toolshop-qa-automation/issues/10) | Product detail quantity +/- buttons do nothing | UI | `+` and `-` leave quantity at `1`; typing `2` works |
| [#11](https://github.com/sandeepelayath/toolshop-qa-automation/issues/11) | Add to cart shows an error toast even though the item is added | UI | Toast `Oeps, something went wrong.`; badge becomes `2` and checkout contains the item |
| [#12](https://github.com/sandeepelayath/toolshop-qa-automation/issues/12) | Product sort labels are reversed | UI | High-Low sends `price,asc` and shows `$9.17` first; Low-High sends `price,desc`; Name A-Z/Z-A also swapped; home and category pages |
| [#13](https://github.com/sandeepelayath/toolshop-qa-automation/issues/13) | Home page product request omits the maximum price filter | UI/API | Initial request is `GET /products?between=price,1&page=1` |
| [#14](https://github.com/sandeepelayath/toolshop-qa-automation/issues/14) | Login form has no client-side validation | UI | Empty and `not-an-email` submits are POSTed to `/users/login`; no field errors |
| [#15](https://github.com/sandeepelayath/toolshop-qa-automation/issues/15) | Header shows `User Data not found` after valid customer login | UI | Valid login lands on `#/account`; `nav-user-menu` text is `User Data not found` |
| [#16](https://github.com/sandeepelayath/toolshop-qa-automation/issues/16) | Checkout billing postcode is pre-filled with literal `missing value` | UI | `postcode` input value after sign-in is `missing value` |
| [#17](https://github.com/sandeepelayath/toolshop-qa-automation/issues/17) | Checkout address-step proceed button has a blank label | UI | `proceed-3` text is ten non-breaking spaces |
| [#18](https://github.com/sandeepelayath/toolshop-qa-automation/issues/18) | Payment dropdown offers invalid `Errror 304 - Missing Payment Gateway` option | UI/API | Option value `error`; selecting and submitting sends `method: "error"` to `/payment/check`, which reports success |
| [#19](https://github.com/sandeepelayath/toolshop-qa-automation/issues/19) | Header Home link navigates to the contact page | UI | `nav-home` href is `#/contact`; click opens `#/contact` |
| [#20](https://github.com/sandeepelayath/toolshop-qa-automation/issues/20) | Multiple visible copy typos | UI | `Contakt`, `Sorth`, `Serch`, `Blliling Adress` |
| [#21](https://github.com/sandeepelayath/toolshop-qa-automation/issues/21) | API accepts orders exceeding available stock and stock can go negative | API/DB | Normal `sprint5`: stock 25, add qty 30 → `200`, guest invoice → `201`; negative stock observed in A3 |
| [#22](https://github.com/sandeepelayath/toolshop-qa-automation/issues/22) | OpenAPI documents 200 for invoice creation but app returns 201 | API docs | Spec lists `200` only for `POST /invoices` and `/invoices/guest`; app returns `201` |
| [#23](https://github.com/sandeepelayath/toolshop-qa-automation/issues/23) | UI search silently ignores queries longer than 40 characters | UI | 45-character query: no validation message, no search caption/result count; form invalid and submit returns silently; API returns `200` with 0 results |

### Notes on scope and non-defects

- The `sprint5-with-bugs` variant intentionally lacks some normal Sprint 5 features
  (cart API, social login, TOTP) and uses different routing/IDs/schema/catalog data.
  These were treated as variant differences, not defects.
- Security-related issues in the app variant were not tested or filed because the
  handoff scope excludes security testing.
- The defect list is limited to reproducible, in-scope behavior (login, search/filter,
  cart, checkout) and previously recorded candidates approved by the owner.
- The suite's assertions remain aimed at the normal `sprint5` baseline; adapting it to
  run against the buggy variant would be a separate change and is outside A7's
  "reproduce and file defects" deliverable.

## Reproduction helpers

Ad-hoc Playwright/HTTP checks used during A7 are documented in the individual issues
and were intentionally not committed as suite tests; the existing suite remains the
source of truth for the normal `sprint5` baseline. To verify any issue manually, start
the variant with:

```bash
PST_SPRINT=sprint5-with-bugs ./scripts/start_app.sh
```

and switch back with:

```bash
./scripts/stop_app.sh
cd ../practice-software-testing && DISABLE_LOGGING=false docker compose -f docker-compose.prod.yml -f docker-compose.local.yml down -v
cd ../my-app && ./scripts/start_app.sh
```
