import uuid

import pytest

from clients.data_factory import find_category_id


@pytest.mark.api
def test_search_products_by_keyword(api_client):
    """API-SEARCH-01: searching 'pliers' returns the matching product set."""
    response = api_client.search_products("pliers")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 4
    assert len(body["data"]) == 4
    for product in body["data"]:
        searchable = f"{product['name']} {product['description']}".lower()
        assert "pliers" in searchable, product["name"]


@pytest.mark.api
def test_search_products_without_matches_returns_empty_result(api_client):
    """API-SEARCH-02: a non-matching query returns an empty paginated result."""
    query = f"zzz-no-match-{uuid.uuid4().hex}"
    response = api_client.search_products(query)
    assert response.status_code == 200
    body = response.json()
    assert body["data"] == []
    assert body["total"] == 0


@pytest.mark.api
def test_filter_products_by_category(api_client):
    """API-FILTER-01: category filter returns only products in that category."""
    tree_response = api_client.get_categories_tree()
    assert tree_response.status_code == 200
    category_id = find_category_id(tree_response.json(), "Pliers")

    response = api_client.get_products({"by_category": category_id, "page": 1})
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 5
    assert len(body["data"]) == 5
    for product in body["data"]:
        assert product["category"]["id"] == category_id


@pytest.mark.api
def test_filter_products_by_price_range(api_client):
    """API-FILTER-02: between=price,10,30 keeps every price inside the range."""
    first_response = api_client.get_products({"between": "price,10,30", "page": 1})
    assert first_response.status_code == 200
    first_page = first_response.json()
    assert first_page["total"] == 22

    collected = 0
    for page in range(1, first_page["last_page"] + 1):
        response = api_client.get_products(
            {"between": "price,10,30", "page": page}
        )
        assert response.status_code == 200
        body = response.json()
        for product in body["data"]:
            assert 10 <= float(product["price"]) <= 30, product["name"]
        collected += len(body["data"])

    assert collected == first_page["total"]


@pytest.mark.api
def test_sort_products_by_price_descending(api_client):
    """API-FILTER-03: sort=price,desc returns non-increasing prices."""
    response = api_client.get_products({"sort": "price,desc", "page": 1})
    assert response.status_code == 200
    products = response.json()["data"]
    assert len(products) == 9
    prices = [float(product["price"]) for product in products]
    assert prices == sorted(prices, reverse=True)
