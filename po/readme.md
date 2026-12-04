# Translation files

Boxes.py uses GNU gettext. The web server loads the compiled `.mo` files at startup.

| File                                       | Purpose                                                               |
|--------------------------------------------|-----------------------------------------------------------------------|
| `boxes.py.pot`                             | Template: every translatable string, extracted from the sources       |
| `<lang>.po`                                | Translations of one language (`de`, `en`, `fr`, `zh_CN`)              |
| `../locale/<lang>/LC_MESSAGES/boxes.py.mo` | Compiled translations, loaded by the server                           |

`en.po` only holds English rewordings of upstream texts; leave its `msgstr` empty to keep the source text.

## Where strings come from

- Python: `_("...")`, and `N_("...")` (from `boxes/i18n.py`) for strings stored in constants and translated later.
- Jinja2 templates of the web UI (`boxes/scripts/pages/templates/`): `{{ _("...") }}`.
- JavaScript: texts listed in `boxes/scripts/pages/js_strings.py`, read in JS with `bxT("...", {name: value})`.
- Generators: class docstrings, `description` and argparse `help` texts.

## Workflow

Needs the GNU gettext tools (`xgettext`, `msgmerge`, `msgfmt`).

```bash
python scripts/boxes2pot po/boxes.py.pot     # generators + Jinja templates
xgettext -L Python -kN_ -j --from-code=utf-8 -o po/boxes.py.pot boxes/*.py boxes/scripts/pages/*.py \
    scripts/boxesserver scripts/boxes      # Python sources
python scripts/update_po.py                  # merge into every .po, compile the .mo files
# fill the empty msgstr (and review the "#, fuzzy" ones) in po/<lang>.po, then:
python scripts/update_po.py
```

When an English text changes, `msgmerge` keeps the old translation as a `#, fuzzy` suggestion. Fuzzy entries are not
used until a translator checks them and removes the flag.

`tests/test_translations.py`, run in CI, fails when:
- a web UI or generator string is missing from `boxes.py.pot`;
- French is incomplete, or the web UI is incomplete in `de` or `zh_CN`;
- a `#, fuzzy` entry remains, or a translation loses a `{name}` / `%s` placeholder;
- a compiled `.mo` does not match its `.po`.

## Adding a language

Create `po/<lang>.po` with `msginit -i po/boxes.py.pot -l <lang> -o po/<lang>.po`, translate it, then run
`python scripts/update_po.py`. The server lists every language that has a `.mo` file.
