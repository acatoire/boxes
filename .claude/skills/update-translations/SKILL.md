---
name: update-translations
description: Refresh Boxes.py translations after adding or changing user-visible strings – regenerate po/boxes.py.pot, merge into the .po files and recompile locale/*/LC_MESSAGES/boxes.py.mo. Use when new _("...") strings, generator help texts or descriptions are added, or a translation is missing in the web UI.
---

# Update translations

Strings are marked with `_("...")`: in Python (`_ = lang.gettext`) and in Jinja templates (`{{ _("...") }}`, the
`_` variable is provided by `PageBase.render_template`). `xgettext -L Python` extracts both. Generator class docstrings, `description`
and argparse `help` texts are extracted too. Supported languages live in `locale/<lang>/LC_MESSAGES/`
(currently `de`, `en`, `fr`, `zh_CN`).

## Steps

1. Regenerate the template:

   ```bash
   python scripts/boxes2pot po/boxes.py.pot
   xgettext -L Python -j --from-code=utf-8 -o po/boxes.py.pot boxes/*.py boxes/scripts/pages/*.py \
       boxes/scripts/pages/templates/*.html scripts/boxesserver scripts/boxes
   ```

2. Merge it into every `.po` and recompile the `.mo` files (needs `pip install babel`):

   ```bash
   python scripts/update_po.py
   ```

3. Translate the new empty `msgstr` entries in the `.po` files (French at least), then run
   `python scripts/update_po.py` again to rebuild the `.mo` files.
4. Restart the server and check the page with `?language=fr`.

Do not translate strings by hand in Python code, and never build translatable strings with f-strings inside `_()`
(`_("Hello %s") % name`, not `_(f"Hello {name}")`).
