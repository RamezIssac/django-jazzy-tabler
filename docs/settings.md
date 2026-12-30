# Settings protocol

django-jazzy-tabler is configured through two optional dicts in `settings.py`:

- **`JAZZY_SETTINGS`** — content & behavior (branding, menus, icons, changeform layout, …)
- **`JAZZY_UI_TWEAKS`** — look & feel (navbar/sidebar style, theme mode, accent color, button classes)

Everything is optional; every key has a default. `jazzy_tabler` must be listed **before** `django.contrib.admin` in `INSTALLED_APPS` so its templates win.

## Jazzmin compatibility & fallback

The settings surface is intentionally [django-jazzmin](https://github.com/farridav/django-jazzmin)-compatible:

- If `JAZZY_SETTINGS` is **not defined at all**, the theme reads **`JAZZMIN_SETTINGS`** as a fallback: you can flip between jazzmin and jazzy-tabler by swapping `INSTALLED_APPS` entries.
  Note: keep django-jazzmin installed (outside `INSTALLED_APPS`) while your settings import `jazzmin.settings` or `jazzmin.menu`, and not uninstalled, because those imports run when settings load.
- If `JAZZY_SETTINGS` **is** defined (even empty), it wins and `JAZZMIN_SETTINGS` is ignored.
- Keys set to `None` are dropped and the defaults apply. Unknown keys are harmless (ignored).
- Only the keys documented below are honored — jazzmin keys that make no sense for Tabler (e.g. AdminLTE skin classes) are silently ignored.

### jazzmin 4 typed settings

django-jazzmin 4 settings work in the fallback without jazzmin in `INSTALLED_APPS`:

- `JAZZMIN_SETTINGS = Settings(...)` is read like the dict form. Fields left at jazzmin's default take jazzy-tabler's default, e.g. `site_logo_classes="rounded-circle"` and `default_icon_children="far fa-circle"`.
- `Link`, `Model` and `App` entries work in `topmenu_links`, `usermenu_links` and `custom_links`, next to link dicts.
- `topmenu_links` and `usermenu_links` may be a function of the request returning a list of entries.
- `is_visible` (a function of the request) on an entry or a link dict hides the link when it returns `False`.

These jazzmin 4 settings are accepted and ignored: `side_menu`, `Group` entries, `dashboard_counts`, `show_theme_chooser`, `use_google_fonts_cdn` and all of `JAZZMIN_UI_TWEAKS` (a dict or a `UITweaks` instance).
Note: set the look in `JAZZY_UI_TWEAKS`, not `JAZZMIN_UI_TWEAKS`, because jazzy-tabler reads only its own tweaks.

## `JAZZY_SETTINGS` reference

### Branding

| Key | Default | Notes |
|---|---|---|
| `site_title` | admin site's `site_title` | Browser tab title suffix. |
| `site_header` | admin site's `site_header` | Heading on the login screen. |
| `site_brand` | `site_header` | Brand text next to the logo in the sidebar. |
| `site_logo` | `None` | Static-file path of the sidebar brand logo, e.g. `"app/img/logo.svg"`. |
| `site_logo_classes` | `""` | Extra CSS classes for the brand `<img>`. |
| `site_icon` | `site_logo` | Static-file path of the favicon (ideally 32×32). |
| `login_logo` | `site_logo` | Logo on the login screen. |
| `login_logo_dark` | `login_logo` | Login logo used when dark mode is active. |
| `welcome_sign` | `"Welcome"` | Heading text on the login screen. The default prints in the page's language. |
| `copyright` | `""` | Footer copyright holder. |

### Top navbar

| Key | Default | Notes |
|---|---|---|
| `search_model` | `None` | `"app.Model"` or a list of them. Renders a global search box in the navbar that submits to that model's changelist. Omit to hide the box. |
| `topmenu_links` | `[]` | List of link dicts (see [Menu links](#menu-links)). Rendered in the top navbar; `app` entries become dropdowns. |

Beyond settings, apps can add arbitrary items (docs links, badges, ...) to the
top navbar via the `{% block navbar_extra %}` / `jazzy_tabler/includes/navbar_extra.html`
extension point — see [Extending the top navbar](../README.md#extending-the-top-navbar).

### User menu (top right)

| Key | Default | Notes |
|---|---|---|
| `usermenu_links` | `[]` | List of link dicts appended to the account dropdown (after “Change password” / “Log out”). `app` entries are not supported here. |
| `user_avatar` | `None` | Field name on the user model (`ImageField`, `URLField` or `CharField`) or a callable receiving the user and returning a URL. Used for the avatar in the navbar/sidebar. |

### Sidebar

| Key | Default | Notes |
|---|---|---|
| `show_sidebar` | `True` | `False` removes the sidebar entirely (top navbar only). |
| `navigation_expanded` | `True` | Reserved (jazzmin compat; accepted but currently unused — collapse state is controlled per-user via the sidebar toggle cookie). |
| `hide_apps` | `[]` | App labels to hide from the sidebar, e.g. `["auth"]`. Accepts a single string too; case-insensitive. |
| `hide_models` | `[]` | Models to hide, as `"app.model"` (case-insensitive), e.g. `["auth.group"]`. |
| `order_with_respect_to` | `[]` | Reorder sidebar apps/models, e.g. `["blog", "blog.post", "auth"]`. Unlisted items keep their relative order. |
| `custom_links` | `{}` | Extra sidebar entries per app: `{"blog": [link, ...]}` (see [Menu links](#menu-links)). Custom apps not in `INSTALLED_APPS` get their own sidebar group. |
| `sidebar_sections` | `{}` | Headed groups in the sidebar: `{"Content": ["blog"], "Administrator": ["auth"]}`. Keys are the headings (plain or `gettext_lazy` strings), values list app labels (case-insensitive; a `custom_links` group counts as an app). Groups come first in the order given, their apps in the order listed; apps not named follow below a rule, in their usual order. A group with no app the user may see draws no heading. The dashboard keeps its order. |
| `sidebar_add_links` | `False` | bool: a plus at the end of each sidebar model entry opens its add form. It shows only for a user the model admin lets add (`has_add_permission`), is a separate link in the Tab order, and is named "Add post" for screen readers (Django's `Add %(name)s` text, translated). Custom links get none. |
| `icons` | auth defaults below | Icon per app or model: `{"auth": "fas fa-users-cog", "auth.user": "fas fa-user", "blog.post": "fas fa-newspaper"}`. Keys are lower-cased (`auth.user`, not `auth.User`). Any [FontAwesome Free](https://fontawesome.com/search?ic=free) class (`fas fa-*`) works. |
| `default_icon_parents` | `"fas fa-chevron-circle-right"` | Fallback icon for apps. |
| `default_icon_children` | `"fas fa-circle"` | Fallback icon for models. |

Default `icons`:

```python
{
    "auth": "fas fa-users-cog",
    "auth.user": "fas fa-user",
    "auth.group": "fas fa-users",
}
```

### Menu links

`topmenu_links`, `usermenu_links` and `custom_links` entries are dicts with **one of** `url` / `model` / `app`:

```python
{"name": "View site", "url": "/", "icon": "fas fa-globe", "new_window": True}
{"name": "Posts", "model": "blog.Post"}                                  # links to the changelist
{"name": "Blog", "app": "blog"}                                          # dropdown of the app's models (top menu only)
{"name": "Staff only", "url": "admin:index", "permissions": ["auth.add_user"]}
```

- `url` may be an absolute/relative URL **or a named URL** (reversed for you).
- `permissions` (list): the link renders only if the user has **all** of them.
- `icon` and `new_window` are optional.
- `is_visible` (optional): a function of the request; the link renders only when it returns `True`.
- `topmenu_links` and `usermenu_links` may also be a function of the request returning the list.

### Change form

| Key | Default | Notes |
|---|---|---|
| `changeform_format` | `"horizontal_tabs"` | How fieldsets/inlines are laid out. One of `"single"`, `"horizontal_tabs"`, `"vertical_tabs"`, `"carousel"`, `"collapsible"`. |
| `changeform_format_overrides` | `{}` | Per-model override: `{"auth.user": "collapsible", "blog.post": "single"}` (keys case-insensitive). |
| `changeform_show_buttons_below` | `True` | `True`: submit row in a card footer below the form. `False`: submit row in a sticky right-hand actions sidebar. |
| `related_modal_active` | `False` | Reserved: render related-object add/change popups as modals instead of pop-up windows. |
| `related_view_links_to_view` | `True` | The FK “view” icon opens the object's **view** page; `False` routes it to the change form (classic behavior). |
| `hide_number_spinners` | `True` | Hides the browser's up/down arrows on `<input type="number">`. |

### Extras

| Key | Default | Notes |
|---|---|---|
| `custom_css` | `None` | Static-file path of an extra stylesheet loaded after the theme's. |
| `custom_js` | `None` | Static-file path of an extra script loaded at the end of `<body>`. |
| `language_chooser` | `False` | Show the language dropdown in the navbar at every width. The login page shows it whatever this is set to. Both need `set_language` in your URLconf and two or more `LANGUAGES`. See [Customizing the language chooser](../README.md#customizing-the-language-chooser). |
| `show_ui_builder` | `False` | Reserved (jazzmin compat; no live UI builder is shipped). |

## `JAZZY_UI_TWEAKS` reference

| Key | Default | Allowed values |
|---|---|---|
| `navbar` | `"light"` | `"light"` / `"dark"` — top navbar style. |
| `navbar_fixed` | `"auto"` | `"auto"`: the top bar hides on scroll down and returns on scroll up. `True`: it stays at the top of the screen. `False`: it scrolls away with the page. See [Top bar modes](#top-bar-modes). On phones the top bar is the one with the menu button. Another value logs a warning and counts as `"auto"`. |
| `sidebar` | `"dark"` | `"light"` / `"dark"` — sidebar style. |
| `sidebar_fixed` | `True` | bool: from 992px wide the sidebar stays in place while the page scrolls; `False` scrolls it with the page. Narrower screens show the sidebar as a menu under the top bar. |
| `footer_fixed` | `False` | bool: the footer stays at the bottom of the screen, and the change form's action bar sits above it. |
| `default_theme_mode` | `"light"` | `"light"` / `"dark"` / `"auto"` (follows `prefers-color-scheme`, also when the system switches while the page is open). Users can always toggle; their choice is remembered in `localStorage`. |
| `theme_chooser` | `False` | bool: a menu with Light, Dark and Follow the system takes the place of the light/dark toggle. The visitor's pick is kept in `localStorage` (`jazzy-theme-mode`, the toggle's key) and applied before first paint; a light or dark pick made with the toggle stays. Until they pick, `default_theme_mode` applies. |
| `accent_color` | `"primary"` | Any Tabler color name: `"primary"`, `"azure"`, `"blue"`, `"indigo"`, `"purple"`, `"pink"`, `"red"`, `"orange"`, `"yellow"`, `"lime"`, `"green"`, `"teal"`, `"cyan"`. Colors the sidebar's active item. |
| `skin` | `None` | One of the [skin names](#skins), or `None` for stock Tabler. An unknown name logs a warning and falls back to stock. A skin sets its own sidebar, navbar and accent colours, so `navbar`, `sidebar` and `accent_color` have no visible effect while it is active. |
| `skin_chooser` | `False` | bool: a palette menu next to the dark-mode toggle lists "Stock" and every skin. The visitor's pick is kept in `localStorage` (`jazzy-skin`) and applied before first paint; until they pick, `skin` is the default. |
| `button_classes` | see below | Maps semantic actions to button CSS classes. Keys you leave out keep their default. The change form's Save, other save buttons and Delete keep the theme's look until you set `success`, `info` or `danger`. |

Default `button_classes`:

```python
{
    "primary": "btn-primary",
    "secondary": "btn-secondary",
    "info": "btn-info",
    "warning": "btn-warning",
    "danger": "btn-danger",
    "success": "btn-success",
}
```

### Top bar modes

| `navbar_fixed` | Desktop and phone |
|---|---|
| `"auto"` (default) | The bar hides while the reader scrolls down and returns on scroll up, at the top of the page, when the mouse reaches the upper 24px of the window and when keyboard focus enters it. It stays while one of its menus is open or the mouse is on it. The content keeps its place; with `prefers-reduced-motion` the bar moves without sliding. Anchor jumps stop below the bar. |
| `True` | The bar stays at the top of the screen. Anchor jumps stop below it. |
| `False` | The bar scrolls away with the page. A phone user finds the menu button at the start of the page. |

In `"auto"` mode `<html>` carries `jazzy-navbar-auto`, and `jazzy-navbar-away` while the bar is hidden: a skin's
own rules can follow the bar with `.jazzy-navbar-away`. The script reads `jazzy-navbar-auto` at every scroll, so a
skin may add or remove that class at run time, for example from a per-user choice.

A sticky element of your own, such as a table heading, follows the bar in every mode with `--jazzy-navbar-space`: the
height the bar covers at that moment, `3.5rem` or `0px`.

```css
.my-sheet thead th { position: sticky; top: var(--jazzy-navbar-space); }
```

Note: use `top: var(--jazzy-navbar-space)` and not `top: 0`, because the returning bar covers the first `3.5rem` of the
screen.

### Breadcrumb divider

The sign between breadcrumbs is `/` in both directions, set by `--tblr-breadcrumb-divider` on `:root` in
`main.css`. Set your own in `custom_css`:

```css
:root { --tblr-breadcrumb-divider: "›"; }
[dir="rtl"] { --tblr-breadcrumb-divider: "‹"; }
```

Note: give right-to-left pages their own sign for an arrow, not the left-to-right one, because the theme does not
mirror the divider.

### Skins

Each skin is one CSS file in `jazzy_tabler/static/jazzy_tabler/css/skins/<name>.css`, scoped to
`html[data-jazzy-skin="<name>"]` and loaded after the theme stylesheet and before `custom_css`. Skins only
override Tabler CSS custom properties and a few component rules, so they work in light and dark mode. Fonts
are bundled (OFL, in `jazzy_tabler/static/jazzy_tabler/fonts/`) and only the active skin's faces are downloaded.

| Skin | Character |
|---|---|
| `major` | Bright and resolved: blurple accent, soft navy ink, airy cards with gentle shadows, white sidebar. Inter. |
| `minor` | Muted and introspective: warm paper greys, ink-black primary buttons, quiet borders. Inter. |
| `tritone` | Maximum tension: pure black and white, hairline borders, monospace labels, underlined links, no shadows, black sidebar. Geist. |
| `sus4` | Suspended calm: 13px type, dense rows, cool greys, hairline borders, one violet accent, light sidebar and a header flush with the page. Inter. |
| `dominant` | The pull home: black chrome, electric green actions, pill buttons, extra-bold headings. Plus Jakarta Sans. |
| `harmonic-minor` | Editorial warmth: cream paper, serif headlines, burgundy ink, small-caps table headers, dark plum sidebar. Inter and Source Serif 4. |
| `lydian` | Dreamy: 12px radii, bright blue, a spectrum stripe over the header, pill-shaped sidebar items. Inter. |
| `blue-note` | Enterprise: square corners, cobalt accent, charcoal sidebar and header, grey grid table headers. IBM Plex Sans. |
| `altered` | Developer tool: midnight-violet chrome, magenta gradient buttons, glowing card edges in dark mode, tabular numerals. Geist. |
| `dorian` | Earthy: green accent, stone greys, tactile buttons with an inset bottom edge, light warm sidebar. Inter. |

```python
JAZZY_UI_TWEAKS = {
    "skin": "sus4",          # the default for everyone
    "skin_chooser": True,    # let each user pick another one
}
```

## Full example

```python
JAZZY_SETTINGS = {
    "site_title": "Jazzy dashboard",
    "site_header": "Jazzy dashboard",
    "site_brand": "Jazzy dashboard",
    "site_logo": "dashboard/img/logo.svg",
    "login_logo": "dashboard/img/login-logo.svg",
    "login_logo_dark": "dashboard/img/login-logo-dark.svg",
    "site_icon": "dashboard/img/favicon-32.png",
    "welcome_sign": "Welcome back",
    "copyright": "Acme Corp",
    "search_model": ["blog.Post", "auth.User"],
    "user_avatar": "avatar",
    "topmenu_links": [
        {"name": "View site", "url": "/", "icon": "fas fa-globe", "new_window": True},
        {"app": "blog"},
    ],
    "usermenu_links": [
        {"name": "Status page", "url": "https://status.example.com", "new_window": True},
    ],
    "hide_apps": [],
    "hide_models": ["auth.Group"],
    "order_with_respect_to": ["blog", "blog.post", "auth"],
    "custom_links": {
        "blog": [{"name": "Import posts", "url": "admin:blog_post_import", "icon": "fas fa-file-import"}],
    },
    "icons": {
        "auth": "fas fa-users-cog",
        "auth.user": "fas fa-user",
        "blog": "fas fa-newspaper",
        "blog.post": "fas fa-file-alt",
    },
    "changeform_format": "horizontal_tabs",
    "changeform_format_overrides": {"auth.user": "collapsible"},
    "changeform_show_buttons_below": True,
    "custom_css": "dashboard/css/admin-extra.css",
    "custom_js": "dashboard/js/admin-extra.js",
}

JAZZY_UI_TWEAKS = {
    "navbar": "light",
    "sidebar": "dark",
    "sidebar_fixed": True,
    "default_theme_mode": "auto",
    "theme_chooser": True,
    "accent_color": "azure",
}
```
