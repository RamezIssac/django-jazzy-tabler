"""The user password page and the user add form print the stock admin's usable or unusable choice (Django 5.1+)."""

import django
import pytest
from django.contrib.auth.models import User

from .conftest import fresh_context, login, requires_screenshots

pytestmark = pytest.mark.skipif(django.VERSION < (5, 1), reason="the usable choice arrived in Django 5.1")

CHOICE_CSS = "admin/css/unusable_password_field.css"


@pytest.fixture
def usable(db):
    """A user who logs in with a password."""
    return User.objects.create_user("dana", password="Old-Secret-417")


@pytest.fixture
def unusable(db):
    """A user without a usable password."""
    user = User.objects.create_user("noor")
    user.set_unusable_password()
    user.save()
    return user


def page(admin_client, user):
    """The rendered password page of ``user``."""
    return admin_client.get(f"/admin/auth/user/{user.pk}/password/").content.decode()


def test_usable_user_gets_the_choice_and_both_buttons(admin_client, usable):
    """The choice, the rows the stock CSS hides, its stylesheet and the two named submits."""
    html = page(admin_client, usable)
    assert 'id="id_usable_password"' in html
    assert "field-password1" in html and "field-password2" in html
    assert CHOICE_CSS in html
    assert 'name="set-password"' in html and 'value="Change password"' in html
    assert 'name="unset-password"' in html and 'value="Disable password-based authentication"' in html
    assert "If disabled, the current password for this user will be lost." in html


def test_unusable_user_gets_one_button_to_enable(admin_client, unusable):
    """No choice, no stylesheet; one submit that enables the password, the stock note and breadcrumb."""
    html = page(admin_client, unusable)
    assert 'id="id_usable_password"' not in html
    assert CHOICE_CSS not in html
    assert 'name="unset-password"' not in html
    assert 'value="Enable password-based authentication"' in html
    assert "This action will <strong>enable</strong> password-based authentication for this user." in html
    breadcrumb = html.split('<ol class="breadcrumb">')[1].split("</ol>")[0]
    assert "Set password" in breadcrumb and "Change password" not in breadcrumb


def test_add_form_loads_the_choice_stylesheet(admin_client, db):
    """The user add form prints the usable choice through the fieldset; the stock CSS hides the rows."""
    html = admin_client.get("/admin/auth/user/add/").content.decode()
    assert 'id="id_usable_password"' in html
    assert CHOICE_CSS in html


@requires_screenshots
@pytest.mark.screenshots
@pytest.mark.parametrize("path", ["password/", "add/"])
def test_disabled_choice_hides_the_password_rows(demo_server, browser, path):
    """Picking "Disabled" hides both password rows; on the password page it also swaps the two submits."""
    context = fresh_context(browser, demo_server.base_url, "light")
    page = context.new_page()
    login(page, demo_server.base_url)
    page.goto(f"{demo_server.base_url}/admin/auth/user/?q=admin")
    change_url = page.get_attribute("#result_list tbody th a", "href")
    target = change_url.split("change/")[0] if path == "password/" else "/admin/auth/user/"
    page.goto(f"{demo_server.base_url}{target}{path}")
    shown = ".field-password1, .field-password2, [name=set-password], [name=unset-password], #id_unusable_warning"

    def visible():
        """The name, id or field class of each element of ``shown`` on screen, in page order."""
        label = "el => el.name || el.id || [...el.classList].find(c => c.startsWith('field-'))"
        return page.eval_on_selector_all(shown, f"els => els.filter(el => el.offsetParent).map({label})")

    page.check("#id_usable_password input[value=false]")
    disabled = visible()
    page.check("#id_usable_password input[value=true]")
    enabled = visible()
    context.close()
    if path == "password/":
        assert disabled == ["id_unusable_warning", "unset-password"]
        assert enabled == ["field-password1", "field-password2", "set-password"]
    else:
        assert disabled == []
        assert enabled == ["field-password1"] * 2 + ["field-password2"] * 2  # the row and its column
