"""The sidebar_add_links setting: a plus beside each sidebar model that opens its add form."""

import json

import pytest
from django.contrib import admin
from django.contrib.auth.models import Permission, User
from django.test.html import parse_html
from django.utils import translation

from demo.blog.models import Post

from .conftest import VIEWPORT, _boot_server, requires_screenshots
from .test_browser_ui import TEXT_CONTRAST_JS
from .test_htmx_contract import find_by_id
from .test_theme_chooser import logged_in

ADD_LINKS = {"sidebar_add_links": True}
PHONE = {"width": 390, "height": 740}


def plus_links(html):
    """(href, aria-label, parent classes) of each sidebar plus."""
    found = []

    def walk(node, parent):
        for child in getattr(node, "children", []):
            attrs = dict(getattr(child, "attributes", []) or [])
            if "jazzy-sidebar-add" in (attrs.get("class") or "").split():
                found.append((attrs["href"], attrs["aria-label"], dict(node.attributes).get("class", "")))
            walk(child, child)

    walk(find_by_id(parse_html(html), "jazzy-navigation"), None)
    return found


@pytest.mark.django_db
def test_default_draws_no_plus(admin_client, seeded):
    content = admin_client.get("/admin/").content.decode()

    assert "jazzy-sidebar-add" not in content


@pytest.mark.django_db
def test_plus_beside_each_model_opens_its_add_form(admin_client, seeded, settings):
    settings.JAZZY_SETTINGS = {**settings.JAZZY_SETTINGS, **ADD_LINKS}

    links = plus_links(admin_client.get("/admin/").content.decode())

    assert ("/admin/blog/post/add/", "Add post", "dropdown-menu jazzy-sidebar-add-links") in links
    assert ("/admin/auth/user/add/", "Add user", "dropdown-menu jazzy-sidebar-add-links") in links
    assert all(parent.startswith("dropdown-menu") for _, _, parent in links)


@pytest.mark.django_db
def test_plus_speaks_arabic(admin_client, seeded, settings):
    settings.JAZZY_SETTINGS = {**settings.JAZZY_SETTINGS, **ADD_LINKS}
    with translation.override("ar"):
        links = plus_links(admin_client.get("/admin/", headers={"accept-language": "ar"}).content.decode())

    assert ("/admin/blog/post/add/", "أضف post") in [link[:2] for link in links]


@pytest.mark.django_db
def test_no_plus_without_the_add_permission(client, seeded, settings):
    settings.JAZZY_SETTINGS = {**settings.JAZZY_SETTINGS, **ADD_LINKS}
    viewer = User.objects.create_user("viewer", password="pw", is_staff=True)
    viewer.user_permissions.add(*Permission.objects.filter(codename__in=["view_post", "view_category", "add_category"]))
    client.force_login(viewer)

    hrefs = [href for href, _, _ in plus_links(client.get("/admin/").content.decode())]

    assert hrefs == ["/admin/blog/category/add/"]


@pytest.mark.django_db
def test_no_plus_when_the_admin_refuses_adding(admin_client, seeded, settings, monkeypatch):
    settings.JAZZY_SETTINGS = {**settings.JAZZY_SETTINGS, **ADD_LINKS}
    monkeypatch.setattr(admin.site._registry[Post], "has_add_permission", lambda request: False)

    hrefs = [href for href, _, _ in plus_links(admin_client.get("/admin/").content.decode())]

    assert "/admin/blog/post/add/" not in hrefs
    assert "/admin/blog/category/add/" in hrefs


@pytest.fixture(scope="module")
def add_links_server(tmp_path_factory, demo_server):
    """The demo server with sidebar_add_links on."""
    server = _boot_server(
        tmp_path_factory.mktemp("jazzy-add-links"), "add-links", extra_env={"DEMO_SETTINGS": json.dumps(ADD_LINKS)}
    )
    yield server
    server.stop()


ACTIVE = """() => [...document.querySelectorAll('#jazzy-sidebar a.active')].map((a) => a.className.split(' ')[0] + ':' + a.textContent.trim())"""
POSTS = "#jazzy-navigation a.dropdown-item[href='/admin/blog/post/']"
POST_PLUS = "#jazzy-navigation a.jazzy-sidebar-add[href='/admin/blog/post/add/']"


@pytest.mark.screenshots
@requires_screenshots
def test_tab_reaches_the_plus_and_enter_opens_the_add_form(add_links_server, browser):
    page = logged_in(browser, add_links_server)
    page.goto(f"{add_links_server.base_url}/admin/blog/post/", wait_until="networkidle")
    page.focus(POSTS)

    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.getAttribute('aria-label')") == "Add post"
    page.keyboard.press("Enter")

    page.wait_for_url("**/admin/blog/post/add/")
    assert page.errors == []
    page.context.close()


@pytest.mark.screenshots
@requires_screenshots
def test_add_form_marks_the_model_entry_not_the_plus(add_links_server, browser):
    from .test_htmx_page_hooks import PAGE_MOVE

    page = logged_in(browser, add_links_server)
    page.goto(f"{add_links_server.base_url}/admin/blog/post/add/", wait_until="networkidle")
    loaded = page.evaluate(ACTIVE)
    page.goto(f"{add_links_server.base_url}/admin/blog/tag/", wait_until="networkidle")

    page.evaluate(PAGE_MOVE, f"{add_links_server.base_url}/admin/blog/post/add/")

    assert loaded == ["nav-link:Blog", "dropdown-item:Posts"]
    assert page.evaluate(ACTIVE) == loaded
    assert page.locator(POST_PLUS).is_visible()
    page.context.close()


@pytest.mark.screenshots
@requires_screenshots
@pytest.mark.parametrize("viewport", [PHONE, VIEWPORT], ids=["phone", "desktop"])
@pytest.mark.parametrize(("language", "mode"), [("en", "light"), ("ar", "dark")])
def test_plus_sits_at_the_end_of_its_row(add_links_server, browser, viewport, language, mode):
    page = logged_in(browser, add_links_server, viewport=viewport, language=language, color_scheme=mode)
    page.evaluate(f"localStorage.setItem('jazzy-theme-mode', '{mode}')")
    page.goto(f"{add_links_server.base_url}/admin/blog/post/", wait_until="networkidle")
    if viewport == PHONE:
        page.click("#jazzy-sidebar .navbar-toggler")
        page.wait_for_selector(POST_PLUS, state="visible")

    entry, plus = page.locator(POSTS).bounding_box(), page.locator(POST_PLUS).bounding_box()

    assert abs((entry["y"] + entry["height"] / 2) - (plus["y"] + plus["height"] / 2)) < 2
    if language == "ar":
        assert plus["x"] + plus["width"] <= entry["x"] + 1
    else:
        assert plus["x"] >= entry["x"] + entry["width"] - 1
    assert plus["width"] >= 24 and plus["height"] >= 24
    assert 0 <= plus["x"] and plus["x"] + plus["width"] <= viewport["width"]
    assert page.evaluate("document.documentElement.getAttribute('data-bs-theme')") == mode
    assert min(page.evaluate(TEXT_CONTRAST_JS, [POST_PLUS, False])) >= 3
    page.context.close()
