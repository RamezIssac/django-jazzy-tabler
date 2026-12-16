"""Skin menu and light/dark toggle in the header at phone and desktop widths (browser pass, opt-in)."""

import re

import pytest

from .conftest import fresh_context, login, requires_screenshots

PHONE = {"width": 390, "height": 844}
SKIN_MENU = "[aria-label=Skin]:visible"
MODE_TOGGLE = "[title='Toggle dark mode']:visible"


@pytest.mark.django_db
def test_header_ids_are_unique(admin_client, settings):
    """The shared header includes render twice (desktop and mobile) without repeating an element id."""
    settings.JAZZY_UI_TWEAKS = {"skin_chooser": True}
    ids = re.findall(r'\sid="([^"]+)"', admin_client.get("/admin/").content.decode())

    assert len(ids) == len(set(ids)), sorted({i for i in ids if ids.count(i) > 1})


def _admin_page(demo_server, browser, viewport):
    """Logged-in light-mode page on the admin index at the given viewport."""
    context = fresh_context(browser, demo_server.base_url, "light")
    page = context.new_page()
    page.set_viewport_size(viewport)
    login(page, demo_server.base_url)
    page.goto(f"{demo_server.base_url}/admin/", wait_until="networkidle")
    return page


@pytest.mark.screenshots
@requires_screenshots
def test_phone_skin_menu_applies_and_remembers_the_pick(demo_server, browser):
    """At phone width the header skin menu opens inside the viewport, applies a pick and keeps it on reload."""
    page = _admin_page(demo_server, browser, PHONE)
    skin = "document.documentElement.getAttribute('data-jazzy-skin')"

    page.click(SKIN_MENU)
    menu = page.locator(".jazzy-skin-chooser .dropdown-menu.show").bounding_box()
    assert menu and menu["x"] >= 0 and menu["x"] + menu["width"] <= PHONE["width"], menu
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.click('[data-jazzy-skin-choice="sus4"]:visible')
    assert page.evaluate(skin) == "sus4"

    page.reload(wait_until="networkidle")
    assert page.evaluate(skin) == "sus4"
    assert page.get_attribute('.jazzy-skin-chooser:visible [data-jazzy-skin-choice="sus4"]', "aria-pressed") == "true"
    page.context.close()


@pytest.mark.screenshots
@requires_screenshots
def test_phone_mode_toggle_switches_light_and_dark(demo_server, browser):
    """At phone width the header toggle switches the page to dark and back to light."""
    page = _admin_page(demo_server, browser, PHONE)
    mode = "document.documentElement.getAttribute('data-bs-theme')"

    page.click(MODE_TOGGLE)
    assert page.evaluate(mode) == "dark"
    assert page.locator(".jazzy-mode-icon-light:visible").count() == 1
    page.click(MODE_TOGGLE)
    assert page.evaluate(mode) == "light"
    page.context.close()


@pytest.mark.screenshots
@requires_screenshots
def test_desktop_shows_only_the_top_header_controls(demo_server, browser):
    """At desktop width only the top header carries a visible skin menu and toggle."""
    page = _admin_page(demo_server, browser, {"width": 1440, "height": 900})

    for selector in (SKIN_MENU, MODE_TOGGLE):
        controls = page.locator(selector)
        assert controls.count() == 1, selector
        assert controls.evaluate("el => !!el.closest('header')"), selector
    page.context.close()
