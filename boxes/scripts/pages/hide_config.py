# Copyright (C) 2025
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
from __future__ import annotations

from markupsafe import Markup

from boxes.scripts.pages.base import HTML_HEADERS
from boxes.scripts.pages.header import TouchHeaderMixin


class HideConfigUIMixin(TouchHeaderMixin):
    """Mixin that renders the /hideconfig (Hide Configuration) help page."""

    def serveHideConfig(
        self, environ: object, start_response: object, lang: object
    ) -> list[bytes]:
        """Render the /hideconfig help page (template ``hideconfig.html``)."""
        lang_name = lang.info().get("language", None)  # type: ignore[attr-defined]
        langparam = f"?language={lang_name}" if lang_name else ""
        start_response("200 OK", HTML_HEADERS)  # type: ignore[operator]
        return self.render_template(
            "hideconfig.html",
            lang,
            page_css="hideconfig",
            header=Markup(self._touch_header_html(lang, back_url=f"TouchHub{langparam}", back_icon_only=True)),
        )
