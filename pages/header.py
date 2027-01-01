"""Header/navigation component shared across storefront pages."""

from __future__ import annotations

import re

from playwright.sync_api import Page, expect

from pages.base_page import BasePage


class Header(BasePage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.nav_menu = self.test_id("nav-menu")
        self.nav_sign_in = self.test_id("nav-sign-in")
        self.nav_sign_out = self.test_id("nav-sign-out")
        self.nav_cart = self.test_id("nav-cart")
        self.cart_quantity = self.test_id("cart-quantity")

    def sign_out(self) -> None:
        self.nav_menu.click()
        expect(self.nav_sign_out).to_be_visible()
        self.nav_sign_out.click()
        expect(self.page).to_have_url(re.compile(r"/auth/login$"))
