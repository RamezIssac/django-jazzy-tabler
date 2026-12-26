"""Inline lines, text boxes, changelist wrapping and after_related_objects by measured boxes (browser pass, opt-in).

The demo's author and category forms carry tabular inlines; a comment's text box opens two rows high.
"""

import pytest

from .conftest import fresh_context, login, requires_screenshots

pytestmark = [pytest.mark.screenshots, requires_screenshots]

PHONE = {"width": 390, "height": 800}
LANGS = ["en", "ar"]
AUTHOR = "/admin/blog/author/1/change/"
CATEGORY = "/admin/blog/category/1/change/"
POST = "/admin/blog/post/1/change/"
REM = 16

# The lines table's scroller and the widths of its controls.
LINE_BOXES = """(group) => {
  const scroller = document.querySelector(`${group} .table-responsive`);
  const rows = [...scroller.querySelectorAll('tr.form-row:not(.empty-form)')];
  const width = sel => rows.flatMap(r => [...r.querySelectorAll(sel)]).map(e => Math.round(e.getBoundingClientRect().width));
  return {overflow: scroller.scrollWidth - scroller.clientWidth, wrappers: width('.related-widget-wrapper'),
          selects: width('.related-widget-wrapper > :is(select:not(.select2-hidden-accessible), .select2-container)'),
          numbers: width('td > input[type=number]'),
          slack: rows.flatMap(r => [...r.querySelectorAll('td > input[type=number], td > p.datetime')])
            .map(e => Math.round(e.parentElement.getBoundingClientRect().width - e.getBoundingClientRect().width)),
          dates: rows.flatMap(r => [...r.querySelectorAll('p.datetime')]).map(p => {
            const [date, time] = [...p.querySelectorAll('input')].map(i => i.getBoundingClientRect());
            return time.top >= date.bottom && [...p.querySelectorAll('input')].every(i => i.labels.length === 1); })};
}"""
PAGE_OVERFLOW = "document.documentElement.scrollWidth - document.documentElement.clientWidth"


def _open(browser, server, viewport, lang, path):
    """Logged-in page at a viewport and language, on path; fails the test on a page error at close."""
    context = fresh_context(browser, server.base_url, "light", viewport)
    host = server.base_url.split("//")[1].split(":")[0]
    context.add_cookies([{"name": "django_language", "value": lang, "domain": host, "path": "/"}])
    page = context.new_page()
    page.errors = []
    page.on("pageerror", lambda exc: page.errors.append(str(exc)))
    login(page, server.base_url)
    page.goto(f"{server.base_url}{path}", wait_until="networkidle")
    return context, page


def _show(page, group):
    """Click the tab that holds a group, as a reader does."""
    page.evaluate(
        "(group) => { const pane = document.querySelector(group).closest('.tab-pane');"
        " if (pane) document.querySelector(`[data-bs-target=\"#${pane.id}\"]`).click(); }",
        group,
    )
    page.wait_for_timeout(300)


def _close(context, page):
    """Close the context and assert the page raised no script error."""
    context.close()
    assert page.errors == []


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("width", [1366, 1440])
@pytest.mark.parametrize("path", [AUTHOR, CATEGORY])
def test_inline_lines_fit_their_box(demo_server, browser, path, width, lang):
    """From 1366px a tabular inline fits its box: selects keep 11rem with links, numbers 6.5rem, time under date.

    Number and date cells are as wide as their field plus padding; the free room goes to selects and text fields.
    """
    context, page = _open(browser, demo_server, {"width": width, "height": 900}, lang, path)
    _show(page, "#posts-group")

    lines = page.evaluate(LINE_BOXES, "#posts-group")
    assert lines["overflow"] <= 0, lines
    assert lines["wrappers"] and min(lines["wrappers"]) >= 11 * REM, lines
    assert lines["numbers"] in ([], [round(6.5 * REM)] * len(lines["numbers"])), lines
    assert lines["dates"] and all(lines["dates"]), lines
    assert max(lines["slack"]) <= 1.5 * REM, lines
    _close(context, page)


@pytest.mark.parametrize("lang", LANGS)
def test_inline_lines_scroll_inside_their_box_on_a_phone(demo_server, browser, lang):
    """At 390px the lines table scrolls inside its box, the page does not; selects keep 11rem."""
    context, page = _open(browser, demo_server, PHONE, lang, AUTHOR)
    _show(page, "#posts-group")

    lines = page.evaluate(LINE_BOXES, "#posts-group")
    assert lines["overflow"] > 0
    assert min(lines["wrappers"]) >= 11 * REM, lines
    assert page.evaluate(PAGE_OVERFLOW) <= 0
    _close(context, page)


