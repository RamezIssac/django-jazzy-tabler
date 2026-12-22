"""Theme hooks for an htmx page move (browser pass), driven by the events an htmx companion dispatches.

No htmx on the page: each test fires `htmx:load` or `admin-htmx:errors-placed` itself, as django-admin-htmx does.
"""

import pytest

from .conftest import fresh_context, login, requires_screenshots

pytestmark = [pytest.mark.screenshots, requires_screenshots]

COUNTS = """() => ({
  select2: document.querySelectorAll('#content-main .select2-container').length,
  autocomplete: document.querySelectorAll('#content-main .select2-container--admin-autocomplete').length,
  plainOnAutocomplete: document.querySelectorAll('#content-main .admin-autocomplete + .select2-container--default').length,
  filters: document.querySelectorAll('#change-list-filters .select2-container').length,
  addRows: document.querySelectorAll('#content-main .add-row a.btn').length,
})"""

# What django-admin-htmx does on a page move: place the fetched page's region and body class, then htmx:load.
PAGE_MOVE = """async (url) => {
  const page = new DOMParser().parseFromString(await (await fetch(url)).text(), 'text/html');
  history.pushState(null, '', url);
  document.body.className = page.body.className;
  document.getElementById('content-start').replaceWith(page.getElementById('content-start'));
  document.getElementById('content-start').dispatchEvent(new CustomEvent('htmx:load', {bubbles: true}));
}"""

LOAD_AGAIN = """(id) => document.getElementById(id).dispatchEvent(new CustomEvent('htmx:load', {bubbles: true}))"""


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


def active_sidebar(page):
    """Text of the sidebar links marked active."""
    return page.eval_on_selector_all("#jazzy-sidebar a.active", "links => links.map((a) => a.textContent.trim())")


@pytest.mark.parametrize("region", ["content-main", "content-start"])
def test_change_form_init_runs_once_per_element(page, demo_server, region):
    page.goto(f"{demo_server.base_url}/admin/blog/post/1/change/", wait_until="networkidle")
    loaded = page.evaluate(COUNTS)

    page.evaluate(LOAD_AGAIN, region)
    page.evaluate(LOAD_AGAIN, region)

    assert loaded["autocomplete"] == 1
    assert page.evaluate(COUNTS) == loaded


def test_changelist_init_runs_once_per_element(page, demo_server):
    page.goto(f"{demo_server.base_url}/admin/blog/post/", wait_until="networkidle")
    loaded = page.evaluate(COUNTS)

    page.evaluate(LOAD_AGAIN, "content-main")
    page.evaluate(LOAD_AGAIN, "content-start")

    assert loaded["filters"] == 4
    assert page.evaluate(COUNTS) == loaded


def test_page_move_initialises_the_new_region_and_the_sidebar_follows(page, demo_server):
    base = demo_server.base_url
    page.goto(f"{base}/admin/blog/category/1/change/", wait_until="networkidle")
    page.evaluate("document.getElementById('jazzy-sidebar').dataset.kept = 'yes'")
    assert active_sidebar(page) == ["Blog", "Categories"]

    page.evaluate(PAGE_MOVE, f"{base}/admin/blog/post/1/change/")

    assert active_sidebar(page) == ["Blog", "Posts"]
    assert page.get_attribute("#jazzy-sidebar", "data-kept") == "yes"
    counts = page.evaluate(COUNTS)
    assert counts["select2"] >= 1
    assert counts["plainOnAutocomplete"] == 0


def test_page_move_to_a_changelist_initialises_its_filters(page, demo_server):
    base = demo_server.base_url
    page.goto(f"{base}/admin/blog/category/", wait_until="networkidle")

    page.evaluate(PAGE_MOVE, f"{base}/admin/blog/post/")

    assert page.evaluate(COUNTS)["filters"] == 4
    assert active_sidebar(page) == ["Blog", "Posts"]


def test_errors_placed_shows_the_tab_with_the_first_error(page, demo_server):
    page.goto(f"{demo_server.base_url}/admin/blog/post/1/change/", wait_until="networkidle")
    assert not page.is_visible("#tab-comments")

    page.evaluate("""() => {
      document.getElementById('errors-comments-0-text').innerHTML = '<ul class="errorlist"><li>Required.</li></ul>';
      document.body.dispatchEvent(new CustomEvent('admin-htmx:errors-placed', {bubbles: true}));
    }""")

    page.wait_for_selector("#tab-comments.active.show")
    assert page.is_visible("#errors-comments-0-text li")


def test_page_load_with_an_error_in_a_tab_shows_that_tab(page, demo_server):
    page.goto(f"{demo_server.base_url}/admin/blog/post/1/change/", wait_until="networkidle")
    loaded = page.evaluate(COUNTS)

    page.evaluate("document.getElementById('id_comments-0-text').value = ''")
    page.locator("input[name=_save]").first.click()
    page.wait_for_load_state("networkidle")

    page.wait_for_selector("#tab-comments.active.show")
    assert page.is_visible("#errors-comments-0-text li")
    assert page.evaluate(COUNTS) == loaded


def test_autocomplete_after_a_page_move_has_one_widget(page, demo_server):
    base = demo_server.base_url
    page.goto(f"{base}/admin/blog/author/1/change/", wait_until="networkidle")

    page.evaluate(PAGE_MOVE, f"{base}/admin/blog/post/1/change/")
    page.evaluate("django.jQuery('#content-main .admin-autocomplete').djangoAdminSelect2()")  # the package's re-init

    assert page.evaluate("document.getElementById('id_category').parentElement.querySelectorAll('.select2-container').length") == 1
