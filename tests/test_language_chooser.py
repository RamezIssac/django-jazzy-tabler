"""Language dropdown: where it renders (navbar, login page), its override path, and its `next` URL."""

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


CHOOSER = 'jazzy-language-chooser"'
LOGIN_URL = "/admin/login/?next=/admin/"


ONE_LANGUAGE = [("en", "English")]
TWO_LANGUAGES = [("en", "English"), ("ar", "Arabic")]
WITH_SET_LANGUAGE = "demo.urls"
WITHOUT_SET_LANGUAGE = "tests.urls_ops_site"


@pytest.mark.django_db
@pytest.mark.parametrize("navbar_setting", [True, False], ids=["navbar-on", "navbar-off"])
@pytest.mark.parametrize(
    ("languages", "urlconf", "switchable"),
    [
        pytest.param(TWO_LANGUAGES, WITH_SET_LANGUAGE, True, id="two-languages"),
        pytest.param(ONE_LANGUAGE, WITH_SET_LANGUAGE, False, id="one-language"),
        pytest.param(TWO_LANGUAGES, WITHOUT_SET_LANGUAGE, False, id="no-set_language-url"),
    ],
)
def test_chooser_placement(admin_client, client, settings, languages, urlconf, switchable, navbar_setting):
    """A switchable site always has the login dropdown; `language_chooser` adds one per admin header."""
    settings.LANGUAGES = languages
    settings.ROOT_URLCONF = urlconf
    settings.JAZZY_SETTINGS = {**settings.JAZZY_SETTINGS, "language_chooser": navbar_setting}

    assert client.get(LOGIN_URL).content.decode().count(CHOOSER) == int(switchable)
    headers = 2 if switchable and navbar_setting else 0
    assert admin_client.get("/admin/").content.decode().count(CHOOSER) == headers


@pytest.mark.django_db
def test_login_page_chooser_posts_back_to_the_login_page(client):
    """Logged out, the dropdown posts to `set_language` with the login URL and its `next` kept."""
    content = client.get(LOGIN_URL).content.decode()

    assert 'action="/i18n/setlang/"' in content
    assert '<input name="next" type="hidden" value="/admin/login/?next=/admin/"/>' in content


@pytest.mark.django_db
def test_overriding_the_include_replaces_the_chooser_everywhere(admin_client, client, settings):
    """A project template at the include's path replaces the dropdown and can tell the login page apart."""
    override = {"jazzy_tabler/includes/language_chooser.html": "chooser-on-{{ request.resolver_match.url_name }}"}
    loaders = [("django.template.loaders.locmem.Loader", override), "django.template.loaders.app_directories.Loader"]
    engine = settings.TEMPLATES[0]
    settings.TEMPLATES = [{**engine, "APP_DIRS": False, "OPTIONS": {**engine["OPTIONS"], "loaders": loaders}}]

    assert client.get(LOGIN_URL).content.decode().count("chooser-on-login") == 1
    assert admin_client.get("/admin/").content.decode().count("chooser-on-index") == 2


@pytest.mark.django_db
def test_login_page_switch_lands_back_on_the_login_page_in_the_new_language(client):
    """Picking Arabic while logged out redirects to the login page, which renders RTL."""
    response = client.post("/i18n/setlang/", {"language": "ar", "next": LOGIN_URL})

    assert response.status_code == 302 and response["Location"] == LOGIN_URL
    content = client.get(LOGIN_URL).content.decode()
    assert '<html lang="ar" dir="rtl"' in content
    assert '<input type="hidden" name="next" value="/admin/">' in content


PHONE = {"width": 390, "height": 844}
GLOBE = ".jazzy-language-chooser:visible [data-bs-toggle=dropdown]"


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
