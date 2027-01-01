"""Checkout page object covering cart, guest sign-in, address and payment steps."""

from __future__ import annotations

import re

from playwright.sync_api import Page, expect

from pages.base_page import BasePage


class CheckoutPage(BasePage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)
        # Step 1 — cart
        self.product_title = self.test_id("product-title")
        self.product_quantity = self.test_id("product-quantity")
        self.product_price = self.test_id("product-price")
        self.line_price = self.test_id("line-price")
        self.cart_total = self.test_id("cart-total")
        self.cart_quantity_badge = self.test_id("cart-quantity")
        self.proceed_1 = self.test_id("proceed-1")
        # Step 2 — sign in / guest
        self.guest_tab = page.get_by_role("tab", name="Continue as Guest")
        self.guest_email = self.test_id("guest-email")
        self.guest_first_name = self.test_id("guest-first-name")
        self.guest_last_name = self.test_id("guest-last-name")
        self.guest_submit = self.test_id("guest-submit")
        self.proceed_2_guest = self.test_id("proceed-2-guest")
        # Step 3 — billing address
        self.country = self.test_id("country")
        self.postal_code = self.test_id("postal_code")
        self.house_number = self.test_id("house_number")
        self.street = self.test_id("street")
        self.city = self.test_id("city")
        self.state = self.test_id("state")
        self.proceed_3 = self.test_id("proceed-3")
        # Step 4 — payment
        self.payment_method = self.test_id("payment-method")
        self.finish_button = self.test_id("finish")
        self.payment_success_message = self.test_id("payment-success-message")
        self.order_confirmation = page.get_by_text(
            re.compile(r"Thanks for your order! Your invoice number is INV-\d+\.")
        )

    def open(self) -> "CheckoutPage":
        self.goto("/checkout")
        expect(self.proceed_1).to_be_visible()
        return self

    def update_quantity(self, quantity: int) -> None:
        self.product_quantity.fill(str(quantity))
        self.product_quantity.press("Enter")

    def start_guest_checkout(
        self,
        guest_email: str,
        first_name: str = "Guest",
        last_name: str = "Tester",
    ) -> "CheckoutPage":
        self.open()
        self.proceed_1.click()
        self.guest_tab.click()
        expect(self.guest_email).to_be_visible()
        self.guest_email.fill(guest_email)
        self.guest_first_name.fill(first_name)
        self.guest_last_name.fill(last_name)
        self.guest_submit.click()
        expect(self.proceed_2_guest).to_be_visible()
        self.proceed_2_guest.click()
        expect(self.country).to_be_visible()
        return self

    def fill_address(
        self,
        country_label: str = "Austria",
        postal_code: str = "1010",
        house_number: str = "1",
    ) -> None:
        self.country.select_option(label=country_label)
        self.postal_code.fill(postal_code)
        self.house_number.fill(house_number)

    def proceed_to_payment(self) -> None:
        self.proceed_3.click()
        expect(self.payment_method).to_be_visible()

    def select_payment_method(self, method: str) -> None:
        self.payment_method.select_option(method)

    def finish(self) -> None:
        self.finish_button.click()
