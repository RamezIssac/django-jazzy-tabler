"""The demo URLconf plus one view that fails, for the 500 page."""

from django.urls import path

from demo.urls import urlpatterns as demo_urlpatterns


def fault(request):
    """Fail with an unhandled error."""
    raise RuntimeError("fault")


urlpatterns = [*demo_urlpatterns, path("fault/", fault)]
