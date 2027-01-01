import re

import pytest
from playwright.sync_api import expect

from clients.data_factory import unique_email
from config import settings
from pages.header import Header
from pages.login_page import LoginPage


@pytest.mark.ui
def test_invalid_login_shows_error(page):
    """UI-LOGIN-02: invalid credentials stay on login page and show an error."""
    login_page = LoginPage(page).open()
    login_page.attempt_login(unique_email("unknown"), "WrongPass@123!")

    expect(page).to_have_url(re.compile(r"/auth/login$"))
    expect(login_page.error_message).to_be_visible()
    expect(login_page.error_message).to_have_text("Invalid email or password")


@pytest.mark.ui
def test_customer_can_sign_out(page):
    """UI-LOGIN-03: signing out returns to login and restores the sign-in link."""
    login_page = LoginPage(page).open()
    login_page.login(settings.CUSTOMER_EMAIL, settings.CUSTOMER_PASSWORD)

    header = Header(page)
    expect(header.nav_menu).to_be_visible()
    header.sign_out()

    expect(page).to_have_url(re.compile(r"/auth/login$"))
    expect(header.nav_sign_in).to_be_visible()
    expect(header.nav_menu).to_have_count(0)
