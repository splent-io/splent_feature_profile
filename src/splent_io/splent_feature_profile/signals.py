"""
Signal handlers for the profile feature.

Connects to auth's user_registered signal to create the UserProfile of every
new account, whether or not the sign-up asked for a name.
"""

from splent_framework.signals.signal_utils import connect_signal
from splent_io.splent_feature_profile.models import UserProfile
from splent_framework.db import db


def _text(value) -> str:
    return str(value or "").strip()


@connect_signal("user-registered", "splent_feature_profile")
def on_user_registered(sender, user, **kwargs):
    """Create a UserProfile when a new user registers.

    The name and surname come from the sign-up form when it asks for them
    (profile registers both fields with signup, see __init__.py). An account
    opened some other way gets an empty profile the person fills in later on
    the edit page, which otherwise had nothing to edit and sent them away.
    """
    # Another listener, or the feature that opened the account, may have
    # made it already, and a user has one profile.
    if UserProfile.query.filter_by(user_id=user.id).first() is not None:
        return

    profile = UserProfile(
        user_id=user.id,
        name=_text(kwargs.get("name")),
        surname=_text(kwargs.get("surname")),
    )
    db.session.add(profile)
    db.session.commit()
