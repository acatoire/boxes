# Copyright (C) 2016-2017 Florian Festi
#
#   This program is free software: you can redistribute it and/or modify
#   it under the terms of the GNU General Public License as published by
#   the Free Software Foundation, either version 3 of the License, or
#   (at your option) any later version.
from __future__ import annotations

from boxes.i18n import N_
from boxes.scripts.pages.base import HTML_HEADERS
from boxes.scripts.pages.header import TouchHeaderMixin


class ColorsUIMixin(TouchHeaderMixin):
    """Mixin that renders the /settings (Colors) page in touch style."""

    NAMED_COLORS: tuple[tuple[str, str], ...] = (
        (N_("Black"), "#000000"),
        (N_("White"), "#ffffff"),
        (N_("Red"), "#ff0000"),
        (N_("Green"), "#00ff00"),
        (N_("Blue"), "#0000ff"),
        (N_("Cyan"), "#00ffff"),
        (N_("Magenta"), "#ff00ff"),
        (N_("Yellow"), "#ffff00"),
        (N_("Orange"), "#ff8800"),
        (N_("Purple"), "#8800ff"),
        (N_("Pink"), "#ff00ff"),
        (N_("Gray"), "#808080"),
        (N_("Light Gray"), "#c0c0c0"),
        (N_("Brown"), "#8b4513"),
        (N_("Lime"), "#00ff00"),
        (N_("Navy"), "#000080"),
        (N_("Olive"), "#808000"),
        (N_("Teal"), "#008080"),
        (N_("Maroon"), "#800000"),
        (N_("Silver"), "#c0c0c0"),
    )

    def serveColors(self, environ: object, start_response: object, lang: object) -> list[bytes]:
        """Render the /settings page (touch style)."""
        from boxes.Color import Color
        lang_name = lang.info().get("language", None)  # type: ignore[attr-defined]
        langparam = f"?language={lang_name}" if lang_name else ""
        hexes = {role: Color.to_hex(getattr(Color, role)) for role in Color.ROLE_LABELS}

        def rows(*roles: str) -> list[dict[str, str]]:
            return [{"role": role, "label": Color.ROLE_LABELS[role][0], "hex": hexes[role]} for role in roles]

        header = self._touch_header_html(lang, back_url=f"TouchHub{langparam}", back_icon_only=True)
        start_response("200 OK", list(HTML_HEADERS))  # type: ignore[operator]
        return self.render_template(
            "colors.html",
            lang,
            page_css="colors",
            header=header,
            left_roles=rows("OUTER_CUT", "INNER_CUT", "ANNOTATIONS"),
            right_roles=rows("SOLID_FILL", "ETCHING", "ETCHING_DEEP"),
            named_colors=self.NAMED_COLORS,
            hexes=hexes,
        )
