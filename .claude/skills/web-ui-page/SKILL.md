---
name: web-ui-page
description: Add or change a page of the Boxes.py touch web UI – page mixin in boxes/scripts/pages, routing in boxesserver.py, per-page CSS/JS in static/, HTML templates for modals, themes (static/theme) and shops (static/shops). Use for any web interface, theme or shop configuration work.
---

# Web UI pages

## How the server is built

`BServer` in `boxes/scripts/boxesserver.py` is a WSGI app composed of one mixin per page
(`boxes/scripts/pages/*.py`). `serve()` dispatches on the first path segment (`TouchHub`, `colors`, `machine`,
`categories`, `hideconfig`, `shop/<id>`, or a generator name); any other name redirects to the hub.

| Module                 | Content                                                                          |
|------------------------|----------------------------------------------------------------------------------|
| `pages/base.py`        | `PageBase`: `<head>` assets (`genHTMLStart`, `genHTMLMeta`, `genHTML<Page>CSS`, JS, theme init), language selector, tag badges, `HTML_HEADERS` |
| `pages/header.py`      | `TouchHeaderMixin._touch_header_html`: header bar and menu dropdown               |
| `pages/hub.py`         | Home page with the category sidebar                                              |
| `pages/welcome_modal.py` | First-visit modal (template and markdown in `pages/welcome/`)                  |
| `pages/generator.py`   | Generator form, `arg2html`, preview                                              |
| `pages/errors.py`      | HTML and SVG error pages                                                         |

Every page mixin inherits from `TouchHeaderMixin` (and so from `PageBase`): shared helpers are real methods, never
re-declared stubs. See `pages/hide_config.py` + `pages/templates/hideconfig.html` for a small complete page.

## HTML lives in Jinja2 templates

Python prepares the data; the markup lives in `boxes/scripts/pages/templates/*.html` (Jinja2, see
`pages/templating.py`). Every page extends `base.html`, which renders the `<head>`, the header bar and
`<body class="touch-<page>">`; the page only fills `title`, `body_attrs` and `content` blocks.

```python
start_response("200 OK", HTML_HEADERS)
return self.render_template(
    "machine.html", lang,
    page_css="machine",                       # static/machine.css and body class touch-machine
    header=Markup(self._touch_header_html(lang, back_url=home_url, back_icon_only=True)),
    home_url=home_url,                        # any extra variable the template needs
)
```

- Autoescape is on: `{{ value }}` is HTML-escaped. Only wrap HTML you built and trust in `Markup(...)`.
- Strings: `{{ _("Text") }}`; never concatenate translated fragments. Values for inline JS: `{{ value|tojson }}`.
- Loops and conditions go in the template (`{% for %}`, `{% if %}`), not in Python string building.
- Missing variables raise an error (`StrictUndefined`): pass everything the template uses.
- Start each template with a `{# ... #}` comment listing its variables.
- Python may still build *tiny* fragments (one `<option>`, one badge); anything longer belongs in a template.
- Pages not migrated yet still build HTML with f-strings: when you touch one substantially, migrate it and check
  the rendered HTML is unchanged (normalised for whitespace) before and after.

## Adding a page

1. `boxes/scripts/pages/<page>.py`: a `<Page>UIMixin(TouchHeaderMixin)` with a
   `serve<Page>(self, environ, start_response, lang) -> list[bytes]` method that calls `render_template`.
2. `boxes/scripts/pages/templates/<page>.html` extending `base.html`, and `static/<page>.css` for its styles.
3. Behaviour in an existing or new JS file in `static/`; no inline `<style>`, keep inline JS to small handlers.
4. Register the mixin in the `BServer` bases and add the route in `serve()`.
5. Link it from the header dropdown in `_touch_header_html` (add `data-hide-on-shop` if it is a configuration
   page that shops should hide).
6. New strings: follow the `update-translations` skill.

Existing pages and their CSS: hub `touch.css` (also holds the `:root` theme variables), generator `generator.css`,
categories `categories.css`, colors `colors.css`, machine `machine.css`, hide configuration `hideconfig.css`.

## Fragments and long content

Reusable fragments (modals, dialogs, banners) are Jinja templates too, pulled in with `{% include %}`. Long
multi-language content goes in `.md` files rendered with `markdown.markdown(text, extensions=["extra"])` and
passed as `Markup`. The welcome modal (`pages/welcome/`) still uses `string.Template`; move it to Jinja when it
is next changed.

## Security

- In templates, rely on autoescape and never `Markup()` user input. In remaining Python-built HTML, `html.escape()`
  every translated, user-provided or query-string value.
- Static files are served from `static/`; never build a filesystem path from the URL without checking it stays
  inside that folder.
- Never mutate class attributes or module globals per request (see `Color.overridden()`).

## Themes (`static/theme/`)

Add `<id>.json` and an entry in `index.json` (`{"id", "label"}`). A theme sets `label`, `dark`, `glitter`, `logo`,
`favicon`, `logoText` and `vars`, a map of the `--th-*` CSS variables (copy an existing theme for the full list). Put
the logo next to it as `logo-<id>.svg` or `.png`. Loaded client-side by `static/theme.js`.

## Shops (`static/shops/`)

Add `<id>.json` and an entry in `index.json`. A shop sets the default `theme`, `machine` (`w`, `h`, `material`,
`margin_coef`) and `colors` (one hex value per `Color` role). `/shop/<id>` redirects to `TouchHub?shop=<id>`;
`static/shop.js` applies it and hides `[data-hide-on-shop]` menus (UX only, not access control).

## Check

```bash
python -m mypy boxes/scripts/
python -m boxes.scripts.boxesserver     # then open http://localhost:8000/
```

Check the page in light and dark themes, on a narrow (tablet) width, and with a shop active.
