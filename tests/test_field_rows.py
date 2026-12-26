"""Change form rows by measured widths (browser pass, opt-in): fields on one line, class-less inputs, inline buttons.

The demo's sponsorship form puts two to three fields on a line; its lines inline has decimals and can_delete False.
"""

import pytest

from .conftest import fresh_context, login, requires_screenshots

pytestmark = [pytest.mark.screenshots, requires_screenshots]

DESKTOP = {"width": 1440, "height": 900}
PHONE = {"width": 390, "height": 800}
VIEWPORTS = [pytest.param(DESKTOP, id="desktop"), pytest.param(PHONE, id="phone")]
LANGS = ["en", "ar"]
SPONSORSHIP = "/admin/blog/sponsorship/1/change/"
MIN_CONTROL = 120

# Every field of a multi-field line: its label's box and its visible control's box.
FIELD_BOXES = """() => [...document.querySelectorAll('.form-group')].filter(g => g.querySelectorAll('.fieldBox').length > 1)
  .flatMap(g => [...g.querySelectorAll('.fieldBox')].map(box => {
    const name = [...box.classList].find(c => c.startsWith('field-')).slice(6);
    const label = g.querySelector(`label[for="id_${name}"]`);
    const input = document.getElementById(`id_${name}`);
    const control = box.querySelector('p.datetime') || (input && input.type === 'checkbox' ? input
      : box.querySelector('.select2-container') || input);
    return {name, label: label.getBoundingClientRect().toJSON(), control: control.getBoundingClientRect().toJSON()};
  }))"""
# Visible text inputs, number inputs, selects and select2 boxes on multi-field lines.
CONTROL_WIDTHS = """() => [...document.querySelectorAll('.form-group')].filter(g => g.querySelectorAll('.fieldBox').length > 1)
  .flatMap(g => [...g.querySelectorAll('input:not([type=checkbox]):not([type=hidden]), select:not(.select2-hidden-accessible), .select2-container')])
  .filter(el => el.offsetParent !== null).map(el => [el.id || el.className, el.getBoundingClientRect().width])"""


def _open(browser, server, viewport, lang, path=SPONSORSHIP):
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
    """Click the tab that holds an inline group, as a reader does."""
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
@pytest.mark.parametrize("viewport", VIEWPORTS)
def test_controls_on_a_shared_line_are_at_least_120px(demo_server, browser, viewport, lang):
    """No control of a multi-field line is narrower than 120px or wider than its box; the page does not scroll sideways."""
    context, page = _open(browser, demo_server, viewport, lang)

    widths = page.evaluate(CONTROL_WIDTHS)
    assert len(widths) >= 6
    assert [w for w in widths if w[1] < MIN_CONTROL] == []
    overflow = page.evaluate(
        """() => [...document.querySelectorAll('.jazzy-field-line > .fieldBox')].filter(b => b.offsetParent !== null)
          .filter(b => [...b.children].some(c => { const r = c.getBoundingClientRect(), o = b.getBoundingClientRect();
                                                   return r.left < o.left - 1 || r.right > o.right + 1; }))
          .map(b => b.className)"""
    )
    assert overflow == []
    assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
    _close(context, page)


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("viewport", VIEWPORTS)
def test_each_label_stays_with_its_field(demo_server, browser, viewport, lang):
    """At 1440 a label shares the line of its field; at 390 it sits right above it, as on single-field rows."""
    context, page = _open(browser, demo_server, viewport, lang)

    for field in page.evaluate(FIELD_BOXES):
        label, control = field["label"], field["control"]
        if viewport is DESKTOP:
            assert label["top"] < control["bottom"] and label["bottom"] > control["top"], field["name"]
        else:
            assert 0 <= control["top"] - label["bottom"] < 16, field["name"]  # noqa: PLR2004
    _close(context, page)


@pytest.mark.parametrize("lang", LANGS)
def test_phone_labels_sit_on_their_fields_alike(demo_server, browser, lang):
    """At 390 no label box overlaps a control of a multi-field line, and every label sits as far above its field."""
    context, page = _open(browser, demo_server, PHONE, lang)

    fields = page.evaluate(FIELD_BOXES)
    assert len(fields) == 7  # noqa: PLR2004
    overlaps = [
        (f["name"], g["name"])
        for f in fields
        for g in fields
        if f["label"]["bottom"] > g["control"]["top"] and f["label"]["top"] < g["control"]["bottom"]
    ]
    assert overlaps == []
    distances = [f["control"]["top"] - f["label"]["bottom"] for f in fields]
    assert max(distances) - min(distances) < 1, [(f["name"], d) for f, d in zip(fields, distances)]
    _close(context, page)


