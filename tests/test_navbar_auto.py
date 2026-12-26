"""navbar_fixed "auto": the top bar hides on scroll down and returns on scroll up (browser pass, opt-in).

The bar is the header from 992px up and the sidebar's bar below. main.js marks <html> with jazzy-navbar-away.
"""

import pytest

from .conftest import fresh_context, login, requires_screenshots

pytestmark = [pytest.mark.screenshots, requires_screenshots]

DESKTOP = {"width": 1440, "height": 600}
PHONE = {"width": 390, "height": 600}
BAR = "(innerWidth >= 992 ? document.querySelector('header.navbar') : document.querySelector('#jazzy-sidebar'))"
AWAY = "document.documentElement.classList.contains('jazzy-navbar-away')"
# Where the page header sits in the document: the same whether the bar is shown or away.
CONTENT_TOP = "document.querySelector('.page-header').getBoundingClientRect().top + scrollY"


def _open(browser, server, viewport, lang="en", reduced_motion="no-preference"):
    """Logged-in page at a viewport and language; fails the test on a page error at close."""
    context = fresh_context(browser, server.base_url, "light", viewport)
    host = server.base_url.split("//")[1].split(":")[0]
    context.add_cookies([{"name": "django_language", "value": lang, "domain": host, "path": "/"}])
    page = context.new_page()
    page.emulate_media(reduced_motion=reduced_motion)
    page.errors = []
    page.on("pageerror", lambda exc: page.errors.append(str(exc)))
    login(page, server.base_url)
    return context, page


def _goto(page, url):
    """Load url and lengthen its body by 2000px: every scroll in a test moves the page."""
    page.goto(url, wait_until="networkidle")
    page.evaluate("document.querySelector('.page-body').style.paddingBottom = '2000px'")


def _wheel(page, dy, viewport):
    """Scroll with the mouse wheel over the middle of the page and let the bar settle."""
    page.mouse.move(viewport["width"] / 2, viewport["height"] / 2)
    page.mouse.wheel(0, dy)
    page.wait_for_timeout(400)


def _bar_rect(page):
    """The bar's box on screen."""
    return page.evaluate(f"{BAR}.getBoundingClientRect().toJSON()")


def _close(context, page):
    """Close the context and assert the page raised no script error."""
    context.close()
    assert page.errors == []


@pytest.mark.parametrize("lang", ["en", "ar"])
@pytest.mark.parametrize("viewport", [DESKTOP, PHONE], ids=["desktop", "phone"])
def test_bar_hides_on_scroll_down_and_returns_on_scroll_up(auto_server, browser, viewport, lang):
    """Scroll down hides the bar without moving the content, scroll up and the top of the page bring it back."""
    context, page = _open(browser, auto_server, viewport, lang)
    _goto(page, f"{auto_server.base_url}/admin/blog/post/")
    content_top = page.evaluate(CONTENT_TOP)

    _wheel(page, 40, viewport)
    assert not page.evaluate(AWAY)
    _wheel(page, 560, viewport)
    assert page.evaluate(AWAY)
    assert _bar_rect(page)["bottom"] <= 0
    assert page.evaluate(CONTENT_TOP) == content_top

    _wheel(page, -100, viewport)
    assert not page.evaluate(AWAY)
    assert _bar_rect(page)["top"] == 0
    assert page.evaluate(CONTENT_TOP) == content_top

    _wheel(page, 300, viewport)
    assert page.evaluate(AWAY)
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(400)
    assert not page.evaluate(AWAY)
    _close(context, page)


def test_mouse_at_the_upper_edge_brings_the_bar_back_and_holds_it(auto_server, browser):
    """A mouse at the window's upper edge shows the bar; on the bar it stays through a scroll down."""
    context, page = _open(browser, auto_server, DESKTOP)
    _goto(page, f"{auto_server.base_url}/admin/blog/post/")
    _wheel(page, 600, DESKTOP)
    assert page.evaluate(AWAY)

    page.mouse.move(700, 60)
    assert page.evaluate(AWAY)
    page.mouse.move(700, 10)
    page.mouse.move(700, 20)
    page.wait_for_timeout(400)
    assert not page.evaluate(AWAY)

    page.mouse.wheel(0, 300)
    page.wait_for_timeout(400)
    assert not page.evaluate(AWAY)
    assert _bar_rect(page)["top"] == 0

    _wheel(page, 300, DESKTOP)
    assert page.evaluate(AWAY)
    _close(context, page)


