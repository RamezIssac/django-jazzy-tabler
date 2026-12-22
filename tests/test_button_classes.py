"""JAZZY_UI_TWEAKS["button_classes"]: a key the site sets decides its buttons' colour.

The markup checks run in the fast suite; the colour checks are part of the opt-in browser pass.
"""

import re

import pytest

from .conftest import fresh_context, login, requires_screenshots

def _button_class(content: str, marker: str) -> str:
    """The class attribute of the first tag carrying marker (a name or href fragment)."""
    tag = re.search(rf"<[^>]*{re.escape(marker)}[^>]*>", content).group(0)
    return re.search(r'class="([^"]*)"', tag).group(1)


@pytest.mark.django_db
def test_one_key_keeps_the_defaults_for_the_others(admin_client, settings, seeded):
    """Setting only "success" changes Save and leaves every other button its default class."""
    settings.JAZZY_UI_TWEAKS = {"button_classes": {"success": "btn-danger"}}
    content = admin_client.get("/admin/blog/post/1/change/").content.decode()

    assert "btn-danger" in _button_class(content, 'name="_save"').split()
    assert "btn-info" in _button_class(content, 'name="_continue"').split()
    assert "btn-secondary" in _button_class(content, "/history/").split()
    assert 'data-jazzy-button-classes="success"' in content


@pytest.mark.django_db
def test_set_keys_are_listed_space_separated(admin_client, settings, seeded):
    """Each set key is one token of the attribute the CSS matches with ~=."""
    settings.JAZZY_UI_TWEAKS = {"button_classes": {"success": "btn-dark", "danger": "btn-outline-danger"}}
    content = admin_client.get("/admin/blog/post/1/change/").content.decode()

    assert 'data-jazzy-button-classes="danger success"' in content


@pytest.mark.django_db
def test_no_key_set_marks_none(admin_client, seeded):
    """Without button_classes the page lists no site-set keys."""
    content = admin_client.get("/admin/blog/post/1/change/").content.decode()

    assert 'data-jazzy-button-classes=""' in content


BUTTONS = {"save": "input[name=_save]", "continue": "input[name=_continue]", "delete": "a[href*='/delete/']"}


def _action_bar_colours(browser, server, mode):
    """Backgrounds of Save, Save and continue and Delete, and the theme colours they may take, as rgb strings."""
    context = fresh_context(browser, server.base_url, mode)
    page = context.new_page()
    login(page, server.base_url)
    page.goto(f"{server.base_url}/admin/blog/post/1/change/", wait_until="networkidle")
    probe = (
        "(token) => { const e = document.createElement('i'); e.style.color = `var(${token})`;"
        " document.body.append(e); const c = getComputedStyle(e).color; e.remove(); return c; }"
    )
    background = "(sel) => getComputedStyle(document.querySelector(`.jazzy-actions-bottom ${sel}`)).backgroundColor"
    result = {name: page.evaluate(background, sel) for name, sel in BUTTONS.items()}
    result.update({token: page.evaluate(probe, f"--tblr-{token}") for token in ("danger", "warning", "dark", "primary")})
    context.close()
    return result


@pytest.mark.screenshots
@requires_screenshots
@pytest.mark.parametrize("mode", ["light", "dark"])
def test_set_classes_colour_the_action_bar(tweaked_server, browser, mode):
    """success, info and danger set to btn-danger, btn-warning and btn-dark paint Save, Save and continue and Delete."""
    colours = _action_bar_colours(browser, tweaked_server, mode)

    assert colours["save"] == colours["danger"]
    assert colours["continue"] == colours["warning"]
    assert colours["delete"] == colours["dark"]


@pytest.mark.screenshots
@requires_screenshots
@pytest.mark.parametrize("mode", ["light", "dark"])
def test_default_action_bar_keeps_the_theme_look(demo_server, browser, mode):
    """Without site-set classes Save is primary and the other two stay transparent."""
    colours = _action_bar_colours(browser, demo_server, mode)

    assert colours["save"] == colours["primary"]
    assert colours["continue"] == colours["delete"] == "rgba(0, 0, 0, 0)"
