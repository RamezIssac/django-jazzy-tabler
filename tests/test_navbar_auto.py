"""navbar_fixed "auto", the default: the top bar hides on scroll down and returns on scroll up (browser pass, opt-in).

The bar is the header from 992px up and the sidebar's bar below. main.js marks <html> with jazzy-navbar-away.
"""

import pytest

from jazzy_tabler.settings import SKINS

from .conftest import _boot_server, fresh_context, login, requires_screenshots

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
def test_bar_hides_on_scroll_down_and_returns_on_scroll_up(demo_server, browser, viewport, lang):
    """Scroll down hides the bar without moving the content, scroll up and the top of the page bring it back."""
    context, page = _open(browser, demo_server, viewport, lang)
    _goto(page, f"{demo_server.base_url}/admin/blog/post/")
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


def test_mouse_at_the_upper_edge_brings_the_bar_back_and_holds_it(demo_server, browser):
    """A mouse at the window's upper edge shows the bar; on the bar it stays through a scroll down."""
    context, page = _open(browser, demo_server, DESKTOP)
    _goto(page, f"{demo_server.base_url}/admin/blog/post/")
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


def test_keyboard_focus_brings_the_bar_back_without_a_jump(demo_server, browser):
    """Shift+Tab from the content into the hidden bar shows it, keeps the scroll position and holds the bar."""
    context, page = _open(browser, demo_server, DESKTOP)
    _goto(page, f"{demo_server.base_url}/admin/blog/post/")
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


def test_open_account_menu_holds_the_bar(demo_server, browser):
    """While a menu of the bar is open, a scroll down leaves the bar in place; once it shuts, the bar can go."""
    context, page = _open(browser, demo_server, DESKTOP)
    _goto(page, f"{demo_server.base_url}/admin/blog/post/")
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


def test_open_phone_menu_holds_the_bar(demo_server, browser):
    """At phone width the open menu keeps the bar in view through a scroll down."""
    context, page = _open(browser, demo_server, PHONE)
    _goto(page, f"{demo_server.base_url}/admin/blog/post/")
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
def test_bar_slides_only_without_reduced_motion(demo_server, browser, viewport, reduced_motion, duration):
    """The bar slides in 0.2s; with prefers-reduced-motion it moves at once."""
    context, page = _open(browser, demo_server, viewport, reduced_motion=reduced_motion)
    _goto(page, f"{demo_server.base_url}/admin/blog/post/")

    assert page.evaluate(f"getComputedStyle({BAR}).transitionDuration") == duration
    _close(context, page)


def test_page_move_brings_the_bar_back(demo_server, browser):
    """An htmx page move ends with the bar in view."""
    context, page = _open(browser, demo_server, DESKTOP)
    _goto(page, f"{demo_server.base_url}/admin/blog/post/")
    _wheel(page, 600, DESKTOP)
    assert page.evaluate(AWAY)

    page.evaluate("document.getElementById('content-start').dispatchEvent(new CustomEvent('htmx:load', {bubbles: true}))")
    assert not page.evaluate(AWAY)
    _close(context, page)


def test_touch_phone_menu_holds_the_bar_until_it_shuts(demo_server, browser):
    """On a touch phone the open menu holds the bar; once a tap shuts it, the next scroll down hides the bar."""
    context = browser.new_context(viewport=PHONE, has_touch=True, is_mobile=True)
    context.add_init_script("localStorage.setItem('jazzy-theme-mode', 'light');")
    page = context.new_page()
    page.errors = []
    page.on("pageerror", lambda exc: page.errors.append(str(exc)))
    login(page, demo_server.base_url)
    _goto(page, f"{demo_server.base_url}/admin/blog/post/")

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


JUMPS = {
    "anchor": "location.hash = 'jump-target'",
    "focus": "document.getElementById('jump-target').focus()",
    "scroll": "document.getElementById('jump-target').scrollIntoView()",
}


