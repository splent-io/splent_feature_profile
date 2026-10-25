"""The profile pages as this feature ships them, whatever the product around it.

These tests run inside a product, and the product decides things the tests
must not depend on: other features may register fields on the edit form,
add keys to /api/v1/profile/me or fill the page's slot, and the product may
speak another language. Each test starts from the bare feature instead and
adds back only what it is about. Everything is restored afterwards.
"""

import pytest

from splent_framework.db import db
from splent_framework.hooks import template_hooks
from splent_io.splent_feature_auth.models import User
from splent_io.splent_feature_profile import forms as profile_forms
from splent_io.splent_feature_profile import payload as profile_payload
from splent_io.splent_feature_profile.models import UserProfile

PROFILE_SLOTS = ("profile.edit.sections",)

EMAIL = "user@example.com"
PASSWORD = "test12345"


@pytest.fixture(autouse=True)
def profile_alone(test_app, test_client, monkeypatch):
    # No field and no payload key added by another feature.
    monkeypatch.setattr(profile_forms, "_registered", {})
    monkeypatch.setattr(profile_payload, "_contributors", [])

    # The page's own slot empty, every other slot as the product left it.
    monkeypatch.setattr(
        template_hooks,
        "_hooks",
        {
            name: list(callbacks)
            for name, callbacks in template_hooks._hooks.items()
            if name not in PROFILE_SLOTS
        },
    )

    # English, the language these tests read, offered for the length of the
    # test if the product does not offer it.
    supported = list(test_app.config.get("BABEL_SUPPORTED_LOCALES") or ["en"])
    if "en" not in supported:
        monkeypatch.setitem(
            test_app.config, "BABEL_SUPPORTED_LOCALES", [*supported, "en"]
        )
    with test_client.session_transaction() as session:
        session["locale"] = "en"

    yield test_client


@pytest.fixture
def with_profile(test_client):
    """A user with a profile, the way every test here starts."""
    with test_client.application.app_context():
        user = User(email=EMAIL, active=True)
        user.set_password(PASSWORD)
        db.session.add(user)
        db.session.commit()

        db.session.add(UserProfile(user_id=user.id, name="Name", surname="Surname"))
        db.session.commit()
    return test_client


@pytest.fixture
def logged_in(with_profile):
    """That user, signed in. The redirect is not followed: where a login
    lands is the product's home, which an app with profile and auth alone
    (the release gate's) does not have."""
    response = with_profile.post("/login", data={"email": EMAIL, "password": PASSWORD})
    assert response.status_code == 302, "Login was unsuccessful."
    assert "/login" not in response.headers["Location"], "Login was unsuccessful."
    return with_profile
