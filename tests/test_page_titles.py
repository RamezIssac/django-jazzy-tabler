"""Every stock admin page carries its Django ``title`` in <title> and in the visible heading.

Also guards the <meta charset> and <meta name="viewport"> tags, and the ``title`` block rendered
alone (as an htmx partial response does). One case per page x check.
"""

from html.parser import HTMLParser

import pytest
from django.template import RequestContext
from django.template.loader_tags import BlockNode, ExtendsNode

from jazzy_tabler.settings import get_settings


class PageHead(HTMLParser):
    """Collect the <title> text, <meta> attributes and the text of each ``.page-title`` element."""

    def __init__(self):
        """Start with an empty title, no metas and no headings."""
        super().__init__()
        self.title = ""
        self.metas = []
        self.headings = []
        self._in_title = False
        self._open_headings = []

    def handle_starttag(self, tag, attrs):
        """Track title, meta and heading elements."""
        attrs = dict(attrs)
        if tag == "title":
            self._in_title = True
        elif tag == "meta":
            self.metas.append(attrs)
        if "page-title" in (attrs.get("class") or "").split():
            self._open_headings.append([tag, ""])

    def handle_endtag(self, tag):
        """Close the innermost open element of this tag."""
        if tag == "title":
            self._in_title = False
        if self._open_headings and self._open_headings[-1][0] == tag:
            self.headings.append(" ".join(self._open_headings.pop()[1].split()))

    def handle_data(self, data):
        """Append text to the title and every open heading."""
        if self._in_title:
            self.title += data
        for heading in self._open_headings:
            heading[1] += data


def render_block_alone(template, name, context):
    """Render one block of ``template`` without the surrounding template, following ``{% extends %}``."""
    nodelist = template.nodelist
    while True:
        for node in nodelist.get_nodes_by_type(BlockNode):
            if node.name == name:
                with context.bind_template(template):
                    return node.render(context)
        parent_name = nodelist.get_nodes_by_type(ExtendsNode)[0].parent_name.resolve(context)
        nodelist = template.engine.get_template(parent_name).nodelist


def _post():
    """Return the first seeded post."""
    from demo.blog.models import Post

    return Post.objects.order_by("pk").first()


PAGES = {
    "index": lambda c: c.get("/admin/"),
    "app-index": lambda c: c.get("/admin/blog/"),
    "changelist": lambda c: c.get("/admin/blog/post/"),
    "add-form": lambda c: c.get("/admin/blog/post/add/"),
    "change-form": lambda c: c.get(f"/admin/blog/post/{_post().pk}/change/"),
    "delete-confirmation": lambda c: c.get(f"/admin/blog/post/{_post().pk}/delete/"),
    "delete-selected": lambda c: c.post(
        "/admin/blog/post/", {"action": "delete_selected", "_selected_action": [_post().pk]}
    ),
    "history": lambda c: c.get(f"/admin/blog/post/{_post().pk}/history/"),
    "password-change": lambda c: c.get("/admin/password_change/"),
    "password-change-done": lambda c: c.get("/admin/password_change/done/"),
    "login": lambda c: c.get("/admin/login/"),
    "logout": lambda c: c.post("/admin/logout/"),
}
ANONYMOUS_PAGES = {"login"}
CHECKS = ["title-tag", "meta-charset", "meta-viewport", "visible-heading", "title-block-alone"]


@pytest.mark.django_db
@pytest.mark.parametrize("check", CHECKS)
@pytest.mark.parametrize("page", list(PAGES))
def test_page_title_and_meta(page, check, seeded, admin_client, client):
    """The page renders its Django ``title`` in <title> and the heading, plus charset and viewport metas."""
    response = PAGES[page](client if page in ANONYMOUS_PAGES else admin_client)
    assert response.status_code == 200
    title = str(response.context["title"])
    expected_title = f"{title} | {get_settings()['site_title']}"
    parsed = PageHead()
    parsed.feed(response.content.decode())

    if check == "title-tag":
        assert " ".join(parsed.title.split()) == expected_title
    elif check == "meta-charset":
        assert any(meta.get("charset", "").lower() == "utf-8" for meta in parsed.metas)
    elif check == "meta-viewport":
        assert any(meta.get("name") == "viewport" and meta.get("content") for meta in parsed.metas)
    elif check == "title-block-alone":
        template = response.templates[0]
        context = RequestContext(response.wsgi_request, {"title": response.context["title"]})
        assert " ".join(render_block_alone(template, "title", context).split()) == expected_title
    else:
        assert title in parsed.headings, f"no heading {title!r} in {parsed.headings}"
