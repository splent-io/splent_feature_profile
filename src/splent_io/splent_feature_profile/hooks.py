from splent_framework.hooks.template_hooks import register_template_hook
from flask import render_template, url_for
from flask_login import current_user


def sidebar_edit_profile():
    return render_template("hooks/sidebar_edit_profile.html")


def navbar_user_name():
    return render_template("hooks/navbar_user_name.html")


register_template_hook("layout.sidebar.authenticated.items", sidebar_edit_profile)
register_template_hook("layout.navbar.authenticated", navbar_user_name)


# ── Who is signed in ─────────────────────────────────────────────────────────


def navbar_user():
    """The initials, the name and the address of the account, for the top
    of the account menu of a shell that opens layout.navbar.user.

    The profile holds the name, so the shell draws the account's entries
    from the menu registry and leaves who it is to this hook, without
    knowing anything of profiles. The block carries no divider: where the
    menu's sections meet is the shell's to draw. Nothing for a visitor.
    """
    if not getattr(current_user, "is_authenticated", False):
        return ""
    return render_template("hooks/navbar_user.html")


register_template_hook("layout.navbar.user", navbar_user)


# ── Script hooks ─────────────────────────────────────────────────────────────


def profile_scripts():
    return (
        '<script src="'
        + url_for("profile.assets", subfolder="dist", filename="profile.bundle.js")
        + '"></script>'
    )


register_template_hook("layout.scripts", profile_scripts)
