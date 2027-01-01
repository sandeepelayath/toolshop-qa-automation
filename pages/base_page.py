"""Base class for Playwright page objects."""

from __future__ import annotations

from playwright.sync_api import Locator, Page

from config import settings


class BasePage:
    def __init__(self, page: Page) -> None:
        self.page = page

    def goto(self, path: str = "/") -> None:
        # The Angular app bootstraps and fetches catalog data after the initial
        # document load; waiting for network idle avoids interacting before the
        # page's event handlers and data are ready.
        self.page.goto(f"{settings.UI_BASE_URL}{path}", wait_until="networkidle")

    def test_id(self, value: str) -> Locator:
        """Locate by the application's data-test attribute."""
        return self.page.get_by_test_id(value)
