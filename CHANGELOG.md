# Changelog

All notable changes to django-jazzy-tabler are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Changed

What a site sees after the upgrade with no setting changed.

- `navbar_fixed` defaults to `"auto"` (it was `True`): the top bar hides while
  the reader scrolls down and returns on scroll up, on desktop and on phones.
  To keep the bar at the top of the screen as before, set
  `"navbar_fixed": True` in `JAZZY_UI_TWEAKS`. `False` lets it scroll away with
  the page. An unknown value counts as `"auto"`. A sticky heading of a site's
  own at `top: var(--jazzy-navbar-height)` moves to
  `top: var(--jazzy-navbar-space)`: the first leaves a gap of `3.5rem` while the
  bar is away.
- Breadcrumbs read "/" between items in every language. Tabler's
  right-to-left sheet mirrored the sign into a backslash on Arabic pages. The
  sign is `--tblr-breadcrumb-divider` on `:root`, and a site can set its own.

### Added

- Two empty blocks in `admin/base.html` for a site's own `admin/base_site.html`:
  `sidebar_menu_start`, the first entries of the side menu above Dashboard, and
  `page_title_after`, beside the page title outside its heading. A page template
  that replaces `content_title` keeps what the site puts there.
- `navbar_fixed: "auto"`, the new default: the bar hides while the reader
  scrolls down and returns on scroll up, at the top of the page, when the mouse
  reaches the upper edge of the window and when keyboard focus enters it. It
  stays while one of its menus is open or the mouse is on it. The content does
  not move, and with `prefers-reduced-motion` the bar moves without sliding. On
  phones a scroll up brings it back.
- `--jazzy-navbar-space`: the height the top bar covers at the moment, `0px`
  while `"auto"` has it away. A site's own sticky heading sets
  `top: var(--jazzy-navbar-space)` and stays below the bar in every mode.

### Fixed

- A popup form has no top bar and no longer keeps room for one.
- The "Please correct the errors below." note of the change form and the
  changelist prints Django's translation. Both templates use Django's own
  `blocktranslate count` form: the note over two or more errors stayed
  English.
- Django messages copied with a straight apostrophe, three dots or one space
  where Django writes `’`, `…` or two spaces now match Django's catalogue and
  print translated: "Yes, I’m sure", "Popup closing…", the empty history
  note, the password change and password reset texts. A history entry for a
  deleted inline prints Django's "Deleted {name} “{object}”.".
- A popup add or change form (`?_popup=1`) prints its title ("Add post") in
  the page header, as stock Django does. Breadcrumbs and page actions stay
  hidden on popups.
- Tabular inline lines fit their box from 1366px with a usual set of columns,
  and scroll inside it below that. A select takes the free room down to 11rem
  with its links, a text field at least 8rem (8rem when its input has no
  class), and number, checkbox and date cells keep their content's width. A
  line's date and time stand on two rows; their labels stay for screen
  readers. Django's time zone note and a field's errors wrap inside their
  cell. A line's select was at least 14rem plus the width of its value.
- A number field, on a field row and in an inline line, is as wide as
  `1000000.000` with the browser's arrows, in the skin's own font: 126px in the
  default font. On right-to-left pages its digits stand at the right edge.
- A change form's tab does not scroll sideways: Tabler's row gutter reached 8px
  past it (4px below 992px). Fields and labels keep their places.
- Several fields on one line: a box is at least as wide as its label and its
  field, and one that does not fit moves to the next line. A number field with
  a long label stuck out of the row.
- `changeform_format: "vertical_tabs"`: below 768px the list of tabs stands
  above the fields. Dates and related links stuck out of the row beside it.
- The title bars of `filter_horizontal` wrap, with their "Choose all" and
  "Remove all" buttons, inside a narrow box.
- Several fields on one line: a select has room for 12 characters or more
  beside its links from 390px up. It takes the line's free room; number,
  checkbox and date fields beside it keep their width. Where its label and its
  links do not fit side by side, the label moves above.
- A text box opens as high as its widget's `rows`, grows while typing up to
  20 lines (`field-sizing: content`), then scrolls, and resizes vertically. A
  text box in a change form was at least 8rem high whatever its `rows`.
- The changelist's date hierarchy links and its pagination wrap inside their
  column on a phone.