@pytest.mark.parametrize("jump", JUMPS.values(), ids=JUMPS.keys())
@pytest.mark.parametrize("lang", ["en", "ar"])
@pytest.mark.parametrize("viewport", [DESKTOP, PHONE], ids=["desktop", "phone"])
def test_jump_up_lands_below_the_returning_bar(demo_server, browser, viewport, lang, jump):
    """With the bar away, a jump up to an anchor or a field stops below the bar that returns with it."""
    context, page = _open(browser, demo_server, viewport, lang)
    _goto(page, f"{demo_server.base_url}/admin/blog/post/1/change/")
    page.evaluate("document.querySelector('#id_title').insertAdjacentHTML('beforebegin', '<a id=jump-target tabindex=-1>x</a>')")
    _wheel(page, 1200, viewport)
    assert page.evaluate(AWAY)

    page.evaluate(f"new Promise(done => {{ addEventListener('scrollend', done, {{once: true}}); {jump}; }}).then(() => 0)")
    page.wait_for_timeout(400)
    target = page.evaluate("document.getElementById('jump-target').getBoundingClientRect().toJSON()")
    assert not page.evaluate(AWAY)
    assert _bar_rect(page)["bottom"] <= target["top"] < viewport["height"]
    _close(context, page)


@pytest.mark.parametrize("lang", ["en", "ar"])
@pytest.mark.parametrize("viewport", [DESKTOP, PHONE], ids=["desktop", "phone"])
def test_shift_tab_up_a_form_stays_clear_of_the_bar(demo_server, browser, viewport, lang):
    """Shift+Tab from the save row up to the first field: no focused control ends under the bar."""
    context, page = _open(browser, demo_server, viewport, lang, reduced_motion="reduce")
    page.goto(f"{demo_server.base_url}/admin/blog/post/1/change/", wait_until="networkidle")
    page.focus(".jazzy-actions-bottom [name=_save]")
    _wheel(page, 1200, viewport)

    tops = {}
    for _ in range(40):
        page.keyboard.press("Shift+Tab")
        page.wait_for_timeout(80)
        focused = page.evaluate(
            f"(() => {{ const e = document.activeElement; return {{id: e.id, bar: {BAR}.contains(e),"
            f" clear: e.getBoundingClientRect().top - {BAR}.getBoundingClientRect().bottom}}; }})()"
        )
        if focused["bar"]:
            break
        tops[focused["id"]] = focused["clear"]
    assert "id_title" in tops
    assert min(tops.values()) >= 0
    _close(context, page)


@pytest.mark.parametrize("lang", ["en", "ar"])
@pytest.mark.parametrize("viewport", [DESKTOP, PHONE], ids=["desktop", "phone"])
def test_sticky_heading_follows_the_bar(demo_server, browser, viewport, lang):
    """A heading at top: var(--jazzy-navbar-space) is at the top while the bar is away and right below it after."""
    context, page = _open(browser, demo_server, viewport, lang)
    _goto(page, f"{demo_server.base_url}/admin/blog/post/")
    page.evaluate(
        "document.querySelector('.page-body').insertAdjacentHTML('afterbegin', '<div>"
        '<div id="heading" style="position: sticky; top: var(--jazzy-navbar-space)">Heading</div>'
        "<div style=\"height: 2000px\"></div></div>')"
    )
    heading = "document.getElementById('heading').getBoundingClientRect().top"

    _wheel(page, 900, viewport)
    assert page.evaluate(AWAY)
    assert page.evaluate(heading) == 0
    _wheel(page, -100, viewport)
    assert page.evaluate(heading) == _bar_rect(page)["bottom"] > 0
    _close(context, page)


