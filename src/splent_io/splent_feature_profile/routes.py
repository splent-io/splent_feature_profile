from flask import jsonify, render_template, request
from flask_babel import gettext as _
from flask_login import current_user
from splent_io.splent_feature_auth.decorators import login_required

from splent_io.splent_feature_profile import profile_bp
from splent_io.splent_feature_profile.forms import profile_form
from splent_io.splent_feature_profile.payload import profile_payload
from splent_framework.services.service_locator import service_proxy
from splent_framework.utils.form_helpers import form_success, form_error

# Through the locator, so a feature that refines UserProfileService is the
# one that reads and saves the profile.
user_profile_service = service_proxy("UserProfileService")


@profile_bp.route("/profile/edit", methods=["GET", "POST"])
@login_required
def edit_profile():
    # An account opened without user-registered (auth's accounts screen, its
    # create-user command) has no profile until now, and gets an empty one
    # here for its owner to fill in.
    profile = user_profile_service.get_or_create_by_user_id(current_user.id)

    # Filled from the profile, so every field (the ones other features
    # register included) shows what is stored. A post fills it from the
    # request instead.
    form = profile_form(obj=profile)
    if request.method == "POST":
        result, errors = user_profile_service.update_profile(profile.id, form)
        if result:
            return form_success(
                "profile.edit_profile", _("Profile updated successfully")
            )
        return form_error("profile/edit.html", form, errors, profile=profile)

    return render_template("profile/edit.html", form=form, profile=profile)


def _private_json(payload, status=200):
    """JSON that no browser or proxy keeps: it is one person's own data,
    and another person signing in on the same machine must not be shown it
    from a cache."""
    response = jsonify(payload)
    response.status_code = status
    response.headers["Cache-Control"] = "no-store"
    return response


@profile_bp.route("/api/v1/profile/me", methods=["GET"])
def my_profile():
    """The signed-in person's profile, as JSON.

    name, surname and email, plus the keys other features add with
    register_profile_payload (see payload.py). A client calls it with fetch,
    so an anonymous request is answered 401 rather than sent to the login
    page. An account without a profile gets an empty one, as on the edit
    page. No answer is cached.
    """
    if not current_user.is_authenticated:
        return _private_json({"error": "Authentication required"}, 401)

    profile = user_profile_service.get_or_create_by_user_id(current_user.id)
    return _private_json(profile_payload(current_user._get_current_object(), profile))