@pytest.mark.parametrize("lang", LANGS)
def test_fields_of_a_line_fill_the_row(demo_server, browser, lang):
    """At 1440 the boxes of a line reach the end of the row: each takes a share of it, not its content's width."""
    context, page = _open(browser, demo_server, DESKTOP, lang)

    gaps = page.evaluate(
        """() => [...document.querySelectorAll('.form-group')].filter(g => g.querySelectorAll('.fieldBox').length > 1)
          .map(g => { const row = g.querySelector('.jazzy-field-line').getBoundingClientRect();
                      const last = [...g.querySelectorAll('.fieldBox')].pop().getBoundingClientRect();
                      return document.dir === 'rtl' ? last.left - row.left : row.right - last.right; })"""
    )
    assert len(gaps) == 3  # noqa: PLR2004
    assert all(gap < 24 for gap in gaps), gaps  # noqa: PLR2004
    _close(context, page)


@pytest.mark.parametrize("lang", LANGS)
def test_date_and_time_share_one_line(demo_server, browser, lang):
    """At 1440 the date, its time and both shortcut groups of a split date-time field sit on one line."""
    context, page = _open(browser, demo_server, DESKTOP, lang)

    tops = page.evaluate(
        """() => ['#id_starts_at_0', '#id_starts_at_1'].map(s => document.querySelector(s))
          .concat([...document.querySelectorAll('.field-starts_at .datetimeshortcuts')])
          .map(el => { const r = el.getBoundingClientRect(); return (r.top + r.bottom) / 2; })"""
    )
    assert len(tops) == 4  # noqa: PLR2004
    assert max(tops) - min(tops) < 4, tops  # noqa: PLR2004
    _close(context, page)


def test_inputs_without_a_class_take_the_field_look(demo_server, browser):
    """A decimal input (NumberInput, no class), in the form and in an inline line, looks like an integer field."""
    context, page = _open(browser, demo_server, DESKTOP, "en")
    _show(page, "#lines-group")
    look = """(sel) => { const s = getComputedStyle(document.querySelector(sel));
      return [s.borderTopStyle, s.borderTopWidth, s.borderTopColor, s.borderTopLeftRadius, s.height, s.paddingLeft,
              s.backgroundColor]; }"""

    integer = page.evaluate(look, "#id_slots")
    assert page.evaluate("document.querySelector('#id_amount').className") == ""
    assert page.evaluate(look, "#id_amount") == integer
    assert page.evaluate(look, "#id_lines-0-quantity") == integer
    _close(context, page)


def _add_button(page, group):
    """Where the inline's add button stands: inside the side scroller or not, and its gap to the group's start edge."""
    return page.evaluate(
        """(group) => { const g = document.querySelector(group), a = g.querySelector('.add-row a');
          const gr = g.getBoundingClientRect(), ar = a.getBoundingClientRect();
          return {scrolls: !!a.closest('.table-responsive'), visible: a.offsetParent !== null,
                  startGap: document.dir === 'rtl' ? gr.right - ar.right : ar.left - gr.left,
                  inView: ar.left >= 0 && ar.right <= innerWidth}; }""",
        group,
    )


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("viewport", VIEWPORTS)
def test_add_another_stands_at_the_start_outside_the_scroller(demo_server, browser, viewport, lang):
    """The tabular inline's add button sits at the reading start, out of the part that scrolls sideways."""
    context, page = _open(browser, demo_server, viewport, lang)
    _show(page, "#lines-group")

    button = _add_button(page, "#lines-group")
    assert page.locator("#lines-group tr.add-row").count() == 0
    assert page.locator("#lines-group div.add-row > a.btn").count() == 1
    assert not button["scrolls"]
    assert button["inView"]
    assert 0 <= button["startGap"] < 24, button  # noqa: PLR2004
    _close(context, page)


@pytest.mark.parametrize("lang", LANGS)
def test_stacked_add_another_stands_at_the_start(demo_server, browser, lang):
    """The stacked inline's add button sits at the reading start of its group."""
    context, page = _open(browser, demo_server, DESKTOP, lang, "/admin/blog/post/1/change/")
    _show(page, "#comments-group")

    button = _add_button(page, "#comments-group")
    assert 0 <= button["startGap"] < 24, button  # noqa: PLR2004
    _close(context, page)


