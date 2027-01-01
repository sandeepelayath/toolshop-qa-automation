"""Shared pytest fixtures.

Playwright is configured to treat data-test as the test id attribute, matching
the application's markup.
"""

from __future__ import annotations

import pytest

from clients.api_client import ApiClient
from clients.data_factory import register_and_login
from db.db_client import DbClient


@pytest.fixture(scope="session", autouse=True)
def _use_data_test_attribute(playwright):
    playwright.selectors.set_test_id_attribute("data-test")


@pytest.fixture
def api_client():
    client = ApiClient()
    yield client
    client.close()


@pytest.fixture
def db_client():
    with DbClient() as client:
        yield client


@pytest.fixture
def throwaway_user(api_client):
    """A fresh registered and logged-in user owned by the requesting test."""
    return register_and_login(api_client)
