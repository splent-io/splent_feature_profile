"""GET /api/v1/profile/me, the signed-in person's profile as JSON.

A form that fills in its author from the profile (a dataset's "Add myself")
calls it with fetch, so it answers JSON whatever happens: 401 for nobody
signed in, 404 for an account without a profile.
"""

from splent_framework.db import db
from splent_io.splent_feature_auth.models import User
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


def test_an_account_without_a_profile_gets_404_json(test_client):
    with test_client.application.app_context():
        user = User(email="bare@example.com", active=True)
        user.set_password("test12345")
        db.session.add(user)
        db.session.commit()
    test_client.post(
        "/login", data={"email": "bare@example.com", "password": "test12345"}
    )

    response = test_client.get(URL)

    assert response.status_code == 404
    assert response.is_json
