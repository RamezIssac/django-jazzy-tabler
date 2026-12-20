"""collectstatic with ManifestStaticFilesStorage over every packaged stylesheet and script."""

import pytest
from django.core.management import call_command

MANIFEST_STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.ManifestStaticFilesStorage"},
}


@pytest.mark.parametrize("ignore_patterns", [[], ["vendor"]], ids=["all-files", "ignore-vendor"])
def test_collectstatic_with_manifest_storage_resolves_every_reference(settings, tmp_path, ignore_patterns):
    """Every url() and sourceMappingURL in the package resolves, also when a project skips vendor/."""
    settings.STATIC_ROOT = tmp_path
    settings.STORAGES = MANIFEST_STORAGES

    call_command("collectstatic", interactive=False, verbosity=0, ignore_patterns=ignore_patterns)

    assert (tmp_path / "staticfiles.json").is_file()
