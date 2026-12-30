"""navbar_fixed, sidebar_fixed and footer_fixed (JAZZY_UI_TWEAKS).

The markup checks run in the fast suite; the scroll checks are part of the opt-in browser pass.
"""

import logging
import re

import pytest

from jazzy_tabler.settings import get_ui_tweaks

from .conftest import fresh_context, login, requires_screenshots

DESKTOP = {"width": 1440, "height": 600}
PHONE = {"width": 390, "height": 600}
BAR = "innerWidth >= 992 ? document.querySelector('header.navbar') : document.querySelector('#jazzy-sidebar')"


def _html_classes(content: str) -> set[str]:
    """Classes on the <html> element of a rendered page."""
    return set(re.search(r"<html[^>]*\sclass=\"([^\"]*)\"", content).group(1).split())


@pytest.mark.django_db
def test_defaults_give_the_auto_bar_and_the_fixed_sidebar(admin_client, settings, caplog):
    """The documented defaults: navbar_fixed "auto", sidebar_fixed True, footer_fixed False, with no warning."""
    settings.JAZZY_UI_TWEAKS = {}
    with caplog.at_level(logging.WARNING, logger="jazzy_tabler.settings"):
        classes = _html_classes(admin_client.get("/admin/blog/post/").content.decode())

    assert "navbar_fixed" not in caplog.text
    assert {"jazzy-navbar-fixed", "jazzy-navbar-auto"} <= classes
    assert not {"jazzy-sidebar-unfixed", "jazzy-footer-fixed"} & classes


@pytest.mark.django_db
def test_sidebar_and_footer_settings_toggle_their_class(admin_client, settings):
    """sidebar_fixed and footer_fixed, flipped, each add their class to <html>."""
    settings.JAZZY_UI_TWEAKS = {"sidebar_fixed": False, "footer_fixed": True}
    classes = _html_classes(admin_client.get("/admin/blog/post/").content.decode())

    assert {"jazzy-sidebar-unfixed", "jazzy-footer-fixed"} <= classes


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("value", "expected"),
    [("auto", {"jazzy-navbar-fixed", "jazzy-navbar-auto"}), (True, {"jazzy-navbar-fixed"}), (False, set())],
)
def test_navbar_fixed_value_sets_its_classes(admin_client, settings, value, expected):
    """Each explicit navbar_fixed value puts its own classes on <html>."""
    settings.JAZZY_UI_TWEAKS = {"navbar_fixed": value}
    classes = _html_classes(admin_client.get("/admin/blog/post/").content.decode())

    assert {name for name in classes if name.startswith("jazzy-navbar-")} == expected


@pytest.mark.django_db
def test_unknown_navbar_fixed_value_warns_and_uses_the_default(settings, caplog):
    """A value other than True, False or "auto" logs a warning and falls back to the default."""
    settings.JAZZY_UI_TWEAKS = {"navbar_fixed": "sticky"}
    with caplog.at_level(logging.WARNING, logger="jazzy_tabler.settings"):
        tweaks = get_ui_tweaks()

    assert tweaks["navbar_fixed"] == "auto"
    assert 'navbar_fixed must be True, False or "auto"; using "auto"' in caplog.messages


@pytest.mark.django_db
def test_popup_keeps_no_room_for_a_bar(admin_client):
    """A popup form has no top bar: <html> carries none of its classes."""
    content = admin_client.get("/admin/blog/post/add/?_popup=1").content.decode()

    assert "<header" not in content
    assert not {"jazzy-navbar-fixed", "jazzy-navbar-auto"} & _html_classes(content)


def _open(browser, server, viewport, mode="light", lang="en"):
    """Logged-in page at a viewport, theme mode and language."""
    context = fresh_context(browser, server.base_url, mode, viewport)
    host = server.base_url.split("//")[1].split(":")[0]
    context.add_cookies([{"name": "django_language", "value": lang, "domain": host, "path": "/"}])
    page = context.new_page()
    login(page, server.base_url)
    return context, page


