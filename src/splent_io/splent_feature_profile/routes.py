from flask import jsonify, render_template, redirect, url_for, request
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
    profile = user_profile_service.get_by_user_id(current_user.id)
    if not profile:
        return redirect(url_for("public.index"))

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


@profile_bp.route("/api/v1/profile/me", methods=["GET"])
def my_profile():
    """The signed-in person's profile, as JSON.

    name, surname and email, plus the keys other features add with
    register_profile_payload (see payload.py). A client calls it with fetch,
    so an anonymous request is answered 401 rather than sent to the login
    page, and an account without a profile is answered 404.
    """
    if not current_user.is_authenticated:
        return jsonify({"error": "Authentication required"}), 401

    profile = user_profile_service.get_by_user_id(current_user.id)
    if profile is None:
        return jsonify({"error": "Profile not found"}), 404

    return jsonify(profile_payload(current_user._get_current_object(), profile))
