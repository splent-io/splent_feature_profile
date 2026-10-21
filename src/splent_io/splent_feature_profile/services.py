from sqlalchemy.exc import IntegrityError

from splent_io.splent_feature_profile.forms import (
    FORM_OWN_FIELD_NAMES,
    RESERVED_FIELD_NAMES,
)
from splent_io.splent_feature_profile.models import UserProfile
from splent_io.splent_feature_profile.repositories import UserProfileRepository
from splent_framework.services.BaseService import BaseService

# What the form carries that is never written onto the profile: the button,
# the CSRF token and the keys that say whose profile it is.
_NOT_SAVED = (FORM_OWN_FIELD_NAMES - {"name", "surname"}) | RESERVED_FIELD_NAMES


class UserProfileService(BaseService):
    def __init__(self):
        super().__init__(UserProfileRepository())

    def get_by_user_id(self, user_id):
        """Get the profile for a given user id."""
        results = self.repository.get_by_column("user_id", user_id)
        return results[0] if results else None

    def get_or_create_by_user_id(self, user_id):
        """The profile of ``user_id``, made empty when the account has none.

        profile makes one on user-registered, which auth sends when an
        account is opened through AuthenticationService.create_user (the
        sign-up does). An account opened another way, from auth's accounts
        screen, with its create-user command or by a seeder, gets no signal
        and so no profile, and gets it here the first time its owner needs
        one, with the name and surname to fill in.
        """
        profile = self.get_by_user_id(user_id)
        if profile is not None:
            return profile
        try:
            return self.repository.create(user_id=user_id, name="", surname="")
        except IntegrityError:
            # Two first requests at once: the other one made it, and a user
            # has one profile. Anything else (no such account) is raised.
            self.repository.session.rollback()
            profile = self.get_by_user_id(user_id)
            if profile is None:
                raise
            return profile

    def update_profile(self, user_profile_id, form):
        if form.validate():
            updated_instance = self.update(user_profile_id, **profile_values(form))
            return updated_instance, None

        return None, form.errors


def profile_columns() -> set[str]:
    """The columns of UserProfile, those its refiners add included.

    Read from the table rather than the mapper, which would have to resolve
    the relationship to auth's User to answer.
    """
    return {column.key for column in UserProfile.__table__.columns}


def profile_values(form) -> dict:
    """The values of ``form`` that UserProfile has a column for.

    The name and surname, and every field another feature registered whose
    column that feature added to UserProfile. A registered field without a
    column of its own is validated and drawn but not stored here.
    """
    columns = profile_columns()
    return {
        name: value
        for name, value in form.data.items()
        if name in columns and name not in _NOT_SAVED
    }
