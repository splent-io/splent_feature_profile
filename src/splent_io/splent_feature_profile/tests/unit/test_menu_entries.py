"""profile's entries in the application shell's menus.

A product hides and orders them by key in [tool.splent.layout.menu], so the
keys, sections and order are pinned here. The registry is emptied for each
test and the product's entries are back when it ends.
"""

import pytest

from splent_framework.nav import menu_registry
from splent_io.splent_feature_profile import _register_menus


@pytest.fixture
def registered(monkeypatch):
    monkeypatch.setattr(menu_registry, "_items", {})
    monkeypatch.setattr(menu_registry, "_user_items", {})
    _register_menus()


def _entries(items):
    return [(i.key, i.section, i.order, i.endpoint, i.icon) for i in items]


def test_the_sidebar_entry(registered):
    assert _entries(menu_registry.get_menu_items()) == [
        ("profile", "account", 10, "profile.edit_profile", "user"),
    ]


def test_the_user_menu_entry(registered):
    assert _entries(menu_registry.get_user_menu_items()) == [
        ("user_profile", "account", 10, "profile.edit_profile", "user"),
    ]
