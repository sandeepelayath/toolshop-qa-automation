from decimal import Decimal

import pytest
from playwright.sync_api import expect

from clients.data_factory import in_stock_product
from pages.checkout_page import CheckoutPage
from pages.header import Header
from pages.product_page import ProductPage


def _price_text(amount: Decimal) -> str:
    return f"${amount:.2f}"


@pytest.mark.ui
def test_add_product_to_cart_shows_cart_details(page, api_client):
    """UI-CART-01: adding an in-stock product updates header and cart details."""
    product = in_stock_product(api_client)
    expected_price = _price_text(Decimal(str(product["price"])))

    product_page = ProductPage(page).open(product["id"])
    expect(product_page.product_name).to_have_text(product["name"])
    header = Header(page)
    expect(header.nav_cart).to_have_count(0)

    product_page.add_to_cart()
    expect(header.cart_quantity).to_have_text("1")
    expect(header.nav_cart).to_be_visible()

    checkout = CheckoutPage(page).open()
    expect(checkout.product_title).to_contain_text(product["name"])
    expect(checkout.product_quantity).to_have_value("1")
    expect(checkout.product_price).to_have_text(expected_price)
    expect(checkout.line_price).to_have_text(expected_price)
    expect(checkout.cart_total).to_have_text(expected_price)


@pytest.mark.ui
def test_update_cart_item_quantity(page, api_client):
    """UI-CART-02: setting quantity to 2 updates badge, line price and total."""
    product = in_stock_product(api_client)
    unit_price = Decimal(str(product["price"]))
    double_price = _price_text(unit_price * 2)

    ProductPage(page).open(product["id"]).add_to_cart()
    checkout = CheckoutPage(page).open()
    expect(checkout.product_quantity).to_have_value("1")

    checkout.update_quantity(2)

    expect(checkout.product_quantity).to_have_value("2")
    expect(checkout.cart_quantity_badge).to_have_text("2")
    expect(checkout.line_price).to_have_text(double_price)
    expect(checkout.cart_total).to_have_text(double_price)
