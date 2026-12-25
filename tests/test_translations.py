"""Arabic pages print Arabic: Django's own messages in the form Django's catalogue holds them."""

import ast
import json
import re
from pathlib import Path

import django
import pytest
from django.contrib import admin
from django.contrib.admin.models import LogEntry
from django.utils import translation
from django.utils.translation import gettext, ngettext
from django.utils.translation.template import templatize

import jazzy_tabler
from demo.blog.models import Post
from jazzy_tabler.templatetags.jazzy_tabler import action_message_to_list

ERRORS_NOTE = ("Please correct the error below.", "Please correct the errors below.")
PACKAGE = Path(jazzy_tabler.__file__).parent
LITERAL = r"""u?(?:'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")"""
SINGULAR = re.compile(rf"\b(?:gettext|gettext_lazy|_)\(\s*({LITERAL})\s*\)")
PLURAL = re.compile(rf"\bngettext(?:_lazy)?\(\s*({LITERAL})\s*,\s*({LITERAL})\s*,")


def package_messages():
    """Every ``(msgid, msgid_plural)`` the package's templates and Python modules mark for translation."""
    found = set()
    for path in sorted(PACKAGE.rglob("*")):
        if path.suffix == ".html":
            source = templatize(path.read_text(encoding="utf-8"), origin=str(path))
        elif path.suffix == ".py":
            source = path.read_text(encoding="utf-8")
        else:
            continue
        found |= {(ast.literal_eval(m.group(1)), None) for m in SINGULAR.finditer(source)}
        found |= {(ast.literal_eval(m.group(1)), ast.literal_eval(m.group(2))) for m in PLURAL.finditer(source)}
    return sorted(found, key=str)


def typography_free(text):
    """``text`` with every quote mark made ``'``, the ellipsis character made ``...`` and space runs made one."""
    plain = text.translate(str.maketrans(dict.fromkeys("\u2019\u201c\u201d\"", "'"))).replace("\u2026", "...")
    return " ".join(plain.split())


def django_msgids():
    """The msgids of Django's English and Arabic catalogues; Arabic keeps older forms of a few."""
    entry = re.compile(r'^msgid "(.*)"\n((?:".*"\n)*)', re.M)
    msgids = set()
    root = Path(django.__file__).parent
    catalogues = [po for language in ("en", "ar") for po in root.rglob(f"locale/{language}/*/*.po")]
    for po in catalogues:
        for m in entry.finditer(po.read_text(encoding="utf-8")):
            msgids.add(ast.literal_eval('"' + m.group(1) + "".join(re.findall(r'"(.*)"', m.group(2))) + '"'))
    return msgids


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


def test_django_messages_are_copied_as_django_writes_them():
    """A Django message the package prints matches Django's msgid to the quote, ellipsis and space."""
    by_plain = {}
    for msgid in django_msgids():
        by_plain.setdefault(typography_free(msgid), set()).add(msgid)
    twins = {msgid: by_plain.get(typography_free(msgid), {msgid}) for msgid, _ in package_messages()}
    assert {msgid: theirs for msgid, theirs in twins.items() if msgid not in theirs} == {}


@pytest.mark.django_db
def test_history_deleted_message_is_djangos():
    """A history entry for a deleted inline prints Django's "Deleted {name} “{object}”." in Arabic."""
    entry = LogEntry(change_message=json.dumps([{"deleted": {"name": "comment", "object": "Ann"}}]))
    with translation.override("ar"):
        expected = gettext("Deleted {name} \u201c{object}\u201d.").format(name=gettext("comment"), object="Ann")
        assert [message["msg"] for message in action_message_to_list(entry)] == [expected]
    assert expected != "Deleted comment \u201cAnn\u201d."
