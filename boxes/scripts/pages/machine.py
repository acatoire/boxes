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
from __future__ import annotations

from markupsafe import Markup

from boxes.scripts.pages.base import HTML_HEADERS
from boxes.scripts.pages.header import TouchHeaderMixin


class MachineUIMixin(TouchHeaderMixin):
    """Mixin that renders the /machine (laser engraving zone) settings page."""

    def serveMachine(self, environ: object, start_response: object, lang: object) -> list[bytes]:
        """Render the /machine settings page (template ``machine.html``)."""
        lang_name = lang.info().get("language", None)  # type: ignore[attr-defined]
        langparam = f"?language={lang_name}" if lang_name else ""
        home_url = f"TouchHub{langparam}"
        start_response("200 OK", HTML_HEADERS)  # type: ignore[operator]
        return self.render_template(
            "machine.html",
            lang,
            page_css="machine",
            header=Markup(self._touch_header_html(lang, back_url=home_url, back_icon_only=True)),
            home_url=home_url,
        )
