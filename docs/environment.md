# Environment record

Recorded 2027-01-01 while setting up Milestone A1.

## App under test (not part of this repository)

- Repository: `https://github.com/testsmith-io/practice-software-testing.git`
- Pinned commit: `ad841089801f45233bc37338763f497362388e9c` (2026-12-27)
- `SPRINT`: `sprint5` (app reports version `5.0` from `GET /status`)
- Local clone path used during development: `../practice-software-testing` (outside this repo)

## Images

| Service | Image | Digest / ID |
|---|---|---|
| laravel-api | `testsmith/practice-software-testing-sprint5-api` | `sha256:881cb7ecd76477994728648c0c16f6e9d2beed0f0217734843a32a7bb92553f0` |
| angular-ui | `testsmith/practice-software-testing-sprint5-ui` | `sha256:f907d8daae32dc90ba900e964928d00bf0aabfab7067eaeeaa49f5a0f70c52e6` |
| mariadb | `yobasystems/alpine-mariadb:10.6.11` | `sha256:8bb25ca2d68c81118fcf745959560de2f316a178abf9decc8bb5b6f86c929084` |
| web (local build) | `local/practice-software-testing-web:local` | image ID `sha256:a8d23b9f8ae34244362eea5fabd297510d9c262d771028e1102f413620b92b0e` |
| cron (local build) | `local/practice-software-testing-cron:local` | image ID `sha256:6c67ac9263bde7d1d139658cd230b582350e8442b86b92b59e1f9fec8c284ad5` |

## `sprint5-with-bugs` variant (Milestone A7)

Started with `PST_SPRINT=sprint5-with-bugs ./scripts/start_app.sh` against the same
pinned app commit:

| Service | Image | Digest |
|---|---|---|
| laravel-api | `testsmith/practice-software-testing-sprint5-with-bugs-api` | `sha256:20f0de5742ad0f27bf414058b040ee56d4c85016858fef01b53c2de88adf55dd` |
| angular-ui | `testsmith/practice-software-testing-sprint5-with-bugs-ui` | `sha256:033eb581fdd7466b7ed78f3553cfa93f00867fa010fba281f3a007043919deb4` |

The variant is structurally different from normal `sprint5` (verified against the
running app and the pinned non-test source/docs): it has no `/carts` API (an item is
stored in UI `sessionStorage`), uses hash routing (`/#/...`), integer product/user IDs,
a flat registration schema (`address`, `city`, `country` strings required), a
26-product catalog, and exposes `stock` instead of `in_stock` on
`GET /products`. The existing 32-test suite is written for the normal `sprint5`
baseline; its A7 run against this variant is triaged in [defects.md](defects.md).
Defects reproduced on this variant and on normal `sprint5` were filed as issues
#8–#23.

## Deviations from the handoff document

1. **Host port 3306 is already in use** by a MySQL server on the Windows host (visible
   through WSL mirrored networking). MariaDB is published on host port **3307** via an
   untracked `docker-compose.local.yml` created by `scripts/start_app.sh`. Container
   networking still uses 3306, so the app is unaffected; tests connect to `127.0.0.1:3307`.
2. **Published `web` and `cron` images are arm64-only** and fail on this amd64 host with
   `exec /docker-entrypoint.sh: exec format error`. The start script builds equivalent
   amd64 images from the pinned source commit's `_docker/web.docker` and
   `_docker/cron/Dockerfile` and tags them `local/...:local`.
3. `DISABLE_LOGGING` is exported as `false` by the start script to silence a compose
   warning; app behaviour is unchanged.
4. **Re-seeding leaves stale cached brand/category IDs.** The app caches `/brands` and
   `/categories/tree` in the shared file cache, which survives `migrate:fresh --seed`
   and container restarts while the `laravel-app-code` volume exists. After a re-seed,
   cached IDs no longer match the newly seeded `products` rows, so category/brand
   filters return empty results. `scripts/start_app.sh` now runs
   `php artisan cache:clear` after seeding, which restores consistent IDs.
