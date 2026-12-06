"""Translations: extraction, coverage (French complete, web UI in every language), compiled files, links."""
from __future__ import annotations

import ast
import gettext
import importlib.machinery
import re
import types
from functools import cache
from pathlib import Path

import pytest
from jinja2.ext import extract_from_ast

ROOT = Path(__file__).resolve().parent.parent
PAGES = ROOT / "boxes" / "scripts" / "pages"
TEMPLATES = PAGES / "templates"
PYTHON_UI_SOURCES = [*sorted(PAGES.glob("*.py")), ROOT / "boxes" / "Color.py"]
LANGUAGES = sorted(p.stem for p in (ROOT / "po").glob("*.po"))
# Languages whose web UI must be fully translated (en is the source language).
UI_LANGUAGES = ["de", "fr", "zh_CN"]


@cache
def ui_msgids() -> frozenset[str]:
    """Literal strings passed to _() or N_() in the web UI sources and templates."""
    from boxes.scripts.pages.templating import environment

    found: set[str] = set()
    env = environment()
    for path in TEMPLATES.glob("*.html"):
        tree = env.parse(path.read_text(encoding="utf-8"))
        found.update(m for _, _, m in extract_from_ast(tree, gettext_functions=("_",)) if isinstance(m, str))
    for path in PYTHON_UI_SOURCES:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("_", "N_")
                    and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
                found.add(node.args[0].value)
    found.discard("")
    return frozenset(found)


@cache
def read_po(path: Path) -> dict[str, tuple[str, bool]]:
    """msgid -> (msgstr, fuzzy) of a .po/.pot file; obsolete entries are skipped."""
    entries: dict[str, tuple[str, bool]] = {}
    for block in path.read_text(encoding="utf-8").split("\n\n"):
        lines = [line for line in block.splitlines() if line and not line.startswith("#~")]
        fuzzy = any(line.startswith("#,") and "fuzzy" in line for line in lines)
        fields: dict[str, str] = {}
        key = None
        for line in lines:
            m = re.match(r"(msgid|msgstr) (\".*\")$", line)
            if m:
                key = m.group(1)
                fields[key] = ast.literal_eval(m.group(2))
            elif line.startswith('"') and key:
                fields[key] += ast.literal_eval(line)
            elif not line.startswith("#"):
                key = None  # msgid_plural, msgctxt…: not used by the web UI
        if fields.get("msgid"):
            entries[fields["msgid"]] = (fields.get("msgstr", ""), fuzzy)
    return entries


def placeholders(text: str) -> list[str]:
    return sorted(re.findall(r"\{\w+\}|%[sd]", text))


def test_ui_strings_are_extracted() -> None:
    pot = read_po(ROOT / "po" / "boxes.py.pot")
    missing = sorted(ui_msgids() - pot.keys())
    assert not missing, f"regenerate po/boxes.py.pot (update-translations skill): {missing}"


def test_generator_strings_are_extracted() -> None:
    """Docstrings, descriptions and argparse texts of every generator are in the .pot."""
    loader = importlib.machinery.SourceFileLoader("boxes2pot", str(ROOT / "scripts" / "boxes2pot"))
    module = types.ModuleType(loader.name)
    loader.exec_module(module)
    extractor = module.Boxes2pot()
    extractor.readBoxes()
    pot = read_po(ROOT / "po" / "boxes.py.pot")
    missing = sorted(m for m, _, _ in extractor.messages if m not in pot)
    assert not missing, f"regenerate po/boxes.py.pot (update-translations skill): {missing[:10]}"


@pytest.mark.parametrize("lang", UI_LANGUAGES)
def test_web_ui_is_translated(lang: str) -> None:
    po = read_po(ROOT / "po" / f"{lang}.po")
    untranslated = sorted(m for m in ui_msgids() if not po.get(m, ("", False))[0] or po[m][1])
    assert not untranslated, f"translate (and unfuzzy) in po/{lang}.po: {untranslated}"


def test_french_is_complete() -> None:
    """French covers everything: web UI and every generator text."""
    fr = read_po(ROOT / "po" / "fr.po")
    untranslated = sorted(m for m in read_po(ROOT / "po" / "boxes.py.pot") if not fr.get(m, ("", False))[0])
    assert not untranslated, f"{len(untranslated)} strings to translate in po/fr.po, e.g. {untranslated[:5]}"


@pytest.mark.parametrize("lang", LANGUAGES)
def test_no_fuzzy_translations(lang: str) -> None:
    fuzzy = sorted(m for m, (_, is_fuzzy) in read_po(ROOT / "po" / f"{lang}.po").items() if is_fuzzy)
    assert not fuzzy, f"review the #, fuzzy entries of po/{lang}.po: {fuzzy[:5]}"


@pytest.mark.parametrize("lang", LANGUAGES)
def test_translations_keep_placeholders(lang: str) -> None:
    broken = [m for m, (s, fuzzy) in read_po(ROOT / "po" / f"{lang}.po").items()
              if s and not fuzzy and placeholders(m) != placeholders(s)]
    assert not broken, f"po/{lang}.po changes the {{name}} / %s placeholders of: {broken[:5]}"


@pytest.mark.parametrize("lang", LANGUAGES)
def test_compiled_mo_matches_po(lang: str) -> None:
    translation = gettext.translation("boxes.py", localedir=str(ROOT / "locale"), languages=[lang])
    stale = [m for m, (s, fuzzy) in read_po(ROOT / "po" / f"{lang}.po").items()
             if s and not fuzzy and translation.gettext(m) != s]
    assert not stale, f"run python scripts/update_po.py ({len(stale)} strings differ, e.g. {stale[:3]})"


def _serve(path: str, query: str) -> str:
    from boxes.scripts.boxesserver import BServer

    env = {"PATH_INFO": path, "QUERY_STRING": query, "wsgi.url_scheme": "http",
           "HTTP_HOST": "localhost", "HTTP_ACCEPT_LANGUAGE": "en"}
    return b"".join(BServer().serve(env, lambda status, headers: None)).decode()


@pytest.mark.parametrize("path", ["/TouchHub", "/colors", "/machine", "/categories", "/hideconfig", "/ABox"])
def test_internal_links_keep_the_language(path: str) -> None:
    body = _serve(path, "language=fr")
    targets = ("TouchHub", "colors", "machine", "categories", "hideconfig")
    links = re.findall(r'href="((?:{})[^"]*)"'.format("|".join(targets)), body)
    assert links
    assert all("language=fr" in link for link in links), links


def test_french_pages_use_french_texts() -> None:
    body = _serve("/ABox", "language=fr")
    assert "Zoom avant" in body and "Télécharger" in body
    assert '"Fits on 1 sheet":"Tient sur 1 planche"' in body  # window.BOXES_I18N for the JS


@pytest.mark.parametrize(("query", "shown"), [("language=fr", "fr"), ("language=de", "en"), ("", "en")])
def test_welcome_modal_opens_in_the_site_language(query: str, shown: str) -> None:
    body = _serve("/TouchHub", query)
    assert f'class="th-modal-lang-btn active" data-lang="{shown}"' in body
    assert f'<div class="th-modal-content" data-lang="{shown}">' in body
