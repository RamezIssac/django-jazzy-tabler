"""The theme_chooser UI tweak: a light, dark or follow-the-system menu in place of the light/dark toggle."""

import json

import pytest
from django.utils import translation

from .conftest import ADMIN_PASSWORD, ADMIN_USERNAME, VIEWPORT, _boot_server, requires_screenshots

ERROR_PAGES = ["/preview/403/", "/preview/403-csrf/", "/preview/404/", "/preview/500/"]
PAGES = ["/admin/", "/admin/blog/post/", *ERROR_PAGES]
CHOICE = "document.documentElement.getAttribute('data-jazzy-theme-mode')"
MODE = "document.documentElement.getAttribute('data-bs-theme')"
PHONE = {"width": 390, "height": 740}


@pytest.mark.django_db
def test_default_keeps_the_light_dark_toggle(admin_client):
    content = admin_client.get("/admin/").content.decode()

    assert content.count("jazzy-mode-toggle") == 2
    assert "jazzy-theme-chooser" not in content


@pytest.mark.django_db
def test_chooser_replaces_the_toggle_in_both_headers(admin_client, settings):
    settings.JAZZY_UI_TWEAKS = {"theme_chooser": True}
    content = admin_client.get("/admin/").content.decode()

    assert "jazzy-mode-toggle" not in content
    assert content.count("jazzy-theme-chooser") == 2
    for choice in ("light", "dark", "auto"):
        assert content.count(f'data-jazzy-theme-choice="{choice}"') == 2


@pytest.mark.django_db
def test_chooser_speaks_arabic(admin_client, settings):
    settings.JAZZY_UI_TWEAKS = {"theme_chooser": True}
    with translation.override("ar"):
        content = admin_client.get("/admin/", headers={"accept-language": "ar"}).content.decode()

    for text in ("السمة", "فاتح", "داكن", "حسب النظام"):
        assert text in content


@pytest.mark.django_db
@pytest.mark.parametrize("url", PAGES)
def test_every_page_follows_the_system_while_open(admin_client, url):
    content = admin_client.get(url).content.decode()

    assert "if (choice() === 'auto') apply();" in content
    assert content.count("localStorage.getItem('jazzy-theme-mode')") == 1


@pytest.mark.django_db
@pytest.mark.parametrize("url", ERROR_PAGES)
def test_error_pages_fall_back_to_the_default_theme_mode(admin_client, settings, url):
    settings.JAZZY_UI_TWEAKS = {"default_theme_mode": "dark"}
    content = admin_client.get(url).content.decode()

    assert "return localStorage.getItem('jazzy-theme-mode') || 'dark';" in content


def test_login_page_follows_the_system_while_open(client):
    assert "if (choice() === 'auto') apply();" in client.get("/admin/login/").content.decode()


# Records <html>'s theme the first time the head script sets it, and whether <body> existed yet.
FIRST_SET = """new MutationObserver(function (records, observer) {
  if (!document.documentElement.hasAttribute('data-bs-theme')) return;
  window.jazzyFirstTheme = {mode: document.documentElement.getAttribute('data-bs-theme'), body: !!document.body};
  observer.disconnect();
}).observe(document, {subtree: true, attributeFilter: ['data-bs-theme']});"""


@pytest.fixture(scope="module")
def chooser_server(tmp_path_factory, demo_server):
    """The demo server with theme_chooser on."""
    server = _boot_server(
        tmp_path_factory.mktemp("jazzy-theme-chooser"),
        "theme-chooser",
        extra_env={"DEMO_UI_TWEAKS": json.dumps({"theme_chooser": True})},
    )
    yield server
    server.stop()


def logged_in(browser, server, viewport=None, language=None, **context_args):
    """A page logged in to `server`, with no stored theme choice and page errors collected in `page.errors`."""
    context = browser.new_context(viewport=viewport or VIEWPORT, **context_args)
    if language:
        context.add_cookies([{"name": "django_language", "value": language, "url": server.base_url}])
    page = context.new_page()
    page.errors = []
    page.on("pageerror", lambda exc: page.errors.append(str(exc)))
    page.goto(f"{server.base_url}/admin/login/")
    page.fill("#id_username", ADMIN_USERNAME)
    page.fill("#id_password", ADMIN_PASSWORD)
    page.click(".form-footer button[type=submit]")
    page.wait_for_url("**/admin/")
    return page


