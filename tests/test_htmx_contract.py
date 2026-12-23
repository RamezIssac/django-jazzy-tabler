"""DOM ids an htmx companion package swaps into: the content root, the messages slot and the error slots."""

import re

import pytest
from django import forms
from django.contrib import admin
from django.forms.models import BaseInlineFormSet
from django.template import RequestContext
from django.test import override_settings
from django.test.html import Element, parse_html

from demo.blog.admin import CommentInline, PostInline, PostInlineForm
from demo.blog.models import Category, Comment, Post
from tests.test_page_titles import render_block_alone

POST_FORM_EMPTY = {
    "title": "",
    "body": "",
    "status": "draft",
    "views": "0",
    "comments-TOTAL_FORMS": "1",
    "comments-INITIAL_FORMS": "0",
    "comments-MIN_NUM_FORMS": "0",
    "comments-MAX_NUM_FORMS": "1000",
    "comments-0-author_name": "Ann",
    "comments-0-text": "",
}


def live_html(html):
    """The page without its `<template>` elements, which the browser does not run."""
    return re.sub(r"<template.*?</template>", "", html, flags=re.S)


def find_by_id(node, element_id):
    """Return the first element under `node` (inclusive) whose id is `element_id`, or None."""
    if not isinstance(node, Element):
        return None
    if dict(node.attributes).get("id") == element_id:
        return node
    for child in node.children:
        found = find_by_id(child, element_id)
        if found is not None:
            return found
    return None


def text_of(node):
    """Concatenated text content of a parsed element."""
    if not isinstance(node, Element):
        return str(node)
    return " ".join(text_of(child) for child in node.children)


@pytest.mark.django_db
def test_changelist_content_main_wraps_search_and_form(admin_client, seeded):
    html = admin_client.get("/admin/blog/post/").content.decode()

    assert html.count('id="content-main"') == 1
    content_main = find_by_id(parse_html(html), "content-main")
    assert find_by_id(content_main, "changelist-search") is not None
    assert find_by_id(content_main, "changelist-form") is not None


@pytest.mark.django_db
def test_base_messages_slot_wraps_messages(admin_client):
    post = Post.objects.create(title="Hello", category=Category.objects.create(name="News"))
    data = {**POST_FORM_EMPTY, "title": "Hello again", "comments-0-author_name": "", "_save": "Save"}

    response = admin_client.post(f"/admin/blog/post/{post.pk}/change/", data, follow=True)

    slot = find_by_id(parse_html(response.content.decode()), "admin-htmx-messages")
    assert slot is not None
    assert "was changed successfully" in text_of(slot)


@pytest.mark.django_db
def test_messages_slot_present_without_messages(admin_client):
    html = admin_client.get("/admin/").content.decode()

    assert find_by_id(parse_html(html), "admin-htmx-messages") is not None


@pytest.mark.django_db
def test_change_form_error_slots_hold_field_errors(admin_client):
    response = admin_client.post("/admin/blog/post/add/", POST_FORM_EMPTY)

    assert response.status_code == 200
    root = parse_html(response.content.decode())
    assert "This field is required." in text_of(find_by_id(root, "errors-title"))
    assert "This field is required." in text_of(find_by_id(root, "errors-comments-0-text"))
    assert text_of(find_by_id(root, "errors-body")).strip() == ""
    assert find_by_id(root, "errors-__all__") is not None
    assert "Please correct the errors below." in text_of(find_by_id(root, "errors-__note__"))


@pytest.mark.django_db
def test_change_form_note_slot_sits_above_the_non_field_errors(admin_client, seeded):
    """The change form prints an empty ``#errors-__note__`` right before ``#errors-__all__`` (contract C3)."""
    post = Post.objects.order_by("pk").first()
    html = admin_client.get(f"/admin/blog/post/{post.pk}/change/").content.decode()
    assert re.search(r'<div id="errors-__note__">\s*</div>\s*<div id="errors-__all__">', html)


@pytest.mark.django_db
def test_user_password_note_slot_is_in_the_form(admin_client):
    """The user password page prints its note inside ``#content-main``, in ``#errors-__note__``."""
    user = admin_client.get("/admin/").wsgi_request.user
    html = admin_client.post(f"/admin/auth/user/{user.pk}/password/", {"password1": "x"}).content.decode()
    root = find_by_id(parse_html(live_html(html)), "content-main")
    assert "Please correct the error" in text_of(find_by_id(root, "errors-__note__"))
    assert html.count("Please correct the error") == 1


CATEGORY_FORM = {
    "name": "News",
    "slug": "",
    "posts-TOTAL_FORMS": "1",
    "posts-INITIAL_FORMS": "0",
    "posts-MIN_NUM_FORMS": "0",
    "posts-MAX_NUM_FORMS": "1000",
    "posts-0-title": "",
    "posts-0-status": "published",
}


@pytest.mark.django_db
def test_tabular_inline_error_slot_holds_cell_error(admin_client):
    response = admin_client.post("/admin/blog/category/add/", CATEGORY_FORM)

    slot = find_by_id(parse_html(response.content.decode()), "errors-posts-0-title")
    assert "This field is required." in text_of(slot)


class RejectingInlinePostForm(PostInlineForm):
    """Tabular inline post form whose clean() always raises a non-field error."""

    def clean(self):
        """Reject every inline row with a row-level error."""
        raise forms.ValidationError("Posts are frozen.")


