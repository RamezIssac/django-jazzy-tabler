"""Browser pass: a page's content block rendered alone, as django-admin-htmx does, keeps the theme's button classes."""

import pytest

from .conftest import _boot_server, fresh_context, login, requires_screenshots

pytestmark = [pytest.mark.screenshots, requires_screenshots]

# A request with this header gets the content block alone, the way django-admin-htmx answers a page move.
BLOCK_ALONE_SETTINGS = '''from django.http import HttpResponse
from django.template.context import make_context

from demo.settings import *  # noqa: F403

JAZZY_UI_TWEAKS = {**JAZZY_UI_TWEAKS, "button_classes": {"primary": "btn-teal", "danger": "btn-pink"}}  # noqa: F405


class ContentBlockAlone:
    """Answer a request carrying X-Block with the content block of its template response."""

    def __init__(self, get_response):
        """Keep the next handler."""
        self.get_response = get_response

    def __call__(self, request):
        """Pass the request on."""
        return self.get_response(request)

    def process_template_response(self, request, response):
        """Render only the content block when the request asks for it."""
        from tests.test_page_titles import render_block_alone

        if "X-Block" not in request.headers:
            return response
        template = response.resolve_template(response.template_name).template
        context = make_context(response.resolve_context(response.context_data), request)
        html = render_block_alone(template, "content", context)
        response.add_post_render_callback(lambda rendered: HttpResponse(html))
        return response


MIDDLEWARE = [*MIDDLEWARE, "block_alone_settings.ContentBlockAlone"]  # noqa: F405
'''

# Fetch the block alone and put it where the page's content block sits; return the button's classes.
PLACE_BLOCK = """async ([url, form, selector]) => {
  const init = {headers: {'X-Block': 'content'}};
  if (form) {
    const data = new FormData(document.getElementById('changelist-form'));
    data.set('action', 'delete_selected');
    data.append('_selected_action', form);
    Object.assign(init, {method: 'POST', body: data});
  }
  const row = document.querySelector('.page-body .container-fluid > .row');
  row.innerHTML = await (await fetch(url, init)).text();
  return row.querySelector(selector).className;
}"""

PAGES = {
    "changelist": ("/admin/blog/category/", "/admin/blog/category/", None, "#changelist-search button", "btn-teal"),
    "delete-confirmation": ("/admin/blog/post/", "/admin/blog/post/1/delete/", None, "input[type=submit]", "btn-pink"),
    "delete-selected": ("/admin/blog/post/", "/admin/blog/post/", "1", "input[type=submit]", "btn-pink"),
}


@pytest.fixture(scope="module")
def block_alone_server(tmp_path_factory):
    """The demo server with set button classes and the ContentBlockAlone middleware."""
    tmp = tmp_path_factory.mktemp("jazzy-block-alone")
    (tmp / "block_alone_settings.py").write_text(BLOCK_ALONE_SETTINGS)
    server = _boot_server(
        tmp, "block-alone", extra_env={"DJANGO_SETTINGS_MODULE": "block_alone_settings", "PYTHONPATH": str(tmp)}
    )
    yield server
    server.stop()


@pytest.mark.parametrize("name", list(PAGES))
def test_content_block_alone_keeps_the_button_class(block_alone_server, browser, name):
    start, url, selected, selector, button_class = PAGES[name]
    context = fresh_context(browser, block_alone_server.base_url, "light")
    page = context.new_page()
    login(page, block_alone_server.base_url)
    page.goto(f"{block_alone_server.base_url}{start}", wait_until="networkidle")

    classes = page.evaluate(PLACE_BLOCK, [url, selected, selector]).split()

    context.close()
    assert button_class in classes
