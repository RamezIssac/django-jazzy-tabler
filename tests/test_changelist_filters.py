"""List filters that bring their own <form> stay out of the search form."""

from html.parser import HTMLParser

import pytest
from django.conf import settings
from django.contrib import admin
from django.test import override_settings

from demo.blog.models import Post

OWN_FORM_FILTER = '<form method="GET" id="own-form-filter"><input name="views__gte"></form>'


class OwnFormFilter(admin.SimpleListFilter):
    """A filter whose template renders its own <form>, like django-admin-rangefilter."""

    title = "own form"
    parameter_name = "own"
    template = "own_form_filter.html"

    def lookups(self, request, model_admin):
        """Offer one choice: the template ignores it."""
        return [("x", "x")]

    def queryset(self, request, queryset):
        """Leave the queryset unfiltered."""
        return queryset


class FormNesting(HTMLParser):
    """Record the deepest <form> nesting and the id of the form around each <select> and the search bar."""

    def __init__(self):
        """Start outside any form."""
        super().__init__()
        self.open_forms = []
        self.max_depth = 0
        self.owner = {}

    def handle_starttag(self, tag, attrs):
        """Track form depth and which form a field belongs to (its `form=` attribute, else the open form)."""
        attrs = dict(attrs)
        if tag == "form":
            self.open_forms.append(attrs.get("id"))
            self.max_depth = max(self.max_depth, len(self.open_forms))
        elif tag in ("select", "input") and (attrs.get("data-name") or attrs.get("id") == "searchbar"):
            self.owner[attrs.get("data-name") or "searchbar"] = attrs.get("form") or (self.open_forms or [None])[-1]

    def handle_endtag(self, tag):
        """Close the innermost form."""
        if tag == "form" and self.open_forms:
            self.open_forms.pop()


@pytest.mark.django_db
def test_filter_with_own_form_does_not_nest_in_search_form(admin_client, monkeypatch):
    """No form sits inside another, and the stock filters and the search bar still submit with the search form."""
    engine = settings.TEMPLATES[0]
    loaders = [
        ("django.template.loaders.locmem.Loader", {"own_form_filter.html": OWN_FORM_FILTER}),
        "django.template.loaders.app_directories.Loader",
    ]
    templates = [{**engine, "APP_DIRS": False, "OPTIONS": {**engine["OPTIONS"], "loaders": loaders}}]
    monkeypatch.setattr(admin.site._registry[Post], "list_filter", ("status", OwnFormFilter))

    with override_settings(TEMPLATES=templates):
        content = admin_client.get("/admin/blog/post/").content.decode()

    assert 'id="own-form-filter"' in content
    page = FormNesting()
    page.feed(content)
    assert page.max_depth == 1
    assert page.owner == {"status": "changelist-search", "searchbar": "changelist-search"}
