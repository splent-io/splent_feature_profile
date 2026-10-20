"""Fields another feature asks for on the edit-profile page.

A product that wanted an affiliation on the profile used to reach into
UserProfileForm and set an attribute on the class, and override the page to
draw it. register_profile_field is the way in now: the form a request gets
is UserProfileForm plus what is registered, every registered field is drawn
and validated, and saved onto the profile when UserProfile has its column.
"""

import re

from wtforms import StringField
from wtforms.validators import DataRequired, Length

from splent_framework.db import db
from splent_io.splent_feature_profile import services
from splent_io.splent_feature_profile.forms import (
    register_profile_field,
    remove_profile_field,
)
from splent_io.splent_feature_profile.models import UserProfile


def _profile(test_client):
    with test_client.application.app_context():
        return db.session.query(UserProfile).one()


def test_a_registered_field_is_asked_for(logged_in):
    register_profile_field("nickname", StringField("Nickname"))

    html = logged_in.get("/profile/edit").get_data(as_text=True)

    assert 'name="nickname"' in html
    assert "Nickname" in html


def test_fields_are_drawn_in_their_order(logged_in):
    """name at 100 and surname at 200, a field without an order after them,
    one with a lower order before, and the button last."""
    register_profile_field("nickname", StringField("Nickname"))
    register_profile_field("title", StringField("Title"), order=50)

    html = logged_in.get("/profile/edit").get_data(as_text=True)
    positions = [
        html.index(f'name="{name}"')
        for name in ("title", "name", "surname", "nickname", "submit")
    ]

    assert positions == sorted(positions)


def test_a_field_registered_after_profile_loaded_is_asked_for_at_once(logged_in):
    """The form is built when a request needs it, not when profile is
    imported, so the order the product loads its features in does not
    matter."""
    logged_in.get("/profile/edit")
    register_profile_field("nickname", StringField("Nickname"))

    html = logged_in.get("/profile/edit").get_data(as_text=True)

    assert 'name="nickname"' in html


def test_a_removed_field_is_no_longer_asked_for(logged_in):
    register_profile_field("nickname", StringField("Nickname"))
    remove_profile_field("nickname")

    html = logged_in.get("/profile/edit").get_data(as_text=True)

    assert 'name="nickname"' not in html


def test_a_registered_field_is_validated_with_the_form(logged_in):
    register_profile_field(
        "nickname", StringField("Nickname", validators=[DataRequired()])
    )

    response = logged_in.post(
        "/profile/edit", data={"name": "Ada", "surname": "Lovelace"}
    )

    assert response.status_code == 200
    assert b"This field is required." in response.data
    assert _profile(logged_in).name == "Name"


def test_a_field_keeps_its_own_placeholder_and_help(logged_in):
    register_profile_field(
        "orcid",
        StringField(
            "ORCID",
            validators=[Length(max=19)],
            render_kw={"placeholder": "0000-0000-0000-0000"},
            description="Your ORCID iD, if you have one.",
        ),
    )

    html = logged_in.get("/profile/edit").get_data(as_text=True)

    assert 'placeholder="0000-0000-0000-0000"' in html
    assert "Your ORCID iD, if you have one." in html


def test_a_field_without_a_column_is_validated_but_not_stored(logged_in):
    """The profile saves what it has a column for. A field no feature gave
    a column is not an error: the save goes through with the rest."""
    register_profile_field("nickname", StringField("Nickname"))

    response = logged_in.post(
        "/profile/edit",
        data={"name": "Ada", "surname": "Lovelace", "nickname": "Countess"},
    )

    assert response.status_code == 302
    profile = _profile(logged_in)
    assert (profile.name, profile.surname) == ("Ada", "Lovelace")
    assert not hasattr(profile, "nickname")


def _input(html, name):
    return re.search(rf'<input[^>]*name="{name}"[^>]*>', html).group(0)


def test_a_field_with_a_column_is_shown_from_and_saved_onto_the_profile(
    logged_in, monkeypatch
):
    """What the column holds is shown, and what is typed is saved onto it.

    The column a refiner would add is stood in for by a property that reads
    the surname and records what is written, so the test needs no refiner.
    """
    written = []
    monkeypatch.setattr(
        UserProfile,
        "family",
        property(lambda self: self.surname, lambda self, value: written.append(value)),
        raising=False,
    )
    real_columns = services.profile_columns
    monkeypatch.setattr(
        services, "profile_columns", lambda: real_columns() | {"family"}
    )
    register_profile_field("family", StringField("Family name"))

    html = logged_in.get("/profile/edit").get_data(as_text=True)
    response = logged_in.post(
        "/profile/edit",
        data={"name": "Ada", "surname": "Lovelace", "family": "Byron"},
    )

    assert 'value="Surname"' in _input(html, "family")
    assert response.status_code == 302
    assert written == ["Byron"]
