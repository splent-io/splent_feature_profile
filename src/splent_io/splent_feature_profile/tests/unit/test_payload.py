"""What /api/v1/profile/me answers, and how other features add to it."""

from types import SimpleNamespace

import pytest

from splent_io.splent_feature_profile import payload
from splent_io.splent_feature_profile.payload import (
    profile_payload,
    register_profile_payload,
    remove_profile_payload,
)

USER = SimpleNamespace(email="ada@example.com")
PROFILE = SimpleNamespace(name="Ada", surname="Lovelace", affiliation="Analytical")


@pytest.fixture(autouse=True)
def no_contributors(monkeypatch):
    monkeypatch.setattr(payload, "_contributors", [])


def affiliation(user, profile):
    return {"affiliation": profile.affiliation}


def test_without_contributors_it_is_the_name_surname_and_email():
    assert profile_payload(USER, PROFILE) == {
        "name": "Ada",
        "surname": "Lovelace",
        "email": "ada@example.com",
    }


def test_a_contributor_adds_its_keys():
    register_profile_payload(affiliation)

    assert profile_payload(USER, PROFILE)["affiliation"] == "Analytical"


def test_a_contributor_gets_the_user_and_the_profile():
    seen = []

    def spy(user, profile):
        seen.append((user, profile))
        return {}

    register_profile_payload(spy)
    profile_payload(USER, PROFILE)

    assert seen == [(USER, PROFILE)]


def test_a_contributor_cannot_replace_the_endpoints_own_keys():
    register_profile_payload(lambda user, profile: {"email": "x@y.z", "name": "X"})

    data = profile_payload(USER, PROFILE)

    assert data["email"] == "ada@example.com"
    assert data["name"] == "Ada"


def test_a_contributor_that_returns_nothing_adds_nothing():
    register_profile_payload(lambda user, profile: None)

    assert set(profile_payload(USER, PROFILE)) == {"name", "surname", "email"}


def test_registering_a_function_again_calls_it_once():
    calls = []

    def counted(user, profile):
        calls.append(1)
        return {}

    register_profile_payload(counted)
    register_profile_payload(counted)
    profile_payload(USER, PROFILE)

    assert calls == [1]


def test_a_removed_contributor_adds_nothing():
    register_profile_payload(affiliation)
    remove_profile_payload(affiliation)

    assert "affiliation" not in profile_payload(USER, PROFILE)


def test_removing_a_function_never_registered_does_nothing():
    remove_profile_payload(affiliation)

    assert "affiliation" not in profile_payload(USER, PROFILE)


def test_a_contributor_must_be_callable():
    with pytest.raises(TypeError, match="function"):
        register_profile_payload({"affiliation": "x"})


def test_two_contributors_both_add_their_keys():
    """Each function counts on its own, two lambdas of one module included."""
    register_profile_payload(lambda user, profile: {"orcid": "0000"})
    register_profile_payload(lambda user, profile: {"github": "ada"})

    data = profile_payload(USER, PROFILE)

    assert (data["orcid"], data["github"]) == ("0000", "ada")


def test_a_later_contributor_wins_a_key_two_of_them_send():
    register_profile_payload(lambda user, profile: {"affiliation": "first"})
    register_profile_payload(lambda user, profile: {"affiliation": "second"})

    assert profile_payload(USER, PROFILE)["affiliation"] == "second"