def test_keyboard_focus_brings_the_bar_back_without_a_jump(auto_server, browser):
    """Shift+Tab from the content into the hidden bar shows it, keeps the scroll position and holds the bar."""
    context, page = _open(browser, auto_server, DESKTOP)
    _goto(page, f"{auto_server.base_url}/admin/blog/post/")
    _wheel(page, 600, DESKTOP)
    assert page.evaluate(AWAY)
    scrolled = page.evaluate("scrollY")

    page.evaluate("document.querySelector('.page-header .breadcrumb a').focus({preventScroll: true})")
    page.keyboard.press("Shift+Tab")
    page.wait_for_timeout(400)
    assert page.evaluate("document.querySelector('header.navbar').contains(document.activeElement)")
    assert not page.evaluate(AWAY)
    assert page.evaluate("scrollY") == scrolled
    assert _bar_rect(page)["top"] == 0

    _wheel(page, 300, DESKTOP)
    assert not page.evaluate(AWAY)
    _close(context, page)


def test_open_account_menu_holds_the_bar(auto_server, browser):
    """While a menu of the bar is open, a scroll down leaves the bar in place; once it shuts, the bar can go."""
    context, page = _open(browser, auto_server, DESKTOP)
    _goto(page, f"{auto_server.base_url}/admin/blog/post/")
    _wheel(page, 400, DESKTOP)
    _wheel(page, -100, DESKTOP)
    assert not page.evaluate(AWAY)

    page.click("header.navbar [aria-label=Account]")
    page.wait_for_selector("header.navbar .dropdown-menu.show")
    page.mouse.move(400, 500)
    page.mouse.wheel(0, 300)
    page.wait_for_timeout(400)
    assert not page.evaluate(AWAY)

    page.keyboard.press("Escape")
    page.evaluate("document.activeElement.blur()")
    _wheel(page, 300, DESKTOP)
    assert page.evaluate(AWAY)
    _close(context, page)


def test_open_phone_menu_holds_the_bar(auto_server, browser):
    """At phone width the open menu keeps the bar in view through a scroll down."""
    context, page = _open(browser, auto_server, PHONE)
    _goto(page, f"{auto_server.base_url}/admin/blog/post/")
    _wheel(page, 300, PHONE)
    _wheel(page, -100, PHONE)
    assert not page.evaluate(AWAY)

    page.click("#jazzy-sidebar .navbar-toggler")
    page.wait_for_selector("#sidebar-menu.show")
    page.wait_for_timeout(400)
    page.evaluate("window.scrollBy(0, 200)")
    page.wait_for_timeout(400)
    assert not page.evaluate(AWAY)
    assert _bar_rect(page)["top"] == 0
    _close(context, page)


@pytest.mark.parametrize(("reduced_motion", "duration"), [("no-preference", "0.2s"), ("reduce", "0s")])
@pytest.mark.parametrize("viewport", [DESKTOP, PHONE], ids=["desktop", "phone"])
def test_bar_slides_only_without_reduced_motion(auto_server, browser, viewport, reduced_motion, duration):
    """The bar slides in 0.2s; with prefers-reduced-motion it moves at once."""
    context, page = _open(browser, auto_server, viewport, reduced_motion=reduced_motion)
    _goto(page, f"{auto_server.base_url}/admin/blog/post/")

    assert page.evaluate(f"getComputedStyle({BAR}).transitionDuration") == duration
    _close(context, page)


def test_page_move_brings_the_bar_back(auto_server, browser):
    """An htmx page move ends with the bar in view."""
    context, page = _open(browser, auto_server, DESKTOP)
    _goto(page, f"{auto_server.base_url}/admin/blog/post/")
    _wheel(page, 600, DESKTOP)
    assert page.evaluate(AWAY)

    page.evaluate("document.getElementById('content-start').dispatchEvent(new CustomEvent('htmx:load', {bubbles: true}))")
    assert not page.evaluate(AWAY)
    _close(context, page)


def test_touch_phone_menu_holds_the_bar_until_it_shuts(auto_server, browser):
    """On a touch phone the open menu holds the bar; once a tap shuts it, the next scroll down hides the bar."""
    context = browser.new_context(viewport=PHONE, has_touch=True, is_mobile=True)
    context.add_init_script("localStorage.setItem('jazzy-theme-mode', 'light');")
    page = context.new_page()
    page.errors = []
    page.on("pageerror", lambda exc: page.errors.append(str(exc)))
    login(page, auto_server.base_url)
    _goto(page, f"{auto_server.base_url}/admin/blog/post/")

    def scroll(dy):
        page.evaluate(f"window.scrollBy(0, {dy})")
        page.wait_for_timeout(400)

    scroll(300)
    scroll(-100)
    assert not page.evaluate(AWAY)
    page.tap("#jazzy-sidebar .navbar-toggler")
    page.wait_for_selector("#sidebar-menu.show")
    page.wait_for_timeout(400)
    scroll(200)
    assert not page.evaluate(AWAY)

    page.tap("#jazzy-sidebar .navbar-toggler")
    page.wait_for_function("!document.querySelector('#sidebar-menu').matches('.show, .collapsing')")
    scroll(200)
    assert page.evaluate(AWAY)
    _close(context, page)
