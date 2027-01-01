import pytest

from clients.data_factory import create_cart_with_product


@pytest.mark.db
def test_cart_and_items_are_persisted(db_client, api_client):
    """DB-CART-01: API cart creation and add-item are persisted in MySQL."""
    cart_id, product = create_cart_with_product(api_client, quantity=2)

    cart_row = db_client.fetch_one("SELECT id FROM carts WHERE id = %s", (cart_id,))
    assert cart_row is not None
    assert cart_row["id"] == cart_id

    items = db_client.fetch_all(
        "SELECT cart_id, product_id, quantity FROM cart_items WHERE cart_id = %s",
        (cart_id,),
    )
    assert len(items) == 1
    item = items[0]
    assert item["cart_id"] == cart_id
    assert item["product_id"] == product["id"]
    assert item["quantity"] == 2
