"""Every stock admin page carries its Django ``title`` in <title> and in the visible heading.

Also guards the <meta charset> and <meta name="viewport"> tags, and the ``title`` block rendered
alone (as an htmx partial response does). One case per page x check.
"""

from html.parser import HTMLParser

import pytest
from django.template import RequestContext
from django.template.loader_tags import BLOCK_CONTEXT_KEY, BlockContext, BlockNode, ExtendsNode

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
    """Render one block of ``template`` without the surrounding template; ``{{ block.super }}`` follows ``{% extends %}``."""
    blocks = BlockContext()
    nodelist = template.nodelist
    while True:
        blocks.add_blocks({node.name: node for node in nodelist.get_nodes_by_type(BlockNode)})
        extends = nodelist.get_nodes_by_type(ExtendsNode)
        if not extends:
            break
        nodelist = template.engine.get_template(extends[0].parent_name.resolve(context)).nodelist
    with context.bind_template(template), context.render_context.push_state(template):
        context.render_context[BLOCK_CONTEXT_KEY] = blocks
        return blocks.get_block(name).render(context)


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
    "popup-add-form": lambda c: c.get("/admin/blog/post/add/?_popup=1"),
    "popup-change-form": lambda c: c.get(f"/admin/blog/post/{_post().pk}/change/?_popup=1"),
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
    subtitle = response.context.get("subtitle")
    expected_title = f"{f'{subtitle} | ' if subtitle else ''}{title} | {get_settings()['site_title']}"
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
        context = RequestContext(response.wsgi_request, {"title": response.context["title"], "subtitle": subtitle})
        assert " ".join(render_block_alone(template, "title", context).split()) == expected_title
    else:
        assert title in parsed.headings, f"no heading {title!r} in {parsed.headings}"


def _title(response):
    """The page's <title> text with its whitespace collapsed."""
    parsed = PageHead()
    parsed.feed(response.content.decode())
    return " ".join(parsed.title.split())


@pytest.mark.django_db
def test_change_form_tab_names_the_object(seeded, admin_client):
    """The change form's tab reads "object | Change post | site", as the stock ``base_site.html`` prints it."""
    post = _post()
    response = admin_client.get(f"/admin/blog/post/{post.pk}/change/")
    assert _title(response) == f"{post} | Change post | {get_settings()['site_title']}"


def _changelist_with_errors(client, monkeypatch):
    """Save the changelist with an invalid ``views`` in a list_editable column."""
    from django.contrib import admin

    from demo.blog.models import Post

    monkeypatch.setattr(admin.site._registry[Post], "list_editable", ("views",))
    data = {"form-TOTAL_FORMS": 1, "form-INITIAL_FORMS": 1, "form-0-id": _post().pk, "form-0-views": "-1"}
    return client.post("/admin/blog/post/", {**data, "_save": "Save"})


ERRORED = {
    "change-form": lambda c, m: c.post(f"/admin/blog/post/{_post().pk}/change/", {}),
    "changelist": _changelist_with_errors,
    "user-password": lambda c, m: c.post(f"/admin/auth/user/{_post().author.pk}/password/", {"password1": "x"}),
    "password-change": lambda c, m: c.post("/admin/password_change/", {}),
    "login": lambda c, m: c.post("/admin/login/", {"username": "nobody", "password": "wrong"}),
}


@pytest.mark.django_db
@pytest.mark.parametrize("page", list(ERRORED))
def test_errored_page_tab_starts_with_error(page, seeded, admin_client, client, monkeypatch):
    """A page that prints form errors prefixes its tab with the stock "Error:"."""
    response = ERRORED[page](client if page == "login" else admin_client, monkeypatch)
    assert response.status_code == 200
    assert _title(response).startswith("Error: ")


@pytest.mark.django_db
def test_override_keeps_its_own_title_block(seeded, admin_client, monkeypatch):
    """A package template that extends the change form and sets its own ``title`` block keeps it."""
    from django.contrib import admin
    from django.template import engines

    from demo.blog.models import Post

    own = engines["django"].from_string('{% extends "admin/change_form.html" %}{% block title %}Own tab{% endblock %}')
    monkeypatch.setattr(admin.site._registry[Post], "change_form_template", own)
    assert _title(admin_client.get(f"/admin/blog/post/{_post().pk}/change/")) == "Own tab"
