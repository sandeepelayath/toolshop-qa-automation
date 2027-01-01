"""Base class for Playwright page objects."""

from __future__ import annotations

from playwright.sync_api import Locator, Page

from config import settings


class BasePage:
    def __init__(self, page: Page) -> None:
        self.page = page

    def goto(self, path: str = "/") -> None:
        self.page.goto(f"{settings.UI_BASE_URL}{path}", wait_until="domcontentloaded")

    def test_id(self, value: str) -> Locator:
        """Locate by the application's data-test attribute."""
        return self.page.get_by_test_id(value)
