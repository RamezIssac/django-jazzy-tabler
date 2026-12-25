import copy
import itertools
import json
import logging
import urllib.parse
from typing import Any, Callable, Dict, List, Optional, Union

from django.conf import settings
from django.contrib.admin import ListFilter
from django.contrib.admin.helpers import AdminForm, Fieldset, InlineAdminFormSet
from django.contrib.admin.models import LogEntry
from django.contrib.admin.sites import all_sites
from django.contrib.admin.views.main import PAGE_VAR, ChangeList
from django.contrib.auth import get_user_model
from django.contrib.auth.context_processors import PermWrapper
from django.contrib.auth.models import AbstractUser
from django.core.handlers.wsgi import WSGIRequest
from django.db.models.base import ModelBase
from django.http import HttpRequest
from django.template import Context, Library
from django.template.defaultfilters import capfirst
from django.template.loader import get_template
from django.templatetags.static import static
from django.utils.html import escape
from django.utils.safestring import SafeText, mark_safe
from django.utils.text import get_text_list, slugify
from django.utils.translation import gettext

from .. import version
from ..settings import CHANGEFORM_TEMPLATES, get_settings, get_ui_tweaks
from ..utils import (
    get_admin_url,
    get_filter_id,
    get_installed_apps,
    has_fieldsets_check,
    make_menu,
    order_with_respect_to,
)

User = get_user_model()
register = Library()
logger = logging.getLogger(__name__)


def _side_menu_items_for_app(
    app: dict[str, Any],
    app_label: str,
    app_custom_links: list[dict[str, Any]],
    options: dict[str, Any],
    ordering: list[str],
) -> list[dict[str, Any]]:
    menu_items: list[dict[str, Any]] = []
    for model in app.get("models", []):
        model_str = "{}.{}".format(app_label, model["object_name"]).lower()
        if model_str in options.get("hide_models", []):
            continue
        model["url"] = model["admin_url"]
        model["model_str"] = model_str
        model["icon"] = options["icons"].get(model_str, options["default_icon_children"])
        model["verbose_name"] = model["model"]._meta.verbose_name
        menu_items.append(model)

    menu_items.extend(app_custom_links)
    custom_link_names = [x.get("name", "").lower() for x in app_custom_links]
    model_ordering = [
        x for x in ordering if x.lower().startswith("{}.".format(app_label)) or x.lower() in custom_link_names
    ]
    if model_ordering:
        menu_items = order_with_respect_to(
            menu_items,
            model_ordering,
            getter=lambda x: x.get("model_str", x.get("name", "").lower()),
        )
    return menu_items


def group_by_sidebar_sections(menu: list[dict[str, Any]], sections: dict[Any, list[str]]) -> list[dict[str, Any]]:
    """Order the menu by `sidebar_sections`: each heading lands on the first app of its group, the rest follow."""
    position = {
        label.lower(): (heading, index)
        for heading, labels in sections.items()
        for index, label in enumerate(labels)
    }
    grouped: dict[Any, list[dict[str, Any]]] = {heading: [] for heading in sections}
    rest = []
    for app in menu:
        heading, _ = position.get(app["app_label"].lower(), (None, None))
        (rest if heading is None else grouped[heading]).append(app)
    ordered = []
    for heading, apps in grouped.items():
        apps.sort(key=lambda app: position[app["app_label"].lower()][1])
        if apps:
            apps[0]["section"] = heading
        ordered.extend(apps)
    if ordered and rest:
        rest[0]["after_sections"] = True
    return ordered + rest


