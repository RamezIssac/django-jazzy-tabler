"""Language dropdown: navbar and login page, its settings, and its `next` URL."""

import pytest

from jazzy_tabler.templatetags.jazzy_tabler import remove_lang

from .conftest import fresh_context, login, requires_screenshots


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("/en/admin/library/garden/1/change/", "/admin/library/garden/1/change/"),
        ("/admin/library/garden/1/change/", "/admin/library/garden/1/change/"),
        ("/en/", "/"),
        ("/english/admin/", "/english/admin/"),
    ],
)
def test_remove_lang_strips_only_the_leading_prefix(url, expected):
    """`en/` inside a path segment ("garden/") stays; only `/en/` at the start goes."""
    assert remove_lang(url, "en") == expected


CHOOSER = 'class="nav-item dropdown d-flex me-3 jazzy-language-chooser"'
LOGIN_URL = "/admin/login/?next=/admin/"


@pytest.mark.django_db
def test_navbar_shows_the_chooser_in_the_desktop_and_mobile_headers(admin_client):
    """With two languages the dropdown renders once per header (desktop and phone)."""
    assert admin_client.get("/admin/").content.decode().count(CHOOSER) == 2


@pytest.mark.django_db
def test_chooser_is_hidden_with_one_language(admin_client, client, settings):
    """A single configured language hides the dropdown in the navbar and on the login page."""
    settings.LANGUAGES = [("en", "English")]

    assert CHOOSER not in admin_client.get("/admin/").content.decode()
    assert CHOOSER not in client.get(LOGIN_URL).content.decode()


@pytest.mark.django_db
def test_language_chooser_off_hides_it_everywhere(admin_client, client, settings):
    """`language_chooser` off is the master switch: no dropdown in the navbar or on the login page."""
    settings.JAZZY_SETTINGS = {**settings.JAZZY_SETTINGS, "language_chooser": False}

    assert CHOOSER not in admin_client.get("/admin/").content.decode()
    assert CHOOSER not in client.get(LOGIN_URL).content.decode()


@pytest.mark.django_db
def test_login_page_shows_the_chooser_logged_out(client):
    """Logged out, the login page carries the dropdown and posts back to itself with `next` kept."""
    content = client.get(LOGIN_URL).content.decode()

    assert CHOOSER in content
    assert 'action="/i18n/setlang/"' in content
    assert '<input name="next" type="hidden" value="/admin/login/?next=/admin/"/>' in content


@pytest.mark.django_db
def test_login_language_chooser_off_hides_it_on_the_login_page_only(admin_client, client, settings):
    """`login_language_chooser` off drops the login dropdown and keeps the navbar one."""
    settings.JAZZY_SETTINGS = {**settings.JAZZY_SETTINGS, "login_language_chooser": False}

    assert CHOOSER not in client.get(LOGIN_URL).content.decode()
    assert admin_client.get("/admin/").content.decode().count(CHOOSER) == 2


@pytest.mark.django_db
def test_login_page_switch_lands_back_on_the_login_page_in_the_new_language(client):
    """Picking Arabic while logged out redirects to the login page, which renders RTL."""
    response = client.post("/i18n/setlang/", {"language": "ar", "next": LOGIN_URL})

    assert response.status_code == 302 and response["Location"] == LOGIN_URL
    content = client.get(LOGIN_URL).content.decode()
    assert '<html lang="ar" dir="rtl"' in content
    assert '<input type="hidden" name="next" value="/admin/">' in content


PHONE = {"width": 390, "height": 844}
GLOBE = ".jazzy-language-chooser:visible [aria-label=Language]"


def _open_menu(page):
    """Open the visible language dropdown and check it fits the viewport."""
    page.click(GLOBE)
    menu = page.locator(".jazzy-language-chooser .dropdown-menu.show").bounding_box()
    width = page.viewport_size["width"]
    assert menu and menu["x"] >= 0 and menu["x"] + menu["width"] <= width, menu


def _pick_arabic(page):
    """Choose Arabic from the visible language dropdown and wait for the reload."""
    _open_menu(page)
    page.click('.jazzy-language-chooser .dropdown-menu.show button[value="ar"]')
    page.wait_for_load_state("networkidle")


@pytest.mark.screenshots
@requires_screenshots
def test_phone_header_chooser_switches_to_rtl(demo_server, browser):
    """At phone width the mobile header carries the dropdown and picking Arabic renders the admin RTL."""
    page = fresh_context(browser, demo_server.base_url, "light").new_page()
    page.set_viewport_size(PHONE)
    login(page, demo_server.base_url)

    assert page.locator(GLOBE).count() == 1
    _pick_arabic(page)
    assert page.url == f"{demo_server.base_url}/admin/"
    assert page.evaluate("document.documentElement.dir") == "rtl"
    _open_menu(page)
    page.context.close()


@pytest.mark.screenshots
@requires_screenshots
@pytest.mark.parametrize("viewport", [PHONE, {"width": 1440, "height": 900}], ids=["phone", "desktop"])
def test_login_page_chooser_switches_while_logged_out(demo_server, browser, viewport):
    """Logged out, the login dropdown switches to Arabic and lands back on the login page with `next` kept."""
    page = fresh_context(browser, demo_server.base_url, "light").new_page()
    page.set_viewport_size(viewport)
    page.goto(f"{demo_server.base_url}{LOGIN_URL}", wait_until="networkidle")

    _pick_arabic(page)
    assert page.url == f"{demo_server.base_url}{LOGIN_URL}"
    assert page.evaluate("document.documentElement.dir") == "rtl"
    _open_menu(page)
    page.context.close()
