"""Who is signed in, in the layout.navbar.user slot of the application shell.

The shell draws the account menu's entries from the menu registry and
leaves the identity at its top to this feature, which holds the name.
"""

from flask_login import login_user

from splent_framework.db import db
from splent_framework.hooks.template_hooks import get_template_hooks
from splent_io.splent_feature_auth.models import User
from splent_io.splent_feature_profile.hooks import navbar_user
from splent_io.splent_feature_profile.models import UserProfile

# The account the with_profile fixture opens, as Name Surname.
EMAIL = "user@example.com"


def _render(test_app, email=None):
    with test_app.test_request_context("/"):
        if email is not None:
            login_user(User.query.filter_by(email=email).first())
        return str(navbar_user())


def test_the_hook_is_in_the_slot():
    assert navbar_user in get_template_hooks("layout.navbar.user")


def test_it_shows_the_initials_the_name_and_the_address(test_app, with_profile):
    html = _render(test_app, EMAIL)

    assert "Surname, Name" in html
    assert EMAIL in html
    assert ">NS</span>" in html


def test_the_divider_under_it_is_the_shells(test_app, with_profile):
    assert "dropdown-divider" not in _render(test_app, EMAIL)


def test_a_profile_without_a_name_shows_the_address_once(test_app, test_client):
    with test_app.app_context():
        user = User(email="nameless@example.com", active=True)
        user.set_password("test12345")
        db.session.add(user)
        db.session.commit()
        db.session.add(UserProfile(user_id=user.id, name="", surname=""))
        db.session.commit()

    html = _render(test_app, "nameless@example.com")

    assert html.count("nameless@example.com") == 1
    assert ">N</span>" in html


def test_nothing_for_a_visitor(test_app, test_client):
    assert _render(test_app) == ""