def test_add_another_still_adds_and_hides_at_max_num(demo_server, browser):
    """The moved add button adds lines, hides at max_num (5) and returns when a new line is removed."""
    context, page = _open(browser, demo_server, DESKTOP, "en")
    _show(page, "#lines-group")
    rows = "#lines-group tr.form-row:not(.empty-form)"
    assert page.locator(rows).count() == 3  # noqa: PLR2004

    page.click("#lines-group .add-row a")
    page.click("#lines-group .add-row a")
    assert page.locator(rows).count() == 5  # noqa: PLR2004
    assert not page.is_visible("#lines-group .add-row a")
    assert page.locator("#lines-group").is_visible()

    page.locator(f"{rows} .inline-deletelink").last.click()
    assert page.locator(rows).count() == 4  # noqa: PLR2004
    assert page.is_visible("#lines-group .add-row a")
    _close(context, page)


def test_add_another_hidden_at_load_when_max_num_is_reached(demo_server, browser):
    """An inline already at max_num when the page loads shows no add button; the inline itself stays."""
    context = fresh_context(browser, demo_server.base_url, "light", DESKTOP)
    page = context.new_page()
    login(page, demo_server.base_url)

    def cap_at_three(route):
        """Serve the form with MAX_NUM_FORMS 3: the two saved lines and the extra one fill it."""
        body = route.fetch().text().replace('name="lines-MAX_NUM_FORMS" value="5"', 'name="lines-MAX_NUM_FORMS" value="3"')
        route.fulfill(body=body, content_type="text/html")

    page.route(f"**{SPONSORSHIP}", cap_at_three)
    page.goto(f"{demo_server.base_url}{SPONSORSHIP}", wait_until="networkidle")
    _show(page, "#lines-group")

    assert page.locator("#lines-group div.add-row").count() == 1
    assert not page.is_visible("#lines-group .add-row a")
    assert page.locator("#lines-group").is_visible()
    context.close()


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize(
    ("path", "group"), [(SPONSORSHIP, "#lines-group"), ("/admin/blog/category/1/change/", "#posts-group")],
    ids=["no-delete-column", "delete-column"],
)
def test_delete_button_of_a_new_line_has_its_own_cell(demo_server, browser, lang, path, group):
    """A new line's delete button sits in its own end cell, level with the line's fields, also on an added line."""
    context, page = _open(browser, demo_server, DESKTOP, lang, path)
    _show(page, group)
    page.click(f"{group} .add-row a")
    placed = page.evaluate(
        """(group) => [...document.querySelectorAll(`${group} tr.form-row:not(.empty-form) .inline-deletelink`)].map(a => {
          const cell = a.closest('td'), row = a.closest('tr');
          const field = row.querySelector('input[type=text]').getBoundingClientRect();
          const r = a.getBoundingClientRect(), middle = (r.top + r.bottom) / 2;
          return {own: cell.classList.contains('delete') && cell === row.lastElementChild,
                  level: middle > field.top && middle < field.bottom}; })""",
        group,
    )
    assert len(placed) == 2  # noqa: PLR2004
    assert all(p["own"] and p["level"] for p in placed), placed
    if group == "#lines-group":
        assert page.locator("#lines-group .jazzy-delete-btn").count() == 0
    header = page.locator(f"{group} thead th").count()
    cells = page.locator(f"{group} tr.form-row:not(.empty-form)").evaluate_all("rows => rows.map(r => r.cells.length)")
    assert set(cells) == {header}
    _close(context, page)


@pytest.mark.parametrize("lang", LANGS)
def test_date_and_time_wrap_only_after_the_date_shortcuts(demo_server, browser, lang):
    """At 390 the date-time takes two lines: each label with its own input, "Time" never apart from its field."""
    context, page = _open(browser, demo_server, PHONE, lang)

    middles = page.evaluate(
        """() => { const p = document.querySelector('.field-starts_at p.datetime');
          return [...p.querySelectorAll(':scope > label, :scope > input')].map(el => {
            const r = el.getBoundingClientRect(); return (r.top + r.bottom) / 2; }); }"""
    )
    date_label, date_input, time_label, time_input = middles
    assert abs(date_label - date_input) < 4 and abs(time_label - time_input) < 4, middles  # noqa: PLR2004
    assert time_input - date_input > 20, middles  # noqa: PLR2004
    _close(context, page)
