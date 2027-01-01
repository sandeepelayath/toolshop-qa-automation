"""Home / product listing page object (search, filter, sort)."""

from __future__ import annotations

from playwright.sync_api import Page, expect

from pages.base_page import BasePage


class ProductListPage(BasePage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.search_query = self.test_id("search-query")
        self.search_submit = self.test_id("search-submit")
        self.search_reset = self.test_id("search-reset")
        self.search_caption = self.test_id("search-caption")
        self.search_result_count = self.test_id("search-result-count")
        self.sort_select = self.test_id("sort")
        self.product_names = self.test_id("product-name")
        self.product_prices = self.test_id("product-price")

    def open(self) -> "ProductListPage":
        self.goto("/")
        expect(self.search_query).to_be_visible()
        expect(self.sort_select).to_be_visible()
        return self

    def search(self, term: str) -> None:
        self.search_query.fill(term)
        self.search_submit.click()

    def filter_by_category(self, category_id: str) -> None:
        self.test_id(f"category-{category_id}").check()

    def select_sort(self, value: str) -> None:
        self.sort_select.select_option(value)

    def product_names_list(self) -> list[str]:
        return [name.strip() for name in self.product_names.all_inner_texts()]

    def product_prices_list(self) -> list[str]:
        return [price.strip() for price in self.product_prices.all_inner_texts()]
