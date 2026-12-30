"""Number fields, selects on shared lines and lines that fit, by measured boxes (browser pass, opt-in).

The browser runs in Cairo's time zone: Django prints its time zone note beside every date field then.
"""

import pytest

from .conftest import fresh_context, login, requires_screenshots

pytestmark = [pytest.mark.screenshots, requires_screenshots]

LANGS = ["en", "ar"]
WIDTHS = [390, 768, 1024, 1366, 1440, 1920]
DESKTOP = 1440
FITS_FROM = 1366
SPONSORSHIP = "/admin/blog/sponsorship/1/change/"
AUTHOR = "/admin/blog/author/1/change/"
CATEGORY = "/admin/blog/category/1/change/"
POST = "/admin/blog/post/1/change/"
MIN_CHARACTERS = 12
MAX_SPARE = 24

PAGE_OVERFLOW = "document.documentElement.scrollWidth - document.documentElement.clientWidth"
# Room left beside "1000000.000" in each visible number field, less the 15px of desktop Chrome's arrows (headless draws none).
SPARE_ROOM = """() => [...document.querySelectorAll('input[type=number]')].filter(i => i.offsetParent).map(i => {
  const s = getComputedStyle(i), pen = document.createElement('canvas').getContext('2d');
  pen.font = s.font;
  const frame = ['paddingLeft', 'paddingRight', 'borderLeftWidth', 'borderRightWidth'].reduce((sum, p) => sum + parseFloat(s[p]), 0);
  return i.offsetWidth - frame - 15 - pen.measureText('1000000.000').width; })"""
# Characters ("n") each shared-line select2 has room for beside its arrow and clear button, and its links' place.
SELECTS = """() => [...document.querySelectorAll('.jazzy-field-line .select2-container')].map(box => {
  const pen = document.createElement('canvas').getContext('2d'), r = box.getBoundingClientRect();
  pen.font = getComputedStyle(box).font;
  const links = [...box.parentElement.querySelectorAll('.related-widget-wrapper-link')].map(a => a.getBoundingClientRect());
  return {characters: (r.width - 70) / pen.measureText('n').width, links: links.length,
          beside: links.every(a => Math.abs(a.top - r.top) < 2 && a.left >= 0 && a.right <= innerWidth)}; })"""
OUT_OF_BOX = """() => [...document.querySelectorAll('.jazzy-field-line > .fieldBox')].filter(b => [...b.children].some(c => {
  const r = c.getBoundingClientRect(), o = b.getBoundingClientRect(); return r.left < o.left - 1 || r.right > o.right + 1; }))
  .map(b => b.className)"""


@pytest.fixture
def open_form(demo_server, browser):
    """Opens a change form logged in, at a width and in a language, in Cairo's time zone; a script error fails the test."""
    context = browser.new_context(timezone_id="Africa/Cairo")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    login(page, demo_server.base_url)

    def _open(path, width, lang, group=None):
        """The page on path, with the tab of an inline group shown when one is named."""
        context.add_cookies([{"name": "django_language", "value": lang, "url": demo_server.base_url}])
        page.set_viewport_size({"width": width, "height": 900})
        page.goto(f"{demo_server.base_url}{path}")
        if group:
            pane = page.locator(".tab-pane", has=page.locator(group)).get_attribute("id")
            page.click(f'[data-bs-target="#{pane}"]')
            page.locator(group).wait_for(state="visible")
        return page

    yield _open
    context.close()
    assert errors == []


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("width", WIDTHS)
def test_number_fields_show_a_million_with_three_decimals(open_form, width, lang):
    """1000000.000 fits beside the arrows on a shared row, in a line and on a row of its own, with less than 24px to spare."""
    fields = open_form(SPONSORSHIP, width, lang).evaluate(SPARE_ROOM)
    lines = open_form(SPONSORSHIP, width, lang, "#lines-group").evaluate(SPARE_ROOM)
    single = open_form(POST, width, lang).evaluate(SPARE_ROOM)

    assert (len(fields), len(lines), len(single)) == (2, 6, 1)
    assert all(0 <= spare < MAX_SPARE for spare in fields + lines + single), (fields, lines, single)