@register.simple_tag(takes_context=True)
def get_side_menu(context: Context, using: str = "available_apps", sections: bool = True) -> List[Dict[str, Any]]:
    """The sidebar's apps and models; with `sections`, grouped by `sidebar_sections`."""
    user = context.get("user")
    if not user:
        return []

    options = get_settings()
    ordering = [x.lower() for x in options.get("order_with_respect_to", [])]
    installed_apps = get_installed_apps()
    available_apps: list[dict[str, Any]] = copy.deepcopy(context.get(using, []))

    for app_label in options.get("custom_links", {}):
        if app_label.lower() not in installed_apps:
            available_apps.append(
                {"name": app_label, "app_label": app_label, "app_url": "#", "has_module_perms": True, "models": []}
            )

    custom_links = {
        app_name: make_menu(user, links, options, allow_appmenus=False, request=context.get("request"))
        for app_name, links in options.get("custom_links", {}).items()
    }

    menu: list[dict[str, Any]] = []
    for app in available_apps:
        app_label = app["app_label"]
        if app_label in options["hide_apps"]:
            continue
        app_custom_links = custom_links.get(app_label, [])
        app["icon"] = options["icons"].get(app_label, options["default_icon_parents"])
        menu_items = _side_menu_items_for_app(app, app_label, app_custom_links, options, ordering)
        if menu_items:
            app["models"] = menu_items
            menu.append(app)

    if ordering:
        apps_order = [x for x in ordering if "." not in x]
        menu = order_with_respect_to(menu, apps_order, getter=lambda x: x["app_label"].lower())

    if sections and options["sidebar_sections"]:
        menu = group_by_sidebar_sections(menu, options["sidebar_sections"])
    return menu


@register.simple_tag(takes_context=True)
def get_top_menu(context: Context, user: AbstractUser, admin_site: str = "admin") -> List[Dict[str, Any]]:
    """The top menu items from `topmenu_links`."""
    options = get_settings()
    return make_menu(
        user,
        options.get("topmenu_links", []),
        options,
        allow_appmenus=True,
        admin_site=admin_site,
        request=context.get("request"),
    )


@register.simple_tag(takes_context=True)
def get_user_menu(context: Context, user: AbstractUser, admin_site: str = "admin") -> List[Dict[str, Any]]:
    """The user menu items from `usermenu_links`."""
    options = get_settings()
    return make_menu(
        user,
        options.get("usermenu_links", []),
        options,
        allow_appmenus=False,
        admin_site=admin_site,
        request=context.get("request"),
    )


@register.simple_tag
def get_jazzy_settings(request: WSGIRequest) -> Dict[str, Any]:
    """Return the jazzy settings, branding defaults taken from the AdminSite serving `request`."""
    settings = get_settings()
    # Admin views set current_app to the serving site's name; other pages fall back to the default site.
    sites = {x.name: x for x in all_sites}
    admin_site = sites.get(getattr(request, "current_app", None)) or sites.get("admin")
    if not settings["site_title"]:
        settings["site_title"] = getattr(admin_site, "site_title", None)
    if not settings["site_header"]:
        settings["site_header"] = getattr(admin_site, "site_header", None)
    if not settings["site_brand"]:
        settings["site_brand"] = getattr(admin_site, "site_header", None)
    return settings


@register.simple_tag
def get_jazzy_ui_tweaks() -> Dict[str, Any]:
    return get_ui_tweaks()


@register.simple_tag
def get_jazzy_version() -> str:
    return str(version)


@register.simple_tag
def get_user_avatar(user: AbstractUser) -> str:
    no_avatar = ""
    options = get_settings()
    avatar_field_name: Optional[Union[str, Callable[..., str]]] = options.get("user_avatar")

    if not avatar_field_name:
        return no_avatar

    if callable(avatar_field_name):
        return str(avatar_field_name(user))

    avatar_field = getattr(user, avatar_field_name, None)
    if avatar_field is not None:
        if not avatar_field:
            return no_avatar
        if isinstance(avatar_field, str):
            return avatar_field
        if hasattr(avatar_field, "url"):
            return str(avatar_field.url)
        if callable(avatar_field):
            return str(avatar_field())

    logger.warning("Avatar field must be an ImageField/URLField on the user model, or a callable")
    return no_avatar


