import pytest


@pytest.mark.db
def test_products_have_valid_references_and_positive_price(db_client):
    """DB-PRODUCT-01: products reference existing brands/categories and have valid prices.

    Stock is intentionally not asserted as non-negative: the app does not block
    ordering beyond available stock and its cron/queue decrements stock
    asynchronously, so repeated checkout tests can drive stock below zero. That
    behaviour is recorded as a defect candidate in docs/environment.md instead of
    being encoded as a passing invariant here.
    """
    orphans = db_client.fetch_one(
        """
        SELECT COUNT(*) AS total
        FROM products p
        LEFT JOIN brands b ON b.id = p.brand_id
        LEFT JOIN categories c ON c.id = p.category_id
        WHERE b.id IS NULL OR c.id IS NULL
        """
    )
    assert orphans is not None
    assert orphans["total"] == 0

    invalid_prices = db_client.fetch_one(
        "SELECT COUNT(*) AS total FROM products WHERE price <= 0"
    )
    assert invalid_prices is not None
    assert invalid_prices["total"] == 0

    product_count = db_client.fetch_one("SELECT COUNT(*) AS total FROM products")
    assert product_count is not None
    assert product_count["total"] > 0
