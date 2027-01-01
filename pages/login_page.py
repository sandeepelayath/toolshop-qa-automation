"""Login page object for the Toolshop storefront."""

from __future__ import annotations

import re

from playwright.sync_api import Page, expect

from pages.base_page import BasePage


class LoginPage(BasePage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.login_form = self.test_id("login-form")
        self.email_input = self.test_id("email")
        self.password_input = self.test_id("password")
        self.submit_button = self.test_id("login-submit")

    def open(self) -> "LoginPage":
        self.goto("/auth/login")
        expect(self.login_form).to_be_visible()
        return self

    def login(self, email: str, password: str) -> None:
        self.email_input.fill(email)
        self.password_input.fill(password)
        self.submit_button.click()
        expect(self.page).to_have_url(re.compile(r"/account$"))
