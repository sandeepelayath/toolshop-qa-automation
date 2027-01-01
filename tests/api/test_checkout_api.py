import re
from decimal import Decimal

import pytest

from clients.data_factory import (
    authenticated_checkout,
    build_checkout_payload,
    create_cart_with_product,
    guest_checkout,
    lookup_billing_address,
    unique_email,
)

INVOICE_NUMBER_PATTERN = re.compile(r"^INV-\d+$")
ADDRESS_MISMATCH_MESSAGE = (
    "The billing_country does not match the entered address. "
    "The city does not belong to the selected country."
)


@pytest.mark.api
def test_guest_checkout_creates_invoice_with_matching_total(api_client):
    """API-CHECKOUT-01: guest COD checkout returns 201 with matching totals."""
    result = guest_checkout(api_client, quantity=2)
    response = result["response"]
    assert response.status_code == 201, response.text

    invoice = response.json()
    assert INVOICE_NUMBER_PATTERN.match(invoice["invoice_number"])
    assert invoice["user_id"] is None
    expected_total = Decimal(str(result["product"]["price"])) * 2
    assert Decimal(str(invoice["subtotal"])) == expected_total
    assert Decimal(str(invoice["total"])) == expected_total


@pytest.mark.api
def test_authenticated_checkout_links_invoice_to_user(api_client, throwaway_user):
    """API-CHECKOUT-02: authenticated checkout creates an invoice for the caller."""
    result = authenticated_checkout(
        api_client, throwaway_user["token"], quantity=2
    )
    response = result["response"]
    assert response.status_code == 201, response.text

    invoice = response.json()
    assert invoice["user_id"] == throwaway_user["id"]
    assert INVOICE_NUMBER_PATTERN.match(invoice["invoice_number"])
    expected_total = Decimal(str(result["product"]["price"])) * 2
    assert Decimal(str(invoice["total"])) == expected_total

    fetched = api_client.get_invoice(invoice["id"], throwaway_user["token"])
    assert fetched.status_code == 200, fetched.text
    fetched_invoice = fetched.json()
    assert fetched_invoice["invoice_number"] == invoice["invoice_number"]
    assert Decimal(str(fetched_invoice["total"])) == expected_total
    assert fetched_invoice["user_id"] == throwaway_user["id"]


@pytest.mark.api
def test_checkout_rejects_mismatched_billing_address(api_client):
    """API-CHECKOUT-03: city/country mismatch returns 422 validation error."""
    cart_id, _product = create_cart_with_product(api_client, quantity=1)
    address = lookup_billing_address(api_client)
    address["billing_city"] = "Wrong City"
    payload = build_checkout_payload(
        cart_id, address, guest_email=unique_email("guest")
    )

    response = api_client.create_guest_invoice(payload)
    assert response.status_code == 422, response.text
    body = response.json()
    assert ADDRESS_MISMATCH_MESSAGE in body["errors"]["billing_country"]


@pytest.mark.api
def test_authenticated_invoice_requires_token_and_valid_cart(
    api_client, throwaway_user
):
    """API-CHECKOUT-04: missing token is 401; unknown cart is 404."""
    cart_id, _product = create_cart_with_product(api_client, quantity=1)
    address = lookup_billing_address(api_client)
    payload = build_checkout_payload(cart_id, address)

    without_token = api_client.create_invoice(payload)
    assert without_token.status_code == 401
    assert without_token.json() == {"message": "Unauthorized"}

    unknown_cart = api_client.create_invoice(
        {**payload, "cart_id": "doesnotexist"}, throwaway_user["token"]
    )
    assert unknown_cart.status_code == 404
    assert unknown_cart.json() == {"message": "Requested item not found"}
