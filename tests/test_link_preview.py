"""The link preview (Open Graph) tags of a list page and of the login page."""

import re

import pytest

LIST_PAGE = "/admin/blog/post/"
LOGIN_PAGE = "/admin/login/"


def preview_tags(content: str) -> dict:
    """The ``og:`` tags of a page as a dict; a property printed twice fails."""
    tags = re.findall(r'<meta property="(og:[a-z]+)" content="([^"]*)">', content)
    assert len(tags) == len(dict(tags)), tags
    return dict(tags)


@pytest.fixture()
def pages(admin_client, client):
    """Fetch the list page as an admin and the login page as a visitor, keyed by the address og:url must carry."""

    def fetch() -> dict:
        """The tags of both pages; the login page is asked with a ``next`` query."""
        return {
            LIST_PAGE: preview_tags(admin_client.get(LIST_PAGE + "?q=jazz").content.decode()),
            LOGIN_PAGE: preview_tags(client.get(LOGIN_PAGE + "?next=" + LIST_PAGE).content.decode()),
        }

    return fetch


def test_without_a_logo(pages):
    """Type, the site's title and the page's address without its query; no image."""
    for path, tags in pages().items():
        assert tags == {"og:type": "website", "og:title": "Demo Admin", "og:url": f"http://testserver{path}"}


@pytest.mark.parametrize(
    ("logos", "image"),
    [
        ({"login_logo": "img/login.png", "site_logo": "img/logo.png", "site_icon": "img/icon.png"}, "img/login.png"),
        ({"site_logo": "img/logo.png", "site_icon": "img/icon.png"}, "img/logo.png"),
        ({"site_icon": "img/icon.png"}, "img/icon.png"),
    ],
    ids=["login_logo", "site_logo", "site_icon"],
)
def test_with_a_logo(pages, settings, logos, image):
    """``og:image`` is the absolute address of the first of ``login_logo``, ``site_logo`` and ``site_icon``."""
    settings.JAZZY_SETTINGS = {"site_title": "Cedar Trading", **logos}

    for path, tags in pages().items():
        assert tags == {
            "og:type": "website",
            "og:title": "Cedar Trading",
            "og:url": f"http://testserver{path}",
            "og:image": f"http://testserver/static/{image}",
        }


def test_logo_on_another_host_keeps_its_address(pages, settings):
    """A ``STATIC_URL`` with a host gives ``og:image`` as it is."""
    settings.JAZZY_SETTINGS = {"site_logo": "img/logo.png"}
    settings.STATIC_URL = "https://cdn.example.com/static/"

    for tags in pages().values():
        assert tags["og:image"] == "https://cdn.example.com/static/img/logo.png"


def test_robots_meta_stays(admin_client, client):
    """The list page keeps its robots meta; the login page still has none."""
    robots = '<meta name="robots" content="none, noarchive">'

    assert robots in admin_client.get(LIST_PAGE).content.decode()
    assert "robots" not in client.get(LOGIN_PAGE).content.decode()
