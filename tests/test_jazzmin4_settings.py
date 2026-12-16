"""jazzmin 4 typed settings read through the JAZZMIN_SETTINGS fallback.

The dataclasses below copy the field names and defaults of jazzmin 4.4.0 (`jazzmin.settings`, `jazzmin.menu`).
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

import pytest


@dataclass(kw_only=True)
class Entry:
    """Stand-in for jazzmin.menu.Entry."""

    icon: str | None = None
    permissions: Sequence[str] = ()
    new_window: bool = False
    is_visible: Callable[[Any], bool] | None = None


@dataclass
class Link(Entry):
    """Stand-in for jazzmin.menu.Link."""

    name: str
    url: str


@dataclass
class Model(Entry):
    """Stand-in for jazzmin.menu.Model."""

    model: str
    name: str | None = None


@dataclass
class App(Entry):
    """Stand-in for jazzmin.menu.App."""

    app: str
    name: str | None = None


@dataclass
class Group(Entry):
    """Stand-in for jazzmin.menu.Group."""

    name: str
    items: list = field(default_factory=list)


@dataclass
class Settings:
    """Stand-in for jazzmin.settings.Settings, with the fields these tests touch."""

    site_title: str | None = None
    site_logo: str = "vendor/adminlte/img/AdminLTELogo.png"
    site_logo_classes: str = "rounded-circle"
    topmenu_links: Any = field(default_factory=list)
    usermenu_links: Any = field(default_factory=list)
    side_menu: Any = None
    custom_links: dict = field(default_factory=dict)
    default_icon_children: str = "far fa-circle"
    dashboard_counts: list = field(default_factory=list)
    show_theme_chooser: bool = False


@dataclass
class UITweaks:
    """Stand-in for jazzmin.settings.UITweaks."""

    navbar: str = ""
    sidebar_theme: str = "dark"
    message_toasts: bool = False


@pytest.fixture()
def jazzmin_settings(settings):
    """Drop the demo's JAZZY_SETTINGS and return a setter for JAZZMIN_SETTINGS."""
    del settings.JAZZY_SETTINGS

    def use(value):
        settings.JAZZMIN_SETTINGS = value

    return use


def _admin_pages(admin_user):
    """Index, a changelist and a change form."""
    return ["/admin/", "/admin/auth/user/", f"/admin/auth/user/{admin_user.pk}/change/"]


@pytest.mark.django_db
def test_typed_settings_render_every_admin_page(admin_client, admin_user, jazzmin_settings):
    """A Settings instance is read like the dict form; jazzmin's own defaults stay out."""
    jazzmin_settings(Settings(site_title="Typed Library"))

    for url in _admin_pages(admin_user):
        response = admin_client.get(url)
        assert response.status_code == 200, url
        content = response.content.decode()
        assert "Typed Library" in content
        assert "AdminLTELogo.png" not in content
        assert "rounded-circle" not in content


@pytest.mark.django_db
def test_menu_entry_objects_render_as_links(admin_client, jazzmin_settings):
    """Link, Model and App entries render in the top, user and side menus."""
    jazzmin_settings(
        Settings(
            topmenu_links=[Link("Home page", "admin:index"), Model("auth.user"), App("auth")],
            usermenu_links=[Link("Support desk", "https://example.com/support", new_window=True)],
            custom_links={"auth": [Link("Make Messages", "/messages/", icon="fas fa-comments")]},
        )
    )

    response = admin_client.get("/admin/")

    assert response.status_code == 200
    content = response.content.decode()
    for text in ("Home page", "Support desk", "https://example.com/support", "Make Messages", "fas fa-comments"):
        assert text in content, text
    assert 'class="None' not in content


@pytest.mark.django_db
def test_callable_menus_get_the_request(admin_client, jazzmin_settings):
    """A function given as topmenu_links or usermenu_links is called with the request."""

    def top_menu(request):
        """Build the top menu from the request user."""
        return [Link(f"Desk of {request.user.username}", "/desk/")]

    def user_menu(request):
        """Build the user menu from the request path."""
        return [{"name": "Profile page", "url": "/profile/"}]

    jazzmin_settings(Settings(topmenu_links=top_menu, usermenu_links=user_menu))

    response = admin_client.get("/admin/")

    assert response.status_code == 200
    content = response.content.decode()
    assert "Desk of admin" in content
    assert "Profile page" in content


@pytest.mark.django_db
@pytest.mark.parametrize("as_dict", [False, True], ids=["entry", "dict"])
def test_is_visible_hides_links(admin_client, jazzmin_settings, as_dict):
    """A link whose is_visible returns False is left out of every menu."""

    def hidden(request):
        """Hide the entry from everyone."""
        return False

    def shown(request):
        """Show the entry to staff."""
        return request.user.is_staff

    links = [Link("Secret ledger", "/secret/", is_visible=hidden), Link("Staff rota", "/rota/", is_visible=shown)]
    if as_dict:
        links = [{"name": x.name, "url": x.url, "is_visible": x.is_visible} for x in links]
    jazzmin_settings(Settings(topmenu_links=links, usermenu_links=links, custom_links={"auth": links}))

    response = admin_client.get("/admin/")

    assert response.status_code == 200
    content = response.content.decode()
    assert "Secret ledger" not in content
    assert "Staff rota" in content


@pytest.mark.django_db
def test_unsupported_jazzmin4_keys_are_ignored(admin_client, admin_user, jazzmin_settings, settings):
    """side_menu, Group entries, dashboard_counts and JAZZMIN_UI_TWEAKS render nothing and raise nothing."""
    jazzmin_settings(
        Settings(
            side_menu=[Group("Staff corner", [Model("auth.user")])],
            topmenu_links=[Group("Top group", [Link("Nested link", "/nested/")])],
            dashboard_counts=["auth.user"],
            show_theme_chooser=True,
        )
    )
    settings.JAZZMIN_UI_TWEAKS = UITweaks(navbar="text-bg-primary", message_toasts=True)

    for url in _admin_pages(admin_user):
        response = admin_client.get(url)
        assert response.status_code == 200, url
        content = response.content.decode()
        for text in ("Staff corner", "Top group", "Nested link", "text-bg-primary"):
            assert text not in content, (url, text)


def test_non_default_fields_keeps_only_fields_set_away_from_their_defaults():
    """Defaults, including default_factory ones, are left out; other values pass through."""
    from jazzy_tabler.utils import non_default_fields

    assert non_default_fields(Settings(site_title="Typed", topmenu_links=[Link("Home", "/")])) == {
        "site_title": "Typed",
        "topmenu_links": [Link("Home", "/")],
    }
    assert non_default_fields({"site_title": None}) == {"site_title": None}


@pytest.mark.django_db
def test_make_menu_checks_permissions_and_needs_a_request_for_callables():
    """A link shows only with all its permissions; a callable menu without a request is empty."""
    from django.contrib.auth.models import Permission, User

    from jazzy_tabler.settings import get_settings
    from jazzy_tabler.utils import make_menu

    staff = User.objects.create_user("staff", is_staff=True)
    links = [Link("Open", "/open/"), Link("Locked", "/locked/", permissions=["auth.add_user"])]

    assert [x["name"] for x in make_menu(staff, links, get_settings())] == ["Open"]
    staff.user_permissions.add(Permission.objects.get(codename="add_user"))
    staff = User.objects.get(pk=staff.pk)
    assert [x["name"] for x in make_menu(staff, links, get_settings())] == ["Open", "Locked"]
    assert make_menu(staff, lambda request: links, get_settings()) == []
