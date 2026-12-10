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
sets and renders the Jinja2 templates of ``pages/templates``. Page mixins
inherit from it instead of declaring their own stubs.
"""
from __future__ import annotations

from typing import Any

from markupsafe import Markup

from boxes.i18n import N_
from boxes.scripts.pages.js_strings import JS_MSGIDS
from boxes.scripts.pages.templating import environment

# Special generator tags: tag -> (emoji, tooltip)
SPECIAL_TAGS: dict[str, tuple[str, str]] = {
    "unstable": ("⚠", N_("Unstable – may not work correctly")),
    "wip": ("🚧", N_("Work in progress")),
    "new": ("✨", N_("New generator")),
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
    """Template rendering and attributes shared by all page mixins."""

    # Attributes set by BServer.__init__
    static_url: str
    staticdir: str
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
        gettext = lang.gettext  # type: ignore[attr-defined]
        return {
            "_": gettext,
            "static_url": self.static_url,
            "html_lang": lang_name.replace("_", "-") if lang_name else "",
            "langparam": f"?language={lang_name}" if lang_name else "",
            "languages": self.getLanguages(),
            "current_language": lang_name or "",
            "special_tags": SPECIAL_TAGS,
            "js_strings": {msgid: gettext(msgid) for msgid in JS_MSGIDS},
        }

    def render_fragment(self, template: str, lang: object, /, **context: Any) -> Markup:
        """Render a partial template (``_<name>.html``) to safe HTML for another template."""
        values = self._template_values(lang)
        values.update(context)
        return Markup(environment().get_template(template).render(values))

    def render_template(self, template: str, lang: object, /, **context: Any) -> list[bytes]:
        """Render ``pages/templates/<template>`` and return the WSGI body.

        Every template gets ``_`` (gettext), ``static_url``, ``html_lang``,
        ``langparam`` (``?language=xx`` or ``""``), ``languages``,
        ``current_language``, ``special_tags`` and ``js_strings``. *context* adds or overrides
        variables; wrap pre-built HTML in :class:`markupsafe.Markup`.
        """
        values = self._template_values(lang)
        values.update(context)
        return [environment().get_template(template).render(values).encode("utf-8")]
