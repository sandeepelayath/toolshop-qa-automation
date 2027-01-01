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
        self.error_message = self.test_id("login-error")

    def open(self) -> "LoginPage":
        self.goto("/auth/login")
        expect(self.login_form).to_be_visible()
        return self

    def fill_credentials(self, email: str, password: str) -> None:
        self.email_input.fill(email)
        self.password_input.fill(password)

    def submit(self) -> None:
        self.submit_button.click()

    def attempt_login(self, email: str, password: str) -> None:
        self.fill_credentials(email, password)
        self.submit()

    def login(self, email: str, password: str) -> None:
        self.fill_credentials(email, password)
        self.submit()
        expect(self.page).to_have_url(re.compile(r"/account$"))