5. **Stock can go negative (filed in A7 as issue #21).** Stock is
   decremented asynchronously by the app's cron/queue after invoice creation, and the
   API accepts cart items and orders for products with zero/negative stock. Repeated
   order tests therefore leave `products.stock < 0` for the ordered product. The DB
   integrity test asserts product references and `price > 0`, not `stock >= 0`, because
   the latter is not an invariant of this app version. Owner approved filing this as a
   defect in A7; see [defects.md](defects.md). The UI disables `add-to-cart` when a
   product is out of stock, so UI cart/checkout tests resolve an in-stock product via
   `GET /products` at runtime rather than relying on seeded stock.

Everything else follows the handoff commands:

```bash
docker compose -f docker-compose.prod.yml up -d --pull missing
docker compose -f docker-compose.prod.yml exec -T laravel-api php artisan migrate:fresh --seed
```

## Verified live behaviour (used for the smoke tests)

- `GET http://localhost:8091/status` → `200`, `{"version":"5.0", ...}`.
- `POST /users/login` with the seeded customer (`customer@practicesoftwaretesting.com` /
  `welcome01`) → `200` with `access_token`, `token_type: "bearer"`, `expires_in: 300`.
- `GET /users/me` with that bearer token → `200`, returns Jane Doe's profile.
- UI: `http://localhost:4200/auth/login` has `data-test` hooks `login-form`, `email`,
  `password`, `login-submit`; successful login lands on `/account` and shows
  `nav-menu` with `Jane Doe` while `nav-sign-in` disappears.
- DB: `users` table contains the seeded customer (`role = user`); `products` has 53 rows.
- OpenAPI spec: `GET http://localhost:8091/docs?api-docs.json` → OpenAPI `3.2.0`,
  title `Toolshop API`, version `5.0.0`, 57 paths.

## Additional behaviour verified for the test plan (2027-01-01)

- `GET /products` returns 50 non-rental products (`per_page` 9, `last_page` 6); the
  database has 53 products, of which 3 have `is_rental = 1`. `GET /products?is_rental=true`
  returns 3. Rentals are excluded unless explicitly requested.
- Search is case-insensitive: `GET /products/search?q=pliers` and `q=PLIERS` both return
  4 products; a query with no matches returns `200` with `data: []`, `total: 0`.
- Category and brand filters require IDs from `/categories/tree` / `/brands` after the
  cache is cleared (see deviation 4); e.g. the Pliers category filter returns 5 products,
  brand ForgeFlex Tools returns 40, price range `between=price,10,30` returns 22.
- Cart creation `POST /carts` returns `201 {"id": ...}`; adding/updating an item returns
  `200 {"result": "item added or updated"}`; `quantity` below 1 and unknown `product_id`
  return `422`; deleting an item and deleting the cart return `204`; fetching a deleted
  or unknown cart returns `404 {"message": "Requested item not found"}`.
- `POST /invoices/guest` and `POST /invoices` both return **`201`** with the created
  invoice in the running app, although the OpenAPI document lists only `200` for these
  operations (documentation discrepancy, filed in A7 as issue #22). Guest invoice has
  `user_id: null`; authenticated invoice has `user_id` equal to the caller's user id.
- Billing address validation requires the street/city/state/country/postcode to match an
  address returned by `GET /postcode-lookup?country=<country>&postcode=<postcode>&house_number=<n>`
  (using an arbitrary city returns `422` "The billing_country does not match the entered
  address. The city does not belong to the selected country."). The lookup values appear
  randomised per request, so tests should use the response from a lookup call they make
  immediately before checkout.
- `POST /invoices` without a bearer token returns `401`; with a valid token and unknown
  `cart_id` returns `404 {"message": "Requested item not found"}`.
- `POST /payment/check` returns `200 {"message": "Payment was successful"}` for
  cash-on-delivery, bank-transfer, buy-now-pay-later and gift-card sample details; an
  invalid credit-card format returns `422`.
- `POST /users/register` returns `201` with the new user (including `id`). Passwords are
  checked against a data-leak list, so throwaway test users need a randomly generated
  strong password. New users can log in and complete an authenticated checkout.
- Order creation decrements `products.stock` **asynchronously** via the cron service
  (`php artisan invoice:generate` + `queue:work`). Stock is unchanged immediately after
  the invoice response, then decreases; e.g. Bolt Cutters went 25 → 24 after a qty-1
  order. The app does **not** block ordering beyond available stock: an out-of-stock
  product (`stock = 0`) can be added and ordered, and repeated automated checkouts drove
  Combination Pliers from stock 23 to a negative value. See deviation 5. Immediately
  after order creation `GET /carts/{id}` still returns `200` (API cart not deleted).
  The UI clears its local cart badge after a successful order.
- Application cache must be cleared after re-seeding for brand/category filters to work
  (deviation 4).
