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
"""Error pages shown when a generator cannot be rendered."""
from __future__ import annotations

import boxes
from boxes.scripts.pages.base import PageBase


class ErrorPagesMixin(PageBase):
    """HTML and SVG error pages."""

    def genPageError(self, name: str, e: Exception, lang: object) -> list[bytes]:
        """Generates an error page."""
        return self.render_template(
            "error.html", lang, name=name, lines=str(e).split("\n")
        )

    def genPageErrorSVG(self, name: str, e: Exception, lang: object) -> object:
        """Generates an SVG error page."""
        _ = lang.gettext  # type: ignore[attr-defined]
        box = boxes.Boxes()
        box.parseArgs(["--reference=0.0"])
        box.open()
        box.text(_("An error occurred!"))
        box.text(str(e), y=-20, fontsize=7)
        return box.close()
