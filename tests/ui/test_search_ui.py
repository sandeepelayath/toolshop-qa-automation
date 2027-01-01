import uuid
from decimal import Decimal

import pytest
from playwright.sync_api import expect

from clients.data_factory import find_category_id
from pages.product_list_page import ProductListPage


@pytest.mark.ui
def test_search_products_by_keyword(page):
    """UI-SEARCH-01: searching for pliers lists the matching products."""
    list_page = ProductListPage(page).open()
    list_page.search("pliers")

    expect(list_page.search_caption).to_have_text("Searched for: pliers")
    expect(list_page.search_result_count).to_have_text(
        "4 products found for 'pliers'"
    )
    expect(list_page.product_names).to_have_count(4)
    names = list_page.product_names_list()
    assert all("pliers" in name.lower() for name in names), names


@pytest.mark.ui
def test_search_without_matches_shows_no_results(page):
    """UI-SEARCH-02: a term with no matches shows zero results and no cards."""
    term = f"zzz-no-match-{uuid.uuid4().hex[:8]}"
    list_page = ProductListPage(page).open()
    list_page.search(term)

    expect(list_page.search_caption).to_have_text(f"Searched for: {term}")
    expect(list_page.search_result_count).to_have_text(
        f"0 products found for '{term}'"
    )
    expect(list_page.product_names).to_have_count(0)


@pytest.mark.ui
def test_filter_by_category_shows_matching_products(page, api_client):
    """UI-FILTER-01: checking Pliers returns exactly the five Pliers products."""
    tree_response = api_client.get_categories_tree()
    assert tree_response.status_code == 200
    category_id = find_category_id(tree_response.json(), "Pliers")

    list_page = ProductListPage(page).open()
    list_page.filter_by_category(category_id)

    expect(list_page.product_names).to_have_count(5)
    names = list_page.product_names_list()
    assert set(names) == {
        "Combination Pliers",
        "Pliers",
        "Bolt Cutters",
        "Long Nose Pliers",
        "Slip Joint Pliers",
    }


@pytest.mark.ui
def test_sort_products_by_price_descending(page):
    """UI-FILTER-02: Price (High - Low) sorts the displayed page descending."""
    list_page = ProductListPage(page).open()
    list_page.select_sort("price,desc")

    expect(list_page.product_names).to_have_count(9)
    expect(list_page.product_prices).to_have_count(9)
    expect(list_page.product_prices.first).to_have_text("$89.55")
    expect(list_page.product_prices.last).to_have_text("$46.50")
    prices = [
        Decimal(price.replace("$", "").replace(",", ""))
        for price in list_page.product_prices_list()
    ]
    assert prices == sorted(prices, reverse=True), prices
