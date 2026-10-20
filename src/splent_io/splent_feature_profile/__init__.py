import importlib

from flask_babel import lazy_gettext as _l
from wtforms import StringField
from wtforms.validators import DataRequired, Length

from splent_framework.blueprints.base_blueprint import create_blueprint
from splent_framework.services.service_locator import register_service

from splent_io.splent_feature_profile.services import UserProfileService

profile_bp = create_blueprint(__name__)

# Where the name and surname go on the sign-up form: before the address,
# which signup draws at 100, as on the edit page.
SIGNUP_NAME_ORDER = 10
SIGNUP_SURNAME_ORDER = 20

_SIGNUP_FORMS = "splent_io.splent_feature_signup.forms"


def init_feature(app):
    register_service(app, "UserProfileService", UserProfileService)
    _ask_for_the_name_at_signup()


def inject_context_vars(app):
    return {}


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
    forms.register_signup_field(
        "name",
        StringField(_l("Name"), validators=[DataRequired(), Length(max=100)]),
        order=SIGNUP_NAME_ORDER,
    )
    forms.register_signup_field(
        "surname",
        StringField(_l("Surname"), validators=[DataRequired(), Length(max=100)]),
        order=SIGNUP_SURNAME_ORDER,
    )
