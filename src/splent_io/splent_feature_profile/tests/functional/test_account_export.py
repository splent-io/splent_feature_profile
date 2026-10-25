"""The profile's part of the file My account hands its owner (auth's
/account/export, ID-13): what /api/v1/profile/me answers, under profile.

auth 1.26 and before has no export, and then profile adds nothing; these
tests need one that has it.
"""

import json

import pytest

from splent_io.splent_feature_profile import EXPORT_KEY, export_profile
from splent_io.splent_feature_profile.payload import register_profile_payload

account_data = pytest.importorskip("splent_io.splent_feature_auth.account_data")


def test_profile_registers_its_part():
    assert account_data.account_exporters().get(EXPORT_KEY) is export_profile


def test_the_export_holds_the_profile_and_what_others_add_to_it(logged_in):
    register_profile_payload(lambda user, profile: {"affiliation": "Universidad"})

    data = json.loads(logged_in.get("/account/export").data)

    assert data[EXPORT_KEY] == {
        "name": "Name",
        "surname": "Surname",
        "email": "user@example.com",
        "affiliation": "Universidad",
    }


def test_an_account_without_a_profile_exports_none(test_client):
    from splent_framework.db import db
    from splent_io.splent_feature_auth.models import User

    with test_client.application.app_context():
        user = User(email="nobody@example.com", active=True)
        user.set_password("test12345")
        db.session.add(user)
        db.session.commit()

        assert export_profile(user) is None
