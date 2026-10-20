"""Every new account gets a profile, whether or not it came with a name.

user-registered is sent by auth when an account is opened. The sign-up
passes the name and surname profile asks for; other ways in (an identity
provider, a feature that opens accounts for people) may pass nothing, and
the account used to end up without a profile, so the edit page sent its
owner away.
"""

from splent_framework.db import db
from splent_io.splent_feature_auth.models import User
from splent_io.splent_feature_auth.signals import user_registered
from splent_io.splent_feature_profile.models import UserProfile


def _user(email):
    user = User(email=email, active=True)
    user.set_password("pass12345")
    db.session.add(user)
    db.session.commit()
    return user


def _profiles_of(user):
    return UserProfile.query.filter_by(user_id=user.id).all()


def test_a_profile_is_made_with_the_name_and_surname(test_client):
    with test_client.application.app_context():
        user = _user("ada@example.com")

        user_registered.send(
            test_client.application, user=user, name=" Ada ", surname="Lovelace"
        )

        [profile] = _profiles_of(user)
        assert (profile.name, profile.surname) == ("Ada", "Lovelace")


def test_a_profile_is_made_without_a_name(test_client):
    with test_client.application.app_context():
        user = _user("anonymous@example.com")

        user_registered.send(test_client.application, user=user)

        [profile] = _profiles_of(user)
        assert (profile.name, profile.surname) == ("", "")


def test_a_profile_is_made_with_only_a_name(test_client):
    with test_client.application.app_context():
        user = _user("mononym@example.com")

        user_registered.send(test_client.application, user=user, name="Plato")

        [profile] = _profiles_of(user)
        assert (profile.name, profile.surname) == ("Plato", "")


def test_an_account_that_already_has_a_profile_keeps_it(test_client):
    with test_client.application.app_context():
        user = _user("kept@example.com")
        db.session.add(UserProfile(user_id=user.id, name="Kept", surname="As is"))
        db.session.commit()

        user_registered.send(test_client.application, user=user, name="Other")

        [profile] = _profiles_of(user)
        assert (profile.name, profile.surname) == ("Kept", "As is")


def test_create_user_opens_the_account_with_a_profile(test_client):
    """The path every way in takes: auth's create_user, which sends
    user-registered with whatever it was given."""
    from splent_io.splent_feature_auth.services import AuthenticationService

    with test_client.application.app_context():
        user = AuthenticationService().create_user(
            email="created@example.com", password="pass12345"
        )

        assert len(_profiles_of(user)) == 1