@pytest.mark.parametrize("skin", ["major", "blue-note", "tritone", "dominant"])
def test_number_fields_show_a_million_in_every_skin_font(demo_server, browser, skin):
    """The width follows the skin's own font."""
    context = fresh_context(browser, demo_server.base_url, "light", skin=skin)
    page = context.new_page()
    login(page, demo_server.base_url)
    page.goto(f"{demo_server.base_url}{SPONSORSHIP}", wait_until="networkidle")

    spare = page.evaluate(SPARE_ROOM)
    context.close()
    assert spare and all(0 <= s < MAX_SPARE for s in spare), spare


@pytest.mark.parametrize(("lang", "side"), [("en", "left"), ("ar", "right")])
def test_numbers_stand_at_the_reading_start(open_form, lang, side):
    """Number inputs and a line's read-only number align left in English and right in Arabic."""
    aligned = """() => [...document.querySelectorAll('input[type=number], td.field-total > p')].filter(e => e.offsetParent)
      .map(e => { const s = getComputedStyle(e);
                  return s.textAlign === 'start' ? (s.direction === 'rtl' ? 'right' : 'left') : s.textAlign; })"""

    assert open_form(SPONSORSHIP, DESKTOP, lang).evaluate(aligned) == [side] * 2
    assert set(open_form(SPONSORSHIP, DESKTOP, lang, "#lines-group").evaluate(aligned)) == {side}


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("width", [576, *WIDTHS])
def test_selects_on_a_shared_line_stay_readable(open_form, width, lang):
    """A shared line's select2 shows 12 characters or more with its links beside it; nothing leaves its box."""
    page = open_form(SPONSORSHIP, width, lang)

    selects = page.evaluate(SELECTS)
    assert len(selects) == 3 and all(s["links"] for s in selects)  # noqa: PLR2004
    assert all(s["characters"] >= MIN_CHARACTERS and s["beside"] for s in selects), selects
    assert page.evaluate(OUT_OF_BOX) == []
    assert page.evaluate(PAGE_OVERFLOW) <= 0


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("field", ["sponsor", "category"])
def test_a_choice_select_with_a_long_label_stays_in_its_box(open_form, field, lang):
    """A select without related links, first on its line or second, keeps 168px and its box at every width from 576px."""
    page = open_form(SPONSORSHIP, DESKTOP, lang)
    page.evaluate(
        """(field) => { const box = document.querySelector(`.fieldBox.field-${field}`), select = document.createElement('select');
          select.id = 'choice'; select.append(new Option('Published'));
          box.querySelector('.jazzy-field-control').replaceChildren(select);
          box.querySelector('label').textContent = 'Preferred contact'; window.jQuery(select).select2({width: '100%'}); }""",
        field,
    )

    for width in range(576, 1921, 16):
        page.set_viewport_size({"width": width, "height": 900})
        assert page.evaluate(OUT_OF_BOX) == [], width
        assert page.locator("#choice + .select2-container").bounding_box()["width"] >= 168, width  # noqa: PLR2004


@pytest.mark.parametrize("lang", LANGS)
def test_a_long_error_wraps_inside_its_cell(open_form, lang):
    """The error of a quantity over 8 digits takes several rows under its field; the column keeps its width."""
    page = open_form(SPONSORSHIP, DESKTOP, lang, "#lines-group")
    cell = page.locator("#lines-0 td.field-quantity")
    width = cell.bounding_box()["width"]
    page.fill("#id_lines-0-quantity", "123456789.12")
    page.locator("[name=_continue]").first.click()

    error = cell.locator(".help-block li").first
    error.wait_for(state="visible")
    assert cell.bounding_box()["width"] == pytest.approx(width, abs=1)
    assert error.bounding_box()["height"] > 24  # noqa: PLR2004


