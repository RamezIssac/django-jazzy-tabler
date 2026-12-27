import copy

import pytest

SITE = (
    '{% extends "admin/base.html" %}'
    '{% block sidebar_menu_start %}<li class="nav-item" id="site-menu-start">Pinned</li>{% endblock %}'
    '{% block page_title_after %}<span id="site-title-after">*</span>{% endblock %}'
)


@pytest.fixture()
def site_blocks(tmp_path, settings):
    """A site ``admin/base_site.html`` that fills both blocks."""
    (tmp_path / "admin").mkdir()
    (tmp_path / "admin" / "base_site.html").write_text(SITE)
    templates = copy.deepcopy(settings.TEMPLATES)
    templates[0]["DIRS"] = [str(tmp_path)]
    settings.TEMPLATES = templates


@pytest.mark.django_db
def test_blocks_render_nothing_by_default(seeded, admin_client):
    """Without a site template both blocks are empty: the menu starts with Dashboard, the title is followed by no element."""
    content = admin_client.get("/admin/blog/post/").content.decode()
    menu = content.split('id="jazzy-navigation">', 1)[1].lstrip()
    assert menu.startswith('<li class="nav-item">')
    assert content.split("</h2>", 1)[1].lstrip().startswith("</div>")


@pytest.mark.django_db
@pytest.mark.parametrize("url", ["/admin/", "/admin/blog/post/", "/admin/blog/post/add/", "/admin/auth/user/"])
def test_site_fills_the_menu_start_and_the_title(url, seeded, admin_client, site_blocks):
    """The menu block comes first in the side menu, above Dashboard; the title block follows the heading, outside it."""
    content = admin_client.get(url).content.decode()
    menu = content.split('id="jazzy-navigation">', 1)[1]
    assert menu.lstrip().startswith('<li class="nav-item" id="site-menu-start">')
    assert content.split('<h2 class="page-title">', 1)[1].split("</h2>", 1)[1].lstrip().startswith('<span id="site-title-after">')
