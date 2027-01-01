import pytest
from playwright.sync_api import expect

from config import settings
from pages.login_page import LoginPage


@pytest.mark.ui
def test_customer_can_log_in_through_ui(page):
    login_page = LoginPage(page).open()
    login_page.login(settings.CUSTOMER_EMAIL, settings.CUSTOMER_PASSWORD)

    expect(page.get_by_test_id("nav-menu")).to_contain_text(
        f"{settings.CUSTOMER_FIRST_NAME} {settings.CUSTOMER_LAST_NAME}"
    )
    expect(page.get_by_test_id("nav-sign-in")).to_have_count(0)
