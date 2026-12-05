# Copyright (C) 2013-2016 Florian Festi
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
"""/memo: laser memo (settings, colors, order of operations, assembly, safety)."""
from __future__ import annotations

import functools
from pathlib import Path

import markdown
from markupsafe import Markup

from boxes.scripts.pages.base import HTML_HEADERS
from boxes.scripts.pages.header import TouchHeaderMixin

MEMO_DIR = Path(__file__).resolve().parent / "memo"
# Languages with a memo_<locale>.md; any other language gets the English text.
MEMO_LOCALES: tuple[str, ...] = ("fr", "en")


@functools.cache
def memo_html(locale: str) -> tuple[Markup, Markup]:
    """Render ``memo/memo_<locale>.md``: (body, table of contents of its ## sections)."""
    md = markdown.Markdown(extensions=["extra", "toc"], extension_configs={"toc": {"toc_depth": "2-2"}})
    body = md.convert((MEMO_DIR / f"memo_{locale}.md").read_text(encoding="utf-8"))
    return Markup(body), Markup(getattr(md, "toc", ""))  # set by the toc extension


class MemoUIMixin(TouchHeaderMixin):
    """Mixin that renders the /memo laser memo page."""

    def serveMemo(self, environ: object, start_response: object, lang: object) -> list[bytes]:
        """Render the /memo page (template ``memo.html``) in the site language, else English."""
        lang_name = lang.info().get("language", None) or ""  # type: ignore[attr-defined]
        langparam = f"?language={lang_name}" if lang_name else ""
        locale = next((loc for loc in MEMO_LOCALES if lang_name.startswith(loc)), "en")
        body, toc = memo_html(locale)
        start_response("200 OK", list(HTML_HEADERS))  # type: ignore[operator]
        return self.render_template(
            "memo.html",
            lang,
            page_css="memo",
            header=self._touch_header_html(lang, back_url=f"TouchHub{langparam}", back_icon_only=True),
            memo_body=body,
            memo_toc=toc,
        )
