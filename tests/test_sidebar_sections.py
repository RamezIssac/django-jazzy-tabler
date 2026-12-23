"""The sidebar_sections setting: headed groups of sidebar apps, the apps not named below them."""

import json
import re

import pytest
from django.contrib.auth.models import Permission, User

from .conftest import VIEWPORT, _boot_server, requires_screenshots
from .test_browser_ui import TEXT_CONTRAST_JS
from .test_theme_chooser import logged_in

HELP_LINKS = {"help": [{"name": "Guide", "url": "/admin/", "icon": "fas fa-book"}]}
SECTIONS = {"Content": ["BLOG"], "Help": ["help"], "Nobody": ["no_such_app"]}
PHONE = {"width": 390, "height": 740}


def sidebar_rows(html):
    """The sidebar loop in order: ('heading', text) and ('app', name, extra classes)."""
    nav = html[html.index('id="jazzy-navigation"') : html.index("</ul>", html.index('id="jazzy-navigation"'))]
    rows = []
    for match in re.finditer(
        r'<li class="nav-item jazzy-sidebar-heading">([^<]*)</li>|<li class="nav-item dropdown( [^"]*)?">.*?nav-link-title">([^<]*)<',
        nav,
        re.S,
    ):
        if match.group(1) is not None:
            rows.append(("heading", match.group(1)))
        else:
            rows.append(("app", match.group(3), (match.group(2) or "").strip()))
    return rows


@pytest.fixture()
def sectioned(settings):
    """sidebar_sections with a Help group made of custom links."""
    settings.JAZZY_SETTINGS = {**settings.JAZZY_SETTINGS, "custom_links": HELP_LINKS, "sidebar_sections": SECTIONS}


@pytest.mark.django_db
def test_default_draws_no_heading(admin_client):
    content = admin_client.get("/admin/").content.decode()

    assert "jazzy-sidebar-heading" not in content
    assert "jazzy-sidebar-after-sections" not in content


@pytest.mark.django_db
def test_named_groups_get_headings_and_the_rest_follows(admin_client, sectioned):
    rows = sidebar_rows(admin_client.get("/admin/").content.decode())

    assert rows == [
        ("heading", "Content"),
        ("app", "Blog", ""),
        ("heading", "Help"),
        ("app", "help", ""),
        ("app", "Authentication and Authorization", "jazzy-sidebar-after-sections"),
    ]


@pytest.mark.django_db
def test_group_order_follows_the_setting(admin_client, settings):
    settings.JAZZY_SETTINGS = {
        **settings.JAZZY_SETTINGS,
        "custom_links": HELP_LINKS,
        "sidebar_sections": {"Administrator": ["help", "auth"]},
    }

    rows = sidebar_rows(admin_client.get("/admin/").content.decode())

    assert rows == [
        ("heading", "Administrator"),
        ("app", "help", ""),
        ("app", "Authentication and Authorization", ""),
        ("app", "Blog", "jazzy-sidebar-after-sections"),
    ]


@pytest.mark.django_db
def test_a_group_the_user_cannot_see_draws_no_heading(client, settings):
    settings.JAZZY_SETTINGS = {**settings.JAZZY_SETTINGS, "sidebar_sections": {"Administrator": ["auth"], "Content": ["blog"]}}
    editor = User.objects.create_user("editor", password="pw", is_staff=True)
    editor.user_permissions.add(Permission.objects.get(codename="view_post"))
    client.force_login(editor)

    rows = sidebar_rows(client.get("/admin/").content.decode())

    assert rows == [("heading", "Content"), ("app", "Blog", "")]


@pytest.mark.django_db
def test_menu_targets_stay_unique_and_the_dashboard_keeps_its_order(admin_client, sectioned):
    content = admin_client.get("/admin/").content.decode()
    targets = re.findall(r'href="#navbar-app-(\d+)"', content)

    assert len(targets) == len(set(targets)) == 3
    cards = re.findall(r'<h3 class="card-title">([^<]*)</h3>', content)
    assert cards.index("Authentication and Authorization") < cards.index("Blog")


@pytest.fixture(scope="module")
def sections_server(tmp_path_factory, demo_server):
    """The demo server with SECTIONS and the Help custom links."""
    server = _boot_server(
        tmp_path_factory.mktemp("jazzy-sections"),
        "sections",
        extra_env={"DEMO_SETTINGS": json.dumps({"custom_links": HELP_LINKS, "sidebar_sections": SECTIONS})},
    )
    yield server
    server.stop()


HEADINGS = "() => [...document.querySelectorAll('#jazzy-navigation .jazzy-sidebar-heading')].map((h) => h.textContent)"


@pytest.mark.screenshots
@requires_screenshots
def test_headings_stay_through_an_htmx_page_move(sections_server, browser):
    from .test_htmx_page_hooks import PAGE_MOVE

    page = logged_in(browser, sections_server)
    sidebar = page.evaluate_handle("document.getElementById('jazzy-sidebar')")

    page.evaluate(PAGE_MOVE, f"{sections_server.base_url}/admin/blog/post/")

    assert page.evaluate(HEADINGS) == ["Content", "Help"]
    assert page.evaluate("(el) => el === document.getElementById('jazzy-sidebar')", sidebar)
    assert page.errors == []
    page.context.close()


@pytest.mark.screenshots
@requires_screenshots
def test_tab_skips_the_headings(sections_server, browser):
    page = logged_in(browser, sections_server)
    page.focus("#jazzy-navigation > .nav-item > a.nav-link")

    page.keyboard.press("Tab")

    assert page.evaluate("document.activeElement.textContent.trim()") == "Blog"
    page.context.close()


@pytest.mark.screenshots
@requires_screenshots
@pytest.mark.parametrize("viewport", [PHONE, VIEWPORT], ids=["phone", "desktop"])
@pytest.mark.parametrize(("language", "mode"), [("en", "light"), ("ar", "dark")])
def test_heading_lines_up_with_the_entries(sections_server, browser, viewport, language, mode):
    page = logged_in(browser, sections_server, viewport=viewport, language=language, color_scheme=mode)
    page.evaluate(f"localStorage.setItem('jazzy-theme-mode', '{mode}')")
    page.reload(wait_until="networkidle")
    if viewport == PHONE:
        page.click("#jazzy-sidebar .navbar-toggler")
        page.wait_for_selector(".jazzy-sidebar-heading", state="visible")
    heading = page.locator(".jazzy-sidebar-heading").first
    title = page.locator("#jazzy-navigation .dropdown-toggle .nav-link-icon").first

    start = "el => { const r = el.getBoundingClientRect(); return document.dir === 'rtl' ? r.right : r.left; }"
    text_start = """el => { const range = document.createRange(); range.selectNodeContents(el);
      const r = range.getBoundingClientRect(); return document.dir === 'rtl' ? r.right : r.left; }"""

    assert abs(heading.evaluate(text_start) - title.evaluate(start)) <= 2
    assert min(page.evaluate(TEXT_CONTRAST_JS, ["#jazzy-navigation .jazzy-sidebar-heading", False])) >= 4.5
    page.context.close()
