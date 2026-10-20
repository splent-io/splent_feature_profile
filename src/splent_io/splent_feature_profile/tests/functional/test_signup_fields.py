"""With signup in the product, the sign-up asks for the name and surname.

profile registers both fields with signup's register_signup_field when it
loads, and keeps their values on the new profile when user-registered
arrives. Skipped in a product without signup, where there is no sign-up
page and accounts are opened by an administrator.
"""

import pytest

from splent_framework.db import db
from splent_io.splent_feature_auth.models import User
from splent_io.splent_feature_auth.passwords import MIN_LENGTH_FLOOR
from splent_io.splent_feature_auth.services import EMAIL_CONFIRMATION_SERVICE
from splent_io.splent_feature_profile import _ask_for_the_name_at_signup
from splent_io.splent_feature_profile.models import UserProfile

signup_forms = pytest.importorskip("splent_io.splent_feature_signup.forms")
signup_signals = pytest.importorskip("splent_io.splent_feature_signup.signals")

FORM = {"email": "ada@example.com", "password": "analytical"}

# What signup had registered when the product started, read before each
# test clears it (the product is built by the first test, not at import).
registered_at_start = {}


@pytest.fixture(autouse=True)
def signup_with_profile_only(test_app, test_client, monkeypatch):
    if "signup.show_signup_form" not in test_app.view_functions:
        pytest.skip("The product has no sign-up page.")

    registered_at_start.clear()
    registered_at_start.update(signup_forms._registered)

    # Only profile's fields: the bare sign-up, plus what profile asks for.
    monkeypatch.setattr(signup_forms, "_registered", {})
    _ask_for_the_name_at_signup()

    # No confirmation step and auth's default password policy, so a valid
    # post opens the account.
    monkeypatch.delitem(
        test_app.splent_services, EMAIL_CONFIRMATION_SERVICE, raising=False
    )
    monkeypatch.setitem(test_app.config, "AUTH_PASSWORD_MIN_LENGTH", MIN_LENGTH_FLOOR)
    monkeypatch.setitem(test_app.config, "AUTH_PASSWORD_CONFIRM", False)

    # Nobody checks the sign-up (a captcha the product installed would refuse
    # every post here). Put back as they were.
    checks = list(signup_signals.signup_submitting.receivers_for(None))
    for check in checks:
        signup_signals.signup_submitting.disconnect(check)
    try:
        yield test_client
    finally:
        for check in checks:
            signup_signals.signup_submitting.connect(check)


def _account(test_client, email="ada@example.com"):
    with test_client.application.app_context():
        return db.session.query(User).filter_by(email=email).first()


def _profile_of(test_client, email="ada@example.com"):
    with test_client.application.app_context():
        user = db.session.query(User).filter_by(email=email).one()
        return db.session.query(UserProfile).filter_by(user_id=user.id).one()


def test_profile_registered_the_name_and_surname_when_it_loaded():
    assert {"name", "surname"} <= set(registered_at_start)


def test_the_sign_up_asks_for_the_name_and_surname_first(test_client):
    html = test_client.get("/signup/").get_data(as_text=True)

    positions = [html.index(f'name="{name}"') for name in ("name", "surname", "email")]
    assert positions == sorted(positions)


def test_a_sign_up_keeps_the_name_and_surname_on_the_profile(test_client):
    response = test_client.post(
        "/signup/", data={**FORM, "name": "Ada", "surname": "Lovelace"}
    )

    assert response.status_code == 302
    profile = _profile_of(test_client)
    assert (profile.name, profile.surname) == ("Ada", "Lovelace")


def test_a_sign_up_without_a_name_is_refused(test_client):
    response = test_client.post("/signup/", data={**FORM, "surname": "Lovelace"})

    assert response.status_code == 200
    assert b"This field is required." in response.data
    assert _account(test_client) is None
