"""The edit page extends shell('app'), so it follows SPLENT_SHELL_APP.

A stand-in layout is served for this test next to the product's templates.
"""

from jinja2 import ChoiceLoader, DictLoader

STAND_IN = "profile_test_shell.html"
STAND_IN_SOURCE = (
    '<!doctype html><main id="profile-test-shell">'
    "{% block content %}{% endblock %}</main>"
)


def test_the_edit_page_follows_the_application_shell(logged_in, test_app, monkeypatch):
    monkeypatch.setattr(
        test_app,
        "jinja_loader",
        ChoiceLoader([DictLoader({STAND_IN: STAND_IN_SOURCE}), test_app.jinja_loader]),
    )
    monkeypatch.setitem(test_app.config, "SPLENT_SHELL_APP", STAND_IN)

    response = logged_in.get("/profile/edit")

    assert response.status_code == 200
    assert 'id="profile-test-shell"' in response.get_data(as_text=True)
