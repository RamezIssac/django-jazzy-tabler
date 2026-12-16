"""The language chooser's `next` URL drops only the leading language prefix."""

import pytest

from jazzy_tabler.templatetags.jazzy_tabler import remove_lang


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("/en/admin/library/garden/1/change/", "/admin/library/garden/1/change/"),
        ("/admin/library/garden/1/change/", "/admin/library/garden/1/change/"),
        ("/en/", "/"),
        ("/english/admin/", "/english/admin/"),
    ],
)
def test_remove_lang_strips_only_the_leading_prefix(url, expected):
    """`en/` inside a path segment ("garden/") stays; only `/en/` at the start goes."""
    assert remove_lang(url, "en") == expected
