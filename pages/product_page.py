"""Product detail page object."""

from __future__ import annotations

from playwright.sync_api import Page, expect

from pages.base_page import BasePage
from pages.header import Header


class ProductPage(BasePage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.product_name = self.test_id("product-name")
        self.unit_price = self.test_id("unit-price")
        self.add_to_cart_button = self.test_id("add-to-cart")

    def open(self, product_id: str) -> "ProductPage":
        self.goto(f"/product/{product_id}")
        expect(self.product_name).to_be_visible()
        return self

    def add_to_cart(self) -> None:
        expect(self.add_to_cart_button).to_be_enabled()
        self.add_to_cart_button.click()
        # Wait for the add-to-cart request to finish and update the header
        # before callers navigate to the cart page.
        expect(Header(self.page).cart_quantity).to_have_text("1")
