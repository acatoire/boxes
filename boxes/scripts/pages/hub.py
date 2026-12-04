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

import html

from boxes.scripts.pages.base import HTML_HEADERS
from boxes.scripts.pages.header import TouchHeaderMixin
from boxes.scripts.pages.welcome_modal import welcome_modal_html as welcome_modal_html_for


class HubPageMixin(TouchHeaderMixin):
    """Renders the hub page served at ``/`` and ``/TouchHub``."""

    # Hub page

    def genTouchHub(self, lang: object) -> list[bytes]:
        """Generate the touch-mode hub page with a left sidebar for categories."""
        _ = lang.gettext  # type: ignore[attr-defined]
        lang_name = lang.info().get("language", None)  # type: ignore[attr-defined]
        langparam = f"?language={lang_name}" if lang_name else ""

        # ── Left sidebar: category nav items ────────────────────────────────
        sidebar_nav_items: list[str] = []
        panels_html: list[str] = []

        for nr, group in enumerate(self.groups):
            gen_count = len(group.generators)
            is_first = nr == 0
            active_cls = "active" if is_first else ""
            sidebar_nav_items.append(
                f'<button class="th-sidenav-item {active_cls}" role="tab" '
                f'aria-selected="{str(is_first).lower()}" '
                f'data-group="{nr}" onclick="thSwitchTab({nr})" '
                f'title="{html.escape(_(group.title))}">'
                f'<span class="th-sidenav-label">{html.escape(_(group.title))}</span>'
                f'<span class="th-sidenav-count">{gen_count}</span>'
                f"</button>"
            )

            cards: list[str] = []
            for box in group.generators:
                bname = box.__name__
                doc = html.escape(_(box.__doc__) if box.__doc__ else "")
                thumb = f"{self.static_url}/samples/{bname}-thumb.jpg"
                badges = self.tag_badges_html(box)
                href = f"{bname}{langparam}"
                tags_str = html.escape(" ".join(getattr(box, "tags", [])))
                shop_str = html.escape(" ".join(getattr(box, "shop", [])))
                cards.append(
                    f'<a class="th-card" href="{html.escape(href)}" '
                    f'id="tc_{bname}" title="{html.escape(_(bname))}" '
                    f'data-tags="{tags_str}" data-shop="{shop_str}">'
                    f'<img class="th-card-thumb" src="{thumb}" '
                    f'alt="{html.escape(_(bname))}" loading="lazy" '
                    "onerror=\"this.outerHTML='<div class=&quot;th-card-thumb-missing&quot;>&#128230;</div>'\">"
                    f'<div class="th-card-info">'
                    f'<span class="th-card-name">{html.escape(_(bname))}{badges}</span>'
                    f'<span class="th-card-doc">{doc}</span>'
                    f"</div></a>"
                )

            display = "block" if is_first else "none"
            panels_html.append(
                f'<div class="th-panel {active_cls}" data-group="{nr}" '
                f'id="th-panel-{nr}" role="tabpanel" style="display:{display}">'
                f'<div class="th-grid">{"".join(cards)}</div>'
                f"</div>"
            )

        # ── Left sidebar: footer links ───────────────────────────────────────
        links: list[tuple[str, str]] = [
            ("https://florianfesti.github.io/boxes/html/index.html", _("Documentation")),
        ]
        if self.legal_url:
            links.append((self.legal_url, _("Legal")))

        sidebar_links_html = "\n".join(
            f'    <a class="th-sidenav-link" href="{html.escape(url)}" target="_blank" rel="noopener">{txt}</a>'
            for url, txt in links
        )
        sidebar_links_html += (
            f'\n    <a class="th-sidenav-link" href="colors{langparam}" data-hide-on-shop>\U0001f3a8 {_("Colors")}</a>'
            f'\n    <a class="th-sidenav-link" href="machine{langparam}" data-hide-on-shop>\u2699\ufe0f {_("Machine")}</a>'
            f'\n    <a class="th-sidenav-link" href="categories{langparam}" data-hide-on-shop>\U0001f4c2 {_("Selection")}</a>'
            f'\n    <a class="th-sidenav-link" href="hideconfig{langparam}" data-hide-on-shop>\U0001f512 {_("Hide Configuration")}</a>'
        )
        sidebar_links_html += (
            f'\n    <div class="th-sidenav-shop" data-hide-on-shop>\U0001f6d2 {_("Shop:")} '
            f'<select id="shop-select-sidebar" onchange="onShopChange(this)"></select></div>'
        )
        lang_sel = self.genHTMLLanguageSelection(lang)
        if "select" in lang_sel:
            sidebar_links_html += '\n    <hr class="th-sidenav-sep">'
            sidebar_links_html += (
                f'\n    <div class="th-sidenav-lang">\U0001f310 {_("Language:")} {lang_sel}</div>'
            )
        if self.deploy_fingerprint:
            tag = html.escape(self.deploy_fingerprint)
            sidebar_links_html += (
                f'\n    <span class="th-sidenav-fingerprint">Instance: {tag}</span>'
            )

        sidebar_nav_html = "\n".join(sidebar_nav_items)
        header_html = self._touch_header_html(lang, show_dropdown=False)
        welcome_modal_html = welcome_modal_html_for(lang)

        page = (
            f"{self.genHTMLStart(lang)}\n"
            "<head>\n"
            f"  <title>{_('Boxes.py')}</title>\n"
            f"  {self.genHTMLMeta()}\n"
            f"{self.genHTMLMetaLanguageLink()}"
            f"  {self.genHTMLThemeInit()}\n"
            f"  {self.genHTMLCSS()}\n"
            f"  {self.genHTMLTouchCSS()}\n"
            f"  {self.genHTMLJS()}\n"
            f"  {self.genHTMLTouchJS()}\n"
            f"  {self.genHTMLShopJS()}\n"
            "</head>\n"
            f'<body class="touch-hub">\n'
            f"\n{header_html}\n\n"
            '<div class="th-shell">\n\n'
            "  <!-- Left sidebar -->\n"
            f'  <nav class="th-sidebar" id="th-sidebar" role="navigation" aria-label="{_("Generator categories")}">\n'
            '    <div class="th-sidenav-categories" role="tablist">\n'
            f"{sidebar_nav_html}\n"
            "    </div>\n"
            '    <div class="th-sidenav-footer">\n'
            f"{sidebar_links_html}\n"
            "    </div>\n"
            "  </nav>\n\n"
            "  <!-- Mobile overlay to close sidebar -->\n"
            '  <div class="th-sidebar-overlay" id="th-sidebar-overlay" '
            'onclick="thCloseSidebar()" aria-hidden="true"></div>\n\n'
            "  <!-- Content area -->\n"
            '  <main class="th-content" id="th-content">\n'
            f'    {"".join(panels_html)}\n'
            "  </main>\n\n"
            "  <!-- Run tab/category/label/shop filtering as soon as the sidebar\n"
            "       and cards exist, instead of waiting for body onload (which\n"
            "       only fires once every thumbnail image has finished loading -\n"
            "       causing the full, unfiltered catalog to flash on screen for\n"
            "       a second before shop filtering kicks in). -->\n"
            "  <script>try{initTouchHub();}catch(e){}</script>\n\n"
            "</div>\n\n"
            f"{welcome_modal_html}\n"
            "  <script>try{initWelcomeModal();}catch(e){}</script>\n\n"
            "</body>\n"
            "</html>"
        )
        return [page.encode("utf-8")]

    # WSGI handler

    def serveTouchHub(self, environ: object, start_response: object, lang: object) -> list[bytes]:
        """Serve the touch-mode category hub page (with caching)."""
        lang_name = lang.info().get("language", None)  # type: ignore[attr-defined]
        cache_key = ("TouchHub", lang_name)

        start_response("200 OK", HTML_HEADERS)  # type: ignore[operator]

        if cache_key not in self._cache:
            self._cache[cache_key] = self.genTouchHub(lang)
        return self._cache[cache_key]
