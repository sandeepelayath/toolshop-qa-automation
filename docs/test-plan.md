# Test Plan — Toolshop QA Automation

- **Milestone:** A2 (owner approval required before A3/A4 implementation)
- **Application under test:** Practice Software Testing (Toolshop), `sprint5`
- **App commit:** `ad841089801f45233bc37338763f497362388e9c`
- **Prepared:** 2027-01-01
- **Status:** ✅ Approved 2027-01-01 (PR #2 merged). Implementation started in A3; see revision note under §7 item 7.

Every endpoint, `data-test` attribute, table/column and expected result below was
verified against the locally running app on 2027-01-01. Details and deviations are in
[`docs/environment.md`](environment.md). No case is based on the app's own test suite.

## 1. Scope

**In scope**

- Login (API, UI, database-backed seeded accounts)
- Product search, category/price filtering and sorting
- Shopping cart (create, add, update quantity, remove, delete)
- Checkout (guest and authenticated, Cash on Delivery, billing-address lookup,
  invoice/payment persistence)

**Out of scope** (per handoff)

- Load, performance, security and mobile testing
- Admin CRUD, favourites, compare, messaging/contact, invoice PDF download
- Destructive account or catalog changes (tests only create their own carts, throwaway
  users and orders)
- Payment methods other than Cash on Delivery in automated checkout flows

## 2. Test levels and layers

| Layer | Tooling | What it verifies |
|---|---|---|
| API | `requests` via `clients/api_client.py` | HTTP status, response contracts, validation errors, auth boundaries, totals |
| UI | `pytest-playwright` with `data-test` selectors and page objects | User-visible login, search, filtering, cart, checkout flows |
| DB | `PyMySQL` via `db/db_client.py` | Seeded data, referential integrity, rows written by cart/checkout operations |

## 3. Test data and independence rules

1. **Every test creates its own data.** Fresh carts come from `POST /carts`; throwaway
   users come from `POST /users/register` with a unique email and randomly generated
   strong password (the app rejects leaked passwords); guest checkouts use unique guest
   emails. No test depends on another test running first.
2. **Read-only use of seeded data.** Seeded customer accounts and catalog products are
   only read. Negative login cases use throwaway users, never the seeded accounts (to
   avoid failed-login tracking/lockout).
3. **No sleeps, retries or weakened assertions.** Failures are reported, not hidden.
4. **Parallel-safe.** Unique data plus browser-context isolation per UI test allows any
   order and `pytest-xdist` parallel runs.
5. **Verified expectations.** Where the running app differs from the OpenAPI document,
   the observed app behaviour is stated explicitly and the mismatch is called out in
   section 7 instead of being silently asserted away.

## 4. Priority definitions

| Priority | Meaning |
|---|---|
| **P1** | Critical path: revenue or core auth/search/cart/checkout journey, or data integrity of orders |
| **P2** | Important negative/validation cases and secondary search/filter/integrity checks |
| **P3** | Lower-risk convenience behaviour |

## 5. Coverage summary

| Area | API | DB | UI | Total |
|---|---:|---:|---:|---:|
| Login | 3 | 1 | 3 | 7 |
| Product search & filtering | 5 | 1 | 4 | 10 |
| Cart | 3 | 1 | 2 | 6 |
| Checkout | 4 | 2 | 3 | 9 |
| **Total** | **15** | **5** | **12** | **32** |

Priorities: **15 × P1**, **16 × P2**, **1 × P3**.

**Milestone mapping**

- **A1 (already merged):** `API-LOGIN-01`, `DB-LOGIN-01`, `UI-LOGIN-01` (the three smoke tests).
- **A3 — 18 new API/DB tests** (14 API + 4 DB). With the two A1 smoke tests this is
  **20 API/DB tests**, inside the handoff range 15–20.
- **A4 — 11 new UI tests** with page objects. With the A1 smoke test this is
  **12 UI tests**, inside the handoff range 8–12.
- All 32 cases are planned for automation; none are deferred.

## 6. Test cases

### 6.1 Login

| ID | Pri | Layer | Milestone | Test case & data | Expected result |
|---|---|---|---|---|---|
| API-LOGIN-01 | P1 | API | A3 *(existing A1)* | `POST /users/login` with seeded customer; call `GET /users/me` with the bearer token | Login `200` with `token_type` `bearer`, non-empty `access_token`, `expires_in > 0`; `/users/me` `200` with Jane Doe's email/name |
| API-LOGIN-02 | P1 | API | A3 | Register a throwaway user, then `POST /users/login` with a wrong password; also login with an unknown email | Both return `401 {"error":"Unauthorized"}` and no token |
| API-LOGIN-03 | P2 | API | A3 | `GET /users/me` with no `Authorization` header | `401 {"message":"Unauthorized"}` |
| DB-LOGIN-01 | P1 | DB | A3 *(existing A1)* | Query seeded customer by email and count `products` | Customer row is Jane Doe with `role = user`; product count > 0 |
| UI-LOGIN-01 | P1 | UI | A4 *(existing A1)* | Open `/auth/login`, fill `email`/`password` with seeded customer, click `login-submit` | Redirect to `/account`; `nav-menu` contains "Jane Doe"; `nav-sign-in` absent |
| UI-LOGIN-02 | P2 | UI | A4 | Login with unknown email and wrong password | Remains on `/auth/login`; `login-error` visible with text "Invalid email or password" |
| UI-LOGIN-03 | P3 | UI | A4 | Login as seeded customer, open `nav-menu`, click `nav-sign-out` | Redirect to `/auth/login`; `nav-sign-in` visible; `nav-menu` absent |

### 6.2 Product search and filtering

| ID | Pri | Layer | Milestone | Test case & data | Expected result |
|---|---|---|---|---|---|
| API-SEARCH-01 | P1 | API | A3 | `GET /products/search?q=pliers` | `200`; `total = 4`; 4 items; every name/description contains "pliers" case-insensitively (Combination Pliers, Pliers, Long Nose Pliers, Slip Joint Pliers) |
| API-SEARCH-02 | P2 | API | A3 | `GET /products/search?q=zzz-no-match-<unique>` | `200`; `data = []`; `total = 0` |
| API-FILTER-01 | P1 | API | A3 | Resolve `Pliers` category id from `GET /categories/tree`; `GET /products?by_category=<id>&page=1` | `200`; `total = 5`; every returned item's `category.id` equals the requested id |
| API-FILTER-02 | P2 | API | A3 | `GET /products?between=price,10,30` across pages 1..`last_page` | `200`; `total = 22`; every item has `10 <= price <= 30` |
| API-FILTER-03 | P2 | API | A3 | `GET /products?sort=price,desc&page=1` | `200`; 9 items; prices are non-increasing across the page |
| DB-PRODUCT-01 | P2 | DB | A3 | SQL over `products` joined to `brands` and `categories` | 0 products with missing brand/category; 0 with `price <= 0`; total products > 0 (stock is not asserted non-negative — see §7 item 7) |
| UI-SEARCH-01 | P1 | UI | A4 | Type `pliers` in `search-query`, click `search-submit` | `search-caption` "Searched for: pliers"; `search-result-count` "4 products found for 'pliers'"; 4 product cards; all names contain "Pliers" |
| UI-SEARCH-02 | P2 | UI | A4 | Search for a unique non-existent term | `search-result-count` "0 products found for '<term>'"; `search-caption` shows the term; 0 product cards |
| UI-FILTER-01 | P1 | UI | A4 | Check the `Pliers` category checkbox (`category-<id>`) on the home page | 5 product cards with names exactly {Combination Pliers, Pliers, Bolt Cutters, Long Nose Pliers, Slip Joint Pliers} |
| UI-FILTER-02 | P2 | UI | A4 | Select sort option `price,desc` ("Price (High - Low)") | 9 displayed product prices are in non-increasing order (first $89.55, last $46.50 in current seed) |

### 6.3 Cart

| ID | Pri | Layer | Milestone | Test case & data | Expected result |
|---|---|---|---|---|---|
| API-CART-01 | P1 | API | A3 | `POST /carts`; add first non-rental product with `quantity: 2`; `GET /carts/{id}` | Cart create `201 {"id": ...}`; add `200 {"result":"item added or updated"}`; cart has 1 `cart_items` entry with quantity 2 and matching `product_id`, product name/price |
| API-CART-02 | P1 | API | A3 | Fresh cart with product quantity 1; `PUT /carts/{cartId}/product/quantity` with `quantity: 3`; `GET` cart | Update `200`; cart item quantity is 3 |
| API-CART-03 | P2 | API | A3 | Fresh cart with one product; `DELETE /carts/{cartId}/product/{productId}`; then `DELETE /carts/{cartId}`; then `GET /carts/{cartId}` | Item delete `204` and `cart_items` empty; cart delete `204`; final GET `404 {"message":"Requested item not found"}` |
| DB-CART-01 | P2 | DB | A3 | Create cart and add product quantity 2 through the API, then query DB | `carts` row exists for the id; `cart_items` has one row with matching `cart_id`, `product_id` and `quantity = 2` |
| UI-CART-01 | P1 | UI | A4 | Resolve an in-stock non-rental product via API, open its product page, click `add-to-cart`, open `/checkout` | `nav-cart`/`cart-quantity` badge = 1; `product-title` contains the product name; `product-price`, `line-price`, `cart-total` show that product's price formatted `$x.xx` (see §7 item 8) |
| UI-CART-02 | P2 | UI | A4 | On `/checkout` with an in-stock product, fill `product-quantity` with 2 and press Enter | `cart-quantity` badge = 2; `line-price` and `cart-total` show 2 × product price |

### 6.4 Checkout

| ID | Pri | Layer | Milestone | Test case & data | Expected result |
|---|---|---|---|---|---|
| API-CHECKOUT-01 | P1 | API | A3 | Fresh cart with first product quantity 2; get address from `GET /postcode-lookup?country=Austria&postcode=1010&house_number=1`; `POST /invoices/guest` with that billing address, unique guest email/names, `payment_method: cash-on-delivery`, `payment_details: {}` | `201` *(observed; OpenAPI lists 200 — see §7)*; `invoice_number` matches `^INV-\d+$`; `user_id` is null; `subtotal == total == round(price × 2, 2)` (28.30) |
| API-CHECKOUT-02 | P1 | API | A3 | Register throwaway user, login; fresh cart with first product quantity 2; lookup address; `POST /invoices` with bearer token; `GET /invoices/{id}` with token | Register `201` with `id`; invoice `201`; `user_id` equals registered id; `invoice_number` matches pattern; `total == price × 2`; GET invoice `200` with same number/total |
| API-CHECKOUT-03 | P2 | API | A3 | Fresh cart with item; use lookup address but replace `billing_city` with "Wrong City"; submit guest or authenticated invoice | `422`; `errors.billing_country` contains "The billing_country does not match the entered address. The city does not belong to the selected country." |
| API-CHECKOUT-04 | P2 | API | A3 | `POST /invoices` with a valid payload and no token; then with a throwaway user's token and `cart_id: "doesnotexist"` | No token → `401 {"message":"Unauthorized"}`; unknown cart → `404 {"message":"Requested item not found"}` |
| DB-CHECKOUT-01 | P1 | DB | A3 | Perform a guest cash-on-delivery checkout via API, then query DB by `invoice_number` | `invoices` row has `user_id IS NULL`, matching `subtotal`/`total`, `status = AWAITING_FULFILLMENT`; `invoice_items` row has product, quantity 2, unit price; `payments` row has `payment_method = cash-on-delivery` and `payment_details_type = App\Models\PaymentCashOnDeliveryDetails`; `payment_cash_on_delivery_details` row matches `payment_details_id` |
| DB-CHECKOUT-02 | P2 | DB | A3 | Register throwaway user, complete authenticated checkout via API, query DB by `invoice_number` | `invoices.user_id` equals the registered user's id; totals equal `unit_price × quantity`; linked `payments` row exists |
| UI-CHECKOUT-01 | P2 | UI | A4 | Add an in-stock product → `/checkout` → `proceed-1` → `Continue as Guest` tab → fill unique guest details → `guest-submit` → `proceed-2-guest`; select country Austria, fill `postal_code` 1010 and `house_number` 1 | After address lookup completes, `street`, `city` and `state` are non-empty; `postal_code` = 1010 and `house_number` = 1 are preserved |
| UI-CHECKOUT-02 | P1 | UI | A4 | Continue from UI-CHECKOUT-01 through `proceed-3`; select `payment-method` `cash-on-delivery`; click `finish`, then click `finish` again | First click shows `payment-success-message` "Payment was successful"; second click creates the order; page shows "Thanks for your order! Your invoice number is INV-…"; `nav-cart` and `cart-quantity` disappear |
| UI-CHECKOUT-03 | P2 | UI | A4 | Reach the payment step as above, before choosing a payment method | `finish` button is disabled; after selecting `cash-on-delivery` it becomes enabled |

## 7. Verified deviations and decisions for owner review

1. **Invoice status code mismatch:** `POST /invoices/guest` and `POST /invoices` return
   **`201`** in the running app, while the OpenAPI document lists only `200`. The plan
   asserts the observed `201` and records the documentation mismatch; it does not weaken
   the status assertion. Owner input welcome on whether to file this as a
   documentation defect; filed in A7 as issue #22 (see [defects.md](defects.md)).
2. **Stale cache after re-seeding (fixed in this PR):** re-running `migrate:fresh --seed`
   leaves cached `/brands` and `/categories/tree` IDs from the previous seed, which breaks
   brand/category filters. `scripts/start_app.sh` now runs `php artisan cache:clear` after
   seeding. Category/brand tests resolve IDs from the API at runtime and never hard-code
   ULIDs.
3. **Product listings exclude rentals by default:** `GET /products` returns 50 products
   (the DB has 53; 3 are rentals). Tests use non-rental products and do not assume DB count
   equals API total.
4. **Postcode lookup values vary:** the lookup response is used immediately for checkout
   address fields; tests do not hard-code street/city/state values.
5. **Throwaway user passwords:** registration rejects passwords found in data leaks, so
   the test-data helper generates a random strong password per user.
6. **UI checkout is two-step:** the first `Confirm` click validates payment
   (`POST /payment/check`) and the second creates the invoice. UI-CHECKOUT-02 follows the
   observed flow rather than assuming a single click.
7. **Order side effects (revised during A3):** stock is decremented **asynchronously**
   by the app's cron/queue (`invoice:generate` + `queue:work`), not immediately in the
   invoice response. The app does not block ordering beyond available stock, so repeated
   checkout tests can drive `products.stock` negative (observed Combination Pliers
   23 → negative; out-of-stock products can be added and ordered). DB-PRODUCT-01 was
   therefore corrected during A3 to assert referential integrity and `price > 0` rather
   than `stock >= 0`. The overselling behaviour is recorded as a **defect candidate** in
   `docs/environment.md` (deviation 5) for the A7 defect-filing check-in; filed in A7
   as issue #21 (see [defects.md](defects.md)). The API cart
   still returns `200` immediately after order creation; the UI clears its local cart
   badge.
8. **UI cart/checkout product selection (revised during A4):** the UI disables
   `add-to-cart` for products with zero/negative stock (observed on Combination Pliers
   after repeated A3 checkout runs), while the API still allows overselling. UI cart and
   checkout tests therefore resolve an in-stock non-rental product via
   `GET /products` at runtime and derive expected price text from that product's catalog
   price, instead of hard-coding Combination Pliers/$14.15. All steps and assertions are
   otherwise unchanged. Also, the UI search form did not return results for a 45-character
   query during exploration (API returned `200` with 0 results); UI-SEARCH-02 uses a
   shorter unique term. Filed in A7 as issue #23 (see [defects.md](defects.md)).

## 8. Entry/exit criteria

**Entry:** app running at pinned commit via `scripts/start_app.sh`; owner has approved
this plan (section 9).

**Exit for A3:** 20 API/DB tests (including the 2 A1 smoke tests) pass in three
consecutive identical runs on the normal `sprint5` app; each test is self-contained.

**Exit for A4:** 12 UI tests (including the A1 smoke test) pass headless; each new test
is demonstrated able to fail for the right reason before being kept.

## 9. Owner approval checklist

- [ ] Scope (login, search/filtering, cart, checkout) matches expectations
- [ ] 32 cases and their priorities are approved
- [ ] A3 (20 API/DB tests) and A4 (12 UI tests) split is approved
- [ ] Expected results in §6 are accepted, including deviations in §7
- [ ] Owner approves starting A3 implementation
