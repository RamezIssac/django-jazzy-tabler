# django-jazzy-tabler

A drop-in Django admin theme based on [Tabler](https://tabler.io) (Bootstrap 5), inspired by [django-jazzmin](https://github.com/farridav/django-jazzmin).

Two lines in your settings and the stock admin gets a clean, modern skin — with first-class **light and dark mode**:

```python
INSTALLED_APPS = [
    "jazzy_tabler",
    "django.contrib.admin",
    # ...
]
```

No build step, no Node, no npm — everything ships as static files inside the wheel.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/RamezIssac/django-jazzy-tabler/main/docs/screenshots/dashboard-dark.png">
  <img alt="django-jazzy-tabler dashboard" src="https://raw.githubusercontent.com/RamezIssac/django-jazzy-tabler/main/docs/screenshots/dashboard-light.png">
</picture>

> **Status:** alpha. The configuration surface is stable enough to use; templates may still shift between minor versions.

## Highlights

- **Drop-in.** Templates resolve ahead of `django.contrib.admin` — your `ModelAdmin`s stay untouched.
- **Light + dark, everywhere.** Every screen is themed through Tabler CSS variables — select2 dropdowns, autocomplete fields and the little FK add/change/view/delete icons included.
- **Changeform layouts.** `single`, `horizontal_tabs`, `vertical_tabs`, `carousel`, `collapsible` — globally or per model.
- **Skins.** Ten CSS-only skins named after chords and scales (`sus4`, `tritone`, `blue-note`, ...), set with `JAZZY_UI_TWEAKS["skin"]`, optionally switchable by each user from a palette menu. See [Skins](https://github.com/RamezIssac/django-jazzy-tabler/blob/main/docs/settings.md#skins).
- **Familiar configuration.** One optional `JAZZY_SETTINGS` dict; if you're coming from jazzmin, your `JAZZMIN_SETTINGS` is read as a fallback.
- **Tested against what you see.** The repo runs a URL-coverage suite (every admin page must render) plus an opt-in Playwright screenshot matrix over the whole admin, in both theme modes.

| Changelist | Change form |
|---|---|
| ![changelist, light](https://raw.githubusercontent.com/RamezIssac/django-jazzy-tabler/main/docs/screenshots/changelist-light.png) | ![change form, light](https://raw.githubusercontent.com/RamezIssac/django-jazzy-tabler/main/docs/screenshots/changeform-light.png) |
| ![changelist, dark](https://raw.githubusercontent.com/RamezIssac/django-jazzy-tabler/main/docs/screenshots/changelist-dark.png) | ![change form, dark](https://raw.githubusercontent.com/RamezIssac/django-jazzy-tabler/main/docs/screenshots/changeform-dark.png) |

## Quickstart

```bash
pip install django-jazzy-tabler   # or: uv add django-jazzy-tabler
```

then the `INSTALLED_APPS` snippet above — that's it, visit `/admin/`. Everything below is optional:

```python
# settings.py — all keys optional, all with sane defaults
JAZZY_SETTINGS = {
    "site_title": "Jazzy dashboard",
    "site_header": "Jazzy dashboard",
    "site_brand": "Jazzy dashboard",
    "welcome_sign": "Welcome back",
    "search_model": "blog.Post",
    "icons": {
        "auth": "fas fa-users-cog",
        "auth.user": "fas fa-user",
        "blog.post": "fas fa-newspaper",
    },
    "changeform_format": "horizontal_tabs",
    "sidebar_add_links": False,      # a plus beside each sidebar model opens its add form
    "sidebar_sections": {},          # headed groups: {"Administrator": ["auth"]}
}

JAZZY_UI_TWEAKS = {
    "navbar": "light",
    "sidebar": "dark",
    "default_theme_mode": "light",   # light | dark | auto
    "theme_chooser": False,          # menu: light, dark or follow the system
    "accent_color": "primary",       # any Tabler color name
    "skin": None,                    # or a skin name such as "sus4"
    "skin_chooser": False,           # palette menu to switch skins per user
}
```

📖 **Full settings reference — every honored key, the jazzmin fallback rules, menu/icon structures, changeform formats, copy-pasteable examples:**
[docs/settings.md](https://github.com/RamezIssac/django-jazzy-tabler/blob/main/docs/settings.md)

## Extending the top navbar

Apps can inject extra items into the top navbar (documentation links, status
badges, environment banners, ...) without copying `admin/base.html`:

- **Override the include** — ship `jazzy_tabler/includes/navbar_extra.html` in
  an app listed **before** `"jazzy_tabler"` in `INSTALLED_APPS`. The include is
  empty by default and renders in both the desktop top navbar and the mobile
  (`d-lg-none`) navbar.
- **Or extend the block** — extend `admin/base.html` and override
  `{% block navbar_extra %}` (keep `{% include "jazzy_tabler/includes/navbar_extra.html" %}`
  inside it if the mobile navbar should keep rendering the include).

Use Tabler navbar markup, e.g. `<div class="nav-item d-none d-md-flex me-3"><a class="btn btn-ghost-secondary" href="...">…</a></div>`;
spacing utilities like `me-3` are RTL-safe. See the comments in
`jazzy_tabler/templates/jazzy_tabler/includes/navbar_extra.html`.

## Extending the side menu and the page title

`admin/base.html` has two empty blocks for a site's own `admin/base_site.html`:

- `{% block sidebar_menu_start %}`: the first entries of the side menu, above Dashboard. Use the menu's own
  markup, `<li class="nav-item">` or `<li class="nav-item dropdown">` with a `.dropdown-menu`.
- `{% block page_title_after %}`: beside the page title, after its `<h2>` and outside it, on every page with a
  title. A page template that replaces `{% block content_title %}` keeps it.

## Extending the login form

`admin/login.html` has an empty `{% block login_extra %}` above the submit button, for hints or a captcha
widget. Extend `admin/login.html` and point `admin.site.login_template` at your template.

## Customizing the language chooser

The language dropdown renders from `jazzy_tabler/includes/language_chooser.html` on the login page and, with
`language_chooser` on, in both admin headers. It shows on a site with `set_language` in its URLconf and two or
more `LANGUAGES`.

- **Restyle it**: target the `.jazzy-language-chooser` class from your `custom_css` stylesheet.
- **Replace or remove it**: ship your own `jazzy_tabler/includes/language_chooser.html` in a `TEMPLATES`
  `DIRS` folder or in an app listed before `"jazzy_tabler"` in `INSTALLED_APPS`. An empty file removes it.
  `request.resolver_match.url_name` is `"login"` on the login page, for markup that differs there.

## Error pages

The theme ships four pages without sidebar or navbar: the site's name, the code, a heading and a link home.

| Template | Django shows it when | Heading | Sentence |
|---|---|---|---|
| `admin/403.html` | a view raises `PermissionDenied` | Forbidden | none |
| `admin/403_csrf.html` | a form arrives without a valid CSRF token (an expired form) | Forbidden | CSRF verification failed. Request aborted. |
| `admin/404.html` | no page answers the address | Page not found | We’re sorry, but the requested page could not be found. |
| `admin/500.html` | a view fails with an unhandled error | Server error | none |

The texts are messages of Django's own catalogs, in every language Django ships; Arabic and Hebrew pages read
right to left. The site's name is `site_header`, the tab reads `site_title` and its icon is `site_icon`.

Django reads `403.html`, `403_csrf.html`, `404.html` and `500.html` at the root of the templates. The theme puts
nothing there: a site that uses the theme for its admin only keeps its own public error pages. Switch a page on
with a one-line file of that name in a `TEMPLATES` `DIRS` folder:

| File | Its one line |
|---|---|
| `403.html` | `{% extends "admin/403.html" %}` |
| `403_csrf.html` | `{% extends "admin/403_csrf.html" %}` |
| `404.html` | `{% extends "admin/404.html" %}` |
| `500.html` | `{% extends "admin/500.html" %}` |

The home link goes to `admin:index`, or to `/` on a project without that name. Point it elsewhere through the
`home_url` block:

```django
{% extends "admin/404.html" %}
{% block home_url %}{% url "shop:index" %}{% endblock %}
```

The other blocks are `title`, `code`, `heading` and `message`; the layout is `jazzy_tabler/error.html`. With
`DEBUG = True` Django shows its own technical 404 and 500 pages.

- Note: keep an override of `500.html` to static text and the theme's settings, not the request or a query,
  because Django renders it with no request and no context.

## Link preview

A link to the admin pasted into a chat app shows the site's title and logo. `admin/base.html` and
`registration/base.html` (login, password reset) print the Open Graph tags from
`jazzy_tabler/includes/link_preview.html`; the app's crawler has no session and reads the login page.

| Tag | Value |
|---|---|
| `og:type` | `website` |
| `og:title` | `site_title` |
| `og:url` | the page's address, without its query string |
| `og:image` | the absolute address of the first of `login_logo`, `site_logo` and `site_icon` that is set; no tag without one |

Ship your own `jazzy_tabler/includes/link_preview.html` to change the tags; an empty file removes them.

- Note: point the logo setting at a PNG or JPEG, not an SVG, because most chat apps do not draw an SVG preview.

## Compatibility

- Python 3.10+, Django 4.2+ (developed against the latest Django).
- Works with `autocomplete_fields`, `raw_id_fields`, `filter_horizontal`/`filter_vertical`, stacked + tabular inlines, and Django 4.1+ popup/related-object flows.

## Develop

The repo ships a `demo/` project and a two-layer test suite.

```bash
uv sync
uv run pytest                                        # fast suite: every admin URL must render

# demo server with seeded data (DEMO_SKIN=<name> sets the default skin)
uv run python manage.py migrate --run-syncdb
uv run python manage.py seed_demo --with-superuser   # admin / admin (DEMO_ADMIN_PASSWORD to override)
uv run python manage.py runserver                    # browse http://127.0.0.1:8000/admin/

# opt-in browser pass: screenshot matrix over the admin, light + dark
uv sync --group screenshots
uv run playwright install chromium                   # once
JAZZY_SCREENSHOTS=1 uv run pytest tests/test_screenshots.py
# -> proofs/<run>/index.html — grouped 4-column grid with a lightbox gallery

# publish the matrix as a GitHub Pages site (no CI needed)
scripts/publish-matrix-site.sh                       # local preview at proofs/site-preview/
scripts/publish-matrix-site.sh --push                # push the gh-pages branch
# then enable Pages once: repo Settings -> Pages -> Source: gh-pages, / root
# -> https://<owner>.github.io/django-jazzy-tabler/
```

## Credits

- [**Tabler**](https://tabler.io) — the beautiful open-source dashboard UI kit this theme is built on. ⭐ [Star it](https://github.com/tabler/tabler), 💛 [sponsor it](https://github.com/sponsors/codecalm).
- [django-jazzmin](https://github.com/farridav/django-jazzmin) — the inspiration for the configuration surface.
- [AdminLTE](https://adminlte.io) — the dashboard kit behind jazzmin's look.

And if jazzy-tabler saved you time: ⭐ star this repo — it helps others find the theme.

## License

MIT
