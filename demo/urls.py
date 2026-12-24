from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.urls import include, path
from django.views import defaults
from django.views.csrf import csrf_failure

urlpatterns = [
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),
    # Django's own error views: they render demo/templates/ as on a site with DEBUG off.
    path("preview/403/", defaults.permission_denied, {"exception": PermissionDenied()}, name="preview_403"),
    path("preview/403-csrf/", csrf_failure, name="preview_403_csrf"),
    path("preview/404/", defaults.page_not_found, {"exception": Http404()}, name="preview_404"),
    path("preview/500/", defaults.server_error, name="preview_500"),
]
