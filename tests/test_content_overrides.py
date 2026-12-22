"""An override that replaces `{% block content %}` keeps the scripts the theme prints there, as on 0.4.1."""

import copy
import re

import pytest

from tests.test_htmx_contract import live_html

FALLBACKS = {
    "/admin/blog/post/add/": ("change_form", "django-admin-form-add-constants", "django-admin-prepopulated-fields-constants"),
    "/admin/blog/post/": ("change_list", "jazzy-filter-input-length", "window.filterInputLength ="),
}


def fallback(html, unless):
    """Content of the end-of-body `<template data-jazzy-unless=...>` that main.js runs when `unless` is missing."""
    match = re.search(rf'<template data-jazzy-unless="{unless}">(.*?)</template>', html, flags=re.S)
    return match and match.group(1)


@pytest.fixture()
def content_overrides(tmp_path, settings):
    """Project overrides of the post change form and change list whose content block skips `{{ block.super }}`."""
    post_dir = tmp_path / "admin" / "blog" / "post"
    post_dir.mkdir(parents=True)
    for name, _, _ in FALLBACKS.values():
        (post_dir / f"{name}.html").write_text(
            f'{{% extends "admin/{name}.html" %}}{{% block content %}}<div id="content-main">Own content</div>{{% endblock %}}'
        )
    templates = copy.deepcopy(settings.TEMPLATES)
    templates[0]["DIRS"] = [str(tmp_path)]
    settings.TEMPLATES = templates


@pytest.mark.django_db
@pytest.mark.parametrize("url", FALLBACKS)
def test_theme_page_runs_its_scripts_once_and_keeps_a_fallback(admin_client, seeded, url):
    _, unless, marker = FALLBACKS[url]
    html = admin_client.get(url).content.decode()

    assert live_html(html).count(f'id="{unless}"') == 1
    assert marker in fallback(html, unless)


@pytest.mark.django_db
@pytest.mark.parametrize("url", FALLBACKS)
def test_override_replacing_content_gets_the_fallback(admin_client, seeded, content_overrides, url):
    _, unless, marker = FALLBACKS[url]
    response = admin_client.get(url)
    html = response.content.decode()

    assert response.status_code == 200
    assert "Own content" in html
    assert f'id="{unless}"' not in live_html(html)
    assert marker in fallback(html, unless)
