# Copyright (C) 2016-2017 Florian Festi
#
#   This program is free software: you can redistribute it and/or modify
#   it under the terms of the GNU General Public License as published by
#   the Free Software Foundation, either version 3 of the License, or
#   (at your option) any later version.
#
#   This program is distributed in the hope that it will be useful,
#   but WITHOUT ANY WARRANTY; without even the implied warranty of
#   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#   GNU General Public License for more details.
#
#   You should have received a copy of the GNU General Public License
#   along with this program.  If not, see <http://www.gnu.org/licenses/>.
"""First-visit welcome modal of the touch hub.

The markup lives in ``welcome/welcome_modal.html`` and the fr/en body content in
``welcome/welcome_fr.md`` / ``welcome/welcome_en.md``.
"""
from __future__ import annotations

import functools
import html
from pathlib import Path
from string import Template

import markdown

_WELCOME_DIR = Path(__file__).resolve().parent / "welcome"
_WELCOME_MODAL_TEMPLATE_PATH = _WELCOME_DIR / "welcome_modal.html"


@functools.cache
def _welcome_markdown_html(locale: str) -> str:
    """Render the welcome-modal markdown content (fr/en) to HTML (cached)."""
    path = _WELCOME_DIR / f"welcome_{locale}.md"
    text = path.read_text(encoding="utf-8")
    return markdown.markdown(text, extensions=["extra"])


@functools.cache
def _welcome_modal_template() -> Template:
    """Load the welcome-modal HTML template (cached)."""
    return Template(_WELCOME_MODAL_TEMPLATE_PATH.read_text(encoding="utf-8"))


def welcome_modal_html(lang: object) -> str:
    """Render the first-visit welcome modal from its HTML template.

    The markup lives in ``boxes/scripts/pages/welcome/welcome_modal.html``
    (kept separate from Python for easier maintenance/editing); the fr/en
    body content comes from ``welcome_fr.md`` / ``welcome_en.md`` next to it.
    """
    _ = lang.gettext  # type: ignore[attr-defined]
    template = _welcome_modal_template()
    return "\n" + template.substitute(
        fr_html=_welcome_markdown_html("fr"),
        en_html=_welcome_markdown_html("en"),
        close_label=html.escape(_("Close")),
        hide_label=html.escape(_("Ne plus afficher ce message")),
        close_button_label=html.escape(_("Fermer")),
    )
