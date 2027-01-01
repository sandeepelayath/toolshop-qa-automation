import pytest

from config import settings


@pytest.mark.api
def test_customer_can_log_in_and_read_profile(api_client):
    login_response = api_client.login(
        settings.CUSTOMER_EMAIL, settings.CUSTOMER_PASSWORD
    )
    assert login_response.status_code == 200, login_response.text

    token_data = login_response.json()
    assert token_data["token_type"].lower() == "bearer"
    assert token_data["access_token"]
    assert token_data["expires_in"] > 0

    me_response = api_client.get_me(token_data["access_token"])
    assert me_response.status_code == 200, me_response.text
    profile = me_response.json()
    assert profile["email"] == settings.CUSTOMER_EMAIL
    assert profile["first_name"] == settings.CUSTOMER_FIRST_NAME
    assert profile["last_name"] == settings.CUSTOMER_LAST_NAME
