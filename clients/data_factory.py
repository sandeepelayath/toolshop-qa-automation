"""Test-data helpers shared by API and DB tests.

Every helper creates fresh, uniquely identified data so tests stay independent
and safe to run in any order or in parallel.
"""

from __future__ import annotations

import secrets
import uuid
from typing import Any

from clients.api_client import ApiClient


def unique_email(prefix: str = "qa") -> str:
    return f"{prefix}.{uuid.uuid4().hex[:12]}@example.com"


def random_strong_password() -> str:
    """Random password that satisfies the app's password rules.

    The app rejects passwords found in known data leaks, so a secret random
    token is used instead of a fixed password.
    """
    return f"Qa7!{secrets.token_urlsafe(12)}#9z"


def find_category_id(tree: list[dict[str, Any]], name: str) -> str:
    category_id = _find_category_id(tree, name)
    if category_id is None:
        raise LookupError(f"Category not found: {name}")
    return category_id


def _find_category_id(tree: list[dict[str, Any]], name: str) -> str | None:
    for node in tree:
        if node["name"] == name:
            return node["id"]
        child_id = _find_category_id(node.get("sub_categories", []), name)
        if child_id:
            return child_id
    return None


def register_user(api_client: ApiClient) -> dict[str, str]:
    email = unique_email("qa")
    password = random_strong_password()
    payload = {
        "first_name": "QA",
        "last_name": "Tester",
        "email": email,
        "password": password,
        "dob": "1990-01-01",
        "phone": "0123456789",
        "address": {
            "street": "Test street 1",
            "house_number": "1",
            "city": "Utrecht",
            "state": "Utrecht",
            "country": "The Netherlands",
            "postal_code": "1122AB",
        },
    }
    response = api_client.register(payload)
    if response.status_code != 201:
        raise RuntimeError(
            f"Could not register throwaway user: {response.status_code} {response.text}"
        )
    body = response.json()
    return {
        "id": body["id"],
        "email": email,
        "password": password,
    }


def login_token(api_client: ApiClient, email: str, password: str) -> str:
    response = api_client.login(email, password)
    if response.status_code != 200:
        raise RuntimeError(
            f"Could not log in throwaway user: {response.status_code} {response.text}"
        )
    return response.json()["access_token"]


def register_and_login(api_client: ApiClient) -> dict[str, str]:
    user = register_user(api_client)
    user["token"] = login_token(api_client, user["email"], user["password"])
    return user


def first_product(api_client: ApiClient) -> dict[str, Any]:
    response = api_client.get_products({"page": 1})
    if response.status_code != 200:
        raise RuntimeError(
            f"Could not fetch products: {response.status_code} {response.text}"
        )
    products = response.json()["data"]
    if not products:
        raise RuntimeError("No products returned by GET /products?page=1")
    return products[0]


def in_stock_product(api_client: ApiClient) -> dict[str, Any]:
    """Return a non-rental product that can currently be added to the cart in the UI.

    Seeded stock is shared mutable state (orders decrement it asynchronously), so
    UI tests resolve an in-stock product at runtime instead of hard-coding one.
    """
    page = 1
    while True:
        response = api_client.get_products({"page": page})
        if response.status_code != 200:
            raise RuntimeError(
                f"Could not fetch products: {response.status_code} {response.text}"
            )
        body = response.json()
        for product in body["data"]:
            if product.get("in_stock"):
                return product
        if page >= body["last_page"]:
            break
        page += 1
    raise RuntimeError("No in-stock non-rental product returned by GET /products")


def create_cart(api_client: ApiClient) -> str:
    response = api_client.create_cart()
    if response.status_code != 201:
        raise RuntimeError(
            f"Could not create cart: {response.status_code} {response.text}"
        )
    return response.json()["id"]


def create_cart_with_product(
    api_client: ApiClient,
    quantity: int = 1,
    product: dict[str, Any] | None = None,
) -> tuple[str, dict[str, Any]]:
    product = product or first_product(api_client)
    cart_id = create_cart(api_client)
    response = api_client.add_item(cart_id, product["id"], quantity)
    if response.status_code != 200:
        raise RuntimeError(
            f"Could not add item to cart: {response.status_code} {response.text}"
        )
    return cart_id, product


def lookup_billing_address(
    api_client: ApiClient,
    country: str = "Austria",
    postcode: str = "1010",
    house_number: str = "1",
) -> dict[str, str]:
    response = api_client.postcode_lookup(country, postcode, house_number)
    if response.status_code != 200:
        raise RuntimeError(
            f"Postcode lookup failed: {response.status_code} {response.text}"
        )
    data = response.json()
    return {
        "billing_street": data["street"],
        "billing_city": data["city"],
        "billing_state": data["state"],
        "billing_country": data["country"],
        "billing_postal_code": data["postcode"],
    }


def build_checkout_payload(
    cart_id: str,
    address: dict[str, str],
    *,
    guest_email: str | None = None,
    payment_method: str = "cash-on-delivery",
    payment_details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        **address,
        "payment_method": payment_method,
        "payment_details": payment_details if payment_details is not None else {},
        "cart_id": cart_id,
    }
    if guest_email is not None:
        payload.update(
            {
                "guest_email": guest_email,
                "guest_first_name": "Guest",
                "guest_last_name": "Tester",
            }
        )
    return payload


def guest_checkout(api_client: ApiClient, quantity: int = 2) -> dict[str, Any]:
    cart_id, product = create_cart_with_product(api_client, quantity=quantity)
    address = lookup_billing_address(api_client)
    payload = build_checkout_payload(
        cart_id, address, guest_email=unique_email("guest")
    )
    response = api_client.create_guest_invoice(payload)
    return {
        "response": response,
        "product": product,
        "cart_id": cart_id,
        "payload": payload,
    }


def authenticated_checkout(
    api_client: ApiClient, token: str, quantity: int = 2
) -> dict[str, Any]:
    cart_id, product = create_cart_with_product(api_client, quantity=quantity)
    address = lookup_billing_address(api_client)
    payload = build_checkout_payload(cart_id, address)
    response = api_client.create_invoice(payload, token)
    return {
        "response": response,
        "product": product,
        "cart_id": cart_id,
        "payload": payload,
    }
