import pytest

from clients.data_factory import unique_email


@pytest.mark.api
def test_login_rejects_wrong_password_and_unknown_email(api_client, throwaway_user):
    """API-LOGIN-02: invalid credentials are rejected with 401 and no token."""
    wrong_password = api_client.login(throwaway_user["email"], "WrongPass@123!")
    assert wrong_password.status_code == 401
    assert wrong_password.json() == {"error": "Unauthorized"}
    assert "access_token" not in wrong_password.json()

    unknown_email = api_client.login(unique_email("unknown"), "WrongPass@123!")
    assert unknown_email.status_code == 401
    assert unknown_email.json() == {"error": "Unauthorized"}
    assert "access_token" not in unknown_email.json()


@pytest.mark.api
def test_me_requires_bearer_token(api_client):
    """API-LOGIN-03: protected profile endpoint rejects unauthenticated calls."""
    response = api_client.request("GET", "/users/me")
    assert response.status_code == 401
    assert response.json() == {"message": "Unauthorized"}