def test_a_select_takes_the_free_room_of_its_line(open_form):
    """Beside a number the select's box takes the line's free room; the number's box keeps its 16rem."""
    page = open_form(SPONSORSHIP, DESKTOP, "en")
    page.evaluate("document.querySelector('.fieldBox.field-category').replaceWith(document.querySelector('.fieldBox.field-slots'))")

    number, line, select = (
        page.locator(s).bounding_box()["width"]
        for s in (".fieldBox.field-slots", ".jazzy-field-line:has(.field-sponsor)", ".fieldBox.field-sponsor")
    )
    assert 256 <= number < 265  # noqa: PLR2004
    assert select == pytest.approx(line - number - 24, abs=1)


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize(
    ("path", "group"), [(SPONSORSHIP, "#lines-group"), (AUTHOR, "#posts-group"), (CATEGORY, "#posts-group")]
)
def test_lines_fit_beside_the_time_zone_note(open_form, path, group, width, lang):
    """From 1366px the lines need no sideways scroll with the note under each date; the page has none at any width."""
    page = open_form(path, width, lang, group)

    if path != SPONSORSHIP:
        assert page.locator(f"{group} .timezonewarning").first.is_visible()
    if width >= FITS_FROM:
        assert page.locator(f"{group} .table-responsive").evaluate("e => e.scrollWidth - e.clientWidth") <= 0
    assert page.evaluate(PAGE_OVERFLOW) <= 0


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("width", [FITS_FROM, DESKTOP])
def test_a_line_with_a_text_field_without_a_class_fits(open_form, width, lang):
    """A plain TextInput in a line is 8rem wide, and the lines need no sideways scroll."""
    page = open_form(AUTHOR, width, lang, "#posts-group")
    titles = page.locator("#posts-group tr.form-row:not(.empty-form) td.field-title > input")
    titles.evaluate_all("inputs => inputs.forEach(i => i.removeAttribute('class'))")

    assert set(titles.evaluate_all("inputs => inputs.map(i => i.offsetWidth)")) == {128}
    assert page.locator("#posts-group .table-responsive").evaluate("e => e.scrollWidth - e.clientWidth") <= 0


@pytest.mark.parametrize("lang", LANGS)
def test_a_typed_million_is_saved_once_and_shown_again(open_form, demo_server, lang):
    """Typed with keys and saved with a double click on a slow answer, the number comes back in full on one line."""
    page = open_form("/admin/blog/sponsorship/add/", DESKTOP, lang)
    title = f"Million {lang}"
    page.locator("#id_title").press_sequentially(title)
    page.click(".field-sponsor .select2-selection")
    page.locator(".select2-results__option", has_text="Ada Lovelace").click()
    page.locator("#id_amount").fill("")
    page.locator("#id_amount").press_sequentially("1000000.00")
    page.click('[data-bs-target="#lines-tab"], [data-bs-target*="lines"]')
    page.locator("#id_lines-0-description").press_sequentially("Hall")
    page.locator("#id_lines-0-price").fill("")
    page.locator("#id_lines-0-price").press_sequentially("1000000.50")

    def slow(route):
        """Answers half a second late."""
        page.wait_for_timeout(500)
        route.continue_()

    page.route("**/sponsorship/add/", slow)
    page.locator("[name=_save]").first.dblclick()
    page.wait_for_url("**/admin/blog/sponsorship/")

    saved = page.locator("#result_list a", has_text=title)
    assert saved.count() == 1
    page.goto(demo_server.base_url + saved.get_attribute("href"))
    assert page.input_value("#id_amount") == "1000000.00"
    assert page.input_value("#id_lines-0-price") == "1000000.50"
    assert page.locator("td.field-total > p").first.text_content().strip().startswith("1000000.5")
