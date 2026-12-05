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
"""Touch hub: the home page, with a category sidebar and generator cards."""
from __future__ import annotations

import functools
import inspect
from pathlib import Path
from typing import Any

import markdown
from markupsafe import Markup

from boxes.scripts.pages.base import HTML_HEADERS
from boxes.scripts.pages.header import TouchHeaderMixin

WELCOME_DIR = Path(__file__).resolve().parent / "welcome"
# Languages of the first-visit modal, in button order: one welcome_<locale>.md each.
WELCOME_LOCALES: tuple[str, ...] = ("fr", "en")


@functools.cache
def welcome_markdown_html(locale: str) -> Markup:
    """Render ``welcome/welcome_<locale>.md``, the body of the first-visit modal (cached)."""
    text = (WELCOME_DIR / f"welcome_{locale}.md").read_text(encoding="utf-8")
    return Markup(markdown.markdown(text, extensions=["extra"]))


class HubPageMixin(TouchHeaderMixin):
    """Renders the hub page served at ``/`` and ``/TouchHub``."""

    def genTouchHub(self, lang: object) -> list[bytes]:
        """Generate the hub page: category sidebar and one panel of cards per group."""
        _ = lang.gettext  # type: ignore[attr-defined]
        groups: list[dict[str, Any]] = [
            {
                "title": group.title,
                "generators": [
                    {
                        "name": box.__name__,
                        "doc": inspect.cleandoc(box.__doc__ or ""),
                        "tags": list(getattr(box, "tags", [])),
                        "shop": list(getattr(box, "shop", [])),
                    }
                    for box in group.generators
                ],
            }
            for group in self.groups
        ]
        links: list[tuple[str, str]] = [
            ("https://florianfesti.github.io/boxes/html/index.html", _("Documentation")),
        ]
        if self.legal_url:
            links.append((self.legal_url, _("Legal")))
        lang_name = lang.info().get("language", None) or ""  # type: ignore[attr-defined]
        welcome_lang = next((loc for loc in WELCOME_LOCALES if lang_name.startswith(loc)), "en")
        return self.render_template(
            "hub.html",
            lang,
            page_css="",
            body_class="touch-hub",
            header=self._touch_header_html(
                lang, show_dropdown=False, show_sidebar_toggle=True, show_search=True
            ),
            groups=groups,
            links=links,
            deploy_fingerprint=self.deploy_fingerprint,
            welcome_html={locale: welcome_markdown_html(locale) for locale in WELCOME_LOCALES},
            welcome_lang=welcome_lang,
        )

    def serveTouchHub(self, environ: object, start_response: object, lang: object) -> list[bytes]:
        """Serve the hub page (cached per language)."""
        lang_name = lang.info().get("language", None)  # type: ignore[attr-defined]
        cache_key = ("TouchHub", lang_name)

        start_response("200 OK", list(HTML_HEADERS))  # type: ignore[operator]

        if cache_key not in self._cache:
            self._cache[cache_key] = self.genTouchHub(lang)
        return self._cache[cache_key]
