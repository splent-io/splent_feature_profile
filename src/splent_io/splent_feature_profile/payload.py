"""What /api/v1/profile/me answers, and what other features add to it.

The endpoint sends the signed-in person's name, surname and email. A
feature that keeps more about them adds its own keys by registering a
function that takes the user and their profile and returns a dict::

    from splent_io.splent_feature_profile.payload import register_profile_payload

    def affiliation(user, profile):
        return {"affiliation": profile.affiliation}

    def init_feature(app):
        register_profile_payload(affiliation)

A client (a form that fills in the author of a deposit, say) reads one
endpoint whatever the product installs, and finds a key only when the
feature behind it is there.
"""

# The functions, in registration order. Registering one that is already
# here does nothing, so a product that builds its app more than once (the
# tests do) does not call it twice.
_contributors: list = []


def register_profile_payload(fn) -> None:
    """Add keys to /api/v1/profile/me.

    ``fn(user, profile)`` returns a dict whose keys are added to the answer.
    It is called on every request, in the order the functions were
    registered, so a later function wins a key two of them send. The keys
    the endpoint sends itself (name, surname and email) are never replaced.
    Registering a function that is already registered does nothing.

    Raises
    ------
    TypeError
        When ``fn`` is not callable.
    """
    if not callable(fn):
        raise TypeError(
            f"register_profile_payload needs a function of (user, profile), not {fn!r}."
        )
    if fn not in _contributors:
        _contributors.append(fn)


def remove_profile_payload(fn) -> None:
    """Stop adding a function's keys. Nothing happens when it was never
    registered."""
    if fn in _contributors:
        _contributors.remove(fn)


def profile_payload(user, profile) -> dict:
    """The answer of /api/v1/profile/me for ``user`` and their ``profile``."""
    payload = {}
    for fn in list(_contributors):
        payload.update(fn(user, profile) or {})
    # Last, so the profile's and the account's own values always win.
    payload.update(
        {
            "name": profile.name,
            "surname": profile.surname,
            "email": user.email,
        }
    )
    return payload
