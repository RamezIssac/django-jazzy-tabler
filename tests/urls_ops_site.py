"""URLconf with a second AdminSite ("ops") mounted beside the default one."""

from django.contrib import admin
from django.urls import path

from demo.blog.models import Post

ops_site = admin.AdminSite(name="ops")
ops_site.site_header = "Ops Console"
ops_site.site_title = "Ops Portal"
ops_site.register(Post)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("ops/", ops_site.urls),
]