def _scroll_to_end(page, url):
    """Load url and scroll to its bottom; returns how far the page scrolled."""
    page.goto(url, wait_until="networkidle")
    page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
    page.wait_for_timeout(100)
    return page.evaluate("scrollY")


@pytest.mark.screenshots
@requires_screenshots
@pytest.mark.parametrize("mode", ["light", "dark"])
@pytest.mark.parametrize("lang", ["en", "ar"])
@pytest.mark.parametrize("viewport", [DESKTOP, PHONE], ids=["desktop", "phone"])
def test_unfixed_top_bar_scrolls_away_and_sidebar_stays(scrolling_bar_server, browser, viewport, lang, mode):
    """navbar_fixed False scrolls the top bar with the page; from lg up the sidebar stays at the top."""
    context, page = _open(browser, scrolling_bar_server, viewport, mode, lang)

    scrolled = _scroll_to_end(page, f"{scrolling_bar_server.base_url}/admin/blog/post/")
    assert scrolled > 100
    assert page.evaluate(f"({BAR}).getBoundingClientRect().top") == -scrolled
    if viewport is DESKTOP:
        assert page.evaluate("document.querySelector('#jazzy-sidebar').getBoundingClientRect().top") == 0
    context.close()


@pytest.mark.screenshots
@requires_screenshots
@pytest.mark.parametrize("lang", ["en", "ar"])
@pytest.mark.parametrize("viewport", [DESKTOP, PHONE], ids=["desktop", "phone"])
def test_fixed_top_bar_stays_and_unfixed_sidebar_scrolls_away(tweaked_server, browser, viewport, lang):
    """navbar_fixed True keeps the top bar in view; sidebar_fixed False scrolls the sidebar, which still spans the page."""
    context, page = _open(browser, tweaked_server, viewport, lang=lang)

    scrolled = _scroll_to_end(page, f"{tweaked_server.base_url}/admin/blog/post/")
    assert page.evaluate(f"({BAR}).getBoundingClientRect().top") == 0
    if viewport is DESKTOP:
        sidebar = page.evaluate("document.querySelector('#jazzy-sidebar').getBoundingClientRect().toJSON()")
        assert sidebar["top"] == -scrolled
        assert sidebar["bottom"] >= DESKTOP["height"] - 1
    context.close()


@pytest.mark.screenshots
@requires_screenshots
@pytest.mark.parametrize("lang", ["en", "ar"])
@pytest.mark.parametrize("viewport", [DESKTOP, PHONE], ids=["desktop", "phone"])
def test_fixed_footer_stays_in_view_above_the_action_bar(tweaked_server, browser, viewport, lang):
    """footer_fixed True keeps the footer at the bottom of the screen and the change form's action bar above it."""
    context, page = _open(browser, tweaked_server, viewport, lang=lang)
    page.goto(f"{tweaked_server.base_url}/admin/blog/post/1/change/", wait_until="networkidle")

    footer = page.evaluate("document.querySelector('footer.footer').getBoundingClientRect().toJSON()")
    actions = page.evaluate("document.querySelector('.jazzy-actions-bottom').getBoundingClientRect().toJSON()")
    assert footer["bottom"] == viewport["height"]
    assert actions["bottom"] <= footer["top"] + 1
    assert page.evaluate("getComputedStyle(document.querySelector('footer.footer')).backgroundColor") != "rgba(0, 0, 0, 0)"
    context.close()


@pytest.mark.screenshots
@requires_screenshots
@pytest.mark.parametrize("viewport", [DESKTOP, PHONE], ids=["desktop", "phone"])
def test_anchor_target_lands_below_the_fixed_bar(tweaked_server, browser, viewport):
    """A jump to an anchor stops below the fixed top bar, not under it."""
    context, page = _open(browser, tweaked_server, viewport)
    page.goto(f"{tweaked_server.base_url}/admin/blog/post/", wait_until="networkidle")
    page.evaluate("document.querySelector('#changelist-form').id = 'anchor-target'")
    page.evaluate("location.hash = 'anchor-target'")
    page.wait_for_timeout(100)

    bar_bottom = page.evaluate(f"({BAR}).getBoundingClientRect().bottom")
    assert page.evaluate("scrollY") > 0
    assert page.evaluate("document.getElementById('anchor-target').getBoundingClientRect().top") >= bar_bottom
    context.close()


