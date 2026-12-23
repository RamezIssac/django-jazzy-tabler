"""Browser pass: main.js runs the end-of-body copy of the content-block scripts only when the page lacks them."""

import pytest

from .conftest import _boot_server, fresh_context, login, requires_screenshots

pytestmark = [pytest.mark.screenshots, requires_screenshots]

# Project overrides of the post admin pages whose content block skips `{{ block.super }}`.
OVERRIDES = {
    "change_form.html": '<div id="content-main" data-override><form id="post_form"><input name="title"></form></div>',
    "change_list.html": '<div id="content-main" data-override>Own list</div>',
}

LIVE_SCRIPTS = """() => ({
  override: document.querySelector('#content-main[data-override]') !== null,
  constants: document.querySelectorAll('#django-admin-form-add-constants').length,
  prepopulated: document.querySelectorAll('#django-admin-prepopulated-fields-constants').length,
  changeFormJsLoads: performance.getEntriesByType('resource').filter((e) => e.name.endsWith('admin/js/change_form.js')).length,
  filterLengths: document.querySelectorAll('#jazzy-filter-input-length').length,
  filterInputLength: window.filterInputLength !== undefined,
})"""


@pytest.fixture(scope="module")
def override_server(tmp_path_factory):
    """The demo server with OVERRIDES in a TEMPLATES DIRS folder."""
    tmp = tmp_path_factory.mktemp("jazzy-content-overrides")
    post_dir = tmp / "templates" / "admin" / "blog" / "post"
    post_dir.mkdir(parents=True)
    for name, content in OVERRIDES.items():
        (post_dir / name).write_text(f'{{% extends "admin/{name}" %}}{{% block content %}}{content}{{% endblock %}}')
    (tmp / "override_settings.py").write_text(
        f'from demo.settings import *  # noqa: F403\n\nTEMPLATES[0]["DIRS"] = [{str(tmp / "templates")!r}]\n'
    )
    server = _boot_server(tmp, "overrides", extra_env={"DJANGO_SETTINGS_MODULE": "override_settings", "PYTHONPATH": str(tmp)})
    yield server
    server.stop()


def live_scripts(browser, base_url):
    """LIVE_SCRIPTS on the post add form and the post change list, plus the page errors seen."""
    context = fresh_context(browser, base_url, "light")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    login(page, base_url)
    found = {}
    for url in ("/admin/blog/post/add/", "/admin/blog/post/"):
        page.goto(f"{base_url}{url}", wait_until="networkidle")
        found[url] = page.evaluate(LIVE_SCRIPTS)
    context.close()
    return found, errors


def test_override_replacing_content_gets_the_scripts_from_main_js(override_server, browser):
    found, errors = live_scripts(browser, override_server.base_url)

    assert all(scripts["override"] for scripts in found.values())
    assert found["/admin/blog/post/add/"]["constants"] == 1
    assert found["/admin/blog/post/add/"]["prepopulated"] == 1
    assert found["/admin/blog/post/add/"]["changeFormJsLoads"] == 1
    assert found["/admin/blog/post/"]["filterLengths"] == 1
    assert found["/admin/blog/post/"]["filterInputLength"] is True
    assert errors == []


def test_theme_page_runs_each_script_once(demo_server, browser):
    found, errors = live_scripts(browser, demo_server.base_url)

    assert not any(scripts["override"] for scripts in found.values())
    assert found["/admin/blog/post/add/"]["constants"] == 1
    assert found["/admin/blog/post/add/"]["prepopulated"] == 1
    assert found["/admin/blog/post/add/"]["changeFormJsLoads"] == 1
    assert found["/admin/blog/post/"]["filterLengths"] == 1
    assert errors == []
