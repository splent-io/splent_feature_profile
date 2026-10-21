"""The edit-profile page: what it shows, what it saves and the slot it opens."""

import re

from splent_framework.db import db
from splent_framework.hooks.template_hooks import register_template_hook
from splent_io.splent_feature_auth.services import AuthenticationService
from splent_io.splent_feature_profile.models import UserProfile
from splent_framework.helpers.test_helpers_auth import logout


def _profile(test_client):
    with test_client.application.app_context():
        return db.session.query(UserProfile).one()


def test_edit_profile_page_get(logged_in):
    """
    Tests access to the profile editing page via a GET request.
    """
    test_client = logged_in

    response = test_client.get("/profile/edit")
    assert response.status_code == 200, (
        "The profile editing page could not be accessed."
    )
    assert b"Edit profile" in response.data, (
        "The expected content is not present on the page"
    )

    logout(test_client)


def test_an_account_without_a_profile_gets_one_on_the_edit_page(test_client):
    """An account opened from auth's accounts screen, which sends no
    user-registered, used to be sent away from this page."""
    with test_client.application.app_context():
        AuthenticationService().create_account(
            email="bare@example.com", password="test12345", role="user"
        )
    test_client.post(
        "/login", data={"email": "bare@example.com", "password": "test12345"}
    )

    response = test_client.get("/profile/edit")

    assert response.status_code == 200
    assert b"Edit profile" in response.data
    profile = _profile(test_client)
    assert (profile.name, profile.surname) == ("", "")

    saved = test_client.post(
        "/profile/edit", data={"name": "Ada", "surname": "Lovelace"}
    )

    assert saved.status_code == 302
    profile = _profile(test_client)
    assert (profile.name, profile.surname) == ("Ada", "Lovelace")


def test_edit_profile_requires_login(test_client):
    response = test_client.get("/profile/edit")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_the_page_title_names_the_page(logged_in):
    """The title said "View dataset", left over from the page it was copied
    from."""
    test_client = logged_in

    html = test_client.get("/profile/edit").get_data(as_text=True)
    title = re.search(r"<title>(.*?)</title>", html, re.DOTALL).group(1)

    assert "Edit profile" in title
    assert "View dataset" not in html


def test_the_form_shows_what_is_stored(logged_in):
    test_client = logged_in

    html = test_client.get("/profile/edit").get_data(as_text=True)

    assert re.search(r'name="name"[^>]*value="Name"|value="Name"[^>]*name="name"', html)
    assert re.search(
        r'name="surname"[^>]*value="Surname"|value="Surname"[^>]*name="surname"',
        html,
    )


def test_saving_updates_the_name_and_surname(logged_in):
    test_client = logged_in

    response = test_client.post(
        "/profile/edit", data={"name": "Ada", "surname": "Lovelace"}
    )

    assert response.status_code == 302
    profile = _profile(test_client)
    assert (profile.name, profile.surname) == ("Ada", "Lovelace")


def test_a_missing_name_is_refused(logged_in):
    test_client = logged_in

    response = test_client.post("/profile/edit", data={"name": "", "surname": "X"})

    assert response.status_code == 200
    assert b"This field is required." in response.data
    assert _profile(test_client).surname == "Surname"


def test_the_sections_slot_renders_below_the_form(logged_in):
    test_client = logged_in
    register_template_hook(
        "profile.edit.sections",
        lambda: '<section id="linked-accounts">Linked accounts</section>',
    )

    html = test_client.get("/profile/edit").get_data(as_text=True)

    assert 'id="linked-accounts"' in html
    assert html.index("</form>") < html.index('id="linked-accounts"')
    assert "profile-sections" in html


def test_sections_render_in_their_order(logged_in):
    test_client = logged_in
    register_template_hook(
        "profile.edit.sections", lambda: '<section id="second"></section>', order=20
    )
    register_template_hook(
        "profile.edit.sections", lambda: '<section id="first"></section>', order=10
    )

    html = test_client.get("/profile/edit").get_data(as_text=True)

    assert html.index('id="first"') < html.index('id="second"')


def test_without_sections_nothing_is_drawn_below_the_form(logged_in):
    """An empty slot leaves no empty block, and neither does a callback
    that has nothing to show on this request."""
    test_client = logged_in
    register_template_hook("profile.edit.sections", lambda: "")

    html = test_client.get("/profile/edit").get_data(as_text=True)

    assert "profile-sections" not in html


def test_the_page_speaks_spanish(logged_in, test_app, monkeypatch):
    test_client = logged_in
    supported = list(test_app.config.get("BABEL_SUPPORTED_LOCALES") or ["en"])
    monkeypatch.setitem(test_app.config, "BABEL_SUPPORTED_LOCALES", [*supported, "es"])
    with test_client.session_transaction() as session:
        session["locale"] = "es"

    html = test_client.get("/profile/edit").get_data(as_text=True)

    assert "Editar perfil" in html
    assert "Apellidos" in html
    assert "Guardar perfil" in html
