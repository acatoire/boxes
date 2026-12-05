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
"""Sticky header bar shared by every page of the web UI."""
from __future__ import annotations

from markupsafe import Markup

from boxes.scripts.pages.base import PageBase


class TouchHeaderMixin(PageBase):
    """Renders the header bar: logo, back/home buttons and the menu dropdown."""

    def _touch_header_html(
        self,
        lang: object,
        back_url: str = "",
        back_icon_only: bool = False,
        center_html: Markup | str = "",
        show_dropdown: bool = True,
        show_sidebar_toggle: bool = False,
        show_search: bool = False,
    ) -> Markup:
        """Sticky header bar rendered on every touch page.

        *center_html* is inserted as is: pass :class:`markupsafe.Markup`.
        """
        _ = lang.gettext  # type: ignore[attr-defined]
        links: list[tuple[str, str]] = [
            ("https://florianfesti.github.io/boxes/html/index.html", _("Documentation")),
        ]
        if self.legal_url:
            links.append((self.legal_url, _("Legal")))
        return self.render_fragment(
            "_header.html",
            lang,
            back_url=back_url,
            back_icon_only=back_icon_only,
            center_html=Markup(center_html),
            show_dropdown=show_dropdown,
            show_sidebar_toggle=show_sidebar_toggle,
            show_search=show_search,
            links=links,
            deploy_fingerprint=self.deploy_fingerprint,
        )
