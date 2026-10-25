import importlib

from flask_babel import lazy_gettext as _l
from wtforms import StringField
from wtforms.validators import DataRequired, Length

from splent_framework.blueprints.base_blueprint import create_blueprint
from splent_framework.nav.menu_registry import (
    register_menu_item,
    register_user_menu_item,
)
from splent_framework.services.service_locator import register_service

from splent_io.splent_feature_profile.services import UserProfileService

profile_bp = create_blueprint(__name__)

# Where the name and surname go on the sign-up form: before the address,
# which signup draws at 100, as on the edit page.
SIGNUP_NAME_ORDER = 10
SIGNUP_SURNAME_ORDER = 20

_SIGNUP_FORMS = "splent_io.splent_feature_signup.forms"
_ACCOUNT_DATA = "splent_io.splent_feature_auth.account_data"

#: The key of the profile's part in an account's export.
EXPORT_KEY = "profile"


def init_feature(app):
    register_service(app, "UserProfileService", UserProfileService)
    _ask_for_the_name_at_signup()
    _register_menus()
    _export_with_the_account()


def _register_menus():
    """Edit profile, first in the Account section of the application shell's
    sidebar and user menu.

    A shell that draws the menu registry shows them. The sidebar and navbar
    hooks in hooks.py stay for one minor, for the shells that still draw
    those slots, and a shell draws one or the other, never both. The user
    menu's key carries the user_ prefix because a product's hide and order
    apply to both menus.
    """
    register_menu_item(
        "profile",
        _l("Edit profile"),
        endpoint="profile.edit_profile",
        icon="user",
        section="account",
        order=10,
    )
    register_user_menu_item(
        "user_profile",
        _l("Edit profile"),
        endpoint="profile.edit_profile",
        icon="user",
        section="account",
        order=10,
    )


def inject_context_vars(app):
    return {}


def export_profile(user):
    """The profile's part of the account's export (auth's account_data):
    what /api/v1/profile/me answers, the keys other features add to it
    included, or None for an account without a profile."""
    from splent_io.splent_feature_profile.models import UserProfile
    from splent_io.splent_feature_profile.payload import profile_payload

    profile = UserProfile.query.filter_by(user_id=user.id).first()
    if profile is None:
        return None
    return profile_payload(user, profile)


def _export_with_the_account():
    """Add the profile to the JSON file My account hands its owner.

    An auth older than its export (1.26 and before) has no account_data, and
    then there is no file to add to.
    """
    try:
        account_data = importlib.import_module(_ACCOUNT_DATA)
    except ModuleNotFoundError as e:
        if e.name and _ACCOUNT_DATA.startswith(e.name):
            return
        raise
    account_data.register_account_exporter(EXPORT_KEY, export_profile)


def _signup_forms():
    """signup's forms module, or None when the product has no signup.

    Imported by name: signup is optional for profile, and an import
    statement would make it a requirement of the contract.
    """
    try:
        return importlib.import_module(_SIGNUP_FORMS)
    except ModuleNotFoundError as e:
        if e.name and _SIGNUP_FORMS.startswith(e.name):
            return None
        raise


def _ask_for_the_name_at_signup():
    """Ask for the name and surname on the sign-up form, when there is one.

    Their values travel on user-registered, where signals.py keeps them on
    the new profile. Without signup, accounts are opened by an administrator
    and the person fills the profile in on the edit page.
    """
    forms = _signup_forms()
    if forms is None:
        return
    # A signup older than its field registry (0.2.0 and before) has no
    # register_signup_field. Its form then asks for no name, the profile
    # starts empty and the person fills it in on the edit page, and the
    # product still starts. Looked up with getattr rather than caught as an
    # AttributeError around the call, so an error inside a newer signup's
    # register_signup_field is not mistaken for an older signup.
    register = getattr(forms, "register_signup_field", None)
    if register is None:
        return
    register(
        "name",
        StringField(_l("Name"), validators=[DataRequired(), Length(max=100)]),
        order=SIGNUP_NAME_ORDER,
    )
    register(
        "surname",
        StringField(_l("Surname"), validators=[DataRequired(), Length(max=100)]),
        order=SIGNUP_SURNAME_ORDER,
    )
