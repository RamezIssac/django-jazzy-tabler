"""Branding comes from the AdminSite serving the request, as in stock Django."""

import pytest
from django.test import override_settings

from jazzy_tabler.templatetags.jazzy_tabler import get_jazzy_settings

pytestmark = [pytest.mark.urls("tests.urls_ops_site"), pytest.mark.django_db]


@override_settings(JAZZY_SETTINGS={})
@pytest.mark.parametrize(
    ("url", "header", "title"),
    [
        ("/ops/", "Ops Console", "Ops Portal"),
        ("/ops/blog/post/", "Ops Console", "Ops Portal"),
        ("/admin/", "Django administration", "Django site admin"),
    ],
)
def test_branding_follows_serving_site(admin_client, url, header, title):
    """The brand and the <title> name the site at `url`, not the site named "admin"."""
    content = admin_client.get(url).content.decode()

    assert f'<span class="d-none d-lg-inline">{header}</span>' in content
    assert f"| {title}</title>" in content


@override_settings(JAZZY_SETTINGS={})
def test_branding_falls_back_to_default_site_outside_admin_views(rf):
    """A request no admin view served (no `current_app`) takes the branding of the site named "admin"."""
    assert get_jazzy_settings(rf.get("/preview/404/"))["site_header"] == "Django administration"