@register.simple_tag
def jazzy_paginator_number(change_list: ChangeList, i: Union[int, str]) -> SafeText:
    html_str = ""
    start = i == 1
    end = i == change_list.paginator.num_pages
    spacer = i in (".", "…")
    current_page = i == change_list.page_num

    if start:
        link = change_list.get_query_string({PAGE_VAR: change_list.page_num - 1}) if change_list.page_num > 1 else "#"
        html_str += """
        <li class="page-item previous {disabled}">
            <a class="page-link" href="{link}" tabindex="0">&laquo;</a>
        </li>
        """.format(link=link, disabled="disabled" if link == "#" else "")

    if current_page:
        html_str += """
        <li class="page-item active">
            <a class="page-link" href="javascript:void(0);" tabindex="0">{num}</a>
        </li>
        """.format(num=i)
    elif spacer:
        html_str += """
        <li class="page-item disabled">
            <a class="page-link" href="javascript:void(0);" tabindex="0">&hellip;</a>
        </li>
        """
    else:
        query_string = change_list.get_query_string({PAGE_VAR: i})
        html_str += """
        <li class="page-item">
            <a href="{query_string}" class="page-link" tabindex="0">{num}</a>
        </li>
        """.format(num=i, query_string=query_string)

    if end:
        link = change_list.get_query_string({PAGE_VAR: change_list.page_num + 1}) if change_list.page_num < i else "#"
        html_str += """
        <li class="page-item next {disabled}">
            <a class="page-link" href="{link}" tabindex="0">&raquo;</a>
        </li>
        """.format(link=link, disabled="disabled" if link == "#" else "")

    return mark_safe(html_str)


@register.simple_tag
def admin_extra_filters(cl: ChangeList) -> Dict[str, Any]:
    used_parameters = list(itertools.chain(*(s.used_parameters.keys() for s in cl.filter_specs)))
    return {k: v for k, v in cl.params.items() if k not in used_parameters}


@register.simple_tag
def jazzy_list_filter(cl: ChangeList, spec: ListFilter) -> SafeText:
    tpl = get_template(spec.template)
    choices = list(spec.choices(cl))
    field_key = get_filter_id(spec)
    matched_key = field_key

    for choice in choices:
        qs = choice.get("query_string")
        if not qs:
            continue
        value = ""
        matches = {}
        query_parts = urllib.parse.parse_qs(qs[1:])
        for key in query_parts.keys():
            if key == field_key:
                value = query_parts[key][0]
                matched_key = key
            elif key.startswith(field_key + "__") or "__" + field_key + "__" in key:
                value = query_parts[key][0]
                matched_key = key
            if value:
                matches[matched_key] = value
        i = 0
        for key, value in matches.items():
            if i == 0:
                choice["name"] = key
                choice["value"] = value
            i += 1

    return tpl.render(
        {"field_name": field_key, "title": getattr(spec, "title", None) or "", "choices": choices, "spec": spec}
    )


@register.simple_tag
def jazzy_admin_url(value: Union[str, ModelBase], admin_site: str = "admin") -> str:
    return str(get_admin_url(value, admin_site=admin_site))


@register.filter
def has_jazzy_setting(settings: Dict[str, Any], key: str) -> bool:
    return key in settings and settings[key] is not None


@register.filter
def has_fieldsets(adminform: AdminForm) -> bool:
    return has_fieldsets_check(adminform)


@register.simple_tag
def get_sections(
    admin_form: AdminForm, inline_admin_formsets: List[InlineAdminFormSet]
) -> List[Union[Fieldset, InlineAdminFormSet]]:
    fieldsets = list(admin_form)
    for fieldset in inline_admin_formsets:
        fieldset.name = capfirst(fieldset.opts.verbose_name_plural)
        fieldset.is_inline = True
        fieldsets.append(fieldset)

    if hasattr(admin_form.model_admin, "jazzy_section_order"):
        fieldsets = order_with_respect_to(
            fieldsets, admin_form.model_admin.jazzy_section_order, getter=lambda x: x.name
        )

    return fieldsets


@register.filter
def remove_lang(url: str, language_code: str) -> str:
    """Strip a leading `/<language_code>/` from `url`, keeping the rest of the path intact."""
    prefix = f"/{language_code}/"
    return url[len(prefix) - 1 :] if url.startswith(prefix) else url


@register.filter
def debug(value: Any) -> Any:
    return type(value)


@register.filter
def as_json(value: Union[List[Any], Dict[str, Any]]) -> str:
    return json.dumps(value)


@register.simple_tag
def get_changeform_template(adminform: AdminForm) -> str:
    options = get_settings()
    has_fieldsets = has_fieldsets_check(adminform)
    inlines = adminform.model_admin.inlines
    has_inlines = inlines and len(inlines) > 0
    model = adminform.model_admin.model
    model_name = "{}.{}".format(model._meta.app_label, model._meta.model_name).lower()

    changeform_format = options.get("changeform_format", "")
    if model_name in options.get("changeform_format_overrides", {}):
        changeform_format = options["changeform_format_overrides"][model_name]

    if not has_fieldsets and not has_inlines:
        return CHANGEFORM_TEMPLATES["single"]

    if not changeform_format or changeform_format not in CHANGEFORM_TEMPLATES.keys():
        return CHANGEFORM_TEMPLATES["horizontal_tabs"]

    return CHANGEFORM_TEMPLATES[changeform_format]


