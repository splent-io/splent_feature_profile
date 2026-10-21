"""profile asks signup for the name and surname, whichever signup there is.

register_signup_field is newer than signup's first releases, and a product
may pin a signup without it. profile then registers nothing, and the product
starts with a sign-up that asks for no name.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock

import splent_io.splent_feature_profile as profile


def test_an_older_signup_without_the_registry_is_left_alone(monkeypatch):
    older = SimpleNamespace(SignupForm=object)
    monkeypatch.setattr(profile, "_signup_forms", lambda: older)

    profile._ask_for_the_name_at_signup()

    assert vars(older) == {"SignupForm": object}


def test_a_product_without_signup_registers_nothing(monkeypatch):
    monkeypatch.setattr(profile, "_signup_forms", lambda: None)

    profile._ask_for_the_name_at_signup()


def test_a_signup_with_the_registry_gets_both_fields(monkeypatch):
    register = MagicMock()
    monkeypatch.setattr(
        profile,
        "_signup_forms",
        lambda: SimpleNamespace(register_signup_field=register),
    )

    profile._ask_for_the_name_at_signup()

    assert [call.args[0] for call in register.call_args_list] == ["name", "surname"]
    assert [call.kwargs["order"] for call in register.call_args_list] == [
        profile.SIGNUP_NAME_ORDER,
        profile.SIGNUP_SURNAME_ORDER,
    ]
