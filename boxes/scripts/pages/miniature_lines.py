# Copyright (C) 2026 boxes-acatoire contributors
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

"""/miniaturelines: add the ground and scale lines to a miniature svg file.

The file never leaves the browser: ``static/miniaturelines.js`` shows it,
lets the user drag the lines into place and offers the result as a download.
This module only hands it the exact colors of :class:`boxes.Color.Color`.
"""
from __future__ import annotations

from boxes.Color import Color
from boxes.generators.miniature import EYE_HEIGHT, SCALES
from boxes.scripts.pages.base import HTML_HEADERS
from boxes.scripts.pages.header import TouchHeaderMixin


def technical_lines() -> dict[str, object]:
    """Colors and lengths of the technical lines, for the page script."""
    return {
        "ground": Color.TECH_GROUND_HEX,
        # real length [m] -> color, shortest first
        "scales": [{"length": length, "color": color}
                   for color, length in sorted(Color.TECH_SCALE_LENGTHS.items(), key=lambda item: item[1])],
        # millimeters per meter at the default 28 mm scale, for the size hint
        "mmPerMeter": SCALES["28mm"][0] / EYE_HEIGHT,
    }


class MiniatureLinesUIMixin(TouchHeaderMixin):
    """Mixin that renders the /miniaturelines page."""

    def serveMiniatureLines(self, environ: object, start_response: object, lang: object) -> list[bytes]:
        """Render the /miniaturelines page (template ``miniaturelines.html``)."""
        lang_name = lang.info().get("language", None) or ""  # type: ignore[attr-defined]
        langparam = f"?language={lang_name}" if lang_name else ""
        start_response("200 OK", list(HTML_HEADERS))  # type: ignore[operator]
        return self.render_template(
            "miniaturelines.html",
            lang,
            page_css="miniaturelines",
            header=self._touch_header_html(lang, back_url=f"TouchHub{langparam}", back_icon_only=True),
            technical=technical_lines(),
            generator_url=f"MiniatureWorkshop{langparam}",
        )