TEXTAREA = """(sel) => { const t = document.querySelector(sel), s = getComputedStyle(t);
  const line = parseFloat(s.lineHeight), frame = t.offsetHeight - t.clientHeight + parseFloat(s.paddingTop) + parseFloat(s.paddingBottom);
  return {lines: Math.round((t.offsetHeight - frame) / line * 10) / 10, scrolls: t.scrollHeight > t.clientHeight + 1, resize: s.resize}; }"""


def test_textarea_height_follows_rows_and_grows_with_its_text(demo_server, browser):
    """A text box opens as high as its rows, also on an added line; it grows while typing up to 20 lines, then scrolls."""
    context, page = _open(browser, demo_server, {"width": 1440, "height": 900}, "en", POST)
    comment, body = "#id_comments-0-text", "#id_body"
    _show(page, comment)

    page.fill(comment, "")
    assert page.evaluate(TEXTAREA, comment) == {"lines": 2, "scrolls": False, "resize": "vertical"}
    page.fill(comment, "\n".join(f"line {i}" for i in range(6)))
    assert page.evaluate(TEXTAREA, comment) == {"lines": 6, "scrolls": False, "resize": "vertical"}
    page.fill(comment, "\n".join(f"line {i}" for i in range(40)))
    assert page.evaluate(TEXTAREA, comment) == {"lines": 20, "scrolls": True, "resize": "vertical"}
    page.click("#comments-group .add-row a")
    added = "#comments-group .inline-related.last-related:not(.empty-form) textarea"
    assert page.evaluate(TEXTAREA, added)["lines"] == 2  # noqa: PLR2004
    _show(page, body)
    page.fill(body, "")
    assert page.evaluate(TEXTAREA, body)["lines"] == 10  # noqa: PLR2004
    _close(context, page)


# Links that leave their column: [text, left gap, right gap] for each one sticking out by more than 1px.
OUT_OF_COLUMN = """([items, column]) => [...document.querySelectorAll(items)].map(e => {
  const r = e.getBoundingClientRect(), c = e.closest(column).getBoundingClientRect();
  return [e.textContent.trim(), Math.round(r.left - c.left), Math.round(c.right - r.right)]; }).filter(b => b[1] < -1 || b[2] < -1)"""


@pytest.mark.parametrize("lang", LANGS)
def test_date_hierarchy_and_pagination_wrap_on_a_phone(demo_server, browser, lang):
    """At 390px the month links of a year and a twelve-page paginator wrap inside their column; pages end at its end."""
    context, page = _open(browser, demo_server, PHONE, lang, "/admin/blog/post/?published_at__year=2024")
    assert page.locator(".date-hierarchy a").count() >= 8  # noqa: PLR2004
    page.evaluate(
        "() => { const ul = document.querySelector('.pagination'), li = ul.querySelector('li');"
        " for (let i = 0; i < 12; i++) ul.append(li.cloneNode(true)); }"
    )

    assert page.evaluate(OUT_OF_COLUMN, [".date-hierarchy > a", "#change-list-date-hierarchy"]) == []
    assert page.evaluate(OUT_OF_COLUMN, [".pagination > li", ".col-7"]) == []
    end = page.evaluate(
        "() => { const ul = document.querySelector('.pagination').getBoundingClientRect(), li = document.querySelector('.pagination > li:last-child').getBoundingClientRect();"
        " return getComputedStyle(document.documentElement).direction === 'rtl' ? li.left - ul.left : ul.right - li.right; }"
    )
    assert abs(end) <= 1
    assert page.evaluate(PAGE_OVERFLOW) <= 0
    _close(context, page)


# The after_related_objects line against the last inline and the change form card's body.
AFTER_RELATED = """() => { const line = document.getElementById('author-post-count').getBoundingClientRect();
  const groups = [...document.querySelectorAll('.inline-group')], last = groups[groups.length - 1].getBoundingClientRect();
  const body = document.querySelector('#content-main form .card .card-body').getBoundingClientRect();
  return {below: Math.round(line.top - last.bottom),
          inBody: line.left >= body.left && line.right <= body.right && line.bottom <= body.bottom}; }"""


@pytest.mark.parametrize("server", ["demo_server", "stacked_server"])
def test_after_related_objects_sits_in_the_card_under_the_last_inline(request, browser, server):
    """after_related_objects renders inside the change form's card under the last inline, in the tab and single formats."""
    context, page = _open(browser, request.getfixturevalue(server), {"width": 1440, "height": 900}, "en", AUTHOR)
    _show(page, "#posts-group")

    placed = page.evaluate(AFTER_RELATED)
    assert placed["inBody"], placed
    assert placed["below"] >= 0, placed
    _close(context, page)