@pytest.mark.parametrize("double", [False, True], ids=["one-click", "double-click-on-a-slow-answer"])
@pytest.mark.parametrize("viewport", [DESKTOP, PHONE], ids=["desktop", "phone"])
def test_scrolled_form_saves_what_was_typed(demo_server, browser, viewport, double):
    """Type after scrolling down and back up, click Save at once: the reopened form shows the typed title."""
    context, page = _open(browser, demo_server, viewport)
    url = f"{demo_server.base_url}/admin/blog/post/2/change/"
    page.goto(url, wait_until="networkidle")
    original = page.input_value("#id_title")
    title = f"Typed at {viewport['width']}px, double={double}"
    if double:
        page.route("**/post/2/change/", lambda route: (page.wait_for_timeout(700), route.continue_()))

    _wheel(page, 900, viewport)
    assert page.evaluate(AWAY)
    _wheel(page, -900, viewport)
    page.click("#id_title", click_count=3)
    page.keyboard.type(title)
    _wheel(page, 300, viewport)
    save = page.locator(".jazzy-actions-bottom [name=_save]")
    with page.expect_navigation(url="**/admin/blog/post/"):
        save.dblclick() if double else save.click()

    page.unroute_all()
    page.goto(url, wait_until="networkidle")
    assert page.input_value("#id_title") == title
    page.fill("#id_title", original)
    with page.expect_navigation(url="**/admin/blog/post/"):
        save.click()
    _close(context, page)


@pytest.mark.parametrize("mode", ["light", "dark"])
def test_bar_covers_the_page_behind_it_in_every_skin(demo_server, browser, mode):
    """The bar is over the content after a scroll up: no skin leaves its background see-through."""
    context = fresh_context(browser, demo_server.base_url, mode, DESKTOP)
    page = context.new_page()
    login(page, demo_server.base_url)
    page.goto(f"{demo_server.base_url}/admin/", wait_until="networkidle")
    for skin in SKINS:
        page.evaluate(f"window.jazzyChooseSkin('{skin}')")
        colour = page.evaluate(f"getComputedStyle({BAR}).backgroundColor")
        assert colour.startswith("rgb("), f"{skin}: {colour}"
    context.close()


@pytest.mark.parametrize("viewport", [DESKTOP, PHONE], ids=["desktop", "phone"])
def test_failed_save_shows_the_first_error_clear_of_the_bar(demo_server, browser, viewport):
    """Save a scrolled form with an empty title: the answer shows the title's error below the bar."""
    context, page = _open(browser, demo_server, viewport)
    page.goto(f"{demo_server.base_url}/admin/blog/post/2/change/", wait_until="networkidle")
    page.fill("#id_title", "")
    _wheel(page, 1200, viewport)
    assert page.evaluate(AWAY)

    with page.expect_navigation():
        page.click(".jazzy-actions-bottom [name=_save]")
    error = page.locator(".field-title .errorlist").bounding_box()
    assert _bar_rect(page)["bottom"] <= error["y"]
    assert error["y"] + error["height"] <= viewport["height"]
    _close(context, page)


@pytest.fixture(scope="module")
def no_sidebar_server(tmp_path_factory):
    """The demo with show_sidebar False: below 992px its pages have no bar."""
    server = _boot_server(tmp_path_factory.mktemp("no-sidebar"), "no-sidebar", extra_env={"DEMO_SETTINGS": '{"show_sidebar": false}'})
    yield server
    server.stop()


@pytest.mark.parametrize(("viewport", "space"), [(DESKTOP, 56), (PHONE, 0)], ids=["desktop", "phone"])
def test_page_without_a_bar_keeps_no_room_for_one(no_sidebar_server, browser, viewport, space):
    """Without the sidebar the header is the only bar: a sticky element's top is 0 where the header is hidden."""
    context, page = _open(browser, no_sidebar_server, viewport)
    _goto(page, f"{no_sidebar_server.base_url}/admin/blog/post/")
    page.evaluate("document.body.insertAdjacentHTML('beforeend', '<i id=probe style=\"position: sticky; top: var(--jazzy-navbar-space)\"></i>')")

    assert page.evaluate("getComputedStyle(document.getElementById('probe')).top") == f"{space}px"
    _close(context, page)
