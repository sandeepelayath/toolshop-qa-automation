import pytest
from playwright.sync_api import expect

from clients.data_factory import in_stock_product, unique_email
from pages.checkout_page import CheckoutPage
from pages.header import Header
from pages.product_page import ProductPage


def _add_in_stock_product_and_open_checkout(page, api_client) -> CheckoutPage:
    product = in_stock_product(api_client)
    ProductPage(page).open(product["id"]).add_to_cart()
    return CheckoutPage(page).start_guest_checkout(unique_email("ui.guest"))


@pytest.mark.ui
def test_guest_address_lookup_fills_billing_fields(page, api_client):
    """UI-CHECKOUT-01: postcode lookup auto-fills street, city and state."""
    checkout = _add_in_stock_product_and_open_checkout(page, api_client)

    checkout.fill_address(country_label="Austria", postal_code="1010", house_number="1")

    expect(checkout.street).not_to_have_value("")
    expect(checkout.city).not_to_have_value("")
    expect(checkout.state).not_to_have_value("")
    expect(checkout.postal_code).to_have_value("1010")
    expect(checkout.house_number).to_have_value("1")


@pytest.mark.ui
def test_guest_cash_on_delivery_checkout_completes_order(page, api_client):
    """UI-CHECKOUT-02: guest COD checkout validates payment and creates invoice."""
    checkout = _add_in_stock_product_and_open_checkout(page, api_client)
    checkout.fill_address(country_label="Austria", postal_code="1010", house_number="1")
    expect(checkout.street).not_to_have_value("")

    checkout.proceed_to_payment()
    checkout.select_payment_method("cash-on-delivery")

    checkout.finish()
    expect(checkout.payment_success_message).to_be_visible()
    expect(checkout.payment_success_message).to_have_text("Payment was successful")

    checkout.finish()
    expect(checkout.order_confirmation).to_be_visible()

    header = Header(page)
    expect(header.nav_cart).to_have_count(0)
    expect(header.cart_quantity).to_have_count(0)


@pytest.mark.ui
def test_payment_method_required_to_enable_confirm(page, api_client):
    """UI-CHECKOUT-03: Confirm is disabled until a payment method is selected."""
    checkout = _add_in_stock_product_and_open_checkout(page, api_client)
    checkout.fill_address(country_label="Austria", postal_code="1010", house_number="1")
    expect(checkout.street).not_to_have_value("")

    checkout.proceed_to_payment()

    expect(checkout.finish_button).to_be_disabled()
    checkout.select_payment_method("cash-on-delivery")
    expect(checkout.finish_button).to_be_enabled()
