"""Sidebar menu state after a page move (browser pass): an htmx move ends as a page load of the same address does.

Desktop, phone and collapsed rail, in English and Arabic; the move is the one django-admin-htmx makes (PAGE_MOVE).
"""

import pytest

from .conftest import fresh_context, login, requires_screenshots
from .test_htmx_page_hooks import PAGE_MOVE

pytestmark = [pytest.mark.screenshots, requires_screenshots]

DESKTOP = {"width": 1440, "height": 900}
PHONE = {"width": 390, "height": 600}

MENU_STATE = """() => {
  const nav = document.getElementById('jazzy-navigation');
  const titles = (els) => [...els].map((el) => el.textContent.trim());
  return {
    openMenus: titles([...nav.querySelectorAll('.dropdown-menu.show')].map((m) => m.previousElementSibling)),
    openToggles: titles(nav.querySelectorAll('.dropdown-toggle.show, .dropdown-toggle[aria-expanded=true]')),
    active: [...document.querySelectorAll('#jazzy-sidebar a.active')].map((a) => a.getAttribute('href')),
    phoneMenuOpen: document.getElementById('sidebar-menu').classList.contains('show'),
    contentTop: Math.round(document.getElementById('content-start').getBoundingClientRect().top),
  };
}"""

SETTLED = "!document.querySelector('.collapsing')"


def _open(browser, server, viewport, lang="en", rail=False):
    """Logged-in page at a viewport and language, with the sidebar collapsed to the rail when asked."""
    context = fresh_context(browser, server.base_url, "light", viewport)
    host = server.base_url.split("//")[1].split(":")[0]
    cookies = {"django_language": lang, **({"jazzy_menu": "closed"} if rail else {})}
    context.add_cookies([{"name": k, "value": v, "domain": host, "path": "/"} for k, v in cookies.items()])
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    login(page, server.base_url)
    return context, page, errors


def _state(page):
    """The sidebar's menu state once the phone menu's animation has ended."""
    page.wait_for_function(SETTLED)
    return page.evaluate(MENU_STATE)


def _open_app_menu_by_hand(page, model_href):
    """Open the menu of the app that lists model_href, as a click on its title does; a phone opens its menu first."""
    if page.is_visible("#jazzy-sidebar .navbar-toggler"):
        page.click("#jazzy-sidebar .navbar-toggler")
        page.wait_for_function(SETTLED)
    page.evaluate(
        "(h) => document.querySelector(`#jazzy-navigation a[href='${h}']`).closest('.dropdown').firstElementChild.click()",
        model_href,
    )
    page.wait_for_function(SETTLED)


@pytest.mark.parametrize("target", ["/admin/auth/user/", "/admin/blog/tag/"], ids=["other-app", "same-app"])
@pytest.mark.parametrize("lang", ["en", "ar"])
@pytest.mark.parametrize("layout", ["desktop", "phone", "rail"])
def test_page_move_leaves_the_menus_as_a_page_load(demo_server, browser, layout, lang, target):
    """A move with the Authentication menu opened by hand ends with the target's menu alone open, phone menu shut."""
    base = demo_server.base_url
    context, page, errors = _open(browser, demo_server, PHONE if layout == "phone" else DESKTOP, lang, layout == "rail")
    page.goto(f"{base}/admin/blog/author/", wait_until="networkidle")
    _open_app_menu_by_hand(page, "/admin/auth/user/")
    assert len(_state(page)["openMenus"]) == 2

    page.evaluate(PAGE_MOVE, f"{base}{target}")
    moved = _state(page)
    page.goto(f"{base}{target}", wait_until="networkidle")
    loaded = _state(page)
    context.close()

    assert moved == loaded
    assert len(loaded["openMenus"]) == 1 and target in loaded["active"]
    assert errors == []


def test_menu_opened_by_hand_stays_open_while_the_page_stays(demo_server, browser):
    """A swap inside the page (content-main) keeps the menu the user opened."""
    base = demo_server.base_url
    context, page, errors = _open(browser, demo_server, DESKTOP)
    page.goto(f"{base}/admin/blog/author/", wait_until="networkidle")
    _open_app_menu_by_hand(page, "/admin/auth/user/")
    opened = _state(page)

    page.evaluate("document.getElementById('content-main').dispatchEvent(new CustomEvent('htmx:load', {bubbles: true}))")
    after = _state(page)
    context.close()

    assert len(opened["openMenus"]) == 2
    assert after == opened
    assert errors == []


@pytest.mark.parametrize("button", ["_continue", "_saveasnew"])
def test_saved_object_page_marks_its_sidebar_entry(demo_server, browser, button):
    """After Save and continue or Save as new, the success message's link to the object leaves the sidebar entry marked."""
    base = demo_server.base_url
    context, page, errors = _open(browser, demo_server, DESKTOP)
    page.goto(f"{base}/admin/blog/tag/1/change/", wait_until="networkidle")
    with page.expect_navigation(wait_until="networkidle"):
        page.evaluate(
            "(name) => { const form = document.querySelector('#content-main form');"
            " form.insertAdjacentHTML('beforeend', `<input type=hidden name=${name} value=1>`); form.submit(); }",
            button,
        )
    saved_url = page.url
    assert page.is_visible(f".alert-success a[href='{saved_url.removeprefix(base)}']")
    after_save = _state(page)
    page.goto(saved_url, wait_until="networkidle")
    loaded = _state(page)
    if button == "_saveasnew":
        page.goto(saved_url.replace("/change/", "/delete/"), wait_until="networkidle")
        with page.expect_navigation(wait_until="networkidle"):
            page.click("#content-main form [type=submit]")
        assert page.url == f"{base}/admin/blog/tag/"
    context.close()

    assert "/admin/blog/tag/" in loaded["active"]
    assert after_save == loaded
    assert errors == []


def test_own_user_page_marks_the_users_entry(demo_server, browser):
    """The sidebar's avatar link to the signed-in user's own page leaves Users marked."""
    base = demo_server.base_url
    context, page, errors = _open(browser, demo_server, DESKTOP)
    own_url = page.get_attribute("#sidebar-menu .flex-fill a", "href")
    page.goto(f"{base}{own_url}", wait_until="networkidle")
    state = _state(page)
    context.close()

    assert "/admin/auth/user/" in state["active"]
    assert errors == []
