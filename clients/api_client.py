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

    def request(self, method: str, path: str, **kwargs: Any) -> requests.Response:
        kwargs.setdefault("timeout", self.timeout)
        return self.session.request(method, f"{self.base_url}{path}", **kwargs)

    def login(self, email: str, password: str) -> requests.Response:
        return self.request(
            "POST", "/users/login", json={"email": email, "password": password}
        )

    def get_me(self, token: str) -> requests.Response:
        return self.request(
            "GET", "/users/me", headers={"Authorization": f"Bearer {token}"}
        )

    def close(self) -> None:
        self.session.close()