@pytest.mark.django_db
def test_tabular_inline_row_error_slot(admin_client, monkeypatch):
    monkeypatch.setattr(PostInline, "form", RejectingInlinePostForm)

    response = admin_client.post("/admin/blog/category/add/", {**CATEGORY_FORM, "posts-0-title": "Hi"})

    assert "Posts are frozen." in text_of(find_by_id(parse_html(response.content.decode()), "errors-posts-0-__all__"))


class RejectingPostForm(forms.ModelForm):
    """Post form whose clean() always raises a non-field error."""

    class Meta:
        model = Post
        fields = "__all__"

    def clean(self):
        """Reject every submission with a form-level error."""
        raise forms.ValidationError("Posts are frozen.")


@pytest.mark.django_db
def test_change_form_non_field_errors_slot(admin_client, monkeypatch):
    monkeypatch.setattr(admin.site._registry[Post], "form", RejectingPostForm)
    data = {**POST_FORM_EMPTY, "title": "Hi", "comments-0-author_name": ""}

    response = admin_client.post("/admin/blog/post/add/", data)

    assert "Posts are frozen." in text_of(find_by_id(parse_html(response.content.decode()), "errors-__all__"))


class RejectingCommentForm(forms.ModelForm):
    """Comment form whose clean() always raises a non-field error."""

    class Meta:
        model = Comment
        fields = "__all__"

    def clean(self):
        """Reject every inline row with a row-level error."""
        raise forms.ValidationError("Comments are closed.")


class RejectingCommentFormSet(BaseInlineFormSet):
    """Comment formset whose clean() always raises a formset-level error."""

    def clean(self):
        """Reject every formset with a non-form error."""
        raise forms.ValidationError("Too many comments.")


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("attribute", "value", "slot", "message"),
    [
        ("form", RejectingCommentForm, "errors-comments-0-__all__", "Comments are closed."),
        ("formset", RejectingCommentFormSet, "errors-comments-__all__", "Too many comments."),
    ],
)
def test_stacked_inline_non_field_error_slots(admin_client, monkeypatch, attribute, value, slot, message):
    monkeypatch.setattr(CommentInline, attribute, value)
    data = {**POST_FORM_EMPTY, "title": "Hi", "comments-0-text": "Nice"}

    response = admin_client.post("/admin/blog/post/add/", data)

    assert message in text_of(find_by_id(parse_html(response.content.decode()), slot))


@pytest.mark.django_db
@pytest.mark.parametrize("url", ["/admin/", "/admin/blog/post/", "/admin/blog/post/1/change/", "/admin/blog/post/1/history/"])
def test_content_start_wraps_the_page_region(admin_client, seeded, url):
    html = admin_client.get(url).content.decode()

    assert html.count('id="content-start"') == 1
    region = find_by_id(parse_html(html), "content-start")
    assert find_by_id(region, "admin-htmx-messages") is not None
    assert "page-title" in str(region)
    assert find_by_id(region, "jazzy-sidebar") is None
    assert "jazzy-sidebar-toggle" not in str(region)


@pytest.mark.django_db
def test_changelist_prints_its_filter_lengths_inside_content_main(admin_client, seeded):
    html = admin_client.get("/admin/blog/post/").content.decode()

    assert live_html(html).count("window.filterInputLength =") == 1
    assert "window.filterInputLength =" in str(find_by_id(parse_html(html), "content-main"))


@pytest.mark.django_db
def test_delete_and_history_links_carry_the_stock_classes(admin_client, seeded):
    html = admin_client.get("/admin/blog/post/1/change/").content.decode()

    assert 'class="deletelink btn' in html
    assert 'class="historylink btn' in html


@pytest.mark.django_db
def test_change_form_prints_its_constants_inside_content_main(admin_client, seeded):
    html = admin_client.get("/admin/blog/post/add/").content.decode()

    assert live_html(html).count('id="django-admin-form-add-constants"') == 1
    assert 'data-model-name="post"' in str(find_by_id(parse_html(html), "content-main"))


BLOCK_ALONE_PAGES = {
    "changelist": (lambda c, pk: c.get("/admin/blog/category/"), 'class="btn btn-teal">Search<'),
    "delete-confirmation": (lambda c, pk: c.get(f"/admin/blog/post/{pk}/delete/"), 'class="btn btn-pink w-100"'),
    "delete-selected": (
        lambda c, pk: c.post("/admin/blog/post/", {"action": "delete_selected", "_selected_action": [pk]}),
        'class="btn btn-pink w-100"',
    ),
}


@pytest.mark.django_db
@override_settings(JAZZY_UI_TWEAKS={"button_classes": {"primary": "btn-teal", "danger": "btn-pink"}})
@pytest.mark.parametrize("page", list(BLOCK_ALONE_PAGES))
def test_content_block_alone_keeps_the_button_classes(admin_client, seeded, page):
    """django-admin-htmx renders the content block alone: the block loads the theme's tweaks itself."""
    request_page, button_class = BLOCK_ALONE_PAGES[page]
    response = request_page(admin_client, Post.objects.order_by("pk").first().pk)
    context = {k: v for k, v in response.context[0].flatten().items() if not k.startswith("jazzy_")}

    html = render_block_alone(response.templates[0], "content", RequestContext(response.wsgi_request, context))

    assert button_class in html