def choose(page, choice):
    """Open the visible theme menu with the mouse and pick `choice`."""
    page.click(".jazzy-theme-chooser > a:visible")
    page.click(f'[data-jazzy-theme-choice="{choice}"]:visible')


@pytest.mark.screenshots
@requires_screenshots
@pytest.mark.parametrize("stored", ["light", "dark"])
@pytest.mark.parametrize("system", ["light", "dark"])
def test_a_stored_light_or_dark_choice_is_kept(chooser_server, browser, stored, system):
    page = logged_in(browser, chooser_server, color_scheme=system)
    page.evaluate(f"localStorage.setItem('jazzy-theme-mode', '{stored}')")

    page.reload(wait_until="networkidle")

    assert page.evaluate(MODE) == stored
    assert page.get_attribute(f'header [data-jazzy-theme-choice="{stored}"]', "aria-pressed") == "true"
    page.context.close()



@pytest.mark.screenshots
@requires_screenshots
def test_follow_the_system_reacts_while_the_page_is_open(chooser_server, browser):
    page = logged_in(browser, chooser_server, color_scheme="dark")
    choose(page, "auto")
    assert page.evaluate(MODE) == "dark"

    page.emulate_media(color_scheme="light")

    page.wait_for_function(f"{MODE} === 'light'")
    assert page.evaluate("document.querySelector('meta[name=color-scheme]').content") == "light"
    assert page.get_attribute('header [data-jazzy-theme-choice="auto"]', "aria-pressed") == "true"
    assert page.errors == []
    page.context.close()


@pytest.mark.screenshots
@requires_screenshots
def test_follow_the_system_is_on_the_page_before_first_paint(chooser_server, browser):
    page = logged_in(browser, chooser_server, color_scheme="dark")
    page.evaluate("localStorage.setItem('jazzy-theme-mode', 'auto')")
    page.add_init_script(FIRST_SET)

    page.reload(wait_until="networkidle")

    assert page.evaluate("window.jazzyFirstTheme") == {"mode": "dark", "body": False}
    page.context.close()


@pytest.mark.screenshots
@requires_screenshots
def test_a_choice_outlives_reload_and_an_htmx_page_move(chooser_server, browser):
    from .test_htmx_page_hooks import PAGE_MOVE

    page = logged_in(browser, chooser_server, color_scheme="light")
    choose(page, "dark")
    page.reload(wait_until="networkidle")
    assert page.evaluate(MODE) == "dark"

    page.evaluate(PAGE_MOVE, f"{chooser_server.base_url}/admin/blog/post/")
    choose(page, "light")

    assert page.evaluate(MODE) == "light"
    assert page.evaluate("localStorage.getItem('jazzy-theme-mode')") == "light"
    assert page.errors == []
    page.context.close()


@pytest.mark.screenshots
@requires_screenshots
def test_keyboard_opens_the_menu_and_picks_a_choice(chooser_server, browser):
    page = logged_in(browser, chooser_server, color_scheme="dark")
    page.focus(".jazzy-theme-chooser > a:visible")

    page.keyboard.press("Space")
    page.keyboard.press("ArrowDown")
    page.keyboard.press("ArrowDown")
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")

    assert page.evaluate(CHOICE) == "auto"
    assert page.evaluate(MODE) == "dark"
    page.context.close()


@pytest.mark.screenshots
@requires_screenshots
@pytest.mark.parametrize("viewport", [PHONE, VIEWPORT], ids=["phone", "desktop"])
@pytest.mark.parametrize("language", ["en", "ar"])
def test_menu_fits_the_screen_in_both_directions(chooser_server, browser, viewport, language):
    page = logged_in(browser, chooser_server, viewport=viewport, language=language)
    page.click(".jazzy-theme-chooser > a:visible")

    box = page.locator(".jazzy-theme-chooser .dropdown-menu.show").bounding_box()

    assert page.evaluate("document.documentElement.dir") == ("rtl" if language == "ar" else "")
    assert box["x"] >= 0 and box["x"] + box["width"] <= viewport["width"]
    assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
    page.context.close()
