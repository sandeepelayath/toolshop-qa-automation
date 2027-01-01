import pytest

from config import settings


@pytest.mark.db
def test_seeded_customer_and_products_exist(db_client):
    customer = db_client.fetch_one(
        "SELECT email, first_name, last_name, role FROM users WHERE email = %s",
        (settings.CUSTOMER_EMAIL,),
    )
    assert customer is not None, "seeded customer was not found in users table"
    assert customer["first_name"] == settings.CUSTOMER_FIRST_NAME
    assert customer["last_name"] == settings.CUSTOMER_LAST_NAME
    assert customer["role"] == "user"

    product_count = db_client.fetch_one("SELECT COUNT(*) AS total FROM products")
    assert product_count is not None
    assert product_count["total"] > 0