- `{% block after_related_objects %}` renders inside the change form's card,
  under the last inline, in every `changeform_format`. It rendered outside the
  card.
- Every message the package prints has Arabic, on Django 4.2 to 6.1 and in
  every change form layout. The package catalogue adds the theme's own words
  (Dashboard, Account, See Profile, Copyright, All rights reserved., Language,
  Skin, General, Date hierarchy, the password reset headings and others) and
  copies Django's Arabic for the messages Django 4.2 or 5.x lacks. The other
  languages keep what they have.
- The header's "Toggle navigation" and "Open user menu" labels and the
  message close buttons are translated. The default `welcome_sign` prints in
  the page's language.
- A new stacked inline row reads "New {name}" as one message ("%(name)s جديد"
  in Arabic order). The user add form's note is Django's current "After
  you’ve created a user, you’ll be able to edit more user options.". The skin
  menu's "Stock" carries the context `skin`.
- Several fields on one line (`fields = (("client", "agent"),)`): each label
  and its field form one box (`.fieldBox` in `.jazzy-field-line`), the boxes
  share the line and wrap as a whole, and below 576px each label sits right
  above its field, at the same distance for every field. No input on such a
  line is narrower than 120px. A date with its time stays on one line where the line has room, and wraps only after
  the date's "Today" link.
- An input without a class (Django's `DecimalField` and `FloatField` with
  `NumberInput`, also in inline lines) has the field look of the other
  inputs, and so do `vUUIDField` and `vManyToManyRawIdAdminField`.
- "Add another" of an inline stands at the start of the inline (right in
  Arabic, left in English). A tabular inline's button sits under the table,
  outside the part that scrolls sideways.
- A new tabular line's delete button has its own cell at the end of the
  line, also on an inline with `can_delete = False`.

## [0.5.0] - 2026-12-24

### Changed

What a site sees after the upgrade with no setting changed.

- The browser tab reads as on the stock admin. `admin/base.html` and
  `registration/base.html` print the context `subtitle` first, and the change
  form's tab becomes "object | Change post | site". The change form, the
  changelist (list_editable errors), both password pages, the login page and
  the password reset pages prefix the tab with "Error:" when they print form
  errors. A template that sets its own `title` block keeps it.
- Link preview: `admin/base.html` and `registration/base.html` include
  `jazzy_tabler/includes/link_preview.html`, which prints `og:type`,
  `og:title` (`site_title`), `og:url` (the page's address without its query
  string) and `og:image` (the absolute address of the first of `login_logo`,
  `site_logo` and `site_icon` that is set; no tag without one). A link to the
  admin pasted into a chat app shows the site's title and logo.
- The theme script in the page head lives in
  `jazzy_tabler/includes/theme_head.html`, shared by `admin/base.html`,
  `registration/base.html` and the error pages' layout
  `jazzy_tabler/error.html`. With `default_theme_mode = "auto"` the page now
  follows a system switch while it is open, and the error pages honour
  `default_theme_mode`.
- The user password page prints the stock choice between a usable and an
  unusable password (Django 5.1 and later), its warning, and the
  `set-password` and `unset-password` submits. A user without a password gets
  "Set password" and "Enable password-based authentication". The page and the
  user add form load Django's `unusable_password_field.css`, which hides the
  password rows when "Disabled" is picked.
- Django's `.errornote` (the "Please correct the errors below." note) gets
  the look of the theme's danger alert.
- Error pages, on a site whose own `404.html` or `500.html` extends the
  theme's page:
  - `admin/404.html` and `admin/500.html` extend one layout,
    `jazzy_tabler/error.html`, with the blocks `title`, `code`, `heading`,
    `message` and `home_url`.
  - Every text is a message of Django's own catalogs. The 404 sentence reads
    "We’re sorry, but the requested page could not be found.", the 500 page
    has a heading and no sentence and no longer promises an error report, the
    home link reads "Home". The "Go back" button is removed: Django has no
    translated label for it.
  - The pages carry the page's language and direction (`lang`, `dir="rtl"`,
    the RTL stylesheet), the site's name (`site_header`, and `site_title` in
    the tab) and the tab icon (`site_icon`). They printed `lang="en"` and left
    to right in every language.
  - The home link falls back to `/` on a project without `admin:index`, which
    raised `NoReverseMatch`.