@register.simple_tag
def sidebar_status(request: HttpRequest) -> str:
    if request.COOKIES.get("jazzy_menu", "") == "closed":
        return "sidebar-collapsed"
    return ""


@register.filter
def can_view_self(perms: PermWrapper) -> bool:
    view_perm = "view_{}".format(User._meta.model_name)
    return bool(perms[User._meta.app_label][view_perm])


@register.simple_tag
def header_class(header: Dict[str, Any], forloop: Dict[str, Any]) -> str:
    classes = []
    sorted, asc, desc = (
        header.get("sorted"),
        header.get("ascending"),
        header.get("descending"),
    )

    is_checkbox_column_conditions = (
        forloop["counter0"] == 0,
        header.get("class_attrib") == ' class="action-checkbox-column"',
    )
    if all(is_checkbox_column_conditions):
        classes.append("djn-checkbox-select-all")

    if not header["sortable"]:
        return " ".join(classes)

    if sorted and asc:
        classes.append("sorting_asc")
    elif sorted and desc:
        classes.append("sorting_desc")
    else:
        classes.append("sorting")

    return " ".join(classes)


@register.filter
def app_is_installed(app: str) -> bool:
    return app in settings.INSTALLED_APPS


@register.simple_tag
def action_message_to_list(action: LogEntry) -> List[Dict[str, Any]]:
    messages: List[Dict[str, Any]] = []

    def added(x: str) -> Dict[str, Any]:
        return {"msg": x, "icon": "plus-circle", "colour": "success"}

    def changed(x: str) -> Dict[str, Any]:
        return {"msg": x, "icon": "edit", "colour": "blue"}

    def deleted(x: str) -> Dict[str, Any]:
        return {"msg": x, "icon": "trash", "colour": "danger"}

    if action.change_message and action.change_message[0] == "[":
        try:
            change_message = json.loads(action.change_message)
        except json.JSONDecodeError:
            return [action.change_message]

        for sub_message in change_message:
            if "added" in sub_message:
                if sub_message["added"]:
                    sub_message["added"]["name"] = gettext(sub_message["added"]["name"])
                    messages.append(added(gettext("Added {name} \u201c{object}\u201d.").format(**sub_message["added"])))
                else:
                    messages.append(added(gettext("Added.")))
            elif "changed" in sub_message:
                sub_message["changed"]["fields"] = get_text_list(
                    [gettext(field_name) for field_name in sub_message["changed"]["fields"]],
                    gettext("and"),
                )
                if "name" in sub_message["changed"]:
                    sub_message["changed"]["name"] = gettext(sub_message["changed"]["name"])
                    messages.append(changed(gettext("Changed {fields}.").format(**sub_message["changed"])))
                else:
                    messages.append(changed(gettext("Changed {fields}.").format(**sub_message["changed"])))
            elif "deleted" in sub_message:
                sub_message["deleted"]["name"] = gettext(sub_message["deleted"]["name"])
                messages.append(deleted(gettext("Deleted {name} \u201c{object}\u201d.").format(**sub_message["deleted"])))

    return messages if len(messages) else [changed(gettext(action.change_message))]


@register.filter
def style_bold_first_word(message: str) -> SafeText:
    message_words = escape(message).split()
    if not len(message_words):
        return ""
    message_words[0] = "<strong>{}</strong>".format(message_words[0])
    message = " ".join(list(message_words))
    return mark_safe(message)


@register.filter
def unicode_slugify(message: str) -> str:
    return str(slugify(message, allow_unicode=True))


@register.filter
def str_replace(value: str, arg: str) -> str:
    """Replace substring. Usage: {{ value|str_replace:"old|new" }}"""
    try:
        old, new = arg.split("|", 1)
        return value.replace(old, new)
    except (ValueError, AttributeError):
        return value


@register.simple_tag
def get_jazzy_setting(key: str) -> Any:
    """Read a single setting value. Safe to call from widget templates (no request needed)."""
    return get_settings().get(key)
