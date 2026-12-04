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

import html

from boxes.scripts.pages.base import PageBase


class TouchHeaderMixin(PageBase):
    """Renders the header bar: logo, back/home buttons and the menu dropdown."""

    def _touch_header_html(
        self,
        lang: object,
        back_url: str = "",
        back_icon_only: bool = False,
        center_html: str = "",
        show_dropdown: bool = True,
    ) -> str:
        """Sticky header bar rendered on every touch page."""
        _ = lang.gettext  # type: ignore[attr-defined]
        lang_name = lang.info().get("language", None)  # type: ignore[attr-defined]
        langparam = f"?language={lang_name}" if lang_name else ""

        if back_url:
            escaped = html.escape(back_url)
            if back_icon_only:
                back_btn = (
                    f'<a class="th-mode-btn th-back-icon" href="{escaped}" '
                    f'onclick="thGoBack(\'{escaped}\');return false;" '
                    'aria-label="Back">&#8592;</a>'
                )
            else:
                back_label = _("Back")
                back_btn = (
                    f'<a class="th-mode-btn" href="{escaped}" '
                    f'onclick="thGoBack(\'{escaped}\');return false;" '
                    f'aria-label="Back">&#8592; {back_label}</a>'
                )
        else:
            back_btn = ""

        center_section = f'<div class="th-header-center">{center_html}</div>' if center_html else ""

        # On sub-pages (non-hub) keep a compact dropdown for links
        links: list[tuple[str, str]] = [
            ("https://florianfesti.github.io/boxes/html/index.html", _("Documentation")),
        ]
        if self.legal_url:
            links.append((self.legal_url, _("Legal")))

        dropdown_items: list[str] = [
            f'      <a href="{html.escape(url)}" target="_blank" rel="noopener">{txt}</a>'
            for url, txt in links
        ]
        dropdown_items.append('      <hr style="border:none;border-top:1px solid #e8e0d0;margin:4px 0">')
        dropdown_items.append(f'      <a href="colors" data-hide-on-shop>\U0001f3a8 {_("Colors")}</a>')
        dropdown_items.append(f'      <a href="machine" data-hide-on-shop>\u2699 {_("Machine")}</a>')
        dropdown_items.append(f'      <a href="categories" data-hide-on-shop>\U0001f4c2 {_("Selection")}</a>')
        dropdown_items.append(f'      <a href="hideconfig" data-hide-on-shop>\U0001f512 {_("Hide Configuration")}</a>')
        dropdown_items.append(
            f'      <div class="dropdown-shop" data-hide-on-shop>\U0001f6d2 {_("Shop:")} '
            f'<select id="shop-select" onchange="onShopChange(this)"></select></div>'
        )
        lang_sel = self.genHTMLLanguageSelection(lang)
        if "select" in lang_sel:
            dropdown_items.append(
                f'      <div class="dropdown-lang">\U0001f310 {_("Language:")} {lang_sel}</div>'
            )
        if self.deploy_fingerprint:
            tag = html.escape(self.deploy_fingerprint)
            dropdown_items.append(
                f'      <span style="padding:6px 12px;color:#aaa;font-size:0.8em;">Instance: {tag}</span>'
            )

        dropdown_html = "\n".join(dropdown_items)

        # sidebar-toggle is shown only on mobile via CSS (.th-sidebar-toggle)
        sidebar_toggle = (
            '<button class="th-mode-btn th-back-icon th-sidebar-toggle" '
            'onclick="thOpenSidebar()" aria-label="Menu">&#9776;</button>'
        )

        home_btn = (
            f'<a class="th-mode-btn th-back-icon" href="TouchHub{langparam}" aria-label="Home">&#127968;</a>'
            if back_url else ""
        )

        dropdown_block = ""
        if show_dropdown:
            dropdown_block = (
                '      <div class="dropdown th-dropdown">\n'
                '        <button class="th-mode-btn th-back-icon dropdown-btn" '
                'onclick="toggleDropdown(event)" aria-label="Menu">&#9776;</button>\n'
                '        <div class="dropdown-content th-dropdown-content" id="main-dropdown">\n'
                f"{dropdown_html}\n"
                "        </div>\n"
                "      </div>\n"
            )

        return (
            "\n  <header class=\"th-header\">\n"
            f"    {sidebar_toggle}\n"
            f'    <a class="th-logo" href="TouchHub{langparam}">\n'
            '      <img id="th-logo-img" '
            'src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw==" '
            f'data-default-logo="{self.static_url}/theme/logo-boxes.svg" alt="Boxes.py" height="40">\n'
            f'      <span class="th-logo-text">{_("Boxes.py")}</span>\n'
            "    </a>\n"
            "    <script>(function(){"
            "var img=document.getElementById('th-logo-img');"
            "if(!img)return;"
            "var dir=(typeof THEME_DIR!=='undefined')?THEME_DIR:((window.BOXES_STATIC_URL||'static')+'/theme');"
            "var src=img.getAttribute('data-default-logo');"
            "try{"
            "var c=(typeof _readThemeCache==='function')?_readThemeCache():null;"
            "if(c&&c.theme&&c.theme.logo){src=dir+'/'+c.theme.logo;}"
            "}catch(e){}"
            "img.setAttribute('src',src);"
            "try{if(typeof applyCachedThemeInstantly==='function')applyCachedThemeInstantly();}catch(e){}"
            "})();</script>\n"
            f"    {center_section}\n"
            '    <div class="th-header-actions">\n'
            f"      {back_btn}\n"
            f"      {home_btn}\n"
            f"{dropdown_block}"
            "    </div>\n"
            "  </header>"
        )
