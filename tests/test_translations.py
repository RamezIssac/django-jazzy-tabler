"""Arabic pages print Arabic: Django's own messages in the form Django's catalogue holds them."""

import pytest
from django.contrib import admin
from django.utils import translation
from django.utils.translation import ngettext

from demo.blog.models import Post

ERRORS_NOTE = ("Please correct the error below.", "Please correct the errors below.")


def arabic_plural(singular, plural, count):
    """Django's Arabic for a plural message at ``count``."""
    with translation.override("ar"):
        return ngettext(singular, plural, count)


@pytest.mark.django_db
def test_change_form_errors_note_is_translated(seeded, admin_client):
    """The change form's note over two or more field errors prints Django's Arabic plural."""
    response = admin_client.post("/admin/blog/post/add/", {}, HTTP_ACCEPT_LANGUAGE="ar")
    count = len(response.context["errors"])
    assert count > 1
    assert arabic_plural(*ERRORS_NOTE, count) in response.content.decode()


@pytest.mark.django_db
def test_changelist_errors_note_is_translated(seeded, admin_client, monkeypatch):
    """The changelist's note over two list_editable errors prints Django's Arabic plural."""
    monkeypatch.setattr(admin.site._registry[Post], "list_editable", ("views",))
    posts = admin_client.get("/admin/blog/post/").context["cl"].result_list[:2]
    data = {"form-TOTAL_FORMS": 2, "form-INITIAL_FORMS": 2, "_save": "Save"}
    for index, post in enumerate(posts):
        data |= {f"form-{index}-id": post.pk, f"form-{index}-views": "-1"}
    response = admin_client.post("/admin/blog/post/", data, HTTP_ACCEPT_LANGUAGE="ar")
    assert response.context["cl"].formset.total_error_count() == 2
    assert arabic_plural(*ERRORS_NOTE, 2) in response.content.decode()
