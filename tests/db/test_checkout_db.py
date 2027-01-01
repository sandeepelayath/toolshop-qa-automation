from decimal import Decimal

import pytest

from clients.data_factory import (
    build_checkout_payload,
    create_cart_with_product,
    guest_checkout,
    lookup_billing_address,
)

COD_PAYMENT_DETAILS_TYPE = r"App\Models\PaymentCashOnDeliveryDetails"


@pytest.mark.db
def test_guest_checkout_persists_invoice_payment_and_line(db_client, api_client):
    """DB-CHECKOUT-01: guest COD checkout writes invoice, line, payment and details."""
    result = guest_checkout(api_client, quantity=2)
    response = result["response"]
    assert response.status_code == 201, response.text
    invoice_body = response.json()
    product = result["product"]

    invoice = db_client.fetch_one(
        """
        SELECT id, invoice_number, user_id, subtotal, total, status
        FROM invoices
        WHERE invoice_number = %s
        """,
        (invoice_body["invoice_number"],),
    )
    assert invoice is not None
    assert invoice["id"] == invoice_body["id"]
    assert invoice["user_id"] is None
    assert invoice["status"] == "AWAITING_FULFILLMENT"
    expected_total = Decimal(str(product["price"])) * 2
    assert Decimal(invoice["subtotal"]) == expected_total
    assert Decimal(invoice["total"]) == expected_total

    items = db_client.fetch_all(
        "SELECT invoice_id, product_id, quantity, unit_price FROM invoice_items WHERE invoice_id = %s",
        (invoice["id"],),
    )
    assert len(items) == 1
    line = items[0]
    assert line["invoice_id"] == invoice["id"]
    assert line["product_id"] == product["id"]
    assert line["quantity"] == 2
    assert Decimal(line["unit_price"]) == Decimal(str(product["price"]))

    payment = db_client.fetch_one(
        """
        SELECT invoice_id, payment_method, payment_details_id, payment_details_type
        FROM payments
        WHERE invoice_id = %s
        """,
        (invoice["id"],),
    )
    assert payment is not None
    assert payment["invoice_id"] == invoice["id"]
    assert payment["payment_method"] == "cash-on-delivery"
    assert payment["payment_details_type"] == COD_PAYMENT_DETAILS_TYPE

    cod_details = db_client.fetch_one(
        "SELECT id FROM payment_cash_on_delivery_details WHERE id = %s",
        (payment["payment_details_id"],),
    )
    assert cod_details is not None
    assert cod_details["id"] == payment["payment_details_id"]


@pytest.mark.db
def test_authenticated_checkout_persists_user_link_and_totals(
    db_client, api_client, throwaway_user
):
    """DB-CHECKOUT-02: authenticated invoice is linked to the user with matching totals."""
    cart_id, product = create_cart_with_product(api_client, quantity=2)
    address = lookup_billing_address(api_client)
    payload = build_checkout_payload(cart_id, address)

    response = api_client.create_invoice(payload, throwaway_user["token"])
    assert response.status_code == 201, response.text
    invoice_body = response.json()

    invoice = db_client.fetch_one(
        "SELECT id, user_id, subtotal, total FROM invoices WHERE invoice_number = %s",
        (invoice_body["invoice_number"],),
    )
    assert invoice is not None
    assert invoice["id"] == invoice_body["id"]
    assert invoice["user_id"] == throwaway_user["id"]

    items = db_client.fetch_all(
        "SELECT quantity, unit_price FROM invoice_items WHERE invoice_id = %s",
        (invoice["id"],),
    )
    assert len(items) == 1
    line = items[0]
    assert line["quantity"] == 2
    expected_total = Decimal(line["unit_price"]) * line["quantity"]
    assert expected_total == Decimal(str(product["price"])) * 2
    assert Decimal(invoice["subtotal"]) == expected_total
    assert Decimal(invoice["total"]) == expected_total

    payment = db_client.fetch_one(
        "SELECT payment_method FROM payments WHERE invoice_id = %s",
        (invoice["id"],),
    )
    assert payment is not None
    assert payment["payment_method"] == "cash-on-delivery"
