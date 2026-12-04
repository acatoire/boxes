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
"""Base class shared by every page mixin of the web UI.

It declares the attributes that :class:`~boxes.scripts.boxesserver.BServer`
sets, and implements the ``<head>`` building blocks (doctype, meta tags,
stylesheets, scripts), the language selector and the generator tag badges.
Page mixins inherit from it instead of re-declaring stubs.
"""
from __future__ import annotations

import html
from typing import Any

from markupsafe import Markup

from boxes.scripts.pages.templating import environment

# Special generator tags: tag -> (emoji, tooltip)
SPECIAL_TAGS: dict[str, tuple[str, str]] = {
    "unstable": ("⚠", "Unstable – may not work correctly"),
    "wip": ("🚧", "Work in progress"),
    "new": ("✨", "New generator"),
}

# Standard headers for HTML pages.
HTML_HEADERS: list[tuple[str, str]] = [
    ("Content-type", "text/html; charset=utf-8"),
    ("X-XSS-Protection", "1; mode=block"),
    ("X-Content-Type-Options", "nosniff"),
    ("x-frame-options", "SAMEORIGIN"),
    ("Referrer-Policy", "no-referrer"),
]


class PageBase:
    """Shared ``<head>`` assets, language helpers and badges for all pages."""

    # Attributes set by BServer.__init__
    static_url: str
    groups: list
    groups_by_name: dict
    _cache: dict
    legal_url: str
    deploy_fingerprint: str

    def getLanguages(self) -> list[str]:
        raise NotImplementedError  # implemented by BServer

    # Templates

    def _template_values(self, lang: object) -> dict[str, Any]:
        """Variables available to every template and fragment."""
        lang_name = lang.info().get("language", None)  # type: ignore[attr-defined]
        return {
            "_": lang.gettext,  # type: ignore[attr-defined]
            "static_url": self.static_url,
            "html_lang": lang_name.replace("_", "-") if lang_name else "",
            "langparam": f"?language={lang_name}" if lang_name else "",
            "languages": self.getLanguages(),
            "current_language": lang_name or "",
            "special_tags": SPECIAL_TAGS,
        }

    def render_fragment(self, name: str, lang: object, **context: Any) -> Markup:
        """Render a partial template (``_<name>.html``) to safe HTML for another template."""
        values = self._template_values(lang)
        values.update(context)
        return Markup(environment().get_template(name).render(values))

    def render_template(self, name: str, lang: object, **context: Any) -> list[bytes]:
        """Render ``pages/templates/<name>`` and return the WSGI body.

        Every template gets ``_`` (gettext), ``static_url``, ``html_lang``,
        ``langparam`` (``?language=xx`` or ``""``), ``languages``,
        ``current_language`` and ``assets`` (the shared ``<head>`` snippets,
        already safe HTML). *context* adds or overrides variables; wrap
        pre-built HTML in :class:`markupsafe.Markup`.
        """
        values = self._template_values(lang)
        values["assets"] = {
            "meta": Markup(self.genHTMLMeta()),
            "theme_init": Markup(self.genHTMLThemeInit()),
            "css": Markup(self.genHTMLCSS()),
            "touch_css": Markup(self.genHTMLTouchCSS()),
            "js": Markup(self.genHTMLJS()),
            "touch_js": Markup(self.genHTMLTouchJS()),
            "shop_js": Markup(self.genHTMLShopJS()),
        }
        values.update(context)
        return [environment().get_template(name).render(values).encode("utf-8")]

    # <head> building blocks

    def genHTMLStart(self, lang: object) -> str:
        lang_attr = lang.info().get("language", "")  # type: ignore[attr-defined]
        if lang_attr:
            return f'<!DOCTYPE html><html lang="{lang_attr.replace("_", "-")}">'
        return "<!DOCTYPE html><html>"

    def genHTMLMeta(self) -> str:
        return f"""
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <link rel="icon" id="favicon-link" type="image/svg+xml" href="{self.static_url}/theme/logo-boxes.svg" sizes="any">
    <link rel="icon" type="image/x-icon" href="{self.static_url}/favicon.ico">
"""

    def genHTMLMetaLanguageLink(self) -> str:
        """Generates meta language list for search engines."""
        s = ""
        for language in self.getLanguages():
            s += (
                f'    <link rel="alternate" hreflang="{language.replace("_", "-")}" '
                f'href="https://boxes.hackerspace-bamberg.de/?language={language}">\n'
            )
        return s

    def genHTMLCSS(self) -> str:
        return f'<link rel="stylesheet" href="{self.static_url}/self.css">'

    def genHTMLJS(self) -> str:
        return (
            f'<script src="{self.static_url}/sheet_fit.js"></script>'
            f'<script src="{self.static_url}/self.js"></script>'
        )

    def _stylesheet(self, name: str) -> str:
        return f'<link rel="stylesheet" href="{self.static_url}/{name}.css">'

    def genHTMLTouchCSS(self) -> str:
        return self._stylesheet("touch")

    def genHTMLGeneratorCSS(self) -> str:
        return self._stylesheet("generator")

    def genHTMLCategoriesCSS(self) -> str:
        return self._stylesheet("categories")

    def genHTMLColorsCSS(self) -> str:
        return self._stylesheet("colors")

    def genHTMLMachineCSS(self) -> str:
        return self._stylesheet("machine")

    def genHTMLHideConfigCSS(self) -> str:
        return self._stylesheet("hideconfig")

    def genHTMLTouchJS(self) -> str:
        return f'<script src="{self.static_url}/touch.js"></script>'

    def genHTMLShopJS(self) -> str:
        return f'<script src="{self.static_url}/shop.js"></script>'

    def genHTMLThemeInit(self) -> str:
        """Theme assets: static_url hint, theme.js, and an inline snippet that
        re-applies the last cached theme's CSS vars *before* stylesheets paint
        (avoids a flash of the wrong theme while themes.json is fetched).
        """
        return (
            f'<script>window.BOXES_STATIC_URL={self.static_url!r};</script>\n'
            f'  <script src="{self.static_url}/theme.js"></script>\n'
            '  <script>try{applyCachedThemeInstantly();}catch(e){}</script>'
        )

    # Language and badges

    def genHTMLLanguageSelection(self, lang: object) -> str:
        """Generates a dropdown selection for language change."""
        current_language = lang.info().get("language", "")  # type: ignore[attr-defined]
        languages = self.getLanguages()
        if len(languages) < 2:
            return "<!-- No other languages to select found. -->"
        html_option = ""
        for language in languages:
            sel = " selected" if language == current_language else ""
            html_option += f"\t\t\t\t<option value='{language}'{sel}>{language}</option>\n"
        # Navigate directly: keep current path, replace only the language param.
        onchange = (
            "var v=this.value;"
            "var p=window.location.pathname;"
            "window.location.href=p+(v?('?language='+encodeURIComponent(v)):'');"
        )
        return (
            f'\n        <select name="language" onchange="{onchange}">\n'
            + html_option
            + "        </select>\n"
        )

    @staticmethod
    def tag_badges_html(box: type) -> str:
        """Return HTML badge span(s) for every tag declared on *box*."""
        tags: list[str] = getattr(box, "tags", [])
        if not tags:
            return ""
        parts: list[str] = []
        for tag in tags:
            if tag in SPECIAL_TAGS:
                icon, tip = SPECIAL_TAGS[tag]
                parts.append(
                    f'<span class="tag-badge tag-{html.escape(tag)}" title="{html.escape(tip)}">'
                    f"{icon}</span>"
                )
            else:
                parts.append(f'<span class="tag-badge">{html.escape(tag)}</span>')
        return " " + "".join(parts)
