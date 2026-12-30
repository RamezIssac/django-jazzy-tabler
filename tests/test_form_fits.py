"""Change form rows hold their fields and tabs do not scroll sideways, in every layout (browser pass, opt-in)."""

import pytest

from .conftest import SCREENSHOTS_ENABLED, _boot_server, login, requires_screenshots

pytestmark = [pytest.mark.screenshots, requires_screenshots]

FORMATS = ["horizontal_tabs", "vertical_tabs", "carousel", "collapsible", "single"]
WIDTHS = [390, 768, 1024, 1366, 1440, 1920]
SPONSORSHIP = "blog/sponsorship/1"
FORMS = [SPONSORSHIP, "blog/post/1", "blog/author/1", "blog/category/1", "auth/user/1", "auth/group/1"]
LONG_LABELS = {"en": "Value added tax rate (%)", "ar": "ضريبة القيمة المضافة %"}

# The visible rows, what ends outside its row, and how far the tabs and the page scroll sideways.
FIT = """() => {
  const rows = [...document.querySelectorAll('.form-group > .row, .jazzy-field-line')].filter(r => r.offsetParent);
  const outside = rows.flatMap(row => { const o = row.getBoundingClientRect();
    return [...row.querySelectorAll('*')].filter(e => e.offsetParent && !e.closest('.select2-hidden-accessible')).filter(e => {
      const r = e.getBoundingClientRect(); return r.width && (r.left < o.left - 1 || r.right > o.right + 1); })
      .map(e => `${row.parentElement.className}: ${e.tagName} ${e.className}`); });
  const spill = e => e.scrollWidth - e.clientWidth;
  return {rows: rows.length, outside, page: spill(document.documentElement),
          tabs: [...document.querySelectorAll('.tab-content')].map(spill).filter(s => s > 0)}; }"""


@pytest.fixture(scope="module", params=FORMATS)
def format_page(request, browser, tmp_path_factory):
    """A logged-in page on a demo server with one changeform_format, and the server's address."""
    if not SCREENSHOTS_ENABLED:
        pytest.skip("browser pass is opt-in: set JAZZY_SCREENSHOTS=1")
    server = _boot_server(tmp_path_factory.mktemp(request.param), request.param, {"DEMO_CHANGEFORM_FORMAT": request.param})
    context = browser.new_context(timezone_id="Africa/Cairo", reduced_motion="reduce")
    page = context.new_page()
    login(page, server.base_url)
    yield page, server.base_url
    context.close()
    server.stop()


def _open(format_page, form, lang):
    """The change form in a language."""
    page, base_url = format_page
    page.context.add_cookies([{"name": "django_language", "value": lang, "url": base_url}])
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto(f"{base_url}/admin/{form}/change/")
    return page


def _sections(page):
    """Shows each tab or accordion section with a click, one after the other; a form without them is one section."""
    openers = page.locator("#content-main .nav-link[data-bs-toggle], #content-main .accordion-button")
    for index in range(openers.count()):
        opener = openers.nth(index)
        target = page.locator(opener.get_attribute("data-bs-target"))
        if not target.is_visible():
            opener.click()
        page.wait_for_function("e => e.classList.contains('show') && !e.classList.contains('collapsing')", arg=target.element_handle())
        yield index
    if not openers.count():
        yield 0


@pytest.mark.parametrize("lang", ["en", "ar"])
@pytest.mark.parametrize("form", FORMS)
def test_every_row_holds_its_fields(format_page, form, lang):
    """At six widths nothing ends outside its row, and neither the tab nor the page scrolls sideways."""
    page = _open(format_page, form, lang)
    seen, wrong = 0, []
    for section in _sections(page):
        for width in WIDTHS:
            page.set_viewport_size({"width": width, "height": 900})
            fit = page.evaluate(FIT)
            seen += fit["rows"]
            if fit["outside"] or fit["tabs"] or fit["page"] > 0:
                wrong.append((section, width, fit))
        page.set_viewport_size({"width": 1440, "height": 900})

    assert seen >= len(WIDTHS)
    assert wrong == []


@pytest.mark.parametrize("lang", ["en", "ar"])
@pytest.mark.parametrize("field", ["reference", "tax_rate"])
def test_a_long_label_keeps_its_field_in_the_row(format_page, field, lang):
    """First or second on its line, a long label and its field stay in the row at every width from 390 to 1920px."""
    page = _open(format_page, SPONSORSHIP, lang)
    page.evaluate("([field, text]) => { document.querySelector(`.fieldBox.field-${field} > label`).textContent = text; }",
                  [field, LONG_LABELS[lang]])

    for width in sorted({*WIDTHS, *range(390, 1921, 18)}):
        page.set_viewport_size({"width": width, "height": 900})
        fit = page.evaluate(FIT)
        assert fit["rows"] and fit["outside"] == [], width


def test_a_wide_table_scrolls_inside_its_own_box(format_page):
    """At 390px the lines table scrolls in its box while the tab around it stands still."""
    page = _open(format_page, "blog/author/1", "en")
    page.set_viewport_size({"width": 390, "height": 900})
    scroller = page.locator("#posts-group .table-responsive")
    for _ in _sections(page):
        if scroller.is_visible():
            break

    assert scroller.evaluate("e => e.scrollWidth - e.clientWidth") > 0
    assert page.evaluate(FIT)["tabs"] == []


def test_a_picker_in_a_table_cell_keeps_its_content_width(format_page):
    """A filter_horizontal widget in a tabular line is not squeezed: its lists and titles set its width."""
    picker = _open(format_page, "blog/post/1", "en").locator(".field-tags .related-widget-wrapper").evaluate("e => e.outerHTML")
    page = _open(format_page, "blog/author/1", "en")
    cell = page.locator("#posts-group tr.form-row td.field-title").first
    cell.evaluate("(td, html) => { td.innerHTML = html; }", picker)
    for _ in _sections(page):
        if cell.is_visible():
            break

    assert cell.locator(".selector").bounding_box()["width"] > 400  # noqa: PLR2004


@pytest.mark.parametrize("lang", ["en", "ar"])
def test_a_typed_tax_rate_is_saved_once_and_shown_again(format_page, lang):
    """Typed with keys and saved with a double click on a slow answer, the row's values come back."""
    page = _open(format_page, SPONSORSHIP, lang)
    for field, value in (("reference", f"PO-{lang}"), ("tax_rate", "14.50")):
        page.locator(f"#id_{field}").fill("")
        page.locator(f"#id_{field}").press_sequentially(value)

    def slow(route):
        """Answers half a second late."""
        page.wait_for_timeout(500)
        route.continue_()

    page.route(f"**/{SPONSORSHIP}/change/", slow, times=1)
    page.locator("[name=_save]").first.dblclick()
    page.wait_for_url("**/admin/blog/sponsorship/")
    page = _open(format_page, SPONSORSHIP, lang)

    assert (page.input_value("#id_reference"), page.input_value("#id_tax_rate")) == (f"PO-{lang}", "14.50")