@pytest.mark.screenshots
@requires_screenshots
def test_phone_menu_scrolls_inside_the_fixed_bar(tweaked_server, browser):
    """The open phone menu fits under the fixed bar and scrolls on its own."""
    context, page = _open(browser, tweaked_server, {"width": 390, "height": 400})
    page.goto(f"{tweaked_server.base_url}/admin/blog/post/", wait_until="networkidle")
    page.click("#jazzy-sidebar .navbar-toggler")
    page.wait_for_selector("#sidebar-menu.show")
    page.wait_for_timeout(400)

    menu = page.evaluate(
        "(() => { const m = document.querySelector('#sidebar-menu');"
        " return {bottom: m.getBoundingClientRect().bottom, overflowY: getComputedStyle(m).overflowY}; })()"
    )
    assert menu["bottom"] <= 400
    assert menu["overflowY"] == "auto"
    context.close()


@pytest.mark.screenshots
@requires_screenshots
def test_changelist_table_still_scrolls_sideways_under_the_fixed_bar(tweaked_server, browser):
    """The changelist's own horizontal scroller keeps working on a phone."""
    context, page = _open(browser, tweaked_server, PHONE)
    page.goto(f"{tweaked_server.base_url}/admin/blog/post/", wait_until="networkidle")

    scroller = "document.querySelector('#changelist-form .table-responsive')"
    assert page.evaluate(f"{scroller}.scrollWidth > {scroller}.clientWidth")
    page.evaluate(f"{scroller}.scrollLeft = 200")
    assert page.evaluate(f"{scroller}.scrollLeft") > 0
    assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
    context.close()


@pytest.mark.screenshots
@requires_screenshots
def test_language_menu_keeps_its_own_height_cap_in_the_fixed_bar(tweaked_server, browser):
    """The fixed bar's dropdown cap yields to the language chooser's 60vh rule."""
    context, page = _open(browser, tweaked_server, DESKTOP)
    page.goto(f"{tweaked_server.base_url}/admin/", wait_until="networkidle")
    page.evaluate(
        "document.querySelector('header.navbar .navbar-nav.order-md-last').insertAdjacentHTML('afterbegin',"
        " '<div class=\"nav-item dropdown jazzy-language-chooser\"><div class=\"dropdown-menu\" id=\"probe\"></div></div>')"
    )

    assert page.evaluate("getComputedStyle(document.getElementById('probe')).maxHeight") == f"{DESKTOP['height'] * 6 // 10}px"
    context.close()


@pytest.mark.screenshots
@requires_screenshots
def test_unfixed_sidebar_scrolls_its_menu_and_collapses(tweaked_server, browser):
    """sidebar_fixed False: a sidebar taller than the page still reaches its last item, and the toggle hides it."""
    context, page = _open(browser, tweaked_server, {"width": 1440, "height": 400})
    page.goto(f"{tweaked_server.base_url}/admin/blog/post/1/history/", wait_until="networkidle")
    page.evaluate("document.querySelectorAll('#jazzy-navigation .dropdown-menu').forEach(m => m.classList.add('show'))")

    last = page.locator("#jazzy-navigation .dropdown-item").last
    last.scroll_into_view_if_needed()
    box = last.bounding_box()
    assert 0 <= box["y"] and box["y"] + box["height"] <= 400
    page.click("#jazzy-sidebar-toggle")
    page.wait_for_function("document.querySelector('#jazzy-sidebar').getBoundingClientRect().width === 0")
    context.close()
