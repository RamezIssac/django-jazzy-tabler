"""The 403, expired form, 404 and 500 pages: texts per language, the bare 500 render, how a project switches them on."""

import re

import pytest
from django.conf import settings as django_settings
from django.core.management import call_command
from django.template.loader import get_template
from django.test import Client
from django.utils import translation
from django.utils.html import escape

from .test_collectstatic import MANIFEST_STORAGES

# Page name -> code, heading and sentence; every text is a message of Django's own catalogs.
PAGES = {
    "403": ("403", "Forbidden", ""),
    "403_csrf": ("403", "Forbidden", "CSRF verification failed. Request aborted."),
    "404": ("404", "Page not found", "We’re sorry, but the requested page could not be found."),
    "500": ("500", "Server error", ""),
}
PREVIEW_URLS = {
    "403": "/preview/403/",
    "403_csrf": "/preview/403-csrf/",
    "404": "/preview/404/",
    "500": "/preview/500/",
}
LANGUAGES = [("en", "English"), ("ar", "Arabic"), ("de", "German")]


def page_parts(content: str) -> dict:
    """The parts of an error page a visitor reads, plus its language, direction and home address."""
    html_tag = re.search(r"<html[^>]*>", content).group()
    direction = re.search(r'dir="(\w+)"', html_tag)

    def text(pattern: str) -> str:
        """The whitespace-trimmed text matched by ``pattern``, tags removed."""
        return re.sub(r"<[^>]+>", "", re.search(pattern, content, re.S).group(1)).strip()

    return {
        "lang": re.search(r'lang="([\w-]+)"', html_tag).group(1),
        "dir": direction.group(1) if direction else None,
        "title": text(r"<title>(.*?)</title>"),
        "site": text(r'<p class="h2 mb-4 jazzy-error-site">(.*?)</p>'),
        "code": text(r'<div class="empty-header">(.*?)</div>'),
        "heading": text(r'<h1 class="empty-title">(.*?)</h1>'),
        "message": text(r'<p class="empty-subtitle text-secondary">(.*?)</p>'),
        "home": text(r'<a href="[^"]*" class="btn btn-primary">(.*?)</a>'),
        "home_url": re.search(r'<a href="([^"]*)" class="btn btn-primary">', content).group(1),
    }


def expected_parts(name: str, language: str) -> dict:
    """What ``page_parts`` returns for page ``name`` of the demo in ``language``."""
    code, heading, message = PAGES[name]
    with translation.override(language):
        heading, message, home = (escape(translation.gettext(x)) if x else "" for x in (heading, message, "Home"))
    return {
        "lang": language,
        "dir": "rtl" if language == "ar" else None,
        "title": f"{heading} | Demo Admin",
        "site": "Jazzy Demo",
        "code": code,
        "heading": heading,
        "message": message,
        "home": home,
        "home_url": "/admin/",
    }


@pytest.mark.parametrize("language", ["ar", "de"])
def test_every_text_has_a_translation_in_django(language):
    """No text of the four pages stays English in Arabic or German."""
    texts = {text for _, heading, message in PAGES.values() for text in (heading, message, "Home") if text}
    with translation.override(language):
        untranslated = sorted(text for text in texts if translation.gettext(text) == text)

    assert untranslated == []


@pytest.mark.django_db
@pytest.mark.parametrize("language", [code for code, _ in LANGUAGES])
@pytest.mark.parametrize("name", PAGES)
def test_page_in_each_language(client, settings, name, language):
    """Each page carries its language and direction, the site's name, its code, heading, sentence and home link."""
    settings.LANGUAGES = LANGUAGES
    client.cookies[django_settings.LANGUAGE_COOKIE_NAME] = language

    response = client.get(PREVIEW_URLS[name])
    content = response.content.decode()

    assert response.status_code == int(PAGES[name][0])
    assert page_parts(content) == expected_parts(name, language)
    assert ("tabler.rtl.min.css" in content) == (language == "ar")
    assert ("tabler.min.css" in content) == (language != "ar")


@pytest.mark.parametrize("language", ["en", "ar"])
def test_500_renders_without_request_context_or_query(language):
    """Django's ``server_error`` renders the page bare; without the ``db`` fixture a query fails the test."""
    with translation.override(language):
        content = get_template("500.html").render()

    assert page_parts(content) == expected_parts("500", language)


