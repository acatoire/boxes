---
name: update-translations
description: Refresh Boxes.py translations after adding or changing user-visible strings – regenerate po/boxes.py.pot, merge into the .po files and recompile locale/*/LC_MESSAGES/boxes.py.mo. Use when new _("...") strings, generator help texts or descriptions are added, or a translation is missing in the web UI.
---

# Update translations

Strings are marked with `_("...")`: in Python (`_ = lang.gettext`) and in Jinja templates (`{{ _("...") }}`, the
`_` variable is provided by `PageBase.render_template`). Strings kept in constants and translated later are
marked with `N_("...")` (`boxes/i18n.py`). JavaScript texts are listed in `boxes/scripts/pages/js_strings.py`
and read with `bxT("...", {name: value})`. `scripts/boxes2pot` extracts the generators (docstrings, `description`,
argparse `help`) and the Jinja templates; `xgettext -L Python -kN_` extracts the Python sources. Supported languages live in `locale/<lang>/LC_MESSAGES/`
(currently `de`, `en`, `fr`, `zh_CN`).

## Steps

1. Regenerate the template:

   ```bash
   python scripts/boxes2pot po/boxes.py.pot
   xgettext -L Python -kN_ -j --from-code=utf-8 -o po/boxes.py.pot boxes/*.py boxes/scripts/pages/*.py \
       scripts/boxesserver scripts/boxes
   ```

2. Merge it into every `.po` and recompile the `.mo` files (GNU gettext `msgmerge`/`msgfmt`):

   ```bash
   python scripts/update_po.py
   ```

3. Translate the new empty `msgstr` entries in the `.po` files and review the `#, fuzzy` ones (old translation of
   a changed English text: fix it and remove the flag). French must be complete (web UI and every
   generator text), `de` and `zh_CN` must cover the web UI, and no `#, fuzzy` entry may remain:
   `tests/test_translations.py` fails otherwise. Then run `python scripts/update_po.py` again to rebuild the `.mo`.
4. Restart the server and check the page with `?language=fr`.

Translations go through gettext only: no language-specific text in code or templates (msgids are English), and never build translatable strings with f-strings inside `_()`
(`_("Hello %s") % name`, not `_(f"Hello {name}")`).
