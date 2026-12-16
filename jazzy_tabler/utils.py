import dataclasses
import logging
from typing import Any, Callable, Dict, List, Optional, Set, TypeVar, Union
from urllib.parse import urlencode

from django.apps import apps
from django.contrib.admin import ListFilter
from django.contrib.admin.helpers import AdminForm
from django.contrib.auth.models import AbstractUser
from django.db.models.base import Model, ModelBase
from django.db.models.options import Options
from django.http import HttpRequest
from django.utils.translation import gettext

from jazzy_tabler.compat import NoReverseMatch, reverse

logger = logging.getLogger(__name__)
T = TypeVar("T")


def order_with_respect_to(original: List[T], reference: List[Any], getter: Callable[[T], Any] = lambda x: x) -> List[T]:
    ranking = []
    max_num = len(original)
    for item in original:
        try:
            pos = reference.index(getter(item))
        except ValueError:
            pos = max_num
        ranking.append(pos)
    return [y for x, y in sorted(zip(ranking, original), key=lambda x: x[0])]


def get_admin_url(instance: Any, admin_site: str = "admin", from_app: bool = False, **kwargs: str) -> str:
    url = "#"
    try:
        if isinstance(instance, str):
            app_label, model_name = instance.split(".")
            model_name = model_name.lower()
            url = reverse(
                "admin:{app_label}_{model_name}_changelist".format(app_label=app_label, model_name=model_name),
                current_app=admin_site,
            )
        elif instance.__class__ == ModelBase:
            app_label, model_name = instance._meta.app_label, instance._meta.model_name
            url = reverse(
                "admin:{app_label}_{model_name}_changelist".format(app_label=app_label, model_name=model_name),
                current_app=admin_site,
            )
        elif instance.__class__.__class__ == ModelBase and isinstance(instance, instance.__class__):
            app_label, model_name = instance._meta.app_label, instance._meta.model_name
            url = reverse(
                "admin:{app_label}_{model_name}_change".format(app_label=app_label, model_name=model_name),
                args=(instance.pk,),
                current_app=admin_site,
            )
    except (NoReverseMatch, ValueError):
        if not from_app:
            logger.warning(gettext("Could not reverse url from {instance}".format(instance=instance)))

    if kwargs:
        url += "?{params}".format(params=urlencode(kwargs))
    return str(url)


def get_filter_id(spec: ListFilter) -> str:
    return str(getattr(spec, "field_path", getattr(spec, "parameter_name", spec.title)))


def get_custom_url(url: str, admin_site: str = "admin") -> str:
    if not url:
        logger.warning("No url supplied in custom link")
        return "#"
    if "/" in url:
        return url
    try:
        resolved = reverse(url.lower(), current_app=admin_site)
        return str(resolved)
    except NoReverseMatch:
        logger.warning("Couldnt reverse {url}".format(url=url))
        return "#" + url


def get_model_meta(model_str: str) -> Union[None, Options]:
    try:
        app, model = model_str.split(".")
        model_klass: Model = apps.get_registered_model(app, model)
        return model_klass._meta
    except (ValueError, LookupError):
        return None


def get_app_admin_urls(app: str, admin_site: str = "admin") -> List[Dict[str, Any]]:
    if app not in apps.app_configs:
        logger.warning("{app} not found when generating links".format(app=app))
        return []

    models = []
    for model in apps.app_configs[app].get_models():
        url = get_admin_url(model, admin_site=admin_site, from_app=True)
        if url == "#":
            continue
        models.append(
            {
                "url": url,
                "model": "{app}.{model}".format(app=model._meta.app_label, model=model._meta.model_name),
                "name": model._meta.verbose_name_plural.title(),
            }
        )
    return models


def set_fields(value: Any) -> Any:
    """A dataclass instance (jazzmin 4 `Settings` or menu entry) as a dict of the fields set away from their defaults.

    Any other value is returned as it is.
    """
    if not dataclasses.is_dataclass(value) or isinstance(value, type):
        return value
    fields = {}
    for field in dataclasses.fields(value):
        default = field.default if field.default_factory is dataclasses.MISSING else field.default_factory()
        if getattr(value, field.name) != default:
            fields[field.name] = getattr(value, field.name)
    return fields


def get_view_permissions(user: AbstractUser) -> Set[str]:
    perms = user.get_all_permissions()
    lower_perms = []
    for perm in perms:
        app, perm_codename = perm.split(".")
        lower_perms.append("{app}.{perm_codename}".format(app=app, perm_codename=perm_codename.lower()))
    return {x.replace("view_", "") for x in lower_perms if "view" in x or "change" in x}


def visible_links(user: AbstractUser, links: Any, request: Optional[HttpRequest]) -> List[Dict[str, Any]]:
    """`links` (dicts or jazzmin 4 entries, or a function of the request returning them) as dicts the user may see.

    A link shows when the user has all its `permissions` and its `is_visible(request)`, if set, is true.
    """
    if callable(links):
        links = links(request) if request is not None else []
    return [
        link
        for link in map(set_fields, links)
        if all(user.has_perm(perm) for perm in link.get("permissions", []))
        and (not link.get("is_visible") or (request is not None and link["is_visible"](request)))
    ]


def make_menu(
    user: AbstractUser,
    links: List[Dict[str, Any]],
    options: Dict[str, Any],
    *,
    allow_appmenus: bool = True,
    admin_site: str = "admin",
    request: Optional[HttpRequest] = None,
) -> List[Dict[str, Any]]:
    """The menu items for the `links` the user may see, see `visible_links`."""
    if not user:
        return []

    model_permissions = get_view_permissions(user)
    menu = []
    for link in visible_links(user, links, request):
        if "url" in link:
            menu.append(
                {
                    "name": link.get("name", "unspecified"),
                    "url": get_custom_url(link["url"], admin_site=admin_site),
                    "children": None,
                    "new_window": link.get("new_window", False),
                    "icon": link.get("icon", options["default_icon_children"]),
                }
            )
        elif "model" in link:
            if link["model"].lower() not in model_permissions:
                continue
            _meta = get_model_meta(link["model"])
            name = _meta.verbose_name_plural.title() if _meta else link["model"]
            menu.append(
                {
                    "name": name,
                    "url": get_admin_url(link["model"], admin_site=admin_site),
                    "children": [],
                    "new_window": link.get("new_window", False),
                    "icon": options["icons"].get(link["model"], options["default_icon_children"]),
                }
            )
        elif "app" in link and allow_appmenus:
            children = [
                {"name": child.get("verbose_name", child["name"]), "url": child["url"], "children": None}
                for child in get_app_admin_urls(link["app"], admin_site=admin_site)
                if child["model"] in model_permissions
            ]
            if len(children) == 0:
                continue
            menu.append(
                {
                    "name": getattr(apps.app_configs[link["app"]], "verbose_name", link["app"]).title(),
                    "url": "#",
                    "children": children,
                    "icon": options["icons"].get(link["app"], options["default_icon_children"]),
                }
            )
    return menu


def has_fieldsets_check(adminform: AdminForm) -> bool:
    fieldsets = adminform.fieldsets
    if not fieldsets or (len(fieldsets) == 1 and fieldsets[0][0] is None):
        return False
    return True


def attr(**kwargs: Any) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        for key, value in kwargs.items():
            setattr(func, key, value)
        return func
    return decorator


def get_installed_apps() -> List[str]:
    return [app_config.label for app_config in apps.get_app_configs()]