@pytest.mark.parametrize("language", ["en", "ar"])
def test_500_renders_with_hashed_static_names(settings, tmp_path, language):
    """With ManifestStaticFilesStorage a file missing from the package would raise; every name is hashed."""
    settings.STATIC_ROOT = tmp_path
    settings.STORAGES = MANIFEST_STORAGES
    settings.JAZZY_UI_TWEAKS = {"skin": "sus4", "skin_chooser": True}
    call_command("collectstatic", interactive=False, verbosity=0)

    with translation.override(language):
        content = get_template("500.html").render()

    stylesheets = re.findall(r'<link rel="stylesheet"[^>]*href="([^"]+)"', content)
    tabler = "tabler.rtl.min" if language == "ar" else "tabler.min"
    assert [re.sub(r"\.[0-9a-f]{12}\.css$", ".HASH.css", href) for href in stylesheets] == [
        "/static/vendor/fontawesome-free/css/all.min.HASH.css",
        f"/static/vendor/tabler/css/{tabler}.HASH.css",
        "/static/jazzy_tabler/css/main.HASH.css",
        "/static/jazzy_tabler/css/skins/sus4.HASH.css",
    ]


@pytest.mark.parametrize("name", PAGES)
def test_site_icon_and_skin(settings, name):
    """The tab icon is the theme's ``site_icon``; a configured skin sets its attribute and stylesheet."""
    settings.JAZZY_SETTINGS = {"site_title": "Cedar Trading", "site_icon": "img/cedar.png"}
    settings.JAZZY_UI_TWEAKS = {"skin": "sus4", "default_theme_mode": "dark"}

    content = get_template(f"admin/{name}.html").render()

    assert '<link rel="icon" href="/static/img/cedar.png"' in content
    assert "| Cedar Trading</title>" in content
    assert 'data-jazzy-skin="sus4"' in content
    assert 'id="jazzy-skin-css" href="/static/jazzy_tabler/css/skins/sus4.css"' in content
    assert "localStorage.getItem('jazzy-theme-mode') || 'dark'" in content


@pytest.fixture()
def staff_client(db, django_user_model):
    """A signed-in staff user with no permission; a view's error answers 500."""
    client = Client(raise_request_exception=False, enforce_csrf_checks=True)
    client.force_login(django_user_model.objects.create_user("clerk", password="x", is_staff=True))
    return client


def fetch_error(client: Client, name: str):
    """The response of the project to the fault that page ``name`` answers."""
    if name == "403_csrf":
        return client.post("/admin/login/", {"username": "clerk", "password": "x"})
    return client.get({"403": "/admin/blog/post/", "404": "/no-such-page/", "500": "/fault/"}[name])


@pytest.mark.parametrize("name", PAGES)
def test_project_switches_the_pages_on(staff_client, settings, name):
    """The demo's one-line ``404.html`` (and its three siblings) put the theme's page on Django's own handlers."""
    settings.ROOT_URLCONF = "tests.urls_error_pages"

    response = fetch_error(staff_client, name)

    assert response.status_code == int(PAGES[name][0])
    assert page_parts(response.content.decode()) == expected_parts(name, "en")


@pytest.mark.parametrize("name", PAGES)
def test_theme_alone_leaves_the_project_pages_alone(staff_client, settings, name):
    """Without the one-line templates a project keeps Django's plain pages."""
    settings.ROOT_URLCONF = "tests.urls_error_pages"
    settings.TEMPLATES = [{**settings.TEMPLATES[0], "DIRS": []}]

    response = fetch_error(staff_client, name)

    assert response.status_code == int(PAGES[name][0])
    assert "jazzy-error-site" not in response.content.decode()


def test_home_link_block(settings, tmp_path):
    """A project's ``404.html`` points the home link elsewhere through the ``home_url`` block."""
    (tmp_path / "404.html").write_text('{% extends "admin/404.html" %}{% block home_url %}/erp/{% endblock %}')
    settings.TEMPLATES = [{**settings.TEMPLATES[0], "DIRS": [tmp_path]}]

    assert page_parts(get_template("404.html").render())["home_url"] == "/erp/"


@pytest.mark.parametrize("name", PAGES)
def test_home_link_without_an_admin_index(settings, name):
    """A project with no ``admin:index`` gets a link to ``/`` and no second error."""
    settings.ROOT_URLCONF = "django.conf.urls.i18n"

    assert page_parts(get_template(f"admin/{name}.html").render())["home_url"] == "/"
