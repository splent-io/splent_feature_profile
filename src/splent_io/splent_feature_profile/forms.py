"""The edit-profile form, and the fields other features add to it.

``UserProfileForm`` asks for what every profile has: a name and a surname.
Another feature that keeps more about the person (an affiliation, say, in a
column it adds to UserProfile) asks for it by registering a field, and the
form a request gets is built from ``UserProfileForm`` plus whatever is
registered at that moment::

    from flask_babel import lazy_gettext as _l
    from wtforms import StringField
    from wtforms.validators import Length, Optional

    from splent_io.splent_feature_profile.forms import register_profile_field

    def init_feature(app):
        register_profile_field(
            "affiliation",
            StringField(_l("Affiliation"), validators=[Optional(), Length(max=255)]),
        )

Each registered field is drawn on the page, validated with the form and,
when UserProfile has a column of the same name, saved onto the profile.
"""

from flask_babel import lazy_gettext as _l
from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField
from wtforms.validators import DataRequired, Length

#: Where the form's own fields sit. A registered field with a lower order
#: comes before them, one with a higher order after.
NAME_ORDER = 100
SURNAME_ORDER = 200
#: Where a registered field goes when it does not say: after the surname.
DEFAULT_FIELD_ORDER = 300

# Names a registered field must never take: the profile's own keys, which
# say whose profile it is, and its link to the account. A box called
# user_id would hand the profile to someone else.
RESERVED_FIELD_NAMES = frozenset({"id", "user_id", "user"})

# The form's own fields, and the plumbing every FlaskForm carries.
FORM_OWN_FIELD_NAMES = frozenset({"name", "surname", "submit", "csrf_token"})

# The attributes a bound form sets on itself, which a field of the same
# name would overwrite.
_FORM_INSTANCE_ATTRIBUTES = frozenset({"meta", "form_errors"})


class UserProfileForm(FlaskForm):
    """What every profile has: a name and a surname."""

    # Lazy, so each request renders the labels in its own language rather
    # than the one active when the module was imported.
    name = StringField(_l("Name"), validators=[DataRequired(), Length(max=100)])
    surname = StringField(_l("Surname"), validators=[DataRequired(), Length(max=100)])
    submit = SubmitField(_l("Save profile"))

    # Where each field is drawn. A field missing here (one a subclass adds)
    # goes where a registered field without an order would.
    _field_order = {"name": NAME_ORDER, "surname": SURNAME_ORDER}

    def __iter__(self):
        """The fields in the order they are drawn.

        Lower order first. Fields with the same order keep the order they
        were created in.
        """
        order = type(self)._field_order
        return iter(
            sorted(
                super().__iter__(),
                key=lambda field: order.get(field.short_name, DEFAULT_FIELD_ORDER),
            )
        )


# name -> (order, unbound field), filled by other features as they load.
# Module level, like the template hook slots, and read-only once the
# product has started.
_registered: dict[str, tuple[int, object]] = {}

# The last form class built, with the registry it was built from, so a
# request reuses it instead of building a class per request.
_built: tuple[tuple, type] | None = None


def register_profile_field(name: str, field, *, order: int = DEFAULT_FIELD_ORDER):
    """Ask for one more thing on the edit-profile form.

    ``field`` is an unbound WTForms field, such as
    ``StringField(_l("Affiliation"), validators=[Optional()])``, and its
    validators run with the form's. ``order`` places it: the name sits at
    NAME_ORDER (100) and the surname at SURNAME_ORDER (200), and a field goes
    after them unless it says otherwise.

    The field is filled from the profile attribute of the same name and,
    when the profile is saved, written back to it if UserProfile has a
    column of that name. The feature that registers the field is the one
    that adds that column (a declared model extension of UserProfile).

    Registering a name again replaces the earlier field, so a product that
    builds its app more than once (the tests do) does not end up with two.

    Raises
    ------
    TypeError
        When ``field`` is not an unbound field.
    ValueError
        When ``name`` is not a usable field name, or is one the form or the
        profile already uses.
    """
    if not hasattr(field, "_formfield"):
        raise TypeError(
            f"register_profile_field({name!r}) needs an unbound field, such as "
            "StringField(...), not an instance of one."
        )
    if not isinstance(name, str) or not name.isidentifier() or name.startswith("_"):
        raise ValueError(
            f"{name!r} cannot name a profile field. Use a Python identifier "
            "that does not start with an underscore."
        )
    if name in FORM_OWN_FIELD_NAMES:
        raise ValueError(f"{name!r} is a field of the profile form itself.")
    if name in RESERVED_FIELD_NAMES:
        raise ValueError(
            f"{name!r} cannot name a profile field. It says whose profile it "
            "is, which is never the person's to edit."
        )
    if hasattr(FlaskForm, name) or name in _FORM_INSTANCE_ATTRIBUTES:
        raise ValueError(f"{name!r} would hide an attribute of the form.")
    _registered[name] = (order, field)


def remove_profile_field(name: str) -> None:
    """Stop asking for a field another feature registered. Nothing happens
    when no field has that name."""
    _registered.pop(name, None)


def profile_form_class() -> type[UserProfileForm]:
    """UserProfileForm plus the fields registered right now.

    Read when a form is needed rather than once at import, so a field that
    a feature registers after profile has loaded is asked for too, whatever
    the order the product loads its features in. The class is built once
    for each state of the registry and reused while the registry stays as
    it is, which once the product has started is for good.
    """
    global _built
    if not _registered:
        return UserProfileForm
    # The registry as it is now: every name with its order and the very
    # field object, so registering a name again builds a new class.
    snapshot = tuple(
        (name, order, field) for name, (order, field) in _registered.items()
    )
    built = _built
    if built is not None and built[0] == snapshot:
        return built[1]
    attributes = {name: field for name, _order, field in snapshot}
    attributes["_field_order"] = {
        **UserProfileForm._field_order,
        **{name: order for name, order, _field in snapshot},
    }
    form_class = type(UserProfileForm.__name__, (UserProfileForm,), attributes)
    _built = (snapshot, form_class)
    return form_class


def profile_form(*args, **kwargs) -> UserProfileForm:
    """An edit-profile form for this request, with every registered field."""
    return profile_form_class()(*args, **kwargs)
