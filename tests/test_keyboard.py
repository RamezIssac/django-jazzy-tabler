"""Keyboard reach (browser pass): Tab gets to the list filters, Space opens what Enter opens."""

import pytest

from .conftest import fresh_context, login, requires_screenshots

pytestmark = [pytest.mark.screenshots, requires_screenshots]


@pytest.fixture()
def page(demo_server, browser):
    """A logged-in page that fails the test on any page error."""
    context = fresh_context(browser, demo_server.base_url, "light")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    login(page, demo_server.base_url)
    yield page
    context.close()
    assert errors == []


def test_tab_reaches_the_list_filters(page, demo_server):
    page.goto(f"{demo_server.base_url}/admin/blog/post/", wait_until="networkidle")
    page.focus("#searchbar")

    page.keyboard.press("Shift+Tab")

    assert page.evaluate("document.activeElement.closest('#change-list-filters .select2') !== null")


@pytest.mark.parametrize("key", ["Enter", "Space"])
def test_key_opens_a_sidebar_menu_entry(page, demo_server, key):
    page.goto(f"{demo_server.base_url}/admin/", wait_until="networkidle")
    toggle = page.locator("#jazzy-navigation .dropdown-toggle", has_text="Blog")
    toggle.focus()

    page.keyboard.press(key)

    assert toggle.get_attribute("aria-expanded") == "true"
    assert "show" in toggle.locator("+ .dropdown-menu").get_attribute("class").split()
    assert page.evaluate("window.scrollY") == 0


def test_space_collapses_the_sidebar(page, demo_server):
    page.goto(f"{demo_server.base_url}/admin/", wait_until="networkidle")
    page.focus("#jazzy-sidebar-toggle")

    page.keyboard.press("Space")

    assert page.evaluate("document.querySelector('.page').classList.contains('sidebar-collapsed')")


def test_space_opens_the_account_menu(page, demo_server):
    page.goto(f"{demo_server.base_url}/admin/", wait_until="networkidle")
    toggle = page.locator("header [data-bs-toggle=dropdown][aria-label]").last
    toggle.focus()

    page.keyboard.press("Space")

    assert toggle.get_attribute("aria-expanded") == "true"