- A project that overrides `admin/base.html`, `admin/404.html` or
  `registration/base.html` with a copy from 0.4.2 keeps working. The copy
  misses this release's changes to that file:
  - `admin/base.html`: the link preview tags, the subtitle in the tab and the
    live system switch. With the new settings on, the theme menu shows a blank
    button and a pick throws a `TypeError` (the copy lacks the
    `jazzyChooseThemeMode` function of `theme_head.html`), the sidebar draws
    no headings (its apps still take the sections' order) and no plus links.
  - `registration/base.html`: the link preview tags, the subtitle in the tab
    and the live system switch.
  - `admin/404.html`: the page's language and direction, the site's name and
    icon, and the catalog texts. It keeps `lang="en"` and the "Go back"
    button.
  - Note: refresh these overrides from 0.5.0 and not keep the 0.4.2 copies,
    because the new settings print their markup in `admin/base.html`.
  - Note: an override of `admin/base.html` that stays includes
    `jazzy_tabler/includes/theme_head.html` in its `<head>` and not a copy of
    the old inline script, because the theme menu calls the
    `window.jazzyChooseThemeMode` function it defines.

### Added

New settings and templates. Each is off until a site turns it on.

- `JAZZY_UI_TWEAKS["theme_chooser"]` (default `False`): a menu with Light,
  Dark and Follow the system takes the place of the light/dark toggle, in the
  desktop and the phone header. The pick is stored under the toggle's
  `localStorage` key `jazzy-theme-mode`: a light or dark choice a user made
  with the toggle stays. Follow the system is applied before first paint and
  switches with the system while the page is open. Texts in English and
  Arabic, from the package's new `jazzy_tabler/locale/ar` catalog.
- `JAZZY_SETTINGS["sidebar_add_links"]` (default `False`): a plus at the end of
  each sidebar model entry opens the model's add form. It shows only to a user
  with the add permission, is its own link after the entry (Tab reaches it),
  and carries the label "Add post" from Django's translated `Add %(name)s`.
  The menu gets the class `jazzy-sidebar-add-links`, each plus the class
  `jazzy-sidebar-add`; the entry markup is unchanged. On an add form the model
  entry, not its plus, is marked active.
- `JAZZY_SETTINGS["sidebar_sections"]` (default `{}`): headings between
  sidebar groups, e.g. `{"Content": ["blog"], "Administrator": ["auth"]}`.
  Named groups come first, in the order given; apps not named follow below a
  rule in their usual order. A group with nothing the user may see draws no
  heading. Headings are `li.jazzy-sidebar-heading` items in the menu loop, the
  first app after the groups gets the class `jazzy-sidebar-after-sections`.
  `get_side_menu` takes `sections=False` to skip the grouping; the dashboard
  uses it and keeps its order.
- `admin/403.html` and `admin/403_csrf.html`: the permission denied page and
  the expired form page (CSRF failure), on the layout of the 404 and 500
  pages. The README shows how a project switches each error page on, one line
  per page (`{% extends "admin/404.html" %}` in its own `404.html`), and the
  `home_url` block. The demo's `/preview/403/`, `/preview/403-csrf/`,
  `/preview/404/` and `/preview/500/` run Django's own error views on the
  one-line templates in `demo/templates/`.

### Fixed

- Tab reaches the changelist filters: `admin/filter.html` and
  `admin/mptt_filter.html` no longer set `tabindex="-1"` on the filter select,
  which select2 copied to its own box.
- Space opens a sidebar menu entry, as Enter does: `main.js` gives Space to
  every link with `role="button"` or `data-bs-toggle` (sidebar app entries,
  the account and top menu dropdowns, the sidebar toggle).
- `admin/change_list.html`, `admin/delete_confirmation.html` and
  `admin/delete_selected_confirmation.html` load the theme's UI tweaks inside
  `{% block content %}`. django-admin-htmx renders that block alone, and the
  Search and "Yes, I'm sure" buttons lost their `button_classes` colour there.
- Error note of the change form and the password pages:
  - The change form and the user password page print it in
    `<div id="errors-__note__">`, right before `#errors-__all__` on the change
    form (contract C3 of django-admin-htmx). The wrapper is empty without
    errors. The user password page's note moves inside the form, as on the
    stock page.
  - On the user password page and the own password page it reads "Please
    correct the error below." for one field with errors. It counted `errors`,
    which those views do not pass, and was always plural.
- After an htmx page move (django-admin-htmx) the sidebar ends as a page load
  of the same address shows it: the new page's app menu is the one open, and
  the phone's menu is shut. The earlier app's menu stayed open, and on a phone
  the new page started under the open menu. A menu opened by hand stays open
  while the page stays.
- The sidebar marks the page's entry after "Save and continue editing" and
  "Save as new", and on the signed-in user's own change page. `main.js` looks
  for the page's link in the sidebar and the top menu only; it took the
  success message's link or the avatar link before.

## [0.4.2] - 2026-12-22

### Added

- Language chooser on phones and on the login page: the dropdown renders from
  `jazzy_tabler/includes/language_chooser.html` in both headers and on
  `admin/login.html`. The login page shows it on every site with `set_language`
  in its URLconf and two or more `LANGUAGES`; `language_chooser` switches the
  navbar one only. Override the include to replace or remove it, or style
  `.jazzy-language-chooser` from `custom_css` (see the README).
- Hooks for htmx page moves (django-admin-htmx swaps the page region between
  admin pages; the sidebar and top bar stay in place). Pages without htmx
  render the same apart from the wrapper, two link classes and two moved
  scripts listed below.
  - `admin/base.html`: `<div id="content-start">` wraps the `page_content`
    block (breadcrumbs, heading, page actions, messages, content).
  - `jazzy_tabler/js/main.js`: `window.jazzyInitRegion(init)` runs
    `init(contentMain)` at page load and on `htmx:load` of `#content-start` or
    `#content-main`, once per element. `change_form.js` (tabs, select2, inline
    links) and `change_list.js` (filters, actions) initialise through it.
  - The active sidebar link follows a page move.
  - On `admin-htmx:errors-placed` the change form shows the tab or accordion
    section that holds the first error.
  - `deletelink` on the change form's Delete link, `historylink` on its
    History link.
  - Note: an override of `admin/base.html` wraps `{% block page_content %}`
    in `<div id="content-start">` and keeps the sidebar and the top navbar
    outside it, not inside, because a page move replaces everything inside
    the wrapper.

### Changed

- `navbar_fixed` now works, and its default is `True`: on every site the top
  bar stays at the top of the screen while the page scrolls, on phones too.
  Set `"navbar_fixed": False` in `JAZZY_UI_TWEAKS` to let it scroll away.
  Anchor jumps stop below the bar.
- A `button_classes` key a site sets now colours the change form's buttons:
  `success` for Save, `info` for the other save buttons, `danger` for Delete.
  Sites that list all six classes will see them there.
- Success, info and azure fills carry dark text; secondary fills carry dark
  text in dark mode. Hover on success, info, danger and secondary buttons
  keeps 4.5:1.
- `admin/change_list.html` prints the `window.filterInputLength` script at the
  end of `#content-main`, and `admin/change_form.html` prints Django's
  `admin/js/change_form.js` constants and `{% prepopulated_fields_js %}` at
  the end of its form, as stock Django does. Both used to print at the end of
  `<body>`. They render from `jazzy_tabler/includes/filter_input_length.html`
  and `jazzy_tabler/includes/change_form_scripts.html`.
  - An override that replaces `{% block content %}` without these scripts
    keeps working as on 0.4.1: each page also carries a copy in a `<template>`
    at the end of `<body>`, and `main.js` runs it only when the page lacks the
    script. Slugs prepopulate and filter lengths apply; theme pages run each
    script once.
  - Note: an override that replaces `{% block content %}` includes the
    matching file above inside its form or `#content-main`, and not only the
    end-of-body copy, because that copy runs on a full page load and not after
    an htmx page move.
  - Note: refresh a full copy of a 0.4.1 template from this release and not
    keep the old copy, because the copy works on a page load but its scripts
    outside `#content-start` do not run again after an htmx page move.
- The theme's select2 skips `.admin-autocomplete` selects; Django's
  `autocomplete.js` owns them.
- `jazzy_tabler/widgets/select.html` (`JazzySelect`) applies select2 only when
  `django.jQuery` has it; `change_form.js` covers the field otherwise.
- Tabular inline rows show two related links beside a foreign key select:
  "change" and "add", each 1.5rem wide. The delete and view links are hidden
  there; change-form fields and stacked inlines keep all four. The four links
  took 96 to 128px beside each select. To show them in rows again, load this
  through `custom_css`:
  `.tabular td .related-widget-wrapper > :is(.delete-related, .view-related) { display: inline-flex; }`

### Fixed

- A change form that loads with an error inside a tab or accordion section
  shows that section. It used to throw `$(...).tab is not a function` (Tabler
  ships Bootstrap without its jQuery plugins) and skip the rest of the form
  setup, select2 included. The vertical tabs layout opens the tab with the
  first error too.
- `language_chooser` on without `set_language` in the URLconf hides the
  dropdown. It used to raise `NoReverseMatch` on every admin page.
- The language menu scrolls inside 60% of the viewport height. A long
  `LANGUAGES` list ran past the bottom of the page.
- Tabular inline rows: a foreign key select (plain, select2 or autocomplete)
  shows its selected value in full and is at least 14rem wide. In a table wider
  than its container it shrank to 50px with the value cut off.
- Single-page change form: an inline section heading sits above its table.
  It kept Tabler's 1px `.hr-text` height and overlapped the table header row.
- Phones: a tabular inline wider than the screen scrolls inside its table.
  The `<select>` that select2 hides used to widen the whole page.
- `navbar_fixed`, `sidebar_fixed` and `footer_fixed` do what the settings
  reference says, left to right and right to left. They changed nothing.
- `button_classes` with only some keys keeps the defaults for the others.
  It used to drop them, leaving those buttons without a colour class.
- Password change page: the account menu stays closed. The menu holding the
  active link opened and the page scrolled 66px sideways; only sidebar menus
  open for the active link now.
- Contrast: the Add button reaches 4.5:1 (was 2.63:1), secondary buttons in
  dark mode 4.5:1 (was 2.43:1), the danger button 4.66:1 (was 4.46:1), and the
  history page icons 3:1 (were 1.2:1 in dark mode), on the stock look and
  every skin.
- `admin/500.html` no longer prints its template comment at the top of the
  page. The comment spanned two lines inside `{# #}`, which Django reads on
  one line only.

## [0.4.1] - 2026-12-20

### Fixed

- `collectstatic` with `ManifestStaticFilesStorage` failed on the bundled Tabler
  files: their `sourceMappingURL` comments pointed at `.map` files the package
  does not ship. The comments are removed.
- Skin fonts moved from `static/vendor/fonts/` to `static/jazzy_tabler/fonts/`.
  A project that runs `collectstatic` with `ignore_patterns=["vendor"]` kept the
  skin stylesheets but lost their fonts, and Manifest storage raised `ValueError`.

## [0.4.0] - 2026-12-16

### Added

- django-jazzmin 4 settings in the `JAZZMIN_SETTINGS` fallback: a `Settings`
  instance, `Link` / `Model` / `App` menu entries, menus given as a function of
  the request, and `is_visible` on menu links. These used to raise on every
  admin page (HTTP 500), and `is_visible` links showed to everyone. `side_menu`,
  `Group` entries, `dashboard_counts` and `JAZZMIN_UI_TWEAKS` are ignored (see
  `docs/settings.md`).
- Skins: ten CSS-only skins (`major`, `minor`, `tritone`, `sus4`, `dominant`,
  `harmonic-minor`, `lydian`, `blue-note`, `altered`, `dorian`) chosen with
  `JAZZY_UI_TWEAKS["skin"]`. The skin sets `data-jazzy-skin` on `<html>` and
  loads one stylesheet after the theme's on the admin, login and error pages.
  An unknown name logs a warning and falls back to stock. Bundled OFL fonts
  (Inter, Geist, IBM Plex Sans, Plus Jakarta Sans, Source Serif 4).
- Skin chooser: `JAZZY_UI_TWEAKS["skin_chooser"] = True` adds a palette menu
  next to the dark-mode toggle. The pick is kept in `localStorage` like the
  theme mode; the configured `skin` stays the default.
- `{% block login_extra %}` in `admin/login.html` for login hints or a captcha.
- Demo: `seed_demo --reset`, real migrations for the `blog` app, and a
  `demo.settings_hosted` deployment (read-only demo account, periodic data
  reset, Turnstile and django-axes on the login).
- DOM hooks for an htmx companion package (django-admin-htmx). Pages render
  the same without it.
  - `admin/base.html`: `<div id="admin-htmx-messages">` wraps the `messages`
    block.
  - Field error slots: the element that prints a field's errors has
    `id="errors-<html_name>"` (`errors-title`, `errors-comments-0-text`) in
    `admin/includes/fieldset.html` (also used by stacked inlines) and
    `admin/edit_inline/tabular.html`.
  - Non-field error slots: `errors-__all__` in `admin/change_form.html`,
    `errors-<prefix>-__all__` for an inline formset and
    `errors-<prefix>-<n>-__all__` for an inline row.
  - `jazzy_tabler/js/change_list.js`: the changelist widget setup also runs on
    `htmx:load` when the event target is `#content-main`.
  - The inline trash button fires a bubbling `change` event on the row's
    `DELETE` checkbox and marks the row with the `jazzy-deleted` class.

### Changed

- `admin/change_list.html`: `<div id="content-main" class="col-12">` is the
  root of the `content` block and holds the search form, filters and the
  changelist form. The `#content-main` inside `#changelist-form` is removed.
- Change form redesign: one sheet with a fixed label gutter, fields sized by
  data type, underline tabs, a sticky action bar with one primary Save and
  Delete at the far end, quieter stacked inlines, a compact date/time row.
- The account menu shows a cog icon when no `user_avatar` image is set.
- Top search icon centred on the small search input; pagination spacing below
  the changelist table; the select2 clear button sits before the arrow;
  single-page change forms open inline sections with a heading.
- Table widgets in a change form (a permissions grid, for example) take the
  full field column; below the `xl` breakpoint the label stacks above them.
- The dark-mode toggle and the skin chooser render from
  `jazzy_tabler/includes/theme_controls.html` in both headers. Their DOM hooks
  are classes: `#jazzy-mode-toggle`, `#jazzy-mode-icon-dark` and
  `#jazzy-mode-icon-light` become `.jazzy-mode-toggle`, `.jazzy-mode-icon-dark`
  and `.jazzy-mode-icon-light`.

### Fixed

- Keyboard focus is visible: a 2px `:focus-visible` outline in the link colour
  on buttons, links, nav items and form fields. Tabler drew only a translucent
  box-shadow ring, below 3:1 contrast and lost in forced-colours mode.
- Forced-colours (Windows High Contrast) mode outlines the active sidebar link
  (its state was a background tint only) and pins card and action-bar borders.
- Native checkboxes, radios and range inputs use the theme link colour
  (`accent-color`) in light and dark mode, including inside the dark sidebar.
- `<meta name="color-scheme">` on the admin, login and error pages, kept in sync
  with the stored theme mode and the dark-mode toggle.
- The page heading (`{% block content_title %}`) now defaults to Django's `title` on every
  admin page, with `subtitle` (the object name on the change form) under it. The change form,
  index, app index, changelist and history headings show "Change post", "Site administration",
  "Blog administration", "Select post to change" and "Change history: ..." respectively.
- Login and logged-out cards show `title` as their heading; the login welcome sign sits under it.
- The password change pages' `<title>` keeps the " | site title" suffix.
- The `title` block loads `jazzy_settings` itself, so rendering it alone (an htmx partial
  response) keeps the " | site title" suffix.
- `tests/test_page_titles.py` checks `<title>`, `<meta charset>`, `<meta name="viewport">`
  and the visible heading on every stock admin page.
- Page actions wrap below the title on narrow screens: a long button such as
  "Add <verbose_name>" no longer squeezes the title column (#17).
- Branding (`site_title`, `site_header`, `site_brand` defaults) comes from the AdminSite
  serving the request, not the site named `admin`. A second site shows its own header and
  title, as in stock Django (jazzmin #719).
- The language chooser's `next` URL drops only a leading `/<lang>/`:
  `/en/admin/library/garden/1/change/` no longer becomes `/admin/library/gard1/change/`
  (jazzmin #529).
- `ModelAdmin.save_on_top` adds a submit row above the change form, in a
  `{% block submit_buttons_top %}` as in stock Django (jazzmin #753).
- List filters sit beside the changelist search form and join it with
  `form="changelist-search"`. A filter that renders its own `<form>`
  (django-admin-rangefilter) no longer nests inside it and stops the search bar
  from submitting (jazzmin #740).
- Phones and tablets (below the `lg` breakpoint) get the skin menu and the
  dark-mode toggle in the mobile header, next to the user menu.

## [0.3.0] - 2026-11-19

### Added

- Top-navbar extension point: `{% block navbar_extra %}` in `admin/base.html`,
  defaulting to an empty `jazzy_tabler/includes/navbar_extra.html` include.
  Apps can inject extra navbar items (docs links, badges, ...) by overriding
  the include (INSTALLED_APPS order) or extending the block, rendered in both
  the desktop top navbar and the mobile `d-lg-none` navbar.
- Admin URL-coverage test suite: every inventoried admin URL (login, index,
  app indexes, per-model changelist/add/change/delete/history, plus
  searched/filtered/paginated/date-hierarchy states, 404/500 previews) is
  asserted to render. The inventory is derived from the registered admin site
  (`demo/admin_inventory.py`).
- Opt-in Playwright screenshot matrix (`JAZZY_SCREENSHOTS=1`): every
  inventoried URL captured at desktop viewport in light and dark into
  `proofs/<run>/`, with browser console errors gating the run.
- Computed-style layout tests for the theme chrome, FK icons and select2.
- Demo project: richer `blog` app (tags, authors, comments, M2M with
  `filter_horizontal`, stacked + tabular inlines, date hierarchy, filters,
  pagination) with deterministic seeding via `manage.py seed_demo`.
- Docs: rewritten README; full settings protocol reference in
  [docs/settings.md](docs/settings.md).
- `JAZZY_UI_TWEAKS["accent_color"]` is now actually applied (sidebar active
  item).

### Changed

- **Tabler upgraded: 1.4.0 → 1.5.1** (bundled `vendor/tabler` assets; exact
  version recorded in `jazzy_tabler/static/vendor/tabler/VERSION`).
- `base.html` now follows the Tabler 1.5 navbar protocol
  (`<html data-bs-navbar-position="vertical">`, top header inside
  `.page-wrapper`) — without it, 1.5 hides the vertical sidebar whenever a
  horizontal navbar is present.
- FK related-object icons (add/change/view/delete next to FK widgets) are now
  inline FontAwesome glyphs colored with `currentColor` — correctly sized,
  vertically centred, and theme-aware in light **and** dark mode (previously
  hardcoded-color 24px `<img>` SVGs).
- select2 restyled in one CSS layer covering both the `default` theme
  (`JazzySelect`, changelist filters) and Django's `admin-autocomplete` theme
  (`autocomplete_fields`): input-matched height and border radius, primary
  focus ring, themed dropdown/search/choices in both color modes. No
  `!important`, no inline styles.

### Fixed

- Sidebar toggle in RTL: collapsing the sidebar hid it but the main view
  never widened. The `.page-wrapper` / `header.navbar` offset resets used
  physical `margin-left`, while Tabler applies `margin-inline-start`
  (= `margin-right` in RTL). The resets (collapse, no-sidebar, popup) now
  use the logical property, so they work in both directions.
- Login form was missing the hidden `next` field — logging in from
  `/admin/login/` landed on `/accounts/profile/` (404) instead of the
  dashboard.
- 404/500 templates rendered with the full admin chrome (sidebar/navbar) and
  a non-vendored icon class; they are now standalone pages with only
  “Go back” and “Main page” actions (and must stay dependency-light).
- `filter_horizontal`/`filter_vertical` chooser buttons rendered as raw text
  buttons: Django ≥ 5 builds the widget in JS with `<button>` elements and
  `div` title bars, and Django's `widgets.css` is not loaded by the themed
  change form. The selector CSS now covers both markups (icon-box buttons,
  themed title bars, quiet choose-all/clear-all actions).
- Changelist filter row: `.form-group` bottom margins pushed the select2
  filters off the shared center line of the search input/button.
- Date hierarchy restyled as a compact segmented control (outline buttons,
  filled active choice, back/forward links).
- User password field: the “Reset password” action is button-styled
  (`a.button` from Django's unloaded widgets.css), the hash summary is muted
  and wraps instead of overflowing, and Django ≥ 5 `.form-hint` help text is
  styled like the old `.helptext`.

## [0.1.1] and earlier

Early alpha iterations; see the git history for details.
