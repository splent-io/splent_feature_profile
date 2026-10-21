"""GET /api/v1/profile/me, the signed-in person's profile as JSON.

A form that fills in its author from the profile (a dataset's "Add myself")
calls it with fetch, so it answers JSON whatever happens: 401 for nobody
signed in, and an account without a profile gets an empty one. No answer is
cached, since it is one person's own data.
"""

from splent_framework.db import db
from splent_io.splent_feature_auth.models import User
from splent_io.splent_feature_auth.services import AuthenticationService
from splent_io.splent_feature_profile.models import UserProfile
from splent_io.splent_feature_profile.payload import register_profile_payload

URL = "/api/v1/profile/me"


def test_nobody_signed_in_gets_401_json(test_client):
    response = test_client.get(URL)

    assert response.status_code == 401
    assert response.is_json
    assert "error" in response.get_json()


def test_it_answers_the_name_surname_and_email(logged_in):
    response = logged_in.get(URL)

    assert response.status_code == 200
    assert response.get_json() == {
        "name": "Name",
        "surname": "Surname",
        "email": "user@example.com",
    }


def test_other_features_add_their_keys(logged_in):
    register_profile_payload(lambda user, profile: {"orcid": f"orcid-of-{user.id}"})
    register_profile_payload(
        lambda user, profile: {"surname_upper": profile.surname.upper()}
    )

    data = logged_in.get(URL).get_json()

    assert data["orcid"].startswith("orcid-of-")
    assert data["surname_upper"] == "SURNAME"
    assert data["email"] == "user@example.com"


def test_an_added_key_never_replaces_the_profiles_own(logged_in):
    register_profile_payload(lambda user, profile: {"name": "Someone else"})

    assert logged_in.get(URL).get_json()["name"] == "Name"


def test_an_account_without_a_profile_gets_an_empty_one(test_client):
    """An account opened from auth's accounts screen, which sends no
    user-registered, used to be answered 404 here."""
    with test_client.application.app_context():
        AuthenticationService().create_account(
            email="bare@example.com", password="test12345", role="user"
        )
    test_client.post(
        "/login", data={"email": "bare@example.com", "password": "test12345"}
    )

    response = test_client.get(URL)

    assert response.status_code == 200
    assert response.get_json() == {
        "name": "",
        "surname": "",
        "email": "bare@example.com",
    }
    with test_client.application.app_context():
        user = db.session.query(User).filter_by(email="bare@example.com").one()
        assert db.session.query(UserProfile).filter_by(user_id=user.id).count() == 1

    # Asking again finds that profile rather than making a second one.
    assert test_client.get(URL).status_code == 200
    with test_client.application.app_context():
        assert db.session.query(UserProfile).filter_by(user_id=user.id).count() == 1


def test_the_answer_is_never_cached(logged_in, test_app, monkeypatch):
    """Sent by the endpoint itself, so it holds where the framework does not
    add no-store to signed-in pages (an older framework, or a product that
    turns that rule off, as here)."""
    monkeypatch.setitem(test_app.config, "SPLENT_NO_STORE_SIGNED_IN", False)
    monkeypatch.setitem(test_app.config, "SPLENT_SECURITY_HEADERS", False)

    assert logged_in.get(URL).headers["Cache-Control"] == "no-store"


def test_the_401_is_never_cached_either(test_client):
    assert test_client.get(URL).headers["Cache-Control"] == "no-store"
