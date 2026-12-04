# Copyright (C) 2016-2017 Florian Festi
#
#   This program is free software: you can redistribute it and/or modify
#   it under the terms of the GNU General Public License as published by
#   the Free Software Foundation, either version 3 of the License, or
#   (at your option) any later version.
from __future__ import annotations

from markupsafe import Markup

from boxes.scripts.pages.base import HTML_HEADERS
from boxes.scripts.pages.header import TouchHeaderMixin


class ColorsUIMixin(TouchHeaderMixin):
    """Mixin that renders the /settings (Colors) page in touch style."""

    NAMED_COLORS: tuple[tuple[str, str], ...] = (
        ("Black", "#000000"),
        ("White", "#ffffff"),
        ("Red", "#ff0000"),
        ("Green", "#00ff00"),
        ("Blue", "#0000ff"),
        ("Cyan", "#00ffff"),
        ("Magenta", "#ff00ff"),
        ("Yellow", "#ffff00"),
        ("Orange", "#ff8800"),
        ("Purple", "#8800ff"),
        ("Pink", "#ff00ff"),
        ("Gray", "#808080"),
        ("Light Gray", "#c0c0c0"),
        ("Brown", "#8b4513"),
        ("Lime", "#00ff00"),
        ("Navy", "#000080"),
        ("Olive", "#808000"),
        ("Teal", "#008080"),
        ("Maroon", "#800000"),
        ("Silver", "#c0c0c0"),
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
        start_response("200 OK", HTML_HEADERS)  # type: ignore[operator]
        return self.render_template(
            "colors.html",
            lang,
            page_css="colors",
            header=Markup(header),
            left_roles=rows("OUTER_CUT", "INNER_CUT", "ANNOTATIONS"),
            right_roles=rows("SOLID_FILL", "ETCHING", "ETCHING_DEEP"),
            named_colors=self.NAMED_COLORS,
            hexes=hexes,
        )
