import pytest

from clients.data_factory import create_cart, create_cart_with_product, first_product


@pytest.mark.api
def test_create_cart_and_add_item(api_client):
    """API-CART-01: a fresh cart accepts an item and returns it on GET."""
    product = first_product(api_client)

    cart_response = api_client.create_cart()
    assert cart_response.status_code == 201
    cart_id = cart_response.json()["id"]

    add_response = api_client.add_item(cart_id, product["id"], 2)
    assert add_response.status_code == 200
    assert add_response.json() == {"result": "item added or updated"}

    cart_response = api_client.get_cart(cart_id)
    assert cart_response.status_code == 200
    cart = cart_response.json()
    assert cart["id"] == cart_id
    assert len(cart["cart_items"]) == 1
    item = cart["cart_items"][0]
    assert item["product_id"] == product["id"]
    assert item["quantity"] == 2
    assert item["product"]["name"] == product["name"]
    assert float(item["product"]["price"]) == float(product["price"])


@pytest.mark.api
def test_update_cart_item_quantity(api_client):
    """API-CART-02: PUT quantity updates the stored quantity."""
    cart_id, product = create_cart_with_product(api_client, quantity=1)

    update_response = api_client.update_item_quantity(cart_id, product["id"], 3)
    assert update_response.status_code == 200
    assert update_response.json() == {"result": "item added or updated"}

    cart = api_client.get_cart(cart_id).json()
    assert len(cart["cart_items"]) == 1
    assert cart["cart_items"][0]["product_id"] == product["id"]
    assert cart["cart_items"][0]["quantity"] == 3


@pytest.mark.api
def test_delete_cart_item_and_cart(api_client):
    """API-CART-03: deleting item and cart returns 204; deleted cart is 404."""
    cart_id = create_cart(api_client)
    product = first_product(api_client)
    add_response = api_client.add_item(cart_id, product["id"], 1)
    assert add_response.status_code == 200

    delete_item_response = api_client.delete_cart_item(cart_id, product["id"])
    assert delete_item_response.status_code == 204

    cart_response = api_client.get_cart(cart_id)
    assert cart_response.status_code == 200
    assert cart_response.json()["cart_items"] == []

    delete_cart_response = api_client.delete_cart(cart_id)
    assert delete_cart_response.status_code == 204

    missing_response = api_client.get_cart(cart_id)
    assert missing_response.status_code == 404
    assert missing_response.json() == {"message": "Requested item not found"}
