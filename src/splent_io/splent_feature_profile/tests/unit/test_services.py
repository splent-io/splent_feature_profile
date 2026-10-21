"""
Unit tests for UserProfileService.

These tests mock the repository so they run without a database.
"""

from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import IntegrityError

from splent_io.splent_feature_profile.services import UserProfileService


def test_get_by_user_id_returns_profile():
    service = UserProfileService()
    mock_profile = MagicMock(user_id=1, name="John", surname="Doe")
    service.repository = MagicMock()
    service.repository.get_by_column.return_value = [mock_profile]

    result = service.get_by_user_id(1)

    assert result == mock_profile
    service.repository.get_by_column.assert_called_once_with("user_id", 1)


def test_get_by_user_id_returns_none_when_not_found():
    service = UserProfileService()
    service.repository = MagicMock()
    service.repository.get_by_column.return_value = []

    result = service.get_by_user_id(999)

    assert result is None


def test_update_profile_with_valid_form():
    service = UserProfileService()
    service.update = MagicMock(return_value=MagicMock())

    mock_form = MagicMock()
    mock_form.validate.return_value = True
    mock_form.data = {"name": "Jane", "surname": "Smith"}

    result, errors = service.update_profile(1, mock_form)

    assert result is not None
    assert errors is None
    service.update.assert_called_once_with(1, name="Jane", surname="Smith")


def test_update_profile_with_invalid_form():
    service = UserProfileService()

    mock_form = MagicMock()
    mock_form.validate.return_value = False
    mock_form.errors = {"name": ["Required"]}

    result, errors = service.update_profile(1, mock_form)

    assert result is None
    assert errors == {"name": ["Required"]}


def test_update_profile_saves_only_what_the_profile_has_a_column_for(monkeypatch):
    """The button, the CSRF token and a registered field that no feature
    gave a column are not written onto the profile; a registered field
    whose column a refiner added is."""
    from splent_io.splent_feature_profile import services

    monkeypatch.setattr(
        services,
        "profile_columns",
        lambda: {"id", "user_id", "name", "surname", "affiliation"},
    )
    service = UserProfileService()
    service.update = MagicMock(return_value=MagicMock())

    mock_form = MagicMock()
    mock_form.validate.return_value = True
    mock_form.data = {
        "name": "Ada",
        "surname": "Lovelace",
        "affiliation": "Analytical Society",
        "nickname": "Countess",
        "submit": True,
        "csrf_token": "token",
    }

    service.update_profile(1, mock_form)

    service.update.assert_called_once_with(
        1, name="Ada", surname="Lovelace", affiliation="Analytical Society"
    )


def test_update_profile_never_moves_the_profile_to_another_account(monkeypatch):
    from splent_io.splent_feature_profile import services

    monkeypatch.setattr(
        services, "profile_columns", lambda: {"id", "user_id", "name", "surname"}
    )
    service = UserProfileService()
    service.update = MagicMock(return_value=MagicMock())

    mock_form = MagicMock()
    mock_form.validate.return_value = True
    mock_form.data = {"name": "Ada", "surname": "Lovelace", "user_id": 2, "id": 9}

    service.update_profile(1, mock_form)

    service.update.assert_called_once_with(1, name="Ada", surname="Lovelace")


# ── A profile for an account opened without user-registered ─────────────────


def _service_with(*lookups):
    """A service whose profile lookups answer ``lookups`` in turn."""
    service = UserProfileService()
    service.repository = MagicMock()
    service.repository.get_by_column.side_effect = [
        [found] if found else [] for found in lookups
    ]
    return service


def test_get_or_create_returns_the_profile_there_is():
    existing = MagicMock(user_id=1)
    service = _service_with(existing)

    assert service.get_or_create_by_user_id(1) is existing
    service.repository.create.assert_not_called()


def test_get_or_create_makes_an_empty_profile_when_there_is_none():
    service = _service_with(None)
    made = MagicMock(user_id=7)
    service.repository.create.return_value = made

    assert service.get_or_create_by_user_id(7) is made
    service.repository.create.assert_called_once_with(user_id=7, name="", surname="")


def test_get_or_create_takes_the_profile_another_request_just_made():
    other = MagicMock(user_id=7)
    service = _service_with(None, other)
    service.repository.create.side_effect = IntegrityError("INSERT", {}, None)

    assert service.get_or_create_by_user_id(7) is other
    service.repository.session.rollback.assert_called_once()


def test_get_or_create_raises_when_no_profile_can_be_made():
    service = _service_with(None, None)
    service.repository.create.side_effect = IntegrityError("INSERT", {}, None)

    with pytest.raises(IntegrityError):
        service.get_or_create_by_user_id(7)
