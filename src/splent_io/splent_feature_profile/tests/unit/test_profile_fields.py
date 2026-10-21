"""register_profile_field refuses what would break the form or the profile.

A field is registered when a feature loads, so a mistake there stops the
product at start-up with a message that says what to change, instead of
showing up later as an edit page that hands the profile to someone else or
hides one of the form's attributes.
"""

import pytest
from wtforms import StringField

from splent_io.splent_feature_profile import forms
from splent_io.splent_feature_profile.forms import (
    DEFAULT_FIELD_ORDER,
    UserProfileForm,
    profile_form_class,
    register_profile_field,
    remove_profile_field,
)


@pytest.fixture(autouse=True)
def no_registered_fields(monkeypatch):
    monkeypatch.setattr(forms, "_registered", {})
    monkeypatch.setattr(forms, "_built", None)


@pytest.mark.parametrize("name", ["id", "user_id", "user"])
def test_names_that_say_whose_profile_it_is_are_refused(name):
    with pytest.raises(ValueError, match="whose profile"):
        register_profile_field(name, StringField(name))


@pytest.mark.parametrize("name", ["name", "surname", "submit", "csrf_token"])
def test_the_forms_own_fields_cannot_be_taken(name):
    with pytest.raises(ValueError, match="itself"):
        register_profile_field(name, StringField(name))


@pytest.mark.parametrize("name", ["data", "errors", "validate", "meta", "form_errors"])
def test_a_name_that_would_hide_part_of_the_form_is_refused(name):
    with pytest.raises(ValueError, match="hide"):
        register_profile_field(name, StringField(name))


@pytest.mark.parametrize("name", ["", "two words", "_private", "9lives", None])
def test_a_name_must_be_a_plain_identifier(name):
    with pytest.raises(ValueError, match="identifier"):
        register_profile_field(name, StringField("x"))


def test_the_field_must_be_unbound():
    with pytest.raises(TypeError, match="unbound"):
        register_profile_field("affiliation", "Affiliation")


def test_nothing_is_registered_when_refused():
    with pytest.raises(ValueError):
        register_profile_field("user_id", StringField("Owner"))
    assert profile_form_class() is UserProfileForm


def test_without_registered_fields_the_class_is_userprofileform_itself():
    assert profile_form_class() is UserProfileForm


def test_a_registered_field_is_on_the_class_built_from_userprofileform():
    register_profile_field("affiliation", StringField("Affiliation"))

    form_class = profile_form_class()

    assert issubclass(form_class, UserProfileForm)
    assert "affiliation" in form_class._field_order
    assert not hasattr(UserProfileForm, "affiliation")


def test_a_field_without_an_order_goes_after_the_surname():
    register_profile_field("affiliation", StringField("Affiliation"))

    assert profile_form_class()._field_order["affiliation"] == DEFAULT_FIELD_ORDER


def test_a_field_with_a_lower_order_goes_first():
    register_profile_field("title", StringField("Title"), order=50)

    assert profile_form_class()._field_order["title"] == 50


def test_registering_a_name_again_replaces_the_field():
    register_profile_field("affiliation", StringField("Affiliation"), order=400)
    register_profile_field("affiliation", StringField("Institution"))

    assert len(forms._registered) == 1
    assert profile_form_class()._field_order["affiliation"] == DEFAULT_FIELD_ORDER


def test_removing_a_field_takes_it_off_the_next_form():
    register_profile_field("affiliation", StringField("Affiliation"))
    remove_profile_field("affiliation")

    assert profile_form_class() is UserProfileForm


def test_removing_a_field_nobody_registered_does_nothing():
    remove_profile_field("nickname")

    assert profile_form_class() is UserProfileForm


# ── The class is built once for each state of the registry ──────────────────


def test_the_same_fields_give_the_same_class():
    register_profile_field("affiliation", StringField("Affiliation"))

    assert profile_form_class() is profile_form_class()


def test_registering_another_field_gives_a_new_class_with_it():
    register_profile_field("affiliation", StringField("Affiliation"))
    first = profile_form_class()

    register_profile_field("title", StringField("Title"), order=50)
    second = profile_form_class()

    assert second is not first
    assert hasattr(second, "title") and not hasattr(first, "title")
    assert profile_form_class() is second


def test_replacing_a_field_gives_a_class_with_the_new_one():
    register_profile_field("affiliation", StringField("Affiliation"))
    first = profile_form_class()
    replacement = StringField("Institution")

    register_profile_field("affiliation", replacement)

    assert profile_form_class() is not first
    assert profile_form_class().affiliation is replacement


def test_a_new_order_gives_a_class_with_the_new_order():
    field = StringField("Affiliation")
    register_profile_field("affiliation", field)
    profile_form_class()

    register_profile_field("affiliation", field, order=50)

    assert profile_form_class()._field_order["affiliation"] == 50
