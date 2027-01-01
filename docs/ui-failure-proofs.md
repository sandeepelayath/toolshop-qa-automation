# A4 UI failure proofs

Each new UI test was verified able to fail for the right reason before being kept.
Method: for each test, one expectation was temporarily mutated to a wrong value, the
single test was run headless with `./scripts/run_tests.sh -q <file>::<test>`, the failure
was recorded, and the file was restored. After restoring all files the full UI suite
passed again (12 passed).

| Test | Mutation | Observed failure |
|---|---|---|
| `test_invalid_login_shows_error` | Expected error text → `WRONG MESSAGE` | `Locator expected to have text 'WRONG MESSAGE'` / Actual `Invalid email or password` |
| `test_customer_can_sign_out` | Expected URL regex → `/account$` | `Page URL expected to be 're.compile('/account$')'` / Actual `/auth/login` |
| `test_search_products_by_keyword` | Expected count text `5 products found for 'pliers'` | Actual `4 products found for 'pliers'` |
| `test_search_without_matches_shows_no_results` | Expected count text `1 products found for '<term>'` | Actual `0 products found for '<term>'` |
| `test_filter_by_category_shows_matching_products` | Expected set `Bolt Cutters` → `Not A Real Product` | Set comparison failed (`{'Bolt Cutters', ...} != {'Not A Real Product', ...}`) |
| `test_sort_products_by_price_descending` | Expected first price → `$0.01` | Locator expected `$0.01` / Actual `$89.55` |
| `test_add_product_to_cart_shows_cart_details` | Expected `product-title` contains `Nonexistent Product` | Locator expected to contain `Nonexistent Product` / Actual product name |
| `test_update_cart_item_quantity` | Expected double price computed as 3× unit price | Locator expected 3× price / Actual 2× price |
| `test_guest_address_lookup_fills_billing_fields` | Expected city → `Nonexistent City` | Locator expected `Nonexistent City` / Actual lookup city |
| `test_guest_cash_on_delivery_checkout_completes_order` | Expected payment message → `Payment failed` | Locator expected `Payment failed` / Actual `Payment was successful` |
| `test_payment_method_required_to_enable_confirm` | Expected finish button enabled before payment method | `Locator expected to be enabled` / Actual `disabled` |

All mutations were reverted; no weakened expectations remain in the committed tests.
