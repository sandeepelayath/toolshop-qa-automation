"""Thin HTTP client for the Toolshop REST API.

All API tests go through this client so base URL, headers, timeouts and
authentication live in one place.
"""

from __future__ import annotations

from typing import Any

import requests

from config import settings


class ApiClient:
    def __init__(self, base_url: str | None = None, timeout: int | None = None) -> None:
        self.base_url = (base_url or settings.API_BASE_URL).rstrip("/")
        self.timeout = timeout or settings.HTTP_TIMEOUT_SECONDS
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json"})

    @staticmethod
    def _auth_headers(token: str | None) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"} if token else {}

    def request(self, method: str, path: str, **kwargs: Any) -> requests.Response:
        kwargs.setdefault("timeout", self.timeout)
        return self.session.request(method, f"{self.base_url}{path}", **kwargs)

    # --- Users / authentication -------------------------------------------------

    def register(self, payload: dict[str, Any]) -> requests.Response:
        return self.request("POST", "/users/register", json=payload)

    def login(self, email: str, password: str) -> requests.Response:
        return self.request(
            "POST", "/users/login", json={"email": email, "password": password}
        )

    def get_me(self, token: str) -> requests.Response:
        return self.request("GET", "/users/me", headers=self._auth_headers(token))

    # --- Catalog ----------------------------------------------------------------

    def get_products(self, params: dict[str, Any] | None = None) -> requests.Response:
        return self.request("GET", "/products", params=params)

    def search_products(self, query: str, page: int | None = None) -> requests.Response:
        params: dict[str, Any] = {"q": query}
        if page is not None:
            params["page"] = page
        return self.request("GET", "/products/search", params=params)

    def get_product(self, product_id: str) -> requests.Response:
        return self.request("GET", f"/products/{product_id}")

    def get_brands(self) -> requests.Response:
        return self.request("GET", "/brands")

    def get_categories_tree(self) -> requests.Response:
        return self.request("GET", "/categories/tree")

    def postcode_lookup(
        self, country: str, postcode: str, house_number: str
    ) -> requests.Response:
        return self.request(
            "GET",
            "/postcode-lookup",
            params={
                "country": country,
                "postcode": postcode,
                "house_number": house_number,
            },
        )

    # --- Cart -------------------------------------------------------------------

    def create_cart(self) -> requests.Response:
        return self.request("POST", "/carts")

    def add_item(self, cart_id: str, product_id: str, quantity: int) -> requests.Response:
        return self.request(
            "POST",
            f"/carts/{cart_id}",
            json={"product_id": product_id, "quantity": quantity},
        )

    def get_cart(self, cart_id: str) -> requests.Response:
        return self.request("GET", f"/carts/{cart_id}")

    def update_item_quantity(
        self, cart_id: str, product_id: str, quantity: int
    ) -> requests.Response:
        return self.request(
            "PUT",
            f"/carts/{cart_id}/product/quantity",
            json={"product_id": product_id, "quantity": quantity},
        )

    def delete_cart_item(self, cart_id: str, product_id: str) -> requests.Response:
        return self.request("DELETE", f"/carts/{cart_id}/product/{product_id}")

    def delete_cart(self, cart_id: str) -> requests.Response:
        return self.request("DELETE", f"/carts/{cart_id}")

    # --- Checkout / invoices -----------------------------------------------------

    def payment_check(self, payload: dict[str, Any]) -> requests.Response:
        return self.request("POST", "/payment/check", json=payload)

    def create_guest_invoice(self, payload: dict[str, Any]) -> requests.Response:
        return self.request("POST", "/invoices/guest", json=payload)

    def create_invoice(
        self, payload: dict[str, Any], token: str | None = None
    ) -> requests.Response:
        return self.request(
            "POST", "/invoices", json=payload, headers=self._auth_headers(token)
        )

    def get_invoice(self, invoice_id: str, token: str) -> requests.Response:
        return self.request(
            "GET", f"/invoices/{invoice_id}", headers=self._auth_headers(token)
        )

    def get_invoices(self, token: str) -> requests.Response:
        return self.request("GET", "/invoices", headers=self._auth_headers(token))

    def close(self) -> None:
        self.session.close()
