import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "demo-insecure-key-not-for-production"
DEBUG = True
ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "jazzy_tabler",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "demo.blog",
]

MIDDLEWARE = [
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
]

ROOT_URLCONF = "demo.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # 403.html, 403_csrf.html, 404.html and 500.html, each one line that extends the theme's page.
        "DIRS": [BASE_DIR / "demo" / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        # DEMO_DATABASE lets the screenshot matrix run against a throwaway DB.
        "NAME": os.environ.get("DEMO_DATABASE", BASE_DIR / "demo.sqlite3"),
        "TEST": {"NAME": ":memory:"},
    }
}


STATIC_URL = "/static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True
TIME_ZONE = "UTC"
LANGUAGE_CODE = "en"
LANGUAGES = [("en", "English"), ("ar", "Arabic")]

JAZZY_SETTINGS = {
    "site_title": "Demo Admin",
    "site_header": "Jazzy Demo",
    "site_brand": "Jazzy Demo",
    "search_model": "blog.post",
    "changeform_show_buttons_below": True,
    "language_chooser": True,
    "icons": {
        "blog": "fas fa-newspaper",
        "blog.post": "fas fa-file-alt",
        "blog.category": "fas fa-folder-open",
        "blog.tag": "fas fa-tags",
        "blog.author": "fas fa-user-edit",
        "blog.comment": "fas fa-comments",
        "blog.sponsorship": "fas fa-handshake",
    },
    "topmenu_links": [
        {"name": "404 Preview", "url": "preview_404", "icon": "fas fa-exclamation-triangle"},
        {"name": "500 Preview", "url": "preview_500", "icon": "fas fa-bug"},
    ],
}

# Screenshot matrix variant: DEMO_CHANGEFORM_FORMAT=single captures the stacked layout.
_changeform_format = os.environ.get("DEMO_CHANGEFORM_FORMAT")
if _changeform_format:
    JAZZY_SETTINGS["changeform_format"] = _changeform_format

# Browser-test variant: DEMO_SETTINGS='{"sidebar_add_links": true}' (JSON) is merged into the settings.
JAZZY_SETTINGS.update(json.loads(os.environ.get("DEMO_SETTINGS", "{}")))

JAZZY_UI_TWEAKS = {"skin_chooser": True}

# Screenshot and review variant: DEMO_SKIN=<name> boots the demo with that skin as the configured default.
if os.environ.get("DEMO_SKIN"):
    JAZZY_UI_TWEAKS["skin"] = os.environ["DEMO_SKIN"]

# Browser-test variant: DEMO_UI_TWEAKS='{"navbar_fixed": false}' (JSON) is merged into the tweaks.
JAZZY_UI_TWEAKS.update(json.loads(os.environ.get("DEMO_UI_TWEAKS", "{}")))
